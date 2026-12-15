# Day 078 — AutoRAG Agent (Dazzi) の Lite モードでローカルファイル横断検索を試す

## 対象

- https://github.com/Marker-Inc-Korea/AutoRAG (npm: `@autorag/librarian`, Apache-2.0)
- デスクトップアプリ名は Dazzi。本検証は有料の Dazzi Models / クラウドAPIキーを使わない
  「Lite」モード(ハイブリッド検索のみ、生成回答なし)に絞っている。

## 再現手順

```bash
# 1. バージョン確認(公式はNode.js 24+ / Bun 1.2+を要求)
node --version   # v22.23.5 だった(要件未満)
bun --version    # v1.4.4 (要件を満たす)

# 2. インストール
#    公式手順: bun install -g @autorag/librarian  (または npm install -g @autorag/librarian)
#    本Routine実行環境では、package.json が直接参照する xlsx@0.20.3 の取得先
#    https://cdn.sheetjs.com/... がネットワークポリシーで403ブロックされ、
#    bun/npmいずれのグローバルインストールも失敗した(Routine環境のネットワーク制限、
#    AutoRAG自体の問題ではない)。
#    ローカルプロジェクトを切り、npmの "overrides" で xlsx だけ npm registry上の
#    旧バージョン(0.18.5, 同じSheetJSのMITライセンス範囲内)に差し替えて
#    インストールを完了させた(xlsx自体は.xlsx解析用の依存で、今回のLiteモードの
#    検索経路では使っていない)。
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

# 3. サンプルファイル群を用意(hr/finance/engの3フォルダ、.md/.txt、計5ファイル)
#    詳細はresults.mdの「使ったサンプルファイル」参照。

# 4. Liteモードの初期化・インデックス作成・検索
AUTORAG=./day078-install/node_modules/.bin/autorag
node "$AUTORAG" lite init --search-paths <samples-dir> --workspace <workspace-dir>
node "$AUTORAG" refresh --json
node "$AUTORAG" lite retrieve "refund approval policy" --top-k 5 --json

# 5. 比較: 単純なgrepでの全文検索
grep -ril "refund" <samples-dir>
```

結果・出力は `results.md` を参照。
