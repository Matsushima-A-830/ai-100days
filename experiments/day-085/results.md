# Day 085 results — Leonxlnx/cinetic (Cinetic v3 / Cinetic Studio)

- 出典: https://github.com/Leonxlnx/cinetic (MITライセンス, v3.0.0)
- 検証日: 2026-12-22(実装Routine, クラウド実行環境)
- 検証対象: コーディングエージェント向け動画制作スキル「Cinetic Studio」(`skills/cinetic-studio`)

## 1. ライセンス確認

```
MIT License
Copyright (c) 2026 Leonxlnx
```

`LICENSE` ファイルをそのまま確認した。README には「Studio sound catalog(同梱の音源カタログ)は別ライセンス
(各録音元の利用条件に従う)」との注記があり、今回の検証では音源カタログを使っていない。

## 2. リポジトリ取得とPython依存関係のインストール

```
$ git clone --depth 1 https://github.com/Leonxlnx/cinetic.git
$ python3 -m venv .venv-cinetic
$ .venv-cinetic/bin/pip install numpy scipy skia-python uharfbuzz opencv-python-headless
...
Successfully installed numpy-2.5.5 opencv-python-headless-5.1.0.95 pybind11-3.1.0 scipy-1.18.1 skia-python-144.1 uharfbuzz-0.57.0
```

READMEが指示する5パッケージはすべてwheelがあり、ダウンロード・インストール自体は数秒で完了した。GPU関連の
パッケージは無く、APIキーも不要。

## 3. 1枚目の失敗 — `skia` importで `libEGL.so.1` が見つからない

```
$ .venv-cinetic/bin/python examples/jump/ink.py --frame 270
Traceback (most recent call last):
  File ".../examples/jump/ink.py", line 7, in <module>
    import skia as sk
ImportError: libEGL.so.1: cannot open shared object file: No such file or directory
```

READMEの `pip install` コマンドには含まれていないシステムライブラリ(`libegl1`)が `skia-python` の
wheel実行時に必要だった。CPU・ソフトウェアレンダリングのみで完結するこのツール自体の検証には直接関係する
失敗(READMEの既定手順のままでは動かなかった)と判断し、そのまま記録する。

```
$ apt-get update && apt-get install -y libegl1
...
Setting up libegl-mesa0:amd64 (25.2.8-0ubuntu0.24.04.5) ...
Setting up libegl1:amd64 (1.7.0-1build1) ...
```

インストール後は以降のすべてのスクリプトが問題なく動いた。GPU自体は使っておらず、Mesaのソフトウェア
EGL実装が存在しさえすればよいようだった。

## 4. 単体フレーム描画(修正後・成功)

```
$ .venv-cinetic/bin/python examples/jump/ink.py --frame 270
$ ls -la Cobalt-270.png
-rw-r--r-- 1 root root 1605276 ... Cobalt-270.png
```

1,920×1,080のPNGが正しく生成された(目視確認済み。青/オレンジのインクが弾けた中央に"jump"の文字)。

## 5. `examples/jump/ink.py` — フル尺レンダリング

```
$ time .venv-cinetic/bin/python examples/jump/ink.py --output out/Jump.mp4
Cobalt  0/300
Cobalt  60/300
Cobalt  120/300
Cobalt  180/300
Cobalt  240/300
out/Jump.mp4

real    0m45.981s

$ ffprobe -show_entries format=duration,size -show_entries stream=width,height,r_frame_rate,codec_name out/Jump.mp4
codec_name=h264
width=1920
height=1080
r_frame_rate=60/1
duration=5.000000
size=5440785
```

300フレーム(5秒@60fps)の実レンダリング+FFmpegエンコードが45.981秒(CPUのみ)で完了した。
`ffmpeg -vf "select=eq(n\,270)"` でフレーム270を抽出し目視確認したところ、インクの飛沫と
"jump" の文字が正しく合成されたフレームだった(記事に掲載)。

## 6. `examples/loop/cover.py` — 4秒ループのレンダリング

```
$ time .venv-cinetic/bin/python cover.py
Rendering Bloom.mp4 at 60 fps
Bloom.mp4

real    0m21.477s

$ ffprobe Bloom.mp4
codec_name=h264, width=1920, height=1080, r_frame_rate=60/1, duration=4.000000, size=4094826
```

レコードとスリーブが入れ替わりながら往復する4秒ループが21.477秒で生成された。

## 7. `fx_preview.py` / `tempo.py` — Studio本体の確認ツール

README が「エフェクトの動きを見る」手順として明示している2コマンドを実行した。

```
$ time .venv-cinetic/bin/python skills/cinetic-studio/scripts/fx_preview.py --sheet out/FX.png --movie out/FX.mp4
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

8種類のコンポジット効果(coarse/front/split/bands/transfer/rack/stamp/spill)それぞれ96フレームずつ、
合計768フレーム(12.8秒@60fps)のプレビュー動画と5×8のコンタクトシートPNGが生成された。
コンタクトシートを目視確認し、効果ごとに模様・合成の違いが実際に描き分けられていることを確認した。

```
$ .venv-cinetic/bin/python skills/cinetic-studio/scripts/tempo.py out/FX.mp4 --out out/pace.json --tail 1
FX.mp4  12.80s  last 1s excluded
  median changed area 7.7%  under 1% in 39.7% of comparisons  at least 8% in 50.0%
  inspect   8.8- 10.2s  frames 528-612  mean 6.4%
  inspect   6.4-  7.8s  frames 384-468  mean 5.4%
  compare   5.1-  6.5s  frames 306-390  mean 44.0%
Inspect the flagged shots muted. A cue to look is not a quality score.
```

`tempo.py` はフレーム間の変化量を解析し、「間延びしている可能性がある区間」を自動で指摘する
ペース診断ツールであることを確認した(実際に動きが少ないプレビュー冒頭区間を正しく検出していた)。

## 8. `npx skills add` によるスキル導入(README記載のもう一つの方法)

```
$ npx --yes skills add Leonxlnx/cinetic --skill cinetic-studio
o  Installed 1 skill
   ./.agents/skills/cinetic-studio
     symlinked: Claude Code
```

このコマンドはカレントディレクトリに `.agents/skills/cinetic-studio/`(スキル本体)と
`skills-lock.json` を作成した。本リポジトリのルートで実行すると管理外ファイルが残るため、
検証後に `rm -rf .agents skills-lock.json` で削除し、本PRには含めていない。インストール自体は
ネットワーク制限等なく成功した。

## 9. 設計規模の比較(本シリーズの `tools/video/render.py` との対比)

```
$ wc -l skills/cinetic-studio/scripts/*.py | tail -1
7002 total   # 12本のPythonモジュール(fx.py / kinetic.py / lettering.py / motion.py /
             # review.py / rhythm.py / sound.py / stage.py / study.py / tempo.py /
             # fx_preview.py / listen.py)

$ wc -l skills/cinetic-studio/SKILL.md skills/cinetic-studio/references/*.md | tail -1
1506 total   # 創作方針・演出ガイドのMarkdown(散文形式の指示)

$ wc -l tools/video/render.py posts/video/day-048.json | tail -1
715 total    # 本シリーズの固定レンダラー(562行)+1日分の台本JSON例(153行)
```

Cinetic Studioは「台本JSONを渡せば決まったフォーマットの動画が出てくる」単一のレンダラーではなく、
12本・合計7,002行のPythonモジュール(コンポジット・タイポグラフィ・音響同期・ペース診断など)と、
1,506行に及ぶ散文の演出ガイド(SKILL.md・references/*.md)からなるツールボックスだった。
実際に「ブリーフ(短い指示文)→独自の映像」を一本仕上げるには、エージェント自身がこれらのモジュールと
ガイドを読み込み、効果・タイポグラフィ・音楽同期を1から組み立てる必要があり、本Routineの作業時間内では
同梱サンプル(`examples/jump/ink.py`・`examples/loop/cover.py`)と確認ツール(`fx_preview.py`・`tempo.py`)
の実行確認までにとどめた。「ブリーフから独自映像を1本仕上げる」工程そのものは未検証であり、これは
Routine環境の制約ではなく単純に本検証のスコープ外(所要時間の都合)である。

## まとめ

- ライセンス: MIT(確認済み)。APIキー・GPU不要、CPUのみでローカル完結(確認済み)。
- READMEの `pip install` 手順だけでは `libEGL.so.1` 不足で動かず、`libegl1` の追加インストールが必要だった
  (ツール起因の既知の不備として記事に記載)。
- 同梱サンプル2本(`ink.py`/`cover.py`)と確認ツール2本(`fx_preview.py`/`tempo.py`)はすべて実際に
  レンダリングでき、出力(H.264, 1920×1080, 60fps)を `ffprobe` と目視の両方で確認した。
- `npx skills add` によるスキル導入も実際に成功した(カレントディレクトリに生成物が残る点に注意)。
- Cinetic Studioは「固定テンプレートに値を流し込む」本シリーズの `render.py` とは対照的に、
  エージェントが演出判断そのものを行う前提の大規模なツールボックス(コード7,002行+ガイド1,506行)
  だった。再現性・保守性では本シリーズの方式が勝るが、表現の自由度ではCinetic Studioが大きく上回る。
