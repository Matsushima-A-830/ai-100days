# Day 072: CohereLabs/cohere-transcribe-2.0

対象: https://huggingface.co/CohereLabs/cohere-transcribe-2.0 (Apache-2.0)

Cohere Labsが公開した2Bパラメータのオープンウェイト音声認識(ASR)モデルを、GPUの無いCPUのみの
環境で動かし、逐語版(verbatim)/クリーン版(clean)の差、単語レベルタイムスタンプの精度、
短い音声クリップでの言語自動検出の挙動を検証した。結果は`results.md`を参照。

## 再現手順

```bash
cd experiments/day-072
python3 -m venv .venv-asr
.venv-asr/bin/pip install "transformers[torch,audio] @ git+https://github.com/huggingface/transformers" soundfile

# 本検証で使った音声(モデル公式リポジトリに同梱されているFLEURSテスト音声・モデルカード掲載のサンプル)
mkdir -p audio
BASE="https://huggingface.co/CohereLabs/cohere-transcribe-2.0/resolve/main/tests/audio"
curl -sSL -o audio/ja_jp-1744__row_000641.wav "$BASE/ja_jp-1744__row_000641.wav"
curl -sSL -o audio/ja_jp-1961__row_000592.wav "$BASE/ja_jp-1961__row_000592.wav"
curl -sSL -o audio/en_us-1671__row_000110.wav "$BASE/en_us-1671__row_000110.wav"
curl -sSL -o audio/en_us-1852__row_000300.wav "$BASE/en_us-1852__row_000300.wav"
curl -sSL -o audio/bcn_weather.mp3 "https://huggingface.co/datasets/hf-internal-testing/dummy-audio-samples/resolve/main/bcn_weather.mp3"

.venv-asr/bin/python run_asr.py       # Step A〜D(verbatim/clean比較・タイムスタンプ・短尺クリップ・サニティチェック)
.venv-asr/bin/python run_filler.py    # フィラー語入り音声での補足verbatim/clean比較
```

- 初回実行時にHugging Face Hubからモデル重み(約4.3GB)が自動ダウンロードされる。
- `.venv-asr/`はコミットしない(`.gitignore`の`.venv*/`で除外済み)。
- `run_asr.py`は`results_raw.json`、`run_filler.py`は`results_filler.json`に生の実行結果を出力する。
  `results.md`はこれらの実際の値から書いている。

## 検証に使った音声について

`audio/`配下の4本のWAVファイルは、モデル公式リポジトリ(`CohereLabs/cohere-transcribe-2.0`、
Apache-2.0)の`tests/audio/`にテスト用として同梱されているFLEURSベンチマークの読み上げ音声。
`bcn_weather.mp3`はモデルカードのUsage例で使われている天気予報の音声サンプル
(`hf-internal-testing/dummy-audio-samples`、Hugging Face公式のテスト用データセット)。
いずれも自分で用意した録音ではなく、モデル配布元・Hugging Face公式が検証・デモ用として
公開している音声を再利用した。

## ローカル追試(results.md セクション8)

発話開始位置に揃えた短尺クリップでの言語自動検出の比較と、GPU(bfloat16)での推論を `local/run_local_extra.py` で行った。

```bash
.venv-asr/bin/python local/run_local_extra.py --device cpu    # -> local/extra_cpu.json
.venv-asr/bin/python local/run_local_extra.py --device cuda   # -> local/extra_cuda.json(CUDA GPUが必要)
```

- 実行ログ: `local/01-run_asr-cpu.log`・`local/02-run_filler-cpu.log`(READMEの手順の再現)、
  `local/03-extra-cpu.{log,json}`・`local/04-extra-cuda.{log,json}`(追試)。
- 追試スクリプトは `audio/_tmp_aligned.wav` に一時ファイルを書き出す。
