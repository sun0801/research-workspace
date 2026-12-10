"""Spec 2026-11-17 (12/09) 4.3 "設定の照合": compose the new short-clip configs exactly as training/train.py
does (hydra compose + resolve) and print the flattened differences to a reference resolved config
(an earlier run's config_resolved.yaml, or another new config). Run from the SAM2 repo root with its venv:

  python <this> NEW_CONFIG REFERENCE   (REFERENCE: a config name or a path to config_resolved.yaml)
"""
import sys
from pathlib import Path

from hydra import compose, initialize_config_module
from omegaconf import OmegaConf

from training.utils.train_utils import register_omegaconf_resolvers

RUN_SPECIFIC = ("launcher.experiment_log_dir", "trainer.logging.log_dir", "trainer.logging.tensorboard_writer.path",
                "trainer.checkpoint.save_dir", "vos.train_transforms")


def resolved(name: str) -> dict:
    if name.endswith(".yaml") and Path(name).exists():
        return OmegaConf.to_container(OmegaConf.load(name), resolve=True)
    cfg = compose(config_name=f"configs/sam2.1_training/short_clip/{name}.yaml")
    cfg.launcher.experiment_log_dir = "/RUN_DIR"
    return OmegaConf.to_container(OmegaConf.create(OmegaConf.to_container(cfg, resolve=False)), resolve=True)


def flat(d, prefix=""):
    out = {}
    if isinstance(d, dict):
        for k, v in d.items():
            out.update(flat(v, f"{prefix}{k}."))
    elif isinstance(d, list) and any(isinstance(x, (dict, list)) for x in d):
        for i, v in enumerate(d):
            out.update(flat(v, f"{prefix}{i}."))
    else:
        out[prefix[:-1]] = d
    return out


if __name__ == "__main__":
    initialize_config_module("sam2", version_base="1.2")
    register_omegaconf_resolvers()
    a, b = flat(resolved(sys.argv[1])), flat(resolved(sys.argv[2]))
    for k in sorted(set(a) | set(b)):
        if a.get(k, "<missing>") != b.get(k, "<missing>"):
            tag = "  (run-specific path)" if k.startswith(RUN_SPECIFIC) else ""
            print(f"{k}: {b.get(k, '<missing>')!r} -> {a.get(k, '<missing>')!r}{tag}")
