#!/usr/bin/env bash
# 条件Aの独立再現: tasks.md の本文だけを、ツールを全て無効にした新しい claude -p に渡す。
# 空ディレクトリで実行するため answer_key.json や CLAUDE.md は見えない。
# 使い方: run_direct.sh <OUT_DIR> <model> <n_runs>
set -u
OUT=${1:?OUT_DIR}; MODEL=${2:?model}; N=${3:-3}
HERE=$(cd "$(dirname "$0")/.." && pwd)    # experiments/day-062
mkdir -p "$OUT"
EMPTY=$(mktemp -d)
PROMPT="以下の問題を、コードを書かず頭の中の計算だけで解いてください。
最後に、回答だけを次の形式のJSONで1つのコードブロックに出力してください(重ならない場合は空リスト)。
{\"1\": [[x, y], ...], \"2\": [...], ..., \"10\": [...]}

$(cat "$HERE/tasks.md")"
for i in $(seq 1 "$N"); do
  ( cd "$EMPTY" && printf '%s' "$PROMPT" | claude -p --model "$MODEL" --tools "" \
      --no-session-persistence --output-format json ) > "$OUT/${MODEL}_run${i}.json" 2> "$OUT/${MODEL}_run${i}.stderr"
  echo "done $MODEL run$i"
done
rmdir "$EMPTY"
