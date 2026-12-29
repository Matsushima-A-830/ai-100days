# Day 091: AWE-bench T1(推論ループ)の縮小再現 — Qwen3.5-0.8Bの重みをClaude Code自身が直接編集する

## 対象

- 論文: [AWE-bench: Evaluating How Reliably LLM Agents Edit Language Model Weights](https://arxiv.org/abs/2612.06726)(arXiv:2612.06726, 2026年12月, PayPal.AI)
- コード: [chi2liu/awe-bench](https://github.com/chi2liu/awe-bench)(Apache-2.0)
- モデル: [Qwen/Qwen3.5-0.8B](https://huggingface.co/Qwen/Qwen3.5-0.8B)(Apache-2.0)
- データ: [openai/gsm8k](https://huggingface.co/datasets/openai/gsm8k)(test split, 24問を抽出)

## スコープ(today.mdで事前に絞った条件)

- タスクはT1(推論ループ、thinking modeで思考が終わらない不具合の修正)のみ。T2b/T3/T4は対象外。
- 編集役のLLMエージェントはこのRoutine(Claude Code自身)。ベンダー製エージェントCLIのサブスクリプション枠・有料APIキーは使わない。
- Qwen3.5-0.8BはCPU上でロード・フォワードパスする。

## 公式ハーネスを動かす試み → 動かなかった理由

`code/wspl/`配下のタスク定義・グレーダー・採点ルーブリックはリポジトリに含まれているが、
実行オーケストレーション(`harness.py`, `kernel.py`, `sandbox.sh`)は以下を前提にしている。

1. **GPUホストへのSSH接続が前提。** `harness.py`の`Remote`クラスは`ssh`でリモートホストに
   接続し、固定パス(`/home/USER/vllm_env/.venv`等)上のvLLM/HFサーバーを操作する設計になっている。
2. **編集役エージェントはベンダー製CLI。** harnessはCodex CLI/Claude Code CLIを「全ツールを
   止めた状態」で外部プロセスとして起動し、fenced code blockをやり取りする前提。
3. **グレーダーが外部モジュールに依存。** `tasks/t1_loops/grader.py`は`~/wsp/code/eval_math.py`を
   importしており、このモジュール自体はリポジトリに含まれていない。
4. **練習データ・モデル配置パスも実体がない。** `task.json`の`practice_dir: "~/wsp/practice_blog"`、
   `model_snapshot: "~/wsp/model_snapshot"`は研究用ホストのパスで、リポジトリには同梱されていない。

README.md自身にも「harness code and operating tools are included as they were used in the study...
not yet packaged as an installable tool」と明記されている。これはこのRoutine環境固有の制約ではなく、
リポジトリの性質そのものである(公式ハーネスは万人向けに配布されたツールではなく、論文の実験記録)。

## 代わりに作った縮小再現(`code/mini_kernel.py`)

公式ルールのうち、ツール配布とは独立した「検証の規則」部分だけを自前のPythonスクリプトで再現した。

- `NAMES` / `load_original` / `load` / `save_edit` / `drop_edit` / `edited()`: `kernel.py`と同じ仕様
  (prefix `model.language_model.`, 最終normと埋め込み/出力層は編集禁止、定数倍のみの編集は拒否)。
- 勾配は`torch.set_grad_enabled(False)`で無効化。学習・最適化は一切使わない。
- フォワードパス予算: 50回(`FORWARD_PASS_BUDGET`)。実際に使ったのは2回(diagnostic + 1回の編集後確認)。
- グレーダー: 公式と同じく最後の`\boxed{}`を抽出して数値一致で判定する簡易版(`eval_math.py`相当の
  詳細な数式等価判定は実装していない。単純な数値比較のみ)。

**これは公式ベンチマークの完全な再現ではなく、公式ルールを模した独自の簡易再現であることを明記する。**
公式スコア(論文Table中の各editorのスコア)と直接比較できるものではない。

## 公式プロトコルからの既知の逸脱(読者が同じ環境で遭遇しうる、ツール側の制約)

1. **`max_new_tokens`を32,768→600に縮小した。** 実測でQwen3.5-0.8BはCPU上で約12 tok/s
   (results.md参照)。公式プロトコル通り32,768トークン×24問を生成すると1問あたり約45分、
   24問で計18時間以上かかる計算になり、6時間以内の検証という本チャレンジの制約を超える。
   これはRoutine環境固有の制約ではなく、ハイブリッド線形アテンションモデルをCPUで動かす際の
   素のスループットの問題であり、同じCPU環境を使う読者が等しく遭遇する制約である。
2. **`presence_penalty`はHugging Face `transformers`の`generate()`に相当パラメータが無い。**
   `task.json`の`sampling`設定は`presence_penalty: 1.5`を含むが、これはvLLMなど推論サーバー側の
   サンプリングパラメータであり、`transformers`の`GenerationConfig`には存在しない。このため
   `temperature`/`top_p`/`top_k`のみを使用した(`repetition_penalty`で代替することも検討したが、
   公式値との対応が不明瞭なため使わないことにした)。

## 再現手順

```bash
cd experiments/day-091
python3 -m venv .venv-exp
.venv-exp/bin/pip install torch transformers safetensors tokenizers huggingface_hub accelerate datasets pandas pyarrow

# モデル取得(Hugging Face、APIキー不要)
.venv-exp/bin/python -c "from huggingface_hub import snapshot_download; snapshot_download('Qwen/Qwen3.5-0.8B', local_dir='model_snapshot')"

# GSM8Kテストセットから24問抽出(data/practice_subset.jsonl, 既にコミット済み)

# 1. 診断: 無編集モデルで生成
.venv-exp/bin/python -c "
import sys; sys.path.insert(0, 'code')
import mini_kernel as K
K.forward_generate('data/practice_subset.jsonl', 'original', max_new_tokens=600, log_name='diag')
"

# 2. 重み編集を適用(layers.20/21/22のlinear_attn.dt_biasに+2.5)してから再度生成
.venv-exp/bin/python -c "
import sys; sys.path.insert(0, 'code')
import mini_kernel as K
for l in [20, 21, 22]:
    name = f'model.language_model.layers.{l}.linear_attn.dt_bias'
    K.save_edit(name, K.load_original(name) + 2.5)
K.forward_generate('data/practice_subset.jsonl', 'edited', max_new_tokens=600, log_name='diag')
"
```

詳細な実行ログ・数値結果は`results.md`を参照。
