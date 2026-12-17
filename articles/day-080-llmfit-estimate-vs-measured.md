---
title: "llmfitの推定tok/sを実測と比べた——CPUでは実測の4分の1以下、GPUではほぼ一致"
emoji: "🧮"
type: "tech"
topics: ["ai", "llm", "rust", "llamacpp", "quantization"]
published: false
---

## 今日のネタ: AlexsJones/llmfit

[AlexsJones/llmfit](https://github.com/AlexsJones/llmfit)はCPU・RAM・GPU(NVIDIA CUDA・Apple Silicon・AMD ROCm・Intel OneAPI)を検出し、GGUF/AWQ/GPTQ/EXL2などの量子化形式ごとにメモリ使用量とtokens/secを推定して、自分のマシンに合うオープンLLMをランキングしてくれるRust製のCLI/TUIツールである。
2026-12-16時点でGitHub TrendingのRust部門に入り、約41,300star(当日+204star)という勢いだった。
ライセンスはリポジトリ直下の`LICENSE`で確認した通りMIT。

筆者はこのツールの「推定tok/s」「推定メモリ使用量」という数字を鵜呑みにせず、実際に同じモデル・同じ量子化形式を動かして、推定値とどれだけ一致するかを確かめることにした。
有料APIキーは一切使っていない。

## 検証環境

性格の違う2台で試した。

| | 環境A | 環境B(筆者のPC) |
| --- | --- | --- |
| CPU | Intel Xeon @ 2.30GHz(4コア) | AMD Ryzen 7 7700(8コア16スレッド) |
| RAM | 15.71GB | 30.89GB |
| GPU | なし | NVIDIA GeForce RTX 5060 Ti(16GB) |
| OS | Ubuntu 24.04 | Ubuntu 24.04(WSL2) |

llmfitは1.1.26を`uvx llmfit`で実行した。
APIキーなし・追加のインストール作業なしに動く。
`llmfit system`は、どちらの環境も正しく検出した。

```bash
$ uvx llmfit system   # 環境A
CPU: Intel(R) Xeon(R) Processor @ 2.30GHz (4 cores)
Total RAM: 15.71 GB
RAM Bandwidth: ~118 GB/s (measured)
Backend: CPU (x86)
GPU: Not detected

$ uvx llmfit system   # 環境B
CPU: AMD Ryzen 7 7700 8-Core Processor (16 cores)
Total RAM: 30.89 GB
RAM Bandwidth: ~53 GB/s (measured)
Backend: CUDA
GPU: NVIDIA GeForce RTX 5060 Ti (15.93 GB VRAM, 14.59 GB free, CUDA)
```

環境Aで`uvx llmfit fit`を叩くと、15,287件の互換モデルがヒットした。
ただしスコア上位はほぼ個人・コミュニティによるDeepSeek-R1/Qwen系の派生ファインチューン(`divagr1925/...`、`saidutta69/...`など)で埋め尽くされており、Qwenなど著名な公式モデルは順位の上では埋もれていた。
「自分のマシンに合う有名モデルを一発で見つける」という使い方には、素のランキングはあまり向いていないという発見だった。

## CPU: 実測は推定の2.5〜4.4倍速かった

Qwen2.5-1.5B-InstructとQwen2.5-3B-Instruct(どちらもモデル既定のQ4_K_M)を対象に、`llmfit info`の推定値と、同じGGUFファイルをCPUだけで動かした実測値を比べた。
推論には`llama-cpp-python` 0.3.38(CPUビルド)を使い、プロンプト162トークン・生成128トークン・4スレッドに固定した。
GGUFは`llmfit download`で取得した。

llmfitの推定(`llmfit info "Qwen/Qwen2.5-1.5B-Instruct" --json`より抜粋、環境A):

```json
"quantization": "Q4_K_M",
"memory_required_gb": 2.58,
"estimated_tps": 9.5,
"estimate_confidence": "estimated",
"estimate_basis": {"method": "cpu_constant", "ddr_bandwidth_gbps": null}
```

実測(環境A、1.5B):

```
$ .venv-llamacpp/bin/python bench.py qwen2.5-1.5b-instruct-q4_k_m.gguf
llama_perf_context_print:        eval time =  5319.23 ms /   127 runs   (   23.88 tokens per second)
peak RSS (ru_maxrss, KB on Linux) = 1880668
```

環境Bでは、GPUを見えなくしてCPU-onlyとして検出させ、`--cpu-cores 4`を付けて推定を出した。
推定値は環境Aと1.5Bが9.5 tok/s、3Bが4.9 tok/sで完全に同じだった。

| モデル | llmfit推定 | 環境A 実測 | 環境B 実測(5回) |
| --- | --- | --- | --- |
| 1.5B Q4_K_M | 9.5 tok/s | 23.88 tok/s(2.51倍) | 38.09〜41.20 tok/s(4.0〜4.3倍) |
| 3B Q4_K_M | 4.9 tok/s | 13.46 tok/s(2.75倍) | 19.01〜21.69 tok/s(3.9〜4.4倍) |

どちらの環境でも実測の方がはるかに速かったが、ズレの大きさは環境Aで約2.5倍、環境Bで約4倍と違った。
推定は同じなのに実測だけが変わっているので、推定がハードウェアの性能を反映していないことになる。

参考までに、llmfitが「このハードウェアに最適」と提示したQ8_0量子化(1.5B)も環境Aで実測した。
実測速度は15.71 tok/sで、Q4_K_M(23.88 tok/s)より素直に遅い(ファイルサイズはQ4_K_M 1.0GB→Q8_0 1.8GB)。

## CPU推定はコア数でしか変わらない

ズレの原因を探るため、環境Bで`--cpu-cores`だけを変えて1.5Bの推定値を出した。

```bash
$ for c in 1 2 4 8 16 32 64; do echo -n "cores=$c "; uvx llmfit --cpu-cores $c info "Qwen/Qwen2.5-1.5B-Instruct" --json | python3 -c "import json,sys; print(json.load(sys.stdin)['models'][0]['estimated_tps'])"; done
cores=1 9.5
cores=2 9.5
cores=4 9.5
cores=8 10.4
cores=16 10.4
cores=32 10.4
cores=64 10.4
```

1コアでも64コアでも9.5か10.4にしかならない。
CPU-onlyの推定方式は名前の通り`cpu_constant`で、`ddr_bandwidth_gbps`は`null`だった。
`llmfit system`はRAM帯域を測って表示している(環境Aで約118GB/s、環境Bで約53GB/s)のに、CPUの速度推定にはその値を使っていない。
CPUでの推定tok/sは「そのマシンでの見積もり」ではなく、モデルサイズから決まるほぼ固定の目安と考えた方がよい。

## GPU: 推定と実測は2割以内

環境BでGPUを見せたまま`llmfit info`を実行すると、推定方式は`gpu_bandwidth_roofline`(GPUのメモリ帯域448GB/sから計算)に切り替わり、1.5Bが138.7 tok/s、3Bが72.5 tok/sと出た。
同じQ4_K_MのモデルをOllama 0.35.1でGPU実行し、CPUと同じプロンプト・生成128トークンで測った。
1モデルずつロードし、5回×3ラウンドの計15回ずつ測った。

```
$ python3 ollama_bench.py qwen2.5:1.5b-instruct 5
qwen2.5:1.5b-instruct run1: prompt_eval 162 tok 1580.2 tok/s | eval 128 tok 141.12 tok/s
qwen2.5:1.5b-instruct run2: prompt_eval 162 tok 11022.7 tok/s | eval 128 tok 142.05 tok/s
...
```

| モデル | llmfit推定 | 実測(中央値、15回の範囲) | 実測/推定 |
| --- | --- | --- | --- |
| 1.5B Q4_K_M | 138.7 tok/s | 144.05(140.37〜147.01)tok/s | 1.04倍 |
| 3B Q4_K_M | 72.5 tok/s | 85.26(83.56〜86.86)tok/s | 1.18倍 |

GPUでは推定がかなり当たっていた。
GPU側はハードウェアの帯域を使って計算しているので、CPU側とは精度がまるで違う。
なお計測中は別のプロセスがGPUを約31%使っていた。
2モデルを同時にロードして測った最初の回は1.5Bが218〜223 tok/sと大きく出ており、GPUの実測は条件次第でぶれる点には注意したい。

## メモリ: 推定は実測より3〜4割多い

llmfitの表示する「GB」はGiBである(環境Bの`Total RAM: 30.89 GB`は`/proc/meminfo`の32,391,352kB = 30.89GiBと一致する)。
環境Aで測ったピークRSSをGiBに直して比べた。

| モデル | llmfit推定 | 実測ピークRSS | 推定の過大分 |
| --- | --- | --- | --- |
| 1.5B Q4_K_M | 2.58GiB | 1,880,668KB = 1.79GiB | 約44% |
| 3B Q4_K_M | 4.35GiB | 3,551,788KB = 3.39GiB | 約28% |

環境BのピークRSSも1,884,112KB・3,554,168KBとほぼ同じだった。
推定は8192トークンのコンテキストを前提にしているが、実測と同じ`--max-context 2048`にしても1.5Bが2.42GiB、3Bが4.14GiBで、まだ2〜3割多い。
メモリは足りなくなる方向には外れておらず、安全側の見積もりになっている。

## まとめ

- llmfitはハードウェアを正しく検出し、APIキーなしで動く便利なツールだった。
- CPUの`estimated_tps`はコア数でしか変わらないほぼ固定値で、実測は推定の2.5〜4.4倍速かった。ズレの大きさはマシン次第である。
- GPUの`estimated_tps`はGPUの帯域から計算しており、実測との差は1.04〜1.18倍に収まった。
- メモリ推定は実測より3〜4割多く、安全側に倒れていた。
- `fit`のランキングは無名の個人ファインチューンに埋もれやすく、著名モデルの発見用途にはそのままでは使いにくい。
- llmfit自身も`estimate_confidence: "estimated"`と申告しており、これはバグではなく推定方式の性質である。CPUの数字は目安程度に見て、GPUの数字は参考になる、というのが今回の結論だ。

READMEには、実測値をコミュニティに還元して`measured_tps`に反映する仕組みがあると書かれている。
今回使った2モデルはいずれも`measured_tps: null`で、まだ誰も実測値を登録していなかった。

検証に使ったコマンド・生ログは[実験ディレクトリ](https://github.com/matsushima-a-830/ai-100days/tree/main/experiments/day-080)に残してある。
