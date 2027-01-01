---
title: "単一YAMLでLLMファインチューニングを完結させるCLI「Soup」を試した — CPUでSFT/DPO/GRPO、ローカルGPUで8BのLayer Streaming"
emoji: "🍲"
type: "tech"
topics: ["ai", "llm", "python", "finetuning", "machinelearning"]
published: false
---

## 要約

- GitHub Trending Pythonで11,000star超(本日+36star)の[`MakazhanAlpamys/Soup`](https://github.com/MakazhanAlpamys/Soup)(Apache-2.0)を実際に動かした。YAML1ファイルの設定だけでSFT/DPO/GRPO等のLLMファインチューニングを実行できるCLIで、目玉機能は「Layer Streaming」(凍結したベースモデルの層をGPUへ1層ずつ流し込み、VRAMに乗らない大きいモデルも学習可能にする)。
- GPU無し・有料APIキー無しの環境で、`soup quickstart`によるSFTのCPUスモークテストを実行し、TinyLlama-1.1BのLoRA学習が実際に完走した(`train_loss: 2.559`)。さらに同じモデル・同じCLIコマンドで`task`だけを書き換え、DPO(`train_loss: 0.6914`)・GRPO(`rewards/accuracy_reward/mean: 0.4375`)への切り替えも確認した。
- 4bit量子化を明示してもCPUでは`Warning: 4bit quantization is not supported on CPU. Switching to quantization: none.`という警告とともに自動で無効化されること、同じconfigをローカルのGPU(RTX 5060 Ti 16GB)で走らせると今度は`none`へ切り替わらず実際に4bitロードして動くことを、両環境の実機で確認した。
- 目玉機能のLayer Streamingは、ローカルGPUで`NousResearch/Meta-Llama-3.1-8B-Instruct`(NF4)を使い検証した。通常学習(resident)が実測8.3GBのVRAMを使う(4GBのGPUには載らない)のに対し、Layer Streamingはベース重み5.70GBをRAMに常駐させVRAM使用量を実測1.4GBまで圧縮して、同じ8Bモデルの学習を完走した。README本来の主張「4GBのGPUでLlama-3.1-8Bを学習できる」の中核機構(ベース重みをVRAMから追い出す)は実機で再現できた。代償として学習は約1.8倍遅い。なお「119.6 tok/s」という具体的な数値そのものはGPUが異なる(RTX 5060 Ti ≠ RTX 3050 Laptop)ため同値では再現していない。

## きっかけ

本チャレンジでは毎日、海外で話題になっているAI関連のOSS・論文を実際に動かして検証している。
今回選んだ`Soup`は2026-10-02分のbacklogで初めて候補に挙がったツールで、本日のGitHub Trending Pythonに再浮上(本日+36star)したのをきっかけに改めて選んだ。
目玉機能のLayer StreamingこそCUDA GPUを前提とするが、READMEには「全ての学習タスクはCPUでテストでき、量子化は自動で無効化される」とも書かれていた。
CPUだけで確かめられるところを一通り押さえた上で、GPUが要る目玉機能はローカルPCのGPUで検証する、という段取りが立てられたのが決め手だった。

本チャレンジではまだ「LLMファインチューニングCLI」というテーマを扱っておらず、切り口としても
新しかった。

## 葛藤・失敗

最初の戸惑いは、READMEの目玉である「RTX 3050 Laptop(4GB)でLlama-3.1-8Bを119.6 tok/sでファインチューニング」という主張をどう扱うかだった。
この数値をそのまま記事に書けば、自分で確認していないことを確認したかのように見せてしまう。
一方でSoupには「CPUでも全タスクがテストできる」という、GPUを必要とせずそれ自体で完結した検証可能な主張もあった。
そこでまずGPUを使わず確かめられること(SFT/DPO/GRPOの完走、量子化の自動無効化)を一つずつ実機で押さえ、目玉のLayer StreamingそのものはローカルPCのRTX 5060 Ti(16GB)で検証する、という順序に決めた。
具体的な「119.6 tok/s」はカードが違えば同じ数値にはならないが、少なくとも「4GBに載らないモデルを載せられるようにする」という機構そのものが本当に成立するのかは、手元のGPUで確かめられる。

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

### Layer Streaming(目玉機能)を実際に検証する

Layer Streamingは、凍結したベースモデルの各デコーダ層をVRAMに常駐させず、学習時に1層ずつGPUへ流し込むことで、本来ならVRAMに載らない大きいモデルの学習を可能にする機構だ。
まずTinyLlama-1.1Bで`training.stream_layers: true`をCPU環境に指定してみると、機構自体は拒否されずに動いたものの、通常のCPU学習(6.3〜6.67秒)の約4.2倍にあたる27.94秒かかった。
CPUにはそもそもVRAM制約が存在しないため、層を1枚ずつ読み書きする往復コストだけが乗る、という理屈通りの結果で、この機能の本来の価値はここでは見えてこない。

そこで本来の土俵であるGPUで検証した。
ローカルPCのRTX 5060 Ti(16GB、sm_120 Blackwell)に同じsoup-cli 0.78.1を入れ、`soup doctor`がGPUを認識することを確認した。
まず前段として、CPUでは自動で`none`に無効化されていた`quantization: "4bit"`が、GPUでは`Quant: 4bit`のまま実際にbitsandbytesで4bitロードされて学習が走ることを確かめた(警告は出ない)。
その上で、READMEの主張に最も近い形として`NousResearch/Meta-Llama-3.1-8B-Instruct`(Llama-3.1-8Bの非gatedミラー、同一アーキテクチャ)をNF4で読み込み、`stream_layers`を`true`と`false`で切り替えて同じデータ・同じ設定を比較した。

Layer Streaming ON(`stream_layers: true`)では、起動時にベース重みの置き場と層バッファの内訳が表示される。

```
╭─────────────────────────── training.stream_layers ───────────────────────────╮
│ Layer streaming BETA — arch llama, tier ram                                  │
│   base store   5.70 GB across 32 layers (pinned)                             │   ← ベース重みはRAMに常駐
│   VRAM buffers 2 x 113 MB + 1 x 1051 MB large-layer slot = 1276 MB           │
│   peak VRAM    ~5.99 GB at batch 1 x seq 2048 (logits 3.68 GB)               │
╰──────────────────────────────────────────────────────────────────────────────╯
{'train_runtime': '11.48', 'train_loss': '1.909', 'epoch': '1'}
│ GPU peak: 1.4/15.9 GB                                                        │
```

Layer Streaming OFF(`stream_layers: false`、通常どおり全部をVRAMに載せるresident学習)では次のようになった。

```
{'train_runtime': '6.348', 'train_loss': '1.915', 'epoch': '1'}
│ GPU peak: 8.3/15.9 GB                                                        │
```

`nvidia-smi`を0.5秒間隔でサンプリングした実測値でも、同じ傾向が出た。

| 実行 | soup報告 GPU peak | nvidia-smi実測ピーク(ベースライン差引後) | train_runtime |
|---|---|---|---|
| Layer Streaming ON | 1.4 GB | 約1.74 GB | 11.48秒 |
| Layer Streaming OFF(resident) | 8.3 GB | 約7.55 GB | 6.348秒 |

同じLlama-3.1-8B(NF4)が、resident学習では実測8.3 GBのVRAMを必要とする(4GBのGPUには載らない)のに対し、Layer Streamingではベース重み5.70 GBをRAMに常駐させ、VRAMには層バッファ約1.3 GBだけを乗せることで、実測1.4 GBまで圧縮して学習を完走した。
READMEの「4GBのGPUでLlama-3.1-8Bを学習できる」という主張の中核機構が、別のGPU上ではあるが実機で確かに成立することを確認できた。
代償は速度で、同一18サンプル・1エポックでresidentの6.348秒に対しstreamingは11.48秒と約1.8倍遅い。
学習前後の`eval_mean_token_accuracy`はstreaming・resident両方とも0.7508で一致し、ストリーミングが学習結果そのものを劣化させているわけではないことも分かった。
一点注意したいのは、soupが起動時に出す`peak VRAM`(streaming ~5.99 GB、resident側は予測29.9 GB)はseq 2048を前提にした理論上の上限見積もりで、今回の短いseqの実データでは実測がそれぞれ1.4 GB・8.3 GBと大きく下回った点だ。
そして「119.6 tok/s」という具体的な数値そのものは、RTX 5060 TiとRTX 3050 Laptopという別のカードである以上、同じ値では再現していない。
再現できたのは速度の絶対値ではなく、VRAM使用量を大幅に削減して「載らないはずのモデルを載せる」という、この機能の骨子のほうである。

## 学び・気づき

実際に手を動かしてみて一番はっきりしたのは、「CPUで動く」ことと「GPU専用機能の効果が出る」ことはまったく別の話だという当たり前の事実だった。
Layer Streamingの機構はCPUでも拒否されずに動いたが、そこでは層を律儀に読み書きする往復コストが約4.2倍の遅さとして現れるだけで、本来の価値は見えてこない。
その価値——resident学習なら実測8.3 GBを要するLlama-3.1-8BをVRAM実測1.4 GBで学習可能にすること——は、ローカルのGPUに持っていって初めて数値として確認できた。
README記載の「RTX 3050で119.6 tok/s」という一文だけを裏取りなく引用していたら、「速度の数字」には目が行っても「どこで効く機構なのか」という肝心の部分は確かめられないままだったはずだ。

もう一つの収穫は、「量子化は自動で無効化される」という一文のように、一見地味な安全装置の方が
CPU環境では検証しやすく、かつ実用上重要だという点だった。GPUを持たない読者が誤って
`quantization: "4bit"`を指定したconfigをそのまま流用しても、このツールはエラーで止めるのではなく
警告を出して走り続ける。この「失敗しない」設計は、派手な性能主張より地味だが、無料で今日から
触れる読者には実は一番役立つ情報だと感じた。

## 出典・ライセンス

- リポジトリ: https://github.com/MakazhanAlpamys/Soup
- ライセンス: Apache License 2.0(`pip show soup-cli`の`License-Expression: Apache-2.0`、および
  パッケージ同梱の`LICENSE`ファイルで確認)
- 検証に使ったモデル: [TinyLlama/TinyLlama-1.1B-Chat-v1.0](https://huggingface.co/TinyLlama/TinyLlama-1.1B-Chat-v1.0)(Apache-2.0、CPUでのSFT/DPO/GRPO)、[NousResearch/Meta-Llama-3.1-8B-Instruct](https://huggingface.co/NousResearch/Meta-Llama-3.1-8B-Instruct)(Llama 3.1 Community License、ローカルGPUでのLayer Streaming検証)
- 検証に使ったデータはすべて自作(本記事中に掲載)。ツール本体のバージョンは `soup-cli 0.78.1`。
- ローカルGPU検証環境: NVIDIA GeForce RTX 5060 Ti(16GB、sm_120 Blackwell)、CUDA 13.2、torch 2.16.0+cu132。
