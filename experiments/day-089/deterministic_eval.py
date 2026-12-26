"""Code-based (non-LLM-judge) eval over toy_agent.py's run log.

No eval LLM, no paid API key: just regex extraction + numeric comparison
against hand-computed ground truth for the two tasks in toy_agent.py.
"""
import json
import re

GROUND_TRUTH = [
    {
        "task": "train tunnel -> miles",
        "expected_tool_chain": ["calculator", "km_to_miles"],
        "expected_answer": round((182 - 15) * 0.621371, 2),  # 103.77
        "tolerance": 0.5,
    },
    {
        "task": "(12*7)-9",
        "expected_tool_chain": ["calculator"],
        "expected_answer": 75.0,
        "tolerance": 0.01,
    },
]


def extract_number(text: str):
    # Take the LAST number in the sentence (the stated final answer), not
    # the first one, since the model's summary often restates the question
    # (e.g. "The answer to (12 * 7) - 9 is approximately 7.46.").
    matches = re.findall(r"-?\d+(?:\.\d+)?", text)
    return float(matches[-1]) if matches else None


def evaluate(results, truths):
    rows = []
    for r, t in zip(results, truths):
        if not r.get("ok"):
            rows.append({"task": t["task"], "tool_match": False, "answer_match": False, "note": "agent run failed"})
            continue
        got_number = extract_number(r["summary"])
        answer_match = got_number is not None and abs(got_number - t["expected_answer"]) <= t["tolerance"]
        tool_match = r["tool"] in t["expected_tool_chain"] and len(t["expected_tool_chain"]) == 1
        rows.append(
            {
                "task": t["task"],
                "tool_used": r["tool"],
                "expected_tool_chain": t["expected_tool_chain"],
                "tool_match": tool_match,
                "got_answer": got_number,
                "expected_answer": t["expected_answer"],
                "answer_match": answer_match,
            }
        )
    return rows


if __name__ == "__main__":
    with open("agent_run_results.json") as f:
        results = json.load(f)
    rows = evaluate(results, GROUND_TRUTH)
    print(json.dumps(rows, indent=2, ensure_ascii=False))
    with open("eval_results.json", "w") as f:
        json.dump(rows, f, indent=2, ensure_ascii=False)
    passed = sum(1 for r in rows if r.get("answer_match"))
    print(f"\n{passed}/{len(rows)} tasks: final numeric answer within tolerance of ground truth")
    tool_ok = sum(1 for r in rows if r.get("tool_match"))
    print(f"{tool_ok}/{len(rows)} tasks: full correct tool chain used (single-tool tasks only)")
