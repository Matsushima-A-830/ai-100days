# Day 070: Qwen4-35B-A3B をpipの標準ツールで動かそうとした結果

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

## 4. 本家llama.cppの対応状況を確認(ソース確認のみ、ビルドはしていない)

```bash
git clone --depth 1 https://github.com/ggml-org/llama.cpp.git
grep -rn "qwen4exp\|\"qwen4\"" llama.cpp/src/*.cpp llama.cpp/src/*.h
```

`qwen4exp` アーキテクチャと `qwen4` pre-tokenizerの対応コードが存在することを確認できる。

## 5. (未検証・ローカルでの再現手順)本家ソースからビルドして実際に推論する

```bash
cd llama.cpp
cmake -B build -DCMAKE_BUILD_TYPE=Release -DGGML_NATIVE=ON -DLLAMA_CURL=OFF
cmake --build build --config Release -j$(nproc)
./build/bin/llama-cli -m <path-to>/Qwen4-35B-A3B-UD-IQ1_S-00001-of-00002.gguf \
  -c 4096 -t <threads> \
  -p "Write a Python function that checks whether a given integer is prime, and explain how it works in two sentences." \
  -n 200
```

応答内容・tokens/sec・メモリ使用量の実測はこのコマンドの実行結果待ち(ローカル検証が必要)。
