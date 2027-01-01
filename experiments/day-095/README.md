# Day 095 — Soup CLI(単一YAMLでLLMファインチューニングを完結させるCLI)

- 出典: https://github.com/MakazhanAlpamys/Soup (Apache-2.0)
- インストールしたバージョン: soup-cli 0.78.1
- 検証環境: CPUのみ(GPU無し)、有料APIキー無し

## 再現手順

```bash
cd experiments/day-095
python3 -m venv .venv
.venv/bin/pip install "soup-cli[train]"

# 環境チェック
.venv/bin/soup doctor

# 1) README記載のCPUスモークテストに相当するクイックスタート(SFT)
.venv/bin/soup quickstart -y -o quickstart_run

# 2) 量子化の自動無効化を確認する(4bitを明示してCPUで実行)
.venv/bin/soup train -c my_sft.yaml -y

# 3) DPOへのタスク切り替え(同じモデル、taskとdataだけ書き換え)
.venv/bin/soup train -c my_dpo.yaml -y

# 4) GRPOへのタスク切り替え(検証可能報酬 reward_fn: accuracy)
.venv/bin/soup train -c my_grpo.yaml -y --dry-run   # config検証のみ
.venv/bin/soup train -c my_grpo.yaml -y             # 実学習

# 5) Layer Streaming(GPU前提の機能をCPUで動かした場合の挙動)
.venv/bin/soup train -c stream_test.yaml -y
```

## ファイル

- `my_sft.yaml` / `my_dpo.yaml` / `my_grpo.yaml` / `stream_test.yaml` — 今回使った設定ファイル
- `dpo_data.jsonl` / `grpo_data.jsonl` — 自作の検証用データ(DPO選好ペア12件、GRPO算数問題8件)
- `quickstart_run/` — `soup quickstart`が生成したサンプルデータ・config(SFT用データ20件)
- `evidence/` — 各学習run終了後の`soup_run.json`(run ID・ベースモデルのHubコミットハッシュ・
  学習データのSHA256を記録した再現性用メタデータ)と`adapter_config.json`を保存したもの
  (学習済みLoRAアダプタ本体・トークナイザ等の大きいバイナリはリポジトリには含めていない)
- `train_*.txt` / `quickstart_log.txt` / `stream_layers_log.txt` — 各コマンドの実行ログそのまま
- `results.md` — 検証結果の詳細(実行ログ・数値入り)

`.venv/`および学習runの出力ディレクトリ(`*_output/`、LoRAアダプタのsafetensors等)はコミットしていない。

## 検証スコープ

1. `pip install soup-cli[train]`でのCPU環境導入確認
2. `soup quickstart`でのSFT実行(README記載のCPUスモークテスト相当)
3. 4bit量子化を明示した場合のCPUでの自動無効化(README主張の検証)
4. 同一モデル・同一CLIで`task: sft` → `task: dpo` → `task: grpo`への切り替え(YAML書き換えのみ)
5. Layer Streaming(GPU向け機能)をCPU環境で設定した場合の挙動とオーバーヘッド計測
6. ライセンス(Apache-2.0)の確認

GPUが無いため、README本来の主張である「RTX 3050 Laptop(4GB)でLlama-3.1-8Bを119.6 tok/sで
ファインチューニング」という数値そのものは、クラウドRoutine環境(GPU非搭載)では検証していない。

## ローカルGPUでの追試(`gpu_verify/`)

上記のうちGPU固有の挙動を、ローカルのCUDA GPU(NVIDIA GeForce RTX 5060 Ti 16GB、sm_120 Blackwell)で
追試した。結果は `results.md` の「6b. ローカルGPUでの追試」セクション、実行ログは `gpu_verify/*.txt`。

```bash
cd experiments/day-095   # .venv は上記手順で作成済み(soup-cli[train])
# 1) GPUでは quantization: "4bit" が none に切り替わらず有効化されることを確認
.venv/bin/soup train -c gpu_verify/gpu_sft_4bit.yaml -y            # TinyLlama-1.1B, 4bit, GPU

# 2) 目玉のLayer Streamingを Llama-3.1-8B(非gatedミラー)で検証(resident vs streaming)
.venv/bin/soup train -c gpu_verify/gpu_resident_8b.yaml -y         # stream_layers: false → GPU peak 8.3GB
.venv/bin/soup train -c gpu_verify/gpu_stream_8b.yaml -y           # stream_layers: true  → GPU peak 1.4GB
```

- `gpu_verify/*.yaml` の `data.train` / `output` パスは `/home/user/ai-100days/...` のプレースホルダなので、
  手元で実行する際は自分の絶対パスに置き換える(`data.train` は `quickstart_run/quickstart_data.jsonl`)。
- 8Bモデルは gated な公式リポジトリではなく非gatedミラー `NousResearch/Meta-Llama-3.1-8B-Instruct`
  (同一llamaアーキテクチャ)を使用。初回はモデル(約16GB)と、Layer Streaming用の層シャードキャッシュ
  (`~/.soup/layer-stream/`、約21GB)が作られる。
- VRAM実測には `nvidia-smi --query-gpu=memory.used` を0.5秒間隔でサンプリングした。
