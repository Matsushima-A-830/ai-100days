# Day 067: autoclip ゼロAPIキーモードの再現手順

対象: https://github.com/zhouxiaoka/autoclip (MIT)

詳しい経緯・結果は [results.md](results.md) を参照。ここでは手元で再現するための
コマンドだけをまとめる。

## 前提

- Python 3.10+ (検証時は 3.11.18)
- ffmpeg (検証時は 6.1.1)
- `fonts-noto-cjk`(autoclipの描画処理が、英語のみのテキストでもこのフォントの
  存在チェックを行うため必要。無いと `缺少中文字体` エラーで render が失敗する)

```bash
# Debian/Ubuntu系の場合
sudo apt-get update && sudo apt-get install -y fonts-noto-cjk espeak-ng
```

## 1. インストール

```bash
cd experiments/day-067
python3 -m venv .venv
.venv/bin/pip install autoclip-mcp
.venv/bin/autoclip --version   # autoclip 1.6.5 を確認
.venv/bin/autoclip doctor --json
```

## 2. 検証素材(自作)を作る

```bash
cd material
python3 build_material.py   # script.txt を espeak-ng で読み上げ、talk.srt を生成

DUR=$(python3 - <<'PY'
import re
blocks = open("talk.srt").read().strip().split("\n\n")
last = blocks[-1].splitlines()[1].split(" --> ")[1]
h,m,rest = last.split(":"); s,ms = rest.split(",")
print(int(h)*3600+int(m)*60+int(s)+int(ms)/1000 + 0.5)
PY
)

ffmpeg -y -f lavfi -i "color=c=0x1e293b:s=1280x720:d=${DUR}:r=30" -i narration.wav \
  -vf "drawtext=fontfile=/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf:text='TEST':fontcolor=white:fontsize=54:x=(w-text_w)/2:y=(h-text_h)/2" \
  -c:v libx264 -pix_fmt yuv420p -c:a aac -shortest talk.mp4
```

(検証時は7セグメント分の個別`drawtext`を時間指定で連結したが、本質はここまでで
「音声付きの67秒ダミー動画 + それに正確に一致するSRT」が作れれば十分。)

## 3. ゼロAPIキーで ingest → (エージェントが計画) → render

```bash
cd ..  # experiments/day-067
AUTOCLIP_DATA_DIR=$(pwd)/data .venv/bin/autoclip ingest material/talk.mp4 \
  --srt material/talk.srt --name day067-test --no-transcribe
# → project_id と transcript_preview (cue_count, start/end/text) が返る

# transcript_preview を読んで material/plan.json のようなクリップ計画(start/end/
# title/hook/cover_title/caption/tags)を自分で書く。スキーマは
# backend/services/zero_key_pipeline.py の ExternalRenderPlan/ExternalClipSpec を参照。

AUTOCLIP_DATA_DIR=$(pwd)/data .venv/bin/autoclip render <project_id> \
  --plan material/plan.json
# → data/projects/<project_id>/output/studio/ 以下に mp4 / cover.jpg /
#   publish-kits/*.zip が生成される
```

## 4. Ollamaローカルモデルでのハイライト自動判定(ローカルPCで検証済み)

`autoclip run` のモデル指定フラグは `--provider` / `--model`(`--llm-provider` /
`--llm-model` は存在せず `unrecognized arguments` で止まる)。結果は results.md の
「ローカル検証」節を参照。

```bash
# 事前に: ollama pull qwen2.5:7b-instruct (14Bなら qwen2.5:14b-instruct)
AUTOCLIP_DATA_DIR=$(pwd)/data .venv/bin/autoclip run material/talk.mp4 \
  --srt material/talk.srt --name day067-ollama7b \
  --provider ollama --model qwen2.5:7b-instruct --no-db --json
```

この場合はローカルLLMがハイライト区間・スコア・タイトルを判定する。出力は元動画の
解像度(1280x720)のまま切り出したクリップと「合集」で、zero-keyモードの `render`
のような縦型・カバー画像・publish-kitは作られない。タイトルは英語素材でも中国語で
生成された。
