---
title: "AutoRAG Agent(Dazzi)のLiteモードを導入してみた——検索の前に『検索エンジンそのものの導入』でつまずいた話"
emoji: "🗂️"
type: "tech"
topics: ["ai", "rag", "typescript", "rust", "oss"]
published: false
---

## 今日のネタ: AutoRAG Agent(Dazzi)

[AutoRAG Agent](https://github.com/Marker-Inc-Korea/AutoRAG)は、手元のファイルを自然文で横断検索し、出典付きで答える「個人司書」型のローカルファーストRAGエージェントである。npmパッケージ名は`@autorag/librarian`、デスクトップアプリ名は**Dazzi**。CLI・TUI・MCPサーバー・TypeScript SDKとして公開されており、Apache License 2.0。2026-12-14時点のGitHub Trending TypeScriptで言及され、累計約7,000 starを集めている。

ソースコード: https://github.com/Marker-Inc-Korea/AutoRAG
ライセンス: Apache-2.0(リポジトリ直下の`LICENSE`、および`legacy/`・各`plugins/*/LICENSE`すべてで確認)

なお同じリポジトリには旧来のPython製「AutoRAG」(RAGパイプラインの自動最適化ツール)が`legacy/`配下にメンテナンスモードで同梱されているが、今回検証するのは名前を引き継いだ別物の「AutoRAG Agent(2.0)」の方である。

本チャレンジの方針に従い、有料のDazzi Modelsプランやクラウド生成回答機能は使わず、キーワード+セマンティック検索だけで完結する**「Lite」モード**(ローカル埋め込み`EmbeddingGemma 2`、GPU不要)の範囲に検証を絞った。

## 構成: Liteモードの中核は「もう1つのOSSバイナリ」

READMEが示す最短のセットアップは次の3行だけである。

```bash
bun install -g @autorag/librarian   # または: npm install -g @autorag/librarian
autorag lite init --search-paths "$HOME/Documents" --workspace "$HOME/.autorag/workspace"
autorag refresh --json
```

筆者はまずこの手順をそのまま試した。`node --version`は`v22.23.5`で、`package.json`が要求する`>=24.0.0`を満たさなかったため、要件を満たす`bun`(`v1.4.4`、要件`>=1.2`)を主に使うことにした。

AutoRAG自体はTypeScript製のCLIだが、ハイブリッド検索(キーワード+セマンティック)を実際に担っているのは[MinSync](https://github.com/NomaDamas/minsync)という別プロジェクトのRustバイナリである。設定で`minSync.enabled: false`にすることはできず、READMEにも「MinSync is required and cannot be disabled」という制約がCLIのエラーメッセージとして実装されている。つまりこのバイナリが使える状態でない限り、Liteモードの検索機能(キーワード・セマンティックいずれも)は一切動かない。

`autorag refresh`を実行すると、内部では次の順でMinSyncバイナリの確保を試みる(コード上の挙動から確認)。

1. GitHub Releaseからプラットフォームに合うプリビルドバイナリをダウンロード
2. 失敗した場合、`cargo install minsync --version 0.7.9 --locked`でソースからビルド

ほとんどのユーザーは1.のプリビルドバイナリ取得だけで済むはずだが、筆者の検証環境では1.がうまくいかず、2.のソースビルド経路まで実際に試す機会になった。

## ソースビルド経路で見えた、READMEに書かれていない前提条件

`cargo install minsync --version 0.7.9 --locked`を単体で試すと、まず`lance-encoding`クレートのビルドで止まった。

```
error: failed to run custom build command for `lance-encoding v8.0.0`
Error: Custom { kind: NotFound, error: "Could not find `protoc`. ...
To install it on Debian, run `apt-get install protobuf-compiler`. ..." }
```

`protobuf-compiler`(Protocol Buffersコンパイラ)が必要、というのはAutoRAG・MinSYNCいずれのREADMEにも書かれていない前提条件だった。`apt-get install -y protobuf-compiler`で導入して再実行すると、今度は別のクレートで止まった。

```
error: failed to run custom build command for `lindera-ko-dic v3.0.7`
Error: LinderaError { kind: Io, source: Failed to download dictionary assets
    Caused by: Failed to download a valid file from all sources }
```

ソースを辿ると、MinSyncの`Cargo.toml`は形態素解析ライブラリ`lindera`に`embed-ko-dic`(韓国語辞書を埋め込む)フィーチャーを無条件で指定していた。

```toml
[dependencies.lindera]
version = "3.0.7"
features = ["embed-ipadic", "embed-ko-dic"]
```

このフィーチャーを使うと、ビルド時に`lindera-ko-dic`クレートの`build.rs`が`https://Lindera.dev/mecab-ko-dic-2.1.1-20180720.tar.gz`から辞書データをダウンロードして埋め込む。英語ファイルだけを検索対象にしていても、この韓国語辞書の取得自体はスキップできない作りになっている。MinSyncの開発元がMarker-Inc-Korea(韓国)であることを考えると自然な設計ではあるが、ソースからビルドする場合は「`protoc`の導入」と「`lindera.dev`への到達性」という2つの前提条件が、READMEの3行コマンドの裏に隠れていることになる。ちなみに`minsync`単体の依存クレート数は`Cargo.lock`で772個あり(`grep -c '^name = ' Cargo.lock`)、ソースビルドは軽い作業ではない。

## 検索結果そのものはローカル環境での確認が必要

本Routineの実行環境では、上記のGitHub ReleaseからのプリビルドMinSyncバイナリ取得、および代替手段として試したソースビルドの`lindera.dev`からの辞書取得のいずれも完了させることができず、肝心の検索機能(ハイブリッド検索はもちろん、ファイル名検索・重複検出も含む)を実際に動かして確認することはできなかった。詳しい切り分けは`experiments/day-078/results.md`に記録してある。

`autorag lite init`による設定ファイル(`~/.autorag/config.json`)の書き込みは問題なく動作し、`--search-paths`・`--workspace`で指定した内容が正しく反映されることは確認できた。CLIのコマンド体系(`init/setup/refresh/watch/status/search/lite */duplicates/tui`など)も`--help`で把握した。

人事・経理・エンジニアリングの3フォルダに計5件のMarkdown/テキストファイル("refund"という単語がリモートワーク規定のファイルには出てこないように意図的に配置)を用意し、単純な`grep -ril "refund"`では3ファイルがヒットすることを確認した。AutoRAGのハイブリッド検索がこの中から意味的に関連するファイルまで拾えるかどうかは、人間によるローカル環境での実行結果を踏まえてこの記事を更新する。

## まとめ

AutoRAG Agent(Dazzi)は、ローカルファイルを自然文で横断検索するという着想自体は明快で、CLI・TUI・MCP・SDKと間口も広い。一方でLiteモードの実体は、TypeScript製CLIの背後にRust製の重量級バイナリ(MinSync、772クレート)が隠れている構成で、そのバイナリの確保経路(GitHub Releaseでのプリビルド取得、またはcargoでのソースビルド)がREADMEの3行コマンドでは見えない前提条件を持っていることが、実際に手を動かしてみて分かった。
