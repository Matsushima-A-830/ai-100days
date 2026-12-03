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

## ローカル検証(人間のPC、2026-12-03)

環境: WSL2(16コア、RTX 5060 Ti)、Freehand 0.1.0(PRと同じコミット `890235e`)、ollama 0.35.1、llama-cpp-python 0.3.38。
Freehandは`HOME`をスクラッチディレクトリに向けて実行した(`~/.freehand`の汚染防止)。
ログ・トレースは[`local/`](./local/)以下(ユーザー名・パスは`<scratch>`/`~`に置換済み)。

### L-1. llama-cpp-pythonでの失敗は再現した

Qwen2.5-3B-Instruct q4_k_m GGUF(PRと同じファイル)で、PRの構成2・3をそのまま再現した([`local/logs/04-llama-cpp-vs-ollama-3b.log`](./local/logs/04-llama-cpp-vs-ollama-3b.log))。

- `--chat_format chatml-function-calling`: `tool_calls=None`、平文で`ls`を説明、**`prompt_tokens=19`**。`freehand check`のbash項目は✗。
- チャットテンプレート指定なし(GGUF内蔵): `content='<tool_call>\n{{"name": "bash", "arguments": {"command": "ls"}}\n</tool_call>'`、`tool_calls=None`。`freehand check`のbash項目は✗。

### L-2. 原因は配信側(モデルではない)

- `prompt_tokens=19`は、ツール定義がプロンプトに入っていないことを示す(同じリクエストをollamaに送ると152)。
- GGUF内蔵テンプレートの`tokenizer.chat_template`を読み出すと、ツール呼び出しの書き方の例自体が`{{\"name\": <function-name>, ...}}`と二重波括弧で書かれている(Jinjaの文字列リテラル内なのでそのままプロンプトに入る)。モデルはこれを真似ただけ([`local/logs/05-chat-template-tool-example.log`](./local/logs/05-chat-template-tool-example.log))。
- 同じQwen2.5-3B-Instruct(Q4_K_M)をollamaで配信すると、テンプレートの例は一重波括弧で、同じリクエストに対して構造化された`tool_calls: [{"function": {"name": "bash", "arguments": "{\"command\":\"ls\"}"}}]`が返った。

→ results.md §5の「構造化されたtool callを安定して出せること自体が、無料で手に入るモデル×ローカル配信という組み合わせでは満たされなかった」は、**llama-cpp-pythonという配信方法に限った話**であり、無料モデル全般の結論としては誤り。記事・X・note・カード・動画を訂正した。

### L-3. ollamaでの`freehand check`とバグ修正タスク(各3回)

`freehand check`([`local/logs/02-check-ollama.log`](./local/logs/02-check-ollama.log)): bash呼び出し項目は0.5Bのみ✗、3B・7B・14Bは✓(All checks passed)。

タスクは`local/run_trial.sh`で各モデル3回([`local/logs/03-task-trials-ollama.tsv`](./local/logs/03-task-trials-ollama.tsv)、各回のコマンドは`local/traces/`)。
このPCの`python3`にはpytestが入っていないため、pytest入りのvenvを`PATH`の先頭に置いて実行した。

| モデル(ollama、Q4_K_M) | check(bash) | 実行されたbash呼び出し(3回) | pytestが通った回数 |
|---|---|---|---|
| Qwen2.5-0.5B-Instruct | ✗ | 0 / 0 / 0(3回目は1回呼んだが引数が不正で未実行) | 0 / 3 |
| Qwen2.5-3B-Instruct | ✓ | 2 / 1 / 1 | 1 / 3 |
| Qwen2.5-7B-Instruct | ✓ | 4 / 5 / 5 | 2 / 3 |
| Qwen2.5-14B-Instruct | ✓ | 4 / 5 / 3 | 2 / 3 |

- pytestが通った回はすべて`add.py`の修正によるもので、`test_add.py`は変更されていない。
- 3Bの成功回は`add.py`を`def add(x, y):print(x, y);return x+y`で上書きし、テストを再実行せずに「通った」と報告。
- 0.5Bの3回目は、引数不正で何も実行されていないのに「pytestは成功した」と報告。
- 7B・14Bの失敗回は、`vim`/`nano`を開こうとして編集できない、存在しない`calculator.py`に書き込む、など。
- 14Bの成功回では、モデルが`timeout_s`を呼び出しごとに自分で設定していた(`cat`に30秒、pytestに300秒)。
- 表とは別に、7Bの1回(`traces/task-q7b-t0-malformed-args.txt`)は引数を`{"command": {"command": ...}}`と入れ子にし、4回の呼び出しがすべて「missing or invalid argument(s)」で未実行だった。
- READMEの手順確認で実行した7Bの1回(`traces/task-q7b-t4-toolcall-as-text.txt`)は、`portun`という無関係な語に続けて`{"name": "bash", ...}</tool_call>`を平文で出力し、ollamaが構造化`tool_calls`に変換しなかったため0回だった。ollamaでも7Bのツール呼び出しは毎回安定するわけではない(このPCでの7Bの5回のうち2回は、bashが1度も実行されなかった)。
- pytestを`PATH`に置く前の7Bの1回(`traces/task-q7b-no-pytest-on-path.txt`)は、bashを7回実行したが、venvの作り方で迷ったまま終わった。

### L-4. 再実行していないもの

- llama-cpp-pythonの構成1(0.5B、`--chat_format qwen`)と構成4(Hermes-2-Pro-8B)は再実行していない。0.5Bはollamaでもbash呼び出しに失敗している。
- 論文本来の主張(フロンティアモデルでの比較)は、PRと同じく未検証。
