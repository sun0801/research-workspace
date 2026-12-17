"""Spec 8 (pilot): for (1) token the sequence "not read -> read for the first time -> read again" did not occur
naturally in the 20 pilot updates (t_v exists from the prompt frame on), so it is made with a test input: the same
training sample with a box prompt on its first frame (a mask prompt sets the logit from the mask, +10, without the
score head) and the object-score head pushed to -1e4 (every final logit <= 0, so t_v never exists and the added
token is never read), then the same sample (box prompt, plain head) twice.
Pass: (a) forced: mamba_reads == 0 and every pointer_mamba grad is None or 0 (the trainer skips the step);
(b) first read (W_out = 0): reads > 0, W_out grad != 0, every upstream grad == 0;
(c) after one AdamW step on (b)'s grads (W_out != 0 now): reads > 0 and upstream grads != 0.
Run in the _ptr worktree: PYTHONPATH=. python <this> (CUDA_DEVICE_ORDER=PCI_BUS_ID, one GPU)."""
import torch
from hydra.utils import instantiate

from training.check_pointer_mamba import box_prompt, build, train_sample

device = torch.device("cuda:0")
print("device", torch.cuda.get_device_name(0))
model, cfg = build("token", device)
loss_fn = instantiate(cfg.trainer.loss.all)
ptr = dict(model.pointer_mamba.named_parameters())
for p in model.parameters():
    p.requires_grad_(False)
for p in ptr.values():
    p.requires_grad_(True)
opt = torch.optim.AdamW(ptr.values(), lr=3e-4, weight_decay=0.1)
sample, _ = train_sample("reappear", 0)
model.ptr_fixed_prompt = box_prompt(sample.masks[0], device, seed=7)
print("sample", sample.kind, sample.video, sample.object_id, "T", sample.num_frames, "h0", sample.h0)


def run(force_absent):
    hook = None
    if force_absent:
        hook = model.sam_mask_decoder.pred_obj_score_head.register_forward_hook(lambda m, i, o: o - 1e4)
    opt.zero_grad(set_to_none=True)
    try:
        torch.manual_seed(5)
        with torch.autocast("cuda", dtype=torch.bfloat16):
            outs = model(sample)
            last = model.ptr_last
            loss = {k: v / len(outs) for k, v in loss_fn(outs, last["targets"]).items()}["core_loss"]
        if loss.requires_grad:
            loss.backward()
    finally:
        if hook is not None:
            hook.remove()
    g = {k: (0.0 if p.grad is None else float(p.grad.float().norm())) for k, p in ptr.items()}
    up = max(v for k, v in g.items() if not k.startswith("w_out."))
    wo = max(v for k, v in g.items() if k.startswith("w_out."))
    return last["mamba_reads"], wo, up, bool(loss.requires_grad)


reads, wo, up, rg = run(True)
a = reads == 0 and wo == 0 and up == 0
print(f"(a) forced absent: reads {reads}, W_out grad {wo:.3e}, upstream max {up:.3e}, loss requires_grad {rg} -> "
      f"{'PASS' if a else 'FAIL'}")
reads, wo, up, _ = run(False)
b = reads > 0 and wo > 0 and up == 0
print(f"(b) first read: reads {reads}, W_out grad {wo:.3e}, upstream max {up:.3e} -> {'PASS' if b else 'FAIL'}")
opt.step()
reads, wo, up, _ = run(False)
c = reads > 0 and wo > 0 and up > 0
print(f"(c) read again: reads {reads}, W_out grad {wo:.3e}, upstream max {up:.3e} -> {'PASS' if c else 'FAIL'}")
print("token unread -> first read -> read again:", "PASS" if a and b and c else "FAIL")
