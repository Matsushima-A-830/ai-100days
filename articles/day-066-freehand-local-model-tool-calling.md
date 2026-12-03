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
**Freehandが機能するための唯一の前提である「bashツールの呼び出し」自体は、無料で手に入るローカルモデルで成立するのか。**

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
`--no-browser`を付けて試すと認証URLは表示されたが、筆者が検証したRoutine実行環境にはブラウザもChatGPTアカウントも無く、応答を待つだけで進まなかった。

本チャレンジの方針に従い、この3つのログイン手段(有料キー2つ・ブラウザOAuth1つ)はいずれも使わなかった。

## 方針転換: 完全無料のローカルOSSモデルで動かす

`freehand --help`を読み進めると、`--provider openai-chat --api-base <url>`で、OpenAI互換のChat Completions APIを話すサービス全般を宛先にできることが分かった。
これを使えば、有料APIキーもブラウザ認証も使わずにFreehandを実際に動かせる。

ローカルに`llama-cpp-python`のOpenAI互換サーバーを立て、Hugging Faceから取得した無料のGGUFモデルを食わせた。

```bash
$ python3 -m venv .venv-llm && .venv-llm/bin/pip install "llama-cpp-python[server]" huggingface_hub
$ .venv-llm/bin/python -c "
from huggingface_hub import hf_hub_download
print(hf_hub_download('Qwen/Qwen2.5-0.5B-Instruct-GGUF', 'qwen2.5-0.5b-instruct-q4_k_m.gguf'))
"
$ .venv-llm/bin/python -m llama_cpp.server --model <上のパス> --host 127.0.0.1 --port 8811 \
    --n_ctx 4096 --chat_format qwen &
$ curl -s http://127.0.0.1:8811/v1/models
{"object":"list","data":[{"id":".../qwen2.5-0.5b-instruct-q4_k_m.gguf", ...}]}
```

ここまでは順調だった。
`freehand doctor`(API呼び出し無しのオフライン自己診断)もすべて green だった。

## 本題: bashツール呼び出しが、試した4構成すべてで一度も成功しなかった

Freehandの設計は極端にシンプルで、モデルに渡されるツールは**`bash`ただ1つ**。
`freehand trace`で実際に送られたsystem promptを確認すると、論文が説明する通りの内容がそのまま書かれていた。

```
You are a coding agent. You run inside a minimal framework: one loop that sends this
conversation to you, executes the tools you call, and appends their results. Nothing
else is decided for you. [...] After each turn the framework appends one line with the
turn number, the current context size, tokens and cost so far, and elapsed time.
```

このbashツールを安定して呼べるかどうかが、設計全体の大前提になる。
`add.py`に1行バグ(`return a - b`、本来は`a + b`)を仕込み、それを検出するpytestと一緒に与えて、無料で手に入るモデルを4構成試した。

| # | モデル(ライセンス) | 配信方法 | 結果 |
|---|---|---|---|
| 1 | Qwen2.5-0.5B-Instruct(Apache-2.0) | 既定(`--chat_format qwen`) | tool_calls=**0**。フレームワークが付加したメーター行とタスク文をそのまま「返答」として出力するだけだった |
| 2 | Qwen2.5-3B-Instruct(Apache-2.0) | 汎用の`chatml-function-calling`ハンドラ | tool_calls=**0**。`ls`の使い方を平文で説明するだけだった |
| 3 | Qwen2.5-3B-Instruct(Apache-2.0) | モデル内蔵のテンプレート(Qwen独自の`<tool_call>`XML形式) | tool_calls=**0だが最も近づいた**。`<tool_call>{{"name": "bash", ...}}</tool_call>`は出力したが、JSON部分が`{{`/`}}`という二重波括弧で壊れていた |
| 4 | Hermes-2-Pro-Llama-3-8B(関数呼び出し特化でチューニング済みと説明されているモデル) | `chatml-function-calling`、`tool_choice`指定あり/無し | tool_calls=**0**。`prompt_tokens`が20前後と小さすぎ、tools定義自体がプロンプトに渡っていない可能性が高い |

実際の0.5Bモデルでのタスク実行結果は次の通り。
モデルは何も壊さなかったが、何もしなかった。

```json
{"type": "result", "status": "done",
 "usage": {"model_calls": 1, "tool_calls": 0, "input_tokens": 0, "output_tokens": 0, "cost_usd": 0.0}}
```

```bash
$ cat add.py   # 実行後、1文字も変わっていない
def add(a, b):
    return a - b  # BUG: should be a + b
```

4構成すべてで、Freehandの唯一の実行手段であるbashツール呼び出しが一度も成功しなかった。
最も惜しかったのは構成3(Qwen2.5-3B、モデル内蔵テンプレート)で、`<tool_call>`タグまでは正しく出力できていた。
崩れていたのはJSON部分のごく小さな二重波括弧だけで、モデル側の意図自体は概ね合っていたように見える。
これがモデルの生成揺れなのか、配信側(llama-cpp-python)のバグなのかは、本検証の範囲では切り分けられていない。

## 分かったこと

論文の著者ら自身が述べる「モデルが弱いと既存の(手厚く設計された)ハーネスの方が勝る」という限界を、本検証ではさらに手前の、機械的なレベルで追認した形になった。
「弱いモデルだと判断の質が落ちる」という以前に、**この設計が成り立つための唯一の前提条件(構造化されたtool callを安定して出せること)自体が、無料で手に入るモデル×ローカル配信という組み合わせでは満たされなかった**。
Freehandが悪いわけでもモデルが悪いわけでもなく、「bashツール1つに全部を委ねる」という潔い設計は、それを受け取る側の関数呼び出し能力が一定水準に達していることを暗黙に前提にしている、ということを身をもって確認した形になる。

なお、論文の本来の主張(フロンティアモデルでの5分野ベンチマーク比較)は、本チャレンジの方針(有料APIキー必須の候補を選ばない)により検証していない。
これは当チャレンジの運用方針によるもので、検証環境固有の制約ではない。
本検証はその手前にある、より基礎的な前提条件についての確認である。

## 出典・ライセンス

- [microsoft/FreeHand](https://github.com/microsoft/FreeHand)(MIT License)
- 論文: [Freehand: The Bitter Lesson Comes to Agent Harnesses](https://arxiv.org/abs/2612.02442)(arXiv:2612.02442、Microsoft Research)
- [Qwen2.5-0.5B/3B-Instruct-GGUF](https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF)(Apache-2.0、Qwen Team/Alibaba Cloud)
- [Hermes-2-Pro-Llama-3-8B-GGUF](https://huggingface.co/NousResearch/Hermes-2-Pro-Llama-3-8B-GGUF)(NousResearch、Llama 3 License)
- [llama-cpp-python](https://github.com/abetlen/llama-cpp-python)(MIT License)

実験コード・生ログ一式は `experiments/day-066/` に置いている。
