"""Compare the inputs of samples.jsonl of a run with T-Ab's (spec 2026-11-17 stage 1-ViEW, V2 / after training)."""
import json, sys
TAB = "runs/short_clip/A_corr_tiny_nockpt/20261126T202140+0900_26268cd"
KEYS = ["step", "epoch", "video", "object_id", "frames", "prompt", "prompt_points", "corrected_frames", "img_sum", "img_abs_sum"]
run = sys.argv[1]
def load(d):
    return [json.loads(l) for l in open(f"{d}/samples.jsonl")]
a, b = load(TAB), load(run)
n = len(b)
mism = {k: [r["step"] for r, s in zip(a[:n], b) if r.get(k) != s.get(k)] for k in KEYS}
print(json.dumps({"n_run": n, "n_tab": len(a), "mismatch_steps": mism,
                  "loss_equal": sum(r["loss"] == s["loss"] for r, s in zip(a[:n], b)),
                  "run_loss_finite": all(s["loss"] == s["loss"] and abs(s["loss"]) != float("inf") for s in b),
                  "run_loss_max": max(s["loss"] for s in b)}, indent=1))
ma, mb = json.load(open(f"{TAB}/manifest.json")), json.load(open(f"{run}/manifest.json"))
for k in ["init_checkpoint_sha256", "train_list_sha256", "frozen_params_sha256_at_start", "resumed_at_step",
          "trainable_param_names", "trainable_param_count", "frozen_param_count", "optimizer_groups", "no_weight_decay_params", "planned_updates"]:
    print(k, "same" if ma.get(k) == mb.get(k) else f"DIFF: {ma.get(k)!r} -> {mb.get(k)!r}"[:300])
print("adapter", mb.get("adapter")); print("device", mb.get("device_name"), mb.get("cuda_visible_devices"), mb.get("cuda_device_order"))
print("condition", mb.get("condition"), "stop_after_steps", mb.get("stop_after_steps"))
