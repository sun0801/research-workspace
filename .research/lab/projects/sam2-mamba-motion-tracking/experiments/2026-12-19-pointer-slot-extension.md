---
date: 2026-12-22
project: sam2-mamba-motion-tracking
tags: [experiment, object-pointer, sam2, dancetrack, mose, inference-only]
related_spec: ../specs/2026-12-19-pointer-slot-extension-spec.md
---

# pointer の枠を増やす（枠拡張）：実装・単体確認・本評価

spec：[2026-12-19-pointer-slot-extension-spec.md](../specs/2026-12-19-pointer-slot-extension-spec.md)（12/22 承認）。スクリプト・集計は [figures/2026-12-19-pointer-slot-extension/](figures/2026-12-19-pointer-slot-extension/)。

- 12/22 19:2x、VS Code のセッション「メモリ拡張」から、実装〜片付けまでを引き継いだ（ユーザーの指示「研究ws②に全部渡して」の伝達。spec の承認・実装開始の承認・GPU（141 の A4000×3）・tmux `slot_141g0`〜`slot_141g2` の作成・`_ptr` の片付けは、ユーザーが決めたものとして伝えられた）。

## 実装（12/22、142 の SAM2 本体 `dev`）

- コミット `b2c8afa`（`8067772` の次、push しない）。コミットの前に、142 の本体の作業ツリーから動いているジョブがないことを `ps` で確かめた。
  - `sam2_base.py`：`obj_ptr_tpos_max_frames=None` を足した。整数 M なら時間の位置の分母を `min(num_frames, M) − 1` にする。`mem_debug` があるときだけ、読んだ pointer の元フレーム・距離・種類（cond／non_cond／unselected_cond）と分母を記録する。
  - `main_inference_mot.py`：`--max_obj_ptrs`・`--obj_ptr_tpos_max_frames`（単一系列と一覧の両方）。build と追加の重みの読み込みの後で属性に入れ、`[INFO] pointer slots: {...}` に効いた値・`samurai_mode`・`use_obj_ptrs_in_encoder` を出す。
  - `mose_adapter_eval.py`：`--max-obj-ptrs`・`--obj-ptr-tpos-max-frames`・`--only-objects`（全軌跡の通し番号 i を保ったまま、指定の軌跡だけ評価する）。`pointer slots: {...}` を出し、manifest と summary に `pointer_slots` を残す。
  - どちらも引数なしなら属性を上書きしない。指定する値は2以上。

## worktree・tmux（作成・削除）

| 日時 | ホスト | 内容 |
|---|---|---|
| 12/22 19:31 | 141 | 142 から `git fetch`（ssh）で `b2c8afa` を取り込み、worktree `/mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2_slot`（detached、`b2c8afa`）を作った。141 の本体は `dev`・`7c18048` のまま。worktree の中に `checkpoints/sam2.1_hiera_small.pt`（→ 本体、md5 `51713b3d…`）と `results/pointer_slot_20261219`（→ 本体の `runs/pointer_slot_20261219/dancetrack`）のリンクを作った。`data` はコミット済みのリンク（→ `2025_04_aburatani_samurai/data`、val 25系列が読める） |
