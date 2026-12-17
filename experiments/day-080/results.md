# Day 080 results: llmfit の推定 tok/s・メモリ使用量 vs 実測

## 1. ライセンス確認

`LICENSE-llmfit.txt` (リポジトリの `LICENSE` をそのまま保存):

```
MIT License
Copyright (c) 2026 Alex Jones
...
```

MIT。問題なし。

## 2. ハードウェア検出(llmfit system)

```
$ uvx llmfit system
=== System Specifications ===
CPU: Intel(R) Xeon(R) Processor @ 2.30GHz (4 cores)
Total RAM: 15.71 GB
Available RAM: 15.35 GB
RAM Bandwidth: ~118 GB/s (measured)
Backend: CPU (x86)
GPU: Not detected
```

GPUなし・4コア・15.7GB RAMの環境を正しく検出した(本チャレンジの方針通り、GPU/APIキー不要の
検証)。llmfitはこの環境を `llama.cpp` をランタイムとするCPUモードでスコアリングする。

## 3. llmfit recommend / fit の全体像

`uvx llmfit fit` は互換モデルを15,287件検出した(非互換5,095件は除外)。ただし上位(スコア80台)は
ほぼ全てHugging Face上の個人・コミュニティによるDeepSeek-R1/Qwen系の派生・ファインチューン
(`divagr1925/...`, `saidutta69/...`, `Jackrong/...` 等)で占められており、元祖の著名モデル
(Qwen公式・Llama公式など)は順位としては埋もれている。これは「ハードウェアに合うモデルを
一発で見つける」というllmfitの謳い文句に対し、実際に出てくるランキングはHugging Faceの
登録モデル全体を無差別にスコアリングした結果であり、知名度・信頼性でのフィルタがかかっていない
という気づきだった(動作そのものは正常で、ツールのバグではない)。

生出力: `fit.table.log`(先頭60行相当)、`recommend.json`。

## 4. 推定値 vs 実測値(本題)

比較対象として、llmfitが実際にモデル情報を持つ著名モデル Qwen2.5-1.5B-Instruct / Qwen2.5-3B-Instruct
を選び、llmfitの推定(`info --json`)と、同じGGUFファイルを実際にCPUで動かした実測を比較した。

プロンプト162トークン・生成128トークン固定(`bench.py`、llama-cpp-python 0.3.38、`n_threads=4`、
`n_ctx=2048`、`temperature=0`)。

### 4-1. Qwen2.5-1.5B-Instruct (Q4_K_M, モデル既定量子化)

llmfitの推定(`uvx llmfit info "Qwen/Qwen2.5-1.5B-Instruct" --json`):

```json
"quantization": "Q4_K_M",
"memory_required_gb": 2.58,
"estimated_tps": 9.5,
"estimate_confidence": "estimated",
"notes": [
  "Context capped at 8192 tokens for estimation (model supports up to 32768; use --max-context to override)",
  "CPU-only: model loaded into system RAM",
  "No GPU -- inference will be slow",
  "Best quantization for hardware: Q8_0 (model default: Q4_K_M)",
  "Baseline estimated speed: 9.5 tok/s"
]
```

実測(`bench.py`、生ログは `bench.qwen1.5b.log`):

```
llama_perf_context_print: prompt eval time =  1278.91 ms /   162 tokens (  126.67 tokens per second)
llama_perf_context_print:        eval time =  5319.23 ms /   127 runs   (   23.88 tokens per second)
llama_perf_context_print:       total time =  6687.47 ms /   289 tokens

prompt_tokens=162 completion_tokens=128 wall_time_s=6.69
overall tok/s (completion_tokens/wall_time) = 19.14
peak RSS (ru_maxrss, KB on Linux) = 1880668   # ≈ 1.84 GB
```

**比較: 生成速度(decode) 実測23.88 tok/s は推定9.5 tok/sの約2.51倍。メモリは推定2.58GBに対し
実測ピークRSS約1.84GB(モデルファイル1.0GB + KVキャッシュ等)で、推定の方が実測より約40%高い
(推定が安全側に多く見積もっている)。**

### 4-2. Qwen2.5-3B-Instruct (Q4_K_M, モデル既定量子化)

llmfitの推定:

```json
"quantization": "Q4_K_M",
"memory_required_gb": 4.35,
"estimated_tps": 4.9,
"notes": ["...", "Baseline estimated speed: 4.9 tok/s"]
```

実測(生ログ `bench.qwen3b.log`):

```
llama_perf_context_print: prompt eval time =  2644.43 ms /   162 tokens (   61.26 tokens per second)
llama_perf_context_print:        eval time =  9434.11 ms /   127 runs   (   13.46 tokens per second)

prompt_tokens=162 completion_tokens=128 wall_time_s=12.17
overall tok/s (completion_tokens/wall_time) = 10.52
peak RSS (ru_maxrss, KB on Linux) = 3551788   # ≈ 3.47 GB
```

**比較: 生成速度(decode) 実測13.46 tok/s は推定4.9 tok/sの約2.75倍。メモリは推定4.35GBに対し
実測ピークRSS約3.47GBで、推定の方が実測より約25%高い。**

### 4-3. 参考: Qwen2.5-1.5B-Instruct をllmfitが「このハードウェアに最適」としたQ8_0量子化で

llmfitの`info`はこのサイズのモデルについてQ4_K_M(モデル既定)の推定値しか単体表示せず、
Q8_0単体の推定tok/s・推定メモリは画面上に出さないため、推定値との直接比較はできない。
実測のみ記録する(生ログ `bench.qwen1.5b.q8.log`)。

```
llama_perf_context_print: prompt eval time =  1551.54 ms /   162 tokens (  104.41 tokens per second)
llama_perf_context_print:        eval time =  8081.97 ms /   127 runs   (   15.71 tokens per second)
peak RSS (ru_maxrss, KB on Linux) = 2026984   # ≈ 1.98 GB
```

Q4_K_M(23.88 tok/s)に比べQ8_0は15.71 tok/sで、量子化を上げると実測でも素直に遅くなっている
(ファイルサイズ: Q4_K_M 1.0GB → Q8_0 1.8GB)。

## 5. まとめ(検証に直接関係する結果)

- 2点とも実測の生成速度(decode tok/s)はllmfitの推定の約2.5〜2.75倍速かった。差は偶然の
  ばらつきというより一貫した方向(常に「実測の方が速い」側)に出ている。
- メモリ使用量は逆に、推定の方が実測より25〜40%多く見積もられていた(安全側)。
- llmfitの `info`/`recommend` 出力には `"estimate_confidence": "estimated"` および
  `"method": "cpu_constant"` という自己申告のフィールドがあり、ツール自身も
  「これは実測ではなく簡易モデルによる概算」であることを明示している。今回の結果は、
  その自己申告通り「概算であり実際の速度より保守的に出る」という性質を裏付けた形になった。
  (README記載の「benchmark & share」機能でユーザーが実測値をコミュニティに還元すれば
  `measured_tps` として表示されるようになる設計だが、今回使った2モデルはいずれも
  `measured_tps: null` で未登録だった。)
- `llmfit fit`/`recommend` の順位は無名・個人ファインチューンに埋もれやすく、
  「自分のマシンに合う有名モデルを一発で見つける」目的には不向きな場面があった。

## 6. Routine環境の制約(記事には書かない、引き継ぎ用メモ)

- `ollama.com` への接続はこのRoutine実行環境のネットワークポリシーでブロックされていた
  (`gh`/`uvx`/`huggingface.co` は許可されていたが `ollama.com` は403)。そのためOllama経由の
  実測はできず、代わりにllama-cpp-python(ビルド元は同じllama.cpp)でCPU実測した。
  ローカルPCでOllamaが使えるなら、`ollama_name: "qwen2.5:1.5b"` 等で同条件の再実測が可能。
  本質的な比較(推定 vs 実測)の結論には影響しないと判断し、記事では触れていない。
