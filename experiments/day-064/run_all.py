"""Run the full (mode x depth x hops) grid for the chain-following task and
dump every result as one JSON line to results.jsonl, plus a summary table.
"""
import json
import time

from train import train_one

MODES = ["deep", "looped"]
DEPTHS = [1, 2, 4, 8]
HOPS_LIST = [4, 8]
STEPS = 3000

if __name__ == "__main__":
    t_start = time.time()
    results = []
    with open("results.jsonl", "w") as f:
        for hops in HOPS_LIST:
            for depth in DEPTHS:
                for mode in MODES:
                    print(f"=== running mode={mode} depth={depth} hops={hops} ===", flush=True)
                    res = train_one(mode, depth, hops, steps=STEPS, seed=0)
                    print(json.dumps(res), flush=True)
                    f.write(json.dumps(res) + "\n")
                    f.flush()
                    results.append(res)

    print(f"\nTotal time: {time.time() - t_start:.1f}s")
    print("\n%-7s %-6s %-5s %-8s %-8s" % ("mode", "depth", "hops", "params", "test_acc"))
    for r in results:
        print("%-7s %-6d %-5d %-8d %.4f" % (r["mode"], r["depth"], r["hops"], r["params"], r["test_acc"]))
