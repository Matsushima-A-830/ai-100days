"""A minimal, simplified re-implementation of the core idea of the Muon
optimizer (Keller Jordan et al., https://github.com/KellerJordan/Muon,
MIT License): momentum + Newton-Schulz orthogonalization of the update for
2D weight matrices, SGD-with-momentum fallback for 1D params (biases,
LayerNorm weights, embeddings).

This is NOT the official implementation and is not tuned beyond a couple of
learning-rate tries on this toy task -- it exists only to ask "does swapping
the optimizer alone close some of the deep/looped accuracy gap", not to make
a general claim about Muon's performance. See experiments/day-065/results.md
for how this was actually used and its caveats.
"""
import torch


def zeropower_via_newtonschulz5(G: torch.Tensor, steps: int = 5, eps: float = 1e-7) -> torch.Tensor:
    assert G.ndim == 2
    a, b, c = 3.4445, -4.7750, 2.0315
    X = G.float()
    X = X / (X.norm() + eps)
    transposed = X.size(0) > X.size(1)
    if transposed:
        X = X.T
    for _ in range(steps):
        A = X @ X.T
        B = b * A + c * A @ A
        X = a * X + B @ X
    if transposed:
        X = X.T
    return X


class MuonLite(torch.optim.Optimizer):
    def __init__(self, params, lr=0.02, momentum=0.95, ns_steps=5):
        defaults = dict(lr=lr, momentum=momentum, ns_steps=ns_steps)
        super().__init__(params, defaults)

    @torch.no_grad()
    def step(self):
        for group in self.param_groups:
            lr = group["lr"]
            momentum = group["momentum"]
            ns_steps = group["ns_steps"]
            for p in group["params"]:
                if p.grad is None:
                    continue
                g = p.grad
                state = self.state[p]
                if "buf" not in state:
                    state["buf"] = torch.zeros_like(g)
                buf = state["buf"]
                buf.mul_(momentum).add_(g)
                update = g.add(buf, alpha=momentum)  # Nesterov-style
                if update.ndim == 2 and min(update.shape) > 1:
                    update = zeropower_via_newtonschulz5(update, steps=ns_steps)
                    scale = max(update.shape) ** 0.5
                    p.add_(update, alpha=-lr * scale)
                else:
                    p.add_(update, alpha=-lr)
