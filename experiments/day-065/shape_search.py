"""Find a (d_model, n_heads, d_ff) shape for a 4-block *independent-weight*
("deep", non-revisit) ChainTransformer whose total parameter count is close
to the looped model's parameter count (1 shared block, d_model=64, n_heads=4,
d_ff=128 -> 36,752 params, see experiments/day-064/results.md).

This builds the "non-revisit control at matched parameter budget" that
LoopTitan's methodology calls for: same depth (4 sequential block
applications == same compute), same total parameters, but NO weight sharing.
If this narrow-but-independent-weight control matches the looped model's
accuracy, that supports LoopTitan's claim that shape+budget (not weight
sharing itself) explains looped's efficiency. If it clearly falls short,
weight sharing itself is doing real work in this toy task.
"""
from model import build_model

N_NODES = 16
DEPTH = 4

looped = build_model(N_NODES, 64, 4, 128, "looped", DEPTH)
TARGET = looped.count_params()
print(f"target (looped, d_model=64/n_heads=4/d_ff=128, 1 shared block): {TARGET} params")

candidates = []
for d_model in range(8, 41):
    for ratio in [1.0, 1.5, 2.0, 2.5]:
        d_ff = int(ratio * d_model)
        for n_heads in [1, 2, 4]:
            if d_model % n_heads != 0:
                continue
            m = build_model(N_NODES, d_model, n_heads, d_ff, "deep", DEPTH)
            p = m.count_params()
            candidates.append((abs(p - TARGET), d_model, n_heads, d_ff, p))

candidates.sort()
print("\nclosest candidates (diff, d_model, n_heads, d_ff, params):")
for c in candidates[:8]:
    print(c)

best = candidates[0]
print(f"\nchosen shape-matched control: d_model={best[1]}, n_heads={best[2]}, d_ff={best[3]}, "
      f"params={best[4]} (target {TARGET}, diff {best[0]})")
