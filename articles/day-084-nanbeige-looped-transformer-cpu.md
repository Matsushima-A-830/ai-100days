---
title: "3Bクラス最強を謳うループ型Transformer「Nanbeige4.3-3B」をCPUだけで動かしてみた"
emoji: "🔁"
type: "tech"
topics: ["llm", "ai", "python", "llamacpp", "huggingface"]
published: false
---

## この記事について

海外で話題のAIネタを毎日1つ検証して発信する「100日チャレンジ」のDay 084。
今回はHugging Faceで新着・トレンド上位に入っていた `Nanbeige/Nanbeige4.3-3B` を、GPUなしのCPU環境だけで実際に動かしてみた。

ちなみに本来Day 084で検証する予定だったのは `mistralai/mistral-vibe`(Mistral AI公式のCLIコーディングエージェント)だったが、検証に有料の`MISTRAL_API_KEY`が必須だった。
本チャレンジは有料APIキーが必須の候補を選ばない運用ルールのため、キー不要の別候補に切り替え、今回はその代わりに選んだNanbeige4.3-3Bを検証する。

- モデル: https://huggingface.co/Nanbeige/Nanbeige4.3-3B (Apache-2.0)
- GGUF版: https://huggingface.co/Nanbeige/Nanbeige4.3-3B-GGUF (Apache-2.0)
- 論文: arXiv:2512.06266
- 検証コード・ログ全体: `experiments/day-084/`

## Nanbeige4.3-3Bとは

Nanbeige(北京のAI企業)が2026年12月に公開した、**3B非埋め込みパラメータ**のエージェント特化モデル。
公式は「41種のベンチマーク全てで4B以下の全モデルに勝り、9B〜15Bクラスの大型モデルすら上回る」と主張している。
Terminal-Bench・SWE-bench Pro・Toolathlon-verifiedなど、コーディング・ツール利用・業務タスク・リサーチタスクを広くカバーする評価セットで、33Bモデル(Nanbeige4.3-33B)からのOn-Policy Distillationによって3B級にその能力を圧縮した、という触れ込みである。

最大の特徴は**ループ型Transformer**というアーキテクチャ。
通常のTransformerがN層を1回だけ通すのに対し、Nanbeige4.3-3Bは「22個の物理ブロックを2回ループして回す」構造になっている。
これにより、重みとして保存するパラメータ数は少ないまま、実行時の計算量だけを稼ぐことができる、というのが設計思想らしい。

筆者はこの「パラメータ数は小さいが、ループで計算量を稼ぐ」という設計が、実際の推論速度にどう表れるのかが気になった。
小さいモデルという触れ込みなら速いはずだが、ループ分の計算は本当にタダではないはずだ。
これを実機で確かめることを今回の主眼にした。

## 検証環境

CPUのみ(4スレッド)・GPUを使わない環境で検証した。
GPUが無い状態でもどこまで動くかを見る、という狙いである。

## 1. そもそもllama.cppで動くのか

GGUF版のREADMEには次の一文がある。

> Requires `llama.cpp >= v0.4.0` (with `nanbeige` architecture support).

Nanbeige4.3-3Bは独自のアーキテクチャ名(`nanbeige`)を持つ、公開から2週間ほどしか経っていないモデルである。
こうした最新モデルは、推論エンジン側の対応が追いついておらずpipで入る安定版では動かない、というケースがしばしばある。
筆者はまずここでつまずくことを予想していた。

```sh
python3 -m venv .venv-llamacpp
CMAKE_ARGS="-DGGML_NATIVE=OFF" .venv-llamacpp/bin/pip install "llama-cpp-python==0.3.38" huggingface_hub
```

```sh
.venv-llamacpp/bin/python -c "
from llama_cpp import Llama
llm = Llama(model_path='models/Nanbeige4.3-3B-Q4_K_M.gguf', n_ctx=2048, verbose=True)
print('LOADED OK')
"
```

結果、追加のビルド作業は一切不要で、pipでインストールしただけの`llama-cpp-python==0.3.38`(2026-12-20時点の最新版)がそのまま`nanbeige`アーキテクチャを認識し、ロードできた。
ロードログから構造を確認すると次の通り。

```
general.architecture      = nanbeige
nanbeige.block_count      = 22        # 物理ブロック数
nanbeige.num_loops        = 2         # ループ回数
n_layer (実効)            = 44        # 22 x 2
n_embd                    = 3072
```

「3B非埋め込みパラメータ」というのは重みのユニーク数の話であり、推論時には22ブロックを2回ループさせるため、1トークンあたりの実行レイヤー数は44層分になる。
重みのファイルサイズ(Q4_K_Mで2.60GiB)は確かに小さいが、計算コストはその見た目より重い、というのがアーキテクチャから読み取れる設計である。

## 2. ツール呼び出し(Tool Use)を試す

公式推奨設定(`tool_call_format: "xml"`)に従ってツール呼び出しを試した。
ここで1つ想定外の壁にぶつかった。
`llama_cpp.Llama.create_chat_completion()`に`chat_template_kwargs`(`enable_thinking`や`tool_call_format`を切り替えるための引数)を渡そうとしたところ、次のエラーになった。

```
TypeError: Llama.create_chat_completion() got an unexpected keyword argument 'chat_template_kwargs'
```

`llama-cpp-python`の高レベルAPIはこの引数を受け付けない。
そこでGGUFのメタデータからNanbeige公式のJinjaチャットテンプレートを直接取り出し、`jinja2`で自前レンダリングして生のプロンプト文字列を組み立てる方式に切り替えた。

```python
import jinja2
env = jinja2.Environment(trim_blocks=True, lstrip_blocks=True)
env.globals['raise_exception'] = lambda m: (_ for _ in ()).throw(Exception(m))
tpl = env.from_string(llm.metadata['tokenizer.chat_template'])

prompt = tpl.render(
    messages=[{"role": "user", "content": "What's the weather like in Yokohama right now? Use the tool if needed."}],
    tools=[{"type": "function", "function": {"name": "get_weather", ...}}],
    enable_thinking=True, preserve_thinking=True, tool_call_format="xml",
    add_generation_prompt=True,
)
out = llm(prompt, max_tokens=1024, temperature=1.0, top_p=0.95, top_k=20, stop=["<|im_end|>"])
```

この方式で実行すると、Thinkingモード・Non-Thinkingモードどちらでも構文的に正しいXML形式のツール呼び出しが返ってきた。

```
<think>
The user wants to know the weather in Yokohama right now. I should use the get_weather
tool with the city "Yokohama".
</think>

<tool_call>
<function=get_weather>
<parameter=city>
Yokohama
</parameter>
</function>
</tool_call>
```

ELAPSED_SEC: 25.6 / COMPLETION_TOKENS: 61(Thinkingモード)。

参考までに、同じタスクをよく知られた一般目的の3B級モデル`Qwen2.5-3B-Instruct`(Q4_K_M, 非ループ)にも、`create_chat_completion`の標準的な使い方(toolsをそのまま渡す)で投げてみた。
こちらは出力に`{{"name": "get_weather", ...}}`のように波括弧が1つ多く、厳密なJSONとして壊れていた(`json.loads`でパースエラーになることを確認)。
これは1回の実行のみでの観測であり、デコードのばらつきや`llama-cpp-python`側のテンプレート処理方式(Qwen専用のパーサーを明示指定していない)による可能性もあるため、一般化はできない。
あくまで「同一の手順で投げた1回の比較」として記録しておく。

## 3. バグ修正タスクで中身を見る

ベンチマークの数値を鵜呑みにするのではなく、自分で用意した小さなタスクで実際の挙動を確かめたかった。
次のバグ入りPython関数を渡し、「バグを見つけて1文で説明し、修正版の関数を書け」と指示した。

```python
def second_largest(nums):
    unique = list(set(nums))
    unique.sort()
    return unique[-2]
```

実際のバグは、ユニークな値が2個未満(空リストや全要素が同じ値など)の場合に`unique[-2]`で`IndexError`になる、というエッジケースである。

Thinkingモード(`max_tokens=1024`)では、思考トレースの中で「accessing unique[-2] raises IndexError when there are fewer than two unique elements」と、バグの原因自体は正しく特定していた。
しかし`None`を返すか`ValueError`を送出するかを延々と逡巡し続け、1024トークンの上限に達するまで最終的な回答(修正コード)を出力できなかった。
思考が冗長になりすぎ、トークン予算を使い切ってしまう失敗モードを実機で確認する形になった。

Non-Thinkingモード(`max_tokens=512`)に切り替えると、66.4秒・328トークンで完走し、原因の説明も修正コードも正しかった。

```
The bug is that the function will raise an `IndexError` when the list contains fewer
than two unique values (or when the input list is empty)...

def second_largest(nums):
    unique = list(set(nums))
    if len(unique) < 2:
        raise ValueError("The list must contain at least two unique values.")
    unique.sort()
    return unique[-2]
```

参考比較として、同じタスクを`Qwen2.5-3B-Instruct`にも投げた。
こちらは12.0秒・135トークンとNanbeige4.3-3B(非Thinkingモードで66.4秒)より明確に速く完走したが、バグの原因を「重複を考慮していないから」と誤って説明した(元のコードは`set()`で既に重複を除去済みであり、この診断は事実と異なる)。
提示した修正コードも`unique[1]`に変えただけで、肝心のエッジケース(要素数2個未満での`IndexError`)自体は解消されていなかった。

生成速度で比べると、バグ修正タスクでNanbeige4.3-3B(非Thinkingモード)は4.94 tok/s、Qwen2.5-3B-Instructは11.23 tok/sと、およそ2.3倍の差がついた。
これは冒頭で触れた「22ブロックを2回ループする」実効44層ぶんの計算コストが、CPU環境では速度にそのまま跳ね返っていることを裏付ける結果だと考えている。

この速度差がCPU固有のものかを確かめるため、手元のGPU(RTX 5060 Ti 16GB)に全44層を載せて同じ比較を回した。
ピークVRAMは約4.8GiBで16GBに十分収まり、GPUでもNanbeige4.3-3Bは約59 tok/s、Qwen2.5-3B-Instructは約124 tok/sと、2倍前後の差は変わらなかった。
遅さの原因はCPUではなく、実効44層ぶんの計算量を実行しているアーキテクチャそのものにあると確認できた。

## まとめ

今回のごく小規模な検証(タスク2件、各モデル1回ずつの実行)の範囲では、Nanbeige4.3-3Bは次の点を実機で確認できた。

- 公開から2週間ほどの独自アーキテクチャにもかかわらず、pipの`llama-cpp-python`最新版で追加のビルド作業なしにロードできた。
- ツール呼び出しは構文的に正しいXML形式を安定して返した。
- 自作のバグ修正タスクでは、エッジケースの原因を正しく診断できた(一般的な3B級モデルであるQwen2.5-3B-Instructは誤診断だった)。
- 一方で、ループ型アーキテクチャゆえに実効レイヤー数が多く、生成速度は同クラスの非ループモデルよりおよそ2倍以上遅い。
- Thinkingモードは、小さなトークン予算では思考が発散して回答が完成しないリスクがある。

公式が主張する「41種のベンチマークで4B以下最強」という数値そのものを再現したわけではなく、あくまで自分の環境で動かした2つの小タスクでの観察である。
ただし「小さい重み」と「軽い計算」は別物だという、ループ型Transformerを実際に動かして初めて実感できた注意点は、今後3B級のモデルを選ぶ際の判断材料として記録しておく価値があると感じている。

## 参考

- モデル: https://huggingface.co/Nanbeige/Nanbeige4.3-3B
- GGUF: https://huggingface.co/Nanbeige/Nanbeige4.3-3B-GGUF
- 論文: arXiv:2512.06266
- 比較に使ったモデル: https://huggingface.co/Qwen/Qwen2.5-3B-Instruct-GGUF
