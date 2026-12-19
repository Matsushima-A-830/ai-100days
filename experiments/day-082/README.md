# Day 082 — digitalsamba/agent-video-toolkit

## 対象

- リポジトリ: https://github.com/digitalsamba/agent-video-toolkit
- クローン日時: 2026-12-19
- クローン時点のHEAD: `1ccebac7b3ba0eac3f5b0c4935bbb9fd2f350396`(2026-12-19 00:29:54 +0000)
- 旧名: claude-code-video-toolkit(v0.31.0でAgent Video Toolkitに改称、Codex/OpenCode/Kiro CLIにも対応)

## ライセンス確認

`LICENSE` をそのまま確認した。

```
MIT License

Copyright (c) 2024 Digital Samba
```

MITライセンス。本検証(`examples/hello-world`のレンダリング)は再配布ではなく自分の実行結果の記録であり、
生成物(`out/video.mp4`)はリポジトリにコミットしない(大容量バイナリのため、再現コマンドのみ記録する)。

## APIキー・前提条件についての方針

today.mdの通り、本チャレンジでは有料APIキー必須の候補を選ばない。agent-video-toolkitの
音声合成(Qwen3-TTS)・画像/動画生成(FLUX.2等)・音楽生成(ACE-Step)はいずれもクラウドGPU
(Modal/RunPod)や外部APIの利用が前提のため、**これらAI生成機能は検証対象外とした。**
検証したのは、READMEが明記する「APIキー・GPU不要で動く」範囲である`examples/hello-world`
(Remotionベースのテンプレートレンダリングのみ)。

## 検証内容

1. `git clone` でリポジトリを取得し、`LICENSE` を確認(上記)。
2. `examples/hello-world` で `npm install` → `npm run render` を実行。
3. 生成された `out/video.mp4` を `ffprobe` で確認(尺・解像度・コーデック・サイズ)。
4. 本リポジトリ自身の動画レンダラー(`tools/video/render.py`)の実装(Pillowによる直接フレーム描画 +
   Piper TTS + ffmpeg、Node/ブラウザ不要)と、agent-video-toolkitの実装(React + Remotion、
   ヘッドレスChromiumでフレームをレンダリングしffmpegでエンコード)を設計面で比較した。

詳細な実行ログ・数値は `results.md` を参照。

## 再現手順

```bash
git clone https://github.com/digitalsamba/agent-video-toolkit.git
cd agent-video-toolkit/examples/hello-world
npm install
npm run render   # => out/video.mp4 (RemotionがヘッドレスChromiumをダウンロードして使う)
ffprobe -v error -show_entries format=duration,size,bit_rate \
  -show_entries stream=codec_name,width,height,r_frame_rate \
  -of default=noprint_wrappers=1 out/video.mp4
npm audit        # 依存関係の脆弱性レポート(任意)
```

- 本検証を実行したRoutine環境には、Node.js 22 / npm 10 / ffmpeg が最初から入っていたため、
  上記コマンドはそのまま実行できた。人間のローカルPC(Node.js 22+が前提、READMEに明記)でも
  同様に再現できるはずである。
- `npm run render` はRemotionがレンダリング用にヘッドレスChromiumを使う。環境に応じて
  Remotionが自動ダウンロードするか、既にインストール済みのブラウザを使うかが変わる
  (`npx remotion render ... --browser-executable=<path>` で既存のブラウザを指定できる)。
