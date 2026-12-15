---
title: "AutoRAG Agent(Dazzi)のLiteモードを試した——検索は日本語の言い換えまで当たったが、公式の3行はUbuntu 24.04で止まった"
emoji: "🗂️"
type: "tech"
topics: ["ai", "rag", "typescript", "rust", "oss"]
published: false
---

## 今日のネタ: AutoRAG Agent(Dazzi)

[AutoRAG Agent](https://github.com/Marker-Inc-Korea/AutoRAG)は、手元のファイルを自然文で横断検索し、出典付きで答える「個人司書」型のローカルファーストRAGエージェントである。
npmパッケージ名は`@autorag/librarian`、デスクトップアプリ名は**Dazzi**。
CLI・TUI・MCPサーバー・TypeScript SDKとして公開されており、Apache License 2.0。
2026-12-14時点のGitHub Trending TypeScriptで言及され、累計約7,000 starを集めている。

ソースコード: https://github.com/Marker-Inc-Korea/AutoRAG
ライセンス: Apache-2.0(リポジトリ直下の`LICENSE`、および`legacy/`・各`plugins/*/LICENSE`すべてで確認)

なお同じリポジトリには旧来のPython製「AutoRAG」(RAGパイプラインの自動最適化ツール)が`legacy/`配下にメンテナンスモードで同梱されているが、今回検証するのは名前を引き継いだ別物の「AutoRAG Agent(2.0)」の方である。

本チャレンジの方針に従い、有料のDazzi Modelsプランやクラウド生成回答機能は使わず、キーワード+セマンティック検索だけで完結する**「Lite」モード**(ローカル埋め込み`EmbeddingGemma 2`、GPU不要)の範囲に検証を絞った。

## 検証環境

- WSL2上のUbuntu 24.04.3 LTS(glibc 2.39)、16スレッド、メモリ30GB
- Node.js v26.8.2 / npm 11.19.1(`package.json`の`engines.node`は`>=24.0.0`)
- aptで入れた`cargo 1.75.0` / `rustc 1.75.0`、`protoc`(libprotoc 3.20.3)が入っている状態
- `@autorag/librarian` 2.17.5

検索対象として、人事・経理・エンジニアリングの3フォルダに計5件のMarkdown/テキストファイルを用意した。
コマンドと実行ログは`experiments/day-078/README.md`・`experiments/day-078/results.md`・`experiments/day-078/local-runs/`にすべて残してある。

## 構成: Liteモードの中核は「もう1つのOSSバイナリ」

READMEが示す最短のセットアップは次の3行だけである。

```bash
bun install -g @autorag/librarian   # または: npm install -g @autorag/librarian
autorag lite init --search-paths "$HOME/Documents" --workspace "$HOME/.autorag/workspace"
autorag refresh --json
```

AutoRAG自体はTypeScript製のCLIだが、ハイブリッド検索(キーワード+セマンティック)を実際に担っているのは[MinSync](https://github.com/NomaDamas/minsync)という別プロジェクトのRustバイナリである。
設定で`minSync.enabled: false`にすることはできず、CLIは「MinSync is required and cannot be disabled」というエラーを返す。
つまりこのバイナリが使える状態でない限り、Liteモードの検索機能は一切動かない。

`autorag refresh`は、MinSyncが見つからないと自動で導入を試みる。
配布されている`dist/core.js`の`ensureMinSyncBinary`を読むと、順番は次のとおりだった。

1. PATHに`cargo`があれば、`cargo install minsync --version 0.7.9 --locked`でソースからビルドする
2. 失敗したら、GitHub Releaseからプラットフォームに合うビルド済みバイナリを取得する

## つまずいたこと: 公式の3行目が`write EPIPE`で止まる

npmでのインストールは37秒、`autorag lite init`も問題なく通った。

```
$ npm install -g --prefix ~/day078-work/npm-global @autorag/librarian   # 手元の環境を汚さないよう導入先だけ変えた
added 546 packages in 37s
$ autorag lite init --search-paths ~/day078-work/samples --workspace "$HOME/.autorag/workspace"
Wrote /home/matsu/.autorag/config.json.
```

ところが3行目の`autorag refresh`で止まった。

```
$ autorag refresh --json
{
  "ok": false,
  "error": "MinSync is required but installing the `minsync` binary failed: Writing to MinSync stage failed: write EPIPE. Install it manually with `cargo install minsync`."
}
```

`write EPIPE`は「書き込もうとした相手のプロセスがもういない」という意味で、これだけでは原因が分からない。
上の2つの経路を1つずつ手で試すと、両方とも通らないことが分かった。

1つ目のcargo経路は、aptのRustが古くて即座に断られた。
`minsync 0.7.9`の`Cargo.toml`は`rust-version = "1.94"`を指定している。

```
$ cargo install minsync --version 0.7.9 --locked
error: cannot install package `minsync 0.7.9`, it requires rustc 1.94 or newer, while the currently active rustc version is 1.75.0
```

2つ目のGitHub Releaseのバイナリ(v0.7.10)は、ダウンロードもハッシュの照合も通ったが、起動できなかった。

```
$ ./minsync --version
./minsync: /lib/x86_64-linux-gnu/libm.so.6: version `GLIBC_2.43' not found (required by ./minsync)
$ ldd --version | head -1
ldd (Ubuntu GLIBC 2.39-0ubuntu8.13) 2.39
```

ビルド済みバイナリはglibc 2.43を要求しており、Ubuntu 24.04 LTSのglibc 2.39では動かない。
AutoRAGはこのバイナリを起動して標準入力にJSONを書き込もうとするが、プロセスが即座に終了しているので`write EPIPE`になる、というのが真相だった。
エラーメッセージに「glibc」の文字は一切出てこない。

## 対処: 新しいRustでMinSyncをビルドする

エラーメッセージの案内どおり`cargo install minsync`を手で実行することにした。
aptのRustは古いので、rustupで最新の安定版(`rustc 1.100.1`)を入れてからビルドした。

```
$ rustc --version
rustc 1.100.1 (20ddd0171 2026-11-25)
$ time cargo install minsync --version 0.7.9 --locked --root ~/day078-work/minsync-root
    Finished `release` profile [optimized] target(s) in 7m 57s
   Installed package `minsync v0.7.9` (executable `minsync`)
real	7m40.089s
user	86m41.253s
```

16スレッドで7分40秒、CPU時間にして86分のビルドだった。
MinSyncの依存クレートは`Cargo.lock`で772個ある。
ビルドには`protoc`(Protocol Buffersコンパイラ)が必要で、無い環境では`lance-encoding`クレートのビルドで`Could not find protoc`と止まる。
また、MinSyncは形態素解析ライブラリ`lindera`に`embed-ko-dic`フィーチャーを無条件で指定しているため、英語のファイルしか検索しなくても、ビルド時に韓国語辞書(`mecab-ko-dic`)をダウンロードして埋め込む。
Rust 1.94と`protoc`の要件は、MinSyncのREADMEのCI節には書かれているが、AutoRAGのREADMEの3行からはたどれない。

ビルドした`minsync`をPATHに置いて`autorag refresh`をやり直すと、今度は成功した。

```
$ autorag refresh --json
{
  "ok": true,
  "counts": { "scanned": 5, "written": 5, "deleted": 0, "skipped": 0 },
  ...
  "tier": "full",
  "staged": true
}
real	7m24.147s
```

5ファイルで7分24秒かかったが、ほとんどは埋め込みモデルの初回ダウンロードだった。
`~/.cache/im-not-llm/models/`に`google/embeddinggemma-2`(1.5GB)と`nlpai-lab/KURE-Sparse-nano`(287MB)が置かれた。
2回目の`refresh`は変更が無いので3秒で終わった。
MinSyncの設定ファイルを見ると、密ベクトルはEmbeddingGemma 2(768次元)、疎ベクトルはKURE-Sparse-nano、それに多言語BM25を組み合わせ、LanceDBに保存する構成だった。

## 検索結果: 言い換えも日本語も1位に当たった

まず、キーワードを1語も共有しない言い換えのクエリで検索した。

```
$ autorag lite retrieve "work from home rules" --top-k 3 --json
```

| クエリ | 1位のファイル | 所要時間 |
|---|---|---|
| refund approval policy | hr/expense-reimbursement.md | 4.8秒 |
| work from home rules | hr/remote-work-policy.md | 4.7秒 |
| how do I get my money back for a cancelled trip | hr/expense-reimbursement.md | 3.0秒 |
| what should I do if errors spike after a release | eng/deploy-runbook.md | 4.6秒 |
| does the search path call an LLM | eng/architecture-overview.txt | 4.6秒 |
| 在宅勤務は週に何日まで | hr/remote-work-policy.md | 4.7秒 |

6クエリとも、意図したファイルが1位に来た。
比較のため、同じ語句で`grep`を引くと、5つとも1件もヒットしなかった。

```
$ grep -ril "work from home" samples      # (exit=1)
$ grep -ril "money back" samples          # (exit=1)
$ grep -ril "cancelled trip" samples      # (exit=1)
$ grep -ril "errors spike" samples        # (exit=1)
$ grep -ril "在宅勤務" samples             # (exit=1)
```

リモートワーク規定のファイルは"Employees may work remotely up to 3 days per week"のように英語で書かれており、「在宅勤務」という単語はどこにも無い。
それでも日本語の質問でこのファイルが1位に来たので、EmbeddingGemma 2による意味検索が効いていると判断した。

一方で、検索結果を読むうえで注意が要る点もあった。
`--top-k 5`で"refund approval policy"を検索すると、サンプルが5件しかないので全件が返り、スコアは1、0.488、0.488、0.484、0となった。
同じクエリを`--top-k 3`で引くと2位と3位のスコアは0になったので、スコアは返した結果の中で最大1・最小0に正規化されているようだ。
スコアの絶対値で「どのくらい関連しているか」を判断することはできない。

## 気になったこと: 状態表示と実際の挙動が食い違う

意味検索が効いているにもかかわらず、`autorag lite status --json`は次の警告を出した。

```
"code": "embedding-unavailable",
"message": "No embedding backend is running, so semantic search is unavailable (keyword search still works). Start `inl serve --idle-timeout 0` ..."
```

MinSyncの設定では埋め込みが`native:google/embeddinggemma-2`、つまりMinSyncのプロセス内で計算する方式になっており、別プロセスの`inl serve`は起動していない。
状態表示は別プロセスの有無だけを見ているように見える。

また、Liteモードのほかの機能は追加のバイナリを必要とした。
ファイル名検索は`lightfind`が無いとヒット0件になり、重複検出は`dupey`が無いと`Unable to run dupey: spawn dupey ENOENT`で動かなかった。
今回はこの2つを導入していないので、これらの機能は未検証である。

## まとめ

AutoRAG AgentのLiteモードは、一度動き出せば検索の質は高かった。
キーワードを共有しない言い換えや日本語の質問でも、5ファイル中の正しいファイルを1位に返し、`grep`では1件も拾えないものを拾えた。
クラウドのAPIキーもGPUも使っていない。

一方で、そこに至るまでの道のりは、READMEの3行から想像するよりずっと長かった。
Ubuntu 24.04 LTSでは、ビルド済みバイナリがglibcの要件で起動せず、aptのRustではソースビルドも断られ、どちらも`write EPIPE`という一言にまとめられてしまう。
新しいRustで8分弱のビルドをし、1.8GBの埋め込みモデルをダウンロードして、ようやく最初の検索ができた。
「ローカルで完結する個人用検索」という看板どおりのものは手に入るが、最初の1回の導入にはRustのビルド環境を用意する覚悟が要る、というのが筆者の実感である。

出典・ライセンス:
- AutoRAG Agent(`@autorag/librarian`): https://github.com/Marker-Inc-Korea/AutoRAG (Apache-2.0)
- MinSync: https://github.com/NomaDamas/minsync (MIT、`Cargo.toml`の`license`フィールドで確認)
