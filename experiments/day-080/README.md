# Day 080: llmfit (AlexsJones/llmfit) の推定tok/sは実測とどれだけ合うか

対象: https://github.com/AlexsJones/llmfit (MIT License)
出典: today.md記載の通り、GitHub Trending (Rust) 2026-12-16時点で約41,300 star。

## ライセンス確認

`LICENSE-llmfit.txt` にリポジトリの `LICENSE` ファイルをそのまま保存した。
MIT License (Copyright (c) 2026 Alex Jones)。

## 検証環境(Routineのクラウド実行環境)

```
$ uvx llmfit system
CPU: Intel(R) Xeon(R) Processor @ 2.30GHz (4 cores)
Total RAM: 15.71 GB
Available RAM: 15.35 GB
RAM Bandwidth: ~118-160 GB/s (measured,実行ごとに変動)
Backend: CPU (x86)
GPU: Not detected
```

GPUなし・4コアCPUの環境。llmfitはこの環境をCPU-onlyとして正しく検出した。

## 再現手順

```sh
# llmfit本体(APIキー不要、追加ネットワーク通信はモデルDL時のみ)
uvx llmfit recommend > recommend.json
uvx llmfit fit > fit.table.log          # 互換モデル一覧(15000件超)
uvx llmfit info "Qwen/Qwen2.5-1.5B-Instruct" --json > info_1.5b.json
uvx llmfit info "Qwen/Qwen2.5-3B-Instruct" --json  # 同様

# llmfitの推奨量子化形式(モデルのデフォルト量子化)でGGUFをダウンロード
uvx llmfit download "Qwen/Qwen2.5-1.5B-Instruct-GGUF" --quant Q4_K_M
uvx llmfit download "Qwen/Qwen2.5-1.5B-Instruct-GGUF" --quant Q8_0
uvx llmfit download "Qwen/Qwen2.5-3B-Instruct-GGUF" --quant Q4_K_M
# -> ~/.cache/llmfit/models/ に保存される

# 実測用にllama-cpp-python(CPUビルド)を専用venvに導入
python3 -m venv .venv-llamacpp
CMAKE_ARGS="-DGGML_NATIVE=OFF" .venv-llamacpp/bin/pip install llama-cpp-python

# bench.py: プロンプト162トークン・生成128トークンを固定して実測tok/sとピークRSSを測る
.venv-llamacpp/bin/python bench.py ~/.cache/llmfit/models/qwen2.5-1.5b-instruct-q4_k_m.gguf
.venv-llamacpp/bin/python bench.py ~/.cache/llmfit/models/qwen2.5-1.5b-instruct-q8_0.gguf
.venv-llamacpp/bin/python bench.py ~/.cache/llmfit/models/qwen2.5-3b-instruct-q4_k_m.gguf
```

`.venv-llamacpp/` とダウンロードした `.gguf` ファイル(1〜2GB)はリポジトリにはコミットしていない
(再現する場合は上記コマンドで再取得できる)。

## 何を測ったか

llmfitの `recommend`/`info` が出す `estimated_tps`(推定tok/s、信頼度ラベルは常に
`estimated`、推定方式は `cpu_constant`)と `memory_required_gb` が、実際にCPUだけで
同じGGUFファイルを動かした実測値とどれだけ一致するかを、モデルサイズを変えた
2点(1.5B・3B、どちらもモデル既定の量子化Q4_K_M)で比較した。
llmfit自身が「このハードウェアに最適」と提示したQ8_0量子化(1.5Bのみ)も参考として実測した
(llmfitの`info`はQ8_0単体の推定tok/s・推定メモリ値は表示しないため、この1点は実測値のみで
推定値との比較対象はない)。

詳細な数値・コマンド・生出力は `results.md` を参照。

## ローカル検証(2026-12-17 実施済み)

Ryzen 7 7700(8コア16スレッド)・RTX 5060 Ti のローカルPC(Ubuntu 24.04 / WSL2)で再現し、GPUでの比較を追加した。
結果は`results.md`の7.、ログは`local-runs/`。

- llmfitのCPU推定(`cpu_constant`)はコア数でしか変わらず(1〜4コアで9.5、8コア以上で10.4 tok/s、1.5B)、RAM帯域を使っていない。
- CPU実測(4スレッド)は推定の約4倍(1.5B 38.09〜41.20 tok/s、3B 19.01〜21.69 tok/s)。
- GPU推定(`gpu_bandwidth_roofline`)は実測に近い(Ollama実測/推定 = 1.5B 1.04倍、3B 1.18倍)。
- メモリはGiBで比べ直すと、推定が実測より1.5Bで約44%、3Bで約28%多い。

```sh
# CPU-onlyとして推定させる(WSL2の場合。nvidia-smiをPATHから外す)
export PATH="$(echo "$PATH" | tr ':' '\n' | grep -v wsl | paste -sd:)"
uvx llmfit --cpu-cores 4 info "Qwen/Qwen2.5-1.5B-Instruct" --json

# スレッド数を変えてCPU実測(既定は4)
NT=8 .venv-llamacpp/bin/python bench.py ~/.cache/llmfit/models/qwen2.5-1.5b-instruct-q4_k_m.gguf

# GPU実測(Ollama、bench.pyと同じプロンプト・生成128トークン、5回)
python3 ollama_bench.py qwen2.5:1.5b-instruct 5
python3 ollama_bench.py qwen2.5:3b-instruct 5
```
