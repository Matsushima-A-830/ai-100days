import json, sys, torch
from train import train_one
torch.set_num_threads(4)
seeds=[int(x) for x in sys.argv[1].split(",")]
for seed in seeds:
    for hops in (4,8):
        for depth in (4,8):
            for mode in ("deep","looped"):
                r=train_one(mode,depth,hops,seed=seed,log_every=0); r["seed"]=seed
                print(json.dumps(r),flush=True)
