# Day 070: Qwen4-35B-A3B(Qwen4世代初のオープンウェイトモデル)検証結果

対象: https://huggingface.co/Qwen/Qwen4-35B-A3B (Apache-2.0、2026-12-04公開)
量子化版: https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF (Unsloth Dynamic quant, Apache-2.0継承)

## 1. ライセンス確認

```bash
$ curl -s "https://huggingface.co/api/models/Qwen/Qwen4-35B-A3B" | python3 -c "
import json,sys; d=json.load(sys.stdin)
print('license:', d['cardData']['license'])
print('pipeline_tag:', d['pipeline_tag'])
"
license: apache-2.0
pipeline_tag: image-text-to-text
```

Apache-2.0。APIキー不要、ローカル(自分のマシン)での実行が許可されている。

## 2. 量子化モデルのダウンロード

有料APIキーなしで試せる前提に合わせ、Unsloth配布のGGUF量子化版のうち、**最も軽い完全版(2分割ファイル)である `UD-IQ1_S`** を選んだ(ファイルサイズが最小=本検証環境のディスク・メモリで最も通りやすい候補)。

```bash
$ python3 -m venv .venv-llm && .venv-llm/bin/pip install huggingface_hub
$ .venv-llm/bin/python3 download.py   # hf_hub_download で2ファイルを取得
downloading UD-IQ1_S/Qwen4-35B-A3B-UD-IQ1_S-00001-of-00002.gguf
done model/UD-IQ1_S/Qwen4-35B-A3B-UD-IQ1_S-00001-of-00002.gguf
downloading UD-IQ1_S/Qwen4-35B-A3B-UD-IQ1_S-00002-of-00002.gguf
done model/UD-IQ1_S/Qwen4-35B-A3B-UD-IQ1_S-00002-of-00002.gguf
```

実際にダウンロードできたファイル(2分割、合計):

| ファイル | サイズ |
|---|---|
| `Qwen4-35B-A3B-UD-IQ1_S-00001-of-00002.gguf` | 9,752,076,384 bytes (9.08 GiB) |
| `Qwen4-35B-A3B-UD-IQ1_S-00002-of-00002.gguf` | 11,520,258,240 bytes (10.73 GiB) |
| 合計 | 21,272,334,624 bytes (≈19.80 GiB) |

ダウンロードは問題なく完了した(2ファイルとも正常終了、`du -sh model` で合計サイズも一致)。

## 3. 推論環境の構築(pip install)

```bash
$ CMAKE_ARGS="-DGGML_NATIVE=ON" .venv-llm/bin/pip install llama-cpp-python
# cmakeでソースからビルドされ、正常終了(exit code 0)
$ .venv-llm/bin/python3 -c "import llama_cpp; print(llama_cpp.__version__)"
0.3.38
```

PyPI上の最新版(`0.3.38`、2026-12-07時点で最新)。ビルド自体は成功した。

## 4. モデルロードの実行結果(失敗)

`llama_cpp.Llama(model_path=..., n_ctx=4096, n_threads=4)` でモデルをロードしようとしたところ、**メタデータの読み込み自体は成功したが、トークナイザ初期化の時点でエラーになり、ロードは失敗した。**

実際のログ(抜粋、省略なし部分):

```
llama_model_loader: loaded meta data with 70 key-value pairs and 912 tensors
...
llama_model_loader: - kv  11:                       qwen4exp.block_count u32              = 41
llama_model_loader: - kv  12:                    qwen4exp.context_length u32              = 1048576
llama_model_loader: - kv  19:                      qwen4exp.expert_count u32              = 256
llama_model_loader: - kv  20:                 qwen4exp.expert_used_count u32              = 8
llama_model_loader: - kv  51:                         tokenizer.ggml.pre str              = qwen4
...
print_info: file format = GGUF V3 (latest)
print_info: file type   = IQ1_S - 1.5625 bpw
print_info: file size   = 19.80 GiB (3.02 BPW)
llama_model_load: error loading model: error loading model vocabulary: unknown pre-tokenizer type: 'qwen4'
llama_model_load_from_file_impl: failed to load model
Traceback (most recent call last):
  ...
ValueError: Failed to load model from file: model/UD-IQ1_S/Qwen4-35B-A3B-UD-IQ1_S-00001-of-00002.gguf
```

メタデータから分かったこと(実際にロガーが出力した値):

- アーキテクチャ名: `qwen4exp`(Gated DeltaNetベースのハイブリッド構成。41レイヤー、MoEエキスパート256個のうち8個を同時使用)
- 実ファイルの平均量子化幅: **3.02 bits/weight**(IQ1_Sという名前だが、Unsloth Dynamic量子化により重要なテンソルはq8_0/q5_K等で高精度に残され、平均は1.56bpwより高い3.02bpwになっている。実際のtensor種別構成: f32 335個, f16 1個, q8_0 112個, q4_K 158個, q5_K 160個, iq2_xxs 48個, iq2_xs 8個, iq1_s 48個, iq4_nl 2個, iq1_m 16個, bf16 24個)
- トークナイザのpre-tokenizerタイプ: `qwen4`(llama-cpp-pythonの現行リリースが未対応)

実行中のメモリ使用量は最大でも1GB未満(`free -h` で確認、ロードはトークナイザ初期化の早い段階で失敗したため、35Bパラメータ本体のテンソルはまだメモリに読み込まれていなかった)。失敗自体はメモリ不足ではなく、**ツール(llama-cpp-python)側が新しいpre-tokenizer名をまだ認識できないこと**が直接の原因(アーキテクチャ`qwen4exp`自体は対応済みだった。6節参照)。

## 5. 原因の切り込み: 本家llama.cppのソースでは対応済みと確認

pip配布のllama-cpp-python(0.3.38、同梱のllama.cpp本体)が未対応なだけで、llama.cpp本体のGitHub上の最新コードでは既に対応が入っているかを確認した。

```bash
$ git clone --depth 1 https://github.com/ggml-org/llama.cpp.git
$ grep -rn "qwen4exp\|\"qwen4\"" llama.cpp/src/*.cpp llama.cpp/src/*.h
src/llama-arch.cpp:50:    { LLM_ARCH_QWEN4EXP, "qwen4exp" },
src/llama-model.cpp:385:            return new llama_model_qwen4exp(params);
src/llama-vocab.cpp:2586:                    tokenizer_pre == "qwen4") {
(他、llama-graph.cpp / llama-kv-cache.cpp / llama-memory-hybrid-idx.cpp にもqwen4exp関連の実装あり)
```

ソースコード上に `qwen4exp` アーキテクチャと `qwen4` pre-tokenizerの対応コードが存在することを確認した。実際にビルドして動かした結果は7節に記録した。

## 6. (ローカル検証)原因の時系列: 足りなかったのは pre-tokenizer だけ

llama.cpp と llama-cpp-python の git 履歴を確認した(2026-12-07時点)。

```bash
$ git -C llama.cpp log --diff-filter=A --format='%h %cd %s' -- src/models/qwen4exp.cpp | tail -1
6c84c7d5d Thu Aug 27 21:32:31 2026 +0200 model: add Qwen3.8-Flash-Next (qwen4exp) (#27742)
$ git -C llama.cpp log -S'tokenizer_pre == "qwen4"' --format='%h %cd %s' -- src/llama-vocab.cpp
74e7f4465 Thu Dec 3 19:18:55 2026 +0100 model: qwen4 (#33626)
$ git -C llama-cpp-python ls-tree v0.3.38 vendor/llama.cpp
160000 commit f5e6915c28f10330885fcb9243a93ae98d3115ab	vendor/llama.cpp
$ git -C llama-cpp-python log -1 --format='%h %cd' v0.3.38
12b4de4 Mon Nov 23 01:16:50 2026 -0800
$ git -C llama-cpp-python log -3 --format='%h %cd %s' -- vendor/llama.cpp
c4efd1b Sun Dec 6 15:14:49 2026 -0800 feat: update llama.cpp to 56354d960 (#2486)
9dd4a28 Mon Nov 23 00:47:17 2026 -0800 feat: update llama.cpp to f5e6915c2 (#2438)
98c25a5 Sat Nov 21 15:40:43 2026 -0800 feat: update llama.cpp to afe77e18f (#2430)
$ git -C llama-cpp-python tag --contains c4efd1b
(出力なし = c4efd1b を含むリリースタグはまだ無い)
```

| 日付 | 出来事 |
|---|---|
| 2026-08-27 | llama.cpp に `qwen4exp` アーキテクチャ追加(#27742) |
| 2026-11-23 | llama-cpp-python v0.3.38 リリース(同梱 llama.cpp `f5e6915c2`) |
| 2026-12-03 | llama.cpp に `qwen4` pre-tokenizer 追加(#33626) |
| 2026-12-04 | Qwen4-35B-A3B 公開 |
| 2026-12-06 | llama-cpp-python の main が同梱 llama.cpp を `56354d960` に更新(バージョン表記は 0.3.38 のまま、未リリース) |

`qwen4exp` アーキテクチャは0.3.38より前から対応済みで、0.3.38に足りなかったのは `qwen4` pre-tokenizer だけだった。エラーメッセージ(`unknown pre-tokenizer type: 'qwen4'`)とも一致する。

## 7. (ローカル検証)ローカルPCでの再現と追加検証

### 7.1 環境

- CPU: AMD Ryzen 7 7700(8コア16スレッド)/ RAM 30GB(WSL2)
- GPU: NVIDIA GeForce RTX 5060 Ti 16GB(ドライバ 610.88、CUDA 12.8)/ アイドル時のVRAM使用量は他アプリで約3.9〜4.3GB
- Python 3.14.7
- ダウンロードしたファイルのサイズはRoutineの記録(2節)とバイト単位で一致した(9,752,076,384 / 11,520,258,240 bytes)。

### 7.2 pip版 llama-cpp-python 0.3.38 の失敗を再現

```bash
$ CMAKE_ARGS="-DGGML_NATIVE=ON" .venv-pip/bin/pip install llama-cpp-python
$ .venv-pip/bin/python3 -c "import llama_cpp; print(llama_cpp.__version__)"
0.3.38
$ .venv-pip/bin/python3 run_inference.py model/UD-IQ1_S/Qwen4-35B-A3B-UD-IQ1_S-00001-of-00002.gguf 4096
llama_model_loader: - kv  51:                         tokenizer.ggml.pre str              = qwen4
print_info: file size   = 19.80 GiB (3.02 BPW)
llama_model_load: error loading model: error loading model vocabulary: unknown pre-tokenizer type: 'qwen4'
ValueError: Failed to load model from file: model/UD-IQ1_S/Qwen4-35B-A3B-UD-IQ1_S-00001-of-00002.gguf
```

4節と同じエラーで失敗した(ログ: `local/01-pip-0.3.38-load-fail.log`)。ローカルPCでも再現する、ツール側の未対応による失敗である。

### 7.3 本家llama.cppをビルドして推論 → 動いた

llama.cpp `8387d233a`(2026-12-07、build b13063)をCPU版・CUDA版の両方でビルドした。

```bash
$ cmake -B build -DCMAKE_BUILD_TYPE=Release -DGGML_NATIVE=ON -DLLAMA_CURL=OFF
$ cmake --build build --config Release -j16
$ cmake -B build-cuda -DCMAKE_BUILD_TYPE=Release -DGGML_NATIVE=ON -DLLAMA_CURL=OFF -DGGML_CUDA=ON
$ cmake --build build-cuda --config Release -j16
# どちらも正常終了
```

CPU版(PRの再現手順どおり、`-n 200`):

```bash
$ /usr/bin/time -v ./build/bin/llama-cli -m model/UD-IQ1_S/Qwen4-35B-A3B-UD-IQ1_S-00001-of-00002.gguf \
    -c 4096 -t 16 -p "Write a Python function that checks whether a given integer is prime, and explain how it works in two sentences." \
    -n 200 -st --temp 0.2
[Start thinking]
The user wants a Python function to check primality, plus a two-sentence explanation. ...
(思考の途中で200トークンに到達し、最終回答の前で打ち切られた)
[ Prompt: 26.5 t/s | Generation: 4.8 t/s ]
	Elapsed (wall clock) time (h:mm:ss or m:ss): 0:45.57
	Maximum resident set size (kbytes): 11102464
```

CUDA版(最終回答まで出すため `-n 1024`、GPU配置は自動):

```bash
$ /usr/bin/time -v ./build-cuda/bin/llama-cli -m model/UD-IQ1_S/Qwen4-35B-A3B-UD-IQ1_S-00001-of-00002.gguf \
    -c 4096 -t 16 -p "(同じプロンプト)" -n 1024 -st --temp 0.2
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

>>> is_prime(97), is_prime(91)
(True, False)

[ Prompt: 44.5 t/s | Generation: 47.9 t/s ]
	Elapsed (wall clock) time (h:mm:ss or m:ss): 0:15.96
	Maximum resident set size (kbytes): 9937460
```

実行中のVRAM使用量のピークは13,048MiB(実行前のアイドル時は約3.9GB)。全文ログ: `local/02-upstream-cpu-llama-cli.log`、`local/03-upstream-cuda-llama-cli.log`。

生成された関数を実際に実行した:

```bash
$ python3 -c "(生成された is_prime をそのまま定義); print(is_prime(97), is_prime(91), [x for x in range(30) if is_prime(x)])"
True False [2, 3, 5, 7, 11, 13, 17, 19, 23, 29]
```

正しく動作した。

`llama-bench`(CUDA版、GPU配置は自動、3回平均):

```
| model                               |       size |  params | backend | ngl |  test |             t/s |
| qwen4exp 35B.A3B IQ1_S - 1.5625 bpw |  19.80 GiB | 56.38 B | CUDA    |  -1 | pp512 | 1980.66 ± 60.40 |
| qwen4exp 35B.A3B IQ1_S - 1.5625 bpw |  19.80 GiB | 56.38 B | CUDA    |  -1 | tg128 |    58.83 ± 8.41 |
build: 8387d233a (13063)
```

### 7.4 pipで動かす方法: llama-cpp-python を git main からインストール → 動いた

llama-cpp-python の main(`c4efd1b`、同梱llama.cpp `56354d960`)は6節のとおり `qwen4` pre-tokenizer を含む。git URL を指定してpipでインストールし、PRの `run_inference.py` を**無変更で**実行した。

```bash
$ CMAKE_ARGS="-DGGML_NATIVE=ON" .venv-giturl/bin/pip install git+https://github.com/abetlen/llama-cpp-python.git
  Running command git submodule update --init --recursive -q
Successfully installed ... llama_cpp_python-0.3.38 ...
$ .venv-giturl/bin/python3 run_inference.py model/UD-IQ1_S/Qwen4-35B-A3B-UD-IQ1_S-00001-of-00002.gguf 4096
LOAD_TIME_SEC=2.2
=== OUTPUT ===
(思考部分。max_tokens=200 のため最終回答の前で打ち切り)
=== STATS ===
PROMPT_TOKENS=44
COMPLETION_TOKENS=200
TOKENS_PER_SEC=13.07
```

ロード・推論ともに成功した(`n_threads=4`、GPUへのオフロードなし)。バージョン表記は 0.3.38 のままだが、中身は別物である点に注意。ログ: `local/05-pip-install-giturl-load.log`。

同じmainをローカルにcloneし、CUDAを有効にしてビルドした版でも同様に成功した(`LOAD_TIME_SEC=10.9`、`TOKENS_PER_SEC=9.69`、`offloaded 0/42 layers to GPU`)。ログ: `local/04-llama-cpp-python-gitmain-load.log`。2回の速度差(13.07 / 9.69 t/s)の原因は調べていない。

### 7.5 パラメータ数「56.38B」の内訳

`llama-bench` はパラメータ数を `56.38 B` と表示し、モデル名の「35B」と合わない。gguf-py でテンソルを集計した(スクリプト: `local/count_params.py`、出力: `local/06-param-breakdown.txt`)。

```
TOTAL 56.377 B
   33.018 B  routed experts (*_exps)
   20.480 B  other: per_layer_token_embd.weight
    0.755 B  blk other: attn_qkv_gate
    0.513 B  output/head
    0.509 B  token_embd
   ...(残りは合計約1.1B)
```

```
per_layer_token_embd.weight [128, 160003584] IQ4_NL 10.73 GiB   (00002-of-00002 のファイルに格納)
```

- 56.377 − 20.480 = 35.897B で、「35B」は `per_layer_token_embd` を除いた数と一致する(公式の数え方は確認していない。計算上の一致)。
- `per_layer_token_embd` は1億6000万行×128次元の巨大な表で、2つ目のGGUFファイル(11.5GB)の中身はほぼこの1テンソル。llama.cppのソース(`src/models/qwen4exp.cpp`)では「PLE n-gram hash embeddings」とコメントされ、`TENSOR_READ_LAZY` 指定で作成される。
- 全レイヤーをGPUにオフロードしても、この表はCPU側(mmap)に残る(ログ: `local/08-buffer-placement.log`)。

```
I add: tensor per_layer_token_embd.weight (size = 10986 MiB) lazy read enabled
I load_tensors: offloaded 42/42 layers to GPU
I load_tensors:   CPU_Mapped model buffer size =   272.81 MiB
I load_tensors:        CUDA0 model buffer size =  8552.77 MiB
I load_tensors:   CPU_Mapped model buffer size = 10986.57 MiB
I llama_kv_cache:      CUDA0 KV buffer size =    80.00 MiB
```

19.80GiBのモデルでもVRAM増加量が9,359MiB(7.6節)で済むのはこのためである。

### 7.6 `--n-cpu-moe`: エキスパートをCPUに置いたときのVRAMと速度

`llama-bench -ngl 99 -ncmoe N -p 512 -n 128 -t 8`。VRAM増加量は、実行中のピークから実行直前のVRAM使用量を引いた値(200ms間隔で `nvidia-smi` を記録、スクリプト: `local/sweep.sh`)。2回実行した(1回目 `-r 3`、2回目 `-r 5`)。

| `-ncmoe`(CPUに置くエキスパート層数 / 41) | VRAM増加量(1回目) | pp512 1回目 / 2回目 (t/s) | tg128 1回目 / 2回目 (t/s) |
|---|---|---|---|
| 0 | 9,359 MiB | 1056.99 ± 37.70 / 999.36 ± 39.50 | 54.99 ± 1.73 / 49.65 ± 20.09 |
| 10 | 7,842 MiB | 943.57 ± 21.95 / 799.19 ± 76.22 | 57.47 ± 26.87 / 53.72 ± 5.72 |
| 20 | 6,072 MiB | 851.45 ± 9.76 / 934.25 ± 50.88 | 34.08 ± 0.95 / 50.93 ± 16.03 |
| 30 | 4,375 MiB | 671.27 ± 25.76 / 874.64 ± 38.56 | 29.48 ± 7.41 / 34.55 ± 0.42 |
| 41(全エキスパートをCPU) | 2,391 MiB | 578.81 ± 21.02 / 678.02 ± 45.20 | 24.47 ± 5.07 / 27.80 ± 2.20 |
| 参考: `-ngl 0`(GPUオフロードなし、`-r 3`) | — | 315.25 ± 273.01 | 12.58 ± 1.06 |

1回目の生データ: `local/07-ncmoe-sweep-run1.csv`。

- 全エキスパートをCPUに置いても、VRAM増加量は約2.3GiBで、生成速度は24.47〜27.80 t/sだった。GPUオフロードなし(12.58 t/s)の約2倍。
- 途中の設定(10・20・30)は2回の実行で値が大きくぶれ(例: `-ncmoe 20` の tg128 が 34.08 と 50.93)、標準偏差も大きい。傾向として読めるのは両端の比較までとする。
- 7.3の自動配置(`-ngl -1`)の pp512 1980.66 t/s と、ここの `-ngl 99 -ncmoe 0`(約1000 t/s)の差の原因は調べていない。

## まとめ(実際に確認できたこと)

- Qwen4-35B-A3Bの量子化GGUF(最小構成のUD-IQ1_S、約19.8GiB、実測3.02bpw)はAPIキーなしで問題なくダウンロードできた。
- 2026-12-07時点でPyPIに公開されている最新の`llama-cpp-python`(0.3.38)は、pre-tokenizer`qwen4`を認識できず、モデルロードに失敗する(Routine環境・ローカルPCの両方で再現)。`qwen4exp`アーキテクチャ自体は0.3.38の同梱版でも対応済みで、足りないのはpre-tokenizerだけ。
- llama-cpp-pythonをgit mainからpipでインストールすれば(`pip install git+https://github.com/abetlen/llama-cpp-python.git`)、同じスクリプトが無変更で動く。
- 本家llama.cppをビルドすればCPUのみでも動作し(生成4.8 t/s)、RTX 5060 Ti 16GBでは生成47.9 t/s、最終回答の`is_prime`関数は実行して正しく動いた。
- `--n-cpu-moe 41` で全エキスパートをCPUに置いてもVRAM増加量は約2.3GiBで、生成24.47〜27.80 t/s(GPUオフロードなしの約2倍)。
- llama.cppが表示するパラメータ数56.38Bのうち20.48Bは、CPU側に遅延読み込みされる巨大な表`per_layer_token_embd`で、これを除くと35.90B。
