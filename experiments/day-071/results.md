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

**(ローカル検証で追記)** issue #270 の状態をローカルPCから確認した(`local/00-license-check.txt`)。

```bash
$ gh issue view 270 -R magnitudedev/magnitude --json state,closedAt
{"closedAt":"2026-11-26T15:09:00Z","state":"CLOSED"}
```

issueの本文は「`inference/Cargo.toml` の `[workspace.package]` が `license = "UNLICENSED"` で、71クレートがそれを継承している」という指摘で、メンテナ(anerli)が「Yes the Apache 2.0 license at the root covers all our code」と回答し、2026-11-26にクローズされていた。現在の `inference/Cargo.toml` は `license = "Apache-2.0"`(135行目)。

ただし「全クレートが継承している」は厳密には正しくない。`license` フィールドを持たない `Cargo.toml` が4つあった(`seismic/hardware/vulkan-facts`、`seismic/hardware/metal-cost-program`、`seismic/hardware/metal-characterization`、`seismic/examples/native/runner`)。いずれも `publish = false` の補助・サンプル用クレートで、ワークスペースの `members` には含まれていない。エンジン本体のクレートは継承している。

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

## 6. ローカル検証(ローカルPCで再現・追加計測)

ログ・スクリプトは `local/` に置いた。

### 6.1 環境

- CPU: AMD Ryzen 7 7700(8コア16スレッド、Zen 4)/ RAM 30GB(WSL2)。GPUは使っていない(`--device cpu`)。
- 4コア条件を揃えるため、両エンジンとも `taskset -c 0,2,4,6`(物理コア0〜3に1スレッドずつ)で固定した。
- magnitude: 最新 `2899bc4`(2026-12-08)と、Routineと同じ `7e00001` の2つをビルド。Rust 1.91.1(rust-toolchain.toml どおり)。
- llama.cpp: `6e782a1`(2026-12-08)、CPUビルド(`-DGGML_NATIVE=ON`)。
- モデル: `bartowski/Meta-Llama-3-8B-Instruct-GGUF` の Q4_K_M(4,920,734,272 bytes)。

### 6.2 ビルド

```bash
$ cd magnitude/inference && cargo build --release -p magnitude-engine-cli
    Finished `release` profile [optimized + debuginfo] target(s) in 12m 55s
```

16スレッドで12分55秒。warningのみでエラーなし(`magnitude-executor` が190 warnings など)。

### 6.3 モデル互換性(3節の再現)

```bash
$ magnitude-engine --model Llama-3.2-1B-Instruct-Q8_0.gguf --device cpu ...
magnitude-engine: llama features outside the admitted set: a head tied to the embedding
$ magnitude-engine --model tinyllama-1.1b-chat-v1.0.Q8_0.gguf --device cpu ...
magnitude-engine: unsupported GGUF tokenizer: tokenizer model "llama", pre-tokenizer None
$ magnitude-engine --model Meta-Llama-3.1-8B-Instruct-Q4_K_M.gguf --device cpu ...
magnitude-engine: llama artifact contains unbound weight roles ["rope_freqs.weight"]
```

3つとも同じメッセージで失敗した(いずれも exit 1)。同じ3ファイルは llama.cpp(`llama-bench -p 0 -n 8`)ではロード・生成できた(`local/04-llamacpp-compat.md`)。

### 6.4 ロード時間

| 起動 | load to serving |
|---|---|
| 1回目(チューニングキャッシュなし、2899bc4) | 108.80 s |
| 2回目(同じ `--cache-dir` を再利用、2899bc4) | **8.61 s** |
| 参考: 7e00001、キャッシュなし | 110.47 s |

2回目は `--cache-dir` に保存されたチューニング結果が使われ、カーネル測定のログが出ずに約8.6秒で起動した。3節末尾の「2回目以降のロードが短縮されるかは未検証」はこれで確認できた。

### 6.5 速度比較: 同じHTTPリクエストで両方を測る

4節の比較は、llama.cppが `llama-bench`(pp512/tg128)、magnitudeが `/v1/chat/completions` の `timings`(約1,050トークン)と、計測方法とプロンプト長が異なっていた。そこで llama.cpp 側も `llama-server`(OpenAI互換API、`timings` に同じフィールドを返す)で起動し、**同じスクリプト(`local/bench_http.py`)・同じプロンプト**で両方を計測した。

```bash
$ taskset -c 0,2,4,6 magnitude-engine --model Meta-Llama-3-8B-Instruct-Q4_K_M.gguf --device cpu --cache-dir cache --output-capacity 256 --telemetry "" --port 8080
$ taskset -c 0,2,4,6 llama-server -m Meta-Llama-3-8B-Instruct-Q4_K_M.gguf -t 4 -tb 4 -c 8192 -np 1 --port 8081
$ python3 bench_http.py 8080 4c-a   # 生成: 4節と同じプロンプト・max_tokens 128 を3回
$ python3 bench_http.py 8081 4c-a   # プロンプト処理: 乱数シード固定の単語列(約1,100トークン)を3回
```

片方ずつ起動して計測し(同時には動かしていない)、順番を入れ替えて2ラウンド実施した。プロンプト処理用の文はラウンドごとのシードで生成しているため、同じラウンドでは両エンジンに全く同じ文が入る(例: 1本目は両方とも合計1,112トークン)。

生成速度(`predicted_per_second`、出力128トークン):

| | ラウンドA | ラウンドB | 6回の平均 |
|---|---|---|---|
| llama.cpp(llama-server) | 9.2053 / 9.2232 / 9.2002 | 9.2024 / 9.2347 / 9.1713 | **9.21** |
| magnitude 2899bc4 | 7.8627 / 7.9435 / 7.9640 | 8.2877 / 8.3041 / 8.3506 | **8.12** |
| magnitude 7e00001(ラウンドAのみ) | 7.9949 / 8.0581 / 8.0676 | — | 8.04 |

プロンプト処理速度(`prompt_per_second`、約1,100トークン):

| | ラウンドA | ラウンドB | 6回の平均 |
|---|---|---|---|
| llama.cpp(llama-server) | 43.06 / 43.79 / 43.68 | 43.36 / 43.16 / 43.98 | **43.51** |
| magnitude 2899bc4 | 54.89 / 54.96 / 54.40 | 55.55 / 55.31 / 54.81 | **54.99** |
| magnitude 7e00001(ラウンドAのみ) | 56.14 / 56.00 / 55.75 | — | 55.97 |

- **生成速度はllama.cppの方が速かった**(magnitudeはllama.cppの0.88倍、約12%遅い)。
- **プロンプト処理速度はmagnitudeの方が速かった**(約1.26倍)。
- magnitudeの2つのコミットで差はほぼ無く、バージョン差は原因ではない。

参考: `llama-bench`(同じ4コア固定、`-r 5`)

```
| llama 8B Q4_K - Medium | 4.58 GiB | 8.03 B | CPU | 4 |  pp512 | 51.14 ± 7.25 |
| llama 8B Q4_K - Medium | 4.58 GiB | 8.03 B | CPU | 4 | pp1024 | 48.21 ± 3.09 |
| llama 8B Q4_K - Medium | 4.58 GiB | 8.03 B | CPU | 4 |  tg128 | 10.29 ± 1.02 |
```

`llama-bench` の値は `llama-server` のAPI経由の値より高く出る(tg128 10.29 vs 9.21)。計測方法が違う値同士を比べると差が歪む。

### 6.6 4節との違い

4節(4 vCPU Xeon @ 2.10GHz)では「生成 約+47%、プロンプト処理 約2.9倍でmagnitudeが速い」だったが、ローカルPCで同条件・同じリクエストにすると「生成はllama.cppが約13%速い、プロンプト処理はmagnitudeが約26%速い」となった。

- 4節の比較は計測方法(llama-bench vs API)とプロンプト長(512 vs 約1,050)が揃っていなかった。
- CPUも異なる。
- magnitudeのバージョン差(7e00001 vs 2899bc4)は原因ではないことを確認した。
- 4節の環境で同じ方法(両方API経由)で測り直していないため、差のうちどれだけが計測方法で、どれだけがCPUの違いによるかは切り分けていない。

### 6.7 prefix cache の挙動

4節の「同じプロンプトを2回送ると2回目以降 `cache_n` が効いて `prompt_n` が1まで落ちる」は、ローカルのmagnitudeでは再現しなかった。同一プロンプトを3回連続で送っても、2899bc4・7e00001とも3回とも `prompt_n: 33, cache_n: 0` だった(`local/09`〜`11-*.json`)。同じ挙動(`prompt_n: 1, cache_n: 32`)は llama-server 側で見られた(`local/12`〜`13-*.json`)。

### 6.8 公式インストーラ

ローカルPCからは `https://magnitude.dev/install.sh` に到達できた(HTTP 200)。中身を読んだところ、CLIのみのインストールは `~/.magnitude` 以下に展開し、デスクトップ版は sudo を要求する作りだった。今回の検証はソースビルドで足りるため、実行はしていない。

## まとめ(ローカル検証後)

- issue #270(UNLICENSED表記)は2026-11-26にクローズ済みで、メンテナがルートのApache-2.0が全コードに適用されると回答。現在のマニフェストもApache-2.0(補助用4クレートはlicenseフィールドなし)。
- 3つのモデル非互換(tied embedding / 古いトークナイザ / rope_freqs)はローカルPCでも同じメッセージで再現し、llama.cppでは3つともロードできる。
- 初回ロードはカーネルの自動チューニングで約110秒かかるが、キャッシュがあれば2回目は8.61秒。
- 同じCPU(4コア固定)・同じHTTPリクエストで比べると、生成速度はllama.cppが速く(9.21 vs 8.12 t/s)、プロンプト処理速度はmagnitudeが速い(54.99 vs 43.51 t/s)。
