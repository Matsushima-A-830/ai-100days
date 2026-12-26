---
title: "LLM観測基盤future-agiをセルフホストし、有料APIキーなしでTrace→Evalを通した"
emoji: "🔭"
type: "tech"
topics: ["ai", "llm", "observability", "opentelemetry", "docker"]
published: false
---

## これは何の記事か

本記事は、LLM/エージェントアプリのTrace(実行記録)・Evaluate(スコアリング)・Simulate(失敗再現)・Improve(改善案探索)・Protect(本番ガードレール)という5段階ループをうたうOSS [future-agi/future-agi](https://github.com/future-agi/future-agi)(コアはApache-2.0)を、**筆者のローカルPCでも再現できる構成で**セルフホストし、どこまで有料APIキーなしで動かせるかを実際に試した記録である。

先に結論を書いておく。

- Docker Composeによるセルフホスト自体は、コンテナのファイルディスクリプタ上限(`nofile`)をわずかに下げる設定変更だけで問題なく起動した。
- 評価対象の「エージェント」をローカルの小型オープンモデル(Qwen2.5-0.5B-Instruct、Apache-2.0)だけで動かし、`fi-instrumentation-otel`(OpenTelemetryベース)で計装したところ、送信した2トレース×4スパンがすべて正しい親子関係でセルフホスト先に記録された。**Trace機能は有料APIキーなしで完全に動く。**
- 一方、0.5Bという極小モデルに「2つのツールを使って問題を解け」という簡単な2問を解かせたところ、**両方ともツール選択を誤り、決定論的eval(LLM-as-judgeを使わない正解突き合わせ)で0/2の不正解**だった。これはツール自体の不具合ではなく、使ったモデルが小さすぎたことによる結果である。
- Simulate・Improve・Protectは公式ドキュメント上LLMベースの評価・シミュレーションを前提にしており、今回のスコープ(有料キーなし・LLM-as-judgeなし)では動作確認していない。

## future-agiとは

LLM/エージェントアプリの運用でよく課題になる「本番で何が起きているか分からない」「評価が属人的」「失敗が再発する」という問題に対し、OpenTelemetryベースの自動計装でTraceを集め、スコアリング(Evaluate)、失敗ケースの再現(Simulate)、修正案の探索(Improve、既存の合格ケースを壊さないものだけ採用)、本番トラフィックのゲートウェイ/ガードレール(Protect)までを1つのループとして提供するセルフホスト可能なOSS基盤である([GitHub](https://github.com/future-agi/future-agi))。マルチプロバイダー対応のLLMゲートウェイやMCPサーバーも同梱する。

:::message
リポジトリのコア部分は Apache-2.0。`futureagi/ee/` や `frontend/ee/` など `ee/` という名前のディレクトリ配下のみ Future AGI Enterprise License 1.0 が適用され、本番利用には有料サブスクリプションが必要。本検証では `ee/` 配下には一切触れていない。
:::

日本語记事は Zenn・Qiita・note のいずれでも見当たらず(2026-12-25時点でのリサーチPRで確認)、GitHub Trendingでは検証当日に約5.8k star・前日比+1,236starと急伸していた。

## 検証方針: 有料APIキーなし・LLM-as-judgeなし

本チャレンジは「当面は有料APIキー必須の候補を選ばない」という方針を取っている。future-agiの公式クイックスタートはOpenAI APIキーを前提にしているが、今回は以下の3点を徹底した。

1. 評価対象の「エージェント」はローカルの小型オープンモデル(Hugging Face `Qwen/Qwen2.5-0.5B-Instruct`, Apache-2.0)をCPU上で`transformers`で動かす自作スクリプトとし、OpenAI等の有料プロバイダーキーは使わない。
2. Evalは「LLM-as-judge」型(評価にも有料キーかFuture AGI managedモデルが必要)を避け、出力の数値を正解と突き合わせるだけの**コードベースの決定論的eval**のみを使う。
3. セルフホストはスタンドアロン構成(`./bin/install`)で、`--no-telemetry`を付けてデプロイテレメトリ送信を無効化する。

## セルフホスト: Docker Composeで起動

```bash
git clone --depth 1 https://github.com/future-agi/future-agi.git
cd future-agi
./bin/install --no-telemetry -y --skip-user-creation
```

これだけで動くはずだったが、実行環境(Docker-in-Dockerのサンドボックス)で以下のエラーに遭遇した。

```
Container futureagi-clickhouse-1 Error response from daemon: failed to create task for container:
failed to create shim task: OCI runtime create failed: runc create failed: unable to start container
process: error during container init: error setting rlimits for ready process:
error setting rlimit type 7: operation not permitted
```

原因を調べると、`docker-compose.yml` のClickHouseサービスが `ulimits.nofile` を `soft/hard: 262144` に設定しているのに対し、筆者の実行環境自体の `nofile` ハード上限(`ulimit -Hn`で確認)が `20000` だった。コンテナランタイムは自分自身のハード上限を超える値を子プロセスに設定できないため失敗していた。通常のサーバーやローカルPC(Docker-in-Dockerでない環境)であれば `nofile` のハード上限は `fs.nr_open`(多くの場合 `1048576`)程度まであり、この問題は起きないと見込まれる。

対処として、`docker-compose.override.yml` でClickHouseの `ulimits.nofile` を実行環境の上限内(`20000/20000`)に下げた。

```yaml
services:
  clickhouse:
    ulimits:
      nofile:
        soft: 20000
        hard: 20000
```

これを置いて再実行したところ、以下の通り成功した。

```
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

公式ドキュメントには「初回起動のマイグレーションは通常10〜15分」とあったが、実際には約2分強で完了した。`docker stats`で確認したメモリ使用量は app 1.45GiB・postgres 107.6MiB・clickhouse 87.1MiB程度で、公式が案内する「スタンドアロン構成 2vCPU/4GB目安」の範囲に収まっている。

インストール中、SQL Workbench機能(ClickHouseへの読み取り専用ユーザー自動作成)のプロビジョニングで1件、構文エラーの警告が出た。インストール自体はこれを無視して継続し、Trace機能には影響しなかった。

```
==> Provisioning SQL Workbench ClickHouse principal
  ! SQL Workbench ClickHouse provisioning returned non-zero (continuing): Code: 62. DB::Exception:
    Unrecognized token: Syntax error...
```

## ユーザー作成とAPIキー取得(CLIのみ)

`--skip-user-creation`で入れたため、初回ユーザーを別途作る必要があった。Djangoの管理コマンドとREST APIを直接叩けば、サインアップ画面を介さずにユーザー作成とAPIキー取得まで完結できる。

```bash
docker compose exec -T app python manage.py create_user \
  --email you@example.com --name "Your Name"
# User 'you@example.com' created successfully.

ACCESS=$(curl -s -X POST http://localhost:8000/accounts/token/ \
  -H "Content-Type: application/json" \
  -d '{"email":"you@example.com","password":"<password>"}' \
  | python3 -c "import sys,json;print(json.load(sys.stdin)['access'])")

curl -s http://localhost:8000/accounts/keys/ -H "Authorization: Bearer $ACCESS"
# => {"status":"success","data":{"api_key":"f4d6248c...","secret_key":"8aed73d0..."}}
```

## ローカルOSSモデルのエージェントでTraceを送信

評価対象として、2つのツール(四則演算の`calculator`と`km_to_miles`単位変換)を使って簡単な算数の文章題を解く最小のエージェントを自作した。LLM部分は`Qwen/Qwen2.5-0.5B-Instruct`(Apache-2.0)を`transformers`でCPUロードし、`fi-instrumentation-otel`でAGENT/LLM/TOOLの各スパンを計装した。

```python
from fi_instrumentation import register
from fi_instrumentation.fi_types import ProjectType

trace_provider = register(project_name="day-089-toy-agent", project_type=ProjectType.OBSERVE)
tracer = trace_provider.get_tracer(__name__)
```

```bash
FI_API_KEY="<api_key>" FI_SECRET_KEY="<secret_key>" \
FI_BASE_URL="http://localhost:8000" FI_TRACES_URL="http://localhost:4318" \
python toy_agent.py
```

セルフホストしたClickHouseの`spans`テーブルを直接クエリし、送信した2トレース×4スパンが正しい親子関係・種別(AGENT→LLM→TOOL→LLM)・入出力つきで記録されていることを確認した。

```sql
SELECT name, observation_type, status FROM spans
WHERE project_id = toUUID('d11b4e56-8dd5-4c69-8dcc-cbefb23372f6') ORDER BY start_time
```

```
name               observation_type  status
toy_agent_run      agent             OK
plan_step          llm               OK
tool:km_to_miles   tool              OK
summarize_step     llm               OK
(タスク2も同様の4行)
```

REST API `GET /tracer/project/` でも `"name": "day-089-toy-agent", "trace_count": 2` と表示され、プロジェクト単位の集計も機能していることを確認した。**Trace機能は、有料APIキーもクラウドアカウントも使わずに完全に動作した。**

## 決定論的eval: 0.5Bモデルは2問とも不正解

LLM-as-judgeを避けるため、最終回答のテキストから正規表現で数値を抽出し、手計算した正解と許容誤差内で一致するかだけを判定するスクリプトを書いた(評価用LLM・APIキー不要)。

```python
def extract_number(text: str):
    matches = re.findall(r"-?\d+(?:\.\d+)?", text)
    return float(matches[-1]) if matches else None
```

結果は以下の通りである。

| タスク | 正解 | モデルの回答 | 一致 | 原因 |
|---|---|---|---|---|
| 列車182km、トンネル15km→マイル | 103.77 mi | 113.09 mi | ✗ | `calculator`を呼ばず182kmをそのまま`km_to_miles`に渡した(トンネル分を引いていない) |
| (12\*7)-9 | 75 | 7.46 | ✗ | `calculator`ではなく`km_to_miles(12)`を誤って選択 |

0.5Bという極小モデルは、どちらの問題でも**ツール選択(プランニング)の段階で間違えた**。四則演算が必要な場面で単位変換ツールを選ぶという、人間からすると明らかな誤りである。これは「トレース基盤自体は正しく動いている」ことと、「極小モデルでは単純な2ツールのタスクでもツール選択を誤りうる」ことの両方を示す結果になった。より大きいローカルモデル(1.5B〜7B級)であれば改善する可能性があるが、今回はCPU推論の速度と検証時間を優先し0.5Bに固定した。

## 検証できなかった範囲

今回有料APIキーなしで検証できたのは、5段階ループ(Trace→Evaluate→Simulate→Improve→Protect)のうち**TraceとEvaluate(決定論的eval限定)のみ**である。Simulate(失敗ケースのシミュレートユーザー再現)・Improve(修正案の探索)・Protectは、公式ドキュメントを見る限りLLMベースの評価・シミュレーションを前提にした設計であり、今回のスコープでは動作確認していない。これはツール側の設計上の性質であり、検証環境固有の制約ではない。

## まとめ

future-agiのコア(Apache-2.0)部分は、Docker Composeで素直にセルフホストでき、OpenTelemetryベースの計装もローカルのオープンモデルだけで最後まで動かすことができた。一方で「自己改善ループ」をうたう製品の評価部分を有料キーなしで最後まで試そうとすると、どうしても「評価対象モデルの質」というもう1つの変数にぶつかる。今回は0.5Bという極小モデルを選んだことでツール選択の失敗という形で可視化されたが、これはfuture-agi自体の欠陥ではなく、観測基盤と評価対象モデルは別の軸で検証すべきだという当たり前の教訓を再確認する結果になった。

## 出典・ライセンス

- [future-agi/future-agi](https://github.com/future-agi/future-agi) — コアはApache-2.0。`ee/`配下のみFuture AGI Enterprise License 1.0。
- [Qwen/Qwen2.5-0.5B-Instruct](https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct) — Apache-2.0。
- 再現手順の詳細は実験リポジトリの `experiments/day-089/README.md` と `results.md` を参照。
