# Day 084: Nanbeige4.3-3B — ループ型Transformerの「3Bクラス最強」を試す

## 対象

- モデル: https://huggingface.co/Nanbeige/Nanbeige4.3-3B (Apache-2.0)
- GGUF: https://huggingface.co/Nanbeige/Nanbeige4.3-3B-GGUF (Apache-2.0)
- 論文: arXiv:2512.06266

## 候補切り替えについて

today.md で指定されていた本来のDay 084候補 `mistralai/mistral-vibe` は、検証に必要な
`MISTRAL_API_KEY` が実装Routineの環境変数に未登録だったため見送り、today.mdのメモに
明記された手順通り、backlog.mdから有料APIキー不要の候補 `Nanbeige4.3-3B` に切り替えた。
詳細は `results.md` の「候補切り替えの経緯」節を参照。

## 再現手順

```sh
# 1. venv作成 + llama-cpp-python(CPUビルド)
python3 -m venv experiments/day-084/.venv-llamacpp
CMAKE_ARGS="-DGGML_NATIVE=OFF" experiments/day-084/.venv-llamacpp/bin/pip install \
  "llama-cpp-python==0.3.38" huggingface_hub jinja2

# 2. GGUFモデルをダウンロード(Apache-2.0, Q4_K_M約2.6GiB)
experiments/day-084/.venv-llamacpp/bin/python -c "
from huggingface_hub import hf_hub_download
hf_hub_download(repo_id='Nanbeige/Nanbeige4.3-3B-GGUF', filename='Nanbeige4.3-3B-Q4_K_M.gguf', local_dir='experiments/day-084/models')
hf_hub_download(repo_id='Qwen/Qwen2.5-3B-Instruct-GGUF', filename='qwen2.5-3b-instruct-q4_k_m.gguf', local_dir='experiments/day-084/models')
"

# 3. ロード確認(アーキテクチャ対応チェック)
experiments/day-084/.venv-llamacpp/bin/python -c "
from llama_cpp import Llama
llm = Llama(model_path='experiments/day-084/models/Nanbeige4.3-3B-Q4_K_M.gguf', n_ctx=2048, verbose=True)
print('LOADED OK')
"

# 4. チャットテンプレートを抽出(GGUFメタデータからjinjaテンプレートを取り出す)
experiments/day-084/.venv-llamacpp/bin/python -c "
from llama_cpp import Llama
llm = Llama(model_path='experiments/day-084/models/Nanbeige4.3-3B-Q4_K_M.gguf', n_ctx=256, verbose=False)
open('experiments/day-084/chat_template.jinja','w').write(llm.metadata['tokenizer.chat_template'])
"

# 5. ツール呼び出しテスト(Thinking / Non-Thinking)
cd experiments/day-084
.venv-llamacpp/bin/python tool_call_test2.py     # Thinkingモード
.venv-llamacpp/bin/python tool_call_nothink.py   # Non-Thinkingモード

# 6. バグ修正タスク
.venv-llamacpp/bin/python bugfix_test.py models/Nanbeige4.3-3B-Q4_K_M.gguf "Nanbeige (thinking)"
.venv-llamacpp/bin/python bugfix_test_nothink.py

# 7. 参考比較(Qwen2.5-3B-Instruct)
.venv-llamacpp/bin/python qwen_tests.py
```

`.venv-llamacpp/` と `models/*.gguf` はリポジトリにコミットしていない(`.gitignore`参照)。
上記コマンドで誰でも再取得できる。

## ファイル

- `tool_call_test.py`: 最初に試みた`create_chat_completion(..., chat_template_kwargs=...)`の
  呼び出し(`TypeError: unexpected keyword argument 'chat_template_kwargs'`で失敗した版)。
- `render_prompt.py`: GGUFメタデータから取り出したNanbeigeの公式チャットテンプレートを
  `jinja2`で自前レンダリングするヘルパー(上記の失敗を受けて、生プロンプトを直接組み立てる
  方式に切り替えた)。
- `tool_call_test2.py` / `tool_call_nothink.py`: ツール呼び出しテスト(Thinking / Non-Thinking)。
- `bugfix_task.txt`: バグ入りPython関数のタスク文。
- `bugfix_test.py` / `bugfix_test_nothink.py`: バグ修正タスクの実行スクリプト。
- `qwen_tests.py`: 参考比較用のQwen2.5-3B-Instructでの同一タスク実行。
- `load_attempt.log`: ロード時の全ログ(アーキテクチャ検出・テンソル読み込み等)。
- `results.md`: 検証結果の詳細記録。

## ライセンス

- Nanbeige4.3-3B / Nanbeige4.3-3B-GGUF: Apache License 2.0(Hugging FaceモデルカードYAML
  frontmatter記載)。
- Qwen2.5-3B-Instruct-GGUF: Apache License 2.0(参考比較用、Qwenチームのモデルカード記載)。
