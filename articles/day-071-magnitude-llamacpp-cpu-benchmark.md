---
title: "magnitudeとllama.cppをCPU4コア・同一条件で比較。生成はllama.cpp、プロンプト処理はmagnitudeが速い"
emoji: "🦾"
type: "tech"
topics: ["ai", "llm", "rust", "benchmark", "cpu"]
published: false
---

GitHub Trendingで急伸していたRust製のローカル推論エンジン[magnitude](https://github.com/magnitudedev/magnitude)(Apache-2.0)をソースからビルドして動かし、llama.cppとCPUだけで速度を比べた。

結論を先に書く。

- 同じCPU(4コア固定)・同じモデル・同じHTTPリクエストで比べると、生成速度はllama.cppが速く(9.21 vs 8.12 tokens/sec)、プロンプト処理速度はmagnitudeが速かった(54.99 vs 43.51 tokens/sec)。
- 計測方法をそろえずに比べると、「magnitudeが生成で+47%、プロンプト処理で2.9倍」という全く違う結論が出ていた。
- Llama系モデルのうち3つは、それぞれ別の理由でmagnitudeにロードを拒否された。

## magnitudeとは

magnitudeはモデルの重みをGPU VRAM・システムRAM・SSDの3層に分散配置し、実行時に必要な部分だけを動かすローカル推論エンジンである。

READMEには「起動時に自分のハードウェア向けにGPUカーネルを自動コンパイル・チューニングする」「llama.cpp比最大2倍速い」と書かれている。

Apple Silicon・NVIDIA・AMD・Intel GPUに加えCPUのみでも動作するとあり、APIキーも不要なので、本チャレンジの検証対象として選んだ。

出典: https://github.com/magnitudedev/magnitude (Apache-2.0、2026-12-07時点でGitHub Trendingで+1,026 star/日)

## ライセンスを確認した

採用前のメモには、GitHub issue #270で「推論系クレートがUNLICENSED表記」という指摘があったと書いていた。

issueを確認すると、`inference/Cargo.toml`の`[workspace.package]`が`license = "UNLICENSED"`になっていて71クレートがそれを継承している、という報告だった。

メンテナが「Yes the Apache 2.0 license at the root covers all our code」と回答し、2026-11-26にクローズされていた。

```bash
$ gh issue view 270 -R magnitudedev/magnitude --json state,closedAt
{"closedAt":"2026-11-26T15:09:00Z","state":"CLOSED"}
$ grep -n "^license" inference/Cargo.toml
135:license = "Apache-2.0"
$ grep -rc UNLICENSED --include=Cargo.toml . | grep -v ":0"
(出力なし)
```

現在のマニフェストはApache-2.0で、エンジン本体のクレートは`license.workspace = true`でこれを継承している。

ただし`publish = false`の補助・サンプル用クレート4つ(`seismic/hardware/vulkan-facts`など)には`license`フィールド自体が無かった。

いずれもワークスペースの`members`に含まれないクレートで、ルートのLICENSEとメンテナの回答からApache-2.0の範囲と読める。

サードパーティ由来のコード(rust-lang/libmからの移植など)は`THIRD_PARTY.md`に出典・著作権表記付きで記載されていた。

## ビルドした

推論エンジン本体(`inference/`以下のRust)をソースからビルドした。

`rust-toolchain.toml`が1.91.1を指定しているので、rustup経由で自動的にそのバージョンが使われる。

```bash
$ git clone https://github.com/magnitudedev/magnitude.git
$ cd magnitude/inference
$ cargo build --release -p magnitude-engine-cli
    Finished `release` profile [optimized + debuginfo] target(s) in 12m 55s
```

16スレッドで12分55秒かかり、警告のみでビルドは成功した。

比較対象のllama.cppもソースからCPU版をビルドした。

```bash
$ git clone --depth 1 https://github.com/ggml-org/llama.cpp.git
$ cmake -B build -DCMAKE_BUILD_TYPE=Release -DGGML_NATIVE=ON -DLLAMA_CURL=OFF
$ cmake --build build --config Release --target llama-cli llama-bench llama-server -j8
```

## モデルが3連続でロードエラーになった

軽量なLlama系のGGUFモデルで動作確認しようとしたところ、3つのモデルが3種類の理由で拒否された。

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

### 3本目: Meta-Llama-3.1-8B-Instruct(rope_freqsテンソル)

```bash
$ ./magnitude-engine --model Meta-Llama-3.1-8B-Instruct-Q4_K_M.gguf --device cpu
magnitude-engine: llama artifact contains unbound weight roles ["rope_freqs.weight"]
```

Llama 3.1以降は長コンテキスト対応のためRoPEのスケーリングに使う`rope_freqs.weight`という追加テンソルを持つが、現在のmagnitudeのllamaファミリはこのテンソルに役割を割り当てられず、ロードを拒否した。

同じ3つのファイルは、llama.cppではいずれもロードして生成できた。

```bash
$ ./llama-bench -m <各モデル>.gguf -t 4 -p 0 -n 8 -r 1
| llama 1B Q8_0          | 1.22 GiB | 1.24 B | CPU | 4 | tg8 | ... |
| llama 1B Q8_0          | 1.09 GiB | 1.10 B | CPU | 4 | tg8 | ... |
| llama 8B Q4_K - Medium | 4.58 GiB | 8.03 B | CPU | 4 | tg8 | ... |
```

### 4本目でようやく成功: Meta-Llama-3-8B-Instruct

tied embeddingを持たず、rope_freqs拡張も持たず、新しいBPEトークナイザを使うオリジナルのLlama 3 8Bでロードに成功した。

出典・量子化モデル: https://huggingface.co/bartowski/Meta-Llama-3-8B-Instruct-GGUF (Q4_K_M)

## 初回ロードは約110秒、2回目は8.61秒

```bash
$ taskset -c 0,2,4,6 ./magnitude-engine --model Meta-Llama-3-8B-Instruct-Q4_K_M.gguf --device cpu --cache-dir cache --output-capacity 256 --telemetry ""
magnitude-engine: host resolution in 0.65 s
(カーネルの測定ログが多数)
magnitude-engine: worker readiness in 108.15 s
magnitude-engine: model=Meta-Llama-3-8B-Instruct-Q4_K_M path=native backend=cpu context=8192 vocabulary=128256
magnitude-engine: serving http://127.0.0.1:8080/v1/chat/completions
magnitude-engine: load to serving in 108.80 s
```

初回は108.80秒かかった。

ログには`searched dense_expand ... 112 of the 117 configurations asked for measured`のような行が並び、READMEの「起動時にハードウェア向けにカーネルを自動チューニングする」処理が実際にその場で走っていることがわかる。

同じ`--cache-dir`を指定して起動し直すと、チューニング結果が再利用され、8.61秒で起動した。

```
magnitude-engine: worker readiness in 7.96 s
magnitude-engine: load to serving in 8.61 s
```

初回の待ち時間は一度きりのコストだった。

## 速度を比べた

実行環境はAMD Ryzen 7 7700、RAM 30GB(WSL2)で、GPUは使っていない。

4コアの条件にそろえるため、両エンジンとも`taskset -c 0,2,4,6`で物理コア4つに1スレッドずつ固定した。

### 計測方法をそろえないと結論が変わる

magnitudeには`llama-bench`のような専用ベンチマークコマンドが無く、OpenAI互換APIのレスポンスに含まれる`timings`(`predicted_per_second`、`prompt_per_second`)で速度を読む。

最初に別のマシン(4 vCPU Xeon @ 2.10GHz)で、llama.cppを`llama-bench`(pp512/tg128)、magnitudeをAPIの`timings`(約1,050トークンのプロンプト)で測って並べたところ、「生成で約+47%、プロンプト処理で約2.9倍、magnitudeが速い」という結果になった。

しかしこの比較は、計測方法もプロンプト長もそろっていない。

実際、同じllama.cppでも`llama-bench`のtg128は10.29 tokens/secだったのに対し、`llama-server`のAPI経由では9.21 tokens/secで、計測方法だけで1割以上違った。

### 同じリクエストで両方を測る

そこでllama.cpp側も`llama-server`でOpenAI互換APIとして起動し、同じPythonスクリプトから同じリクエストを送って、両方の`timings`を読んだ。

```bash
$ taskset -c 0,2,4,6 ./llama-server -m Meta-Llama-3-8B-Instruct-Q4_K_M.gguf -t 4 -tb 4 -c 8192 -np 1 --port 8081
$ python3 bench_http.py 8081 4c-a
```

生成速度は「素数判定の関数を書いて2文で説明して」というプロンプトで出力128トークンを3回、プロンプト処理速度は乱数シード固定の単語列(約1,100トークン)を3回送って測った。

両エンジンには全く同じプロンプトが入り、片方ずつ起動して順番を入れ替えて2ラウンド計測した。

| 指標(6回の平均) | llama.cpp(llama-server) | magnitude | magnitude / llama.cpp |
|---|---|---|---|
| 生成速度 (tokens/sec) | **9.21**(9.17〜9.23) | 8.12(7.86〜8.35) | 0.88倍 |
| プロンプト処理速度 (tokens/sec) | 43.51(43.06〜43.98) | **54.99**(54.40〜55.55) | 1.26倍 |

生成速度はllama.cppの方が約13%速く、プロンプト処理速度はmagnitudeの方が約26%速かった。

2ラウンドとも傾向は同じで、ばらつきも小さい。

別のマシンで最初に試したmagnitudeは1日前のコミット(`7e00001`)だったので、こちらもビルドして同じ条件で測ったが、生成8.04 tokens/sec、プロンプト処理55.97 tokens/secで最新版とほぼ同じだった。

最初の比較との差は、少なくともmagnitudeのバージョンによるものではない。

計測方法の違いとCPUの違いのどちらがどれだけ効いているかまでは、切り分けていない。

## まとめ

magnitudeはApache-2.0で、GPUが無くてもCPUだけで動き、ソースからのビルドも素直に通った。

初回ロードではカーネルを実測しながらチューニングし、キャッシュがあれば2回目は8.61秒で起動する。

速度は「llama.cppより全面的に速い」わけではなく、筆者の環境(Ryzen 7 7700、4コア固定)では、生成速度はllama.cppが約13%速く、プロンプト処理速度はmagnitudeが約26%速かった。

長い入力をまとめて読ませる用途ならmagnitudeに分があり、1トークンずつ出力する速さではllama.cppが上回る、という棲み分けになる。

また、tied embedding・古いトークナイザ形式・rope_freqs拡張テンソルのいずれかを持つLlama系モデルは現時点でロードできず、「どのGGUFでも動く」わけではない。

そして今回いちばんの学びは、ベンチマークは計測方法をそろえないと結論が逆になり得る、ということだった。

`llama-bench`の値とAPIの`timings`を並べるのではなく、同じ入口から同じリクエストを送って比べるのが確実である。

## 出典・ライセンス

- magnitude: https://github.com/magnitudedev/magnitude (Apache-2.0)
- ライセンスに関するissue: https://github.com/magnitudedev/magnitude/issues/270
- llama.cpp: https://github.com/ggml-org/llama.cpp (MIT)
- 検証モデル: https://huggingface.co/bartowski/Meta-Llama-3-8B-Instruct-GGUF (Meta Llama 3 Community License)
