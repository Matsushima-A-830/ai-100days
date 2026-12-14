# Day 077 検証結果 — PraisonAI(praisonaiagents)をクラウドAPIキー無しで動かす

## 検証したもの

- リポジトリ: https://github.com/MervinPraison/PraisonAI (`praisonaiagents` パッケージ)
- ライセンス: リポジトリ直下の `LICENSE` を確認(`raw.githubusercontent.com` 経由で取得)。MIT License。
- インストールしたバージョン: `praisonaiagents==1.9.0`, `litellm==1.105.7`, `llama_cpp_python==0.3.38`(Python 3.13.18)。

```
$ curl -sS https://raw.githubusercontent.com/MervinPraison/PraisonAI/main/LICENSE | head -3
MIT License

Permission is hereby granted, free of charge, to any person obtaining
```

## ローカル推論バックエンドについて(today.mdの計画からの変更点)

today.md の当初計画は「Ollamaをインストールしてローカルモデルをpullし、完全オフライン構成で検証する」
だった。しかし本Routine実行環境のネットワークポリシーで `ollama.com` への接続が拒否された。

```
$ curl -sSL -o /dev/null -w "%{http_code}\n" https://ollama.com/install.sh
curl: (56) CONNECT tunnel failed, response 403
[agent-proxy] ollama.com:443 — connect_rejected, HTTP 403 (this session's network settings don't allow this host)
```

`github.com/ollama/ollama/releases/latest` も同様にブロックされた(これもRoutine環境のネットワーク
ポリシーによるもので、ツール自体の性質とは無関係)。**→ Routine環境の制約により、Ollama本体の導入は
未検証・ローカル検証待ち。** 人間の手元PCでの再現コマンド:

```bash
curl -fsSL https://ollama.com/install.sh | sh
ollama pull llama3.2
# その後、本ディレクトリの workflow.py / approval_gate.py を
# OLLAMA_BASE_URL (例: http://127.0.0.1:11434/v1) 向けに base_url を差し替えて再実行し、
# 本results.mdの「ルーティング(decision)」「関数呼び出し」節の挙動がOllamaでも同じか確認してほしい。
```

一方で `huggingface.co`(モデルDL)と `raw.githubusercontent.com`(ソース閲覧)はこのRoutine環境でも
到達できたため、**PraisonAI自体が対応する別のローカルランタイム**として、`llama-cpp-python` の
OpenAI互換サーバー(`python -m llama_cpp.server`)+ Hugging Face Hubから取得したGGUFモデルで
「クラウドAPIキーを一切使わない」という本題の検証は最後まで実施した。
PraisonAI(litellm経由)は `Agent(model=, base_url=, api_key=)` で任意のOpenAI互換エンドポイントを
指定できるため、構成としては「OllamaではなくOllamaと同系統のローカルOpenAI互換サーバーに差し替えた」形。
ただしOllama自身はネイティブに `response_format: json_schema` をサポートしており、後述の「decisionタスクの
構造化出力」問題がOllama実機でも同じように起きるかは未確認(ローカル検証で要確認)。

```bash
python3 -m venv experiments/day-077/.venv-praisonai
experiments/day-077/.venv-praisonai/bin/pip install "praisonaiagents[llm]" "llama-cpp-python[server]" huggingface_hub
# (素の `pip install praisonaiagents` だけだと実行時に
#  ImportError: LiteLLM is required but not installed. Please install with: pip install 'praisonaiagents[llm]'
#  になる。READMEのクイックスタートだけを見ると気づきにくい点。)

experiments/day-077/.venv-praisonai/bin/python -c "
from huggingface_hub import hf_hub_download
hf_hub_download(repo_id='Qwen/Qwen2.5-1.5B-Instruct-GGUF', filename='qwen2.5-1.5b-instruct-q4_k_m.gguf', local_dir='experiments/day-077/models')
hf_hub_download(repo_id='Qwen/Qwen2.5-3B-Instruct-GGUF', filename='qwen2.5-3b-instruct-q4_k_m.gguf', local_dir='experiments/day-077/models')
"
# どちらもApache License 2.0 (Qwenチームのモデルカード記載)。

experiments/day-077/.venv-praisonai/bin/python -m llama_cpp.server \
  --model experiments/day-077/models/qwen2.5-1.5b-instruct-q4_k_m.gguf \
  --host 127.0.0.1 --port 8008 --n_ctx 16384 --chat_format chatml-function-calling
```

これで `http://127.0.0.1:8008/v1` にOpenAI互換APIが立ち、クラウドAPIキーは一度も使わずに済む
(`OPENAI_API_KEY` にはダミー文字列を入れるだけ)。

## 見つかった問題1: リポジトリのCLAUDE.mdを毎回自動で読み込み、コンテキストを圧迫する

PraisonAIのAgentは「RulesManager」という機能で、カレントディレクトリや `.praisonai/rules/` から
ルール/指示ファイルを自動検出し、**LLM呼び出しのたびに**システムコンテキストへ注入する
(`praisonaiagents/agent/agent.py` の `rules_manager` / `get_rules_context`)。
本リポジトリ直下の `CLAUDE.md` がまさにこれに該当し、Agentを1体作って1タスクを投げるだけで
毎回これが出力された。

```
Applied rules: /home/user/ai-100days/CLAUDE.md (~6,948 tokens of default prompt context, pass rules=False to turn off)
```

`--n_ctx 4096`(デフォルト相当の設定)でサーバーを立てたところ、1回目の呼び出しで即座に
コンテキスト超過になった。

```
litellm.ContextWindowExceededError: litellm.BadRequestError: ContextWindowExceededError:
OpenAIException - This model's maximum context length is 4096 tokens.
However, you requested 4943 tokens (4943 in the messages, None in the completion).
```

`--n_ctx 16384` に増やすことで解消した。`Agent(..., rules=False)` で無効化もできる(ドキュメント化
されている公式オプション)。CLAUDE.mdのような大きめのルールファイルがあるリポジトリ内でPraisonAIを
動かし、かつローカルモデルの既定コンテキスト長が小さい場合、何もしていないのに即エラーになる
という組み合わせは実際に遭遇して初めて気づいた挙動。

さらに、コンテキスト長を広げて完走させたワークフロー(`run9_3b_full.log`)では、注入されたCLAUDE.md
の内容がタスク本来の出力そのものを乗っ取る場面も観測した。`RefinerAgent`(Qwen2.5-3B)に
「レビュー担当からのフィードバックをもとに、カスタマーサポートの返信文を書き直してほしい」と
頼んだところ、返ってきたのはこのRoutine自身のCLAUDE.mdの作業手順を英語で要約した箇条書き
(「Use the daily research routine... create a branch with the backlog.md and submit a PR...」等)
だった。元のチケット内容(ルーターのファームウェア更新でネットが頻繁に切れる、という苦情)には
一切触れておらず、注入されたルール文書の方を「タスク」だと誤認したとみられる。

```
📝 You need to do the following task: Rewrite the draft reply above using the
reviewer's feedback. Output only the improved reply..

Response (120.6s):
An improved reply:
 • Use the daily research routine (automated) to collect potential stories,
   create a branch with the backlog.md and submit a PR.
 • After merging the daily PR, update or reflect today's story in today.md.
 • Automate the day's experiment code implementation (experiments/day-NNN/), ...
 (以下、CLAUDE.mdの運用ルールの要約が続き、元のチケットには一切触れない)
```

## 見つかった問題2: `task_type="loop"` は「条件を満たすまで繰り返す」ループではない

今日の計画では「reviewer agentが合格を出すまでdraftを書き直すループ」を `task_type="loop"` で
組もうとしたが、実装は**CSVファイルの行ごとに同じタスクを繰り返すバッチ処理**を前提にしていた。
`input_file` を渡さずに実行すると、デフォルトのファイル名 `tasks.csv` を読もうとして失敗する。

```
Failed to create subtasks for loop task refine_loop_task: [Errno 2] No such file or directory: 'tasks.csv'
...
Failed to read file tasks for loop task refine_loop_task: 2 validation errors for TaskOutput
  description
    Field required [type=missing, ...]
  agent
    Field required [type=missing, ...]
```

さらにこのエラーを `TaskOutput` にそのまま詰めようとして、今度は `TaskOutput` の必須フィールド
(`description`, `agent`)が無いという**2段目のエラー**で落ちる。つまり「loopタスクにinput_fileが無い」
という失敗時のフォールバック自体がバグっていて、原因のエラーメッセージの代わりに無関係な
Pydanticのバリデーションエラーが表示される。

対策として、「reviewerが合格(pass)を出すまでrefineに戻る」ループは `task_type="decision"` の
自己ループ(condition で `{"pass": [], "revise": ["refine_task"]}` とし、refine_taskの `next_tasks` で
review_taskに戻す)で組み直した。無限ループは `AgentTeam` のデフォルト `max_iter=10` の
サイクルガードで防がれる(`process/process.py` に実装あり)。

## 見つかった問題3: ルーティング(decisionタスク)はモデルサイズに大きく依存する

`task_type="decision"` は内部で `DecisionModel` という Pydantic モデルへの構造化出力を要求する。
今回使ったローカルサーバー(llama-cpp-pythonのOpenAI互換API)は、生のAPIレベルで確認したところ
`response_format: json_schema` を**サポートしていない**:

```
$ curl http://127.0.0.1:8008/v1/chat/completions -d '{"model":"local", ..., "response_format":{"type":"json_schema", ...}}'
{"error":{"message":"1 validation error:\n  {'type': 'literal_error', ...,
 'msg': \"Input should be 'text' or 'json_object'\", 'input': 'json_schema', ...}
```

litellmはこれを検知すると、スキーマの説明をプロンプト本文に埋め込んで「このJSONの形で答えて」と
頼むフォールバックに切り替える。**Qwen2.5-1.5B-Instruct** はこの頼み方にうまく応えられず、3回とも
スキーマの*定義そのもの*をオウム返しした:

```
{"properties":{"response":{...},"decision":{...}},"required":["response"],"title":"DecisionModel","type":"object"}
```

3回ともPydanticバリデーションに失敗し、`triage_task` は `failed` のまま、後続の `billing_task` /
`technical_task` / `review_task` は一切実行されなかった(`not started`)。

同じワークフロー・同じプロンプトを **Qwen2.5-3B-Instruct** に差し替えて再実行したところ、
2回目の試行で正しい形のJSONを返し、ルーティングが成功した:

```
Response (80.1s):
{"response":"technical","decision":"technical"}
```

→ ルーティング(decision)機能自体は動くが、「ローカルの小型モデルならどれでも使える」わけではなく、
**1.5BクラスではPraisonAIの構造化出力要求に応えられず、3Bクラスでは応えられた**、というモデルサイズ
依存の境界が今回の検証で確認できた。

## 見つかった問題4: 並列実行(async_execution)で2つのうち1つしか起動しなかった

`sentiment_task` と `urgency_task` をどちらも `async_execution=True` とし、相互に依存関係を持たせず
(両方とも `next_tasks=["triage_task"]` のみ)、`await team.astart()` で起動した。
1.5Bモデルでの実行・3Bモデルでの実行、どちらでも **`sentiment_task` だけが `completed` になり、
`urgency_task` は最後まで `not started` のままだった**(2回とも再現)。

```
[sentiment_task] status=completed output='angry'
[urgency_task] status=not started output=None
```

1.5Bモデルでの実行時は `triage_task`(decision)が失敗して以降のワークフローが止まっていたため、
最初は「失敗後に残りをキャンセルしただけ」という可能性も疑っていた。しかし後述の3Bモデルでの
完走実行(`triage_task`が成功し`technical_task`まで正常に進んだケース)でも、`urgency_task`は
やはり最後まで `not started` のままだった。つまりルーティングの成否とは無関係に毎回同じタスクだけが
欠落しており、「並列の起点として2つ目のタスクをそもそも拾えていない」設計・実装上の制約である
可能性が高いと見ている。原因を完全には切り分けられなかったので、この点はローカル環境での
再現確認を推奨する。

## 見つかった問題5: 承認ゲート(approval)は検証できたとは言えなかった

`praisonaiagents.approval` はツール名ベースでリスクレベルを判定する(例: `execute_command`=critical,
`delete_file`=high)、設計自体はしっかりしたAPIだった。`delete_file` という関数をツールとして持つ
Agentに「`delete_file`ツールでファイルを消して」と頼み、`CallbackBackend` で承認/却下を切り替えて
2パターン実行した。

**1.5Bモデル(chatml / chatml-function-calling 両方で確認)**: generate完了で tool_calls自体が
一度も発行されず、モデルは「`rm` コマンドの使い方」を説明する文章を返すだけだった。

**3Bモデル**: 生のOpenAI互換API(`curl`)に直接 `tools`/`tool_choice:"auto"` を渡すと、正しく
`tool_calls` が返ることを確認した:

```
$ curl .../v1/chat/completions -d '{"tools":[{"function":{"name":"delete_file", ...}}], "tool_choice":"auto", ...}'
{"choices":[{"message":{"tool_calls":[{"function":{"name":"delete_file","arguments":"{ \"path\": \"/tmp/important_report.csv\" }"}}], ...}}]}
```

ところが**PraisonAIの `Agent(tools=[delete_file])` 経由では、承認/却下どちらの場合でも
Pythonの `delete_file` 関数は一度も呼ばれなかった**(関数内に埋め込んだカウンタ/print文で確認)。
承認・却下いずれの場合も、エージェントは「これから削除します」「削除しました」という**自然文**を
返すだけで、litellmの `tool_calls` 経路には乗っていなかった。`rules=False` + litellmのデバッグログを
有効にして再実行すると、モデルが `<external_tool_result>\nTool successfully executed: ...\n</external_tool_result>`
という、実際には実行されていないツール結果を**それらしく捏造したテキスト**を返すケースも観測した。

このため「承認を拒否したら本当に実行が止まるか」は確認できなかった、というのが正直な結論。
原因は切り分けきれていないが、少なくとも重要な点として: **ローカルの小型〜中型モデルは、ツールが
実際に実行されていなくても「実行済みであるかのような説明文」を生成することがある**。出力テキストの
見た目だけで安全機構が機能したと判断するのは危険だと分かった。

## 完走させた結果(3Bモデル、タイムアウト900秒)

`workflow.py` を最後まで(591.5秒)完走させたところ、最終的な各タスクの状態は以下の通りだった。

```
[sentiment_task] status=completed output='angry'
[urgency_task] status=not started output=None
[triage_task] status=completed output='{"response":"technical","decision":"technical"}'
[billing_task] status=not started output=None
[technical_task] status=completed output="I'm sorry to hear about your issue. Please check if resetting the router resolves the problem."
[review_task] status=failed output='{ "response": "The draft is polite, concrete and under 60 words. pass", "decision": "" }'
[refine_task] status=completed output='An improved reply: \n- Use the daily research routine ...(CLAUDE.mdの要約)'
```

- `sentiment_task` → `triage_task`(ルーティング成功)→ `technical_task` までは狙い通りに動いた。
  `technical_task` の返信文「I'm sorry to hear about your issue. Please check if resetting the
  router resolves the problem.」は、ちゃんとチケットの内容(ルーターの不具合)に沿った、常識的な
  回答だった。
- `review_task` は、内容としては正しく「合格」と判断していた
  (`"response": "The draft is polite, concrete and under 60 words. pass"`)のに、肝心の
  `"decision"` フィールドには空文字しか入れられず、3回ともバリデーションに失敗して`failed`に
  なった。**モデルが正しく判断できていても、それをスキーマの正しい場所に落とし込めるとは限らない**、
  という、問題3とはまた別の構造化出力の不安定さが見えた。
- `review_task` が失敗(decisionが`"pass"`でも`"revise"`でもない)したにもかかわらず、
  ワークフローは `refine_task` を実行した。失敗時に条件分岐がどちらにも倒れなかった場合、
  `next_tasks` 側に処理が流れるとみられる(このフォールバック挙動の詳細は未調査)。
- そして `refine_task` が返した「改善版の返信」は、上述の通りこのRoutine自身のCLAUDE.mdの
  作業手順を要約した英文だった。**ワークフロー全体の最終出力(`workflow.start()`の戻り値)も、
  この内容そのまま**になっていた。つまり、ユーザーからの「ネットが頻繁に切れて困っている」という
  問い合わせに対して、最終的にシステムが返した答えは、客とは無関係なこのリポジトリの運用ルールの
  要約だった。構造化出力の不安定さとコンテキスト汚染が重なると、最終的な成果物の中身が
  完全に本題からずれてしまう、という点を実例として確認できた。
- 一方で、`pip install "praisonaiagents[llm]"` のインストール自体は問題なく完了し、
  `Agent(model="openai/local", base_url=..., api_key=...)` でクラウドAPIキーを一切使わずに
  litellm経由でローカルサーバーと通信できること、`task_type="decision"` によるルーティング自体が
  (モデル次第では)機能すること、`AgentTeam`の`max_iter`ガードが無限ループを防ぐことは、
  いずれも実際に確認できた。

## 実行時間について(CLAUDE.mdの「6時間以内」要件との関係)

今回使用したRoutine実行環境はCPUのみ(4 vCPU/15GB RAM)で、GPUは無い。3Bモデル・
約7,000トークンのCLAUDE.md自動注入込みのプロンプトでは、1回のLLM呼び出しに70〜80秒
かかった。ルーティング→並列→ループを含むフルのワークフロー(7タスク、decisionのリトライ込み)は
1回の実行で5分(300秒)のタイムアウトでは完走せず、2回目の実行(タイムアウト900秒)で完走を確認した。
検証自体は6時間の枠に十分収まったが、「ローカルモデルだけで複数エージェントのワークフローを
実用的に回す」には、1.5B〜3B程度のCPU推論では現実的な速度が出ないという点も、今回の検証で
得られた実用上の知見の一つ。
