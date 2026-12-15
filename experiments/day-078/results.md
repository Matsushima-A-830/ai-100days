# Day 078 検証結果 — AutoRAG Agent(Dazzi)のLiteモードをセットアップする

## 検証したもの

- リポジトリ: https://github.com/Marker-Inc-Korea/AutoRAG (npm: `@autorag/librarian`, デスクトップアプリ名 Dazzi)
- ライセンス: リポジトリ直下の `LICENSE`(Apache License 2.0)。`legacy/LICENSE`・`plugins/hermes/LICENSE`・`plugins/remote-agents/LICENSE`・`plugins/dazzi/LICENSE` もすべて同じApache-2.0だった。
  依存する `minsync` バイナリ本体(後述)は別プロジェクトで、`cargo install`時に取得したソース(`~/.cargo/registry/src/.../minsync-0.7.9/Cargo.toml`)の`license`フィールドはMIT。
- バージョン要件: `package.json` の `engines.node` は `>=24.0.0`。本検証環境のNode.jsは`v22.23.5`で要件未満だったため、Bun(`v1.4.4`、要件`>=1.2`を満たす)を主に使った。

```
$ node --version
v22.23.5
$ bun --version
1.4.4
```

## インストール

公式README記載の最短手順は次の3行。

```bash
bun install -g @autorag/librarian   # or: npm install -g @autorag/librarian
autorag lite init --search-paths "$HOME/Documents" --workspace "$HOME/.autorag/workspace"
autorag refresh --json
```

`bun install -g @autorag/librarian` を試すと、`package.json` が直接参照する `xlsx@0.20.3` の取得先 `https://cdn.sheetjs.com/...` に接続できず失敗した。

```
$ bun install -g @autorag/librarian
error: ProxyConnectFailed (403) downloading tarball xlsx@https://cdn.sheetjs.com/xlsx-0.20.3/xlsx-0.20.3.tgz
```

→ Routine環境の制約により未検証、ローカル検証待ち(人間の手元ネットワークでは`cdn.sheetjs.com`は一般的に到達可能なはずで、再現手順はREADME.md参照)。

検証を先に進めるため、ローカルプロジェクトを切り npm の `overrides` で `xlsx` だけ npm registry 上の旧バージョン(`0.18.5`)に差し替えてインストールを完了させた(xlsxは`.xlsx`解析用の依存で、今回のLiteモードの検索経路では使っていない)。

```
$ npm install   # package.json に "overrides": {"xlsx": "0.18.5"} を追加した状態
added 553 packages, and audited 554 packages in 43s
$ node ./node_modules/.bin/autorag --version
2.17.5
```

CLIは動き、`--help`で以下のコマンド体系を確認した: `init/setup/refresh/watch/status/search/evidence/memory/ltr/index/health/lite */duplicates/attachments/connect/tui/models/update-check/automate`。

## `autorag lite init` — 設定ファイルの書き込み(成功)

```
$ node ./node_modules/.bin/autorag lite init --search-paths <samples-dir> --workspace <workspace-dir>
Wrote /root/.autorag/config.json.
```

`~/.autorag/config.json` の中身を確認すると、`searchPaths`・`workspacePath`・`minSync: {enabled:true, autoInstall:true}`・`lightfind` 等が指定どおりに書き込まれていた。設定ファイルの生成自体は問題なく動く。

## `autorag refresh` — MinSyncバイナリの自動取得に失敗

Liteモードの検索(キーワード・セマンティックいずれも)は内部的に `minsync` というRustバイナリに依存しており、`minSync.enabled: false` は設定として拒否される(CLIのエラーメッセージより: "MinSync is required and cannot be disabled")。つまりこのバイナリが使えない限り、Liteモードの検索機能は一切動かない。

`autorag refresh --json` を実行すると、AutoRAGは (1) GitHub Releaseからのプリビルドバイナリ取得 → 失敗時は (2) `cargo install minsync` でのソースビルド、の順にフォールバックする(実装は`dist/core.js`のミニファイされたコードから確認)。本検証環境では両方の経路を実際に試したが、いずれも完走しなかった。

```
$ node ./node_modules/.bin/autorag refresh --json
{
  "ok": false,
  "error": "MinSync is required but installing the `minsync` binary failed: Writing to MinSync stage failed: write EPIPE. Install it manually with `cargo install minsync`."
}
```

2回目の実行では異なるエラーが出た(`minsync`の自動インストールは再試行のたびに内部の分岐が変わりうる)。

```
$ node ./node_modules/.bin/autorag refresh --json
{
  "ok": false,
  "error": "MinSync is required but installing the `minsync` binary failed: GitHub release request failed with HTTP 403. Install it manually with `cargo install minsync`."
}
```

→ **GitHub Releaseからのプリビルドバイナリ取得は、Routine環境の制約により未検証、ローカル検証待ち。**
(原因を切り分けるため直接 `curl https://api.github.com/repos/NomaDamas/MinSync/releases/latest` を叩いたところ、本Routineのセッション固有のGitHubアクセス制限によるエラーであることを確認した。一般的な家庭・オフィスのネットワークでは起きないはずのRoutine環境固有の制約であり、ツール自体の問題ではない。)

## `cargo install minsync` を手動で試す(ソースビルド経路の実地確認)

フォールバック経路がどこまで動くかを確かめるため、`minsync`単体を手動で `cargo install minsync --version 0.7.9 --locked` してみた。

1回目(`protoc`未導入の状態):

```
$ cargo install minsync --version 0.7.9 --locked --root <dir>
   Compiling lance-encoding v8.0.0
error: failed to run custom build command for `lance-encoding v8.0.0`
  Error: Custom { kind: NotFound, error: "Could not find `protoc`. ...
  To install it on Debian, run `apt-get install protobuf-compiler`. ..." }
error: failed to compile `minsync v0.7.9`
```

`apt-get install -y protobuf-compiler` で`protoc`(libprotoc 3.21.12)を導入し再実行すると、別のクレートでビルドが止まった。

```
$ apt-get install -y protobuf-compiler
$ cargo install minsync --version 0.7.9 --locked --root <dir>
   Compiling lindera-ko-dic v3.0.7
error: failed to run custom build command for `lindera-ko-dic v3.0.7`
  Error: LinderaError { kind: Io, source: Failed to download dictionary assets
      Caused by: Failed to download a valid file from all sources }
error: failed to compile `minsync v0.7.9`
```

ソースを確認すると、`minsync`の`Cargo.toml`は`lindera`クレートに`embed-ko-dic`(韓国語形態素解析辞書を埋め込む)フィーチャーを無条件で指定しており、ビルド時に `https://Lindera.dev/mecab-ko-dic-2.1.1-20180720.tar.gz` から辞書データを取得する(今回の英語ファイルだけの検証でも、Korean辞書の取得自体はスキップできない作り)。

```
$ grep -n "embed-ko-dic" ~/.cargo/registry/src/*/minsync-0.7.9/Cargo.toml
features = ["embed-ipadic", "embed-ko-dic"]
$ grep -n "download_urls" ~/.cargo/registry/src/*/lindera-ko-dic-3.0.7/build.rs
download_urls: &["https://Lindera.dev/mecab-ko-dic-2.1.1-20180720.tar.gz"],
```

`minsync`の依存クレート数は`Cargo.lock`で772個(`grep -c '^name = ' Cargo.lock`)。ソースビルドは重量級で、1回のビルド試行(失敗するまで)に数分かかった。

→ **`https://Lindera.dev/...`への到達性もRoutine環境の制約により未検証、ローカル検証待ち。**
(人間の手元ネットワークでは通常問題なく到達できるはずのCDNであり、GitHub Release経由のプリビルド取得が正常に動けばそもそもこのソースビルド経路自体踏む必要がない。)

## `minsync`不在の影響範囲 — refreshパイプライン全体が止まる

`minsync`が使えない間は、意味検索だけでなくAutoRAGのLiteモードの他の機能も連鎖的に動かなかった。

```
$ node ./node_modules/.bin/autorag lite find "remote work" --json
{"type":"group","key":"content","status":"error","hits":[],
 "error":"MinSync is required but the `minsync` binary was not found..."}
{"type":"group","key":"files","status":"ready","hits":[],"error":null,"elapsedMs":18}

$ node ./node_modules/.bin/autorag lite status --json
{"state":"failed","components":{"minsync":"unavailable","lightfind":"configured"},
 "lastError":"Refresh failed: MinSyncRequiredError"}

$ node ./node_modules/.bin/autorag duplicates <samples-dir> --json
{"ok": false, "error": "Unable to run dupey: spawn dupey ENOENT"}
```

`lite find`の`files`グループ(ファイル名検索、`lightfind`担当)自体は「ready」を返すが、ヒット数は0だった。`lite status`を見ると、`minsync`が使えなかったせいで`refresh`全体が`failed`になり、`lightfind`のファイル名インデックス自体も構築されていなかった(`lightfind`は`configured`止まりで`ready`ではない)。`duplicates`コマンドが使う`dupey`という別のネイティブバイナリも同様に未導入だった。

**→ 結論: 本Routine実行環境では、AutoRAG Liteモードの検索系機能(ハイブリッド検索・ファイル名検索・重複検出のいずれも)を実際に動かして確認することができなかった。** 原因はいずれも`minsync`/`dupey`バイナリ取得経路(GitHub ReleaseとCDN)がRoutine環境の制約でブロックされたことによるもので、AutoRAG自体の不具合ではないと判断している。**人間の手元PC(制約のない通常のネットワーク)で、README.mdの再現手順に沿って`autorag lite init`→`autorag refresh`→`autorag lite retrieve`を実行し、実際の検索結果を確認してほしい。**

## 単純なgrepとの比較(ベースラインの作成のみ、AutoRAGは未使用)

今回用意したサンプル5ファイル(`hr/`に2件、`finance/`に1件、`eng/`に2件、"refund"というキーワードが本題でないファイルにも登場するように意図的に配置)に対し、素の`grep`で「refund」を検索すると次の3ファイルがヒットした。

```
$ grep -ril "refund" <samples-dir>
eng/deploy-runbook.md
hr/expense-reimbursement.md
finance/q3-budget-notes.md
```

`hr/remote-work-policy.md`(リモートワークの例外申請の文脈で"refund"という単語自体は出てこない)はgrepでは当然ヒットしない。AutoRAGのハイブリッド検索がこのファイルを意味的に拾えるかどうかは、上記の理由により今回は確認できていない。
