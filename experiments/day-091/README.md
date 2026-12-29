# Day 091: reverse-api-engineer (rae) で Hugging Face Daily Papers の裏側APIを型付きクライアントに変換する

- 対象ツール: [kalil0321/reverse-api-engineer](https://github.com/kalil0321/reverse-api-engineer) (MIT license)
- 検証日: 2026-12-29
- 検証対象サイト: https://huggingface.co/papers (Hugging Face Daily Papers)
  - 選定理由: robots.txt は `Allow: /`(全エージェント許可、クロール遅延指定なし)。認証不要の公開ページで、
    裏側のAPIも認証不要の読み取り専用。対象APIへのリクエストは検証全体で6回のみ(間隔1秒以上)。

## 再現手順

```bash
# 1. ツールのインストール(有料APIキー不要)
uv tool install reverse-api-engineer

# 2. agent_provider を "auto"(Playwright MCPベース)に設定
#    既定の "chrome-mcp" は手元で起動中の実ブラウザへのリモートデバッグ接続が必要で、
#    サーバー環境では使えないため。
mkdir -p ~/.reverse-api
echo '{"agent_provider": "auto"}' > ~/.reverse-api/config.json

# 3. エージェントモードで実行(コード生成エージェントはClaude Code自身。
#    ANTHROPIC_API_KEY は未設定のまま、ローカルの claude CLI のセッション認証で動いた)
reverse-api-engineer agent \
  -p "Browse https://huggingface.co/papers (the Daily Papers page) and capture the network request(s) the page makes to load the list of today's papers (titles and upvote counts). Generate a Python client script with a function get_daily_papers() that calls the same endpoint directly (no browser) with the requests library, and returns a list of dicts with at least 'title' and 'upvotes' for each paper. Print the first 5 results when run as a script." \
  -u "https://huggingface.co/papers" \
  --headless --no-interactive --json-stream --effort low --max-cost 3

# 4. 生成されたクライアントを独立に実行して再検証
python3 generated/api_client.py
```

生成物は `generated/api_client.py`(クライアント本体)・`generated/README.md`(ツール自身が書いた説明)・
`generated/requirements.txt`。実行時の進捗ログ全体は `rae_run.jsonl`、Playwrightが記録した実際の通信は
`network_capture.har` に残している。

## 検証内容

1. `reverse-api-engineer agent` にHugging FaceのDaily Papersページを与え、「ページが一覧を読み込むために
   発行する通信を観測し、同じエンドポイントを直接叩くPythonクライアントを生成する」よう指示した。
2. エージェント(Claude、effort=low)はまずcurlで対象ページと候補エンドポイントを直接調べ、続けてPlaywright
   MCP経由で実際にページを開いて発生した通信をHARとして記録し、両者を突き合わせた。
3. 生成された `api_client.py` を、生成した本人(エージェント)がその場で実行して検証し、さらに私自身が
   同じスクリプトを独立に再実行して結果が一致することを確認した(`results.md` 参照)。
4. 「エンドポイントを知らない状態でページのHTMLを読み解く」作業と、「生成されたクライアントを1関数呼ぶ」
   作業のBefore/Afterを比較した。

## 結論(先取り)

このページは一覧をサーバーサイドでHTMLに埋め込んで返しており、ブラウザが一覧のために追加のXHR/fetchを
発行することはなかった(`network_capture.har` で確認可能。ページ本体のGETと画像・動画アセット、計測用の
`POST /api/event` のみ)。つまり「ブラウザの通信を観測して未知のAPIを発見する」というこのツールの売り文句の
中核部分は、少なくともこのサイトでは実際には発生しなかった。それでもエージェントは `GET /api/daily_papers`
という(Hugging Face公式のAPIドキュメントには見当たらない)エンドポイントを直接試し、ページに埋め込まれた
JSONと突き合わせて正しいことを検証した上でクライアントを生成した。詳細は `results.md`。
