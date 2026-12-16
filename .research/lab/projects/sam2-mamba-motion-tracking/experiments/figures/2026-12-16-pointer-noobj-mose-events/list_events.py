"""List MOSE v1 train (short-clip fit list) disappearance events: GT empty for >= 16 consecutive
frames between an object's first and last visible frame (spec fixed in the 2026-12-16 brief).

Frame positions are indices in the sorted frame list of the video (images with digit stems, same as
training/mose_fulltrack.index_trajectories). Mask files starting with "._" are ignored.
Writes events.json (events + per-video object ids + frame-id contiguity check).
"""
import json, os, sys
from multiprocessing import Pool
from pathlib import Path
import numpy as np
from PIL import Image

ROOT = Path("/mnt/HDD10TB-2/aburatani/dataset/MOSE-v1-data/MOSE_release/train")
LIST = Path("/mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2/training/assets/MOSE_short_clip_train_list.txt")
MIN_GAP = 16


def one(video):
    ipaths = {int(p.stem): p for p in (ROOT / "JPEGImages" / video).glob("*.jpg") if p.stem.isdigit()}
    mpaths = {int(p.stem): p for p in (ROOT / "Annotations" / video).glob("*.png") if p.stem.isdigit()}
    fids = sorted(ipaths)
    assert set(fids) == set(mpaths), video
    pres = {}
    for pos, fid in enumerate(fids):
        a = np.asarray(Image.open(mpaths[fid]).convert("P"))
        for o in np.unique(a):
            if o != 0:
                pres.setdefault(int(o), []).append(pos)
    events = []
    for o, idx in sorted(pres.items()):
        idx = np.asarray(idx)
        for k in range(len(idx) - 1):
            L = int(idx[k + 1] - idx[k] - 1)
            if L >= MIN_GAP:
                events.append({"video": video, "object_id": o, "first_visible_pos": int(idx[0]),
                               "last_visible_pos": int(idx[-1]), "gap_start_pos": int(idx[k] + 1),
                               "reappear_pos": int(idx[k + 1]), "L": L, "num_frames": len(fids),
                               "reappear_frame_id": fids[int(idx[k + 1])]})
    contiguous = fids == list(range(fids[0], fids[0] + len(fids)))
    return {"video": video, "num_frames": len(fids), "object_ids": sorted(pres), "events": events,
            "frame_ids_contiguous": contiguous, "first_frame_id": fids[0]}


if __name__ == "__main__":
    out = Path(sys.argv[1])
    videos = [l.strip() for l in LIST.read_text().splitlines() if l.strip()]
    with Pool(16) as p:
        res = p.map(one, videos)
    events = [e for r in res for e in r["events"]]
    n_obj = sum(len(r["object_ids"]) for r in res)
    ev_objs = {(e["video"], e["object_id"]) for e in events}
    ev_videos = [r["video"] for r in res if r["events"]]
    noncontig = [r["video"] for r in res if not r["frame_ids_contiguous"]]
    summary = {"videos": len(videos), "objects": n_obj, "events": len(events),
               "objects_with_event": len(ev_objs), "objects_with_event_frac": len(ev_objs) / n_obj,
               "videos_with_event": len(ev_videos),
               "noncontiguous_frame_id_videos": noncontig}
    print(json.dumps(summary, indent=1))
    out.write_text(json.dumps({"summary": summary, "events": events,
                               "event_videos": [{k: r[k] for k in ("video", "num_frames", "object_ids", "first_frame_id")}
                                                for r in res if r["events"]]}, indent=1))
