# Day 066 結果: Freehandのbashツール呼び出しは、無料のローカルモデル4構成すべてで一度も成功しなかった

検証対象: [Freehand](https://github.com/microsoft/FreeHand)(MIT、Microsoft Research)。
論文: [arXiv:2612.02442](https://arxiv.org/abs/2612.02442)。
Hugging Face Daily Papers 2026-12-02時点1位・139 upvote。

## 1. インストールは素直に成功した

`curl -LsSf https://raw.githubusercontent.com/microsoft/FreeHand/main/install.sh | sh`で、
uvが自動導入され、`freehand`コマンドが使える状態になった。ここは特に詰まるところはなかった
(詳細ログ: [`logs/01-install.log`](./logs/01-install.log))。

## 2. today.mdの前提を訂正: `freehand login anthropic` はClaude.aiのOAuthログインではない

today.mdでは「`freehand login anthropic`でClaude.aiアカウントのOAuthログインのみを試す」という
計画だったが、実際に`freehand login --help`を確認すると、ヘルプ文に明記されている通り
**`anthropic`・`openai`はいずれも「APIキーを求める(ask for an API key)」**、つまり有料APIキーを
その場で貼り付ける方式であり、Claude.aiサブスクリプション経由のOAuthではない。
OAuthでブラウザ認証するのは引数無しの`freehand login`(デフォルトの`chatgpt`)だけで、これは
OpenAIのChatGPT Plus/Proプランに紐づく。`--no-browser`付きで試すと認証URLは表示されたが、
このRoutine実行環境にはブラウザもChatGPTアカウントも無いため、15秒のタイムアウトまで応答待ちで
停止するだけだった(詳細: [`logs/02-login-reality-check.log`](./logs/02-login-reality-check.log))。

つまり3つのログイン手段は:

| 手段 | 実体 | このRoutine環境で使えるか |
|---|---|---|
| `freehand login`(デフォルト、chatgpt) | ブラウザでのOAuth、ChatGPT Plus/Proプラン必須 | 不可(ブラウザ・アカウント無し) |
| `freehand login openai` | 有料OpenAI APIキーの貼り付け | 不可(本チャレンジの方針で新規有料キー不可) |
| `freehand login anthropic` | 有料Anthropic APIキーの貼り付け | 不可(同上) |

本チャレンジの方針(有料APIキー必須の候補は選ばない)により、この3つはいずれも使わなかった。

## 3. 方針転換: 完全無料のローカルOSSモデルで動かす

Freehandは`--provider openai-chat --api-base <url>`で、OpenAI互換のChat Completions API
全般を宛先にできる(ヘルプ文: "any OpenAI-compatible Chat Completions service")。
これを使い、`llama-cpp-python`のOpenAI互換サーバーをローカルに立て、Hugging Faceから
取得した無料のGGUFモデルを食わせることで、**有料APIキー・ブラウザ認証のいずれも使わずに**
Freehandを実際に動かすところまでは到達できた([`logs/04-local-model-setup.log`](./logs/04-local-model-setup.log))。

`freehand doctor`(API呼び出し無しのオフライン自己診断)はgit・shell・proxy・tools・diskすべてに
チェックが付き、インストール自体は健全であることを確認した([`logs/03-freehand-doctor.log`](./logs/03-freehand-doctor.log))。

## 4. 本題: bashツール呼び出しが、試した4構成すべてで一度も成功しなかった

Freehandの設計は極端にシンプルで、モデルに渡されるツールは**`bash`ただ1つ**。
`freehand trace`で実際に送られたsystem promptとtools定義を確認すると、論文の説明通り
「タイムアウトの長さやコンテキストの刈り込み方法も含め、何も決めてやらない」という内容が
そのまま書かれていた([`logs/07-trace-system-prompt-and-tools.json`](./logs/07-trace-system-prompt-and-tools.json))。

> You are a coding agent. You run inside a minimal framework: one loop that sends this
> conversation to you, executes the tools you call, and appends their results. Nothing
> else is decided for you. [...] After each turn the framework appends one line with the
> turn number, the current context size, tokens and cost so far, and elapsed time.

この「bashツールを呼べるかどうか」こそがFreehandの設計が機能する大前提になる。
`experiments/day-066/fixture/`に仕込んだ1行バグ(`add.py`の`a - b`→本来`a + b`、
`test_add.py`で検出できる)の修正タスクを使い、無料で手に入るモデルを4構成試した。

| # | モデル(ライセンス) | 配信方法 | 結果 |
|---|---|---|---|
| 1 | Qwen2.5-0.5B-Instruct GGUF(Apache-2.0) | `--chat_format qwen`(llama-cpp-python既定) | **tool_calls=0**。モデルはフレームワークが付加したメーター行とタスク文をそのまま「返答」として出力し、bashを一度も呼ばなかった |
| 2 | Qwen2.5-3B-Instruct GGUF(Apache-2.0) | `--chat_format chatml-function-calling`(llama-cpp-python汎用ハンドラ) | **tool_calls=0**。`ls`の使い方を平文で説明するだけだった |
| 3 | Qwen2.5-3B-Instruct GGUF(Apache-2.0) | GGUF内蔵のJinjaテンプレート(Qwen独自の`<tool_call>`XML形式) | **tool_calls=0だが最も近づいた**。`<tool_call>{{"name": "bash", ...}}</tool_call>`を出力したが、JSON部分が`{{`/`}}`という二重波括弧で壊れており、構造化されたtool_callとして解釈されなかった |
| 4 | Hermes-2-Pro-Llama-3-8B GGUF(Llama 3ライセンス、関数呼び出し特化でチューニング済みと説明されているモデル) | `--chat_format chatml-function-calling`、`tool_choice`明示あり/無し両方試行 | **tool_calls=0**。しかも`prompt_tokens`が20〜22と小さすぎ、tools定義そのものがプロンプトに注入されていなかった可能性が高い(Freehand・Hermesどちらの問題でもなく、このローカル配信スタック=llama-cpp-pythonの関数呼び出しハンドラ側の制約と見られる) |

詳細な生の出力(curlでの直接確認を含む)は
[`logs/08-tool-call-root-cause.log`](./logs/08-tool-call-root-cause.log)、
実際のタスク実行ログ(モデル1)は
[`logs/06-task-run-qwen05b.log`](./logs/06-task-run-qwen05b.log)、
`freehand check`の出力(モデル1・2)は
[`logs/05-freehand-check-qwen05b.log`](./logs/05-freehand-check-qwen05b.log)にそのまま置いている。

## 5. 結論

4構成すべてで、Freehandの唯一の実行手段である`bash`ツール呼び出しが一度も成功しなかった。
論文の著者ら自身が述べる「モデルが弱いと既存の(手厚く設計された)ハーネスの方が勝る」という
限界を、本検証ではより手前の、機械的なレベルで追認した形になる。つまり「弱いモデルだと判断の質が
落ちる」という以前に、**この設計が成り立つための唯一の前提条件(構造化されたtool callを安定して
出せること)自体が、無料で手に入るモデル×ローカル配信という組み合わせでは満たされなかった**。

構成3(Qwen2.5-3B、ネイティブテンプレート)が最も惜しく、`<tool_call>`タグまでは正しく出力できていた
ことから、モデル自体の意図は概ね合っていた可能性がある。JSONの二重波括弧というごく小さな崩れが
全体を無効にしていた点は、サーバー側のバグかモデルの生成揺れかを本検証だけでは切り分けられていない。

## 6. 本検証のスコープについて(検証に直接関係する制約として明記)

論文の主な主張(GPT-5・Claude・Gemini級のフロンティアモデル3ファミリーでの5分野ベンチマーク比較、
Freehandが既存ハーネスを平均5.1ポイント上回りコスト49%減)は、本チャレンジの方針
(有料APIキー必須の候補を選ばない)により検証していない。これは当チャレンジの運用方針という、
Routine環境固有の制約ではなく最初から分かっている制約であり、推測で埋めることはしていない。
本検証で分かったのは、その前段にある「無料のローカルモデルだけでFreehandの土台(bashツール呼び出し)
自体が機能するか」という、より手前の、別の問いに対する答えである。
