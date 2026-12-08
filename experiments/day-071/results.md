# Day 071: magnitudedev/magnitude(ローカル推論エンジン)をCPUだけでllama.cppと実測比較した結果

対象: https://github.com/magnitudedev/magnitude (Apache-2.0)
今回のクローン時点のコミット: `7e00001`(2026-12-08取得、shallow clone)

## 1. ライセンス確認

`today.md`に記載されていた懸念(GitHub issue #270で推論系クレートの一部が"UNLICENSED"表記という指摘)について、実際にリポジトリ内の全`Cargo.toml`を確認した。

```bash
$ find . -name "Cargo.toml" | xargs grep -l "^license" 
# → ワークスペースルートの inference/Cargo.toml 1件のみ
$ grep -n "^license" inference/Cargo.toml
135:license = "Apache-2.0"
$ grep -rn "^license" --include=Cargo.toml .
# → 全てのクレート(magnitude-engine, magnitude-kernels-cpu, magnitude-family-llama,
#   seismic-* など70以上のクレート全て)が license.workspace = true で
#   ワークスペースルートの Apache-2.0 を継承している
```

`inference/engine/seismic-std/THIRD_PARTY.md`、`inference/seismic/backends/cuda/THIRD_PARTY.md`には、
rust-lang/libmやCUDA関連コードからの移植箇所について出典・著作権表記付きで third-party notice が記載されており、
きちんと帰属表示がされていた。

**結論: 今回クローンした時点(2026-12-08)では、全クレートが一貫してApache-2.0を継承しており、
"UNLICENSED"表記のクレートは見当たらなかった。** 11/25時点のissue報告から本日までの間に解消された可能性がある。
なお、このセッションのGitHub API アクセスは本リポジトリ(ai-100days)のみに制限されており、
issue #270自体の本文・コメントはAPI経由で取得できなかった(`gh api`相当の呼び出しが
`GitHub access to this repository is not enabled for this session`で拒否された)。そのため
issueの最新状況そのものは未確認だが、**リポジトリの現在のソース状態を直接確認する**という
より確実な方法でライセンスの一貫性を検証した。

LICENSEファイル本体もApache License 2.0(190行)で、ルートのSPDXと一致している。

## 2. ビルド

TypeScript(bun)のデスクトップ/CLIラッパー全体ではなく、推論エンジン本体(Rust, `inference/`以下)
だけを対象にした。CLI専用インストーラ(`curl -fsSL https://magnitude.dev/install.sh | sh`)は
本検証環境のネットワーク許可リストに`magnitude.dev`が含まれておらず、`403`で接続自体が拒否されたため使用できなかった
(`crates.io`・`index.crates.io`・`huggingface.co`・`github.com`は到達可能)。そのため、
`cargo build --release -p magnitude-engine-cli`でソースから直接ビルドした。

```bash
$ rustc --version
rustc 1.97.0 (インストール済み安定版)
$ cat inference/rust-toolchain.toml
[toolchain]
channel = "1.91.1"
...
$ cd inference && cargo build --release -p magnitude-engine-cli
   Compiling ...(70以上のクレート、tokenizers/opentelemetry/jsonschema等含む)...
    Finished `release` profile [optimized + debuginfo] target(s) in 38m 13s
```

rustupが`rust-toolchain.toml`を見て1.91.1を自動取得し、ビルド自体は**警告のみで成功**した
(4コアCPU環境で38分13秒。dead_code等の軽微なwarningはあったがエラーはゼロ)。
得られたバイナリ: `inference/target/release/magnitude-engine`
(README記載の`magnitude-engine --model TARGET.gguf ...`という、1モデルを明示的にロードして
OpenAI互換の`/v1/chat/completions`を生やす低レベルCLI)。

比較対象のllama.cppも同一環境で同条件でソースからビルドした:

```bash
$ git clone --depth 1 https://github.com/ggml-org/llama.cpp.git
$ cmake -B build -DCMAKE_BUILD_TYPE=Release -DGGML_NATIVE=ON -DLLAMA_CURL=OFF
$ cmake --build build --config Release -j2 --target llama-cli llama-bench
# → 正常終了(llama.cpp version 1.1.1-dev, commit aa16847)
```

## 3. モデル互換性の確認(ここが本日の主な発見)

CPUのみでの実動作を確認するため、まず軽量なLlamaファミリのGGUFモデルで試したところ、
**3つの異なるモデルで3種類の非互換が連続して発生し、4つめでようやく動いた。**
すべて「ツールの既定実装が特定のモデル特徴に対応していない」という、ツール自体の制約であり、
検証環境固有の問題ではない。

### 3-1. Llama-3.2-1B-Instruct(tied embeddingを持つ小型モデル)→ 失敗

```bash
$ ./magnitude-engine --model Llama-3.2-1B-Instruct-Q8_0.gguf --device cpu ...
magnitude-engine: llama features outside the admitted set: a head tied to the embedding
```

ソース(`inference/engine/families/llama/src/lib.rs`)を確認すると、`Feature::TiedOutput`として
**意図的に未対応と明記されている制約**だった(`"a head tied to the embedding"`というメッセージが
ハードコードされている)。Llama 3.2の1B/3Bのような小型モデルは、出力層(lm_head)を入力の
埋め込み層(token embedding)と共有してパラメータ数を削減する"tied embedding"という設計が多いが、
現在のmagnitudeのllamaファミリ実装はこれを読めない。

### 3-2. TinyLlama-1.1B-Chat(古い形式のSentencePieceトークナイザ)→ 失敗

```bash
$ ./magnitude-engine --model tinyllama-1.1b-chat-v1.0.Q8_0.gguf --device cpu ...
magnitude-engine: unsupported GGUF tokenizer: tokenizer model "llama", pre-tokenizer None
```

TinyLlamaはLlama 1/2系と同じ、GGUFの`tokenizer.ggml.model = "llama"`かつ`pre-tokenizer`メタデータを
持たない古い形式のトークナイザを使っている。llama.cppはこの形式を今も読めるが、magnitudeは
pre-tokenizer情報が無いトークナイザを未対応としている。

### 3-3. Meta-Llama-3.1-8B-Instruct(rope_freqsテンソルを持つ)→ 失敗

```bash
$ ./magnitude-engine --model Meta-Llama-3.1-8B-Instruct-Q4_K_M.gguf --device cpu ...
magnitude-engine: llama artifact contains unbound weight roles ["rope_freqs.weight"]
```

Llama 3.1以降は長コンテキスト(128K)対応のためRoPEのスケーリングに使う`rope_freqs.weight`という
追加テンソルをGGUFに持つが、現在のmagnitudeのllamaファミリはこのテンソルに対応する「役割」を
割り当てられず、ロードを拒否する。

### 3-4. Meta-Llama-3-8B-Instruct(オリジナルのLlama 3、tied embeddingなし・rope_freqsなし・新トークナイザ)→ 成功

上記3つの制約をすべて回避する組み合わせ(8B以上でtied embeddingなし、Llama 3のBPEトークナイザ、
rope_freqs拡張を持たないオリジナルのLlama 3)として選んだ`Meta-Llama-3-8B-Instruct-Q4_K_M.gguf`
(出典: https://huggingface.co/bartowski/Meta-Llama-3-8B-Instruct-GGUF 、量子化はbartowski配布のQ4_K_M)
でロードに成功し、以降のベンチマークはこのモデルで実施した。

```bash
$ ./magnitude-engine --model Meta-Llama-3-8B-Instruct-Q4_K_M.gguf --device cpu --cache-dir ./cache --output-capacity 256
magnitude-engine: host resolution in 2.74 s
# ...カーネルの自動チューニング・エキスパート配置の測定ログが多数...
magnitude-engine: resident target imported in 6.20 s (291 distinct weights)
magnitude-engine: warm-up forward in 156 ms
magnitude-engine: worker readiness in 185.19 s
magnitude-engine: model=Meta-Llama-3-8B-Instruct-Q4_K_M path=native backend=cpu context=8192 vocabulary=128256
magnitude-engine: serving http://127.0.0.1:8080/v1/chat/completions
magnitude-engine: load to serving in 187.92 s
```

初回ロードに**187.92秒(約3分8秒)**かかった。これはREADMEが主張する「起動時にハードウェア向けに
GPUカーネルを自動コンパイル・チューニングする」処理そのもので、ログにも
`magnitude_executor::assessment::executor_costs`という名前の測定ログが多数出力されており、
実際にその場でカーネルのベンチマークを行っていることが確認できた。2回目以降のロードで
このチューニング結果がキャッシュされ短縮されるかは、今回は同一プロセス内でモデルを切り替えなかったため未検証。

## 4. 速度の実測比較(Meta-Llama-3-8B-Instruct Q4_K_M, CPU 4スレッド)

実行環境: 4 vCPU (Intel(R) Xeon(R) Processor @ 2.10GHz)、RAM 15GiB、GPUなし。

### 4-1. llama.cpp(ベースライン)

`llama-bench`は内部で複数回実行して平均・標準偏差を出す。**magnitudeのビルドが裏で動いていない、
アイドル状態のマシンで計測し直した**(1回目はmagnitudeのcargoビルドと同時に走らせてしまい、
tg128が0.91±0.25 t/sという明らかに資源競合で異常に遅い値になったため、その計測は破棄した)。

```bash
$ ./llama.cpp/build/bin/llama-bench -m Meta-Llama-3-8B-Instruct-Q4_K_M.gguf -t 4 -p 512 -n 128
| model                   |     size |   params | backend | threads | test  |        t/s |
| llama 8B Q4_K - Medium  | 4.58 GiB |  8.03 B  | CPU     |   4     | pp512 | 51.36±3.94 |
| llama 8B Q4_K - Medium  | 4.58 GiB |  8.03 B  | CPU     |   4     | tg128 |  4.68±0.17 |
```

### 4-2. magnitude

`magnitude-engine`はOpenAI互換の`/v1/chat/completions`しか提供せず、llama-benchのような専用ベンチ
コマンドは無い。そのためレスポンスの`timings`フィールド(`predicted_per_second`=生成速度、
`prompt_per_second`=プロンプト処理速度)を使って計測した。

生成速度(同じ短いプロンプト、`max_tokens: 128`、温度0.2、3回実行):

```bash
$ curl -s -X POST http://127.0.0.1:8080/v1/chat/completions -H "Content-Type: application/json" -d '{
  "model": "Meta-Llama-3-8B-Instruct-Q4_K_M",
  "messages": [{"role": "user", "content": "Write a short Python function that checks whether a given integer is prime, and explain how it works in two sentences."}],
  "max_tokens": 128, "temperature": 0.2, "stream": false
}'
```

| 実行回 | predicted_per_second (生成, t/s) |
|---|---|
| 1回目 | 6.3388 |
| 2回目 | 7.1279 |
| 3回目 | 7.2340 |
| 平均 | **6.90** |

プロンプト処理速度は、キャッシュ(shared prefix cache)の影響を避けるため、毎回異なる単語列で
約1,040〜1,070トークンのプロンプトを作って計測した(同じプロンプトを2回送るとREADMEにある
"shared prefix caches"機能が働き、2回目以降は`cache_n`が効いて`prompt_n`が1まで落ちることを確認した
— これはmagnitudeの機能として正しい挙動だが、素の処理速度の比較にはならないため除外した):

| 実行回 | プロンプト長(トークン) | prompt_per_second (t/s) |
|---|---|---|
| 1回目 | 1,044 | 145.33 |
| 2回目 | 1,042 | 144.86 |
| 3回目 | 1,068 | 159.39 |
| 平均 | - | **149.9** |

### 4-3. 比較まとめ

| 指標 | llama.cpp (CPU 4スレッド) | magnitude (CPU 4スレッド) | 差 |
|---|---|---|---|
| 生成速度 (tokens/sec) | 4.68 ± 0.17 (出力128トークン) | 平均 6.90 (出力128トークン、3回平均) | **約+47%** |
| プロンプト処理速度 (tokens/sec) | 51.36 ± 3.94 (512トークン) | 平均 149.9 (約1,050トークン、3回平均) | **約+192%(約2.9倍)** |

プロンプト長が512 vs 約1,050トークンで厳密に同一ではない点は注意が必要(magnitude側がバッチ処理に
有利な長めのプロンプトになっている)。ただし生成速度(プロンプト長に依存しない、1トークンずつの
デコード速度)は同一の出力長(128トークン)で直接比較でき、ここでも約1.47倍の差が出ている。
README記載の「llama.cpp比最大2倍速い」という主張について、少なくとも生成速度では2倍には届かなかったが、
一貫してllama.cppより高速であることは実測で確認できた。プロンプト処理速度では長めのプロンプトで
約2.9倍という、主張に近い(あるいはそれ以上の)差が出た。

## 5. Routine環境の制約(記事には書かない、引き継ぎ用メモ)

- `magnitude.dev`ドメインが本検証環境のネットワーク許可リストに無く、公式インストーラ
  (`install.sh`)・デスクトップアプリのダウンロードは試せなかった。ソースからのビルドで代替した。
- GitHub issue #270(ライセンス懸念の報告元)は、本セッションのGitHub APIアクセスが
  `ai-100days`リポジトリのみに制限されているため直接確認できなかった。代わりにソース自体を
  直接検査して現在の一貫性を確認した(上記1節)。
