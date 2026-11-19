"""Correspondence methods of the 2026-11-17 spec (alignment correspondence), shared by C1, C2, T1-T5 and the
stage-1 check (6). Independent of the SAM2 implementation (stage 1 re-implements the baseline there; check (6)
compares the two).

Conventions (same as sam2.modeling.latent_correspondence): similarity / weights are [B, K, H, W] with
K = window^2, offset k = (dy + r) * window + (dx + r); W[b, k, p] is the weight cell p of frame t takes from
cell p + off_k of frame t-1. A displacement field u is [B, 2, H, W] = (dy, dx) in cells, target -> source
("cell p takes its state from p + u(p)").

Baseline (spec, stage 1):
  S(p, d) = mean of C(p', d) over the k x k block of cells p' around p. Cells p' outside the image are left out,
            and so are entries with C(p', d) = -inf (source p' + d outside the image). S(p, d) = -inf where
            C(p, d) = -inf (the destination of p itself must be inside the image). k = 64 = the whole map
            (one translation for the frame). With k = 1, S = C exactly, so the integer baseline is argmax.
  d*(p) = argmax_d S(p, d) (first maximum, as torch.argmax).
  sub-cell: a parabola through the peak and its up/down (left/right) neighbours, per axis:
            delta = (a - b) / (2 (a - 2c + b)), used only when both neighbours are finite and inside the window
            and a - 2c + b < 0; clamped to [-0.5, 0.5]; otherwise 0.
  transport: "bilinear" = u = d* + delta, bilinear on the 4 cells around p + u; "nearest" = u = d* (the nearest
            cell of the parabola peak is d* because |delta| <= 0.5).
u -> W: u is clamped to the window (+-r per axis), then p + u is clamped into the image; the four bilinear
corners then lie inside both, so every row sums to 1.
"""
import torch
import torch.nn.functional as F

WINDOW = 15
TAU = 0.02
KS = (1, 3, 5, 9, 15, 64)


def offsets(window=WINDOW):
    r = window // 2
    d = torch.arange(-r, r + 1)
    return torch.stack(torch.meshgrid(d, d, indexing="ij"), dim=-1).reshape(-1, 2)


def block_scores(s, k):
    b, kk, h, w = s.shape
    finite = torch.isfinite(s)
    v = torch.where(finite, s, torch.zeros_like(s))
    n = finite.to(s.dtype)
    if k >= max(h, w):
        sums = v.sum((2, 3), keepdim=True).expand_as(v)
        cnt = n.sum((2, 3), keepdim=True).expand_as(n)
    else:
        assert k % 2 == 1, k
        sums = F.avg_pool2d(v, k, stride=1, padding=k // 2, divisor_override=1)
        cnt = F.avg_pool2d(n, k, stride=1, padding=k // 2, divisor_override=1)
    S = sums / cnt.clamp(min=1)
    return S.masked_fill(~finite, float("-inf"))


def _parabola(a, c, b):
    den = a - 2 * c + b
    ok = torch.isfinite(a) & torch.isfinite(b) & (den < 0)
    delta = torch.where(ok, (a - b) / (2 * torch.where(ok, den, torch.ones_like(den))), torch.zeros_like(c))
    return delta.clamp(-0.5, 0.5)


def block_shift(s, k, transport="bilinear"):
    """s [B, K, H, W] (local_similarity) -> u [B, 2, H, W] (dy, dx) cells."""
    S = block_scores(s, k)
    b, kk, h, w = S.shape
    win = int(round(kk ** 0.5))
    r = win // 2
    idx = S.argmax(1)
    iy, ix = idx // win, idx % win
    u = torch.stack([iy - r, ix - r], 1).to(s.dtype)
    if transport == "nearest":
        return u
    assert transport == "bilinear", transport
    Sg = S.view(b, win, win, h, w)
    pad = F.pad(Sg, (0, 0, 0, 0, 1, 1, 1, 1), value=float("-inf"))  # pad the two window axes

    def at(dy, dx):
        flat = (iy + 1 + dy) * (win + 2) + (ix + 1 + dx)
        return pad.view(b, (win + 2) ** 2, h, w).gather(1, flat[:, None])[:, 0]

    c = at(0, 0)
    u[:, 0] += _parabola(at(-1, 0), c, at(1, 0))
    u[:, 1] += _parabola(at(0, -1), c, at(0, 1))
    return u


def weights_from_u(u, window=WINDOW, transport="bilinear"):
    """u [B, 2, H, W] -> W [B, K, H, W]."""
    b, _, h, w = u.shape
    r = window // 2
    ys = torch.arange(h, device=u.device, dtype=u.dtype).view(1, h, 1)
    xs = torch.arange(w, device=u.device, dtype=u.dtype).view(1, 1, w)
    uy = (ys + u[:, 0].clamp(-r, r)).clamp(0, h - 1) - ys
    ux = (xs + u[:, 1].clamp(-r, r)).clamp(0, w - 1) - xs
    if transport == "nearest":
        uy, ux = uy.round(), ux.round()
    y0, x0 = uy.floor(), ux.floor()
    fy, fx = uy - y0, ux - x0
    W = u.new_zeros(b, window * window, h, w)
    for oy, ox, wt in ((0, 0, (1 - fy) * (1 - fx)), (1, 0, fy * (1 - fx)), (0, 1, (1 - fy) * fx), (1, 1, fy * fx)):
        dy = (y0 + oy).clamp(-r, r)
        dx = (x0 + ox).clamp(-r, r)
        k = ((dy + r) * window + (dx + r)).long()
        W.scatter_add_(1, k[:, None], wt[:, None])
    return W


def baseline_weights(s, k, transport="bilinear", window=WINDOW):
    return weights_from_u(block_shift(s, k, transport), window, transport)


def flow_to_u(flow):
    """flow [B, 2 (dx, dy), 1024, 1024] pixels, frame t -> t-1 -> u [B, 2 (dy, dx), 64, 64] cells (whole-cell mean)."""
    uv = F.avg_pool2d(flow.float(), 16) / 16
    return torch.stack([uv[:, 1], uv[:, 0]], 1)


def softmax_weights(s, tau=TAU):
    return torch.softmax(s / tau, dim=1)


def argmax_weights(s):
    return F.one_hot(s.argmax(1), s.shape[1]).permute(0, 3, 1, 2).to(s.dtype)


def identity_weights(s):
    W = torch.zeros_like(s)
    W[:, s.shape[1] // 2] = 1
    return W


def expected_u(W, window=WINDOW):
    """W [B, K, H, W] -> expected displacement [B, 2, H, W] (dy, dx)."""
    return torch.einsum("bkhw,kd->bdhw", W, offsets(window).to(W.device, W.dtype))
