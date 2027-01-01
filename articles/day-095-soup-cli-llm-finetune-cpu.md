---
title: "単一YAMLでLLMファインチューニングを完結させるCLI「Soup」をGPU無しで動かしてみた"
emoji: "🍲"
type: "tech"
topics: ["ai", "llm", "python", "finetuning", "machinelearning"]
published: false
---

## 要約

- GitHub Trending Pythonで11,000star超(本日+36star)の[`MakazhanAlpamys/Soup`](https://github.com/MakazhanAlpamys/Soup)(Apache-2.0)を実際に動かした。YAML1ファイルの設定だけでSFT/DPO/GRPO等のLLMファインチューニングを実行できるCLIで、目玉機能は「Layer Streaming」(凍結したベースモデルの層をGPUへ1層ずつ流し込み、VRAMに乗らない大きいモデルも学習可能にする)。
- GPU無し・有料APIキー無しの環境で、`soup quickstart`によるSFTのCPUスモークテストを実行し、TinyLlama-1.1BのLoRA学習が実際に完走した(`train_loss: 2.559`)。さらに同じモデル・同じCLIコマンドで`task`だけを書き換え、DPO(`train_loss: 0.6914`)・GRPO(`rewards/accuracy_reward/mean: 0.4375`)への切り替えも確認した。
- 4bit量子化を明示してもCPUでは`Warning: 4bit quantization is not supported on CPU. Switching to quantization: none.`という警告とともに自動で無効化されることを実機で確認した。GPU専用のLayer Streaming機能もCPU環境で設定だけは通り、実際に動作したが、通常学習の約4.2倍遅くなった。GPUが無いためREADME本来の主張(RTX 3050・4GBでLlama-3.1-8Bを119.6 tok/s)そのものは検証できていない。

## きっかけ

本チャレンジでは毎日、海外で話題になっているAI関連のOSS・論文を実際に動かして検証している。
今回選んだ`Soup`は2026-10-02分のbacklogで初めて候補に挙がっていたが、その時点では「見出し機能の
検証にはCUDA GPUが前提で、クラウドRoutine環境には無い」という理由で見送られていた。本日の
リサーチPRで、このツールが本日のGitHub Trending Pythonに再浮上(本日+36star)した際、READMEを
読み直したところ「全ての学習タスクはCPUでテストでき、量子化は自動で無効化される」という
一文が見つかり、GPUが無い環境でも6時間以内に意味のある検証ができると判断して選定した。

本チャレンジではまだ「LLMファインチューニングCLI」というテーマを扱っておらず、切り口としても
新しかった。

## 葛藤・失敗

最初の戸惑いは、README本来の目玉である「RTX 3050 Laptop(4GB)でLlama-3.1-8Bを119.6 tok/sで
ファインチューニング」という主張を、GPUが無い今回の環境ではどう扱うかだった。この数値をそのまま
記事に書くと、自分で確認していないことを確認したかのように見せてしまう。今回の環境の制約
(クラウドRoutine環境にGPUが無い)によるものであり、本来ならローカル検証にエスカレーションすべき
内容だが、幸いSoupには「CPUでも全タスクがテストできる」という、GPU前提の主張とは別の、
それ自体で完結した検証可能な主張があった。そこで記事の主役は後者に絞り、前者は「検証できなかった
こと」として正直に書くことにした。

次に迷ったのは、READMEの「量子化は自動で無効化される」という一文をどう確かめるかだった。
`soup quickstart`が生成するconfigは最初から`quantization: "none"`になっていて、これでは
「最初から量子化を使っていないだけ」で「自動で無効化された」ことの証明にならない。そこで、
生成されたconfigを複製し、あえて`quantization: "4bit"`を指定したconfigを自分で作り、同じCPU環境で
学習させてみることにした。最初は値の名前を`nf4`と書いてPydanticのバリデーションエラーで弾かれ、
ツールが受け付ける正式な値は`4bit`だと分かった。これを指定し直してようやく、ツールが実際に
警告を出して`none`へ切り替える場面を自分の目で見ることができた。

GRPOの検証でも小さくつまずいた。`reward_fn: accuracy`という組み込みの検証可能報酬を使うには、
データの中に「正解」を埋め込む必要があるが、最初に作った`{"prompt": ..., "answer": ...}`という
素朴なJSONは「どのフォーマットか判別できない」とエラーになった。ドキュメントを読むと、
`accuracy`報酬はShareGPT形式の会話データの中で、最後のassistant発言の`####`以降を正解として
読み取る仕様だった。データを`{"conversations": [{"from": "human", ...}, {"from": "gpt", "value": "#### 4"}]}`
という形に書き直すと、設定の検証(`--dry-run`)が通り、学習も実行できた。

## やったこと

```bash
# 1. 導入(CPUのみ・APIキー不要)
python3 -m venv .venv
.venv/bin/pip install "soup-cli[train]"
.venv/bin/soup doctor
```

```
╭──────────────────────────────────── GPU ─────────────────────────────────────╮
│ Backend:  CPU only                                                           │
│ Warning:  Training will be slow without GPU.                                 │
╰──────────────────────────────────────────────────────────────────────────────╯
All checks passed! Your environment is ready.
```

### SFT(README記載のCPUスモークテスト)

```bash
.venv/bin/soup quickstart -y -o quickstart_run
```

`soup quickstart`は、サンプルデータの生成・config生成・学習実行までを1コマンドで行う、
ツール自身が用意したスモークテストコマンドだ。

```
╭─────────────────────────────── Training Setup ───────────────────────────────╮
│ Device:  CPU (no GPU detected)                                               │
│ Model:   TinyLlama/TinyLlama-1.1B-Chat-v1.0                                  │
│ Task:    sft                                                                 │
│ LoRA:    r=16, alpha=32                                                      │
│ Quant:   none                                                                │
╰──────────────────────────────────────────────────────────────────────────────╯
LoRA applied: 2,252,800 trainable / 1,102,301,184 total (0.20%)
...
{'eval_loss': '2.629', 'eval_mean_token_accuracy': '0.6215', 'epoch': '1'}
{'train_runtime': '6.343', 'train_loss': '2.559', 'epoch': '1'}
```

CPUのみでTinyLlama-1.1BのLoRA SFTが5ステップ実際に完走した。学習本体は6.3秒(モデルダウンロード
込みの壁時計時間は24秒)。

### 量子化の自動無効化

```yaml
# my_sft.yaml(quickstart configを複製し quantization だけ 4bit に書き換え)
training:
  quantization: "4bit"
```

```bash
.venv/bin/soup train -c my_sft.yaml -y
```

```
Warning: 4bit quantization is not supported on CPU. Switching to quantization:
none.
╭─────────────────────────────── Training Setup ───────────────────────────────╮
│ Quant:   none                                                                │
╰──────────────────────────────────────────────────────────────────────────────╯
...
{'train_runtime': '6.67', 'train_loss': '2.559', 'epoch': '1'}
```

4bitを明示してもCPUでは警告の上で自動的に`none`へ切り替わり、エラー無く完走した。
README記載の挙動を実機で確認できた。

### DPOへのタスク切り替え

自作の12件のプロンプト/chosen/rejectedペアを用意し、`task: dpo`に切り替えて同じTinyLlama-1.1Bを
学習した。

```yaml
task: dpo
data:
  format: dpo
training:
  quantization: "4bit"   # 同じくCPUでは自動でnoneに無効化される
  dpo_beta: 0.1
```

```bash
.venv/bin/soup train -c my_dpo.yaml -y
```

```
Warning: 4bit quantization is not supported on CPU. Switching to quantization: none.
Loaded: 10 train samples
...
{'eval_loss': '0.6855', 'eval_rewards/accuracies': '0.5', 'epoch': '1'}
{'train_runtime': '6.945', 'train_loss': '0.6914', 'epoch': '1'}
```

3ステップで完走した。`eval_rewards/accuracies: 0.5`は、DPO向けに事前調整されていない汎用の
小型ベースモデルがchosen/rejectedをまだ区別できていない初期状態を示しており、1エポック・
10サンプルという規模では妥当な値だ。

### GRPOへのタスク切り替え

算数の一問一答8件をShareGPT形式(正解を`#### 4`のように末尾に埋め込み)で用意し、
`task: grpo`・`reward_fn: accuracy`(組み込みの検証可能報酬)に切り替えた。

```yaml
task: grpo
data:
  format: sharegpt
training:
  num_generations: 2
  reward_fn: "accuracy"
```

```bash
.venv/bin/soup train -c my_grpo.yaml -y --dry-run   # まずconfig検証のみ
```

```
Data OK: 8 train samples
Config valid. Ready to train!
```

```bash
.venv/bin/soup train -c my_grpo.yaml -y             # 実学習
```

```
Using built-in reward function: accuracy
Warning: GRPO on CPU is experimental. trl's GRPOTrainer may produce empty
generations on CPU, causing tensor size errors. A CUDA GPU is recommended.
...
{'train_loss': '0.1679', 'rewards/accuracy_reward/mean': '0.4375', 'epoch': '1'}
```

ツール自身が「GRPO on CPUは実験的機能で、空の生成によるtensorサイズエラーが起こりうる」と
警告を出していたが、今回の8件・2世代・1エポックという小規模設定ではエラーは発生せず完走した。
学習前のTinyLlama-1.1Bの正解率(`rewards/accuracy_reward/mean`)は0.4375で、1桁〜2桁の
四則演算でも半分強しか正解していない。

SFT・DPO・GRPOのいずれも、コマンド自体は`soup train -c <file> -y`のまま、YAMLの`task`と
関連パラメータを書き換えるだけで切り替えられることを確認できた。

### Layer Streaming(GPU前提の機能をCPUで動かすと何が起こるか)

README最大の主張である「RTX 3050 Laptop(4GB)でLlama-3.1-8Bを119.6 tok/sで学習」という
数値そのものはGPUが無いため検証できない。代わりに、`training.stream_layers: true`をCPU環境で
指定した場合に何が起こるかを確認した。

```yaml
training:
  batch_size: 1   # stream_layers指定時は batch_size: auto が使えない
  stream_layers: true
```

`batch_size: auto`のままでは設定検証の時点で拒否された:

```
Config validation error:
  training.stream_layers cannot use batch_size='auto': the probe sizes a
RESIDENT model, which a streaming run never loads. Set a concrete batch_size -
the pre-flight predicts peak VRAM for it and refuses the run if it will not fit.
```

`batch_size: 1`に固定すると検証が通り、実際に学習も最後まで完走した。GPUが存在しないにも
かかわらずLayer Streamingの機構自体は動作し、「tier ram」(同一ホストのRAM経由)というモードで
理論上のVRAM見積もりまで表示した。

```
╭─────────────────────────── training.stream_layers ───────────────────────────╮
│ Layer streaming BETA — arch llama, tier ram                                  │
│   base store   4.40 GB across 22 layers (pinned)                             │
│   VRAM buffers 2 x 176 MB + 1 x 262 MB large-layer slot = 614 MB             │
│   peak VRAM    ~1.89 GB at batch 1 x seq 2048 (logits 0.92 GB)               │
╰──────────────────────────────────────────────────────────────────────────────╯
...
{'train_runtime': '27.94', 'train_loss': '2.54', 'epoch': '1'}
```

同一モデル・同一データ・同一5ステップで比較すると、Layer Streaming OFF(通常のCPU学習)は
`train_runtime: 6.3〜6.67秒`、ONは`27.94秒`で約4.2倍遅かった。これは「VRAMに乗らない巨大モデルを
GPUで学習可能にする」ための機構であり、CPU環境にはそもそもVRAM制約が存在しないため恩恵が無く、
層を1つずつストリーミングする往復コストだけが乗る、という理屈通りの結果だった。
表示された「peak VRAM ~1.89 GB」は実機のVRAM使用量を計測したものではなく、層数・隠れ次元・
batch/seq長から計算した理論見積もりである点に注意したい。

## 学び・気づき

実際に手を動かしてみて一番はっきりしたのは、「CPUで動く」ことと「GPU専用機能の効果が出る」
ことはまったく別の話だという当たり前の事実だった。Layer Streamingの機構自体はCPUでも拒否されず
動いたが、それは「VRAM制約を模した理論計算をしながら、層を律儀に読み書きし続ける」という
意味で動いただけで、本来の価値(4GBしか無いGPUで8Bモデルを学習可能にすること)は全く検証できて
いない。README記載の「RTX 3050で119.6 tok/s」という数値を裏取りなく引用していたら、この違いは
見えなかった。

もう一つの収穫は、「量子化は自動で無効化される」という一文のように、一見地味な安全装置の方が
CPU環境では検証しやすく、かつ実用上重要だという点だった。GPUを持たない読者が誤って
`quantization: "4bit"`を指定したconfigをそのまま流用しても、このツールはエラーで止めるのではなく
警告を出して走り続ける。この「失敗しない」設計は、派手な性能主張より地味だが、無料で今日から
触れる読者には実は一番役立つ情報だと感じた。

## 出典・ライセンス

- リポジトリ: https://github.com/MakazhanAlpamys/Soup
- ライセンス: Apache License 2.0(`pip show soup-cli`の`License-Expression: Apache-2.0`、および
  パッケージ同梱の`LICENSE`ファイルで確認)
- 検証に使ったモデル: [TinyLlama/TinyLlama-1.1B-Chat-v1.0](https://huggingface.co/TinyLlama/TinyLlama-1.1B-Chat-v1.0)(Apache-2.0)
- 検証に使ったデータはすべて自作(本記事中に掲載)。ツール本体のバージョンは `soup-cli 0.78.1`。
