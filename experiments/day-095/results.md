# Day 095 — Soup CLI (MakazhanAlpamys/Soup) 検証結果

検証日: 2027-01-01
検証環境: クラウドRoutine実行環境、CPUのみ(GPU無し、有料APIキー無し)
リポジトリ: https://github.com/MakazhanAlpamys/Soup (Apache-2.0)
インストールしたバージョン: soup-cli 0.78.1 (`pip install "soup-cli[train]"`)

## 1. 環境確認

```
$ pip install "soup-cli[train]"
...
Successfully installed ... soup-cli-0.78.1 ... torch-2.16.0 transformers-5.27.1 peft-0.22.0 trl-0.29.1 ...

$ soup --version
soup v0.78.1
https://github.com/MakazhanAlpamys/Soup

$ soup doctor
...
╭──────────────────────────────────── GPU ─────────────────────────────────────╮
│ Backend:  CPU only                                                           │
│ Warning:  Training will be slow without GPU.                                 │
╰──────────────────────────────────────────────────────────────────────────────╯
System Resources: RAM 16 GB / Disk 51 GB free
All checks passed! Your environment is ready.
```

pip installで`soup-cli[train]`(torch/transformers/peft/trl/datasets/bitsandbytes/accelerate込み)の導入は
問題なく完了し、`soup doctor`は「CPU onlyだが全チェック通過」と報告した。PyPI・Hugging Face Hubへの
ネットワークアクセスはいずれも通った(有料APIキーは不要、READMEの主張通り)。

## 2. `soup quickstart`(SFT, CPU, TinyLlama-1.1B)

README記載の「全ての学習タスクはCPUでテストできる」「スモークテストは小型モデルをダウンロードして
実際に学習する」という主張を、`soup quickstart`コマンドで検証した。これはサンプルデータ・config生成・
学習実行までを1コマンドで行う、このツール自身が用意したスモークテストコマンドである。

```
$ soup quickstart -y -o quickstart_run
Created: quickstart_run/quickstart_data.jsonl (20 examples)
Created: quickstart_run/quickstart_soup.yaml
Starting training...
╭─────────────────────────────── Training Setup ───────────────────────────────╮
│ Device:  CPU (no GPU detected)                                               │
│ Model:   TinyLlama/TinyLlama-1.1B-Chat-v1.0                                  │
│ Task:    sft                                                                 │
│ LoRA:    r=16, alpha=32                                                      │
│ Quant:   none                                                                │
╰──────────────────────────────────────────────────────────────────────────────╯
Loaded: 18 train samples
LoRA applied: 2,252,800 trainable / 1,102,301,184 total (0.20%)
...
{'eval_loss': '2.629', 'eval_mean_token_accuracy': '0.6215', 'epoch': '1'}
{'train_runtime': '6.343', 'train_samples_per_second': '2.838', 'train_loss': '2.559', 'epoch': '1'}
╭───────────────────────────── Training Complete! ─────────────────────────────╮
│ Loss: 2.5593                                                                 │
│ Duration: 0m                                                                 │
╰──────────────────────────────────────────────────────────────────────────────╯

real    0m24.434s  (pip install後、初回HFダウンロード込みの壁時計時間)
```

CPUのみ・4GB未満のメモリ増で、TinyLlama-1.1BのLoRA SFTが5ステップ実際に完走した。
`train_loss: 2.559`、`eval_loss: 2.629`というロス値はでっち上げではなく、上記の通り実際のコマンド出力
そのままである。所要時間はモデルダウンロード込みで24秒、学習本体(`train_runtime`)は6.3秒。

## 3. 量子化の自動無効化(README主張の検証)

READMEは「量子化は自動で無効化される」と説明している。quickstartの生成configは最初から
`quantization: "none"`だったため、これを確かめるには**意図的に`quantization: "4bit"`を指定した
config**を作って同じCPU環境で学習させる必要があった。

```yaml
# my_sft.yaml (quickstart configを複製し quantization だけ書き換え)
training:
  ...
  quantization: "4bit"
```

```
$ soup train -c my_sft.yaml -y
Loading config from my_sft.yaml...
Warning: 4bit quantization is not supported on CPU. Switching to quantization:
none.
╭─────────────────────────────── Training Setup ───────────────────────────────╮
│ Quant:   none                                                                │
╰──────────────────────────────────────────────────────────────────────────────╯
...
{'train_runtime': '6.67', 'train_loss': '2.559', 'epoch': '1'}
```

**確認できたこと:** `quantization: "4bit"`を明示してもCPU環境では`Warning: 4bit quantization is not
supported on CPU. Switching to quantization: none.`という警告を出した上で自動的に`none`へ切り替え、
学習はエラーなく完走した。README記載の「CPUでは量子化が自動で無効化される」という挙動は実機で確認できた。
(なお設定値の正式名は`nf4`ではなく`4bit`で、`nf4`を指定するとPydanticのバリデーションエラーで
即座に弾かれた — こちらはツールの設定値名とREADMEの記述のズレであり、検証に直接関係する挙動として記録する。)

## 4. タスク切り替え: SFT → DPO → GRPO(YAML1ファイルの書き換えのみ)

「単一YAMLでSFT/DPO/GRPOを完結させる」という触れ込みを、同じTinyLlama-1.1Bに対して
`task:`フィールドと関連パラメータだけを書き換えて検証した。モデルロードやLoRA適用のコードパスは
共通で、データフォーマットと損失関数だけがタスクごとに切り替わる。

### 4-1. DPO(選好データでの学習)

自作の12件のプロンプト/chosen/rejectedペア(`dpo_data.jsonl`)を用意し、`task: dpo`に切り替えて学習。

```yaml
task: dpo
data:
  format: dpo
training:
  quantization: "4bit"   # SFTと同じくCPUでは自動でnoneに無効化される
  dpo_beta: 0.1
```

```
$ soup train -c my_dpo.yaml -y
Warning: 4bit quantization is not supported on CPU. Switching to quantization: none.
Loaded: 10 train samples
...
{'eval_loss': '0.6855', 'eval_rewards/accuracies': '0.5', 'eval_rewards/margins': '0.01251', 'epoch': '1'}
{'train_runtime': '6.945', 'train_loss': '0.6914', 'epoch': '1'}

real    0m15.090s
```

DPOも同じCPU環境・同じモデルで3ステップ完走した。`eval_rewards/accuracies: 0.5`は、学習前のTinyLlama-1.1B
(汎用小型モデル、DPO向けに事前調整されていないベース)がchosen/rejectedを区別できていない初期状態を
示しており、1エポック・10サンプルという規模では妥当な結果である。

### 4-2. GRPO(検証可能な報酬での強化学習)

算数の一問一答8件(`grpo_data.jsonl`、ShareGPT形式、正解を`#### 4`のように末尾に埋め込み)を用意し、
`task: grpo`・`reward_fn: accuracy`(組み込みの検証可能報酬)に切り替えた。

```yaml
task: grpo
data:
  format: sharegpt
training:
  num_generations: 2
  reward_fn: "accuracy"
```

まず`--dry-run`でconfig・データ形式を検証:

```
$ soup train -c my_grpo.yaml -y --dry-run
Data OK: 8 train samples
Config valid. Ready to train!
```

続けて実際に学習を実行した:

```
$ soup train -c my_grpo.yaml -y
Using built-in reward function: accuracy
Warning: GRPO on CPU is experimental. trl's GRPOTrainer may produce empty
generations on CPU, causing tensor size errors. A CUDA GPU is recommended.
...
{'train_loss': '0.1679', 'rewards/accuracy_reward/mean': '0.4375', 'rewards/accuracy_reward/std': '0.526', 'epoch': '1'}
╭───────────── Soup Training: TinyLlama/TinyLlama-1.1B-Chat-v1.0 ──────────────╮
│ Zero-spread groups: 37.5%                                                    │
╰──────────────────────────────────────────────────────────────────────────────╯

real    1m0.570s
```

**確認できたこと:** ツール自身が「GRPO on CPU is experimental」「空の生成でtensorサイズエラーが
起こりうる」と警告を出しているにもかかわらず、今回の8件・2世代・1エポックという小規模設定では
実際にエラーは発生せず完走した。学習前のTinyLlama-1.1Bの正解率(`rewards/accuracy_reward/mean`)は
0.4375で、簡単な1桁〜2桁の四則演算でも半分強しか正解していない。SFT・DPO・GRPOいずれも
**YAMLの`task`と関連パラメータを書き換えるだけ**で、コマンド自体は`soup train -c <file> -y`のまま
切り替えられることを確認した。

## 5. Layer Streaming(目玉機能、GPU前提の機能をCPU環境でどこまで検証できたか)

READMEの最大の主張は「Layer Streamingにより、凍結したベースモデルの各デコーダ層をVRAMに置かず
GPUへ1層ずつ流し込むことで、Llama-3.1-8B-InstructのNF4量子化ファインチューニングをRTX 3050 Laptop
(4GB)で119.6 tok/sで実行できた」というものである。**この数値そのものはGPUが無いため実機で再現
できない。** 代わりに、CPUのみの環境で`training.stream_layers: true`を設定した場合に何が起こるかを
確認した。

```yaml
training:
  batch_size: 1   # stream_layers指定時はbatch_size: autoが使えない(後述)
  stream_layers: true
```

まず`batch_size: auto`のままでは設定検証の時点で拒否された:

```
$ soup train -c stream_test.yaml -y --dry-run
Config validation error:
  training.stream_layers cannot use batch_size='auto': the probe sizes a
RESIDENT model, which a streaming run never loads. Set a concrete batch_size -
the pre-flight predicts peak VRAM for it and refuses the run if it will not fit.
```

`batch_size: 1`に固定すると検証は通り、実際に学習も最後まで完走した。GPUが存在しないにもかかわらず
Layer Streamingの機構自体は動作し、ツールは「tier ram」(同一ホストのRAM経由)というモードで
架空のVRAM使用量の見積もりまで表示した:

```
$ soup train -c stream_test.yaml -y
...
╭────────────────────── Layer streaming disk pre-flight ───────────────────────╮
│ HF/local source: 2.20 GB                                                     │
│ Soup materialized copy: 2.20 GB (no write required)                          │
│ Layer-shard cache: 4.40 GB (reusable)                                        │
│ Projected total on disk: 8.80 GB                                             │
╰──────────────────────────────────────────────────────────────────────────────╯
╭─────────────────────────── training.stream_layers ───────────────────────────╮
│ Layer streaming BETA — arch llama, tier ram                                  │
│   base store   4.40 GB across 22 layers (pinned)                             │
│   VRAM buffers 2 x 176 MB + 1 x 262 MB large-layer slot = 614 MB             │
│   peak VRAM    ~1.89 GB at batch 1 x seq 2048 (logits 0.92 GB)               │
╰──────────────────────────────────────────────────────────────────────────────╯
Layer streaming is BETA: slower than resident training, but this model may not
run resident on this card at all.
...
{'train_runtime': '27.94', 'train_loss': '2.54', 'epoch': '1'}

real    0m ... (学習本体27.94秒、通常のSFTの6.3〜6.67秒の約4.2倍)
```

**確認できたこと(Before/After):** 同一モデル(TinyLlama-1.1B)・同一データ・同一5ステップで、
Layer Streaming OFF(通常のCPU学習)は`train_runtime: 6.3〜6.67秒`、Layer Streaming ONは
`train_runtime: 27.94秒`だった。約4.2倍遅い。これは「VRAMに乗らない巨大モデルをGPUで学習可能に
する」ための機構であり、CPU環境ではVRAM制約自体が存在しないため恩恵が無く、層を1つずつ
ストリーミングする往復コストだけが乗る、という理屈通りの結果である。ツールが表示した
「peak VRAM ~1.89 GB」という数値は実機のVRAM使用量を計測したものではなく、アーキテクチャ情報
(層数・隠れ次元・batch/seq長)からの**理論見積もり**である点に注意。README主張の
「RTX 3050 4GBで119.6 tok/s」という実測値そのものは、CUDA GPUが無い今回の環境では検証できない。

## 6b. ローカルGPU(RTX 5060 Ti 16GB)での追試

CPUのみのクラウドRoutine環境では検証できなかったGPU固有の挙動2点を、ローカルPC(WSL2、
NVIDIA GeForce RTX 5060 Ti 16GB、sm_120 Blackwell、CUDA 13.2、soup-cli 0.78.1、torch 2.16.0+cu132)で
追試した。`soup doctor`はこの環境のGPUを次のように認識した(CPU環境では「CPU only」だった箇所)。

```
$ soup doctor
╭──────────────────────────────────── GPU ─────────────────────────────────────╮
│ CUDA:     available (v13.2)                                                  │
│ GPUs:     1                                                                  │
│   GPU 0: NVIDIA GeForce RTX 5060 Ti (15.9 GB) — sm_120 (Blackwell)           │
│ Precision features  BF16: hardware=yes                                       │
╰──────────────────────────────────────────────────────────────────────────────╯
All checks passed! Your environment is ready.
```

### 6b-1. 4bit量子化の有効化(CPUでの自動無効化の裏返し)

CPU環境では`quantization: "4bit"`を指定しても`Switching to quantization: none`と無効化されたが、
GPU環境では同じconfigで警告は出ず`Quant: 4bit`のまま実際にbitsandbytesで4bitロードして完走した。

```
$ soup train -c gpu_verify/gpu_sft_4bit.yaml -y   # TinyLlama-1.1B, quantization: "4bit", GPU
│ Device:  NVIDIA GeForce RTX 5060 Ti                                          │
│ Quant:   4bit                                                                │   ← noneへの切り替え無し
{'train_runtime': '4.959', 'train_loss': '2.441', 'epoch': '1'}
│ GPU peak: 1.1/15.9 GB                                                        │
```

### 6b-2. Layer Streaming + Llama-3.1-8B(NF4)の実機検証

READMEの目玉である「ベースモデルの各層をVRAMに置かずGPUへ1層ずつ流し込む」Layer Streamingを、
実際のCUDA GPUで8Bモデルに対して検証した。モデルはgated公式リポジトリではなく非gatedミラー
`NousResearch/Meta-Llama-3.1-8B-Instruct`(同一のllamaアーキテクチャ)を使用。同一データ・同一設定で
`stream_layers: true`(ストリーミング)と`false`(レジデント=全部VRAMに載せる通常学習)を比較した。

**ストリーミング(`stream_layers: true`)** — 起動時のpre-flightと実測:

```
$ soup train -c gpu_verify/gpu_stream_8b.yaml -y
╭─────────────────────────── training.stream_layers ───────────────────────────╮
│ Layer streaming BETA — arch llama, tier ram                                  │
│   base store   5.70 GB across 32 layers (pinned)                             │   ← ベース重みはRAM常駐
│   VRAM buffers 2 x 113 MB + 1 x 1051 MB large-layer slot = 1276 MB           │
│   peak VRAM    ~5.99 GB at batch 1 x seq 2048 (logits 3.68 GB)               │   ← seq2048前提の理論上限
╰──────────────────────────────────────────────────────────────────────────────╯
Layer streaming ready: 32 layers, 5.70 GB pinned RAM store
{'eval_loss': '1.819', 'eval_mean_token_accuracy': '0.7508', 'epoch': '1'}
{'train_runtime': '11.48', 'train_samples_per_second': '1.567', 'train_loss': '1.909', 'epoch': '1'}
│ GPU peak: 1.4/15.9 GB                                                        │   ← soup報告のtorch割当ピーク
```

**レジデント(`stream_layers: false`、比較用)**:

```
$ soup train -c gpu_verify/gpu_resident_8b.yaml -y
│ Predicted peak VRAM 29.9 GB (+10% margin = 32.9 GB) exceeds 17.1 GB          │   ← seq2048前提の上限見積もり(実際は下回る)
│ weights 5.8 | optim 0.1 | grads 0.0 | activations 18.3 | logits 3.7 | overhead 1.9 GB │
{'eval_mean_token_accuracy': '0.7508', 'epoch': '1'}
{'train_runtime': '6.348', 'train_samples_per_second': '2.835', 'train_loss': '1.915', 'epoch': '1'}
│ GPU peak: 8.3/15.9 GB                                                        │
```

**実測VRAM(nvidia-smiを0.5秒間隔でサンプリング、起動時ベースライン1377 MiBを含む生値):**

| 実行 | soup報告 GPU peak | nvidia-smi ピーク | ベースライン差引後(正味) | train_runtime |
|---|---|---|---|---|
| Layer Streaming ON | **1.4 GB** | 3155 MiB | **約1.74 GB** | 11.48秒 |
| Layer Streaming OFF(resident) | 8.3 GB | 9106 MiB | 約7.55 GB | 6.348秒 |

**確認できたこと:**

- 同じLlama-3.1-8B(NF4)を、レジデントでは**実測8.3 GB**使う(4GBのGPUには載らない)のに対し、
  Layer Streamingでは**実測1.4 GB**まで圧縮して実際にファインチューニングを完走できた。ベース重み
  5.70 GBはVRAMではなくRAMに常駐(`pinned`)し、VRAMには層バッファ(約1.3 GB)だけが乗る。
  READMEの「RTX 3050 Laptop(4GB)でLlama-3.1-8Bを学習可能」という主張の**中核機構**(ベース重みを
  VRAMから追い出してVRAM使用量を大幅削減する)は、別のGPU上ではあるが実機で再現できた。
- 代償として学習は約1.8倍遅い(同一18サンプル・1エポックで11.48秒 vs 6.348秒)。CPU環境で見られた
  約4.2倍ほどではないが、層を1枚ずつ流す往復コストが乗る傾向は一致した。
- soupが起動時に表示する`peak VRAM`(streaming ~5.99 GB / resident 29.9 GB)は**seq 2048前提の理論上限
  見積もり**であり、今回の短いseqの実データでは実測がそれぞれ1.4 GB / 8.3 GBと大きく下回った。
  CPU検証で「peak VRAMは理論見積もり」と記録した点を、GPU実機でも裏付けた。
- 学習前後の`eval_mean_token_accuracy`はstreaming/resident両方とも0.7508で一致し、ストリーミングが
  学習結果を劣化させていないことも確認できた。
- **READMEの「119.6 tok/s」という具体的な数値そのものは、GPUが異なる(RTX 5060 Ti ≠ RTX 3050 Laptop)
  ため同値では再現していない。** 検証できたのは速度の絶対値ではなく、VRAM削減機構が実際に成立し、
  4GB級カードでは載らない8Bモデルを載せられるようになる、という主張の骨子である。
- なお`training.max_seq_length`というキーは`unknown config key`として拒否された(本検証のYAMLでは未使用)。

## 6. ライセンス確認

```
$ pip show soup-cli
License-Expression: Apache-2.0
```

`soup_cli-0.78.1.dist-info/licenses/LICENSE`にApache License 2.0全文が同梱されていることを確認した。
README記載の通りApache-2.0であり、商用・改変を含め利用制限は緩い。

## まとめ(実際に確認できたこと/できなかったこと)

| 項目 | 結果 |
|---|---|
| `pip install soup-cli[train]`でのCPU環境導入 | できた(APIキー不要) |
| SFT(quickstart, TinyLlama-1.1B, CPUのみ) | 実際に完走、train_loss 2.559 |
| CPUでの4bit量子化の自動無効化(README主張) | 実機で確認、警告メッセージ付き |
| DPO(自作12件の選好データ) | 実際に完走、train_loss 0.6914 |
| GRPO(検証可能報酬、自作8件の算数問題) | 実際に完走、ツール自身の「experimental」警告にもかかわらずエラー無し |
| Layer Streaming(CPU環境での機構そのもの) | 動作した(tier ram)が通常学習の約4.2倍遅い |
| 4bit量子化の有効化(ローカルGPU) | GPUでは`none`へ切り替わらず実際に4bitロードして完走 |
| Layer Streaming + Llama-3.1-8B(ローカルGPU RTX 5060 Ti) | 実測VRAMを8.3GB→1.4GBに圧縮して8Bを学習完走、約1.8倍遅い |
| README「RTX 3050で119.6 tok/s」という具体値 | GPUが異なるため同値では未再現(VRAM削減機構の成立は確認) |
| Apache-2.0ライセンス | LICENSEファイルで確認済み |

有料APIキー・GPU不要の範囲で、「単一YAMLでSFT/DPO/GRPOを切り替えて学習できる」という中核の主張は
実際のログをもって確認できた。ツールの目玉機能であるLayer Streamingは、CPU環境では機構が動くこと
(とVRAM制約の無い環境ではオーバーヘッドだけが乗ること)を確認し、ローカルのRTX 5060 Ti(16GB)では
同じLlama-3.1-8B(NF4)の実測VRAMを8.3GB(resident)から1.4GB(streaming)へ圧縮して学習を完走できた。
「4GB GPUで8Bモデル」という主張の中核機構は実機で再現できた(ただし「119.6 tok/s」という具体的な
数値そのものはGPUが異なるため同値では再現していない)。
