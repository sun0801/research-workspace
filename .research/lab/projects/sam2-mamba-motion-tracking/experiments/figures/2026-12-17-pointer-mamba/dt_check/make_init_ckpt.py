"""Untrained (1) for spec 7.1 (pre-training difference of (1) from P0 on one DanceTrack sequence): a pilot (1)
checkpoint with pointer_mamba.w_out (weight and bias) set to zero, i.e. the initial value (_zero_linear). With
w_out = 0 the Mamba output s is 0 whatever the other weights, so the run equals the untrained (1).
Usage: python make_init_ckpt.py PILOT_CKPT OUT_CKPT"""
import sys

import torch

src, dst = sys.argv[1:3]
ck = torch.load(src, map_location="cpu", weights_only=False)
sd = ck["model"]
keys = [k for k in sd if "pointer_mamba.w_out." in k]
assert sorted(k.rsplit(".", 1)[1] for k in keys) == ["bias", "weight"], keys
for k in keys:
    sd[k] = torch.zeros_like(sd[k])
ck["init_from"] = {"source": src, "zeroed": keys}
torch.save(ck, dst)
print("zeroed", keys, "->", dst)
