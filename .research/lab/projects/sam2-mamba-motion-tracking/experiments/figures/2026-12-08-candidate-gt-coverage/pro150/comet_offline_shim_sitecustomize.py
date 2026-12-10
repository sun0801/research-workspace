# 150 has no ~/.comet.config (API key), so Comet's online Experiment() raises. Replace it with OfflineExperiment
# (same logging API, writes a local zip) for the 150 runs only. Tracking outputs are not touched by Comet.
import os
import comet_ml

_OFF = os.environ.get("COMET_SHIM_DIR", "/tmp/comet_offline_fill2")


def _offline(*args, **kwargs):
    kwargs.setdefault("offline_directory", _OFF)
    return comet_ml.OfflineExperiment(*args, **kwargs)


comet_ml.Experiment = _offline
