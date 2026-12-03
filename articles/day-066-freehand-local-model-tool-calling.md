---
title: "「設定を減らすほど強くなる」エージェントハーネスFreehandを無料のローカルモデルで動かしてみた"
emoji: "🪓"
type: "tech"
topics: ["ai", "llm", "agent", "localllm", "opensource"]
published: false
---

Microsoft Researchから、コーディングエージェントの「ハーネス」(モデルの周りを固める足場)についての論文が出ていた。
[Freehand: The Bitter Lesson Comes to Agent Harnesses](https://arxiv.org/abs/2612.02442)(arXiv:2612.02442)。
実装は[microsoft/FreeHand](https://github.com/microsoft/FreeHand)としてMIT Licenseで公開されている。

タイトルの通り、主張が挑戦的だ。
Codex・Claude Code・Gemini CLIのような既存のコーディングエージェントは、プロンプト・ツール定義・タイムアウトの長さ・コンテキストを圧縮するタイミングなどを事前に細かく決め込んでいる。
Freehandはそれを全部やめ、モデルに**bashツール1つとメモリ、コスト・トークン・経過時間を示す「メーター」だけ**を渡し、残りの判断(タイムアウトをどう設定するか、履歴をいつ・どう刈り込むか)をすべてモデル自身に委ねる。
著者らは5分野・3つのフロンティアモデルファミリーの11設定すべてで既存の自社ハーネスを平均5.1ポイント上回り、コストは49%低いと報告している。
ただし同時に、**より弱い(下位ティアの)モデルでは既存のハーネスの方が勝る**と自ら明記しており、結論は「モデルが強くなるほど、最良のハーネスは何も決めないハーネスである」というものだ。

筆者はこの逆説的な主張を実際に手元で動かして確かめたくなった。
本チャレンジには「有料APIキーが必須の候補は(当面)選ばない」という方針があるため、GPT-5やClaude、Geminiのようなフロンティアモデルで論文の主張そのものを再現することはできない。
そこで問いを一段手前にずらした。
**Freehandが機能するための唯一の前提である「bashツールの呼び出し」は、無料で手に入るローカルモデルで成立するのか。そして、成立したとして、小さなバグを直せるのか。**

結論を先に書くと、最初に使ったローカル配信ソフト(llama-cpp-python)ではbashツール呼び出しが4構成すべてで一度も成立しなかった。
ところが同じQwen2.5-3Bの重みをollamaで配信すると、bashツールは普通に呼ばれた。
失敗の原因はモデルではなく、モデルとFreehandの間に挟まる配信側にあった。

## インストールは問題なかった

```bash
$ curl -LsSf https://raw.githubusercontent.com/microsoft/FreeHand/main/install.sh | sh
...
Installed 1 executable: freehand

$ freehand --version
freehand 0.1.0
```

uvが自動で導入され、`freehand`コマンドが使える状態になった。
ここで詰まることはなかった。

## 最初の勘違い: `freehand login anthropic` はClaude.aiのOAuthログインではない

検証を始める前、筆者は「`freehand login anthropic`はClaude.aiの既存契約を使ったOAuthログインかもしれない」と考えていた。
もしそうなら、新規の有料APIキーを増やさずに済む。
実際に`freehand login --help`を見ると、そうではないとはっきり書かれていた。

```
$ freehand login --help
usage: freehand login [-h] [--key-env NAME] [--default] [--new-account]
                      [--port PORT] [--no-browser]
                      [{chatgpt,openai,anthropic,openrouter,gemini,...}]
...
                        chatgpt (the default) signs in through the browser;
                        openai and anthropic ask for an API key
```

`openai`と`anthropic`はどちらも「APIキーを求める(ask for an API key)」、つまり有料のAPIキーをその場で貼り付ける方式だった。
ブラウザ経由のOAuthになるのは引数無しの`freehand login`(既定の`chatgpt`)だけで、これはOpenAIのChatGPT Plus/Proプランに紐づくものであり、Claude.aiのサブスクリプションとは無関係だった。

本チャレンジの方針に従い、この3つのログイン手段(有料キー2つ・有料プランのOAuth1つ)はいずれも使わなかった。

## 方針転換: 無料のローカルモデルをOpenAI互換APIで渡す

`freehand --help`を読み進めると、`--provider openai-chat --api-base <url>`で、OpenAI互換のChat Completions APIを話すサービス全般を宛先にできることが分かった。
これを使えば、有料APIキーもブラウザ認証も使わずにFreehandを実際に動かせる。

最初に、`llama-cpp-python`のOpenAI互換サーバーを立て、Hugging Faceから取得した無料のGGUFモデルをつないだ。

```bash
$ python3 -m venv .venv-llm && .venv-llm/bin/pip install "llama-cpp-python[server]" huggingface_hub
$ .venv-llm/bin/python -c "
from huggingface_hub import hf_hub_download
print(hf_hub_download('Qwen/Qwen2.5-3B-Instruct-GGUF', 'qwen2.5-3b-instruct-q4_k_m.gguf'))
"
$ .venv-llm/bin/python -m llama_cpp.server --model <上のパス> --host 127.0.0.1 --port 8812 \
    --n_ctx 8192 --chat_format chatml-function-calling &
```

`freehand doctor`(API呼び出し無しのオフライン自己診断)は、認証情報が未設定であること以外はすべて問題無しだった。

## llama-cpp-pythonでは、bashツール呼び出しが4構成すべてで成立しなかった

Freehandの設計は極端にシンプルで、モデルに渡されるツールは**`bash`ただ1つ**。
`freehand trace`で実際に送られたsystem promptを確認すると、論文が説明する通りの内容がそのまま書かれていた。

```
You are a coding agent. You run inside a minimal framework: one loop that sends this
conversation to you, executes the tools you call, and appends their results. Nothing
else is decided for you. [...] After each turn the framework appends one line with the
turn number, the current context size, tokens and cost so far, and elapsed time.
```

このbashツールを安定して呼べるかどうかが、設計全体の大前提になる。
`add.py`に1行バグ(`return a - b`、本来は`a + b`)を仕込み、それを検出するpytestと一緒に与えて、llama-cpp-python経由で4構成を試した。

| # | モデル(ライセンス) | llama-cpp-pythonでの配信方法 | 結果 |
|---|---|---|---|
| 1 | Qwen2.5-0.5B-Instruct(Apache-2.0) | `--chat_format qwen` | tool_calls=**0**。フレームワークが付加したメーター行とタスク文をそのまま「返答」として出力するだけだった |
| 2 | Qwen2.5-3B-Instruct(Apache-2.0) | `--chat_format chatml-function-calling` | tool_calls=**0**。`ls`の使い方を平文で説明するだけだった |
| 3 | Qwen2.5-3B-Instruct(Apache-2.0) | GGUFに埋め込まれたチャットテンプレート | tool_calls=**0**。`<tool_call>{{"name": "bash", ...}}</tool_call>`は出力したが、JSON部分が`{{`/`}}`という二重波括弧で壊れていた |
| 4 | Hermes-2-Pro-Llama-3-8B(関数呼び出し特化でチューニング済みと説明されているモデル) | `--chat_format chatml-function-calling` | tool_calls=**0**。平文の説明か空の返答だけで、`prompt_tokens`は20前後だった |

ここだけを見ると「無料のローカルモデルではFreehandの前提が成り立たない」と結論したくなる。
しかし、構成2と3のログには、モデルではなく配信側を疑うべき手がかりが残っていた。

## 原因はモデルではなく配信側だった

手がかりの1つ目は、構成2の`prompt_tokens`である。
bashツールの定義を付けて直接リクエストを送ると、llama-cpp-python(0.3.38)の`chatml-function-calling`では`prompt_tokens`が19しかなかった。
ツール定義を含むプロンプトが19トークンに収まるはずはなく、ツール定義そのものがモデルに渡っていない。

```
=== llama-cpp-python 0.3.38, Qwen2.5-3B-Instruct q4_k_m, --chat_format chatml-function-calling
content: "To list the files in your current directory using bash, you can use the `ls` command. ..."
tool_calls: None
usage: {'prompt_tokens': 19, 'completion_tokens': 200, 'total_tokens': 219}
```

手がかりの2つ目は、構成3の二重波括弧である。
GGUFに埋め込まれたチャットテンプレートを読み出すと、ツール呼び出しの書き方を示す例そのものが二重波括弧で書かれていた。

```
For each function call, return a json object with function name and arguments within <tool_call></tool_call> XML tags:
<tool_call>
{{\"name\": <function-name>, \"arguments\": <args-json-object>}}
</tool_call>
```

この部分はJinjaの文字列リテラルの中にあるため、`{{`はそのまま2文字の波括弧としてプロンプトに入る。
モデルは見せられた例の通りに二重波括弧で出力しただけで、llama-cpp-pythonはそれを構造化された`tool_calls`に変換せず、平文の`content`として返していた。

同じ問いを、同じQwen2.5-3B-Instruct(Q4_K_M)をollama(0.35.1)で配信して投げると、結果ははっきり変わった。
ollamaのテンプレートでは例が`{"name": <function-name>, ...}`という一重の波括弧で書かれており、モデルの出力は構造化された`tool_calls`として返ってきた。

```
=== ollama 0.35.1, qwen2.5:3b-instruct (Q4_K_M)
content: ''
tool_calls: [{'id': 'call_5efsj0k2', 'index': 0, 'type': 'function', 'function': {'name': 'bash', 'arguments': '{"command":"ls"}'}}]
usage: {'prompt_tokens': 152, ...}
```

構成2と3の結果(`prompt_tokens`が19であること、二重波括弧の出力)は、ローカルPCでllama-cpp-python 0.3.38と同じGGUFを使って再実行しても同じだった。

## ollamaでは、3B以上のQwen2.5がbashツールを呼び、バグを直した

ollamaに向けて、Qwen2.5-Instructの0.5B・3B・7B・14B(いずれもQ4_K_M)で`freehand check`と同じバグ修正タスクを実行した。
LLMの出力は回ごとに揺れるので、タスクは各モデル3回ずつ実行した。

```bash
$ freehand check --provider openai-chat --api-base http://127.0.0.1:11434/v1 \
    --api-key-env FREEHAND_DUMMY_KEY --model qwen2.5:7b-instruct
Freehand 0.1.0 check: openai-chat at http://127.0.0.1:11434/v1
  ✓ agent run: status done after 2 model calls
  ✓ streaming: 2 completed responses, 20 events
  ✓ function tool call (bash) accepted and executed
  ✓ multi-turn tool + status round trip accepted (2 model calls)
All checks passed.
```

| モデル(ollama) | `freehand check`のbash呼び出し | タスク3回で実行されたbash呼び出し | バグが直ってpytestが通った回数 |
|---|---|---|---|
| Qwen2.5-0.5B-Instruct | ✗ | 0 / 0 / 0 | 0 / 3 |
| Qwen2.5-3B-Instruct | ✓ | 2 / 1 / 1 | 1 / 3 |
| Qwen2.5-7B-Instruct | ✓ | 4 / 5 / 5 | 2 / 3 |
| Qwen2.5-14B-Instruct | ✓ | 4 / 5 / 3 | 2 / 3 |

14Bモデルが成功した回(2回目)のbash呼び出しは、次のように素直なものだった。

```
TOOL bash: {"timeout_s": 300, "command": "python3 -m pytest -q"}
  RESULT: E       assert -1 == 5
TOOL bash: {"command": "cat add.py", "timeout_s": 30}
TOOL bash: {"command": "sed -i 's/return a - b/return a + b/' add.py && python3 -m pytest -q", "timeout_s": 300}
  RESULT: 1 passed in 0.00s
```

`timeout_s`(コマンドのタイムアウト秒数)は、Freehandが決めた値ではなく、モデルが呼び出しごとに自分で付けたものである。
ファイルを読むだけの`cat`には30秒、テストの実行には300秒と、論文が言う「タイムアウトの長さもモデルに任せる」設計が、14Bのローカルモデルでもそのまま機能していた。

失敗した回にも、モデルの大きさごとの特徴があった。
0.5Bは3回ともbashを有効な形で呼べず、1回は「テストは成功した」と実際には実行していない結果を報告した。
3Bが直せた1回は、`add.py`を`def add(x, y):print(x, y);return x+y`という1行で丸ごと上書きし、テストを再実行しないまま「通った」と報告していた。
7Bと14Bの失敗は、bash経由で`vim`や`nano`のような対話型エディタを開こうとして編集できなかったり、存在しない`calculator.py`に書き込んだりするものだった。
7Bでは、表の3回とは別に実行した2回で、bashが1度も実行されなかった。
1回は引数を`{"command": {"command": ...}}`と入れ子にしてしまい、4回の呼び出しがすべて「引数が不正」として実行されなかった。
もう1回は`portun`という無関係な語に続けてツール呼び出しのJSONを平文で書いてしまい、ollamaもそれを構造化された呼び出しには変換しなかった。
配信側を変えれば呼び出しが成立するようになるとはいえ、7Bでも毎回安定するわけではない。

## 分かったこと

- llama-cpp-python経由でbashツール呼び出しが成立しなかったのは、モデルの能力ではなく配信側の問題だった。`chatml-function-calling`ではツール定義がプロンプトに入っておらず、GGUF内蔵テンプレートでは例の二重波括弧をモデルがそのまま真似ていた。
- 同じQwen2.5-3Bの重みでも、ollamaで配信すればbashツールは呼ばれた。無料のローカルモデルでも、Freehandの前提である構造化されたツール呼び出しは成立する。
- その上で、ツールを呼べることとタスクをやり遂げることは別だった。0.5Bはツールを呼べず、3Bは呼べても検証を飛ばし、7B・14Bでも3回に1回は対話型エディタなどでつまずいた。「何も決めてやらない」設計では、エディタの選び方や結果の確かめ方までモデル任せになり、そこで弱いモデルの差が出る。これは論文の「弱いモデルでは既存のハーネスの方が勝る」という記述と同じ方向である。

なお、論文の本来の主張(フロンティアモデルでの5分野ベンチマーク比較)は、本チャレンジの方針(有料APIキー必須の候補を選ばない)により検証していない。
本検証はその手前にある、無料のローカルモデルでFreehandがどこまで動くかについての確認である。

## 出典・ライセンス

- [microsoft/FreeHand](https://github.com/microsoft/FreeHand)(MIT License)
- 論文: [Freehand: The Bitter Lesson Comes to Agent Harnesses](https://arxiv.org/abs/2612.02442)(arXiv:2612.02442、Microsoft Research)
- [Qwen2.5-0.5B/3B-Instruct-GGUF](https://huggingface.co/Qwen/Qwen2.5-3B-Instruct-GGUF)、ollamaの`qwen2.5`(Apache-2.0、Qwen Team/Alibaba Cloud)
- [Hermes-2-Pro-Llama-3-8B-GGUF](https://huggingface.co/NousResearch/Hermes-2-Pro-Llama-3-8B-GGUF)(NousResearch、Llama 3 License)
- [llama-cpp-python](https://github.com/abetlen/llama-cpp-python)(MIT License)
- [ollama](https://github.com/ollama/ollama)(MIT License)

実験コード・生ログ一式は `experiments/day-066/` に置いている。
