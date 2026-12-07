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

実行中のメモリ使用量は最大でも1GB未満(`free -h` で確認、ロードはトークナイザ初期化の早い段階で失敗したため、35Bパラメータ本体のテンソルはまだメモリに読み込まれていなかった)。失敗自体はメモリ不足ではなく、**ツール(llama-cpp-python)側が新しいアーキテクチャ名・pre-tokenizer名をまだ認識できないこと**が直接の原因。

## 5. 原因の切り込み: 本家llama.cppのソースでは対応済みと確認(ビルド・実行はしていない)

pip配布のllama-cpp-python(0.3.38、同梱のllama.cpp本体)が未対応なだけで、llama.cpp本体のGitHub上の最新コードでは既に対応が入っているかを確認した。

```bash
$ git clone --depth 1 https://github.com/ggml-org/llama.cpp.git
$ grep -rn "qwen4exp\|\"qwen4\"" llama.cpp/src/*.cpp llama.cpp/src/*.h
src/llama-arch.cpp:50:    { LLM_ARCH_QWEN4EXP, "qwen4exp" },
src/llama-model.cpp:385:            return new llama_model_qwen4exp(params);
src/llama-vocab.cpp:2586:                    tokenizer_pre == "qwen4") {
(他、llama-graph.cpp / llama-kv-cache.cpp / llama-memory-hybrid-idx.cpp にもqwen4exp関連の実装あり)
```

確認できたのはソースコード上に `qwen4exp` アーキテクチャと `qwen4` pre-tokenizerの対応コードが存在することのみで、**このソースを実際にビルドして動かすところまでは本検証環境では実行していない**(下記「ローカル検証待ちの事項」参照)。つまり「pipで配布されている安定版のllama-cpp-pythonが、公開3日後の最新アーキテクチャにまだ追従できていない」というのが今回確定した事実で、「本家ソースをビルドすれば動くはず」は未検証の推測にとどまる。

## 6. ローカル検証待ちの事項(Routine環境の制約により未検証)

llama.cppを本家ソースからビルドして実際に推論を実行し、応答内容・トークン生成速度・メモリ使用量を計測する部分は、本Routine実行環境の制約により未検証。ローカル検証待ち。

再現手順:

```bash
git clone https://github.com/ggml-org/llama.cpp.git
cd llama.cpp
cmake -B build -DCMAKE_BUILD_TYPE=Release -DGGML_NATIVE=ON -DLLAMA_CURL=OFF
cmake --build build --config Release -j$(nproc)
./build/bin/llama-cli -m <path-to>/Qwen4-35B-A3B-UD-IQ1_S-00001-of-00002.gguf \
  -c 4096 -t <threads> -p "Write a Python function that checks whether a given integer is prime." -n 200
```

(モデルファイルはこのPRには含めていない。`experiments/day-070/download.py` で再取得できる。)

## まとめ(実際に確認できたこと)

- Qwen4-35B-A3Bの量子化GGUF(最小構成のUD-IQ1_S、約19.8GiB、実測3.02bpw)はAPIキーなしで問題なくダウンロードできた。
- 2026-12-07時点でPyPIに公開されている最新の`llama-cpp-python`(0.3.38)は、Qwen4世代の新アーキテクチャ`qwen4exp`・pre-tokenizer`qwen4`を認識できず、モデルロードに失敗する。
- この失敗はメモリ不足ではなく、ツール側の対応状況によるもので、llama.cpp本家のソースには対応コードが既に存在することをソースコード確認で突き止めた(ビルド実行は未検証)。
