# Day 074 results: Graphify-Labs/graphify (graphifyy 0.9.129)

検証環境: AMD Ryzen 7 7700(16スレッド)、RAM 30GiB、WSL2 (Linux 6.6.87.2, x86_64)、GPU不使用。
Python 3.12.3(uv venv)。検証日 2026-12-11。

## 1. インストールとライセンス確認

```
$ uv pip install --python .venv/bin/python graphifyy
$ uv pip show --python .venv/bin/python graphifyy
Name: graphifyy
Version: 0.9.129
Requires: networkx, numpy, pyyaml, rapidfuzz, tree-sitter, tree-sitter-bash, tree-sitter-c, ... (tree-sitter-* の言語パーサ25パッケージ)
$ graphify --version
graphify 0.9.129
$ ls .venv/bin | grep -i graph
graphify
graphify-mcp
$ grep -iE '^License' graphifyy-0.9.129.dist-info/METADATA
License-Expression: Apache-2.0
License-File: LICENSE
License-File: LICENSE-MIT
License-File: NOTICE
$ cat graphifyy-0.9.129.dist-info/licenses/NOTICE
Graphify
Copyright 2026 Safi Shamsi and the Graphify contributors.

This product is licensed under the Apache License, Version 2.0 (see LICENSE).

Portions of this software were contributed under the MIT License prior to the
relicensing and remain available under those terms. The original MIT license
text is retained in LICENSE-MIT.
```

→ 「MIT/Apache-2.0のデュアルライセンス」ではなく、現行はApache-2.0、再ライセンス前の寄稿部分のみMIT。

## 2. 検証用サンプル `sample_shop/`

自作の小さな注文処理プロジェクト(.py 12ファイル + docs/design.md、計169行・4,869バイト)。
継承3件、モジュールをまたぐ呼び出し、`dict`経由の動的ディスパッチ(`HANDLERS[kind](...)`)、
戻り値経由でしか型が分からないローカル変数(`svc = build_service(); svc.place_order(...)`)を意図的に入れた。

```
$ python3 -m shop.api
[mail to c-1] order o-1: 356 yen
356
$ python3 -c "import tests.test_orders as t; t.test_calculate_total_non_member(); t.test_place_order_saves(); print('2 tests passed')"
[mail to c] order o: 110 yen
2 tests passed
```

## 3. コードのみのグラフ化(ネットワーク遮断下)

`unshare -rn` でネットワーク名前空間を空にした状態(外部への通信が一切できない状態)で実行。
APIキー系の環境変数は設定されていない(`env | grep -iE 'ANTHROPIC|OPENAI|GEMINI|API_KEY'` はヒットなし)。

```
$ /usr/bin/time -v unshare -rn graphify extract . --code-only
[graphify extract] scanning .../sample_shop
[graphify extract] --code-only: skipping 1 non-code file(s) (1 docs, 0 papers, 0 images) — no LLM extraction
[graphify extract] found 12 code, 0 docs, 0 papers, 0 images
[graphify extract] AST extraction on 12 code files...
  AST cache: 0/12 files served from cache (0%); 12 to extract
[graphify extract] wrote .../sample_shop/graphify-out/graph.json: 49 nodes, 105 edges, 8 communities
[graphify extract] next: run `graphify cluster-only ...` to generate GRAPH_REPORT.md and name communities
	Elapsed (wall clock) time (h:mm:ss or m:ss): 0:01.36
	Maximum resident set size (kbytes): 86824
```

`extract` だけでは `GRAPH_REPORT.md` と `graph.html` は出ない。`cluster-only` が別途必要。

```
$ unshare -rn graphify cluster-only .
[graphify label] no API key found; naming communities via the `claude` CLI (claude -p). Set an API key or pass --backend to choose explicitly, or GRAPHIFY_BACKEND=none to disable.
[graphify label] batch 1/1 (8 communities) failed: claude -p exited 1: API Error: Can't reach the API server — check your internet or DNS (EAI_AGAIN)
[graphify label] warning: community labeling failed (claude -p exited 1: ...); using Community N placeholders.
Loading existing graph...
Graph: 49 nodes, 105 edges
Re-clustering...
Labeling communities...
Done - 8 communities. GRAPH_REPORT.md, graph.json and graph.html updated.
```

→ **`cluster-only` はAPIキーが無いと、既定で手元の `claude` CLI(Claude Code)を `claude -p` で呼び出してコミュニティ名を付けようとする。**
今回はネットワークが無いので失敗し、`Community N` 相当のプレースホルダー(ファイル名・代表ノード名)にフォールバックして処理は完了した(exit 0)。
ネットワークがある環境で `claude` がインストール済みなら、明示的に頼まなくてもClaude Codeのプラン分の呼び出しが発生しうる。
完全にLLMを呼ばないなら `--no-label` か `GRAPHIFY_BACKEND=none` を付ける(後述の大規模リポジトリでは `GRAPHIFY_BACKEND=none` で実行し、呼び出しは発生しなかった)。

`GRAPH_REPORT.md` の要約(全文は `sample_shop/graphify-out/GRAPH_REPORT.md`):

```
- 49 nodes · 105 edges · 8 communities (3 shown, 5 thin omitted)
- Extraction: 89% EXTRACTED · 11% INFERRED · 0% AMBIGUOUS · INFERRED: 12 edges (avg confidence: 0.89)
- Token cost: 0 input · 0 output
## God Nodes (most connected - your core abstractions)
1. `Order` - 12 edges
2. `Repository` - 11 edges
3. `OrderService` - 10 edges
4. `calculate_total()` - 10 edges
...
## Import Cycles
- None detected.
```

エッジ種別の内訳:

```
('imports', 'EXTRACTED'): 21, ('calls', 'EXTRACTED'): 20, ('contains', 'EXTRACTED'): 16,
('imports_from', 'EXTRACTED'): 15, ('method', 'EXTRACTED'): 14, ('calls', 'INFERRED'): 5,
('uses', 'INFERRED'): 5, ('inherits', 'EXTRACTED'): 3, ('references', 'EXTRACTED'): 2,
('rationale_for', 'EXTRACTED'): 2, ('indirect_call', 'INFERRED'): 2
```

## 4. 抽出結果を正解と突き合わせる

`python3 dump_edges.py sample_shop/graphify-out/graph.json` の出力(contains/method/imports系を除く):

```
calls          EXTRACTED 1.0  .__init__() -> .__init__()  (shop/models.py:L29) call
calls          EXTRACTED 1.0  .place_order() -> calculate_total()  (shop/services/orders.py:L12) call
calls          EXTRACTED 1.0  .place_order() -> notify()  (shop/services/orders.py:L14) call
calls          EXTRACTED 1.0  build_service() -> OrderService  (shop/api.py:L7) call
calls          EXTRACTED 1.0  build_service() -> InMemoryRepository  (shop/api.py:L7) call
calls          EXTRACTED 1.0  calculate_total() -> member_discount()  (shop/services/pricing.py:L19) call
calls          EXTRACTED 1.0  calculate_total() -> apply_tax()  (shop/services/pricing.py:L20) call
calls          EXTRACTED 1.0  checkout_demo() -> build_service()  (shop/api.py:L11) call
calls          EXTRACTED 1.0  checkout_demo() -> Item  (shop/api.py:L12) call
calls          EXTRACTED 1.0  checkout_demo() -> Order  (shop/api.py:L12) call
calls          EXTRACTED 1.0  checkout_demo() -> MemberCustomer  (shop/api.py:L13) call
calls          EXTRACTED 1.0  test_calculate_total_non_member() -> Item  (tests/test_orders.py:L8) call
calls          EXTRACTED 1.0  test_calculate_total_non_member() -> Order  (tests/test_orders.py:L8) call
calls          EXTRACTED 1.0  test_calculate_total_non_member() -> Customer  (tests/test_orders.py:L9) call
calls          EXTRACTED 1.0  test_calculate_total_non_member() -> calculate_total()  (tests/test_orders.py:L9) call
calls          EXTRACTED 1.0  test_place_order_saves() -> OrderService  (tests/test_orders.py:L13) call
calls          EXTRACTED 1.0  test_place_order_saves() -> InMemoryRepository  (tests/test_orders.py:L13) call
calls          EXTRACTED 1.0  test_place_order_saves() -> Item  (tests/test_orders.py:L14) call
calls          EXTRACTED 1.0  test_place_order_saves() -> Order  (tests/test_orders.py:L14) call
calls          EXTRACTED 1.0  test_place_order_saves() -> Customer  (tests/test_orders.py:L15) call
calls          INFERRED  0.85 .find() -> .get()  (shop/services/orders.py:L18) call
calls          INFERRED  0.85 .place_order() -> .put()  (shop/services/orders.py:L13) call
calls          INFERRED  0.85 calculate_total() -> .subtotal()  (shop/services/pricing.py:L18) call
calls          INFERRED  0.85 test_place_order_saves() -> .place_order()  (tests/test_orders.py:L15) call
calls          INFERRED  0.85 test_place_order_saves() -> .find()  (tests/test_orders.py:L16) call
indirect_call  INFERRED  0.85 notify.py -> send_email()  (shop/services/notify.py:L9) collection
indirect_call  INFERRED  0.85 notify.py -> send_slack()  (shop/services/notify.py:L9) collection
inherits       EXTRACTED 1.0  InMemoryRepository -> Repository  (shop/storage/memory.py:L4)
inherits       EXTRACTED 1.0  MemberCustomer -> Customer  (shop/models.py:L27)
inherits       EXTRACTED 1.0  SqliteRepository -> Repository  (shop/storage/sqlite.py:L7)
rationale_for  EXTRACTED 1.0  Abstract key-value repository. -> Repository  (shop/storage/base.py:L2)
rationale_for  EXTRACTED 1.0  Tiny sample shop used to test graphify (Day 074). -> shop/__init__.py  (shop/__init__.py:L1)
references     EXTRACTED 1.0  .__init__() -> Repository  (shop/services/orders.py:L8) parameter_type
references     EXTRACTED 1.0  .place_order() -> Order  (shop/services/orders.py:L11) parameter_type
uses           INFERRED  0.95 OrderService -> Order  (shop/services/orders.py:L11)
uses           INFERRED  0.95 OrderService -> Repository  (shop/services/orders.py:L8)
uses           INFERRED  0.95 calculate_total() -> Customer  (shop/services/pricing.py:L17) parameter_type
uses           INFERRED  0.95 calculate_total() -> Order  (shop/services/pricing.py:L17) parameter_type
uses           INFERRED  0.95 member_discount() -> Customer  (shop/services/pricing.py:L6) parameter_type
```

INFERREDの `.get()` / `.put()` の解決先と `.__init__()` の解決先をIDで確認:

```
shop_services_orders_orderservice_find -> shop_storage_base_repository_get INFERRED
shop_services_orders_orderservice_place_order -> shop_storage_base_repository_put INFERRED
shop_services_pricing_calculate_total -> shop_models_order_subtotal INFERRED
shop_models_membercustomer_init -> shop_models_customer_init   (super().__init__)
```

### 手作業の正解との比較(プロジェクト内の関数・クラス間の呼び出し)

正解として手で列挙した呼び出し関係は28件。

| 区分 | 件数 | 内容 |
|---|---|---|
| 正しく抽出(EXTRACTED) | 20 | 直接呼び出し・コンストラクタ呼び出し・`super().__init__` |
| 正しく抽出(INFERRED) | 5 | `self.repo.put/get` → `Repository.put/get`(型注釈から解決)、`order.subtotal()`、テスト内の `svc.place_order()` / `svc.find()`(`svc = OrderService(...)` から解決) |
| 部分的 | 2 | `notify()` の `HANDLERS[kind](...)` → `send_email` / `send_slack`。呼び出し元が `notify()` 関数ではなくファイル `notify.py`(dictを定義したL9)になっている |
| 欠落 | 1 | `checkout_demo()` → `OrderService.place_order()`。`svc = build_service()` の戻り値型注釈(`-> OrderService`)を辿らないため解決されない |
| 誤検出 | 0 | — |

継承3件はすべてEXTRACTEDで正しく抽出。INFERREDエッジ12件はすべて実際の関係と一致した(誤ったINFERREDは無し)。

## 5. CLIのクエリ

```
$ graphify callers calculate_total
shop/services/orders.py:12  .place_order()
tests/test_orders.py:9  test_calculate_total_non_member()
rg agrees

$ graphify callees OrderService.place_order
shop/services/orders.py:12  calculate_total()
shop/services/orders.py:13  .put()
shop/services/orders.py:14  notify()

$ graphify importers shop/models.py
shop/api.py:1
shop/services/orders.py:1
shop/services/pricing.py:1
tests/test_orders.py:1

$ graphify callers send_email
shop/services/notify.py:9  notify.py
rg agrees

$ graphify affected Repository
Affected nodes for Repository
Relations: calls, indirect_call, references, imports, imports_from, dynamic_import, re_exports, inherits, extends, implements, uses, mixes_in, embeds, defines, requires
Depth: 2
- orders.py [imports] shop/services/orders.py:L4
- memory.py [imports] shop/storage/memory.py:L1
- sqlite.py [imports] shop/storage/sqlite.py:L4
- .__init__() [references] shop/services/orders.py:L8
- InMemoryRepository [inherits] shop/storage/memory.py:L4
- SqliteRepository [inherits] shop/storage/sqlite.py:L7
- OrderService [uses] shop/services/orders.py:L8
- .find() [calls] shop/services/orders.py:L18
- .place_order() [calls] shop/services/orders.py:L13
- api.py [imports_from] shop/api.py:L2
- test_orders.py [imports_from] tests/test_orders.py:L2
- build_service() [calls] shop/api.py:L7
- test_place_order_saves() [calls] tests/test_orders.py:L13

$ graphify chain checkout_demo apply_tax
no call path from 'checkout_demo' to 'apply_tax'

$ graphify path checkout_demo apply_tax
Shortest path (4 hops):
  checkout_demo() <--contains [EXTRACTED]-- api.py --imports_from [EXTRACTED]--> orders.py --imports_from [EXTRACTED]--> pricing.py --contains [EXTRACTED]--> apply_tax()
Path confidence: EXTRACTED (weakest hop 1: contains) (weakest of 2 equal-length routes)
```

→ 実際には `checkout_demo()` → `place_order()` → `calculate_total()` → `apply_tax()` という呼び出し経路があるが、
4節の欠落エッジのせいで `chain` は「呼び出し経路なし」と答えた。`path` はimport/containsを経由した経路を返すので、呼び出し経路の代わりにはならない。

## 6. MCPサーバー

素の `graphifyy` では起動できない:

```
$ graphify-mcp graphify-out/graph.json
  File ".../graphify/serve.py", line 4138, in serve
    raise ImportError('mcp not installed. Run: pip install "graphifyy[mcp]"') from e
ImportError: mcp not installed. Run: pip install "graphifyy[mcp]"
```

`uv pip install "graphifyy[mcp]"`(mcp 2.3.0 が入った)後、ネットワーク遮断下で stdio クライアント(`mcp_client.py`)から接続:

```
$ unshare -rn python ../mcp_client.py graphify-mcp graphify-out/graph.json
server: graphify 0.9.129
tools (13):
 - query_graph | ['question', 'mode', 'depth', 'token_budget', 'context_filter', 'demote_docs', 'seeds', 'project_path']
 - affected | ['target', 'depth', 'relations', 'project_path']
 - get_node | ['label', 'node_id', 'project_path']
 - get_section | ['label', 'node_id', 'max_chars', 'project_path']
 - get_neighbors | ['label', 'node_id', 'relation_filter', 'token_budget', 'project_path']
 - get_community | ['community_id', 'token_budget', 'project_path']
 - god_nodes | ['top_n', 'exclude_hubs_percentile', 'project_path']
 - graph_stats | ['project_path']
 - shortest_path | ['source', 'target', 'max_hops', 'undirected', 'project_path']
 - import_cycles | ['max_cycle_length', 'top_n', 'project_path']
 - list_prs | ['base', 'repo', 'project_path']
 - get_pr_impact | ['pr_number', 'repo', 'project_path']
 - triage_prs | ['base', 'repo', 'project_path']

### query_graph({'question': 'How is the order total calculated?'}) isError=False chars=12404
Graph: graphify-out/graph.json (49 nodes) | Traversal: BFS depth=3 | Start: ['Order', 'calculate_total()'] | 40 nodes found

[i] Complete answer over budget: all 40 nodes and 99 edges shown (~3981 tokens vs the requested ~2000-token budget). Edges are never dropped once every node fits, so this is already the full answer — raising --budget further will not shrink it. Use a smaller traversal depth or get_node for a specific symbol to reduce size instead.

NODE Order [src=shop/models.py loc=L12 community=Order]
NODE calculate_total() [src=shop/services/pricing.py loc=L17 community=Order]
...

### get_node({'label': 'calculate_total'}) isError=False chars=151
Node: calculate_total()
  ID: shop_services_pricing_calculate_total
  Source: shop/services/pricing.py L17
  Type: code
  Community: Order
  Degree: 10

### shortest_path({'source': 'checkout_demo', 'target': 'apply_tax'}) isError=False chars=281
Shortest path (4 hops):
  checkout_demo() <--contains [EXTRACTED]-- api.py --imports_from [EXTRACTED]--> orders.py --imports_from [EXTRACTED]--> pricing.py --contains [EXTRACTED]--> apply_tax()
```

→ MCP経由のクエリはネットワーク遮断下でも動作した(13ツール)。
ただし自然言語の `query_graph` は、ソース全体(4,869文字)より大きい12,404文字(本人の推計で約3,981トークン)を返した。
小さいプロジェクトでは、グラフに聞くよりソースを全部読んだ方が安い。

組み込みベンチマーク:

```
$ graphify benchmark graphify-out/graph.json
graphify token reduction benchmark
──────────────────────────────────────────────────
  Corpus:          2,450 words → ~3,266 tokens (naive)
  Graph:           49 nodes, 105 edges
  Avg query cost:  ~3,088 tokens
  Reduction:       1.1x fewer tokens per query
```

## 7. graph.html の表示

ヘッドレスChromium(Playwright同梱 chromium-1255)で `graph.html` を開いてスクリーンショットを撮った。

- ネット接続あり: `screenshots/graph_html_online.png` — 49ノードのグラフ、右側にコミュニティ一覧が表示された
- ネット接続なし(`unshare -rn`): `screenshots/graph_html_offline.png` — 右側のパネル(「49 nodes · 105 edges · 8 communities」)は出るが、グラフ描画領域は空白

```
$ grep -oE '<script[^>]*src="[^"]+"' graph.html
<script src="https://unpkg.com/vis-network@9.1.6/standalone/umd/vis-network.min.js"
$ grep -rn 'unpkg' graphify/ --include=*.py
graphify/exporters/html.py:856:<script src="https://unpkg.com/vis-network@9.1.6/standalone/umd/vis-network.min.js"
```

→ グラフの生成・クエリはオフラインで完結するが、`graph.html` の閲覧だけはunpkg CDNからvis-networkを読み込むためネット接続が要る。
CDNのURLはコード内に固定されており、インライン化する環境変数・オプションは見つからなかった。

## 8. 大きめのコードベース(graphify自身のソース)

`graphifyy` パッケージに含まれる `graphify/` ディレクトリ(`.py` 112ファイル・122,112行・5,711,736バイト、ほかに `.md` 135ファイル)をコピーして実行。

```
$ /usr/bin/time -f "wall=%e s maxrss=%M KB" unshare -rn graphify extract . --code-only
  warning: 2 code file(s) yielded no symbols (0.00 MB) — ...: graphify/exporters/__init__.py, graphify/manifest.py
[graphify] Deduplicated 4 node(s) (4 fuzzy).
[graphify extract] wrote .../big/graphify-out/graph.json: 5285 nodes, 13391 edges, 193 communities
wall=9.38 s maxrss=161720 KB
$ GRAPHIFY_BACKEND=none /usr/bin/time -f "wall=%e s maxrss=%M KB" unshare -rn graphify cluster-only .
graph.html written (aggregated: 193 community nodes, 989 cross-community edges)
Done - 193 communities. GRAPH_REPORT.md, graph.json and graph.html updated.
wall=0.84 s maxrss=106808 KB
$ ls -la graphify-out
 45120 GRAPH_REPORT.md
305683 graph.html
5305643 graph.json
```

`GRAPH_REPORT.md` の要約: `5285 nodes · 13391 edges · 193 communities (168 shown, 25 thin omitted)` / `Extraction: 98% EXTRACTED · 2% INFERRED · 0% AMBIGUOUS · INFERRED: 260 edges (avg confidence: 0.86)`

→ `graph.json`(5.3MB)はソース(5.7MB)とほぼ同じ大きさ。エージェントにgraph.jsonを直接読ませるのではなく、CLI/MCPのクエリ経由で使う前提の設計。

組み込みベンチマーク(「全ソースを丸ごと読む」との比較):

```
$ graphify benchmark graphify-out/graph.json
  Corpus:          264,250 words → ~352,333 tokens (naive)
  Graph:           5,285 nodes, 13,391 edges
  Avg query cost:  ~2,023 tokens
  Reduction:       174.2x fewer tokens per query

  Per question:
    [217.1x] what is the main entry point
    [112.0x] how are errors handled
    [207.5x] what connects the data layer to the api
    [216.3x] what are the core abstractions
```

### 8-1. `callers` の網羅性(grepとの比較)

`graphify callers` は最後に ripgrep で突き合わせ、グラフに無い呼び出し行を「graph-miss」として表示する:

```
$ graphify callers save_manifest
graphify/cli.py:5966  dispatch_command()
graphify/watch.py:4126  _rebuild_code_inner()
rg found 7 call line(s) the graph has no edge for (graph-miss):
  graphify/cache.py:775  # detect()'s word count already performs and consumed by save_manifest(), which
  graphify/cache.py:787  # save_manifest(), so memory stays bounded to one build.
  graphify/cache.py:853  and once in ``save_manifest()`` for the MD5. This is the fused path for
  graphify/cache.py:857  pure stat lookup), and records the MD5 for ``save_manifest()``.
  graphify/detect.py:2241  # save_manifest() consumes: one build's worth of raw-bytes hashes.
  graphify/watch.py:4174  save_manifest(
  graphify/watch.py:4431  save_manifest(
```

行単位で数えるとgraph-missが多く見えるため、grepのヒット行をPythonの`ast`で「呼び出し元関数」単位にまとめて比較した(`compare_callers.py`):

```
$ python compare_callers.py big graphify _read_text normalize_id save_manifest _estimate_tokens
_read_text: grep呼び出し元関数=327 graphify=351 一致=327 graphifyのみ=24 grepのみ=0
normalize_id: grep呼び出し元関数=29 graphify=36 一致=26 graphifyのみ=10 grepのみ=3
   grepのみ: ('graphify/ids.py', '<module>')
   grepのみ: ('graphify/ids.py', 'normalize_id')
   grepのみ: ('graphify/terse.py', '_symbol_of_label')
   graphifyのみ: ('graphify/build.py', '_alias_index')
   graphifyのみ: ('graphify/build.py', '_resolve_endpoint')
   ...
save_manifest: grep呼び出し元関数=2 graphify=2 一致=1 graphifyのみ=1 grepのみ=1
   grepのみ: ('graphify/cache.py', 'cached_word_count_and_hash')
   graphifyのみ: ('graphify/cli.py', 'dispatch_command')
_estimate_tokens: grep呼び出し元関数=1 graphify=1 一致=1 graphifyのみ=0 grepのみ=0
```

「graphifyのみ」「grepのみ」の中身を確認した:

```
$ grep -n 'save_manifest' graphify/cli.py
4860:            save_manifest as _save_manifest,
5966:            _save_manifest(
$ grep -nE 'normalize_id' graphify/build.py | head -2
34:from .ids import make_id, normalize_id as _normalize_id
475:    stub_norm = {_normalize_id(nid): nid for nid in stub_ids}
```

- graphifyのみ: `import ... as _別名` で取り込んで別名で呼んでいる箇所。grep(`normalize_id(`)では拾えないが、graphifyは別名を解決して呼び出し元に含めていた。
- grepのみ: docstring・コメント内の文字列(`cache.py` の `save_manifest()` 言及)や、定義行・自己参照。実際の呼び出しではない。
- `save_manifest` の graph-miss とされた `watch.py:4174` / `4431` は、すでに列挙された `_rebuild_code_inner()` 内の2回目・3回目の呼び出し。グラフは「呼び出し元関数→呼び出し先」を1本のエッジにまとめるため、行単位では漏れに見える。

→ 関数単位では、graphifyの呼び出し元一覧はgrepの結果をすべて含み、さらにimport別名経由の呼び出しも拾っていた。

### 8-2. 同じ質問に答えるための読み込み量

`measure_tokens.py`。A: `grep -rn` の出力だけ、B: grepでヒットしたファイルを丸ごと読む、C: graphifyのterseコマンド(`callers` / `chain`)、D: `graphify query "<自然言語の質問>"`(MCPの `query_graph` と同じBFS、既定budget 2000)。
トークン数はgraphify benchmarkと同じく概算(文字数/4)。

```
$ python measure_tokens.py big graphify
task                                       A grep  B grep+read  C terse  D query  (tokens≈chars/4)
normalize_idの呼び出し元                          1,814      434,116      854    1,660  files_hit=12
save_manifestの呼び出し元                           478      230,558      175    1,620  files_hit=7
run_benchmark→_estimate_tokensの経路              31        1,172       52    1,640  files_hit=1
```

- 呼び出し元の2問では、C(terse)はA(grep出力のみ)の約1/2(854/1,814)〜約1/3(175/478)で、しかも「どの関数から呼ばれているか」まで分かる(grepの出力は行だけ)。
- 経路の質問ではA(31)の方がC(52)より小さいが、grepの出力は `_estimate_tokens` の定義と呼び出し1行だけで、`run_benchmark` からの経路はそこから追加でファイルを読まないと分からない。
- B(ヒットしたファイルを丸読み)と比べると数百倍の差になるが、実際のエージェントはファイルの一部だけを読むことも多いので、これは上限側の比較。
- D(自然言語query)は質問によらず約1,600トークンで頭打ち。`save_manifest` の質問では `[!] TRUNCATED: showing 76 of 112 nodes` と表示され、呼び出し元2件(`dispatch_command` / `_rebuild_code_inner`)は出力に含まれていたが、無関係なノード(`save_cached()`, `save_query_result()` など、キーワードが似ているもの)も多く混ざった。ピンポイントの質問ではterseコマンドの方が安く正確。

## 9. ドキュメントの意味解析パス(Claude Code CLIをLLMとして使用)

`--backend claude-cli` は手元の `claude` CLI(Claude Code 2.1.341)を `claude -p --output-format json --no-session-persistence` で呼ぶ(`llm.py` の `_claude_cli_args` を確認。権限スキップ系のフラグは付かない)。新たなAPIキーは不要。

```
$ /usr/bin/time -f "wall=%e s" graphify extract . --backend claude-cli --out /tmp/.../sem
[graphify extract] found 12 code, 1 docs, 0 papers, 0 images
[graphify extract] AST extraction on 12 code files...
[graphify extract] semantic extraction on 1 files via claude-cli...
[graphify extract] chunk 1/1 done
[graphify extract] wrote .../sem/graphify-out/graph.json: 62 nodes, 121 edges, 9 communities
[graphify extract] tokens: 28,612 in / 3,002 out, est. cost (~claude-cli): $0.0000
wall=21.84 s
$ wc -c docs/design.md
516 docs/design.md
```

→ 516バイトのMarkdown 1件の意味解析に入力28,612トークン・出力3,002トークンを使った(コストは「プラン内」として$0表示)。

コードのみのグラフとの差分(追加されたノード・エッジ):

```
new nodes:
   calculate_total | code | docs/design.md
   InMemoryRepository | code | docs/design.md
   notify | code | docs/design.md
   Repository | code | docs/design.md
   SqliteRepository | code | docs/design.md
   Member discount (silver 5%, gold 10%) | concept | docs/design.md
   Notifications | concept | docs/design.md
   Order flow | concept | docs/design.md
   Pricing policy | concept | docs/design.md
   Slack notification (not wired into order flow) | concept | docs/design.md
   Storage | concept | docs/design.md
   Tax 10% applied after discount | concept | docs/design.md
   Sample shop design notes | document | docs/design.md
new edges:
   semantically_similar_toAMBIGUOUS 0.5   Slack notification (not wired into order flow) -> notify
   implements      EXTRACTED 0.9   calculate_total -> Member discount (silver 5%, gold 10%)
   implements      EXTRACTED 0.9   calculate_total -> Tax 10% applied after discount
   references      EXTRACTED 1.0   Sample shop design notes -> Notifications
   references      EXTRACTED 1.0   Sample shop design notes -> Pricing policy
   references      EXTRACTED 1.0   Sample shop design notes -> Storage
   references      EXTRACTED 1.0   Notifications -> notify
   references      EXTRACTED 1.0   Notifications -> Slack notification (not wired into order flow)
   references      EXTRACTED 1.0   Pricing policy -> calculate_total
   references      EXTRACTED 1.0   Pricing policy -> Member discount (silver 5%, gold 10%)
   references      EXTRACTED 1.0   Pricing policy -> Tax 10% applied after discount
   references      EXTRACTED 1.0   Storage -> Repository
   shares_data_withINFERRED  0.7   Order flow -> Repository
   calls           INFERRED  0.8   Order flow -> notify
   implements      INFERRED  0.85  InMemoryRepository -> Repository
   implements      INFERRED  0.85  SqliteRepository -> Repository
```

設計メモの内容(割引率・税の適用順・Slack通知が未接続であること)は概念ノードとして正しく取り出されていた。
一方、設計メモに出てくる `calculate_total` / `Repository` などは、コード側の既存ノードとは別IDのノードとして新たに作られていた:

```
shop_storage_base_repository | Repository | shop/storage/base.py
shop_services_pricing_calculate_total | calculate_total() | shop/services/pricing.py
docs_design_calculate_total | calculate_total | docs/design.md
docs_design_repository | Repository | docs/design.md
```

連結成分を数えると、ドキュメント由来の13ノードはコード側(45ノード)と1本もエッジで繋がっていない:

```
components: [45, 13, 2, 1, 1]
doc component has code node pricing.calculate_total: False | size 13
```

比較用に、コードのみのグラフ(`sample_shop/graphify-out/graph.json`)での `affected calculate_total`:

```
$ unshare -rn graphify affected calculate_total
Affected nodes for calculate_total()
Relations: calls, indirect_call, references, imports, imports_from, dynamic_import, re_exports, inherits, extends, implements, uses, mixes_in, embeds, defines, requires
Depth: 2
- .place_order() [calls] shop/services/orders.py:L12
- test_calculate_total_non_member() [calls] tests/test_orders.py:L9
- orders.py [imports] shop/services/orders.py:L3
- test_orders.py [imports] tests/test_orders.py:L3
- test_place_order_saves() [calls] tests/test_orders.py:L15
- api.py [imports_from] shop/api.py:L2
```

意味解析後のグラフでのクエリは次のようになった:

```
$ graphify callers calculate_total
ambiguous: 'calculate_total' matches 2 definitions; disambiguate with Class.method or FILE:NAME:
  docs/design.md
  shop/services/pricing.py:17  def calculate_total(order: Order, customer: Customer) -> int:

$ graphify affected calculate_total
Affected nodes for calculate_total
Relations: calls, indirect_call, references, ...
Depth: 2
- Pricing policy [references] docs/design.md:## Pricing policy
- Sample shop design notes [references] docs/design.md
```

→ `callers` は曖昧さを検出して候補を出したが、`affected` は警告なしにドキュメント側のノードを選び、
コードのみのグラフでは返っていた実際の影響範囲(`place_order()` やテスト)が出なくなった。

再現性確認のため、同じ入力を別ディレクトリにコピーして `--force` で2回目を実行した:

```
$ graphify extract . --backend claude-cli --force
[graphify extract] wrote .../sem2/graphify-out/graph.json: 62 nodes, 122 edges, 9 communities
[graphify extract] tokens: 21,663 in / 3,195 out, est. cost (~claude-cli): $0.0000
doc nodes: ['InMemoryRepository', 'Member Discount (silver 5%, gold 10%)', 'Notifications', 'Order Flow', 'Pricing Policy', 'Repository', 'Sample Shop Design Notes', 'Slack Notification (not wired)', 'SqliteRepository', 'Storage', 'Tax (10%, after discount)', 'calculate_total', 'notify']
components: [45, 13, 2, 1, 1]
doc<->code edges: []
$ graphify affected calculate_total
- Pricing Policy [references] docs/design.md:## Pricing policy
- Sample Shop Design Notes [references] docs/design.md
```

→ 2回とも、ドキュメント側の13ノードはコード側と非連結で、`affected calculate_total` はドキュメント側のノードだけを返した。
ノード名の表記(大文字小文字など)はLLM出力なので回ごとに揺れた。
### 9-2. Claude Code上で `/graphify .`(スキル経由)を実行した場合

同じサンプルのコピー(`skill_run/`)で、Claude Codeのスキル経由でも試した。

```
$ graphify install --platform claude
  skill installed  ->  /home/matsu/.claude/skills/graphify/SKILL.md
  CLAUDE.md        ->  created at /home/matsu/.claude/CLAUDE.md
```

→ スキル本体(SKILL.md、52KB)に加えて、**ユーザー全体に効く `~/.claude/CLAUDE.md` が新規作成された**(内容は「`/graphify` と打たれたらスキルを使え」という3行)。

スキルのStep 1(インタプリタ解決)は `uv tool run --from graphifyy python` を最優先で使う。このPCではuvのキャッシュにあった古い版が選ばれた:

```
$ cat graphify-out/.graphify_python
/home/matsu/.cache/uv/archive-v0/Ng4ZtiXuzi4ISWvtdv2QU/bin/python
$ $(cat graphify-out/.graphify_python) -c "import importlib.metadata as m; print(m.version('graphifyy'))"
0.9.110
```

→ SKILL.mdは0.9.129のものなのに、実行されるPythonパッケージは0.9.110という食い違いが起きた。本検証では他の結果と揃えるため、`.graphify_python` を0.9.129のvenvに書き換えて続行した。

スキルの流れ: ファイル検出 → AST抽出(ホスト側でPythonを実行)→ ドキュメントは**ホストのClaude Codeが `general-purpose` サブエージェントを起動して**意味解析(`references/extraction-spec.md` のプロンプトを渡す)→ マージ → クラスタリング → コミュニティ名はホストのClaude自身が付ける → HTML出力。

```
Detected 13 files            (code 12, document 1, ~523 words)
AST: 46 nodes, 126 edges
Cache: 0 files hit, 1 files need extraction
(サブエージェント1体: 40,391 tokens, tool uses 2, 32.9秒)
Coverage OK - every file a subagent reported was read to its last line
Merged: 59 nodes, 142 edges (46 AST + 13 semantic)
Graph: 62 nodes, 121 edges, 11 communities
```

サブエージェントの報告には、自分から次の注意が含まれていた:
「The `Repository`, `SqliteRepository`, `InMemoryRepository`, `calculate_total` and `notify` nodes come from mentions in this doc, not from code. If the code extraction makes nodes for the same symbols, they will have different IDs, so expect possible duplicates when the graphs are merged.」

`GRAPH_REPORT.md` の冒頭(全文は `skill_run/graphify-out/GRAPH_REPORT.md`):

```
## Corpus Check
- Corpus is ~523 words - fits in a single context window. You may not need a graph.
## Summary
- 62 nodes · 121 edges · 11 communities (3 shown, 8 thin omitted)
- Extraction: 88% EXTRACTED · 12% INFERRED · 0% AMBIGUOUS · INFERRED: 14 edges (avg confidence: 0.87)
- Token cost: 0 input · 0 output
```

※ `Token cost: 0` はサブエージェントの使用量をチャンクJSONに書き戻す手順(SKILL.md Step B3)で、入力/出力の内訳が取得できず0のままにしたため。実際の使用量は上記の40,391トークン。

連結性とクエリ:

```
components: [45, 13, 2, 1, 1]
doc node ids: ['docs_design_calculate_total', 'docs_design_inmemoryrepository', ..., 'docs_design_repository', ...]
doc<->code edges: []

$ graphify callers calculate_total
ambiguous: 'calculate_total' matches 2 definitions; disambiguate with Class.method or FILE:NAME:
  docs/design.md:6  Tax (10%) is applied after the discount. The pricing rules live in `calculate_total`.
  shop/services/pricing.py:17  def calculate_total(order: Order, customer: Customer) -> int:

$ graphify affected calculate_total
Affected nodes for calculate_total
Depth: 2
- Order flow [calls] docs/design.md:L10-16

$ graphify chain checkout_demo apply_tax
no call path from 'checkout_demo' to 'apply_tax'
```

→ スキル経由でもCLI経由(9節)と同じく、ドキュメント由来の13ノードはコード側と非連結になり、`affected calculate_total` はドキュメント側のノードだけを返した。
コミュニティ分割でも、13ノードは丸ごと1つのコミュニティ(「Design Notes Concepts」)になった。

原因の考察: extraction-spec.md のノードID規則は「`{ファイルの相対パス(拡張子なし)}_{シンボル名}`」で、AST側とIDを一致させて重複を防ぐためのもの。
しかしドキュメント内で言及されたシンボルにこの規則を当てはめると、stemはドキュメント自身のパス(`docs/design.md` → `docs_design`)になるため、`docs_design_calculate_total` とコード側の `shop_services_pricing_calculate_total` は構造的に一致しない。
CLI経路・スキル経路の計3回すべてで同じ結果になったのは、LLMの揺れではなくこのID規則による可能性が高い。

## 10. まとめ(数字)

| 項目 | 結果 |
|---|---|
| コードのみのグラフ化(169行サンプル) | ネットワーク遮断下で成功、1.36秒、最大RSS 87MB |
| コードのみのグラフ化(12.2万行) | ネットワーク遮断下で成功、9.38秒、最大RSS 162MB、5,285ノード / 13,391エッジ |
| 呼び出し関係の正解28件との比較 | 正しく抽出25件、部分的2件、欠落1件、誤検出0件 |
| MCPサーバー | `graphifyy[mcp]` が必要。導入後はオフラインで13ツールが動作 |
| `cluster-only` の既定挙動 | APIキーが無いと `claude -p` を自動で呼びに行く(オフライン時はフォールバックして完了) |
| `graph.html` | 閲覧時にunpkg CDNが必要。オフラインではグラフ領域が空白 |
| 読み込み量(callers) | grep出力の約1/2〜1/3、ヒットファイル丸読みの数百分の1 |
| 意味解析(516バイトのMarkdown 1件) | CLI経路: 入力21,663〜28,612トークン、スキル経路: サブエージェント40,391トークン。3回すべてでドキュメント由来ノードがコードと非連結になり、`affected` の結果が変わった |
| スキルのインストール | `~/.claude/CLAUDE.md` を新規作成。インタプリタ解決でuvキャッシュの古い0.9.110が選ばれた |
