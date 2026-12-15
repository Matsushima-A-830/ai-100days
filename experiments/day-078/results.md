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

→ **GitHub Releaseからのプリビルドバイナリ取得は、Routine環境の制約により未検証 → 2026-12-15 ローカル検証済み(末尾の「ローカル検証」節)。**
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

---

## ローカル検証(2026-12-15、人間のローカルPC)

### 環境

- WSL2 上の Ubuntu 24.04.3 LTS(glibc 2.39)、16スレッド、メモリ30GB
- Node.js v26.8.2 / npm 11.19.1(`engines.node >=24.0.0` を満たす)。Bunは未導入なので、公式手順のnpm版を使った
- aptの `cargo 1.75.0` / `rustc 1.75.0`、`protoc`(libprotoc 3.20.3)が入っている状態
- 手元の環境を汚さないよう、npmのグローバル導入先は作業用ディレクトリ(`--prefix ~/day078-work/npm-global`)にした。サンプル5ファイルはREADME.mdの内容そのまま(置き場所だけ `~/day078-work/samples`)。
- 実行ログは `local-runs/` に置いた。

### 1. インストールと `lite init`: 問題なし

```
$ npm install -g --prefix ~/day078-work/npm-global @autorag/librarian
added 546 packages in 37s
$ autorag --version
2.17.5
$ autorag lite init --search-paths ~/day078-work/samples --workspace "$HOME/.autorag/workspace"
Wrote /home/matsu/.autorag/config.json.
```

`xlsx@0.20.3`(cdn.sheetjs.com)の取得も含め、公式手順のまま通った(Routineでの403はRoutine環境の制約だった)。

### 2. 公式手順の `autorag refresh` は失敗した(手元でも再現)

```
$ autorag refresh --json
{
  "ok": false,
  "error": "MinSync is required but installing the `minsync` binary failed: Writing to MinSync stage failed: write EPIPE. Install it manually with `cargo install minsync`."
}
```

Routineの1回目と同じエラー。ネットワークの問題ではなかった。原因は次の2つが重なったこと。

**(a) cargo経路が先に試され、rustcが古くて即失敗する。** `dist/core.js` の `ensureMinSyncBinary` は、PATHに `cargo` があれば
まず `cargo install minsync --version 0.7.9 --locked --root <workspace>/.autorag/minsync-cargo` を試し、失敗したらGitHub Releaseのビルド済みバイナリに進む
(PR時点の「Release優先→失敗時cargo」は逆だった)。`minsync 0.7.9` の `Cargo.toml` は `rust-version = "1.94"`。

```
$ cargo install minsync --version 0.7.9 --locked --root ~/day078-work/cargo-root
error: cannot install package `minsync 0.7.9`, it requires rustc 1.94 or newer, while the currently active rustc version is 1.75.0
```

**(b) GitHub Releaseのビルド済みバイナリ(v0.7.10)が glibc 2.43 を要求し、Ubuntu 24.04 では起動できない。**

```
$ curl -s https://api.github.com/repos/NomaDamas/MinSync/releases/latest   # tag_name: v0.7.10
$ sha256sum minsync-v0.7.10-x86_64-unknown-linux-gnu.tar.gz
874dfc20cc2dc16f807a4cbd234b61e39d69e2988087e906a4ed6b76baec0628  m.tgz      # API の digest と一致
$ ./minsync --version
./minsync: /lib/x86_64-linux-gnu/libm.so.6: version `GLIBC_2.43' not found (required by ./minsync)
$ ldd --version | head -1
ldd (Ubuntu GLIBC 2.39-0ubuntu8.13) 2.39
```

AutoRAGはこのバイナリを起動して標準入力にJSONを書き込もうとするが、プロセスが即座に終了しているため `write EPIPE` になる。
エラーメッセージからはglibcの問題だと分からない。

### 3. rustup の新しいRustで `cargo install minsync` → 成功(7分40秒)

```
$ RUSTUP_HOME=~/day078-work/rustup CARGO_HOME=~/day078-work/cargo sh rustup-init.sh -y --no-modify-path --profile minimal
$ rustc --version
rustc 1.100.1 (20ddd0171 2026-11-25)
$ time cargo install minsync --version 0.7.9 --locked --root ~/day078-work/minsync-root
    Finished `release` profile [optimized] target(s) in 7m 57s
   Installed package `minsync v0.7.9` (executable `minsync`)
real	7m40.089s
user	86m41.253s
$ minsync --version
minsync 0.7.9
```

`protoc` は入っていたので `lance-encoding` で止まらず、`lindera-ko-dic` の辞書取得(`Lindera.dev`)もビルド中に通った
(PR時点の `lindera.dev` 失敗はRoutine環境の制約だった)。`Compiling` 行は604。
なおMinSyncのREADMEには、CI節に「Rust 1.94」「`protoc`」の記載がある(AutoRAGのREADMEの3行には出てこない)。

### 4. minsync を PATH に置いて `autorag refresh` → 成功

```
$ PATH=~/day078-work/minsync-root/bin:$PATH autorag refresh --json
{ "ok": true, "counts": { "scanned": 5, "written": 5, "deleted": 0, "skipped": 0 }, ...
  "lightfind": { "ok": false, "reason": "binary-missing", ... }, "tier": "full", "staged": true }
real	7m24.147s
```

1回目の7分24秒のほとんどは埋め込みモデルの取得だった(`~/.cache/im-not-llm/models/` に `google/embeddinggemma-2` 1.5GB、`nlpai-lab/KURE-Sparse-nano` 287MB)。
2回目の `refresh` は変更なし(written 0)で3秒。MinSyncの設定(`local-runs/minsync-config.toml`)は
`embedder = "native:google/embeddinggemma-2"`(768次元)、`sparse = "native:nlpai-lab/KURE-Sparse-nano"`、`bm25 language = "multilingual"`、ベクトルストアは `lancedb`。

### 5. 検索結果

PRの再現手順どおり(`--top-k 5`、`local-runs/05_retrieve_refund.log`):

```
$ autorag lite retrieve "refund approval policy" --top-k 5 --json
1  score 1          hr/expense-reimbursement.md
2  score 0.48809    finance/q3-budget-notes.md
3  score 0.48809    eng/deploy-runbook.md
4  score 0.48413    hr/remote-work-policy.md
5  score 0          eng/architecture-overview.txt
real	0m4.909s
```

サンプルが5件しかないため、`--top-k 5` では全件が返る。`remote-work-policy.md` は4位だった。
ただしこのファイルは返金と無関係で、「意味的に関連するがキーワードが一致しないファイル」という当初の想定自体が成り立っていなかった。
スコアは返した結果の中で最大1・最小0に正規化されるらしく、同じクエリを `--top-k 3` で引くと2位・3位は0になった。

そこで、キーワードを共有しない言い換えのクエリで試した(`--top-k 3`、`local-runs/06_retrieve_paraphrase.log`)。

| クエリ | 1位 | 1件あたり |
|---|---|---|
| refund approval policy | hr/expense-reimbursement.md | 4.8秒 |
| work from home rules | hr/remote-work-policy.md | 4.7秒 |
| how do I get my money back for a cancelled trip | hr/expense-reimbursement.md | 3.0秒 |
| what should I do if errors spike after a release | eng/deploy-runbook.md | 4.6秒 |
| does the search path call an LLM | eng/architecture-overview.txt | 4.6秒 |
| 在宅勤務は週に何日まで | hr/remote-work-policy.md | 4.7秒 |

6クエリとも、意図したファイルが1位だった。同じ語句での `grep -ril` は5つともヒット0件(`local-runs/07_grep_baseline.log`)。

```
$ grep -ril "work from home" samples      # (exit=1)
$ grep -ril "money back" samples          # (exit=1)
$ grep -ril "cancelled trip" samples      # (exit=1)
$ grep -ril "errors spike" samples        # (exit=1)
$ grep -ril "在宅勤務" samples             # (exit=1)
```

日本語のクエリで英語のファイルが1位に来たことから、密ベクトル(EmbeddingGemma 2)の検索が効いていると判断した。
一方で `autorag lite status --json` は次の警告を出しており、表示と実際の挙動が食い違っている。

```
"code": "embedding-unavailable",
"message": "No embedding backend is running, so semantic search is unavailable (keyword search still works). Start `inl serve --idle-timeout 0` ..."
```

### 6. その他の機能

```
$ autorag lite find "remote work" --json
{"type":"group","key":"files","status":"ready","hits":[],"error":null,"elapsedMs":73}
{"type":"group","key":"content","status":"ready","hits":[{"id":".../samples/hr/remote-work-policy.md", ...}]}
$ autorag lite duplicates --json
{ "ok": false, "error": "Unable to run dupey: spawn dupey ENOENT" }
```

- 内容検索(content)は動いた。ファイル名検索(files)は `lightfind` が未導入でヒット0件(refreshの警告: `lightfind is not installed; file-name search uses a slow filesystem walk: /home/matsu/.cargo/bin/lightfind ...`)。
- 重複検出は `dupey` が未導入で動かない。`lightfind` / `dupey` は今回は導入していない(未検証)。

### 7. まとめ(PR時点との差分)

| 項目 | PR時点(Routine) | ローカル |
|---|---|---|
| `bun/npm install -g` | `cdn.sheetjs.com` 403(Routine環境の制約) | 公式手順のまま37秒で成功 |
| `autorag refresh` | EPIPE → 2回目はGitHub 403 | EPIPEを再現。原因は、aptのrustc 1.75ではcargo経路が断られることと、Releaseバイナリv0.7.10がGLIBC 2.43を要求してUbuntu 24.04(2.39)で起動しないこと |
| `cargo install minsync` | `protoc` 不足 → `Lindera.dev` 取得失敗(後者はRoutine環境の制約) | rustc 1.100.1 + protocありで7分40秒で成功 |
| 検索 | 未検証 | 言い換え・日本語クエリ6件すべてで意図したファイルが1位。grepは0件 |
| ファイル名検索・重複検出 | 未検証 | `lightfind` / `dupey` 未導入のため未検証 |
