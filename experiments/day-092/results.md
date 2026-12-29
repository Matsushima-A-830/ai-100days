# Day 092 検証結果: reverse-api-engineer (rae) 0.20.0

## 環境

- `uv tool install reverse-api-engineer` でインストール。バージョン 0.20.0。
- `reverse-api-engineer --version` / `reverse-api-engineer -h` で確認した実際のサブコマンドは
  `agent` / `engineer` / `run` / `batch` / `check` / `list` / `show` / `purge` で、
  backlog.md調査時点の想定(manual/agent/engineerの3モード)とは実際のCLI構成が異なっていた
  (`agent`がブラウザ操作による捕捉と型付きクライアント生成を1コマンドで両方行う。`engineer`は
  `agent`で作った過去の捕捉結果を元に再生成する専用コマンドで、外部HARファイルをそのまま読み込む
  独立の「manual」サブコマンドは見当たらなかった)。
- コード生成エージェントのSDKは既定で `sdk: claude`。`ANTHROPIC_API_KEY` は設定していないが、
  `claude_agent_sdk` がローカルの `claude` CLI(v2.1.358, 本Routine実行環境に既にインストール済み)
  のセッション認証を利用して動作した。`--dry-run` では
  `"sdk:claude": "warn: ANTHROPIC_API_KEY not set in env (the SDK may still resolve auth via a config file)"`
  という警告が出るが、実行には支障なかった。**有料APIキーは一切設定・使用していない。**
- ブラウザ自動操作のプロバイダは既定が `chrome-mcp`(ユーザーの実ブラウザへのリモートデバッグ接続が前提)で、
  サーバー環境ではそのままでは動かない:
  ```
  $ reverse-api-engineer agent --dry-run -p test -u https://example.com --json
  {"error": "chrome-mcp:auto-connect: Chrome remote debugging is not enabled; ...", "error_kind": "config_invalid", ...}
  ```
  `~/.reverse-api/config.json` に `{"agent_provider": "auto"}` を書くとPlaywright MCPベースの
  プロバイダに切り替わり、`--headless` 併用で動いた。これはRoutine実行環境固有の制約ではなく、
  「GUIブラウザが前提のデフォルト設定」というツール自体の性質であり、人間のローカルPCでも
  (ブラウザを常時起動してリモートデバッグを有効にしない限り)同じ設定変更が必要になる。
- 本Routine実行環境のネットワークは許可リスト制で、huggingface.co系ホストと主要パッケージレジストリ
  (npm/PyPI等)のみ到達可能で、任意の外部サイトには到達できない。このためWeb検索候補に挙がっていた
  天気API等の候補には最初から到達できず、**到達可能な huggingface.co を検証対象として選び直した**
  (今日選んだ候補のURLはkalil0321/reverse-api-engineer自体であり、対象サイトはtoday.mdの指示通り
  「利用規約上問題のない公開APIサイト」から自分で選定する設計だったため、ネットワーク到達性も選定条件に
  加えた。ツール自体の検証は完了しており、ローカル検証エスカレーションは不要)。

## 実行したコマンドと結果

```bash
$ mkdir -p ~/.reverse-api && echo '{"agent_provider": "auto"}' > ~/.reverse-api/config.json

$ reverse-api-engineer agent \
    -p "Browse https://huggingface.co/papers (the Daily Papers page) and capture the network \
request(s) the page makes to load the list of today's papers (titles and upvote counts). \
Generate a Python client script with a function get_daily_papers() that calls the same endpoint \
directly (no browser) with the requests library, and returns a list of dicts with at least \
'title' and 'upvotes' for each paper. Print the first 5 results when run as a script." \
    -u "https://huggingface.co/papers" \
    --headless --no-interactive --json-stream --effort low --max-cost 3
```

終了コード 0。実行時間は数分、エージェントのトークン使用量は
`input_tokens: 14, output_tokens: 6798, cache_read_tokens: 228472, cache_write_tokens: 47786`、
`total_cost_usd: 0.282`(Claude Code自身のセッション経由。別途のAPI課金は発生していない)。

### エージェントの挙動(ログより)

1. まずBashでcurlを使い、対象ページ(`https://huggingface.co/papers`)のHTMLと、
   `https://huggingface.co/api/daily_papers` という候補エンドポイントを**ブラウザを開く前に**
   直接叩いて200を確認した。
2. 続けてPlaywright MCP経由で実際にヘッドレスブラウザでページを開き、`browser_network_requests`で
   発生した通信を確認した。
3. 得られたHAR(`network_capture.har`、134エントリ)を精査すると、一覧データのための追加の
   XHR/fetchは一件も発生していなかった。huggingface.co宛ての実通信は以下のみ:
   - `GET https://huggingface.co/papers` → 200 (ページ本体。一覧データは `data-target="DailyPapers"`
     の `data-props` 属性に埋め込まれたJSON、約120,444文字)
   - 画像・動画アセットのGET多数
   - `POST https://huggingface.co/api/event` → 202(アクセス計測と思われる)
4. つまり **「ブラウザの裏側の通信を観測して未知のAPIを発見する」というこのツールの核となる前提は、
   このページでは成立しなかった**(ページがサーバーサイドレンダリングで一覧を返しているため)。
   エージェントはそれでも、ステップ1で直接試した `/api/daily_papers` が埋め込みJSONと一致することを
   自分で検証し(ページに埋め込まれたデータと、生成したクライアントの出力を突き合わせて
   `21 21 True True` と一致を確認するPythonコードを実行していた)、その上でクライアントを確定させた。
   - 同エンドポイントはHugging Face公式ドキュメント (`https://huggingface.co/docs/hub/api`) を
     検索した範囲では見当たらなかった(`daily_papers` という文字列がページ内に無い)。
     公式SDKである `huggingface_hub` のドキュメント化されたAPIでもない。
   - このエンドポイントをエージェントがどうやって知っていたか(学習データ由来の一般知識か、
     命名規則からの推測か)はログからは特定できない。**「観測」ではなく「知識+検証」で
     エンドポイントに辿り着いた**という点は、このツールを評価する上で重要な事実として正直に書く。

### 生成されたクライアント

`generated/api_client.py`(抜粋、全文はファイル参照):

```python
API_URL = "https://huggingface.co/api/daily_papers"

def get_daily_papers(date: str | None = None) -> list[dict]:
    """All papers of one day, in the API's order (most upvoted first)."""
    date = date or get_latest_date()
    ...
```

エージェント自身がその場で実行した結果:

```
21 papers for 2026-12-28
[
  {"id": "2612.41456", "title": "One Native MLLM to Unify Streaming Spatial Reasoning and Reconstruction", "upvotes": 84, "date": "2026-12-28", "url": "https://huggingface.co/papers/2612.41456"},
  {"id": "2612.34357", "title": "Angle-Scheduled Muon: Replacing Implicit Step Decay with an Explicit Schedule", "upvotes": 53, ...},
  ...
]
```

### 私自身による独立再実行(検証のための再現)

```bash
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
  },
  {
    "id": "2612.37610",
    "title": "Speak, Plan, Switch: A Benchmark and Interactive Agent Harness for Acting on Evolving User Intent",
    "upvotes": 30,
    "date": "2026-12-28",
    "url": "https://huggingface.co/papers/2612.37610"
  },
  {
    "id": "2612.39241",
    "title": "Don't Just Flag Errors, Show Models a Way Forward - SteerGen: Steering LLM agents with data-temporal policies",
    "upvotes": 15,
    "date": "2026-12-28",
    "url": "https://huggingface.co/papers/2612.39241"
  },
  {
    "id": "2612.41334",
    "title": "NumericBridge: Mitigating Numerical Discrepancies in Existing GPU and NPU Stacks at Scale",
    "upvotes": 14,
    "date": "2026-12-28",
    "url": "https://huggingface.co/papers/2612.41334"
  }
]
```

生成直後と独立再実行で、件数(21件)・1〜5位のタイトルとupvotes・順序がすべて一致した。

### Before/After比較

- **Before(エンドポイントを知らない状態)**: ページのHTML(約352KB)を取得し、一覧データがどこにあるか
  自力で探す必要がある。実際には `data-target="DailyPapers" data-props="..."` という属性の中に、
  HTMLエスケープされた約120,444文字のJSON文字列として埋め込まれており、目視や単純なgrepでは
  パース困難(`before/date_vs_nodate_check.log` 参照、該当箇所の抽出には正規表現+HTMLアンエスケープ+
  JSONパースが必要)。
- **After(生成されたクライアント)**: `from generated.api_client import get_daily_papers; get_daily_papers()`
  の1行で、タイトル・upvotes・URL・日付が構造化された状態で21件取得できる。

### 追加確認: upvotesの値は時間とともに変わる(ライブデータの注記)

`date=` 指定ありと無しで同日のデータを約1分の間隔で2回取得し、比較した
(`before/date_vs_nodate_check.log`):

```
no-date list matching 12-28 ids: 21 date= list ids: 21
differences: {'2612.37753': (6, 5), '2612.37545': (11, 10), '2612.27098': (14, 13), '2612.27322': (6, 1)}
```

upvotesは閲覧しているその瞬間の値であり、数分違うだけで変わりうる。クライアントの `generated/README.md`
内の注記(ツール自身が書いたもの)でもこの点に触れている。記事の数値はいずれもこのPRをまとめた時点
(2026-12-28〜29付近)で取得したスナップショットである。

## ライセンス・利用規約

- `reverse-api-engineer` 本体: MIT License。
- 検証対象(Hugging Face `huggingface.co/papers` および `/api/daily_papers`): robots.txt (2026-12-29取得)
  は `User-agent: * / Allow: /` で全面許可、Crawl-delay指定なし。利用規約
  (`https://huggingface.co/terms-of-service`)は生成されたクライアントのREADMEに
  「使用前に読むこと」と記載されているが、本検証では認証不要の読み取り専用公開APIに対し、
  1秒以上の間隔を空けて合計6回のGETのみを行っており、過度な負荷はかけていない。

## 総括

- 有料APIキー不要で、`uv tool install` だけで導入でき、今日の検証は6時間以内(実質1時間未満)で完結した。
- 生成されたクライアントは実際に動作し、独立再実行でも結果が再現した。**「動いた」と言えるのはここまで。**
- ただし今回選んだ対象サイトでは、ツールの売り文句の核心である「ブラウザの裏側の通信を観測する」工程が
  実質的に空振りした(観測すべき追加の通信が存在しなかった)。それでもエージェントは別の手段
  (直接API探索+埋め込みデータとの突き合わせ検証)で正しい結果にたどり着いており、これは
  ツールの頑健性として評価できる一方、「HARを元に未知のAPIを発見する」という触れ込みを額面通りに
  受け取ると誤解を招く、という点は読者に正直に伝えるべき発見だと考える。
