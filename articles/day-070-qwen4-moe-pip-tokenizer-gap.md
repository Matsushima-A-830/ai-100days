---
title: "公開3日後のQwen4-35B-A3Bをpip一発で動かそうとしたら、トークナイザがまだ対応していなかった"
emoji: "🧩"
type: "tech"
topics: ["ai", "llm", "moe", "llamacpp", "huggingface"]
published: false
---

## 今日試したもの

[Qwen/Qwen4-35B-A3B](https://huggingface.co/Qwen/Qwen4-35B-A3B)。Qwen4世代になって初めて重みが公開されたモデルで、2026-12-04に公開されて以来、Hugging Face Modelsのトレンディングで1位になっている。

ライセンスはApache-2.0。全パラメータは35Bだが、1トークンあたり実際に使われるのはそのうちの一部(アクティブ3B相当)というMoE(Mixture of Experts)構成で、Gated DeltaNet(線形アテンション)とQwen Sparse Attentionを組み合わせたハイブリッドなアーキテクチャを採用し、ネイティブで1,048,576トークンという長いコンテキスト長を持つ。

筆者はこの「アクティブ3Bなら軽量に動くはず」という触れ込みを、有料APIキーなし・ローカル実行のみで確かめようとした。結果は、想定していた「動いたか/動かなかったか」とは別の種類の壁にぶつかった。

## やったこと

[Unsloth](https://huggingface.co/unsloth)が配布している量子化版GGUF([unsloth/Qwen4-35B-A3B-GGUF](https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF)、Apache-2.0継承)のうち、最も軽い完全版である`UD-IQ1_S`(2分割ファイル、合計約19.80GiB)をダウンロードした。

```bash
$ .venv-llm/bin/python3 download.py
downloading UD-IQ1_S/Qwen4-35B-A3B-UD-IQ1_S-00001-of-00002.gguf
done model/UD-IQ1_S/Qwen4-35B-A3B-UD-IQ1_S-00001-of-00002.gguf
downloading UD-IQ1_S/Qwen4-35B-A3B-UD-IQ1_S-00002-of-00002.gguf
done model/UD-IQ1_S/Qwen4-35B-A3B-UD-IQ1_S-00002-of-00002.gguf
```

ダウンロード自体は何の問題もなく完了した。実ファイルの合計サイズは21,272,334,624 bytes(≈19.80GiB)で、HTTPもディスクも問題なかった。

次に、GGUFをロードして推論するための最も標準的な手段である`llama-cpp-python`をpipでインストールした。

```bash
$ CMAKE_ARGS="-DGGML_NATIVE=ON" .venv-llm/bin/pip install llama-cpp-python
# ソースからビルドされ、正常終了
$ .venv-llm/bin/python3 -c "import llama_cpp; print(llama_cpp.__version__)"
0.3.38
```

2026-12-07時点でPyPIに公開されている最新版である。ビルドも正常に終わった。

## 動かなかった

ここまでは順調だったが、実際にモデルをロードしようとすると失敗した。

```
llama_model_loader: - kv  11:                       qwen4exp.block_count u32              = 41
llama_model_loader: - kv  19:                      qwen4exp.expert_count u32              = 256
llama_model_loader: - kv  20:                 qwen4exp.expert_used_count u32              = 8
llama_model_loader: - kv  51:                         tokenizer.ggml.pre str              = qwen4
print_info: file size   = 19.80 GiB (3.02 BPW)
llama_model_load: error loading model: error loading model vocabulary: unknown pre-tokenizer type: 'qwen4'
llama_model_load_from_file_impl: failed to load model
ValueError: Failed to load model from file: model/UD-IQ1_S/Qwen4-35B-A3B-UD-IQ1_S-00001-of-00002.gguf
```

メタデータの読み込みまでは成功している。GGUFファイル自体には、このモデルのアーキテクチャ名(`qwen4exp`)やMoE構成(256エキスパートのうち8個を同時使用)、pre-tokenizerの種類(`qwen4`)がきちんと書き込まれている。しかし、`llama-cpp-python`が同梱しているllama.cppの実装側が、この`qwen4`というpre-tokenizer名をまだ認識できず、トークナイザの初期化段階で止まってしまう。

実行中のメモリ使用量は1GB未満だった。つまりこれはメモリ不足による失敗ではない。GGUFファイル全体(約20GiB)をメモリに読み込む手前、トークナイザの初期化という早い段階でエラーになっている。

## 原因を切り込む: 本家にはもう対応コードがあった

「`llama-cpp-python`のビルドに失敗しただけでは」という可能性も考えたが、ビルド自体は正常終了している。問題はpipで配布されているバージョンが同梱しているllama.cpp本体のコードが、このモデルの公開(2026-12-04)に追従できていないことだと考え、llama.cpp本家のリポジトリを直接確認した。

```bash
$ git clone --depth 1 https://github.com/ggml-org/llama.cpp.git
$ grep -rn "qwen4exp\|\"qwen4\"" llama.cpp/src/*.cpp llama.cpp/src/*.h
src/llama-arch.cpp:50:    { LLM_ARCH_QWEN4EXP, "qwen4exp" },
src/llama-model.cpp:385:            return new llama_model_qwen4exp(params);
src/llama-vocab.cpp:2586:                    tokenizer_pre == "qwen4") {
```

`qwen4exp`というアーキテクチャ名と`qwen4`というpre-tokenizer名の両方に対応するコードが、llama.cpp本家のgit本流には既に存在していた。つまり「llama.cppというプロジェクト自体がQwen4に対応していない」わけではなく、「pipで配布されている安定版のパッケージが、公開3日というタイミングにまだ追従できていない」という、パッケージングのタイムラグが直接の原因だと確認できた。

ここで確認できたのはソースコード上に対応コードが存在することだけで、このソースを実際にビルドして動かすところまでは本検証では行っていない。「ビルドすれば動くはずだ」はまだ推測の段階であり、実際の応答内容・生成速度・メモリ使用量の計測はローカル環境での再検証が必要な状態で持ち越している。

## わかったこと

- Qwen4-35B-A3Bの量子化GGUF(最小構成、約19.8GiB)はAPIキーなしで問題なくダウンロードできる。Apache-2.0なので手元での実行自体に制約はない。
- しかし2026-12-07時点で`pip install llama-cpp-python`で入る最新版(0.3.38)は、公開からわずか3日のモデルの新アーキテクチャ`qwen4exp`・pre-tokenizer`qwen4`をまだ認識できず、ロードの時点で失敗する。
- この失敗はメモリやディスクの不足ではなく、ツールの対応状況によるもので、llama.cpp本家のソースには既に対応コードが入っていることをソースコード上で確認できた。

話題になったばかりの最新モデルを試すときは、「ツールが対応しているはず」という前提そのものが崩れることがある、という当たり前だが見落としがちな点を、実際に手を動かして再確認した形になった。

## 出典・ライセンス

- モデル: [Qwen/Qwen4-35B-A3B](https://huggingface.co/Qwen/Qwen4-35B-A3B)(Apache-2.0)
- 量子化版: [unsloth/Qwen4-35B-A3B-GGUF](https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF)(Apache-2.0)
- 推論ツール: [llama-cpp-python](https://github.com/abetlen/llama-cpp-python)(MIT) / [llama.cpp](https://github.com/ggml-org/llama.cpp)(MIT)
