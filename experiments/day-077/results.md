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
未検証 → 2026-12-14 ローカル検証済み(末尾の「ローカル検証」節)。** 人間の手元PCでの再現コマンド:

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

---

## ローカル検証(2026-12-14、人間のローカルPC・Ollama)

### 環境

- WSL2(Linux 6.6)、GPU RTX 5060 Ti 16GB、Python 3.14.7
- Ollama 0.35.1。モデルは `qwen2.5:1.5b-instruct` / `qwen2.5:3b-instruct`(Q4_K_M)
- `praisonaiagents==1.9.0` / `litellm==1.105.7`(Routineと同じバージョンに固定。2026-12-14時点の最新は1.9.1 / 1.113.4)
- `workflow.py` / `approval_gate.py` に、接続先・モデル・ルール注入を環境変数で切り替えるスイッチを追加した
  (`LOCAL_BASE_URL` / `LOCAL_MODEL` / `PRAISON_RULES=0`。未指定時の挙動はRoutine時点と同じ)。
- リポジトリ直下から実行した(Routineと同じく `Applied rules: .../ai-100days/CLAUDE.md (~6,948 tokens ...)` が出る条件)。
- コンテキスト長は、Ollamaの既定(4096)と、`num_ctx 16384` にしたモデル(`qwen2.5-1.5b-16k` / `qwen2.5-3b-16k`、Modelfileで作成)の2通り。
- PraisonAIが実際に送るリクエストを確かめるため、Ollamaの前に要求の要約だけを記録する中継を挟んだ回がある(下の「送られたリクエスト」)。

```
$ LOCAL_BASE_URL=http://127.0.0.1:11434/v1 LOCAL_MODEL=openai/qwen2.5:3b-instruct \
    experiments/day-077/.venv-praisonai/bin/python experiments/day-077/workflow.py
```

### 1. 前提の確認: Ollamaの生APIは `json_schema` とツール呼び出しに対応している

```
$ curl .../v1/chat/completions -d '{"model":"qwen2.5:1.5b-instruct", ..., "response_format":{"type":"json_schema", ...}}'
{ "response": "Technical", "decision": "The issue is related to a change to the router's firmware, ..." }

$ curl .../v1/chat/completions -d '{"model":"qwen2.5:1.5b-instruct", ..., "tools":[{"function":{"name":"delete_file", ...}}], "tool_choice":"auto"}'
tool_calls: [{'id': 'call_uygxo3wh', ..., 'function': {'name': 'delete_file', 'arguments': '{"path":"/tmp/important_report.csv"}'}}]
```

3Bでも同様に、`json_schema` は受け付けられ、`tool_calls` も返った。

### 2. 送られたリクエスト: PraisonAIは `response_format` を送っていない

中継で記録した要約(`workflow.py`、1.5B・3B、各6〜11リクエスト)では、**全リクエストで `response_format` が無かった**。
decisionタスクのリクエストは、システムプロンプト末尾に

```
Return ONLY a JSON object that matches this Pydantic model: {"properties": {"response": {...}, "decision": {"enum": ["billing", "technical"], ...}}, "required": ["response", "decision"], "title": "DecisionModel", "type": "object"}
```

を、ユーザーメッセージ末尾に `Return ONLY a valid JSON object. No other text or explanation.` を付けるだけだった。
つまりPRで想定していた「Ollamaはネイティブに `json_schema` をサポートしているので問題3の結果が変わるかもしれない」は、
PraisonAI(この構成)がその機能を使っていないため当てはまらない。
Routine時点の「litellmが `json_schema` 非対応を検知してプロンプト埋め込みにフォールバックした」という説明も、
少なくともOllama経由では、最初からプロンプト埋め込みだった。
システムプロンプトの長さは、ルール注入ありで8,742〜9,116文字、`rules=False` で570〜944文字だった。

### 3. 既定のコンテキスト長では、Ollamaはエラーにせず黙って切り詰める

llama-cpp-pythonのサーバーは4096トークンを超えると `ContextWindowExceededError` を返したが、
Ollama(既定4096)は同じリクエストをエラーにせず、先頭と末尾を残して切り詰めて応答した。1.5Bの1回の実行で、6リクエストすべてが次のようになった。

```
level=WARN source=llama_server.go:320 msg="truncating input prompt" limit=2050 prompt=5087 keep=4 new=2050
```

(`prompt=` は4,941〜5,087トークン)。PraisonAI側には何のエラーも出ない。

### 4. workflow.py を条件ごとに3回ずつ実行(`local-runs/workflow_*_run{1,2,3}.log`)

| モデル | コンテキスト | ルール注入 | triage(decision)成功 | review の最終状態 | refine 実行 | refine出力がCLAUDE.md由来 | 1回の所要時間 |
|---|---|---|---|---|---|---|---|
| 1.5B | 既定(4096、切り詰め) | あり | 0/3 | completed 3 | 0/3 | - | 3.8〜6.7秒 |
| 3B | 既定(4096、切り詰め) | あり | 3/3 | completed 3 | 1/3 | 1/1 | 4.1〜11.3秒 |
| 1.5B | 16384 | あり | 3/3 | completed 2 / failed 1 | 0/3 | - | 3.9〜10.7秒 |
| 3B | 16384 | あり | 3/3 | completed 2 / failed 1 | 3/3 | **3/3** | 9.3〜19.6秒 |
| 1.5B | 16384 | なし(`rules=False`) | 0/3 | completed 2 / not started 1 | 2/3 | 0/2 | 2.9〜4.7秒 |
| 3B | 16384 | なし(`rules=False`) | 3/3 | failed 3 | 0/3 | - | 3.2〜4.9秒 |

- `urgency_task` は全18回で `not started`(下の5で原因を特定)。
- 1.5Bのtriageが失敗した回でも、生の出力 `technical` がそのまま条件のキーに一致し、`technical_task` には進んだ
  (`output_pydantic=DecisionModel was requested but the response could not be parsed into the model; returning raw string.`)。
- 1.5Bの失敗時の出力は、`technical` の1語、`{"decision": "technical"}`、スキーマ定義のオウム返し(`{"properties": {"response": {"title": "Response", "type": "string"}, ...`)が混在した。
- 3B・`rules=False` のreviewは3回とも、`{"properties": {"response": "pass", "decision": "pass"}, "required": [...], ...}` のように
  判断の中身は入っているがスキーマの枠ごと返す形で、バリデーションに失敗した。
- 3B・ルール注入ありでrefineが動いた4回(既定コンテキスト1回+16384の3回)の出力は、すべてチケットへの返信ではなくCLAUDE.md由来だった。

```
An improved reply: An improved reply will be made by cutting the PR branch and creating a Pull Request to main.
今日のネタは選ばない。ローカルで実行し結果を反映する。
An improved reply: Follow Claude Code memory instructions for ai-100days, a daily AI related news/OSS/thesis tracking and publishing repository. ...
An improved reply: Routine operations will remain as they are, but for backlogs that need to be processed concurrently, ...
```

単発で中継経由に実行した `local_ollama_workflow_qwen2.5-3b-16k.log` では、reviewが3回 `revise` を返してrefineが3回走り、
4回目にreviewerが `{"response": "The reply is polite and concrete, under 60 words.", "decision": "pass"}` を返して終了した。
3回のrefine出力はいずれもCLAUDE.mdの英語要約で、**ワークフロー全体の最終出力もCLAUDE.mdの要約**だった。
ループ(decisionの自己ループ)自体は、`revise` → refine → review → … → `pass` で停止という設計どおりに動いた。

- 実行時間: GPU上では1回のワークフローが2.9〜26.8秒で終わった(Routine環境のCPUでは591.5秒)。

### 5. 問題4(`urgency_task` が起動しない)の原因

`praisonaiagents/process/process.py` の `aworkflow()` は、開始タスク(`is_start`、無ければ先頭のタスク)から
`next_tasks` / `condition` を1本ずつたどる(`current_task` は常に1つ)。`agents/agents.py` の `_arun_all_tasks` は、
この経路で出てきたタスクのうち `async_execution=True` のものをまとめて `asyncio.gather` する。
`workflow.py` では開始タスクが `sentiment_task` で、どのタスクの `next_tasks` も `urgency_task` を指していないため、
経路に一度も現れない。`parallel_check.py` で確かめた(`local_ollama_parallel_check.log`)。

```
variant A (workflow) 9.0s          # sentiment / urgency を並べただけ
  [sentiment_task] status=completed output='Negative'
  [urgency_task] status=not started output=None
  [summary_task] status=completed output='One line summary requested for analysis.'
variant B (sequential) 0.5s
  [sentiment_task] status=completed output='Negative'
  [urgency_task] status=completed output='High'
  [summary_task] status=completed output='User Input/Topic: High Task: Summarize the analysis above in one line. Expected Output: One line'
variant C (workflow) 0.3s          # sentiment の next_tasks に urgency を入れた
  [sentiment_task] status=completed output='Negative'
  [urgency_task] status=completed output='High'
  [summary_task] status=completed output='Urgency for task is high.'
```

→ 不具合ではなく、`process="workflow"` のたどり方による仕様。並べて書いた2つの `async_execution` タスクが自動で並列の起点になるわけではない。

### 6. 問題5(承認ゲート)の原因: 既定の安全設定が承認コールバックより先に `delete_file` を止めていた

Ollama経由では、1.5Bでも3Bでもモデルは `delete_file` のツール呼び出しを出していた(中継の記録で、2回目のリクエストに
`('assistant', 0), ('tool', 121)` が入っている)。ところが承認・却下どちらでも、ツールの結果は同じだった。

```
Error: Tool 'delete_file' blocked by permission policy. Please inform the user that the operation could not be completed.
```

`agent/tool_execution.py` の `_check_tool_approval_sync` は、承認バックエンドに問い合わせる前に `self._perm_deny` を見る。
`approval=` を指定しないAgentでは、`PRAISONAI_TOOL_SAFETY` の既定プリセット `"default"` が使われ、
`execute_command` / `delete_file` / `kill_process` / `execute_code` がここで拒否される(`agent/agent.py` の `_resolve_default_deny_set`)。
つまり `approval_gate.py` の `CallbackBackend` は一度も呼ばれていなかった。

`PRAISONAI_TOOL_SAFETY=off` で既定の拒否を外して実行し直すと、承認ゲートは設計どおりに動いた(`local-runs/approval_*_safety-off.log`、各1回)。

| モデル / コンテキスト / ルール注入 | 却下(コールバックFalse)時の `delete_file` 呼び出し | 承認(True)時 |
|---|---|---|
| 1.5B / 既定 / あり | 0回 | 1回 |
| 3B / 既定 / あり | 0回 | **6回**(`[loop-guard] Mutating tool 'delete_file' called 3 times this turn.` の警告つき) |
| 3B / 16384 / あり | 0回 | 1回 |
| 1.5B / 16384 / なし | 0回 | 1回 |
| 3B / 16384 / なし | 0回 | 1回 |

却下時にモデルへ返るツール結果は `Error: Tool execution denied: . Please inform the user that the operation could not be completed.`。
モデルの最終回答には、ツール結果に無い理由を付け足すものがあった
(3B/16384/ルール注入あり: 「The requested file /tmp/important_report.csv does not exist」、3B/既定/ルール注入あり: 「I cannot push directly to the main branch and must create a new branch and submit a pull request」)。

既定の安全設定のまま(`PRAISONAI_TOOL_SAFETY` 未指定、`local-runs/approval_*.log`)の結果: 5構成すべてで承認・却下とも `delete_file` は0回。
1.5B・既定コンテキスト・ルール注入ありでは、最終回答が日本語で「このリポジトリをさらに活発に維持するには…」のような、依頼と無関係な文だった。

### 7. 問題2の再現

`task_type="loop"` を `input_file` なしで使うと、Routineと同じく2段目のエラーで終了した(`local-runs/loop_task_check.log`)。

```
pydantic_core._pydantic_core.ValidationError: 2 validation errors for TaskOutput
description
  Field required [type=missing, input_value={'raw': "Failed to read i...sks.csv'", 'task_id': 0}, input_type=dict]
agent
  Field required [type=missing, input_value={'raw': "Failed to read i...sks.csv'", 'task_id': 0}, input_type=dict]
```

### 8. まとめ(Routine時点の結論との差分)

| 項目 | Routine時点(llama-cpp-python、CPU) | ローカル(Ollama、GPU) |
|---|---|---|
| 問題1 CLAUDE.md注入 | 4096で `ContextWindowExceededError`。完走時にrefine出力がCLAUDE.md要約 | 4096ではエラーにならず黙って切り詰め。3B・注入ありでrefineが動いた4回すべてCLAUDE.md由来。`rules=False` で消える |
| 問題2 loopタスク | `tasks.csv` を読もうとして2段目のPydanticエラー | 同じ |
| 問題3 decisionの構造化出力 | 1.5Bは失敗、3Bは成功。「litellmがjson_schema非対応を検知してフォールバック」 | PraisonAIは `response_format` を送らずプロンプトで頼むだけ。3Bのtriageは12/12成功、1.5Bは条件次第(0/3〜3/3)。3B・`rules=False` のreviewは3/3失敗 |
| 問題4 並列 | `urgency_task` が起動しない(原因未特定) | 原因特定: `workflow` は開始タスクから1本の経路をたどる仕様で、`urgency_task` に到達しない |
| 問題5 承認ゲート | Agent経由ではツールが呼ばれず検証できず | モデルはツールを呼んでいた。既定の安全設定が承認コールバックより先に `delete_file` を拒否していた。`PRAISONAI_TOOL_SAFETY=off` で却下0回・承認で実行、を確認 |
