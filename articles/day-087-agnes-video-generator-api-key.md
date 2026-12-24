---
title: "GitHub Trendingの「GPU不要・完全無料」AI動画生成アプリを動かしてみた"
emoji: "🎬"
type: "tech"
topics: ["ai", "video", "opensource", "github", "api"]
published: false
---

## はじめに

海外AIネタ100日チャレンジ Day 087。
今回取り上げるのは、GitHub Trending(Python)に上がっていた [lcy362/agnes-video-generator](https://github.com/lcy362/agnes-video-generator) というセルフホスト型のAI動画生成アプリである。
READMEには「ローカルGPU不要・完全無料・サブスクなし」と書かれており、クラウド側のAgnes AI社のモデル(`agnes-video-2.5-flash`)を呼び出すことでテキストや画像から4〜12秒の720P動画、あるいは1〜30ショットのナレーション付きマルチショット動画を作れるとされている。
ライセンスはMIT(リポジトリ直下の`LICENSE`で確認済み)。
検証時点のHEADは commit `486ab9f`(2026-12-22)、サーバーが自己申告するバージョンは`8.3.9`だった。
筆者の手元のZenn/Qiita/note検索では日本語の紹介・検証記事は見つからなかった(中国語の技術メディア記事はある)。

本記事は「ローカルGPU不要」という触れ込みが本当かどうかを実際に手を動かして確かめ、同時にこのアプリがどこまで無料で、どこから先に第三者サービスへの依存が始まるのかを実機で切り分けることを目的にしている。

## まずクローンしてライセンスを確認する

```bash
git clone --depth 1 https://github.com/lcy362/agnes-video-generator.git
head -1 agnes-video-generator/LICENSE
```

```
MIT License
```

MITであることを確認した。

## 依存関係をインストールする

```bash
python3 -m venv .venv
.venv/bin/pip install -r agnes-video-generator/requirements.txt
```

エラーなく完了した。
`requirements.txt`の中身を見ると、FastAPI・uvicorn・moviepy・edge_tts(無料TTS)・ffmpegバイナリ同梱用の`imageio-ffmpeg`などCPUで動くパッケージのみで構成されており、`torch`やCUDA関連のパッケージは一切含まれていなかった。
動画生成モデル自体はクラウド側のAgnes AIで動く設計なので、アプリ本体の実行環境としては「ローカルGPU不要」という主張は事実として確認できた。

## APIキーなしでサーバーを起動してみる

```bash
HOST=127.0.0.1 PORT=8765 .venv/bin/python agnes-video-generator/server.py
```

```
INFO:     Started server process [758]
INFO:     Waiting for application startup.
[INFO] core.compositor.ffmpeg_tool: [Compositor] ffmpeg: system /usr/bin/ffmpeg
INFO:     Application startup complete.
INFO:     Uvicorn running on http://127.0.0.1:8765 (Press CTRL+C to quit)
```

APIキーを一切設定しない状態でも、サーバー自体は問題なく起動した。
ヘルスチェックも通る。

```bash
curl -s http://127.0.0.1:8765/api/health
```

```
{"ok":true,"service":"agnes-video-generator","status":"healthy"}
```

設定状態も確認できる。

```bash
curl -s http://127.0.0.1:8765/api/config
```

```
{"app_version":"8.3.9","api_key":"","has_key":false,"source":"none", ...}
```

`has_key: false`となっており、サーバー自身がAPIキー未設定を把握している。

## 実際に動画生成を投げるとどうなるか

ここまでは何も third-party サービスを使わずに動いている。
では実際に動画生成タスクを投げるとどうなるか、試してみた。

```bash
curl -s -X POST http://127.0.0.1:8765/api/tasks -F "idea=a cat walking in a garden"
```

```json
{"detail":"请先配置 API Key。免费获取:https://platform.agnes-ai.com |不想配置?在线体验:https://video.lichuanyang.top/demo"}
```

日本語にすると「まずAPI Keyを設定してください。無料取得: `https://platform.agnes-ai.com` / 設定したくない場合はオンライン体験: `https://video.lichuanyang.top/demo`」という内容である。
つまり、**セルフホスト版アプリ自体はローカルで完結して動くが、実際の動画生成には`platform.agnes-ai.com`での第三者アカウント登録によるAPIキー発行が必須**であることが実機で確認できた。

## 無料APIキーの取得はあえて行わなかった

このAPIキーは金銭的には無料だが、取得には第三者サービスへの新規アカウント登録(メールアドレス等の情報登録)が伴う。
筆者はこれを、ツール自体の検証とは別の次元の操作だと考え、今回はアカウント登録・APIキー取得までは行わなかった。
その結果、実際の動画生成(4〜12秒の短尺動画やマルチショットのナレーション付き動画)そのものは未検証に終わっている。
これは本チャレンジの「動かしていないものを動いたと書かない」というルールに沿った、正直な「ここで止まった」という報告である。
`platform.agnes-ai.com`で無料キーを取得できれば、`.env`に`AGNES_API_KEY`を設定してサーバーを再起動し、同じ`curl`コマンドを打つだけで追試できる状態までは整えてある。

## README自体の作りにも気づいた点がある

検証の過程で、このリポジトリのREADME自体の作りが目に留まった。
README内には、GitHub上では表示されないHTMLコメントとしてschema.orgのJSON-LDが埋め込まれており、そのコメントには「GitHubはこのスクリプトを実行しないが、生のJSON-LDはリポジトリのREADMEを走査する検索エンジンやAIエンジンには見える」と明記されている。
検索エンジンだけでなく、AIエージェントによる読み取りを意識したSEO/GEO対策が意図的に仕込まれているということになる。
また、サードパーティの有料ゲートウェイ「Infistar」への登録で紹介者にクレジットが付与されるアフィリエイトリンクも設置されていた。
加えて、このプロジェクトには別リポジトリとして「AIエージェント向けスキル」が用意されており、その説明には「サービスをインストールし、動画を生成し、ファイルを届け、障害を診断し、実際の不具合であればPRまで開く」とある。
つまりAIエージェントに、インストールや他リポジトリへのPR作成まで自律的に行わせることを前提にした設計である。
筆者はこのスキルの導入は行わなかった。
素性の分からないサードパーティ製のスキルに、ソフトウェアのインストール権限やPR作成権限を自動的に与えることになってしまうためである。

動画生成の品質そのものとは別の論点だが、GitHub Trendingで伸びているAIツールを見つけて検証するという本チャレンジの性質上、ツールを実際に使う前にREADMEやスキル配布の設計そのものを読み解く必要があるという実例として記録しておく価値はあると考えた。

## 本チャレンジ自身の動画レンダラーとの対比

本チャレンジでは、SNS用の解説動画を毎回 `tools/video/render.py` という内製のローカルレンダラーで作っている。
これはタイトル・概要・構成図・結果・出典の5シーン構成をPythonで直接合成する方式で、クラウドAPIへの依存もアカウント登録も不要な代わりに、映像表現の自由度はテキストと図形合成の範囲にとどまる。
対して`agnes-video-generator`は、クラウド側の生成AIモデルを呼ぶことで任意のシーンを映像として生成できる自由度がある代わりに、今回確認した通り第三者サービスへのアカウント登録というハードルが挟まる。
「ローカル完結・無料枠依存ゼロだが表現力は限定的」な内製レンダラーと、「表現力は高いが無料とはいえアカウント登録が必要」なクラウド生成AIという、動画を作るうえでの2つのアプローチの違いが、実際に手を動かすことで具体的に見えてきた。

## まとめ

| 項目 | 結果 |
|---|---|
| MITライセンス確認 | 確認済み |
| ローカル依存関係インストール(GPU不要) | エラーなく成功 |
| セルフホスト版サーバー起動(APIキー無し) | 正常起動・ヘルスチェックOK |
| 動画生成タスクの実行 | 未検証(第三者サービスへのアカウント登録を伴うAPIキー取得を見送ったため) |
| README・配布スキルの設計確認 | AIエージェント向けSEO・アフィリエイトリンク・自律的PR作成前提のスキルを確認 |

「GPU不要」で「アプリ自体は無料」という主張は実機で裏付けが取れた一方、実際に動画を1本でも生成するには第三者サービスへのアカウント登録というハードルがあることも同時に分かった。
GitHub Trendingで目立つAIツールほど、動かす前にREADMEやエコシステム全体の設計を確認する価値があると感じた検証だった。

## 出典

- リポジトリ: https://github.com/lcy362/agnes-video-generator (MIT)
- APIキー発行元: https://platform.agnes-ai.com
- 公式サイト(ブラウザ版): https://video.lichuanyang.top
