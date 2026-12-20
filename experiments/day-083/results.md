# Day 083 results — FlashML-org/FreeToken

消費者向けGPUでフロンティア級のMoEモデルを動かすエッジ推論エンジン FreeToken を、
ローカルPC(RTX 5060 Ti 16GB)で実際にインストール・起動・計測した記録。

## 0. 環境

- リポジトリ: https://github.com/FlashML-org/FreeToken (Apache-2.0、`LICENSE`で確認)
- クローン時点のHEAD: `74060703679d958bd426499e2527accf44992043`
- FreeToken version: `0.2.5`(`ft --version`)。torch `2.14.1+cu130`、flashinfer `0.6.18.post1`。
- ハードウェア: Ryzen 7 7700(8C/16T)、RAM 30.89 GiB、RTX 5060 Ti(16 GiB VRAM、Blackwell sm_120)、
  driver 610.57.01(CUDA UMD 13.3)、Ubuntu 24.04 on WSL2。
- 検証モデル: `openai/gpt-oss-20b`(MXFP4、FreeTokenのdocs/models.mdのknown-goodリストに掲載)。
  24層・エキスパート32個/トークンあたり4個・総約21B/アクティブ約3.6B・コンテキスト131072。

## 1. 290B級の看板モデルは本機では動かせない(ハードウェア制約)

FreeTokenの看板は「290B+のフロンティアMoEをゲーミングPCで」だが、DeepSeek-V4やGLM-5.2といった
290B級モデルは、4bit量子化でも重みだけで100GB超になり、本機のホストRAM 30.89 GiBに載らない。
したがって本検証では、FreeTokenのoffload機構(エキスパートをホストRAMに置きGPUにLRUキャッシュ)を、
**手元のハードウェアで動かせる最大規模である gpt-oss-20b(MXFP4、総約21B)** で検証した。
「290B級が本当に動くか」は本機の到達範囲外であり、確認していない。

## 2. インストールでつまずいた2点(読者も同じ環境で遭遇しうる)

### 2-1. uvではyank済み依存で止まる → pipを使う

docs推奨の `uv pip install "freetoken[accel]"` は解決に失敗する。freetokenが
`apache-tvm-ffi==0.1.13.post3` を固定依存しているが、このバージョンはPyPIでyank済みで、uvは既定でyankを拒否する。

```
× No solution found when resolving dependencies:
  ... apache-tvm-ffi==0.1.13.post3 was yanked and you require freetoken[accel],
  we can conclude that your requirements are unsatisfiable.
```

pipはexact-pin(`==`)で指定されたyankを許容するため、`pip install` に切り替えて解決した。

### 2-2. flashinfer-cubin(1.5GB)のダウンロードが不安定

`[accel]` が要求する `flashinfer-cubin`(GitHub releasesの約1.5GBアセット)が転送途中で切れることが
あり、resume(`wget -c`)だと壊れたファイルが残った(サイズは合うがzipとして無効)。
毎回ゼロからcurlで取得し、zip検証が通るまで再試行する方式で確実に取得した(回線が安定していれば約60MB/s)。

## 3. Blackwell(RTX 50系、sm_120)で既定のままだと起動時にクラッシュする

`ft serve` が起動途中、RoPEカーネルのJIT準備でflashinferが例外を投げてエンジンが落ちる
(`local-runs/rope_arch_crash.log`)。

```
Failed to get device capability: SM 12.x requires CUDA >= 12.9.
... RuntimeError: FlashInfer requires GPUs with sm75 or higher
Backend worker is gone and cannot be restarted; stopping the API server
```

RTX 5060 Tiはsm_120でsm75を当然満たすが、flashinferがアーキを自動検出できず
`TARGET_CUDA_ARCHS` が空になり、`check_cuda_arch()` が誤発火していた。
環境変数 `FLASHINFER_CUDA_ARCH_LIST="12.0a"` を与えるとチェックを通過し、
RoPEカーネルはプリビルドの `flashinfer-jit-cache`(cu130)から読み込まれ(nvccでの再コンパイル不要)、
正常に起動した。FreeTokenの `install.sh` ・docsはこの環境変数を設定しておらず、
RTX 50系で素のpip導入をするとそのままでは起動しない。FreeTokenはREADMEで
「RTX 30/40/50シリーズをネイティブサポート」と明記しているため、同GPUの読者が最初に踏む箇所として記録する。

## 4. 起動: offload戦略が自動選択され、16GBをほぼ使い切る

`FLASHINFER_CUDA_ARCH_LIST="12.0a" ft serve --model <gpt-oss-20b> --enable-cache-report --enable-timings-report`
の起動ログ要点(`local-runs/serve_startup.log`)。

```
No MoE cache sizing flag given; defaulting to --moe-cache-auto for auto-selected strategy 'offload'
Resolved config: moe_strategy='offload', attention_backend='triton', cache_type='swa_radix', page_size=1
Free memory before loading model: 14.79 GiB
MoE experts: mxfp4 via triton_gptoss
--moe-cache-auto resolved moe_cache_size=768 num_pages=11692 (prefill_overlap=True)
Allocating 11692 tokens for KV cache, K + V = 0.36 GiB
Free memory after initialization: 0.00 GiB
API server is ready to serve on 127.0.0.1:1919
```

- MoE戦略は `offload` が自動選択された(エキスパートをホストRAMに置き、GPUにLRUキャッシュ。
  16GBのVRAMに全エキスパートは載らないため)。
- アテンションは `triton` にフォールバック(flashinferのアテンションがsm_120 + CUDA<12.9で使えず)。
- 起動は 11:52:59 の重みロード開始から 11:53:31 の ready まで**約32秒**(エキスパートバンク構築・
  CUDAグラフ捕捉[bs=1,2,4]・プリフィルwarmupを含む)。
- 稼働中のメモリ: VRAM 15,866 / 16,311 MiB、ホストRAM 使用 約16 GiB(エキスパートのoffload分)。

## 5. 応答確認

```
$ curl -s http://127.0.0.1:1919/v1/chat/completions -d '{"model":"gpt-oss-20b",
    "messages":[{"role":"user","content":"In one sentence, what is a Mixture-of-Experts model?"}],
    "max_tokens":200,"temperature":0.0}'
```

正しい1文の定義が返り、gpt-ossの `reasoning_content` も付いた(抜粋)。

```
"content": "A Mixture-of-Experts model is a machine-learning architecture that blends the outputs of
            several specialized sub-models (experts) according to weights produced by a gating network ..."
"timings": { "prompt_per_second": 51.18, "predicted_per_second": 34.04 }   # 初回・コールドの1発
```

## 6. `ft bench serve` による実測(gsm8k = 実プロンプト)

`ft bench serve` はエンジン自身の計測ツール。randomワークロードは実行時に
「MoEモデルではexpertルーティングが実テキストと異なり、offload/hybridのdecode数値が代表的でない。
aime/gsm8kを使え」と警告するため、代表値は**gsm8k**で採った。
生JSONは `local-runs/bench_gsm8k_bs1.json` / `bench_gsm8k_bs4.json` / `bench_random_bs1.json`。

| 条件 | Decode (tok/s, 1req) | 集約Output (tok/s) | TPOT中央値 (ms) | TTFT中央値 (ms) |
|---|---|---|---|---|
| gsm8k, bs=1 | 42.14 | 39.42 | 23.42 | 582.2 |
| gsm8k, bs=4 | 19.43 | 59.32 | 54.71 | 1124.6 |
| random, bs=1(512in/256out, 参考) | 42.01 | 39.02 | 23.56 | 471.9 |

- **対話(bs=1)では約42 tok/s**。16GBのGPUに収まらない21BのMoEを、エキスパートをRAMに逃がしながら
  体感的に十分な速度で回せている。
- 同時4本(bs=4)では集約59.3 tok/sまで伸びる一方、1リクエストあたりは約18 tok/sに落ちる。
  バッチを増やすほど1ステップで必要なエキスパートが増え、PCIe経由のエキスパート転送(offload)が
  律速になる、というoffload方式のトレードオフがそのまま数値に出た。

## まとめ

- ライセンス: Apache-2.0(確認済み)。
- FreeToken 0.2.5 をRTX 5060 Ti(16GB)にインストールし、gpt-oss-20b(MXFP4、約21BのMoE)を
  offload戦略で起動・応答・計測できた(bs=1で約42 tok/s)。
- 看板の290B級モデルは本機のRAM(30.89 GiB)に載らず未検証。offload機構は手元で動かせる最大規模で確認した。
- RTX 50系では `FLASHINFER_CUDA_ARCH_LIST="12.0a"` を設定しないと素のpip導入では起動しない(flashinferのarch検出の問題)。
- uvはyank依存で止まるためpipを使う。flashinfer-cubin(1.5GB)のDLは不安定。
