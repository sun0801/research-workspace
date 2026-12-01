"""V1 of spec 2026-12-01-view-tiny-decoder-ft: B_decoder_tiny / C_corr_decoder_tiny_nockpt (and *_150). CPU only."""
import json, torch
from hydra import compose, initialize_config_module
from hydra.utils import instantiate
from omegaconf import OmegaConf
from training.utils.train_utils import register_omegaconf_resolvers
register_omegaconf_resolvers(); initialize_config_module("sam2", version_base="1.2")
TAB = "runs/short_clip/A_corr_tiny_nockpt/20261126T202140+0900_26268cd"
P = "configs/sam2.1_training/short_clip/"
def res(name):
    cfg = compose(config_name=P + name + ".yaml"); cfg.launcher.experiment_log_dir = "X"
    return OmegaConf.to_container(OmegaConf.create(OmegaConf.to_yaml(OmegaConf.create(OmegaConf.to_container(cfg, resolve=False)), resolve=True)))
def flat(d, p=""):
    if isinstance(d, dict):
        r = {}
        for k, v in d.items(): r.update(flat(v, f"{p}.{k}" if p else str(k)))
        return r
    if isinstance(d, list):
        r = {}
        for i, v in enumerate(d): r.update(flat(v, f"{p}[{i}]"))
        return r if d else {p: []}
    return {p: d}
def diff(a, b):
    fa, fb = flat(a), flat(b)
    return {k: (fa.get(k, "<none>"), fb.get(k, "<none>")) for k in sorted(set(fa) | set(fb))
            if fa.get(k, "<none>") != fb.get(k, "<none>") and "experiment_log_dir" not in k and not k.endswith("log_dir") and not k.endswith("save_dir")}
out = {}
tab_file = OmegaConf.to_container(OmegaConf.load(f"{TAB}/config_resolved.yaml"))
out["C_vs_TAb_run"] = diff(tab_file, res("C_corr_decoder_tiny_nockpt"))
out["B_vs_B_decoder_now"] = diff(res("B_decoder"), res("B_decoder_tiny"))
out["B150_vs_B"] = diff(res("B_decoder_tiny"), res("B_decoder_tiny_150"))
out["C150_vs_C"] = diff(res("C_corr_decoder_tiny_nockpt"), res("C_corr_decoder_tiny_nockpt_150"))
out["pilotB_vs_B150"] = diff(res("B_decoder_tiny_150"), res("pilot_B_decoder_tiny_150"))
out["pilotC_vs_C150"] = diff(res("C_corr_decoder_tiny_nockpt_150"), res("pilot_C_corr_decoder_tiny_nockpt_150"))
tab = torch.load(f"{TAB}/checkpoints/checkpoint_22.pt", map_location="cpu", weights_only=False)["model"]
tab_ad = {k: tuple(v.shape) for k, v in tab.items() if k.startswith("temporal_mamba_adapter.")}
for name in ["B_decoder_tiny", "C_corr_decoder_tiny_nockpt"]:
    cfg = compose(config_name=P + name + ".yaml")
    m = instantiate(cfg.trainer.model, _recursive_=True)
    sd = torch.load(cfg.trainer.checkpoint.model_weight_initializer.state_dict.checkpoint_path, map_location="cpu", weights_only=False)["model"]
    r = m.load_state_dict(sd, strict=False)
    tr = {n: tuple(p.shape) for n, p in m.named_parameters() if p.requires_grad}
    dec = {n: s for n, s in tr.items() if n.startswith("sam_mask_decoder.")}
    ad = {n: s for n, s in tr.items() if n.startswith("temporal_mamba_adapter.")}
    a = getattr(m, "temporal_mamba_adapter", None)
    out[name] = {"missing": len(r.missing_keys), "missing_non_adapter": [k for k in r.missing_keys if not k.startswith("temporal_mamba_adapter.")],
                 "unexpected": r.unexpected_keys, "trainable": len(tr), "decoder": len(dec), "decoder_numel": sum(torch.Size(s).numel() for s in dec.values()),
                 "adapter": len(ad), "adapter_match_TAb": (ad == tab_ad) if ad else None, "other_trainable": [n for n in tr if n not in dec and n not in ad],
                 "trainable_modules": m.trainable_modules, "min_obj_score_logits": m.min_obj_score_logits, "samurai_mode": getattr(m, "samurai_mode", None),
                 "image_encoder_frozen": not any(p.requires_grad for p in m.image_encoder.parameters()),
                 "hiera_M": round(sum(p.numel() for p in m.image_encoder.trunk.parameters()) / 1e6, 3),
                 "adapter_cfg": None if a is None else {k: getattr(a, k, None) for k in ("corr_method", "corr_feature", "corr_window", "corr_tau")},
                 "adapter_ckpting": None if a is None else str(getattr(a, "checkpointing", None))}
print(json.dumps(out, indent=1, ensure_ascii=False, default=str))
