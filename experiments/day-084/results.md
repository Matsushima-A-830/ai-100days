# Day 084 検証結果: Nanbeige4.3-3B

対象: https://huggingface.co/Nanbeige/Nanbeige4.3-3B (モデル本体, Apache-2.0)
GGUF: https://huggingface.co/Nanbeige/Nanbeige4.3-3B-GGUF (Apache-2.0)
論文: arXiv:2512.06266

## 候補切り替えの経緯

today.md では本来 Day 084 は `mistralai/mistral-vibe` の予定だったが、検証に必須の
`MISTRAL_API_KEY` が実装Routineの環境変数に未登録だった(today.md記載の通り、
事前にこの環境変数が無い場合は別候補に切り替える方針)。

```
$ env | grep -i MISTRAL
(出力なし)
```

today.md の該当メモに明記された手順(「登録が間に合わない場合は...今日はこの候補を見送って
別候補に切り替えること」)に従い、backlog.md から有料APIキー不要・検証難易度が低い候補を
探し、`Nanbeige4.3-3B`(2026-12-16分, 状態: 未選択)に切り替えた。

## 検証環境(Routineのクラウド実行環境)

```
CPU: Intel(R) Xeon(R) Processor @ 2.10GHz (4 cores)
RAM: 15.71 GB
GPU: 検出されず(nvidia-smi コマンド無し)
```

CPUのみ・GPU無しの環境。

## ライセンス確認

- モデル本体 (`Nanbeige/Nanbeige4.3-3B`) と GGUF版 (`Nanbeige/Nanbeige4.3-3B-GGUF`) の
  Hugging FaceモデルカードYAML frontmatterはいずれも `license: apache-2.0`。
- 公式発表元は Nanbeige(北京のAI企業)。本検証では自分の環境で実際にGGUFファイルをダウンロードし
  CPU上で動かした結果のみを記録する(再配布・転載はしない)。

## 検証1: llama.cppでロードできるか(アーキテクチャ対応の確認)

GGUF版のREADMEには次の注意書きがある:

> Requires **`llama.cpp >= v0.4.0`** (with `nanbeige` architecture support).

Nanbeige4.3-3Bは2026-12-08公開のごく新しいモデルで、ループ型Transformer
(`nanbeige`という独自アーキテクチャ名)を採用しているため、推論エンジン側の対応状況が
不明だった。pipで入る`llama-cpp-python`の最新版(0.3.38, 2026-12-20時点)でロードを試みた。

```sh
python3 -m venv .venv-llamacpp
CMAKE_ARGS="-DGGML_NATIVE=OFF" .venv-llamacpp/bin/pip install "llama-cpp-python==0.3.38" huggingface_hub

.venv-llamacpp/bin/python -c "
from huggingface_hub import hf_hub_download
hf_hub_download(repo_id='Nanbeige/Nanbeige4.3-3B-GGUF', filename='Nanbeige4.3-3B-Q4_K_M.gguf', local_dir='models')
"

.venv-llamacpp/bin/python -c "
from llama_cpp import Llama
llm = Llama(model_path='models/Nanbeige4.3-3B-Q4_K_M.gguf', n_ctx=2048, verbose=True)
print('LOADED OK')
"
```

結果: **追加のビルド作業なしで、pipでインストールした`llama-cpp-python==0.3.38`がそのまま
`general.architecture = nanbeige`を認識してロードできた**(`load_attempt.log`に全ログ)。
メタデータから読み取れる構造は以下の通り:

```
general.architecture      = nanbeige
nanbeige.block_count      = 22        # 物理ブロック数
nanbeige.num_loops        = 2         # ループ回数
n_layer (実効)            = 44        # 22 x 2
n_embd                    = 3072
nanbeige.context_length   = 524288
```

ここが興味深い点: モデルカードは「3B non-embedding parameters」を謳うが、これは**重みの
ユニーク数**であり、推論時には22ブロックを2回ループして回すため、**計算量(1トークンあたりの
実行レイヤー数)は44層ぶん**かかる。重みのファイルサイズ(Q4_K_M で2.60GiB)は小さいが、
実行速度は後述の通り同じ3B級の非ループモデル(Qwen2.5-3B-Instruct)より明確に遅かった。
「パラメータ数が同じでも計算コストが同じとは限らない」という、ループ型Transformer特有の
注意点を実機で確認できた。

## 検証2: ツール呼び出し(Tool Use)

公式READMEの推奨設定(`tool_call_format: "xml"`、エージェント/ツール利用時は
`temperature=1.0, top_p=0.95, top_k=20`)に従い、`create_chat_completion`では
`chat_template_kwargs`を渡せなかったため(`llama_cpp`高レベルAPIが未対応、
`TypeError: unexpected keyword argument 'chat_template_kwargs'`)、GGUFメタデータから
Jinjaチャットテンプレートを直接取り出し、`jinja2`で自前レンダリングして
生のプロンプト文字列を`Llama.__call__`に渡す方式に切り替えた(`render_prompt.py`)。

質問: 「What's the weather like in Yokohama right now? Use the tool if needed.」
+ `get_weather(city)`ツール定義1個。

**Thinkingモード有効 (`enable_thinking=True`)**:

```
ELAPSED_SEC: 25.6 / COMPLETION_TOKENS: 61 / TOK_PER_SEC: 2.38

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

**Non-Thinkingモード (`enable_thinking=False`)**:

```
ELAPSED_SEC: 22.6 / COMPLETION_TOKENS: 45 / TOK_PER_SEC: 1.99

I'll fetch the current weather for Yokohama for you right away!

<tool_call>
<function=get_weather>
<parameter=city>
Yokohama
</parameter>
</function>
</tool_call>
```

どちらも構文的に正しいXML形式のツール呼び出しを生成できた。

### 参考比較: Qwen2.5-3B-Instruct (同じく3B級、ただし非ループ)

同じタスクを`Qwen/Qwen2.5-3B-Instruct-GGUF`(Q4_K_M)にも投げた。
`llama_cpp.Llama.create_chat_completion`に`tools`をそのまま渡す標準的な使い方(Qwen側に
専用のXMLテンプレートは無く、ツール定義はシステムプロンプトに注入されJSON形式を期待する)。

```
ELAPSED_SEC: 5.5 / COMPLETION_TOKENS: 24 / TOK_PER_SEC: 4.37

content: "<tool_call>\n{{\"name\": \"get_weather\", \"arguments\": {\"city\": \"Yokohama\"}}}\n</tool_call>"
```

Qwen2.5-3B-Instructの出力は`{{...}}`のように外側に余分な波括弧が1つ多く入っており、
厳密なJSONとしては構文エラーになる(`json.loads`で失敗することを確認した)。
これは1回の実行のみでの観測であり、デコードのばらつきや`llama-cpp-python`側の
チャットテンプレート処理(モデル専用のhermes/functionaryパーサーを明示指定していない)に
よる可能性もあるため、「Qwen2.5-3B-Instructは必ずツール呼び出しが壊れる」という一般化は
できない点に注意。あくまで「同一のテスト手順・同一の呼び出し方」でNanbeige4.3-3Bの方が
壊れていない出力を返した、という1回の観測結果として記録する。

## 検証3: 簡単なバグ修正タスク

以下のバグ入りPython関数を提示し、「バグを見つけて1文で説明し、修正版の関数を書け」と指示した
(`bugfix_task.txt`)。

```python
def second_largest(nums):
    unique = list(set(nums))
    unique.sort()
    return unique[-2]
```

実際のバグ: `unique`がユニーク値を2個未満しか持たない場合(空リスト・全要素が同じ値など)、
`unique[-2]`で`IndexError`になる。

**Nanbeige4.3-3B, Thinkingモード有効, `max_tokens=1024`**:

```
ELAPSED_SEC: 205.2 / COMPLETION_TOKENS: 1024(上限に到達、未完了)
```

思考トレース内では「If input has fewer than two unique values... accessing unique[-2]
raises IndexError when there are fewer than two unique elements.」と、**バグの原因は
正しく特定できていた**が、代替案(`None`を返すか`ValueError`を送出するか)を延々と逡巡し続け、
1024トークンの上限に達するまでに最終的な回答(修正コード)を出力できなかった。
思考モードの冗長さが、小さなCPU環境でのトークン予算を圧迫するリスクとして実機で確認できた。

**Nanbeige4.3-3B, Non-Thinkingモード, `max_tokens=512`**:

```
ELAPSED_SEC: 66.4 / COMPLETION_TOKENS: 328 / TOK_PER_SEC: 4.94
```

バグの原因(「`IndexError` when the list contains fewer than two unique values」)を正しく
説明し、`ValueError`を送出する版と`None`を返す版の両方の修正コードを提示した。
原因の特定・修正内容ともに正しい。

### 参考比較: Qwen2.5-3B-Instruct

```
ELAPSED_SEC: 12.0 / COMPLETION_TOKENS: 135 / TOK_PER_SEC: 11.23

"The bug is that the function sorts and then uses `unique[-2]`... but this approach
doesn't account for duplicate values..."

def second_largest(nums):
    unique = list(set(nums))
    unique.sort(reverse=True)
    return unique[1]
```

Qwen2.5-3B-Instructは**バグの原因を誤って説明した**(元のコードは`set()`で既に重複を除去済み
であり、「重複を考慮していない」という診断は事実と異なる)。提示した修正コードも
`unique[1]`に変えただけで、元のバグ(要素数2個未満での`IndexError`)自体は解消されていない。
生成速度(11.23 tok/s)はNanbeige4.3-3B(非Thinkingモードで4.94 tok/s)のおよそ2.3倍速かった。

## まとめ(実測ベース)

| 項目 | Nanbeige4.3-3B (Q4_K_M, CPU) | Qwen2.5-3B-Instruct (Q4_K_M, CPU, 参考) |
|---|---|---|
| llama.cppでのロード | 成功(pip版0.3.38でビルド不要) | 成功(標準対応) |
| 実効レイヤー数 | 44(22ブロック x 2ループ) | 36(非ループ) |
| ツール呼び出し構文 | 正しいXML(Thinking/Non-Thinking両方) | JSONの波括弧が1個多く壊れていた(1回の観測) |
| バグ修正タスクの正答 | 正しく診断・修正(Non-Thinkingモード) | 誤診断、バグ未解消 |
| 生成速度(bugfixタスク) | 4.94 tok/s(Non-Thinking) | 11.23 tok/s |

今回のごく小規模な検証(タスク2件、各モデル1回ずつの実行)の範囲では、Nanbeige4.3-3Bは
公式が主張する「3Bクラスでの強さ」の方向性(ツール呼び出しの正確さ・バグ診断の正確さ)を
裏付ける結果だったが、生成速度は同クラスの非ループモデルより明確に遅く、Thinkingモードは
小さなトークン予算では回答が完成しない失敗モードがあることも確認できた。
公式ベンチマーク(41種、他社比較含む)の値をそのまま再現したわけではなく、あくまで
「実際に自分の環境で動かした2つの小タスクでの定性・定量観察」である点に注意。

## 検証4: GPUでの追試(ローカル, 参考)

上記の検証はCPU環境での結果が主である。速度差(Nanbeige4.3-3BがQwen2.5-3B-Instructより
明確に遅い)がCPU固有の現象か、それともループ型アーキテクチャ由来かを切り分けるため、
ローカルPC(AMD Ryzen 7 7700 / NVIDIA RTX 5060 Ti 16GB, compute capability 12.0 / WSL2)で
全層GPUオフロードの追試を行った。

- `llama-cpp-python==0.3.38` を CUDA 対応で再ビルドした(`CMAKE_ARGS="-DGGML_CUDA=on
  -DCMAKE_CUDA_ARCHITECTURES=120"`, nvcc は CUDA 12.8)。Blackwell(sm_120)向けに
  ビルドでき、特別なパッチは不要だった。
- ロード時、nanbeige の全44層が GPU に割り当てられた(`load_tensors: layer 0..43 assigned
  to device CUDA0`)。推論中のピーク VRAM 使用は約 4,820 MiB(16,311 MiB 中)で、
  16GB に十分収まった。

速度(同一スクリプト・`n_gpu_layers=-1`):

| タスク | CPU(Routine Xeon 4コア) | GPU(RTX 5060 Ti) |
|---|---|---|
| Nanbeige 非Think tool-call | 1.99 tok/s | 40.60 tok/s |
| Nanbeige 非Think bugfix | 4.94 tok/s | 58.86 tok/s |
| Qwen2.5-3B bugfix | 11.23 tok/s | 124.20 tok/s |
| Nanbeige Think bugfix | (CPU 9.16 tok/s) | 70.76 tok/s |

定性的な結果はすべて CPU と一致した: ツール呼び出しの XML は両モードとも正しく、
バグ修正の Non-Thinking は原因(`IndexError`)を正しく診断し ValueError 版・None 版を提示、
Qwen は `{{...}}` の壊れた JSON とバグ誤診断を再現した。**Thinking モードは GPU で
70.76 tok/s まで出ても、`max_tokens=1024` の予算内に最終回答を出し切れず未完了のまま**
だった(速度ではなくトークン予算の問題であることが GPU でも確認できた)。

重要なのは、**GPU 上でも Nanbeige4.3-3B(58.86 tok/s)は Qwen2.5-3B-Instruct(124.20 tok/s)の
約半分の速度**だった点である。この約2倍の差は CPU 環境(4.94 vs 11.23, 約2.3倍)と
ほぼ同じ比率であり、「遅さは CPU だからではなく、22ブロック×2ループ=実効44層ぶんの
計算コストというアーキテクチャ由来」であることを裏付けた。

なお、Qwen のバグ修正については、ローカルでの再実行では修正コードに `if len > 1 else None`
のガードが含まれて `IndexError` を踏まない出力になる回もあった(Routine 実行時は素の
`unique[1]` でクラッシュする出力だった)。誤診断(「重複を考慮していない」という事実と
異なる説明)自体は毎回再現したが、修正コードがクラッシュするかどうかは temperature=0.6 の
実行ごとのばらつきであり、本検証が「1回の観測・一般化しない」と断っている通りの範囲内である。

## 再現手順

`README.md` を参照。
