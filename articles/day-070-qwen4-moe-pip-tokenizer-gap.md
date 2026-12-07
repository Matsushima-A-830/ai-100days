---
title: "Qwen4-35B-A3B、pip版llama-cpp-pythonでは動かずgit版なら即動いた。VRAM 2.3GiBで24〜28t/s"
emoji: "🧩"
type: "tech"
topics: ["ai", "llm", "moe", "llamacpp", "huggingface"]
published: false
---

## 今日試したもの

[Qwen/Qwen4-35B-A3B](https://huggingface.co/Qwen/Qwen4-35B-A3B)。Qwen4世代になって初めて重みが公開されたモデルで、2026-12-04に公開されて以来、Hugging Face Modelsのトレンディングで1位になっている。

ライセンスはApache-2.0。全パラメータは35Bだが、1トークンあたり実際に使われるのはそのうちの一部(アクティブ3B相当)というMoE(Mixture of Experts)構成で、Gated DeltaNet(線形アテンション)とQwen Sparse Attentionを組み合わせたハイブリッドなアーキテクチャを採用し、ネイティブで1,048,576トークンという長いコンテキスト長を持つ。

筆者はこの「アクティブ3Bなら軽量に動くはず」という触れ込みを、有料APIキーなし・ローカル実行のみで確かめた。

結論を先に書く。

- `pip install llama-cpp-python` で入る最新リリース(0.3.38)では、トークナイザ未対応でロードに失敗する。
- `pip install git+https://github.com/abetlen/llama-cpp-python.git` でgitのmainから入れれば、同じスクリプトが無変更で動く。
- 本家llama.cppをビルドすると、RTX 5060 Ti 16GBで生成47.9 tokens/sec出た。
- `--n-cpu-moe` で全エキスパートをCPUに置いても、VRAM増加量は約2.3GiBで生成24〜28 tokens/secだった。

## 検証環境

- CPU: AMD Ryzen 7 7700(8コア16スレッド)、RAM 30GB(WSL2)
- GPU: NVIDIA GeForce RTX 5060 Ti 16GB(CUDA 12.8)
- Python 3.14.7

## 量子化モデルのダウンロード

[Unsloth](https://huggingface.co/unsloth)が配布している量子化版GGUF([unsloth/Qwen4-35B-A3B-GGUF](https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF)、Apache-2.0継承)のうち、最も軽い完全版である`UD-IQ1_S`(2分割ファイル、合計約19.80GiB)をダウンロードした。

```bash
$ .venv-llm/bin/python3 download.py
downloading UD-IQ1_S/Qwen4-35B-A3B-UD-IQ1_S-00001-of-00002.gguf
done model/UD-IQ1_S/Qwen4-35B-A3B-UD-IQ1_S-00001-of-00002.gguf
downloading UD-IQ1_S/Qwen4-35B-A3B-UD-IQ1_S-00002-of-00002.gguf
done model/UD-IQ1_S/Qwen4-35B-A3B-UD-IQ1_S-00002-of-00002.gguf
```

実ファイルの合計サイズは21,272,334,624 bytes(≈19.80GiB)で、ダウンロードは問題なく完了した。

## pipの最新リリースでは動かなかった

GGUFをPythonから動かす最も標準的な手段である`llama-cpp-python`をpipでインストールした。

```bash
$ CMAKE_ARGS="-DGGML_NATIVE=ON" .venv-pip/bin/pip install llama-cpp-python
$ .venv-pip/bin/python3 -c "import llama_cpp; print(llama_cpp.__version__)"
0.3.38
```

2026-12-07時点でPyPIに公開されている最新版である。ビルドは正常に終わったが、モデルをロードしようとすると失敗した。

```bash
$ .venv-pip/bin/python3 run_inference.py model/UD-IQ1_S/Qwen4-35B-A3B-UD-IQ1_S-00001-of-00002.gguf 4096
llama_model_loader: - kv  11:                       qwen4exp.block_count u32              = 41
llama_model_loader: - kv  19:                      qwen4exp.expert_count u32              = 256
llama_model_loader: - kv  20:                 qwen4exp.expert_used_count u32              = 8
llama_model_loader: - kv  51:                         tokenizer.ggml.pre str              = qwen4
print_info: file size   = 19.80 GiB (3.02 BPW)
llama_model_load: error loading model: error loading model vocabulary: unknown pre-tokenizer type: 'qwen4'
llama_model_load_from_file_impl: failed to load model
ValueError: Failed to load model from file: model/UD-IQ1_S/Qwen4-35B-A3B-UD-IQ1_S-00001-of-00002.gguf
```

メタデータの読み込みまでは成功している。アーキテクチャ名(`qwen4exp`)やMoE構成(256エキスパートのうち8個を同時使用)も読めているが、pre-tokenizerの種類`qwen4`を認識できず、トークナイザの初期化で止まる。実行中のメモリ使用量は1GB未満で、メモリ不足による失敗ではない。

## 原因: 足りなかったのはpre-tokenizerだけだった

llama.cpp本家と`llama-cpp-python`のgit履歴をたどると、原因が時系列ではっきりした。

```bash
$ git -C llama.cpp log --diff-filter=A --format='%h %cd %s' -- src/models/qwen4exp.cpp | tail -1
6c84c7d5d Thu Aug 27 21:32:31 2026 +0200 model: add Qwen3.8-Flash-Next (qwen4exp) (#27742)
$ git -C llama.cpp log -S'tokenizer_pre == "qwen4"' --format='%h %cd %s' -- src/llama-vocab.cpp
74e7f4465 Thu Dec 3 19:18:55 2026 +0100 model: qwen4 (#33626)
$ git -C llama-cpp-python ls-tree v0.3.38 vendor/llama.cpp
160000 commit f5e6915c28f10330885fcb9243a93ae98d3115ab	vendor/llama.cpp
$ git -C llama-cpp-python log -1 --format='%h %cd %s' -- vendor/llama.cpp
c4efd1b Sun Dec 6 15:14:49 2026 -0800 feat: update llama.cpp to 56354d960 (#2486)
$ git -C llama-cpp-python tag --contains c4efd1b
(出力なし)
```

| 日付 | 出来事 |
|---|---|
| 2026-08-27 | llama.cppに`qwen4exp`アーキテクチャが追加(#27742) |
| 2026-11-23 | llama-cpp-python 0.3.38 リリース(同梱llama.cppは`f5e6915c2`) |
| 2026-12-03 | llama.cppに`qwen4` pre-tokenizerが追加(#33626) |
| 2026-12-04 | Qwen4-35B-A3B 公開 |
| 2026-12-06 | llama-cpp-pythonのmainが同梱llama.cppを`56354d960`に更新(リリースはまだ) |

`qwen4exp`アーキテクチャ自体は8月から対応済みで、0.3.38に足りなかったのはモデル公開の前日に入った`qwen4` pre-tokenizerだけだった。そしてその対応は、llama-cpp-pythonのmainには12月6日に既に取り込まれている。

## pipのままでも、gitから入れれば動いた

そこで、PyPIのリリースではなくgitのmainを指定してpipでインストールした。

```bash
$ CMAKE_ARGS="-DGGML_NATIVE=ON" .venv-giturl/bin/pip install git+https://github.com/abetlen/llama-cpp-python.git
  Running command git submodule update --init --recursive -q
Successfully installed ... llama_cpp_python-0.3.38 ...
$ .venv-giturl/bin/python3 run_inference.py model/UD-IQ1_S/Qwen4-35B-A3B-UD-IQ1_S-00001-of-00002.gguf 4096
LOAD_TIME_SEC=2.2
=== STATS ===
PROMPT_TOKENS=44
COMPLETION_TOKENS=200
TOKENS_PER_SEC=13.07
```

失敗したのと同じスクリプトが、無変更でロード・推論まで通った(CPUのみ、4スレッド)。注意点として、バージョン表記はgit版でも`0.3.38`のままなので、`__version__`を見ても動く版かどうかは区別できない。

## 本家llama.cppをビルドして動かす

llama.cpp本家(`8387d233a`)をCPU版とCUDA版の両方でビルドした。

```bash
$ cmake -B build-cuda -DCMAKE_BUILD_TYPE=Release -DGGML_NATIVE=ON -DLLAMA_CURL=OFF -DGGML_CUDA=ON
$ cmake --build build-cuda --config Release -j16
$ ./build-cuda/bin/llama-cli -m model/UD-IQ1_S/Qwen4-35B-A3B-UD-IQ1_S-00001-of-00002.gguf \
    -c 4096 -t 16 -st --temp 0.2 -n 1024 \
    -p "Write a Python function that checks whether a given integer is prime, and explain how it works in two sentences."
[Start thinking]
...
[End thinking]

def is_prime(n):
    if n < 2:
        return False
    if n == 2:
        return True
    if n % 2 == 0:
        return False
    for i in range(3, int(n ** 0.5) + 1, 2):
        if n % i == 0:
            return False
    return True

The function rejects numbers below 2, then tests only odd divisors up to the square root of `n`, since any factor larger than √n would already have a smaller counterpart below it. If no divisor is found, the number is prime.

[ Prompt: 44.5 t/s | Generation: 47.9 t/s ]
```

約20GiBのモデルが、16GBのGPUで生成47.9 tokens/secで動いた。生成された関数をそのまま実行すると、正しく動いた。

```bash
$ python3 -c "(生成された is_prime を定義); print(is_prime(97), is_prime(91), [x for x in range(30) if is_prime(x)])"
True False [2, 3, 5, 7, 11, 13, 17, 19, 23, 29]
```

GPUを使わないCPU版のビルドでも動作し、生成速度は4.8 tokens/secだった。ただし思考モードの出力が長く、`-n 200`では最終回答の前で打ち切られた。最終回答まで見るなら、出力トークン数の上限を1000程度に上げる必要がある。

## 「35B」なのに56.38Bと表示される理由

`llama-bench`を実行すると、パラメータ数が`56.38 B`と表示された。

```
| model                               |       size |  params | backend | ngl |  test |             t/s |
| qwen4exp 35B.A3B IQ1_S - 1.5625 bpw |  19.80 GiB | 56.38 B | CUDA    |  -1 | pp512 | 1980.66 ± 60.40 |
| qwen4exp 35B.A3B IQ1_S - 1.5625 bpw |  19.80 GiB | 56.38 B | CUDA    |  -1 | tg128 |    58.83 ± 8.41 |
```

モデル名の「35B」と合わないので、gguf-pyでテンソルを種類ごとに集計した。

```bash
$ .venv-gguf/bin/python3 -I count_params.py model/UD-IQ1_S/*.gguf
TOTAL 56.377 B
   33.018 B  routed experts (*_exps)
   20.480 B  other: per_layer_token_embd.weight
    0.755 B  blk other: attn_qkv_gate
    0.513 B  output/head
    0.509 B  token_embd
   ...
```

`per_layer_token_embd.weight`という1つのテンソルだけで20.48Bあり、これを除くと35.90Bで「35B」と一致する(公式の数え方は確認しておらず、計算上の一致である)。このテンソルは160,003,584行×128次元の表で、2つ目のGGUFファイル(11.5GB)の中身はほぼこれ1つだった。llama.cppのソースでは「PLE n-gram hash embeddings」とコメントされ、遅延読み込み(`TENSOR_READ_LAZY`)で扱われる。

実際、全レイヤーをGPUにオフロードしてもこの表はCPU側のmmapに残る。

```
I add: tensor per_layer_token_embd.weight (size = 10986 MiB) lazy read enabled
I load_tensors: offloaded 42/42 layers to GPU
I load_tensors:        CUDA0 model buffer size =  8552.77 MiB
I load_tensors:   CPU_Mapped model buffer size = 10986.57 MiB
I llama_kv_cache:      CUDA0 KV buffer size =    80.00 MiB
```

19.80GiBのモデルが16GBのGPUに収まったのは、この表がGPUに載らないためだった。

## エキスパートを全部CPUに置いたらどうなるか

MoEモデルは、エキスパート部分をCPU側に置いてVRAMを節約できる(llama.cppの`--n-cpu-moe`)。CPUに置くエキスパートの層数(全41層)を変えながら、VRAM増加量と速度を測った。VRAM増加量は、実行中のピークから実行直前の使用量を引いた値である。

```bash
$ llama-bench -m model/UD-IQ1_S/Qwen4-35B-A3B-UD-IQ1_S-00001-of-00002.gguf \
    -ngl 99 -ncmoe 0,10,20,30,41 -p 512 -n 128 -r 5 -t 8
```

| CPUに置いた層数 | VRAM増加量 | 生成 tg128 (t/s) 1回目 / 2回目 |
|---|---|---|
| 0(全部GPU) | 9,359 MiB | 54.99 / 49.65 |
| 20 | 6,072 MiB | 34.08 / 50.93 |
| 41(全部CPU) | 2,391 MiB | 24.47 / 27.80 |
| 参考: GPUオフロードなし(`-ngl 0`) | — | 12.58 |

全エキスパートをCPUに置いても、VRAM増加量は約2.3GiBで生成24〜28 tokens/secだった。GPUを使わない場合の約2倍である。8GBクラスのGPUでも実用的な速度で動かせる見込みが立つ数字で、「アクティブ3B」の軽さが効いている。

ただし途中の設定は2回の実行で値が大きくぶれた(20層で34.08と50.93)。この表から読み取れるのは、両端の比較までと考えている。

## わかったこと

- Qwen4-35B-A3Bの量子化GGUF(最小構成、約19.8GiB)はAPIキーなしでダウンロードでき、Apache-2.0なので手元での実行にも制約はない。
- `pip install llama-cpp-python`で入る最新リリース(0.3.38)は、`qwen4` pre-tokenizerを認識できずロードに失敗する。アーキテクチャ自体は対応済みで、足りないのはモデル公開の前日に本家へ入ったpre-tokenizer対応だけだった。
- `pip install git+https://github.com/abetlen/llama-cpp-python.git`でmainから入れれば動く。本家llama.cppをビルドすれば、16GBのGPUで生成47.9 tokens/sec出た。
- 表示上の56.38Bのうち20.48Bは、CPU側に遅延読み込みされる巨大な表で、GPUのメモリを消費しない。エキスパートまでCPUに置けば、VRAM約2.3GiBで生成24〜28 tokens/secだった。

公開直後のモデルが動かないとき、原因は「ツールが未対応」とひとまとめにされがちだが、git履歴をたどると「何が・いつ・どこまで」入っているかが具体的にわかる。今回はそれが、リリースを待たずにgitから入れれば動くという回避策につながった。

## 出典・ライセンス

- モデル: [Qwen/Qwen4-35B-A3B](https://huggingface.co/Qwen/Qwen4-35B-A3B)(Apache-2.0)
- 量子化版: [unsloth/Qwen4-35B-A3B-GGUF](https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF)(Apache-2.0)
- 推論ツール: [llama-cpp-python](https://github.com/abetlen/llama-cpp-python)(MIT) / [llama.cpp](https://github.com/ggml-org/llama.cpp)(MIT)
- llama.cppの`qwen4` pre-tokenizer対応: [ggml-org/llama.cpp#33626](https://github.com/ggml-org/llama.cpp/pull/33626)
- llama-cpp-pythonの同梱llama.cpp更新: [abetlen/llama-cpp-python#2486](https://github.com/abetlen/llama-cpp-python/pull/2486)
