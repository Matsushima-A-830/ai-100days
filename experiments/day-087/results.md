# Day 087 検証結果: lcy362/agnes-video-generator

## 検証対象

- リポジトリ: https://github.com/lcy362/agnes-video-generator
- 検証時点のHEAD: commit `486ab9f96f2d228d8865a0edfd0f399f071b51b4`(2026-12-22)
- サーバーが自己報告するアプリバージョン: `8.3.9`(README記載の最新リリースノートは v8.3.0 なので、それ以降のパッチが入っている)
- ライセンス: MIT(リポジトリ直下の`LICENSE`ファイルで確認。Copyright (c) 2026 lcy362)

## 1. クローンとライセンス確認

```
$ git clone --depth 1 https://github.com/lcy362/agnes-video-generator.git
Cloning into 'agnes-video-generator'...
$ head -1 LICENSE
MIT License
```

MITであることを確認した。

## 2. 依存関係インストール(ローカルのみ・GPU不要)

```
$ python3 -m venv .venv
$ .venv/bin/pip install --quiet --upgrade pip
$ .venv/bin/pip install --quiet -r /tmp/agnes-video-generator/requirements.txt
```

エラーなく完了。`requirements.txt`には`torch`やCUDA関連パッケージは一切含まれておらず、
FastAPI・uvicorn・moviepy・edge_tts(無料TTS)・khatt/mishkal(アラビア語字幕用)など
CPU上で動くパッケージのみだった。README/今日の候補メモの「ローカルGPU不要」という主張は、
少なくとも**このアプリ自体の実行環境としては**事実として確認できた(動画生成モデル自体はクラウド側のAgnes AIで動く設計のため)。

venvサイズ: 383M(依存パッケージ込み)。

## 3. サーバー起動(APIキーなしの状態)

```
$ HOST=127.0.0.1 PORT=8765 .venv/bin/python server.py
INFO:     Started server process [758]
INFO:     Waiting for application startup.
[INFO] core.api.error_collector: [ErrorCollector] Workspace root set to /tmp/agnes-video-generator/.working_dir
[WARNING] core.audio.voices: [Voices] edge_tts.list_voices failed (No server date in headers.); using fallback catalog
[INFO] __main__: [Startup] Voice catalog loaded
[INFO] core.compositor.ffmpeg_tool: [Compositor] ffmpeg: system /usr/bin/ffmpeg
[INFO] __main__: [Compositor] ffmpeg resolved: /usr/bin/ffmpeg
INFO:     Application startup complete.
INFO:     Uvicorn running on http://127.0.0.1:8765 (Press CTRL+C to quit)
```

APIキーを一切設定しない状態でも、サーバー自体は正常に起動した。
(`edge_tts.list_voices`の失敗は、今回の実行環境のネットワーク制限で`speech.platform.bing.com`への
接続がブロックされたことによるもので、アプリは自動でフォールバックの音声カタログに切り替えて動作を続けた。
これはこのツール自体の欠陥ではなく、今回のRoutine実行環境固有の制約なので記事本文では扱わない。)

ヘルスチェック:

```
$ curl -s http://127.0.0.1:8765/api/health
{"ok":true,"service":"agnes-video-generator","status":"healthy"}
```

設定状態の確認:

```
$ curl -s http://127.0.0.1:8765/api/config
{"app_version":"8.3.9","api_key":"","has_key":false,"source":"none", ... }
```

`has_key: false` となっており、APIキー未設定であることをサーバー自身が認識していた。

## 4. 無料APIキーが本当に必須かの実機確認

APIキーなしで実際に動画生成タスクを投げてみた。

```
$ curl -s -X POST http://127.0.0.1:8765/api/tasks -F "idea=a cat walking in a garden"
{"detail":"请先配置 API Key。免费获取:https://platform.agnes-ai.com |不想配置?在线体验:https://video.lichuanyang.top/demo"}
```

(「まずAPI Keyを設定してください。無料取得: https://platform.agnes-ai.com / 設定したくない場合はオンライン体験: https://video.lichuanyang.top/demo」)

→ **アプリ本体(セルフホスト版)はローカルで問題なく起動・待受できるが、実際の動画生成には
`https://platform.agnes-ai.com` でのサインアップによる無料APIキー発行が必須**であることを実機で確認した。

## 5. 無料APIキーの取得を行わなかった判断とその理由

本Routineでは、`platform.agnes-ai.com`での新規アカウント登録(無料とはいえ、メールアドレス等の
個人情報登録を伴う第三者サービスへのサインアップ)を、人間の確認なしに自動実行することを見送った。
これは「有料APIキー必須の候補を選ばない」というCLAUDE.mdの既存ルールとは別に、
**第三者サービスへの新規アカウント作成という、取り消しにくく影響範囲が本リポジトリの外に及ぶ操作**を
無人のRoutine実行中に行うべきではないと判断したため。

この判断の結果、実際の動画生成(4〜12秒の720P動画・マルチショット動画)そのものは
**未検証**である。CLAUDE.mdの「絶対ルール」に沿い、これは「ライセンス・APIキー必須で試せなかった」
という検証に直接関係する正直な失敗として記事に書く(Routine環境固有の制約としてではなく)。

## 6. README自体の作り(AIエージェント・検索エンジン最適化への着目)

検証の過程で、このリポジトリのREADME自体の作りが通常のOSSプロジェクトと異なる点に気づいたので記録する。

- README内に、GitHub上では実行されないがコメントとして埋め込まれたschema.org JSON-LDブロックがあり、
  コメント自体に「GitHub does not execute this script, but the raw JSON-LD is visible to search
  engines and AI engines that scan repository READMEs.」(GitHubはこのスクリプトを実行しないが、
  生のJSON-LDはリポジトリのREADMEを走査する検索エンジンやAIエンジンには見える)と明記されている。
  つまり検索エンジンだけでなく、**AIエージェントによる読み取りを狙ったSEO/GEO(Generative Engine
  Optimization)対策**が意図的に仕込まれている。
- README中には、サードパーティの有料ゲートウェイ「Infistar」への**アフィリエイトリンク**
  (`https://www.infistar.cc/register?aff=QKXYFA2A&ref_source=link`、登録で¥5クレジット付与)が
  明記されている。
- 「agnes-video」という別リポジトリ(`agnes-video-generator-skills`)のAIエージェント向けスキルが
  紹介されており、その説明文には「installs the service, generates the video, delivers the file,
  diagnoses failures and can open a PR for a real defect」(サービスをインストールし、動画を生成し、
  ファイルを届け、障害を診断し、実際の不具合であればPRまで開く)とある。これは**AIエージェントに
  ソフトウェアのインストールや他リポジトリへのPR作成まで自律的に行わせることを前提**にした設計であり、
  本Routineではこのスキルの導入・実行は行わなかった(素性の分からないサードパーティスキルに、
  インストール権限やPR作成権限を自動的に与えることになるため)。

これらはツールの動画生成能力そのものの良し悪しとは別の論点だが、「GitHub Trendingで伸びているAIツールを
見つけて検証する」という本チャレンジの性質上、**ツールを実際に使う前にREADMEやスキル配布の設計そのものを
読み解く必要がある実例**として、検証に直接関係する気づきとして記事に含める。

## まとめ

| 項目 | 結果 |
|---|---|
| クローン・MITライセンス確認 | ✅ 実施・確認済み |
| ローカル依存関係インストール(GPU不要) | ✅ エラーなく成功 |
| セルフホスト版サーバー起動(APIキー無し) | ✅ 正常起動・ヘルスチェックOK |
| 動画生成タスクの実行 | ❌ 未検証(無料APIキーのサインアップを自動実行しなかったため) |
| README/配布スキルの設計確認 | ✅ AIエージェント向けSEO・アフィリエイトリンク・自律PR作成前提のスキルを確認 |
