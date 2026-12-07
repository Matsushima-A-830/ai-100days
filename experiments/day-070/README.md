# Day 070: Qwen4-35B-A3B をpipの標準ツールで動かそうとした結果と、動かす方法

対象: https://huggingface.co/Qwen/Qwen4-35B-A3B (Apache-2.0)
量子化版: https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF (Apache-2.0)

詳しい経緯・結果は [results.md](results.md) を参照。ここでは手元で再現するためのコマンドだけをまとめる。

## 前提

- Python 3.13、cmake、g++(llama-cpp-pythonがソースからビルドされる)。
- ネットワーク: `huggingface.co`(モデル取得)、`pypi.org`(pip install)、`github.com`(ソース確認用のgit clone)への到達が必要。
- ディスク: ダウンロードするGGUFファイルだけで約20GiB必要。

## 1. ダウンロード

```bash
python3 -m venv .venv-llm
.venv-llm/bin/pip install huggingface_hub
.venv-llm/bin/python3 download.py
```

`download.py` は `unsloth/Qwen4-35B-A3B-GGUF` の `UD-IQ1_S`(2分割、最小の完全版)を `model/` 配下にダウンロードする。
モデルファイル自体はこのリポジトリにはコミットしていない(約20GiB)。

## 2. llama-cpp-pythonのインストール

```bash
CMAKE_ARGS="-DGGML_NATIVE=ON" .venv-llm/bin/pip install llama-cpp-python
```

## 3. ロード・推論の実行(失敗を再現)

```bash
.venv-llm/bin/python3 run_inference.py model/UD-IQ1_S/Qwen4-35B-A3B-UD-IQ1_S-00001-of-00002.gguf 4096
```

`error loading model vocabulary: unknown pre-tokenizer type: 'qwen4'` で失敗する。詳細は [results.md](results.md) の4節。

## 4. 本家llama.cppの対応状況を確認(ソース)

```bash
git clone https://github.com/ggml-org/llama.cpp.git
grep -rn "qwen4exp\|\"qwen4\"" llama.cpp/src/*.cpp llama.cpp/src/*.h
# いつ入ったか
git -C llama.cpp log -S'tokenizer_pre == "qwen4"' --format='%h %cd %s' -- src/llama-vocab.cpp
```

## 5. (ローカル検証済み)本家ソースからビルドして推論する

```bash
cd llama.cpp
cmake -B build -DCMAKE_BUILD_TYPE=Release -DGGML_NATIVE=ON -DLLAMA_CURL=OFF
cmake --build build --config Release -j$(nproc)
# NVIDIA GPUがある場合
cmake -B build-cuda -DCMAKE_BUILD_TYPE=Release -DGGML_NATIVE=ON -DLLAMA_CURL=OFF -DGGML_CUDA=ON
cmake --build build-cuda --config Release -j$(nproc)

./build-cuda/bin/llama-cli -m <path-to>/Qwen4-35B-A3B-UD-IQ1_S-00001-of-00002.gguf \
  -c 4096 -t <threads> -st --temp 0.2 -n 1024 \
  -p "Write a Python function that checks whether a given integer is prime, and explain how it works in two sentences."
```

思考モードで出力が長くなるため、最終回答まで見るには `-n 200` では足りない(`-n 1024` で最終回答まで出た)。

## 6. (ローカル検証済み)pipで動かす: llama-cpp-pythonをgit mainからインストール

```bash
python3 -m venv .venv-giturl
CMAKE_ARGS="-DGGML_NATIVE=ON" .venv-giturl/bin/pip install git+https://github.com/abetlen/llama-cpp-python.git
.venv-giturl/bin/python3 run_inference.py model/UD-IQ1_S/Qwen4-35B-A3B-UD-IQ1_S-00001-of-00002.gguf 4096
```

バージョン表記は 0.3.38 のままだが、同梱llama.cppが新しく(`56354d960`)、`qwen4` pre-tokenizerに対応している。

## 7. (ローカル検証済み)パラメータ数の内訳

```bash
python3 -m venv .venv-gguf && .venv-gguf/bin/pip install ./llama.cpp/gguf-py
.venv-gguf/bin/python3 -I local/count_params.py model/UD-IQ1_S/*.gguf
```

## 8. (ローカル検証済み)`--n-cpu-moe` のスイープ

```bash
LLAMA_BENCH=llama.cpp/build-cuda/bin/llama-bench bash local/sweep.sh
# あるいは1コマンドで
llama.cpp/build-cuda/bin/llama-bench -m model/UD-IQ1_S/Qwen4-35B-A3B-UD-IQ1_S-00001-of-00002.gguf \
  -ngl 99 -ncmoe 0,10,20,30,41 -p 512 -n 128 -r 5 -t 8
```

結果と実行ログは [results.md](results.md) の6・7節と `local/` を参照。
