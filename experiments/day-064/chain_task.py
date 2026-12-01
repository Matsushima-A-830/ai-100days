"""Chain-following (pointer chasing) task used to test looped transformers.

Each example encodes a random function `next_: {0..N-1} -> {0..N-1}` as a
sequence of N tokens (position i holds the value next_[i]), followed by one
query token holding a start node `s`. The label is the node you land on after
following `next_` exactly `hops` times starting from `s`:

    label = next_(next_(...next_(s)...))   (applied `hops` times)

This is a toy reconstruction of the "chain-following" task described in the
dlouapre Looped Transformers article (https://huggingface.co/spaces/dlouapre/looped-transformers).
That article ships its own GPU training script (loopexp.py) for a different,
larger setup (64 nodes, unordered edge sets, curriculum). This file is our own
simplified implementation of the same idea, not a copy of theirs.

Solving this with a transformer requires `hops` sequential steps of indirect
addressing (use the current node value as a *lookup key* into the table by
*position*), which is exactly the kind of sequential computation depth is
supposed to provide and looping is supposed to substitute for.
"""
import torch


def make_batch(batch_size: int, n_nodes: int, hops: int, device: str = "cpu"):
    """Generate a fresh random batch.

    Returns:
        tokens: (B, N+1) long tensor. tokens[:, :N] is the pointer table,
                tokens[:, N] is the start node s.
        labels: (B,) long tensor, the node reached after `hops` steps.
    """
    next_table = torch.randint(0, n_nodes, (batch_size, n_nodes), device=device)
    start = torch.randint(0, n_nodes, (batch_size,), device=device)

    cur = start
    for _ in range(hops):
        cur = next_table.gather(1, cur.unsqueeze(1)).squeeze(1)
    labels = cur

    tokens = torch.cat([next_table, start.unsqueeze(1)], dim=1)
    return tokens, labels


if __name__ == "__main__":
    torch.manual_seed(0)
    tokens, labels = make_batch(4, 8, 2)
    print("tokens:\n", tokens)
    print("labels:", labels)
    # manual check for sample 0
    table = tokens[0, :8].tolist()
    s = tokens[0, 8].item()
    h1 = table[s]
    h2 = table[h1]
    print("manual 2-hop for sample 0:", s, "->", h1, "->", h2, " label=", labels[0].item())
    assert h2 == labels[0].item()
    print("OK")
