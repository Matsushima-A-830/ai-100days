---
title: "AIエージェントに「サイトの裏側の通信を見てAPIクライアントを作って」と頼んだら、観測せずに言い当ててきた話"
emoji: "🕵️"
type: "tech"
topics: ["ai", "llm", "python", "claudecode", "huggingface"]
published: false
---

## 要約

- GitHubで14,000star超、GitHub Trending Pythonで連日上位の [`kalil0321/reverse-api-engineer`](https://github.com/kalil0321/reverse-api-engineer)(MIT license、CLI名 `reverse-api-engineer`)を実際に動かした。
- 「ブラウザ操作の裏側で発行される通信を観測し、AIエージェントに型付きAPIクライアントを生成させる」ツールだが、検証対象に選んだHugging Faceの Daily Papers ページ(`https://huggingface.co/papers`)では、一覧データを読み込むための追加の通信が**そもそも発生していなかった**。
- それでもエージェントは `GET /api/daily_papers` という(公式ドキュメントには見当たらない)エンドポイントを自力で見つけて検証し、実際に動くPythonクライアントを生成した。「観測して発見した」のではなく「知識で言い当てて検証した」結果だった、という点を正直に書く。

## きっかけ

本チャレンジでは毎日、海外で話題になっているAI関連のOSS・論文を実際に動かして検証している。今日選んだのは `reverse-api-engineer`(通称 `rae`)というCLIツールだ。READMEの謳い文句はシンプルで、「ドキュメント化されていないWebサイトを、ブラウザでの手動操作やAIエージェントによる自律操作を通じて観測し、その裏側で発行されている実際のHTTPリクエストから型付きのAPIクライアントコードを生成する」というもの。しかもMITライセンスで、コード生成エージェントとして手元の `claude` CLI(本チャレンジで常用しているClaude Code自身)を指定すれば、追加の有料APIキーなしで動く。本チャレンジの「有料APIキー不要」という方針にもぴったり合う候補だった。

検証対象サイトの選定では、利用規約・robots.txtでAPIアクセスが問題にならない公開サイトに限定する必要がある。今回はHugging Faceの Daily Papers ページ(`https://huggingface.co/papers`、その日話題になっている論文をupvote数付きで並べているページ)を選んだ。robots.txtは全エージェントに `Allow: /` で、認証不要・読み取り専用の範囲に絞って検証した。

## やったこと

```bash
# インストール(MIT、有料APIキー不要)
uv tool install reverse-api-engineer
```

既定のブラウザ自動操作プロバイダは `chrome-mcp`(手元で起動中の実ブラウザにリモートデバッグ接続する方式)だったため、サーバー上でそのまま動かすには設定変更が必要だった。

```bash
$ reverse-api-engineer agent --dry-run -p test -u https://example.com --json
{"error": "chrome-mcp:auto-connect: Chrome remote debugging is not enabled; ...",
 "error_kind": "config_invalid", ...}
```

設定ファイル(`~/.reverse-api/config.json`)で `agent_provider` を `"auto"`(Playwright MCPベース)に切り替えると、`--headless` と組み合わせてヘッドレス実行できた。

```bash
mkdir -p ~/.reverse-api
echo '{"agent_provider": "auto"}' > ~/.reverse-api/config.json
```

本番実行はこのコマンド一つ。

```bash
reverse-api-engineer agent \
  -p "Browse https://huggingface.co/papers (the Daily Papers page) and capture the network \
request(s) the page makes to load the list of today's papers (titles and upvote counts). \
Generate a Python client script with a function get_daily_papers() that calls the same endpoint \
directly (no browser) with the requests library, and returns a list of dicts with at least \
'title' and 'upvotes' for each paper. Print the first 5 results when run as a script." \
  -u "https://huggingface.co/papers" \
  --headless --no-interactive --json-stream --effort low --max-cost 3
```

終了コード0。所要時間は数分で、コストは `total_cost_usd: 0.282`(Claude Codeのセッション経由。別途のAPI課金は無い)と出力に含まれていた。

## 結果: クライアントは動いた

生成されたPythonスクリプトはこういうものだった(抜粋)。

```python
API_URL = "https://huggingface.co/api/daily_papers"

def get_daily_papers(date: str | None = None) -> list[dict]:
    """All papers of one day, in the API's order (most upvoted first)."""
    date = date or get_latest_date()
    ...
```

エージェント自身がその場で実行した結果と、私が独立に同じスクリプトを再実行した結果は、件数(21件)もタイトル・upvote数・順序もすべて一致した。

```
$ python3 generated/api_client.py
21 papers for 2026-12-28
[
  {
    "id": "2612.41456",
    "title": "One Native MLLM to Unify Streaming Spatial Reasoning and Reconstruction",
    "upvotes": 84,
    "date": "2026-12-28",
    "url": "https://huggingface.co/papers/2612.41456"
  },
  {
    "id": "2612.34357",
    "title": "Angle-Scheduled Muon: Replacing Implicit Step Decay with an Explicit Schedule",
    "upvotes": 53,
    "date": "2026-12-28",
    "url": "https://huggingface.co/papers/2612.34357"
  }
  // ... 以下省略、全文はresults.md参照
]
```

ページのHTML(約352KB)から一覧データを手で探し出すには、`data-target="DailyPapers" data-props="..."` という属性の中に埋め込まれた、HTMLエスケープ済みの約12万文字のJSON文字列を見つけてパースする必要がある。生成されたクライアントを使えば、関数を1つ呼ぶだけで同じデータが構造化された状態で手に入る。この部分だけ見れば、ツールは期待通りに動いたと言える。

## 葛藤: 「観測して発見した」のか?

ログを読み返していて引っかかったことがある。エージェントの最初の一手は、ブラウザを開く前に、Bashで `curl` を使って対象ページと**候補エンドポイント `https://huggingface.co/api/daily_papers` を直接**叩くことだった。ブラウザでの観測はその後に行われている。

実際にPlaywright経由で記録したHAR(通信記録)を見ると、理由がわかった。このページは一覧データをサーバーサイドでHTMLに埋め込んで返しており、ブラウザが一覧のために追加の通信を発行することは一度もなかった。記録された `huggingface.co` 宛ての通信は、ページ本体のGET・画像/動画アセットのGET、そして計測用と思われる `POST /api/event` だけだった。

つまり、**このツールの核心である「ブラウザの裏側の通信を観測して未知のAPIを発見する」という工程は、この検証対象では実質的に発生しなかった**。エージェントはそれでも、自分が最初に直接試したエンドポイントがページに埋め込まれたJSONと一致することを検証スクリプトで確認し、正しい結果にたどり着いていた。`GET /api/daily_papers` というエンドポイントは、Hugging Face公式のAPIドキュメント(`https://huggingface.co/docs/hub/api`)や公式SDKである `huggingface_hub` のドキュメントを検索した範囲では見当たらなかった。エージェントがこのエンドポイントをどうやって知っていたのか(学習データ由来の一般知識か、命名規則からの推測か)はログからは特定できない。

## 学び・気づき

結果だけ見れば「ドキュメントの無いAPIを自動でクライアント化できた」という成功談になる。だが過程をきちんと見ると、今回起きたのは「ブラウザの通信を観測してAPIを発見した」ことではなく、「モデルが元々知っていた(か推測した)エンドポイントを、埋め込みデータと突き合わせて検証した」ことだった。結果の正しさを担保しているのはこの検証ステップであり、「通信を観測する」という宣伝文句そのものではない。

これは裏を返せば、このツールが単なる「HARをパースするだけのスクリプト」ではなく、LLMエージェントとして柔軟に振る舞っている証拠でもある。観測すべき通信が無ければ別の手段(直接探索+既存データとの突き合わせ)に切り替えて検証まで行う、という点はむしろ頑健だと感じた。一方で、ツールの触れ込みを額面通りに「ブラウザ観測ベースの自動リバースエンジニアリング」として紹介するのは、少なくとも今回の対象サイトに関しては正確ではない。検証対象によって「何が起きているか」は変わりうるので、生成されたクライアントを使う前には、今回のように実際の通信記録(HAR)を自分の目で確認する一手間が要る、ということを学んだ。

なお、upvote数はその瞬間の値であり、約1分間隔で取得し直しただけで複数件が変動していることも確認した(`results.md` 参照)。生成されたクライアントのREADME(ツール自身が書いたもの)にもこの注記が含まれており、この点はエージェントが自分で気づいて書き残していた。

## 参考

- ツール: [kalil0321/reverse-api-engineer](https://github.com/kalil0321/reverse-api-engineer)(MIT License)
- 検証対象: [Hugging Face Daily Papers](https://huggingface.co/papers)
- 検証ログ・生成コード・HARファイル全文: 本リポジトリの `experiments/day-091/`
