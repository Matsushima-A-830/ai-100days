"""Train one (mode, depth, hops) config on the chain-following task and
report final test accuracy. Data is generated fresh every step (infinite
random data), so there is no train/test split to worry about -- accuracy on
a freshly sampled batch is already a fair generalization estimate.

Extended from experiments/day-064/train.py (day-065) with:
- explicit d_model/n_heads/d_ff passthrough and a `shape_name` tag in the
  result, used to build a parameter-budget-matched "non-revisit control".
- an `optimizer` switch ("adamw" or "muon_lite") to test LoopTitan's
  optimizer confound with a simplified Muon-style optimizer (see
  muon_lite.py).

Usage:
    python train.py --mode looped --depth 4 --hops 4 --steps 3000
"""
import argparse
import json
import time

import torch
import torch.nn as nn

import chain_task
from model import build_model
from muon_lite import MuonLite


def train_one(mode: str, depth: int, hops: int, n_nodes: int = 16,
               d_model: int = 64, n_heads: int = 4, d_ff: int = 128,
               steps: int = 3000, batch_size: int = 256, lr: float = 3e-4,
               seed: int = 0, eval_batch: int = 4096, log_every: int = 500,
               device: str = "cpu", optimizer: str = "adamw",
               shape_name: str = "wide"):
    torch.manual_seed(seed)
    model = build_model(n_nodes, d_model, n_heads, d_ff, mode, depth).to(device)
    if optimizer == "adamw":
        opt = torch.optim.AdamW(model.parameters(), lr=lr)
    elif optimizer == "muon_lite":
        opt = MuonLite(model.parameters(), lr=lr)
    else:
        raise ValueError(optimizer)
    loss_fn = nn.CrossEntropyLoss()

    t0 = time.time()
    last_loss = None
    for step in range(1, steps + 1):
        tokens, labels = chain_task.make_batch(batch_size, n_nodes, hops, device)
        logits = model(tokens)
        loss = loss_fn(logits, labels)
        opt.zero_grad()
        loss.backward()
        opt.step()
        last_loss = loss.item()
        if log_every and step % log_every == 0:
            with torch.no_grad():
                acc = (logits.argmax(-1) == labels).float().mean().item()
            print(f"  [{mode} depth={depth} hops={hops}] step {step}/{steps} "
                  f"loss={last_loss:.4f} train_acc={acc:.3f}", flush=True)

    model.eval()
    with torch.no_grad():
        tokens, labels = chain_task.make_batch(eval_batch, n_nodes, hops, device)
        logits = model(tokens)
        test_acc = (logits.argmax(-1) == labels).float().mean().item()
        test_loss = loss_fn(logits, labels).item()

    elapsed = time.time() - t0
    result = {
        "mode": mode,
        "shape_name": shape_name,
        "d_model": d_model,
        "n_heads": n_heads,
        "d_ff": d_ff,
        "depth": depth,
        "hops": hops,
        "seed": seed,
        "optimizer": optimizer,
        "params": model.count_params(),
        "steps": steps,
        "final_train_loss": last_loss,
        "test_acc": test_acc,
        "test_loss": test_loss,
        "seconds": round(elapsed, 1),
    }
    return result


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["deep", "looped"], required=True)
    ap.add_argument("--depth", type=int, required=True)
    ap.add_argument("--hops", type=int, required=True)
    ap.add_argument("--steps", type=int, default=3000)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--optimizer", choices=["adamw", "muon_lite"], default="adamw")
    ap.add_argument("--d_model", type=int, default=64)
    ap.add_argument("--n_heads", type=int, default=4)
    ap.add_argument("--d_ff", type=int, default=128)
    args = ap.parse_args()

    result = train_one(args.mode, args.depth, args.hops, steps=args.steps, seed=args.seed,
                        optimizer=args.optimizer, d_model=args.d_model, n_heads=args.n_heads,
                        d_ff=args.d_ff)
    print(json.dumps(result))
