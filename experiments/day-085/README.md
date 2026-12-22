# Day 085 — Leonxlnx/cinetic (Cinetic v3 / Cinetic Studio)

コーディングエージェントに組み込んで使う動画制作スキル「Cinetic Studio」を検証した。

- 出典: https://github.com/Leonxlnx/cinetic
- ライセンス: MIT (`LICENSE`)。同梱の音源カタログのみ別ライセンス(各録音元の利用条件に従う。今回は未使用)。
- 前提条件: Python 3.10+、FFmpeg(libx264・ffprobe)。追加の有料APIキー・GPUは不要。

詳細な実行ログは [`results.md`](./results.md) を参照。

## 再現手順

```bash
# 1. リポジトリを取得
git clone --depth 1 https://github.com/Leonxlnx/cinetic.git
cd cinetic

# 2. Python依存関係(README記載どおり)
python3 -m venv .venv-cinetic
.venv-cinetic/bin/pip install numpy scipy skia-python uharfbuzz opencv-python-headless

# 3. (Ubuntu/Debian系で `libEGL.so.1` が無い場合) システムライブラリを追加
sudo apt-get update && sudo apt-get install -y libegl1

# 4. 同梱サンプルをレンダリング
.venv-cinetic/bin/python examples/jump/ink.py --output out/Jump.mp4       # 5秒, 300フレーム
.venv-cinetic/bin/python examples/loop/cover.py                           # 4秒ループ(cover.py実行ディレクトリにBloom.mp4)

# 5. Studio本体のエフェクト確認ツール
.venv-cinetic/bin/python skills/cinetic-studio/scripts/fx_preview.py --sheet out/FX.png --movie out/FX.mp4
.venv-cinetic/bin/python skills/cinetic-studio/scripts/tempo.py out/FX.mp4 --out out/pace.json --tail 1

# 6. (任意) スキルとして導入する場合
npx skills add Leonxlnx/cinetic --skill cinetic-studio
# → カレントディレクトリに .agents/skills/cinetic-studio/ と skills-lock.json が生成される
```

## 検証スコープ

今回は以下まで確認した。

1. ライセンスと前提条件(APIキー・GPU不要)の確認。
2. 依存パッケージのインストールと、メンテナ提供のサンプル2本(`examples/jump/ink.py`,
   `examples/loop/cover.py`)の実レンダリング。
3. Studio本体のエフェクト確認ツール2本(`fx_preview.py`, `tempo.py`)の実行。
4. `npx skills add` によるスキル導入コマンドの動作確認。
5. 本シリーズ既存の解説動画レンダラー(`tools/video/render.py`)とのコード規模・設計思想の比較。

「ブリーフ(短い指示文)を渡してエージェントに独自の映像を1本演出させる」というCinetic Studio本来の
使い方そのもの(`SKILL.md` が指示する、タイポグラフィ・エフェクト・音楽同期を1から組み立てる工程)は、
本Routineの作業時間内では行っていない。これは環境制約ではなく単純にスコープ外である。
