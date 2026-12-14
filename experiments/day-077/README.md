# Day 077 — PraisonAI(praisonaiagents)をクラウドAPIキー無しで動かす

## 対象

- https://github.com/MervinPraison/PraisonAI (`praisonaiagents` パッケージ, MIT)

## 再現手順

```bash
# 1. venv作成 + インストール(litellmが必須なので [llm] extraを付ける)
python3 -m venv experiments/day-077/.venv-praisonai
experiments/day-077/.venv-praisonai/bin/pip install "praisonaiagents[llm]" "llama-cpp-python[server]" huggingface_hub

# 2. ローカルGGUFモデルをHugging Face Hubから取得(Apache-2.0, 2モデルで約4GB)
experiments/day-077/.venv-praisonai/bin/python -c "
from huggingface_hub import hf_hub_download
hf_hub_download(repo_id='Qwen/Qwen2.5-1.5B-Instruct-GGUF', filename='qwen2.5-1.5b-instruct-q4_k_m.gguf', local_dir='experiments/day-077/models')
hf_hub_download(repo_id='Qwen/Qwen2.5-3B-Instruct-GGUF', filename='qwen2.5-3b-instruct-q4_k_m.gguf', local_dir='experiments/day-077/models')
"

# 3. OpenAI互換のローカルサーバーを起動(ポート8008)
experiments/day-077/.venv-praisonai/bin/python -m llama_cpp.server \
  --model experiments/day-077/models/qwen2.5-3b-instruct-q4_k_m.gguf \
  --host 127.0.0.1 --port 8008 --n_ctx 16384 --chat_format chatml-function-calling

# 4. (別ターミナルで) ワークフロー検証スクリプトを実行
experiments/day-077/.venv-praisonai/bin/python experiments/day-077/workflow.py

# 5. 人間承認ゲート(approval)の検証スクリプト
experiments/day-077/.venv-praisonai/bin/python experiments/day-077/approval_gate.py
```

`workflow.py` は「並列分析(sentiment/urgency) → ルーティング(decision: billing/technical) →
レビュー・修正ループ(decisionの自己ループ)」という3機能をまとめて検証する。
`approval_gate.py` は `delete_file` という危険ツールに対する人間承認ゲートの挙動を検証する。

モデルファイル(`experiments/day-077/models/`)と venv(`.venv-praisonai/`)は `.gitignore` で
リポジトリに含めていない。上記コマンドで誰でも再取得できる。

## Ollamaでのローカル検証(2026-12-14 実施済み)

手元PC(RTX 5060 Ti 16GB、Ollama 0.35.1)で同じスクリプトを実行した。結果は `results.md` 末尾の「ローカル検証」節、
各実行ログは `local-runs/` にある。スクリプトは環境変数で接続先・モデル・ルール注入を切り替えられる
(未指定時の挙動は元のまま)。

```bash
ollama pull qwen2.5:1.5b-instruct && ollama pull qwen2.5:3b-instruct
# コンテキスト長16384のモデルを作る場合(Modelfile: FROM qwen2.5:3b-instruct / PARAMETER num_ctx 16384)
ollama create qwen2.5-3b-16k -f Modelfile

# リポジトリ直下で実行(CLAUDE.mdの自動注入はカレントディレクトリに依存する)
LOCAL_BASE_URL=http://127.0.0.1:11434/v1 LOCAL_MODEL=openai/qwen2.5:3b-instruct \
  experiments/day-077/.venv-praisonai/bin/python experiments/day-077/workflow.py
# CLAUDE.md等の自動注入を切る
PRAISON_RULES=0 LOCAL_BASE_URL=... LOCAL_MODEL=... experiments/day-077/.venv-praisonai/bin/python experiments/day-077/workflow.py
# 承認ゲート。既定の安全設定(PRAISONAI_TOOL_SAFETY=default)は承認より先にdelete_fileを拒否するので外して試す
PRAISONAI_TOOL_SAFETY=off LOCAL_BASE_URL=... LOCAL_MODEL=... experiments/day-077/.venv-praisonai/bin/python experiments/day-077/approval_gate.py
# process="workflow" で async_execution タスクが起動しない理由の確認
LOCAL_BASE_URL=... LOCAL_MODEL=... experiments/day-077/.venv-praisonai/bin/python experiments/day-077/parallel_check.py
```

## ライセンス

- PraisonAI: MIT (`LICENSE`)
- Qwen2.5-1.5B-Instruct-GGUF / Qwen2.5-3B-Instruct-GGUF: Apache License 2.0(Qwenチームのモデルカード記載)
