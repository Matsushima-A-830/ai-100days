# Day 089: future-agi/future-agi をセルフホストし、有料APIキーなしでTrace→Evalを通す

対象リポジトリ: https://github.com/future-agi/future-agi (Apache-2.0。`futureagi/ee/`等 `ee/` 配下のみ別途
Future AGI Enterprise License、エンタープライズ機能でありこの検証では使わない)

詳しい経緯・結果は [results.md](./results.md) を参照。ここでは再現手順のみをまとめる。

## 前提

- Docker + Docker Compose(v2)が動く環境。
- Python 3.10+ と ~2GB程度の空きディスク(Qwen2.5-0.5B-Instructのダウンロード用)。
- 有料LLM APIキーは不要。

## 1. future-agi をセルフホストする

```bash
git clone --depth 1 https://github.com/future-agi/future-agi.git
cd future-agi

# Docker-in-Docker環境などで ulimit -Hn が低い(例: 20000)場合のみ必要。
# 通常のサーバー/ローカルPCでは不要(nofile上限が十分高いため)。
cat > docker-compose.override.yml <<'EOF'
services:
  clickhouse:
    ulimits:
      nofile:
        soft: 20000
        hard: 20000
EOF

./bin/install --no-telemetry -y --skip-user-creation
```

数分でセットアップ完了。UI (http://localhost:3000)・API (http://localhost:8000)・OTLPコレクター
(http://localhost:4318) が立ち上がる。

## 2. ブラウザなしでユーザー作成・APIキー取得

```bash
docker compose exec -T app python manage.py create_user \
  --email you@example.com --name "Your Name"
# パスワードを対話入力(またはpipe)

ACCESS=$(curl -s -X POST http://localhost:8000/accounts/token/ \
  -H "Content-Type: application/json" \
  -d '{"email":"you@example.com","password":"<password>"}' \
  | python3 -c "import sys,json;print(json.load(sys.stdin)['access'])")

curl -s http://localhost:8000/accounts/keys/ -H "Authorization: Bearer $ACCESS"
# => {"status":"success","data":{"api_key":"...","secret_key":"..."}}
```

## 3. ローカルOSSモデルのエージェントを動かしてTraceを送る

このディレクトリで:

```bash
python3 -m venv .venv-agent
.venv-agent/bin/pip install torch transformers accelerate fi-instrumentation-otel opentelemetry-exporter-otlp

FI_API_KEY="<api_key>" FI_SECRET_KEY="<secret_key>" \
FI_BASE_URL="http://localhost:8000" FI_TRACES_URL="http://localhost:4318" \
.venv-agent/bin/python toy_agent.py
```

`toy_agent.py` が `agent_run_results.json` を書き出す。初回実行時に Hugging Face から
`Qwen/Qwen2.5-0.5B-Instruct` (Apache-2.0) を自動ダウンロードする。

## 4. 決定論的eval(LLM-as-judgeなし)を実行

```bash
.venv-agent/bin/python deterministic_eval.py
```

`eval_results.json` に出力。正規表現で取り出した最終回答の数値を、手計算した正解と突き合わせるだけで、
評価用LLM・APIキーは使わない。

## 5. セルフホストしたダッシュボードでTraceを確認

ブラウザが使える環境なら http://localhost:3000 の Tracing から `day-089-toy-agent` プロジェクトを開く。
CLIから確認する場合は ClickHouse に直接クエリできる(パスワードは `.env` の `CH_PASSWORD`):

```bash
docker compose exec -T clickhouse clickhouse-client --password "$(grep ^CH_PASSWORD .env | cut -d= -f2)" -q \
  "SELECT name, observation_type, status FROM spans WHERE project_id = toUUID('<project-id>') ORDER BY start_time"
```

## 後片付け

```bash
docker compose down -v   # ボリュームも含めて削除
```
