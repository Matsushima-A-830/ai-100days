# Day 066: Freehandを実際にインストールし、無料のローカルモデルだけでbashツールが呼べるか確かめる

対象: [microsoft/FreeHand](https://github.com/microsoft/FreeHand)(MIT)。
論文: ["Freehand: The Bitter Lesson Comes to Agent Harnesses"](https://arxiv.org/abs/2612.02442)(arXiv:2612.02442、Microsoft Research)。

Freehandは、既存のコーディングエージェント(Codex・Claude Code・Gemini CLI)がプロンプトやタイムアウト、
コンテキスト圧縮のタイミングなどを事前に決め込んでいるのに対し、bashツール1つとメモリ、
「メーター」(コスト・トークン・経過時間)だけを与え、残りの判断をすべてモデルに委ねる汎用ハーネス。
著者らは5分野・3モデルファミリー・11設定すべてで既存ハーネスを上回ったと報告しつつ、
「より弱いモデルでは既存ハーネスの方が勝る」と自ら明記している。

本チャレンジの方針(当面は有料APIキー必須の候補を選ばない/新規の有料APIキー環境変数を追加しない)に従い、
`freehand login anthropic`/`openai`(ペイAPIキーの貼り付けを要求)や`freehand login`(ChatGPT Plus/Proの
ブラウザOAuth、ブラウザ無しのこの実行環境では完了できない)は使わなかった。
代わりにFreehandが素のOpenAI互換Chat Completions APIも受け付ける(`--provider openai-chat --api-base`)
ことを利用し、**完全に無料のローカルOSSモデル(llama-cpp-pythonのOpenAI互換サーバ)**をバックエンドに
据えて検証した。GPU不要、追加の有料APIキー不要。

## 再現手順

```bash
# 1. Freehand本体
curl -LsSf https://raw.githubusercontent.com/microsoft/FreeHand/main/install.sh | sh

# 2. ローカルモデルサーバ(どのディレクトリでもよい。リポジトリ外推奨)
python3 -m venv .venv-llm
.venv-llm/bin/pip install "llama-cpp-python[server]" huggingface_hub

.venv-llm/bin/python -c "
from huggingface_hub import hf_hub_download
print(hf_hub_download('Qwen/Qwen2.5-0.5B-Instruct-GGUF', 'qwen2.5-0.5b-instruct-q4_k_m.gguf'))
"
.venv-llm/bin/python -m llama_cpp.server --model <上のパス> \
    --host 127.0.0.1 --port 8811 --n_ctx 4096 --chat_format qwen &

# 3. Freehandのオフライン自己診断(API呼び出し無し)
freehand doctor

# 4. Freehandの接続・機能チェック(ダミーのキー名を渡すだけでよい。ローカルサーバは認証していない)
export FREEHAND_DUMMY_KEY=unused-local-key
MODEL="<上でダウンロードしたgguf絶対パス>"
freehand check --provider openai-chat --api-base http://127.0.0.1:8811/v1 \
    --api-key-env FREEHAND_DUMMY_KEY --model "$MODEL"

# 5. バグ修正タスク(experiments/day-066/fixture/ を作業コピーしてgit初期化してから)
cd experiments/day-066/fixture && git init -q && git add -A && git commit -qm wip
freehand -p "Run 'python3 -m pytest -q' in this repo. If a test fails, find the bug in the \
source file and fix it, then re-run the tests to confirm they pass." \
    --provider openai-chat --api-base http://127.0.0.1:8811/v1 \
    --api-key-env FREEHAND_DUMMY_KEY --model "$MODEL" --json

freehand trace --resume   # 実際に送られたsystem prompt・tools定義を確認
```

生ログは `logs/` 以下に実際の出力をそのまま置いている(`01`〜`08`の通し番号順)。
`fixture/` は意図的に1行バグ(`a - b`)を仕込んだ`add.py`と、それを検出する`test_add.py`。

## 検証スコープについて

論文の本来の主張(フロンティアモデル3ファミリーでの5分野ベンチマーク比較)の再現は、本チャレンジの
「6時間以内」「有料APIキー不要」という方針の範囲を超える。本検証はその主張そのものの再現ではなく、
**「Freehandの唯一の実行手段であるbashツール呼び出しが、無料で手に入るローカルモデルで実際に動くか」**
という、もっと手前の前提を手を動かして確かめたもの。詳細はresults.mdを参照。

## ローカル検証(ollama)

llama-cpp-pythonの代わりにollamaのOpenAI互換API(`http://127.0.0.1:11434/v1`)に向けると、Qwen2.5-3B以上ではbashツール呼び出しが成立した。
詳細は`results.md`の「ローカル検証」。

```bash
ollama pull qwen2.5:7b-instruct
export FREEHAND_DUMMY_KEY=unused-local-key
freehand check --provider openai-chat --api-base http://127.0.0.1:11434/v1 \
    --api-key-env FREEHAND_DUMMY_KEY --model qwen2.5:7b-instruct

# バグ修正タスクを1回実行(S: 作業用ディレクトリ。$S/bin/freehand と pytest入りの $S/pyenv を置いておく)
S=/path/to/scratch REPO=$(git rev-parse --show-toplevel) \
    experiments/day-066/local/run_trial.sh qwen2.5:7b-instruct q7b-t1
```

`run_trial.sh`は`fixture/`を`$S/work-<TAG>`にコピーしてgit初期化し、Freehandにタスクを1回実行させ、実行されたbash呼び出しの数とpytestの結果を1行で出力する。
Freehandは`HOME=$S/home`で実行するので、`~/.freehand`には書き込まない。
