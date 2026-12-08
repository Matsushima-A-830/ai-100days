---
title: "ローカル推論エンジンmagnitudeをCPUだけでllama.cppと実測比較した"
emoji: "🦾"
type: "tech"
topics: ["ai", "llm", "rust", "benchmark", "cpu"]
published: false
---

GitHub Trendingで急伸していたRust製のローカル推論エンジン[magnitude](https://github.com/magnitudedev/magnitude)(Apache-2.0)を実際にビルドして動かし、llama.cppと生成速度を比較した。

結論を先に書くと、同じGGUFモデル・同じCPUで比較した場合、生成速度でllama.cpp比約1.47倍、プロンプト処理速度で約2.9倍、magnitudeの方が速かった。

ただしそこに至るまでに、3つの異なるモデルが次々とロードエラーで弾かれるという経験をした。

## magnitudeとは

magnitudeはモデルの重みをGPU VRAM・システムRAM・SSDの3層に分散配置し、実行時に必要な部分だけを動かすローカル推論エンジンである。

READMEには「起動時に自分のハードウェア向けにGPUカーネルを自動コンパイル・チューニングする」「llama.cpp比最大2倍速い」と書かれている。

Apple Silicon・NVIDIA・AMD・Intel GPUに加えCPUのみでも動作するとあり、APIキーも不要なので、本チャレンジの検証対象として選んだ。

出典: https://github.com/magnitudedev/magnitude (Apache-2.0、2026-12-07時点でGitHub Trendingで+1,026 star/日)

## ライセンスを確認した

採用前のbacklogには、GitHub issue #270で「推論系クレートの一部がUNLICENSED表記」という指摘があったとメモされていた。

筆者のGitHub APIアクセスは本チャレンジのリポジトリに限定されており、issue本文自体は確認できなかった。

そこで代わりに、クローンしたソースの全`Cargo.toml`を自分の手で確認した。

70以上あるクレートはすべて`license.workspace = true`でワークスペースルートのApache-2.0を継承しており、今回クローンした時点では一貫してApache-2.0だった。

サードパーティ由来のコード(rust-lang/libmからの移植など)も`THIRD_PARTY.md`に出典・著作権表記付きで記載されていた。

## ビルドした

公式インストーラ(`curl -fsSL https://magnitude.dev/install.sh | sh`)は筆者の検証環境からは`magnitude.dev`に到達できず使えなかったため、ソースから直接ビルドした。

```bash
$ git clone --depth 1 https://github.com/magnitudedev/magnitude.git
$ cd magnitude/inference
$ cargo build --release -p magnitude-engine-cli
    Finished `release` profile [optimized + debuginfo] target(s) in 38m 13s
```

4コアCPUの環境で38分13秒かかったが、警告のみでビルド自体は成功した。

比較対象のllama.cppも同じ環境でソースからビルドした。

```bash
$ git clone --depth 1 https://github.com/ggml-org/llama.cpp.git
$ cmake -B build -DCMAKE_BUILD_TYPE=Release -DGGML_NATIVE=ON -DLLAMA_CURL=OFF
$ cmake --build build --config Release --target llama-cli llama-bench -j4
```

## モデルが3連続でロードエラーになった

ここからが本検証で最も時間を使った部分である。

軽量なLlama系のGGUFモデルで動作確認しようとしたところ、3つの異なるモデルで3種類の非互換が連続して発生した。

### 1本目: Llama-3.2-1B-Instruct(tied embedding)

```bash
$ ./magnitude-engine --model Llama-3.2-1B-Instruct-Q8_0.gguf --device cpu
magnitude-engine: llama features outside the admitted set: a head tied to the embedding
```

ソース(`inference/engine/families/llama/src/lib.rs`)を読むと、この制約は`Feature::TiedOutput`として意図的にハードコードされていた。

Llama 3.2の1B/3Bのような小型モデルは、出力層を入力の埋め込み層と共有する「tied embedding」という設計でパラメータ数を削減していることが多いが、現在のmagnitudeのllamaファミリ実装はこれを読めない。

### 2本目: TinyLlama-1.1B-Chat(古いトークナイザ形式)

```bash
$ ./magnitude-engine --model tinyllama-1.1b-chat-v1.0.Q8_0.gguf --device cpu
magnitude-engine: unsupported GGUF tokenizer: tokenizer model "llama", pre-tokenizer None
```

TinyLlamaはLlama 1/2系と同じ、`pre-tokenizer`メタデータを持たない古い形式のSentencePieceトークナイザを使っている。

llama.cppは今もこの形式を読めるが、magnitudeは未対応だった。

### 3本目: Meta-Llama-3.1-8B-Instruct(rope_freqsテンソル)

```bash
$ ./magnitude-engine --model Meta-Llama-3.1-8B-Instruct-Q4_K_M.gguf --device cpu
magnitude-engine: llama artifact contains unbound weight roles ["rope_freqs.weight"]
```

Llama 3.1以降は長コンテキスト対応のためRoPEのスケーリングに使う`rope_freqs.weight`という追加テンソルを持つが、現在のmagnitudeのllamaファミリはこのテンソルに役割を割り当てられず、ロードを拒否した。

### 4本目でようやく成功: Meta-Llama-3-8B-Instruct

tied embeddingを持たず、rope_freqs拡張も持たず、新しいBPEトークナイザを使うオリジナルのLlama 3 8Bでようやくロードに成功した。

```bash
$ ./magnitude-engine --model Meta-Llama-3-8B-Instruct-Q4_K_M.gguf --device cpu --cache-dir ./cache
magnitude-engine: host resolution in 2.74 s
(カーネル自動チューニングの測定ログが多数)
magnitude-engine: resident target imported in 6.20 s (291 distinct weights)
magnitude-engine: worker readiness in 185.19 s
magnitude-engine: serving http://127.0.0.1:8080/v1/chat/completions
magnitude-engine: load to serving in 187.92 s
```

初回ロードに187.92秒かかった。

ログに`magnitude_executor::assessment::executor_costs`という測定ログが多数出力されており、READMEが主張する「起動時にハードウェア向けにカーネルを自動チューニングする」という処理が実際にその場で走っていることが確認できた。

出典・量子化モデル: https://huggingface.co/bartowski/Meta-Llama-3-8B-Instruct-GGUF (Q4_K_M)

## 速度を実測した

実行環境は4 vCPU(Intel Xeon @ 2.10GHz)、RAM 15GiB、GPUなし。

llama.cppは`llama-bench`で計測した。

はじめにmagnitudeのビルドと同時に走らせてしまい、生成速度が0.91±0.25 t/sという明らかに資源競合した異常値になったため、その計測は破棄し、アイドル状態のマシンで計測し直した。

```bash
$ ./llama-bench -m Meta-Llama-3-8B-Instruct-Q4_K_M.gguf -t 4 -p 512 -n 128
| test  |        t/s |
| pp512 | 51.36±3.94 |
| tg128 |  4.68±0.17 |
```

magnitudeは`magnitude-engine`自体に専用ベンチマークコマンドが無いため、OpenAI互換の`/v1/chat/completions`レスポンスに含まれる`timings`フィールドを使って計測した。

生成速度(出力128トークン、3回実行)は6.3388 / 7.1279 / 7.2340 t/sで、平均6.90 t/sだった。

プロンプト処理速度は、同一プロンプトを連投すると「shared prefix cache」機能が働いてキャッシュヒットしてしまう(2回目以降`prompt_n`が1まで落ちる)ことを確認したため、毎回異なる単語列で約1,040〜1,070トークンのプロンプトを作って測り直した。

145.33 / 144.86 / 159.39 t/sで、平均149.9 t/sだった。

| 指標 | llama.cpp | magnitude | 差 |
|---|---|---|---|
| 生成速度 (t/s、出力128トークン) | 4.68±0.17 | 平均6.90 | 約+47% |
| プロンプト処理速度 (t/s) | 51.36±3.94(512トークン) | 平均149.9(約1,050トークン) | 約+192%(約2.9倍) |

プロンプト長が512トークンと約1,050トークンで厳密には同一条件ではないが、プロンプト長に依存しない生成速度の比較では、magnitudeが一貫してllama.cppより速かった。

READMEの「llama.cpp比最大2倍速い」という主張について、生成速度では2倍には届かなかったが、プロンプト処理速度では主張に近い、あるいはそれ以上の差が実測できた。

## まとめ

Apache-2.0で、GPUが無くてもCPUだけで動き、同じハードウェア上でllama.cppより速く動くローカル推論エンジンという点は実測で確認できた。

一方で、Llama系モデルの中でも tied embedding・古いトークナイザ形式・rope_freqs拡張テンソルのいずれかを持つモデルは現時点でロードできないという制約があり、「どのGGUFでも動く」わけではない点は、試す際に注意が必要である。

筆者が試した範囲では、オリジナルのLlama 3(3.1/3.2ではない)のような、比較的シンプルな構成のモデルが素直に動いた。
