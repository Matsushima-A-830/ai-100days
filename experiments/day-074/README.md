# Day 074: Graphify-Labs/graphify

対象: https://github.com/Graphify-Labs/graphify (PyPIパッケージ名は `graphifyy`、yが2つ)

コードベースをTree-sitterでローカル静的解析し、AIコーディングアシスタントが問い合わせできるナレッジグラフ
(`graph.json` / `GRAPH_REPORT.md` / `graph.html`)に変換するツール。
Linux(x86_64, WSL2)上で、(1) コードのみのグラフ化がネットワーク遮断下で完結するか、
(2) 抽出された依存関係が正しいか(正解が分かっている自作サンプルで突き合わせ)、
(3) MCPサーバー経由でクエリできるか、(4) ドキュメントの意味解析パス(Claude Code CLIをLLMに使用)、
(5) grepベースの探索と比べて読み込み量がどれだけ変わるか、を検証した。結果は `results.md` を参照。

## ライセンス

`pip install graphifyy` で入る v0.9.129 の配布物(`graphifyy-0.9.129.dist-info/licenses/`)を確認した。

- パッケージメタデータ: `License-Expression: Apache-2.0`、`License-File: LICENSE, LICENSE-MIT, NOTICE`
- `NOTICE` の記載: 「This product is licensed under the Apache License, Version 2.0 (see LICENSE). Portions of this software were contributed under the MIT License prior to the relicensing and remain available under those terms. The original MIT license text is retained in LICENSE-MIT.」
- つまり「MITとApache-2.0から選べるデュアルライセンス」ではなく、**現行のコード本体はApache-2.0、再ライセンス前に寄稿された部分はMITのまま残る**という構成。どのファイル・コンポーネントが旧MIT部分かは配布物の中では区別されていない(NOTICEにも列挙なし)。
- 依存するtree-sitter各言語パーサ(`tree-sitter-python` 等)はそれぞれ別パッケージで、本検証ではライセンスを個別に確認していない。
- 本ディレクトリのサンプルコード `sample_shop/` は本検証用に自作したもの。

## 前提条件

- APIキー不要、GPU不要。
- Python 3.12.3(uvで作ったvenv。READMEの要件は3.11.5〜3.14)。
- MCPサーバーを使うには `graphifyy[mcp]` のextraが必要(素の `graphifyy` には `mcp` パッケージが入らない)。
- ドキュメントの意味解析は `--backend claude-cli` でローカルの Claude Code CLI(`claude -p`)を呼ぶ。新たなAPIキーは不要だが、Claude Codeのプラン利用分としてトークンを消費する。

## 再現手順

```bash
cd ai-100days/experiments/day-074
uv venv --python 3.12 .venv-day074
uv pip install --python .venv-day074/bin/python "graphifyy[mcp]"
G=$PWD/.venv-day074/bin

# 1) コードのみのグラフ化(ネットワーク遮断下で実行。unshare -rn はネットワーク名前空間を空にする)
cd sample_shop
unshare -rn $G/graphify extract . --code-only
unshare -rn $G/graphify cluster-only .          # GRAPH_REPORT.md / graph.html を生成
python3 ../dump_edges.py graphify-out/graph.json # calls/inherits/uses などのエッジ一覧

# 2) CLIのクエリ
$G/graphify callers calculate_total
$G/graphify chain checkout_demo apply_tax
$G/graphify affected Repository

# 3) MCPサーバー(stdio)にクライアントから問い合わせ
unshare -rn $G/python ../mcp_client.py $G/graphify-mcp graphify-out/graph.json

# 4) ドキュメントの意味解析(Claude Code CLIをLLMとして使う。出力先は別ディレクトリ)
$G/graphify extract . --backend claude-cli --out /tmp/day074-sem

# 4b) Claude Codeスキル経由(~/.claude/skills/graphify と ~/.claude/CLAUDE.md が作られる)
$G/graphify install --platform claude
cd ../skill_run && claude   # 起動後に /graphify . と入力
cd ../sample_shop

# 5) 大きめのコードベース(graphify自身のソース)で grep との比較
cp -r $G/../lib/python3.12/site-packages/graphify /tmp/day074-big/graphify
cd /tmp/day074-big && $G/graphify extract . --code-only && GRAPHIFY_BACKEND=none $G/graphify cluster-only .
$G/python /path/to/experiments/day-074/compare_callers.py /tmp/day074-big $G/graphify normalize_id save_manifest
$G/python /path/to/experiments/day-074/measure_tokens.py /tmp/day074-big $G/graphify
```

## ファイル

- `sample_shop/` — 検証用に自作した小さなPythonプロジェクト(12 .pyファイル+設計メモ1件、169行)。依存関係の正解を手で列挙できる規模にした
- `sample_shop/graphify-out/` — コードのみモードの出力(`graph.json` / `GRAPH_REPORT.md` / `graph.html`)
- `semantic_run1/`, `semantic_run2/` — `--backend claude-cli` で設計メモも含めて抽出したグラフとトークン消費量(2回実行)
- `skill_run/` — Claude Code上で `/graphify .`(スキル経由)を実行したときの入力コピーと出力(`graphify-out/`)
- `big_graph_GRAPH_REPORT.md` — graphify自身のソース(Python 112ファイル、約12.2万行)をグラフ化したレポート
- `dump_edges.py` — graph.jsonのエッジ一覧を出力
- `mcp_client.py` — graphify-mcp に stdio で接続し、ツール一覧と3つのツール呼び出しを試すクライアント
- `compare_callers.py` — grepで見つけた呼び出し箇所を「呼び出し元関数」単位にまとめて `graphify callers` と突き合わせる
- `measure_tokens.py` — 同じ質問に答えるための読み込み量(grep / grep+ファイル丸読み / graphify terse / graphify query)を比較
- `screenshots/` — `graph.html` をネット接続あり/なしで開いたスクリーンショット
