"""run_direct.sh の出力(claude -p --output-format json)を answer_key.json と採点する。"""
import json, re, sys, glob, os
here = os.path.dirname(os.path.abspath(__file__))
key = {t["id"]: sorted(map(tuple, t["answer"])) for t in json.load(open(os.path.join(here, "..", "answer_key.json")))}
for path in sorted(glob.glob(os.path.join(sys.argv[1], "*_run*.json"))):
    name = os.path.basename(path)[:-5]
    try:
        res = json.load(open(path))
        text = res["result"]
        blocks = re.findall(r"```(?:json)?\s*(\{.*?\})\s*```", text, re.S)
        ans = json.loads(blocks[-1])
    except Exception as e:
        print(f"{name}: PARSE_ERROR {e!r}"); continue
    wrong = [i for i in range(1, 11) if sorted(map(tuple, ans.get(str(i), []))) != key[i]]
    cost = res.get("total_cost_usd")
    print(f"{name}: {10-len(wrong)}/10  wrong={wrong}  cost=${cost:.4f}" if cost is not None else f"{name}: {10-len(wrong)}/10 wrong={wrong}")
