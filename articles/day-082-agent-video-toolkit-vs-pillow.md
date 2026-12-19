---
title: "コーディングエージェントに動画を作らせる2つの流儀 — agent-video-toolkitを動かして自分のPillow製レンダラーと比べた"
emoji: "🎬"
type: "tech"
topics: ["ai", "remotion", "python", "claudecode", "oss"]
published: false
---

## これは何か

本シリーズは毎回、検証したツールの解説動画を自分で作っている。使っているのは
`tools/video/render.py` という、Python + Pillow + ffmpegだけで動く自前の縦型動画レンダラーだ。
同じ「コーディングエージェントに動画を作らせる」というテーマのOSSが海外のGitHub Trendingに
上がっているのを見つけた。[agent-video-toolkit](https://github.com/digitalsamba/agent-video-toolkit)
(旧 claude-code-video-toolkit)である。Claude CodeやCodex、OpenCode、Kiro CLIの中から
`/video` と打つだけで、台本・音声・画像・レンダリングまで一式を作らせる前提で設計されている。

せっかくなので、自分が作ったレンダラーと実際に動かして比べてみた。

- 出典: https://github.com/digitalsamba/agent-video-toolkit
- ライセンス: MIT(`LICENSE`を確認。Copyright (c) 2024 Digital Samba)
- クローン時点のHEAD: `1ccebac7`(2026-12-19)

## 検証スコープ

agent-video-toolkitの本体機能(音声合成・画像生成・音楽生成)はQwen3-TTSやFLUX.2といった
モデルをクラウドGPU(Modal/RunPod)上で動かす前提で、ドキュメント上も「Modalの無料枠(月$30)で
数本は賄える」と案内されている。本チャレンジでは有料APIキー・クラウドGPU契約が必須の検証は
行わない方針のため、**AI生成機能そのものは検証対象外**とした。

検証したのは、READMEが「APIキー・GPU不要でその場でレンダリングできる」と明記している
`examples/hello-world` だけである。これはReact(Remotion)で書かれた最小構成のテンプレートを
ただレンダリングするだけのサンプルで、AI生成の要素は一切含まない。

## 実際に動かした

```bash
git clone https://github.com/digitalsamba/agent-video-toolkit.git
cd agent-video-toolkit/examples/hello-world
npm install
npm run render
```

`npm install` は6秒ほどで完了した(250パッケージ)。

```
added 250 packages, and audited 251 packages in 6s
8 vulnerabilities (2 moderate, 5 high, 1 critical)
```

`npm audit` で内訳を見ると、critical 1件(`cross-spawn`のWindows向けコマンドインジェクション)、
high 2件(`ws`のメモリ枯渇DoS)、moderate含む計8件だった。いずれもagent-video-toolkit自身の
コードではなく、レンダリングエンジンである`@remotion/cli`/`@remotion/renderer`が依存する
推移的依存パッケージ側の既知脆弱性である。Remotionの最新版へのアップデートを待つか
`npm audit fix --force`(破壊的変更あり)で対応する必要があり、既定の`npm install`直後の
状態でこれだけの指摘が出る点は、実際にローカルで組み込む前に一度`npm audit`を確認した方が
良いポイントとして記録しておく。

レンダリング自体は成功した。

```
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
```

`ffprobe`で出力を確認すると、25.000秒・1920x1080・30fps・H.264・約1.1MB(1,152,533バイト)の
MP4が、実時間約30.5秒で出来上がっていた。

## 2つのレンダラーの作り方の違い

同じ「エージェントに動画を作らせる」というゴールに対して、agent-video-toolkitと本シリーズの
`tools/video/render.py`はアプローチがかなり違う。

**agent-video-toolkit**はReact + Remotionで、画面に映るものを全部コンポーネントとして書く。
`hello-world`の中身を読むと、`<Series>`と`<Sequence>`でシーン(タイトル→概要→デモ→サマリー→
クレジット)を並べ、`sprintConfig`というTypeScriptの設定オブジェクトでテキストや尺、動画パスを
差し替える構造になっている。レンダリング時は**ヘッドレスブラウザ(Chromium)が1フレームずつ
DOMを描画してスクリーンショットし**、それをffmpegがエンコードする。Webで培った表現力(CSS
アニメーション、spring物理演算など)をそのまま動画に持ち込める代わりに、Node.jsとヘッドレス
ブラウザという比較的重いランタイムが要る。

**本シリーズのrender.py**はPythonとPillowだけで、1フレームずつPNGを直接ラスタ描画する。
ブラウザもNode.jsも要らず、必要なのはPython・Pillow・ffmpeg・ナレーション用のPiper音声モデル
(`en_US-ljspeech-high`、学習データはパブリックドメインのLJ Speech)だけだ。その代わり
シーン構成は5つ(title/overview/architecture/finding/outro)に固定されていて、日ごとに書くのは
JSON(`posts/video/day-NNN.json`)だけになっている。表現の幅より、依存関係の少なさと
「JSONを書けば誰でも同じフォーマットの動画が作れる」再現性を優先した設計だと言える。

どちらが優れているという話ではなく、「テンプレートの幅を広げたいならWeb技術、依存関係を
減らして定型フォーマットを安定して量産したいなら直接描画」という、目的に応じたトレードオフが
はっきり出ていたのが面白かった。本シリーズが後者を選んでいる理由(クラウドのRoutine環境でも
軽く動かしたい)が、agent-video-toolkitを実際に動かしてみて改めて腑に落ちた。

## まとめ

- agent-video-toolkit(MITライセンス)の`examples/hello-world`を実際にレンダリングし、
  25秒・1920x1080・H.264・約1.1MBのMP4が約30.5秒で生成されることを確認した。
- `npm install`直後の既定状態で`npm audit`を実行すると、Remotion側の推移的依存に
  critical 1件を含む8件の脆弱性が検出された(agent-video-toolkit自体のコードではない)。
- AI生成機能(音声合成・画像/音楽生成)はクラウドGPU・有料APIが前提のため、本チャレンジの
  方針に従い検証対象外とした。
- Remotion(React+ヘッドレスブラウザ)とPillow直接描画という、同じ目的への2つの実装方針を
  比較できた。

出典: https://github.com/digitalsamba/agent-video-toolkit (MIT License)
