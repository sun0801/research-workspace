"""V1 of spec 2026-11-17 stage 1-ViEW: BS_tiny_nockpt config vs T-Ab (A_corr_tiny_nockpt). CPU only."""
import hashlib, json, sys
import torch
from hydra import compose, initialize_config_module
from hydra.utils import instantiate
from omegaconf import OmegaConf
from training.utils.train_utils import register_omegaconf_resolvers

TAB_RUN = "runs/short_clip/A_corr_tiny_nockpt/20261126T202140+0900_26268cd"
register_omegaconf_resolvers()
initialize_config_module("sam2", version_base="1.2")
out = {}

def resolved(name):
    cfg = compose(config_name=f"configs/sam2.1_training/short_clip/{name}.yaml")
    cfg.launcher.experiment_log_dir = "X"
    c = OmegaConf.create(OmegaConf.to_container(cfg, resolve=False))
    return OmegaConf.to_container(OmegaConf.create(OmegaConf.to_yaml(c, resolve=True)))

def flat(d, p=""):
    if isinstance(d, dict):
        r = {}
        for k, v in d.items():
            r.update(flat(v, f"{p}.{k}" if p else str(k)))
        return r
    if isinstance(d, list):
        r = {}
        for i, v in enumerate(d):
            r.update(flat(v, f"{p}[{i}]"))
        return r if d else {p: []}
    return {p: d}

bs = resolved("BS_tiny_nockpt")
tab_file = OmegaConf.to_container(OmegaConf.load(f"{TAB_RUN}/config_resolved.yaml"))
tab_now = resolved("A_corr_tiny_nockpt")
fb, ft, fn = flat(bs), flat(tab_file), flat(tab_now)
diff = {k: (ft.get(k, "<missing>"), fb.get(k, "<missing>")) for k in sorted(set(fb) | set(ft)) if fb.get(k, "<missing>") != ft.get(k, "<missing>")}
out["diff_vs_TAb_run_config_resolved"] = diff
out["TAb_compose_now_vs_run_file"] = {k: (ft.get(k, "<missing>"), fn.get(k, "<missing>")) for k in sorted(set(fn) | set(ft)) if fn.get(k, "<missing>") != ft.get(k, "<missing>")}

# pilot differs only by stop_after_steps
fp = flat(resolved("pilot_BS_tiny_nockpt"))
out["pilot_diff_vs_BS"] = {k: (fb.get(k, "<missing>"), fp.get(k, "<missing>")) for k in sorted(set(fb) | set(fp)) if fb.get(k, "<missing>") != fp.get(k, "<missing>")}

# build the model as the trainer does (CPU)
cfg = compose(config_name="configs/sam2.1_training/short_clip/BS_tiny_nockpt.yaml")
model = instantiate(cfg.trainer.model, _recursive_=True)
ckpt_path = cfg.trainer.checkpoint.model_weight_initializer.state_dict.checkpoint_path
raw = open(ckpt_path, "rb").read()
sd = torch.load(ckpt_path, map_location="cpu", weights_only=False)["model"]
res = model.load_state_dict(sd, strict=False)
out["init_ckpt"] = {"path": ckpt_path, "sha256": hashlib.sha256(raw).hexdigest()}
out["missing_non_adapter"] = [k for k in res.missing_keys if not k.startswith("temporal_mamba_adapter.")]
out["missing_adapter_count"] = sum(k.startswith("temporal_mamba_adapter.") for k in res.missing_keys)
out["unexpected"] = list(res.unexpected_keys)
out["sam2_keys_loaded"] = len(sd)
out["hiera_params_M"] = round(sum(p.numel() for p in model.image_encoder.trunk.parameters()) / 1e6, 3)
tr = {n: tuple(p.shape) for n, p in model.named_parameters() if p.requires_grad}
out["trainable_count"] = len(tr)
out["trainable_numel"] = int(sum(p.numel() for p in model.parameters() if p.requires_grad))
out["trainable_all_adapter"] = all(n.startswith("temporal_mamba_adapter.") for n in tr)
tab = torch.load(f"{TAB_RUN}/checkpoints/checkpoint_22.pt", map_location="cpu", weights_only=False)["model"]
tab_ad = {k: tuple(v.shape) for k, v in tab.items() if k.startswith("temporal_mamba_adapter.")}
out["trainable_match_TAb_names_shapes"] = tr == tab_ad
out["TAb_adapter_numel"] = int(sum(v.numel() for k, v in tab.items() if k.startswith("temporal_mamba_adapter.")))
# SAM2 part of T-Ab checkpoint equals official tiny (so both runs start from same frozen SAM2)
out["TAb_sam2_equals_official_tiny"] = all(torch.equal(tab[k], sd[k]) for k in sd) and set(tab) - set(tab_ad) == set(sd)
ad = model.temporal_mamba_adapter
out["adapter"] = {"class": type(ad).__name__, **{k: getattr(ad, k, None) for k in
                  ("corr_method", "corr_feature", "corr_window", "corr_tau", "corr_block_k", "corr_block_transport", "per_object_state")}}
out["min_obj_score_logits"] = model.min_obj_score_logits
out["pred_obj_scores"] = model.pred_obj_scores
out["samurai_mode"] = getattr(model, "samurai_mode", None)
out["freeze_image_encoder_all_frozen"] = not any(p.requires_grad for p in model.image_encoder.parameters())
out["trainable_modules"] = model.trainable_modules
print(json.dumps(out, indent=1, ensure_ascii=False, default=str))
