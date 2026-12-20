#!/usr/bin/env bash
# Day 083 — FlashML-org/FreeToken local verification (reproduction script).
#
# What it does: installs FreeToken (the `ft` CLI), serves a frontier MoE model
# (openai/gpt-oss-20b, MXFP4) on a single consumer GPU, confirms it answers,
# and measures prefill/decode speed with `ft bench serve`.
#
# Hardware this was run on: Ryzen 7 7700, 32 GB RAM, RTX 5060 Ti (16 GB,
# Blackwell sm_120), driver 610.57.01 (CUDA UMD 13.3), Ubuntu 24.04 on WSL2.
# Requirements per docs/install.md: Linux x86_64, NVIDIA GPU, driver r580+.
#
# Not run here: the 290B-class models FreeToken headlines (DeepSeek-V4,
# GLM-5.2, ...). Their weights do not fit this box's 32 GB of host RAM, so the
# offload mechanism was verified at the largest scale the hardware allows.
set -euo pipefail

WORK="${WORK:-$HOME/day083-work}"
MODEL_DIR="$WORK/models/gpt-oss-20b"

mkdir -p "$WORK" && cd "$WORK"

# 1. venv (Python 3.12; the nightly/runtime wheels target CPython 3.12).
uv venv --python 3.12 .venv-ft
.venv-ft/bin/python -m ensurepip --upgrade

# 2. Pre-stage the one flaky wheel. flashinfer-cubin is a ~1.5 GB GitHub-release
#    asset; a mid-transfer drop leaves a corrupt file, so fetch it with a fresh
#    curl that retries until the zip is valid, rather than a resuming download.
mkdir -p wheelhouse && cd wheelhouse
URL=https://github.com/flashinfer-ai/flashinfer/releases/download/v0.6.18.post1/flashinfer_cubin-0.6.18.post1-py3-none-any.whl
until curl -L --fail -o flashinfer_cubin.whl "$URL" && \
      "$WORK/.venv-ft/bin/python" -c "import zipfile,sys; sys.exit(0 if zipfile.is_zipfile('flashinfer_cubin.whl') else 1)"; do
  echo "cubin download incomplete, retrying"; sleep 3
done
cd "$WORK"

# 3. Install. NOTE: use pip, not `uv pip`: freetoken pins apache-tvm-ffi==0.1.13.post3,
#    which is YANKED on PyPI; uv refuses it, pip installs an exact-pinned yank.
.venv-ft/bin/python -m pip install --retries 10 --timeout 180 \
  wheelhouse/flashinfer_cubin.whl \
  "freetoken[accel]" \
  "flashinfer-python==0.6.18.post1" "flashinfer-jit-cache==0.6.18.post1" \
  --extra-index-url https://download.pytorch.org/whl/cu130 \
  --extra-index-url https://flashinfer.ai/whl \
  --extra-index-url https://flashinfer.ai/whl/cu130
.venv-ft/bin/ft --version

# 4. Model: only the root MXFP4 safetensors + configs are needed (skip original/, metal/).
hf download openai/gpt-oss-20b --local-dir "$MODEL_DIR" \
  --include "*.safetensors" "*.json" "*.jinja" "*.txt" "tokenizer*"

# 5. Serve. The FLASHINFER_CUDA_ARCH_LIST=12.0a is REQUIRED on Blackwell (RTX 50
#    series, sm_120): without it flashinfer's RoPE JIT arch check wrongly raises
#    "FlashInfer requires GPUs with sm75 or higher" and the engine crashes.
#    FreeToken's install.sh and docs do not set it.
FLASHINFER_CUDA_ARCH_LIST="12.0a" .venv-ft/bin/ft serve --model "$MODEL_DIR" \
  --enable-cache-report --enable-timings-report &
# wait for "API server is ready to serve on 127.0.0.1:1919" in the log before step 6/7.

# 6. Confirm it answers.
curl -s http://127.0.0.1:1919/v1/chat/completions -H 'Content-Type: application/json' -d '{
  "model":"gpt-oss-20b",
  "messages":[{"role":"user","content":"In one sentence, what is a Mixture-of-Experts model?"}],
  "max_tokens":200,"temperature":0.0}'

# 7. Measure. gsm8k = real prompts (representative for an offload MoE; the engine
#    warns that `random` is not, because its expert routing differs from real text).
FLASHINFER_CUDA_ARCH_LIST="12.0a" .venv-ft/bin/ft bench serve \
  --workload gsm8k --backend openai-chat --bs 1 --num-prompts 5 --output-len 512 \
  --save local-runs/bench_gsm8k_bs1.json
FLASHINFER_CUDA_ARCH_LIST="12.0a" .venv-ft/bin/ft bench serve \
  --workload gsm8k --backend openai-chat --bs 4 --num-prompts 12 --output-len 512 \
  --save local-runs/bench_gsm8k_bs4.json
