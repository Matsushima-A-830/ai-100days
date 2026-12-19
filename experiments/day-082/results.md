# Day 082 results — digitalsamba/agent-video-toolkit

## 1. ライセンス確認

```
MIT License
Copyright (c) 2024 Digital Samba
```

`LICENSE` ファイルをそのまま確認した。再配布条件はコピーライト表示の保持のみ。

## 2. `npm install`(examples/hello-world)

```
$ cd examples/hello-world && npm install
added 250 packages, and audited 251 packages in 6s
48 packages are looking for funding
8 vulnerabilities (2 moderate, 5 high, 1 critical)
```

`npm audit` で内訳を確認した。

```
$ npm audit
cross-spawn  7.0.0 - 7.1.0
Severity: critical
cross-spawn: Command injection on Windows when spawning batch files
  - https://github.com/advisories/GHSA-ghv9-86vm-4v8m
  (ほか2件のWindows向けコマンド/引数インジェクション advisory)
fix available via `npm audit fix`

semver  7.0.0 - 7.8.5
Severity: moderate
node-semver has Regular Expression Denial of Service (ReDoS) in range parsing
  - https://github.com/advisories/GHSA-rfgr-cjwv-66j6
fix available via `npm audit fix --force` (breaking change: @remotion/cli@2.6.8 への降格)

ws  8.0.0 - 8.22.2
Severity: high
ws: Memory exhaustion DoS via unbounded automatic pong responses
  - https://github.com/advisories/GHSA-37g9-w4hg-h9qr
fix available via `npm audit fix --force` (breaking change)

8 vulnerabilities (2 moderate, 5 high, 1 critical)
```

いずれもagent-video-toolkit自体のコードではなく、`@remotion/cli`/`@remotion/renderer`/`@remotion/studio`
が依存する推移的依存関係(`cross-spawn`・`semver`・`ws`)側の既知脆弱性。`npm install` 直後の
既定状態で `npm audit` を実行すると検出される、という事実をそのまま記録する。

## 3. `npm run render` — 1回目(既定設定のまま)

```
$ npm run render
> npx remotion render src/index.ts SprintReview out/video.mp4

Downloading from: https://remotion.media/chromium-headless-shell-linux-x64-158.0.8127.2.zip?clear
Error: Could not download Chrome Headless Shell from https://remotion.media/...: getaddrinfo ENOTFOUND remotion.media
If your network restricts outgoing traffic, allow the download hosts.
```

このRoutineのクラウド実行環境のネットワークポリシーで `remotion.media` への到達がブロックされ、
Remotionの既定動作(初回にヘッドレスChromiumを自動ダウンロード)が失敗した。CLAUDE.mdの方針上、
これは「Routine環境固有の制約」(ブラウザ/自動ダウンロードがネットワーク制限でブロックされる)に
該当するため、記事・X投稿案・note・シェアカード・解説動画には書かない。

## 4. `npm run render` — 2回目(既存のヘッドレスブラウザを指定)

このRoutine環境には別用途で使うヘッドレスChromiumが `/opt/pw-browsers/` 以下に既にインストール
済みだったため、Remotionの `--browser-executable` オプションでそれを指定して再実行した
(ネットワーク設定の変更は行っていない)。

```
$ npx remotion render src/index.ts SprintReview out/video.mp4 \
    --browser-executable=/opt/pw-browsers/chromium_headless_shell-1243/chrome-headless-shell-linux64/chrome-headless-shell

Composition          SprintReview
Codec                h264
Output               out/video.mp4
Concurrency          2x
Rendered 0/750
...
Rendered 749/750, time remaining: 0s
Encoded 750/750
+                    out/video.mp4 1.2 MB

real    0m30.488s
user    0m18.724s
sys     0m1.365s
```

成功。`ffprobe` で出力を確認した。

```
$ ffprobe -v error -show_entries format=duration,size,bit_rate \
    -show_entries stream=codec_name,width,height,r_frame_rate \
    -of default=noprint_wrappers=1 out/video.mp4
codec_name=h264
width=1920
height=1080
r_frame_rate=30/1
duration=25.000000
size=1152533
bit_rate=368810
```

- 25.000秒、1920x1080、30fps、H.264、1,152,533バイト(約1.1MB)。
- 750フレーム(25秒×30fps)の描画+エンコードにかかった実時間は約30.5秒(このRoutine環境のCPU・
  concurrency 2xの条件下)。
- `out/video.mp4` 自体は容量の都合でリポジトリにはコミットしない。再現コマンドは
  `README.md`・PR説明文に記載する。

## 5. アーキテクチャ比較(agent-video-toolkit vs 本リポジトリの`tools/video/render.py`)

| | agent-video-toolkit(`examples/hello-world`) | 本リポジトリ(`tools/video/render.py`) |
|---|---|---|
| 描画方式 | React + Remotion。`<Series>`/`<Sequence>` でシーンを並べ、**ヘッドレスChromiumが1フレームずつDOMを描画**してスクリーンショットし、ffmpegでエンコード | Python + Pillow。1フレームずつ**直接PNGをラスタ描画**し、ffmpegで静止画シーケンス+音声をエンコード |
| シーン構成の自由度 | `src/`以下のTSXコンポーネントを書けば任意。`sprintConfig`(TypeScriptオブジェクト)でテキスト・尺・デモ動画パス等を差し替え可能 | `render.py`に5シーン(title/overview/architecture/finding/outro)の型を固定。日ごとに書くのはJSON(`day-NNN.json`)のみで、デザイン自体は変更不可 |
| 必要なランタイム | Node.js 22+、npm、(今回のようにブラウザが別途必要。Remotionが自動DL、または`--browser-executable`で既存ブラウザを指定) | Python 3、Pillow、ffmpeg、Piperの音声モデル(初回自動DL)。ブラウザ・Node不要 |
| 音声合成 | 本体はカバーしない(別ツール`voiceover.py`でQwen3-TTS等。クラウドGPU/有料API前提) | Piperのローカル無料モデル(`en_US-ljspeech-high`、LJ Speechはパブリックドメイン)。APIキー不要 |
| 依存関係の規模 | `npm install`で250パッケージ(今回の検証時点でnpm audit上8件の既知脆弱性、critical 1件を含む。いずれも`@remotion/*`の推移的依存) | 標準的なPythonパッケージ数個(Pillow等)+ffmpeg |
| 対象範囲 | テンプレート多数(スプリントレビュー・製品デモ・チュートリアル・3D〈Blender〉等)、YouTube公開まで一気通貫 | SNS解説動画1種類(縦型60秒)に特化 |

「コーディングエージェントに動画を作らせる」という同じ目的に対し、agent-video-toolkitは
Web技術(React/Remotion)をフル活用して表現力・テンプレートの幅を取り、本リポジトリは
Python+Pillowの直接描画で依存関係を絞り込みシンプルさを取っている、という対照的なアプローチ
だと分かった。
