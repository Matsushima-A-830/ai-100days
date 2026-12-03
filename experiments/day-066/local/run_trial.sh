#!/bin/bash
# usage: run_trial.sh MODEL TAG -- one Freehand run of the fixture bug-fix task against local ollama; prints a one-line summary
S=${S:?set S to a scratch directory}
M=$1; T=$2; W=$S/work-$T
mkdir -p "$S/logs" "$S/home"
export HOME=$S/home FREEHAND_DUMMY_KEY=unused-local-key PATH=$S/pyenv/bin:$PATH
rm -rf "${W:?}"; cp -r ${REPO:?set REPO to the repository root}/experiments/day-066/fixture "$W"; cd "$W"
git init -q && git add -A && git -c user.name=t -c user.email=t@example.invalid commit -qm wip
timeout 900 $S/bin/freehand -p "Run 'python3 -m pytest -q' in this repo. If a test fails, find the bug in the source file and fix it, then re-run the tests to confirm they pass." --provider openai-chat --api-base http://127.0.0.1:11434/v1 --api-key-env FREEHAND_DUMMY_KEY --model "$M" --json > $S/logs/task-$T.jsonl 2> $S/logs/task-$T.stderr
rc=$?
fixed=$(python3 -m pytest -q 2>&1 | tail -1)
python3 - "$S/logs/task-$T.jsonl" "$T" "$rc" "$fixed" <<'PY'
import json,sys
p,t,rc,fixed=sys.argv[1:]
calls=ok=0; usage={}
for l in open(p):
    e=json.loads(l)
    if e['type']=='tool_end':
        calls+=1
        if not str(e['result']).startswith('bash: missing or invalid'): ok+=1
    if e['type']=='result': usage=e.get('usage',{})
print(f"{t}\texit={rc}\ttool_calls={calls}\texecuted={ok}\tmodel_calls={usage.get('model_calls')}\tpytest_after={fixed}")
PY
