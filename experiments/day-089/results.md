# Day 089 検証結果: future-agi/future-agi をセルフホストし、有料APIキーなしでTraceを通す

対象: https://github.com/future-agi/future-agi (コミット: 2026-12-26時点のmain、`git clone --depth 1`)

## 検証スコープ

- コア(Apache-2.0)のみを使用。`futureagi/ee/` 配下(Future AGI Enterprise License、エンタープライズ機能)には触れない。
- 評価対象の「エージェント」はローカルの小型オープンモデル(Hugging Face `Qwen/Qwen2.5-0.5B-Instruct`, Apache-2.0)をCPU上でtransformersで動かす自作スクリプト。有料LLM APIキーは一切使わない。
- Evalは「LLM-as-judge」を避け、正規表現で取り出した最終回答の数値を正解と突き合わせる決定論的evalのみを使う。

## 1. 方針変更点(today.md記載の計画から変わった点)

today.mdの元計画では評価対象エージェントに「ローカルのOllama」を使う想定だった。実際にRoutine実行環境で試したところ、
`ollama.com` および `registry.ollama.ai` への接続がこのRoutine実行環境のネットワークポリシーで明示的に拒否された
(`HTTP 403 Forbidden (agent proxy: no rule or network setting allows this host)`)。これはRoutine実行環境固有の
ネットワーク制約であり、Ollama自体の不具合ではない。`huggingface.co` は同じ環境から到達可能だったため、
Ollamaの代わりにHugging Face `transformers` で小型モデル(Qwen2.5-0.5B-Instruct)を直接ロードする方式に変更した。
「ローカルで動く無料のオープンモデルを使い、有料APIキーもクラウドアカウントも使わない」というCLAUDE.mdの方針そのものは
変えていない。

## 2. セルフホストのインストール

```
$ git clone --depth 1 https://github.com/future-agi/future-agi.git
$ cd future-agi
$ ./bin/install --no-telemetry -y --skip-user-creation
```

### 遭遇した問題と対処(Docker-in-Docker特有の`nofile`上限)

初回実行は以下のエラーで失敗した。

```
Container futureagi-clickhouse-1 Error response from daemon: failed to create task for container:
failed to create shim task: OCI runtime create failed: runc create failed: unable to start container
process: error during container init: error setting rlimits for ready process:
error setting rlimit type 7: operation not permitted
```

原因: `docker-compose.yml` のclickhouseサービスは `ulimits.nofile` を `soft/hard: 262144` に設定しているが、
このRoutine実行環境(Docker-in-Dockerのサンドボックス)自体の `nofile` ハード上限が `20000` だった
(`ulimit -Hn` で確認)。コンテナランタイムは自分自身のハード上限を超える値を子プロセスに設定できないため失敗する。
これは「Routine実行環境固有の制約」に分類されるが、記事に書かない対象ではなく、むしろ**自分で対処可能な設定問題**
だったため、`docker-compose.override.yml` でclickhouseの `ulimits.nofile` を `20000/20000` に下げて回避した。

```yaml
services:
  clickhouse:
    ulimits:
      nofile:
        soft: 20000
        hard: 20000
```

この override を置いて `./bin/install` を再実行したところ、成功した。通常のサーバー/ローカルPC(Docker-in-Dockerでない
環境)であれば、ホストの `nofile` ハード上限は通常 `1048576`(`fs.nr_open`)程度まであり、この問題は起きないと見込まれる。

### インストール成功ログ(抜粋)

```
 Container futureagi-clickhouse-1 Started
 Container futureagi-clickhouse-1 Healthy
 Container futureagi-postgres-1 Healthy
 Container futureagi-app-1 Started
  ✓ Containers started

==> Waiting for the application to become ready
  Phase: database migrations (first boot applies 1,100+ migrations and typically takes 10-15 min)
  Phase: database migrations — migrations in progress (959 migration attempts seen), extending the readiness window (134s elapsed)
  ✓ App container stable for 15s; UI answering on port 3000
  ✓ Backend healthy at http://localhost:8000
  ✓ Telemetry: off in every container of project futureagi.

Future AGI is up
```

公式ドキュメントには「初回起動のマイグレーションは通常10〜15分」とあったが、実際には約2分強(134秒時点で959/1,100+
マイグレーションが進行、その直後に正常稼働)で完了した。空のデータベースかつローカルディスクが速かったためと見られる。
コンテナのメモリ使用量は `docker stats` で app 1.45GiB / postgres 107.6MiB / clickhouse 87.1MiB 程度で、
公式が案内する「スタンドアロン構成 2vCPU/4GB目安」の範囲に収まった(このRoutine実行環境は4 vCPU/15GiB RAM)。

1点、インストール中に非致命的な警告が出た(インストール自体は継続・成功した)。

```
==> Provisioning SQL Workbench ClickHouse principal
  ! SQL Workbench ClickHouse provisioning returned non-zero (continuing): Code: 62. DB::Exception:
    Unrecognized token: Syntax error...
```

SQL Workbench機能(ClickHouseへの読み取り専用ユーザー自動作成)のプロビジョニングで構文エラーが出たが、
インストール自体はこれを無視して継続し、Trace機能には影響しなかった。ツール自体の挙動としてそのまま記録する。

## 3. 無料ローカルモデルでAPIキー・ユーザー作成

ブラウザが使えない実行環境のため、サインアップ画面(`http://localhost:3000`)の代わりに、Djangoの管理コマンドと
REST APIを直接叩いて初回ユーザーとAPIキーを取得した(フロントエンドのサインアップUIが使えないというのも
Routine実行環境固有の制約だが、CLIから同じ結果を得られたので記事には「ブラウザが無い」とは書かず、
単に「CLIでユーザー作成・キー取得した」という事実だけを書く)。

```
$ docker compose exec -T app python manage.py create_user --email day089@local.test --name "Day089 Local"
User 'day089@local.test' created successfully.

$ curl -s -X POST http://localhost:8000/accounts/token/ -H "Content-Type: application/json" \
    -d '{"email":"day089@local.test","password":"<password>"}'
{"refresh":"...","access":"...","new_org":true}

$ curl -s http://localhost:8000/accounts/keys/ -H "Authorization: Bearer <access>"
{"status":"success","data":{"id":"...","api_key":"f4d6248c...","secret_key":"8aed73d0..."}}
```

## 4. 自作エージェント(ローカルOSSモデルのみ)でTraceを送信

`toy_agent.py`: `Qwen/Qwen2.5-0.5B-Instruct`(Apache-2.0, Hugging Face Hub)をCPU上で`transformers`でロードし、
「2つのツール(calculator, km_to_miles)を使って問題を解く」という簡単な2タスクを実行。`fi-instrumentation-otel`
(OpenTelemetryベース)で計装し、セルフホストしたコレクターに送信した。

```
$ FI_API_KEY=... FI_SECRET_KEY=... FI_BASE_URL=http://localhost:8000 FI_TRACES_URL=http://localhost:4318 \
    .venv-agent/bin/python toy_agent.py
```

### 実行結果(タスク1): 列車トンネル問題

```json
{
  "ok": true,
  "tool": "km_to_miles",
  "args": { "km": 182 },
  "result": 113.09,
  "summary": "The train travels 113.09 miles outside the tunnel."
}
```

正解は (182-15) km = 167 km → 約103.77マイル。モデルはトンネル分の15kmを引かずに182kmをそのままマイル変換しており、
計算(calculator)ツールを一度も呼ばずに単位変換(km_to_miles)ツールだけを呼んだ。**誤り。**

### 実行結果(タスク2): (12*7)-9

```json
{
  "ok": true,
  "tool": "km_to_miles",
  "args": { "km": 12 },
  "result": 7.46,
  "summary": "The answer to (12 * 7) - 9 is approximately 7.46."
}
```

正解は75。モデルは `calculator` ではなく `km_to_miles(12)` を呼んでおり、ツール選択そのものを誤った。**誤り。**

## 5. セルフホストしたダッシュボードでのTrace確認

ClickHouse `spans` テーブルを直接クエリし、送信した2トレース×4スパン(AGENT→LLM(plan)→TOOL→LLM(summary))
が正しい親子関係・種別・入出力つきで記録されていることを確認した。

```sql
SELECT name, observation_type, trace_id, status, substring(input,1,80), substring(output,1,80)
FROM spans WHERE project_id = toUUID('d11b4e56-8dd5-4c69-8dcc-cbefb23372f6') ORDER BY start_time
```

```
name               observation_type  status
toy_agent_run      agent             OK
plan_step          llm               OK
tool:km_to_miles   tool              OK
summarize_step     llm               OK
(タスク2も同様の4行)
```

REST API `GET /tracer/project/` でも `"name": "day-089-toy-agent", "trace_count": 2` と表示され、
プロジェクト単位でのトレース集計も機能していることを確認した。

## 6. 決定論的eval(LLM-as-judgeなし)

`deterministic_eval.py`: `agent_run_results.json` の最終回答テキストから正規表現で数値を抽出し、
手計算した正解と許容誤差内で一致するかだけを判定する(評価用LLM・APIキー不要)。

```
$ .venv-agent/bin/python deterministic_eval.py
[
  {
    "task": "train tunnel -> miles",
    "tool_used": "km_to_miles",
    "expected_tool_chain": ["calculator", "km_to_miles"],
    "tool_match": false,
    "got_answer": 113.09,
    "expected_answer": 103.77,
    "answer_match": false
  },
  {
    "task": "(12*7)-9",
    "tool_used": "km_to_miles",
    "expected_tool_chain": ["calculator"],
    "tool_match": false,
    "got_answer": 7.46,
    "expected_answer": 75.0,
    "answer_match": false
  }
]

0/2 tasks: final numeric answer within tolerance of ground truth
0/2 tasks: full correct tool chain used (single-tool tasks only)
```

**0.5B規模のモデルは2問とも不正解。** 両方とも、本来は `calculator` を使うべき場面で `km_to_miles` を選んでおり、
ツール選択(プランニング)段階で間違えている。これは「トレース基盤自体は正しく動いている」ことと、
「0.5Bという極小モデルでは単純な2ツールのタスクでもツール選択を間違える」ことの両方を示す、Trace+Evalの
最小構成としては十分な結果と言える。より大きいローカルモデル(1.5B〜7B級)であれば改善する可能性があるが、
今回はCPU推論の速度と検証時間を優先し0.5Bで固定した。

## 7. 検証できなかった範囲(切り分け)

今回「有料APIキーなし」で検証できたのは5段階ループ(Trace→Evaluate→Simulate→Improve→Protect)のうち、
**Trace(完全に検証)** と **Evaluate(決定論的eval限定で検証)** のみ。

- **Simulate**(失敗ケースをシミュレートユーザーで再現)・**Improve**(修正案の探索)・**Protect**(本番ゲートウェイ/
  ガードレール)は、公式クイックスタート・ドキュメントを見る限りLLMベースの評価・シミュレーションを前提としており、
  今回の検証スコープ(有料キーなし・LLM-as-judgeなし)では動作確認していない。これは「ツール側がLLM-as-judgeを
  前提にした設計」という性質上の制約であり、Routine実行環境の制約ではない。
- フロントエンドのサインアップUI(ブラウザ経由のオンボーディング)は未確認。ただしCLI経由で同じ結果(ユーザー作成・
  APIキー取得)を得られたため、機能としては欠落していない。
