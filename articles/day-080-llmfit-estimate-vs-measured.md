---
title: "ハードウェア診断ツール「llmfit」の推定tok/sは実測の半分以下だった"
emoji: "🧮"
type: "tech"
topics: ["ai", "llm", "rust", "llamacpp", "quantization"]
published: false
---

## 今日のネタ: AlexsJones/llmfit

[AlexsJones/llmfit](https://github.com/AlexsJones/llmfit)はCPU・RAM・GPU(NVIDIA CUDA・Apple Silicon・AMD ROCm・Intel OneAPI)を検出し、GGUF/AWQ/GPTQ/EXL2などの量子化形式ごとにメモリ使用量とtokens/secを推定して、自分のマシンに合うオープンLLMをランキングしてくれるRust製のCLI/TUIツールである。
2026-12-16時点でGitHub TrendingのRust部門に入り、約41,300star(当日+204star)という勢いだった。
ライセンスはリポジトリ直下の`LICENSE`で確認した通りMIT。

筆者はこのツールの「推定tok/s」「推定メモリ使用量」という数字を鵜呑みにせず、実際に同じモデル・同じ量子化形式をCPUだけで動かして、推定値とどれだけ一致するかを確かめることにした。
本チャレンジの方針に従い、有料APIキーは一切使わず、GPUも使わない(llmfit自体がCPU-onlyでも推定を出す設計なので、むしろGPUなし環境のほうが検証しやすい)。

## 検証環境

今回使った環境はGPUなし・Intel Xeon 4コア・RAM 15.71GBのCPU-onlyマシンである。
`llmfit system`を実行すると、筆者の環境を次のように正しく検出した。

```bash
$ uvx llmfit system
=== System Specifications ===
CPU: Intel(R) Xeon(R) Processor @ 2.30GHz (4 cores)
Total RAM: 15.71 GB
Available RAM: 15.35 GB
RAM Bandwidth: ~118 GB/s (measured)
Backend: CPU (x86)
GPU: Not detected
```

`uvx llmfit`だけでAPIキーなし・追加のインストール作業なしに動く。
`uvx llmfit fit`を叩くと、15,287件の互換モデルがヒットした。
ただしスコア上位はほぼ個人・コミュニティによるDeepSeek-R1/Qwen系の派生ファインチューン(`divagr1925/...`、`saidutta69/...`など)で埋め尽くされており、Qwenなど著名な公式モデルは順位の上では埋もれていた。
「自分のマシンに合う有名モデルを一発で見つける」という使い方には、素のランキングはあまり向いていないという発見だった。

## 推定値を実測で検証する

著名モデルQwen2.5-1.5B-Instructと Qwen2.5-3B-Instructの2サイズを対象に、`llmfit info`が出す推定tok/s・推定メモリ使用量と、同じGGUFファイルを実際にCPUだけで動かした実測値を比較した。
推論には、llama.cppをコアに持つ`llama-cpp-python`(CPUビルド)を使い、プロンプト162トークン・生成128トークン固定で測定した。

### Qwen2.5-1.5B-Instruct(Q4_K_M)

llmfitの推定(`llmfit info "Qwen/Qwen2.5-1.5B-Instruct" --json`より抜粋):

```json
"quantization": "Q4_K_M",
"memory_required_gb": 2.58,
"estimated_tps": 9.5,
"estimate_confidence": "estimated",
"notes": ["Baseline estimated speed: 9.5 tok/s"]
```

実測:

```
$ .venv-llamacpp/bin/python bench.py qwen2.5-1.5b-instruct-q4_k_m.gguf
llama_perf_context_print:        eval time =  5319.23 ms /   127 runs   (   23.88 tokens per second)
peak RSS (ru_maxrss, KB on Linux) = 1880668   # ≈ 1.84 GB
```

実測の生成速度は23.88 tok/s。推定9.5 tok/sの**約2.51倍**速かった。
一方メモリは逆で、推定2.58GBに対し実測ピークRSSは約1.84GB。推定の方が実測より**約40%多く**見積もられていた。

### Qwen2.5-3B-Instruct(Q4_K_M)

llmfitの推定:

```json
"memory_required_gb": 4.35,
"estimated_tps": 4.9
```

実測:

```
llama_perf_context_print:        eval time =  9434.11 ms /   127 runs   (   13.46 tokens per second)
peak RSS (ru_maxrss, KB on Linux) = 3551788   # ≈ 3.47 GB
```

実測の生成速度は13.46 tok/s。推定4.9 tok/sの**約2.75倍**。
メモリは推定4.35GBに対し実測約3.47GBで、こちらも推定の方が**約25%多く**見積もられていた。

モデルサイズを変えた2点とも、速度は「実測の方が2.5〜2.75倍速い」、メモリは「推定の方が25〜40%多い」という、同じ方向にぶれた結果になった。
偶然のばらつきというより、一貫した傾向として出ている。

参考までに、llmfit自身が「このハードウェアに最適」と提示したQ8_0量子化(1.5Bモデル)も実測した。
実測速度は15.71 tok/s で、Q4_K_M(23.88 tok/s)より素直に遅い(ファイルサイズはQ4_K_M 1.0GB→Q8_0 1.8GB)。量子化を上げると遅くなるという方向性自体はllmfitの前提と矛盾しない。

## なぜズレるのか

llmfitの出力をよく見ると、推定には`"estimate_confidence": "estimated"`、`"method": "cpu_constant"`という自己申告のフィールドが付いている。
つまりllmfit自身も「これは実測ではなくメモリ帯域モデルによる簡易概算」であることを明示しており、今回の結果はその申告通り「概算は実際の速度より保守的(遅め・メモリ多め)に出る」という性質を裏付けた形になった。
READMEには「Download a model, serve it, and measure real tok/s on your hardware — then contribute the results back to the project as a PR」という、実測値をコミュニティに還元して`measured_tps`に反映する仕組みがあると書かれている。
今回使った2モデルはいずれも`measured_tps: null`で、まだ誰も実測値を登録していない状態だった。
裏を返せば、llmfitの「推定」は実測が蓄積されるまでの暫定値であり、今回のように2.5倍以上ズレることもあるという前提で見るべき数字だと分かった。

## まとめ

- llmfitはCPU-only環境のハードウェアを正しく検出し、APIキーなしで動く便利なツールだった。
- ただし`estimated_tps`は今回の2ケースとも実測の半分以下(実測が推定の2.5〜2.75倍)で、楽観的ではなくむしろ悲観的(遅め)な方向にずれていた。
- メモリ推定は逆に実測より25〜40%多く、安全側に倒れていた。
- `fit`のランキングは無名の個人ファインチューンに埋もれやすく、著名モデルの発見用途にはそのままでは使いにくい。
- これらは「ツールの既定の挙動・推定ロジックをそのまま使うとどうなるか」を確かめた結果であり、llmfit自体のバグではない。あくまで簡易モデルによる概算の精度の話として受け止めてほしい。

検証に使ったコマンド・生ログは[実験ディレクトリ](https://github.com/matsushima-a-830/ai-100days/tree/main/experiments/day-080)に残してある。
