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

## Ollamaでのローカル検証をお願いしたい点(人間向け)

本Routine実行環境では `ollama.com` へのネットワークアクセスがブロックされており、今回の検証は
Ollamaの代わりに `llama-cpp-python` のOpenAI互換サーバーで代用した(詳細は `results.md` の
「ローカル推論バックエンドについて」節)。手元PCで以下を試し、結果が同じかどうか教えてほしい:

```bash
ollama pull qwen2.5:3b
# workflow.py / approval_gate.py の LOCAL_BASE_URL を http://127.0.0.1:11434/v1 に変更して再実行
```

特に次の2点はOllama実機だとネイティブに `response_format: json_schema` をサポートしている分、
結果が変わる可能性がある:

- `results.md` の「見つかった問題3」(decisionタスクの構造化出力が1.5Bモデルで壊れる現象)。
- `results.md` の「見つかった問題5」(承認ゲート検証で関数呼び出しが発火しなかった現象)。

## ライセンス

- PraisonAI: MIT (`LICENSE`)
- Qwen2.5-1.5B-Instruct-GGUF / Qwen2.5-3B-Instruct-GGUF: Apache License 2.0(Qwenチームのモデルカード記載)
