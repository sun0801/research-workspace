"""Spec 2026-11-17 (12/09) 4.3 "閾値と土台の照合" for one short-clip run (pilot or main): the threshold the training
and the val-25 used (the trainer's model is built from ``config_resolved.yaml``; val-25 runs on the same object),
and the base it was initialized from (config, manifest, SHA-256 of the file).

  python check_run_threshold_base.py RUN_DIR     (SAM2 repo root as cwd, its venv, PYTHONPATH=$PWD)
"""
import hashlib
import json
import sys
from pathlib import Path

from hydra.utils import instantiate
from omegaconf import OmegaConf

P0_SHA = "6d1aa6f30de5c92224f8172114de081d104bbd23dd9dc5c58996f0cad5dc4d38"


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


run = Path(sys.argv[1])
cfg = OmegaConf.load(run / "config_resolved.yaml")
manifest = json.loads((run / "manifest.json").read_text())
model = instantiate(cfg.trainer.model, _recursive_=True)
base = Path(cfg.trainer.checkpoint.model_weight_initializer.state_dict.checkpoint_path)
out = {
    "run": str(run),
    "config_min_obj_score_logits": cfg.trainer.model.get("min_obj_score_logits"),
    "train_model_min_obj_score_logits": float(model.min_obj_score_logits),
    "config_base": str(base), "base_sha256": sha256(base),
    "manifest_init_checkpoint": manifest["init_checkpoint"],
    "manifest_init_checkpoint_sha256": manifest["init_checkpoint_sha256"],
    "adapter": manifest["adapter"], "resumed_at_step": manifest["resumed_at_step"],
    "git": {k: manifest["git"][k] for k in ("commit", "dirty")}, "device_name": manifest["device_name"],
}
out["pass"] = (out["config_min_obj_score_logits"] == 0 and out["train_model_min_obj_score_logits"] == 0.0
               and out["base_sha256"] == P0_SHA == out["manifest_init_checkpoint_sha256"]
               and out["resumed_at_step"] == 0)
print(json.dumps(out, indent=2))
