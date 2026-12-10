"""5.5-5: models built with the existing methods give the same outputs before and after the change (CPU, FP32)."""
import sys, torch
from sam2.modeling.temporal_adapters import build_temporal_adapter
import sam2.modeling.temporal_adapters as ta
print("module:", ta.__file__, file=sys.stderr)
SETS = {"v3": dict(adapter_type="v3"),
        "identity": dict(adapter_type="v3_corr", corr_method="identity"),
        "softmax": dict(adapter_type="v3_corr", corr_method="softmax", corr_tau=0.02),
        "sinkhorn": dict(adapter_type="v3_corr", corr_method="sinkhorn", corr_tau=0.05),
        "blockshift_bilinear": dict(adapter_type="v3_corr", corr_method="blockshift", corr_block_k=9),
        "blockshift_nearest": dict(adapter_type="v3_corr", corr_method="blockshift", corr_block_k=9, corr_block_transport="nearest")}
out = {}
for name, kw in SETS.items():
    torch.manual_seed(0)
    a = build_temporal_adapter(kw.pop("adapter_type"), **kw).eval()
    with torch.no_grad():
        for lv in a.levels:
            a.outs[lv].weight.normal_(0, 0.02)
    g = torch.Generator().manual_seed(1)
    base = torch.randn(1, 256, 64, 64, generator=g)
    st, res = None, []
    with torch.no_grad():
        for t in range(4):
            corr = torch.roll(base, (t, 2 * t), (2, 3)) + 0.3 * torch.randn(1, 256, 64, 64, generator=g)
            pix = torch.randn(1, 256, 64, 64, generator=g)
            hr = [torch.randn(1, 32, 256, 256, generator=g), torch.randn(1, 64, 128, 128, generator=g)]
            kwc = {"corr_feat": corr} if getattr(a, "needs_corr_feat", False) else {}
            o, h, st = a(pix, hr, st, **kwc)
            res.append([o, h[0], h[1]] + [st[lv].ssm_state for lv in a.levels] + [st[lv].conv_state for lv in a.levels])
    out[name] = (res, {k: v for k, v in a.state_dict().items()})
torch.save(out, sys.argv[1])
