---
title: "コードをAIエージェント向けのグラフにするgraphifyをオフラインで試したら、正確さと落とし穴の両方が見えた"
emoji: "🕸️"
type: "tech"
topics: ["ai", "claudecode", "mcp", "python", "treesitter"]
published: false
---

GitHub TrendingのPythonで上位の常連になっている[`Graphify-Labs/graphify`](https://github.com/Graphify-Labs/graphify)を試した。
コードベースをTree-sitterでローカル静的解析し、Claude CodeやCursorなどのAIコーディングアシスタントが問い合わせできるナレッジグラフ(`graph.json`・`GRAPH_REPORT.md`・`graph.html`)に変換するツールだ。
このチャレンジ自体がClaude Codeで回しているので、「AIエージェントがコードを読むためのツールを、AIエージェントと一緒に検証する」という少し自己言及的な回になった。

日本語ではApple Silicon(M1 Max)でのtree-sitterのアーキテクチャ不一致を記録した記事が既にあるので、本記事ではそれとは別の軸として、Linux(x86_64)上で次の5点を確かめた。

1. コードだけのグラフ化が本当にネットワーク無しで完結するか
2. 抽出された依存関係は正しいか(正解が分かっている自作サンプルで突き合わせる)
3. MCPサーバー経由で問い合わせできるか
4. ドキュメントの意味解析を、新しいAPIキー無しでClaude Codeに任せるとどうなるか(CLIと`/graphify .`スキルの両方)
5. grepで探すのと比べて、エージェントが読む量はどれだけ変わるか

結論を先に書く。

- **コードだけのグラフ化は、ネットワーク名前空間を空にした状態でも動いた。** 12.2万行のPythonコードで9.4秒、最大メモリ162MBだった。
- **呼び出し関係の正解28件に対し、正しく抽出25件・部分的2件・欠落1件・誤検出0件。** `import ... as 別名`経由の呼び出しまで解決しており、関数単位ではgrepより網羅的だった。
- ただし欠落した1件のせいで、`graphify chain`は実在する呼び出し経路を「無い」と答えた。
- **MCPサーバーは`graphifyy[mcp]`を入れれば13ツールがオフラインで動いた。** 素の`pip install graphifyy`では`mcp`が入らず起動しない。
- APIキーが無いと`cluster-only`が既定で手元の`claude -p`を自動で呼びに行く。`graph.html`の閲覧はunpkg CDNに依存しており、オフラインではグラフが表示されない。
- **ドキュメントの意味解析を足すと、設計メモ由来のノードがコード側と1本もつながらない「島」になり、`graphify affected`の結果が変わった。** CLI経由2回、Claude Code上の`/graphify .`経由1回の計3回とも同じだった。

出典: https://github.com/Graphify-Labs/graphify (PyPIパッケージ名は`graphifyy`。2026-12-10時点でGitHub Trending Python、159,491star)
検証環境: AMD Ryzen 7 7700、RAM 30GiB、WSL2(Linux 6.6, x86_64)、Python 3.12.3、graphifyy 0.9.129。GPUは使っていない。

## インストールとライセンス

PyPIのパッケージ名は`graphifyy`とyが2つ付く。
`graphify`という名前は無関係の別パッケージなので、取り違えないよう注意したい。

```
$ uv pip install --python .venv/bin/python graphifyy
$ graphify --version
graphify 0.9.129
$ ls .venv/bin | grep -i graph
graphify
graphify-mcp
```

ライセンスは配布物の中身を確認した。

```
$ grep -iE '^License' graphifyy-0.9.129.dist-info/METADATA
License-Expression: Apache-2.0
License-File: LICENSE
License-File: LICENSE-MIT
License-File: NOTICE
$ cat graphifyy-0.9.129.dist-info/licenses/NOTICE
This product is licensed under the Apache License, Version 2.0 (see LICENSE).

Portions of this software were contributed under the MIT License prior to the
relicensing and remain available under those terms. The original MIT license
text is retained in LICENSE-MIT.
```

「MITとApache-2.0のデュアルライセンス」と紹介されることがあるが、実際には**現行のコード本体はApache-2.0で、再ライセンス前に寄稿された部分だけがMITのまま残る**という構成だった。
どの部分が旧MITなのかは配布物の中では区別されていない。

## 検証用に小さなプロジェクトを自作する

依存関係が正しく取れているかを判定するには、正解が分かっている必要がある。
そこで、注文処理を模した小さなPythonプロジェクト(`.py`12ファイル+設計メモ1件、169行)を自作した。
継承3件・モジュールをまたぐ呼び出しに加えて、静的解析が苦手そうな2パターンを意図的に入れてある。

```python:shop/services/notify.py
HANDLERS = {"email": send_email, "slack": send_slack}

def notify(kind: str, target: str, body: str) -> None:
    # dict経由の動的ディスパッチ
    HANDLERS[kind](target, body)
```

```python:shop/api.py
def build_service() -> OrderService:
    return OrderService(InMemoryRepository())

def checkout_demo() -> int:
    svc = build_service()          # 型は戻り値の注釈からしか分からない
    order = Order("o-1", "c-1", [(Item("A", "Apple", 120), 3)])
    return svc.place_order(order, MemberCustomer("c-1", rank="gold"))
```

```
$ python3 -m shop.api
[mail to c-1] order o-1: 356 yen
356
```

## ネットワーク無しでグラフ化する

「コードのみならオフラインで完結する」という主張を確かめるため、`unshare -rn`でネットワーク名前空間を空にした状態で実行した。
APIキー系の環境変数も設定していない。

```
$ /usr/bin/time -v unshare -rn graphify extract . --code-only
[graphify extract] --code-only: skipping 1 non-code file(s) (1 docs, 0 papers, 0 images) — no LLM extraction
[graphify extract] found 12 code, 0 docs, 0 papers, 0 images
[graphify extract] AST extraction on 12 code files...
[graphify extract] wrote .../graphify-out/graph.json: 49 nodes, 105 edges, 8 communities
	Elapsed (wall clock) time (h:mm:ss or m:ss): 0:01.36
	Maximum resident set size (kbytes): 86824
```

`extract`だけでは`GRAPH_REPORT.md`と`graph.html`は作られず、`cluster-only`を別に実行する必要がある。
ここで気になる挙動があった。

```
$ unshare -rn graphify cluster-only .
[graphify label] no API key found; naming communities via the `claude` CLI (claude -p). Set an API key or pass --backend to choose explicitly, or GRAPHIFY_BACKEND=none to disable.
[graphify label] batch 1/1 (8 communities) failed: claude -p exited 1: API Error: Can't reach the API server — check your internet or DNS (EAI_AGAIN)
[graphify label] warning: community labeling failed (...); using Community N placeholders.
Done - 8 communities. GRAPH_REPORT.md, graph.json and graph.html updated.
```

APIキーが無い場合、`cluster-only`はクラスタ(コミュニティ)に名前を付けるため、手元にインストールされている`claude` CLIを`claude -p`で自動的に呼び出そうとする。
今回はネットワークが無いので失敗し、ファイル名などのプレースホルダー名にフォールバックして正常終了した。
ネットワークがあり`claude`も入っている環境では、明示的に頼まなくてもClaude Codeのプラン利用分の呼び出しが発生しうる。
LLMを一切呼ばないなら`--no-label`か`GRAPHIFY_BACKEND=none`を付けておくのが確実だ。

生成された`GRAPH_REPORT.md`の冒頭はこうなった。

```
- 49 nodes · 105 edges · 8 communities (3 shown, 5 thin omitted)
- Extraction: 89% EXTRACTED · 11% INFERRED · 0% AMBIGUOUS · INFERRED: 12 edges (avg confidence: 0.89)
- Token cost: 0 input · 0 output
## God Nodes (most connected - your core abstractions)
1. `Order` - 12 edges
2. `Repository` - 11 edges
3. `OrderService` - 10 edges
4. `calculate_total()` - 10 edges
```

## 抽出結果を正解と突き合わせる

`graph.json`から呼び出し・継承などのエッジを書き出し、手で列挙した正解と1件ずつ照合した。

```
calls          EXTRACTED 1.0  .place_order() -> calculate_total()  (shop/services/orders.py:L12)
calls          EXTRACTED 1.0  checkout_demo() -> build_service()  (shop/api.py:L11)
calls          INFERRED  0.85 .place_order() -> .put()  (shop/services/orders.py:L13)
calls          INFERRED  0.85 test_place_order_saves() -> .place_order()  (tests/test_orders.py:L15)
indirect_call  INFERRED  0.85 notify.py -> send_email()  (shop/services/notify.py:L9) collection
inherits       EXTRACTED 1.0  MemberCustomer -> Customer  (shop/models.py:L27)
uses           INFERRED  0.95 calculate_total() -> Order  (shop/services/pricing.py:L17) parameter_type
(抜粋。全件は results.md)
```

プロジェクト内の関数・クラス間の呼び出し関係28件に対する結果は次の通りだった。

| 区分 | 件数 | 内容 |
|---|---|---|
| 正しく抽出(EXTRACTED) | 20 | 直接呼び出し、コンストラクタ呼び出し、`super().__init__` |
| 正しく抽出(INFERRED) | 5 | `self.repo.put()`を型注釈から`Repository.put`に解決、テスト内の`svc.place_order()`など |
| 部分的 | 2 | dict経由の`send_email`/`send_slack`。呼び出し元が`notify()`関数ではなくファイル`notify.py`になっている |
| 欠落 | 1 | `checkout_demo()`→`place_order()`(戻り値の型注釈を辿らない) |
| 誤検出 | 0 | — |

継承3件はすべて正しく、INFERRED(推論)とラベルされた12本のエッジにも誤りは無かった。
`svc = OrderService(...)`のようにコンストラクタから型が分かる変数は解決できるが、`svc = build_service()`のように関数の戻り値を経由すると解決できない、という境界がはっきり出た。

この1件の欠落は、クエリの答えに直接響いた。

```
$ graphify chain checkout_demo apply_tax
no call path from 'checkout_demo' to 'apply_tax'
```

実際には`checkout_demo()`→`place_order()`→`calculate_total()`→`apply_tax()`という呼び出し経路がある。
「経路が無い」という答えを鵜呑みにすると、`apply_tax`を変更してもデモには影響しないと誤解してしまう。
一方、`callers`には最後にripgrepで突き合わせる仕組みがあり、グラフとgrepが一致すれば`rg agrees`と表示される。

```
$ graphify callers calculate_total
shop/services/orders.py:12  .place_order()
tests/test_orders.py:9  test_calculate_total_non_member()
rg agrees
```

## MCPサーバーとして使う

`graphify-mcp`というコマンドが入っているが、素の`graphifyy`のままでは起動しなかった。

```
$ graphify-mcp graphify-out/graph.json
ImportError: mcp not installed. Run: pip install "graphifyy[mcp]"
```

`graphifyy[mcp]`を入れ、ネットワーク無しの状態でPythonのMCPクライアントからstdioで接続した。

```
$ unshare -rn python mcp_client.py graphify-mcp graphify-out/graph.json
server: graphify 0.9.129
tools (13):
 - query_graph | ['question', 'mode', 'depth', 'token_budget', ...]
 - affected | ['target', 'depth', 'relations', 'project_path']
 - get_node | ['label', 'node_id', 'project_path']
 - shortest_path | ['source', 'target', 'max_hops', 'undirected', 'project_path']
 ...

### query_graph({'question': 'How is the order total calculated?'}) isError=False chars=12404
[i] Complete answer over budget: all 40 nodes and 99 edges shown (~3981 tokens vs the requested ~2000-token budget). ...

### get_node({'label': 'calculate_total'}) isError=False chars=151
Node: calculate_total()
  Source: shop/services/pricing.py L17
  Degree: 10
```

13個のツールがオフラインで動いた。
ただし自然言語の`query_graph`は12,404文字を返しており、これはサンプルのソース全体(4,869文字)より大きい。
組み込みのベンチマークでも、このサイズでは削減効果は1.1倍だった。

```
$ graphify benchmark graphify-out/graph.json
  Corpus:          2,450 words → ~3,266 tokens (naive)
  Avg query cost:  ~3,088 tokens
  Reduction:       1.1x fewer tokens per query
```

小さなプロジェクトでは、グラフに聞くよりソースを全部読んだ方が安い。

## graph.htmlはオフラインでは表示されない

`graph.html`をヘッドレスChromiumで開いてスクリーンショットを撮った。
ネット接続ありでは49ノードのグラフが描画されたが、ネットワーク無しでは右側のパネルだけが表示され、グラフ領域は空白だった。

```
$ grep -oE '<script[^>]*src="[^"]+"' graph.html
<script src="https://unpkg.com/vis-network@9.1.6/standalone/umd/vis-network.min.js"
```

描画ライブラリのvis-networkをunpkgのCDNから読み込んでおり、このURLはコード内に固定されていた。
グラフの生成とクエリはオフラインで完結するが、可視化を見るときだけはネット接続が要る。

## 12.2万行のコードで試す

小さすぎるサンプルでは効果が見えないので、graphify自身のソース(`.py`112ファイル、122,112行、5.7MB)をコピーしてグラフ化した。

```
$ /usr/bin/time -f "wall=%e s maxrss=%M KB" unshare -rn graphify extract . --code-only
[graphify extract] wrote .../graphify-out/graph.json: 5285 nodes, 13391 edges, 193 communities
wall=9.38 s maxrss=161720 KB
$ ls -la graphify-out/graph.json
5305643 graph.json
```

`graph.json`は5.3MBで、ソースとほぼ同じ大きさになった。
エージェントにこのファイルを直接読ませるのではなく、CLIやMCPのクエリ経由で使う前提の設計だとわかる。

組み込みのベンチマークは174倍の削減と表示した。

```
$ graphify benchmark graphify-out/graph.json
  Corpus:          264,250 words → ~352,333 tokens (naive)
  Avg query cost:  ~2,023 tokens
  Reduction:       174.2x fewer tokens per query
```

ただしこの比較対象は「ソース全体を丸ごと読む」場合で、実際のエージェントはまずgrepで絞り込む。
そこで、同じ質問に答えるために読む量を4通りで比べた(トークン数はベンチマークと同じく文字数÷4の概算)。

```
$ python measure_tokens.py big graphify
task                                       A grep  B grep+read  C terse  D query
normalize_idの呼び出し元                          1,814      434,116      854    1,660
save_manifestの呼び出し元                           478      230,558      175    1,620
run_benchmark→_estimate_tokensの経路              31        1,172       52    1,640
```

Aは`grep -rn`の出力だけ、Bはgrepでヒットしたファイルを丸ごと読んだ場合、Cは`graphify callers`/`chain`、Dは自然言語の`graphify query`だ。
呼び出し元を調べる2問では、`callers`の出力はgrep出力の約1/2〜1/3で、しかも「どの関数から呼ばれているか」まで分かる。
ファイル丸読みとの比較では数百分の1になるが、こちらは上限側の比較と考えた方がよい。
自然言語の`query`は質問によらず約1,600トークンで頭打ちになり、キーワードが似ているだけの無関係なノードも多く混ざった。
ピンポイントの質問ならterseコマンドの方が安く正確だった。

`callers`の網羅性も確認した。
`callers`はripgrepで突き合わせた結果、グラフに無い行を「graph-miss」として表示する。

```
$ graphify callers save_manifest
graphify/cli.py:5966  dispatch_command()
graphify/watch.py:4126  _rebuild_code_inner()
rg found 7 call line(s) the graph has no edge for (graph-miss):
  graphify/cache.py:775  # detect()'s word count already performs and consumed by save_manifest(), which
  ...
  graphify/watch.py:4174  save_manifest(
  graphify/watch.py:4431  save_manifest(
```

一見すると漏れが多く見えるが、中身はコメント・docstring内の文字列と、すでに挙がっている`_rebuild_code_inner()`内の2回目・3回目の呼び出しだった。
グラフは「呼び出し元関数→呼び出し先」を1本のエッジにまとめるので、行単位では漏れに見える。
grepのヒット行をPythonの`ast`で呼び出し元関数ごとにまとめて比較し直した。

```
$ python compare_callers.py big graphify _read_text normalize_id save_manifest _estimate_tokens
_read_text: grep呼び出し元関数=327 graphify=351 一致=327 graphifyのみ=24 grepのみ=0
normalize_id: grep呼び出し元関数=29 graphify=36 一致=26 graphifyのみ=10 grepのみ=3
save_manifest: grep呼び出し元関数=2 graphify=2 一致=1 graphifyのみ=1 grepのみ=1
_estimate_tokens: grep呼び出し元関数=1 graphify=1 一致=1 graphifyのみ=0 grepのみ=0
```

「grepのみ」はコメント・定義行など実際の呼び出しではないものだった。
「graphifyのみ」には、次のように別名でimportして呼んでいる箇所が含まれていた。

```
$ grep -n 'save_manifest' graphify/cli.py
4860:            save_manifest as _save_manifest,
5966:            _save_manifest(
```

`save_manifest(`で検索するgrepではこの呼び出しを拾えないが、graphifyは別名を解決していた。
関数単位で見ると、graphifyの呼び出し元一覧はgrepの結果をすべて含んだうえで、grepが見落とす呼び出しまで拾っていた。

## ドキュメントの意味解析をClaude Code CLIに任せる

コード以外(Markdown・PDF・画像)の意味解析にはLLMが必要になる。
graphifyには`--backend claude-cli`があり、手元のClaude Code CLIを`claude -p --output-format json --no-session-persistence`で呼び出す。
新しいAPIキーは要らないので、サンプルの設計メモ(516バイトのMarkdown)を含めて実行した。

```
$ graphify extract . --backend claude-cli --out /tmp/sem
[graphify extract] found 12 code, 1 docs, 0 papers, 0 images
[graphify extract] semantic extraction on 1 files via claude-cli...
[graphify extract] wrote .../graph.json: 62 nodes, 121 edges, 9 communities
[graphify extract] tokens: 28,612 in / 3,002 out, est. cost (~claude-cli): $0.0000
```

516バイトの文書1件に入力28,612トークンを使った。
コストは$0と表示されるが、これはプラン内の扱いというだけで、Claude Codeの利用枠は消費している。

設計メモの内容は、概念ノードとして正しく取り出されていた。

```
new nodes:
   Member discount (silver 5%, gold 10%) | concept | docs/design.md
   Tax 10% applied after discount | concept | docs/design.md
   Slack notification (not wired into order flow) | concept | docs/design.md
   calculate_total | code | docs/design.md
   Repository | code | docs/design.md
   ...
```

問題は、設計メモに出てくる`calculate_total`や`Repository`が、コード側の既存ノードとは別IDの新しいノードとして作られていたことだ。

```
shop_services_pricing_calculate_total | calculate_total() | shop/services/pricing.py
docs_design_calculate_total | calculate_total | docs/design.md
```

連結成分を数えると、ドキュメント由来の13ノードはコード側の45ノードと1本もエッジでつながっていなかった。

```
components: [45, 13, 2, 1, 1]
doc component has code node pricing.calculate_total: False | size 13
```

コードだけのグラフでは、`affected calculate_total`は実際の呼び出し元を返していた。

```
$ graphify affected calculate_total
Affected nodes for calculate_total()
Depth: 2
- .place_order() [calls] shop/services/orders.py:L12
- test_calculate_total_non_member() [calls] tests/test_orders.py:L9
- orders.py [imports] shop/services/orders.py:L3
- test_orders.py [imports] tests/test_orders.py:L3
- test_place_order_saves() [calls] tests/test_orders.py:L15
- api.py [imports_from] shop/api.py:L2
```

ドキュメントを足したグラフに同じクエリを投げると、コマンドによって挙動が分かれた。

```
$ graphify callers calculate_total
ambiguous: 'calculate_total' matches 2 definitions; disambiguate with Class.method or FILE:NAME:
  docs/design.md
  shop/services/pricing.py:17  def calculate_total(order: Order, customer: Customer) -> int:

$ graphify affected calculate_total
Affected nodes for calculate_total
Depth: 2
- Pricing policy [references] docs/design.md:## Pricing policy
- Sample shop design notes [references] docs/design.md
```

`callers`は曖昧さを検出して候補を示したが、`affected`は警告なしにドキュメント側のノードを選んだ。
コードだけのグラフでは返っていた実際の影響範囲(`place_order()`やテスト)が、ドキュメントを足したことで出なくなった。
同じ入力でもう一度`--force`で実行したところ、入力21,663トークンで、ノード名の大文字小文字が変わった以外は同じ結果(13ノードが非連結、`affected`はドキュメント側だけを返す)になった。
## Claude Code上で`/graphify .`を実行する

READMEが推している本来の使い方は、Claude Codeにスキルを入れて`/graphify .`と打つ方法だ。
同じサンプルのコピーで、こちらの経路も試した。

```
$ graphify install --platform claude
  skill installed  ->  /home/matsu/.claude/skills/graphify/SKILL.md
  CLAUDE.md        ->  created at /home/matsu/.claude/CLAUDE.md
```

スキル本体に加えて、ユーザー全体に効く`~/.claude/CLAUDE.md`が新規作成された。
中身は「`/graphify`と打たれたらスキルを使え」という3行だけだが、全プロジェクトのClaude Codeセッションに読み込まれるファイルなので、入れる前に知っておきたい。

スキルは最初にgraphifyを動かすPythonを探し、`uv tool run --from graphifyy`を最優先で使う。
筆者の環境では、uvのキャッシュに残っていた古い版が選ばれた。

```
$ cat graphify-out/.graphify_python
/home/matsu/.cache/uv/archive-v0/Ng4ZtiXuzi4ISWvtdv2QU/bin/python
$ $(cat graphify-out/.graphify_python) -c "import importlib.metadata as m; print(m.version('graphifyy'))"
0.9.110
```

スキルの手順書は0.9.129のものなのに、実際に動くパッケージは0.9.110という食い違いになる。
本記事では他の結果と揃えるため、このファイルを0.9.129の環境に書き換えて続行した。

スキル経路では、ドキュメントの意味解析をClaude Code自身がサブエージェントを起動して行う。
1ファイルにサブエージェント1体が起動し、40,391トークン・32.9秒を使った。

```
Detected 13 files            (code 12, document 1, ~523 words)
AST: 46 nodes, 126 edges
Coverage OK - every file a subagent reported was read to its last line
Merged: 59 nodes, 142 edges (46 AST + 13 semantic)
Graph: 62 nodes, 121 edges, 11 communities
```

面白かったのは、サブエージェントが作業報告の中で自ら「ドキュメント内で言及された`Repository`や`calculate_total`は、コード側と別IDになるので、マージ時に重複しうる」と警告してきたことだ。
実際にその通りになった。

```
components: [45, 13, 2, 1, 1]
doc<->code edges: []

$ graphify affected calculate_total
Affected nodes for calculate_total
Depth: 2
- Order flow [calls] docs/design.md:L10-16
```

スキル経由でもCLI経由と同じく、ドキュメント由来の13ノードはコードと非連結で、`affected`はドキュメント側だけを返した。
原因はLLMの揺れではなく、IDの付け方にあると考えている。
スキルが渡すプロンプトのノードID規則は「`{ファイルの相対パス}_{シンボル名}`」で、これはAST側とIDを揃えて重複を防ぐためのものだ。
しかしドキュメント内で言及されたシンボルにこの規則を当てはめると、パスの部分はドキュメント自身のもの(`docs_design_`)になる。
`docs_design_calculate_total`とコード側の`shop_services_pricing_calculate_total`は、規則に忠実に従うほど一致しない。
CLI経由2回・スキル経由1回の計3回すべてで同じ結果になったのも、この構造で説明がつく。

## まとめ

graphifyのコード解析部分は、正確さの面で期待以上だった。
自作サンプルでは誤検出ゼロで、12.2万行の実コードでもimport別名まで解決し、関数単位ではgrep以上の網羅性があった。
ネットワークを切っても9秒強でグラフ化が終わり、MCPサーバーもオフラインで動いた。
`callers`のようなterseコマンドはgrepの約1/2〜1/3の出力量で「どの関数から」まで分かるので、エージェントに渡す情報としては実用的だと感じた。

一方で、次の点は使う前に知っておきたい。

- `checkout_demo()`の例のように、戻り値経由の呼び出しはグラフから落ちることがあり、`chain`の「経路なし」は経路が無いことの証明にはならない
- 小さなプロジェクトでは自然言語の`query`の方がソース全体より大きい
- `cluster-only`はAPIキーが無いと`claude -p`を自動で呼ぶ
- `graph.html`の閲覧にはCDNが必要
- ドキュメントの意味解析を足すと、コードと非連結な重複ノードができて`affected`の答えが変わることがある(CLIでもスキルでも)
- スキルのインストールで`~/.claude/CLAUDE.md`が作られ、スキルはuvのキャッシュにある古い版を選ぶことがある

AIエージェントにコードを読ませる道具として、「グラフが答えたこと」をそのまま信じるのではなく、`rg agrees`のような突き合わせ結果まで含めて読ませる使い方が合っていると感じた。

## 参考

- リポジトリ: https://github.com/Graphify-Labs/graphify (Apache-2.0。再ライセンス前の寄稿部分はMIT)
- PyPI: https://pypi.org/project/graphifyy/
- 検証コード・ログ: 本リポジトリの`experiments/day-074/`
