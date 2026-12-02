"""Core LoopTitan-style ablation on the day-064 chain-following toy task.

LoopTitan (arXiv:2611.34821) argues that most of a "parameter revisit"
(looped, weight-sharing) MoE's gain over a non-revisit control comes from
network *shape*, the *optimizer*, and extra *compute* -- not from weight
sharing itself.

Our day-064 setup already has matched compute+depth between `deep` and
`looped` (both apply the block the same number of times per forward pass,
for the same number of training steps), but `deep` always has MORE total
parameters than `looped` at the same depth, so it was never a fair
param-matched comparison. This script adds the missing control:

  looped        : 1 shared wide block (d_model=64, n_heads=4, d_ff=128),
                   applied `depth` times. (identical to day-064)
  deep_wide     : `depth` independent wide blocks (identical to day-064).
  deep_control  : `depth` independent *narrow* blocks, shape chosen by
                   shape_search.py so total params ~= looped's params.
                   Same depth (same compute) as looped, but NO weight
                   sharing and NOT the same width as deep_wide.

If deep_control matches looped's accuracy, LoopTitan's claim holds here:
shape+budget, not sharing, explains the gain. If deep_control clearly
underperforms looped, weight sharing itself is doing work in this toy task.
"""
import json
import time

from train import train_one

N_NODES = 16
DEPTH = 4
HOPS_LIST = [4, 8]
SEEDS = [0, 1, 2]
STEPS = 3000

# from shape_search.py: d_model=37, n_heads=1, d_ff=37 -> 36,239 params
# (looped target: 36,752 params; diff 513, 1.4% off -- closest found in an
# integer d_model/d_ff/n_heads search, see shape_search.py's own printed output)
CONTROL_D_MODEL = 37
CONTROL_N_HEADS = 1
CONTROL_D_FF = 37

CONFIGS = [
    dict(shape_name="looped_wide", mode="looped", d_model=64, n_heads=4, d_ff=128),
    dict(shape_name="deep_wide", mode="deep", d_model=64, n_heads=4, d_ff=128),
    # deep_control appended below once shape is known
]

if __name__ == "__main__":
    import sys
    if CONTROL_D_MODEL is None:
        print("Set CONTROL_D_MODEL/N_HEADS/D_FF from shape_search.py output first.", file=sys.stderr)
        sys.exit(1)

    CONFIGS.append(dict(shape_name="deep_control", mode="deep",
                         d_model=CONTROL_D_MODEL, n_heads=CONTROL_N_HEADS, d_ff=CONTROL_D_FF))

    t_start = time.time()
    results = []
    with open("results_shape_control.jsonl", "w") as f:
        for hops in HOPS_LIST:
            for cfg in CONFIGS:
                for seed in SEEDS:
                    print(f"=== {cfg['shape_name']} hops={hops} seed={seed} ===", flush=True)
                    res = train_one(cfg["mode"], DEPTH, hops, n_nodes=N_NODES,
                                     d_model=cfg["d_model"], n_heads=cfg["n_heads"],
                                     d_ff=cfg["d_ff"], steps=STEPS, seed=seed,
                                     shape_name=cfg["shape_name"])
                    print(json.dumps(res), flush=True)
                    f.write(json.dumps(res) + "\n")
                    f.flush()
                    results.append(res)

    print(f"\nTotal time: {time.time() - t_start:.1f}s")
    print("\n%-14s %-5s %-5s %-8s %-8s" % ("shape", "hops", "seed", "params", "test_acc"))
    for r in results:
        print("%-14s %-5d %-5d %-8d %.4f" % (r["shape_name"], r["hops"], r["seed"], r["params"], r["test_acc"]))
