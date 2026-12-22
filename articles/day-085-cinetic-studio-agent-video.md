---
title: "コーディングエージェントに映像演出をさせる「Cinetic Studio」を実際に動かしてみた"
emoji: "🎬"
type: "tech"
topics: ["ai", "video", "python", "oss", "claudecode"]
published: false
---

## 何を検証したか

GitHub Trendingで急伸していた[Leonxlnx/cinetic](https://github.com/Leonxlnx/cinetic)(MITライセンス)を検証した。
これはClaude CodeやCodexのようなコーディングエージェントに組み込んで使う「Cinetic Studio」というスキルで、短いブリーフ(指示文)を渡すとエージェントが台本作成・モーショングラフィックスの作画・音楽への尺合わせ・書き出し確認までを行い、レンダリング済みの動画と編集可能なソースコードの両方を得られるという触れ込みだった。
本チャレンジ自身も毎回`tools/video/render.py`という自作の固定レンダラーで解説動画を作っているため、「固定テンプレート駆動」と「エージェント演出駆動」という2つの設計思想を比較する題材として選んだ。
検証は`experiments/day-085/`で行い、実行ログはすべて[`results.md`](https://github.com/Matsushima-A-830/ai-100days/blob/main/experiments/day-085/results.md)にそのまま残してある。

## ライセンスと前提条件

リポジトリの`LICENSE`はMITで、著作権表示は「Copyright (c) 2026 Leonxlnx」だった。
同梱の音源カタログだけは別ライセンス(各録音の利用条件に従う)とREADMEに明記されており、今回の検証では音源カタログは使っていない。
前提条件はPython 3.10以上とFFmpeg(libx264・ffprobe)のみで、有料APIキーもGPUも不要だった。
これは本チャレンジの「当面は有料APIキー必須の候補を選ばない」という方針にも合っている。

## つまずいた点: READMEの手順だけでは動かなかった

READMEが指示する依存パッケージのインストールはそのまま成功した。

```
$ python3 -m venv .venv-cinetic
$ .venv-cinetic/bin/pip install numpy scipy skia-python uharfbuzz opencv-python-headless
Successfully installed numpy-2.5.5 opencv-python-headless-5.1.0.95 pybind11-3.1.0 scipy-1.18.1 skia-python-144.1 uharfbuzz-0.57.0
```

ところが同梱サンプルを動かそうとすると、`skia`のimportでエラーになった。

```
$ .venv-cinetic/bin/python examples/jump/ink.py --frame 270
ImportError: libEGL.so.1: cannot open shared object file: No such file or directory
```

`skia-python`のwheelが実行時にシステムの`libEGL.so.1`を要求しているが、READMEの`pip install`の行にはこのシステムライブラリへの言及がなかった。
GPUを使う処理ではなくソフトウェアレンダリングで完結するツールのはずなので、ここで止まるのは少し意外だった。
`apt-get install -y libegl1`を実行したところ解消し、以降のすべてのスクリプトが問題なく動いた。
なお`libEGL.so.1`はデスクトップ環境やGUI系ライブラリを入れたマシンには既に存在することも多く、その場合はエラーにならずに動く。
裏を返せば、最小構成のサーバーやコンテナのように余計なライブラリが入っていない環境では、READMEの`pip install`だけでは足りないということである。
筆者の手元でも、`ldd`で`skia-python`のネイティブライブラリを調べると確かに`libEGL.so.1`をリンクしていた。

```
$ apt-get update && apt-get install -y libegl1
Setting up libegl-mesa0:amd64 (25.2.8-0ubuntu0.24.04.5) ...
Setting up libegl1:amd64 (1.7.0-1build1) ...
```

## 実際にレンダリングした動画

まず単体フレームで動作確認し、その後フル尺のレンダリングを行った。

```
$ .venv-cinetic/bin/python examples/jump/ink.py --output out/Jump.mp4
Cobalt  0/300
Cobalt  60/300
Cobalt  120/300
Cobalt  180/300
Cobalt  240/300

real    0m45.981s
```

出力を`ffprobe`で確認すると、1,920×1,080・H.264・60fps・5.000秒・5,440,785バイトの動画になっていた。
フレーム270を`ffmpeg`で抽出して中身を見ると、青とオレンジのインクが弾けた中央に"jump"の文字が合成された、確かにモーショングラフィックスと呼べる絵が出力されていた。

![jumpサンプルのフレーム270。インクの飛沫の中央に"jump"の文字が浮かぶ](../experiments/day-085/jump-frame270.jpg)

レコードとスリーブが入れ替わりながら往復する4秒のループサンプルも実行した。

```
$ .venv-cinetic/bin/python examples/loop/cover.py
Rendering Bloom.mp4 at 60 fps

real    0m21.477s
```

こちらも1,920×1,080・H.264・60fps・4.000秒・4,094,826バイトの動画として正しく出力された。

Studio本体には、作った演出のペースを確認するためのツールも同梱されている。
`fx_preview.py`は8種類のコンポジット効果(coarse / front / split / bands / transfer / rack / stamp / spill)をそれぞれ96フレームずつ、合計768フレームのプレビュー動画とコンタクトシートに書き出す。

```
$ .venv-cinetic/bin/python skills/cinetic-studio/scripts/fx_preview.py --sheet out/FX.png --movie out/FX.mp4
000..095  coarse
096..191  front
192..287  split
288..383  bands
384..479  transfer
480..575  rack
576..671  stamp
672..767  spill

real    0m4.862s
```

生成されたコンタクトシートを確認すると、8種類すべてで異なる合成パターンが実際に描き分けられていた。

![fx_preview.pyが生成した8種類のエフェクトのコンタクトシート](../experiments/day-085/fx-contact-sheet.jpg)

`tempo.py`はそのプレビュー動画を解析し、間延びしている可能性のある区間を自動で指摘するペース診断ツールだった。

```
$ .venv-cinetic/bin/python skills/cinetic-studio/scripts/tempo.py out/FX.mp4 --out out/pace.json --tail 1
FX.mp4  12.80s  last 1s excluded
  median changed area 7.7%  under 1% in 39.7% of comparisons  at least 8% in 50.0%
  inspect   8.8- 10.2s  frames 528-612  mean 6.4%
  inspect   6.4-  7.8s  frames 384-468  mean 5.4%
  compare   5.1-  6.5s  frames 306-390  mean 44.0%
```

実際に動きが少ない冒頭のプレビュー区間が「inspect」として検出されており、単なる飾りではなく実用的な診断になっていることを確認できた。

READMEにはもう一つの導入方法として`npx skills add Leonxlnx/cinetic --skill cinetic-studio`が案内されている。
こちらも実行すると問題なく完了し、カレントディレクトリに`.agents/skills/cinetic-studio/`と`skills-lock.json`が生成された。
検証用の一時ディレクトリで試したため、本リポジトリには含めていない。

## 固定テンプレート駆動 vs エージェント演出駆動

本チャレンジの`tools/video/render.py`は、台本JSON(`posts/video/day-NNN.json`)を1つ渡すと、title → overview → architecture → finding → outroという5シーン固定のフォーマットで動画が出てくる単一のレンダラーだ。
デザイン・声・シーン構成は`render.py`(562行)に固定してあり、日ごとに書くのは台本JSON(例として使っている`day-048.json`は153行)だけで済む。

一方のCinetic Studioは、台本を渡せば決まったフォーマットの動画が出てくる単一のレンダラーではなかった。

```
$ wc -l skills/cinetic-studio/scripts/*.py | tail -1
7002 total
$ wc -l skills/cinetic-studio/SKILL.md skills/cinetic-studio/references/*.md | tail -1
1506 total
```

コンポジット(`fx.py`)・タイポグラフィ(`kinetic.py`・`lettering.py`)・モーション(`motion.py`)・音響同期(`sound.py`・`listen.py`・`rhythm.py`)・編集レビュー(`review.py`・`study.py`・`tempo.py`)など、合計12本・7,002行のPythonモジュールと、1,506行に及ぶ散文の演出ガイド(`SKILL.md`と`references/*.md`)で構成されている。
`SKILL.md`を読むと、「最初の2秒で具体的な変化を見せる」「一行だけ読める場所を作る」「音楽を先に選んでから画を詰める」といった、人間の映像ディレクターが持つような創作判断そのものをエージェントに委ねる前提で書かれていることが分かる。
つまりCinetic Studioで「ブリーフから独自の映像を1本仕上げる」には、エージェント自身がこれらのモジュールとガイドを読み込み、効果・タイポグラフィ・音楽同期を毎回1から組み立てる必要がある。
今回の検証では、この「ブリーフから独自映像を仕上げる」工程そのものまでは手が回らず、メンテナ提供のサンプル2本と確認ツール2本の実行確認にとどめた。

再現性・保守性という観点では、台本JSON1つで完結する本シリーズの`render.py`方式の方が、100日分を一定の品質で回すという目的には向いている。
一方で表現の自由度という観点では、12本のモジュールと1,506行のガイドを備えたCinetic Studioの方が、毎回まったく違う演出を生み出せる余地が大きい。
固定フォーマットの安定運用か、エージェントに演出判断ごと委ねる柔軟性か、というトレードオフが、今回実際にコードを動かして初めて体感として分かった。

## まとめ

- ライセンスはMITで、APIキー・GPUも不要、CPUのみでローカル完結することを確認した。
- READMEの`pip install`手順だけでは`libEGL.so.1`不足で動かず、`libegl1`の追加インストールが必要だった。
- メンテナ提供のサンプル2本(`ink.py`・`cover.py`)と確認ツール2本(`fx_preview.py`・`tempo.py`)は、すべて実際にレンダリングでき、出力を`ffprobe`と目視の両方で確認した。
- Cinetic Studioは台本を流し込むレンダラーではなく、エージェントが演出判断そのものを行う前提の大規模なツールボックス(コード7,002行+ガイド1,506行)だった。

出典: https://github.com/Leonxlnx/cinetic (MIT)
