# Day 083 — FlashML-org/FreeToken

消費者向けGPUでフロンティア級のMoEモデルを動かすエッジネイティブ推論エンジン
[FlashML-org/FreeToken](https://github.com/FlashML-org/FreeToken)(Apache-2.0)を、
手元のゲーミングPC(RTX 5060 Ti 16GB)で実際に動かして検証した。

## 対象

- リポジトリ: https://github.com/FlashML-org/FreeToken
- ライセンス: Apache License 2.0(`LICENSE`で確認)
- クローン時点のHEAD: `74060703679d958bd426499e2527accf44992043`
- 論文: https://arxiv.org/abs/2608.16157

## 検証スコープ

- FreeTokenの看板は「290B+のフロンティアMoEをゲーミングPCで動かす」だが、290B級は4bit量子化でも
  重みが100GB超で、本機のホストRAM 30.89 GiBに載らない。そこで**手元で動かせる最大規模**である
  `openai/gpt-oss-20b`(MXFP4、総約21B/アクティブ約3.6BのMoE、docs/models.mdのknown-good)で、
  FreeTokenのoffload機構(エキスパートをホストRAMに置きGPUにLRUキャッシュ)を検証した。
- 検証したこと: インストール、`ft serve` による起動、OpenAI互換API経由の応答、
  `ft bench serve`(gsm8k/random)によるprefill/decode速度の実測、VRAM/RAM使用量の観察。
- 有料APIキー・クラウドGPUは一切使っていない(ローカルのGPU・無料の公開重みのみ)。

## 実行環境

Ryzen 7 7700 / RAM 30.89 GiB / RTX 5060 Ti 16 GiB(Blackwell sm_120) /
driver 610.57.01(CUDA UMD 13.3) / Ubuntu 24.04 on WSL2。
docs/install.mdの要件は「Linux x86_64・NVIDIA GPU・driver r580+(CUDA 13)・Python>=3.10」。

## 再現手順

`verify_freetoken.sh` 参照(そのまま順に実行できる形で記録)。要点だけ抜くと:

```bash
uv venv --python 3.12 .venv-ft && .venv-ft/bin/python -m ensurepip --upgrade
# flashinfer-cubin(1.5GB)はzip検証が通るまでcurlで取り直す(verify_freetoken.sh参照)
.venv-ft/bin/python -m pip install wheelhouse/flashinfer_cubin.whl "freetoken[accel]" \
  "flashinfer-python==0.6.18.post1" "flashinfer-jit-cache==0.6.18.post1" \
  --extra-index-url https://download.pytorch.org/whl/cu130 \
  --extra-index-url https://flashinfer.ai/whl --extra-index-url https://flashinfer.ai/whl/cu130
hf download openai/gpt-oss-20b --local-dir models/gpt-oss-20b --include "*.safetensors" "*.json" "*.jinja" "tokenizer*"
# Blackwell(RTX 50系)では FLASHINFER_CUDA_ARCH_LIST="12.0a" が必須
FLASHINFER_CUDA_ARCH_LIST="12.0a" .venv-ft/bin/ft serve --model models/gpt-oss-20b \
  --enable-cache-report --enable-timings-report
FLASHINFER_CUDA_ARCH_LIST="12.0a" .venv-ft/bin/ft bench serve --workload gsm8k \
  --backend openai-chat --bs 1 --num-prompts 5 --output-len 512 --save local-runs/bench_gsm8k_bs1.json
```

ハマりどころ(uvのyank依存・flashinfer-cubinのDL・Blackwellのarch検出)は `results.md` に詳述。

## ファイル

- `verify_freetoken.sh` — 再現スクリプト。
- `results.md` — 実行ログ・実測値・ハマりどころ。
- `local-runs/serve_startup.log` — `ft serve` 起動ログ(ANSI除去、警告行を間引き)。
- `local-runs/rope_arch_crash.log` — 環境変数未設定時のクラッシュ抜粋。
- `local-runs/bench_gsm8k_bs1.json` / `bench_gsm8k_bs4.json` / `bench_random_bs1.json` — `ft bench serve` の生JSON。
