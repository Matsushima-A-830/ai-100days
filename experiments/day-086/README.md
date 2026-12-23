# Day 086 — mvanhorn/last30days-skill

コーディングエージェント向けのリサーチAgent Skill「last30days」(`/last30days <topic>`)を検証した。
Reddit・Hacker News・GitHub・Polymarket等を横断検索し、出典付きで直近30日の話題をまとめてくれる
という触れ込みで、本Routine自身が毎朝行っている「情報源を巡回してネタ候補を探す」作業と同じ領域の
ツールのため、自己言及的な検証候補として選んだ。

- 出典: https://github.com/mvanhorn/last30days-skill
- ライセンス: MIT (`LICENSE`)
- 前提条件: Python 3.12+(システムの3.13.18でそのまま満たした)。`last30days.py`自体は標準ライブラリ
  のみで動き、追加の`pip install`は不要。キー不要の`reddit`/`hackernews`/`polymarket`/`github`の
  4ソースに絞って検証(有料APIキーが必要なX/TikTok/YouTube等は対象外)。

詳細な実行ログは [`results.md`](./results.md)、生ログは [`logs/`](./logs/) を参照。

## 再現手順

```bash
# 1. リポジトリを取得
git clone --depth 1 https://github.com/mvanhorn/last30days-skill.git
cd last30days-skill/skills/last30days

# 2. Python 3.12+ を確認(追加インストール不要)
python3 --version

# 3. 現状(キー・設定なし)での自己診断
python3 scripts/last30days.py --diagnose

# 4. キー不要ソースでトピック検索(本Routineと同じ領域のトピック例)
python3 scripts/last30days.py "AI coding agent skills and plugins" \
  --auto-resolve --search reddit,hackernews,github,polymarket --emit md --days 30

# 5. 本チャレンジの朝リサーチ(2026-12-22, PR #297)が見つけた話題と同じトピックで突き合わせ
python3 scripts/last30days.py "NVIDIA garak LLM red teaming" \
  --search github --auto-resolve --emit md --days 30

# 6. トレンド一覧(discovery)モード
python3 scripts/last30days.py --discover --auto-resolve --emit md
```

## ローカル検証が必要な点

本Routineのクラウド実行環境では、ネットワーク許可リストの都合で `www.reddit.com` /
`hn.algolia.com` / `gamma-api.polymarket.com` への接続が拒否され(`results.md`参照)、
Reddit・Hacker News・Polymarketの3ソースは未検証のまま残っている。GitHubソース経由の検索・
比較結果は実際に動作確認済みのため記事の主役にしたが、「4ソース全部」での比較は
ローカル環境で上記コマンド(手順4・6)をそのまま再実行して確認してほしい。
