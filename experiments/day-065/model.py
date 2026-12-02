"""Tiny encoder-only transformer, built so the same block can either be
stacked with distinct weights ("deep") or reused with shared weights
("looped") for the chain-following task.
"""
import torch
import torch.nn as nn


class Block(nn.Module):
    """One pre-norm self-attention + MLP block (no causal mask: full attention)."""

    def __init__(self, d_model: int, n_heads: int, d_ff: int):
        super().__init__()
        self.ln1 = nn.LayerNorm(d_model)
        self.attn = nn.MultiheadAttention(d_model, n_heads, batch_first=True)
        self.ln2 = nn.LayerNorm(d_model)
        self.ff = nn.Sequential(
            nn.Linear(d_model, d_ff),
            nn.GELU(),
            nn.Linear(d_ff, d_model),
        )

    def forward(self, x):
        h = self.ln1(x)
        attn_out, _ = self.attn(h, h, h, need_weights=False)
        x = x + attn_out
        x = x + self.ff(self.ln2(x))
        return x


class ChainTransformer(nn.Module):
    """Encoder with an explicit `schedule` of block applications.

    `n_unique_blocks` blocks are created. `schedule` is a list of indices
    into those blocks, applied in order. For a "deep" model, schedule is
    [0, 1, ..., L-1] with n_unique_blocks=L (every application uses its own
    weights). For a "looped" model, n_unique_blocks=1 and schedule is
    [0] * R (every application reuses the same single block's weights).
    """

    def __init__(self, n_nodes: int, d_model: int, n_heads: int, d_ff: int,
                 n_unique_blocks: int, schedule: list[int]):
        super().__init__()
        self.n_nodes = n_nodes
        seq_len = n_nodes + 1  # table (N) + query node (1)
        self.value_embed = nn.Embedding(n_nodes, d_model)
        self.pos_embed = nn.Embedding(seq_len, d_model)
        self.blocks = nn.ModuleList(
            Block(d_model, n_heads, d_ff) for _ in range(n_unique_blocks)
        )
        self.schedule = schedule
        self.out_ln = nn.LayerNorm(d_model)
        self.head = nn.Linear(d_model, n_nodes)

    def forward(self, tokens):
        # tokens: (B, N+1)
        B, L = tokens.shape
        pos_ids = torch.arange(L, device=tokens.device).unsqueeze(0).expand(B, L)
        x = self.value_embed(tokens) + self.pos_embed(pos_ids)
        for idx in self.schedule:
            x = self.blocks[idx](x)
        x = self.out_ln(x)
        query_hidden = x[:, -1, :]  # last position = query node s
        return self.head(query_hidden)

    def count_params(self):
        return sum(p.numel() for p in self.parameters())


def build_model(n_nodes: int, d_model: int, n_heads: int, d_ff: int,
                 mode: str, depth: int) -> ChainTransformer:
    """mode='deep' -> `depth` distinct layers. mode='looped' -> 1 shared
    layer applied `depth` times."""
    if mode == "deep":
        n_unique = depth
        schedule = list(range(depth))
    elif mode == "looped":
        n_unique = 1
        schedule = [0] * depth
    else:
        raise ValueError(mode)
    return ChainTransformer(n_nodes, d_model, n_heads, d_ff, n_unique, schedule)


if __name__ == "__main__":
    import chain_task

    torch.manual_seed(0)
    m_deep = build_model(16, 64, 4, 128, "deep", 4)
    m_loop = build_model(16, 64, 4, 128, "looped", 4)
    print("deep(depth=4) params:", m_deep.count_params())
    print("looped(loop=4) params:", m_loop.count_params())
    tokens, labels = chain_task.make_batch(8, 16, 2)
    out = m_deep(tokens)
    print("deep output shape:", out.shape)
    out = m_loop(tokens)
    print("looped output shape:", out.shape)
