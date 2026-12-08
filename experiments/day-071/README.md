# Day 071: magnitude vs llama.cpp(CPUのみ、Meta-Llama-3-8B-Instruct Q4_K_M)

対象: https://github.com/magnitudedev/magnitude (Apache-2.0)

詳しい経緯・結果は [results.md](results.md) を参照。ここでは手元で再現するためのコマンドだけをまとめる。

## 前提

- Rust(`rust-toolchain.toml`が1.91.1を指定、rustupがあれば自動取得される)、cmake、g++。
- ネットワーク: `github.com`(ソース取得)、`crates.io`/`index.crates.io`(cargo依存解決)、
  `huggingface.co`(モデル取得)への到達が必要。
- ディスク: 検証に使った`Meta-Llama-3-8B-Instruct-Q4_K_M.gguf`だけで約4.6GiB必要
  (途中で試して失敗したLlama-3.2-1B / TinyLlama-1.1B / Llama-3.1-8Bのダウンロード分は不要)。
- モデルファイル自体はこのリポジトリにはコミットしていない。

## 1. magnitudeをソースからビルド

```bash
git clone --depth 1 https://github.com/magnitudedev/magnitude.git
cd magnitude/inference
cargo build --release -p magnitude-engine-cli
# → inference/target/release/magnitude-engine (4コアCPU環境で約38分)
```

公式インストーラ(`curl -fsSL https://magnitude.dev/install.sh | sh`)はもっと速いが、
`magnitude.dev`への到達が必要。

## 2. llama.cppをソースからビルド(比較用ベースライン)

```bash
git clone --depth 1 https://github.com/ggml-org/llama.cpp.git
cd llama.cpp
cmake -B build -DCMAKE_BUILD_TYPE=Release -DGGML_NATIVE=ON -DLLAMA_CURL=OFF
cmake --build build --config Release --target llama-cli llama-bench -j$(nproc)
```

## 3. モデルの取得

**注意:** results.mdの3節にある通り、Llama-3.2-1B(tied embedding)・TinyLlama-1.1B(古いトークナイザ)・
Llama-3.1-8B(rope_freqsテンソル)はいずれもmagnitudeでロードに失敗する。以下のオリジナルの
Llama 3 8Bだけが今回の検証環境で動いた。

```bash
curl -fsSL -o Meta-Llama-3-8B-Instruct-Q4_K_M.gguf \
  "https://huggingface.co/bartowski/Meta-Llama-3-8B-Instruct-GGUF/resolve/main/Meta-Llama-3-8B-Instruct-Q4_K_M.gguf"
```

## 4. llama.cppのベンチマーク

```bash
./llama.cpp/build/bin/llama-bench -m Meta-Llama-3-8B-Instruct-Q4_K_M.gguf -t 4 -p 512 -n 128
```

## 5. magnitudeの起動とベンチマーク

```bash
mkdir -p cache
./magnitude/inference/target/release/magnitude-engine \
  --model Meta-Llama-3-8B-Instruct-Q4_K_M.gguf --device cpu --cache-dir cache \
  --output-capacity 256 --telemetry ""
# 初回ロードはカーネルの自動チューニングで約3分かかる。
# "magnitude-engine: serving http://127.0.0.1:8080/v1/chat/completions" が出たら準備完了。
```

別ターミナルで:

```bash
curl -s -X POST http://127.0.0.1:8080/v1/chat/completions -H "Content-Type: application/json" -d '{
  "model": "Meta-Llama-3-8B-Instruct-Q4_K_M",
  "messages": [{"role": "user", "content": "Write a short Python function that checks whether a given integer is prime, and explain how it works in two sentences."}],
  "max_tokens": 128, "temperature": 0.2, "stream": false
}' | python3 -m json.tool
```

レスポンスの`timings.predicted_per_second`(生成速度)・`timings.prompt_per_second`(プロンプト処理速度)
を読む。プロンプト処理速度を計測するときは、prefix cacheの影響を避けるため`messages`の内容を毎回変える
(ローカル検証ではmagnitudeで`cache_n`が効く挙動は確認できなかったが、llama-serverでは同一プロンプトの連投で`prompt_n`が1まで落ちた)。

## 6. (ローカル検証)同じHTTPリクエストで両エンジンを比べる

`llama-bench` とmagnitudeのAPI値を直接比べると計測方法が揃わないため、llama.cpp側も `llama-server` で起動し、
同じスクリプトで両方を測る。4コア条件は `taskset` で揃える(物理コアごとに1論理CPUを選ぶ。`lscpu -e=CPU,CORE` で確認)。

```bash
# llama-serverもビルドしておく
cmake --build llama.cpp/build --config Release --target llama-server -j$(nproc)

# magnitude(1回目はチューニングで約110秒、同じ --cache-dir なら2回目は約9秒)
taskset -c 0,2,4,6 ./magnitude/inference/target/release/magnitude-engine \
  --model Meta-Llama-3-8B-Instruct-Q4_K_M.gguf --device cpu --cache-dir cache \
  --output-capacity 256 --telemetry "" --port 8080
python3 local/bench_http.py 8080 4c-a     # 計測後にサーバーを止める

# llama.cpp
taskset -c 0,2,4,6 ./llama.cpp/build/bin/llama-server \
  -m Meta-Llama-3-8B-Instruct-Q4_K_M.gguf -t 4 -tb 4 -c 8192 -np 1 --port 8081
python3 local/bench_http.py 8081 4c-a
```

`bench_http.py` は生成(4節と同じプロンプト、`max_tokens: 128`)を3回、プロンプト処理(シード固定の単語列、約1,100トークン)を3回送り、
`timings` を JSON で出力する。第2引数のシードが同じなら、両エンジンに全く同じプロンプトが入る。
結果は [results.md](results.md) の6節。
