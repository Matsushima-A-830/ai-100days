# Day 078 — AutoRAG Agent (Dazzi) の Lite モードでローカルファイル横断検索を試す

## 対象

- https://github.com/Marker-Inc-Korea/AutoRAG (npm: `@autorag/librarian`, Apache-2.0)
- デスクトップアプリ名は Dazzi。本検証は有料の Dazzi Models / クラウドAPIキーを使わない
  「Lite」モード(ハイブリッド検索のみ、生成回答なし)に絞っている。

## ⚠️ ローカル検証が必要

本Routine実行環境では、Liteモードの検索が依存する `minsync` バイナリの取得(GitHub Releaseから
のプリビルド取得、失敗時のcargoソースビルドのいずれの経路も)がRoutine環境固有の制約でブロック
され、検索系の機能(ハイブリッド検索・ファイル名検索・重複検出)を実際に動かして確認できなかった。
詳細は `results.md` 参照。人間の手元PC(制約のない通常のネットワーク)で、以下の**公式手順そのまま**
を実行し、実際の検索結果を確認してほしい。

```bash
# 公式の最短手順(本検証環境のCDN/GitHub制限とは無関係に、通常のネットワークでは
# そのまま動くはず)
bun install -g @autorag/librarian   # または: npm install -g @autorag/librarian

mkdir -p /tmp/autorag-day078-samples/{hr,finance,eng}
cat > /tmp/autorag-day078-samples/hr/remote-work-policy.md <<'EOF'
# Remote Work Policy (2026 revision)

Employees may work remotely up to 3 days per week with manager approval.
Full-time remote work requires a written exception request submitted to HR
at least 2 weeks in advance. Equipment stipend is 500 USD per year for
home office setup. This policy does not apply to on-site support staff.
EOF
cat > /tmp/autorag-day078-samples/hr/expense-reimbursement.md <<'EOF'
# Expense Reimbursement Guide

To request reimbursement for a refund of a cancelled business trip, submit
the receipt and the refund approval policy form within 30 days. Refund
approval requires sign-off from your direct manager and finance. Amounts
over 1000 USD require VP approval. Reimbursement is processed within 10
business days after approval.
EOF
cat > /tmp/autorag-day078-samples/finance/q3-budget-notes.md <<'EOF'
# Q3 Budget Notes

Marketing spend increased 12% quarter over quarter due to the autumn
campaign. Engineering headcount budget was flat. Office supplies refund
requests from the Seoul office were delayed because the refund approval
policy was updated mid-quarter without notice to the finance team.
EOF
cat > /tmp/autorag-day078-samples/eng/deploy-runbook.md <<'EOF'
# Deploy Runbook

Run `make release` from the main branch. Canary rollout is 10% of traffic
for 30 minutes before full rollout. Roll back immediately if error rate
exceeds 2%. This runbook has nothing to do with refunds or HR policy.
EOF
cat > /tmp/autorag-day078-samples/eng/architecture-overview.txt <<'EOF'
System architecture overview: the API gateway routes requests to the
search service, which queries both a keyword index and a vector index,
merges results, and returns them to the client. No LLM call happens on
this path unless the client explicitly asks for a generated answer.
EOF

autorag lite init --search-paths /tmp/autorag-day078-samples --workspace "$HOME/.autorag/workspace"
autorag refresh --json
autorag lite retrieve "refund approval policy" --top-k 5 --json

# 比較用: 単純なgrepでの全文検索(remote-work-policy.mdは"refund"という単語を含まないため
# ここではヒットしない。AutoRAGがこのファイルを意味的に拾えるかどうかを確認する)
grep -ril "refund" /tmp/autorag-day078-samples
```

## 本Routineで実際に実行したコマンド(再現用、インストール部分のみ workaround あり)

公式の `bun install -g @autorag/librarian` は本環境では `xlsx@0.20.3` の取得先
`cdn.sheetjs.com` が403でブロックされ失敗した(Routine環境の制約、詳細はresults.md)。
検証を進めるため、ローカルプロジェクトで `xlsx` だけ npm registry 上の旧バージョンに
差し替えてインストールした。**人間の手元環境では、このworkaroundなしで公式コマンドが
そのまま通るはず。**

```bash
mkdir day078-install && cd day078-install
cat > package.json <<'EOF'
{
  "name": "day078-autorag-test",
  "private": true,
  "dependencies": { "@autorag/librarian": "latest" },
  "overrides": { "xlsx": "0.18.5" }
}
EOF
npm install
AUTORAG=./node_modules/.bin/autorag
node "$AUTORAG" lite init --search-paths <samples-dir> --workspace <workspace-dir>
node "$AUTORAG" refresh --json   # → minsync取得に失敗(results.md参照)
```

`minsync`のソースビルド経路も手動で確認した(`protoc`が必要、その後`lindera.dev`への
到達性が必要になった。いずれもresults.md参照)。

```bash
apt-get install -y protobuf-compiler
cargo install minsync --version 0.7.9 --locked --root <dir>
```
