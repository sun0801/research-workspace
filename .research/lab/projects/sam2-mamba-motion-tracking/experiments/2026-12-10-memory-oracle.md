# 記憶の汚染を GT オラクルで確かめる実験（確認点1）実験ログ

- spec：[2026-12-10-memory-oracle-contamination-spec.md](../specs/2026-12-10-memory-oracle-contamination-spec.md)
- コード：SAM2 repo（142、`/mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2`、dev `9d45d12`）の `scripts/oracle_memory_mot.py`（新規・未コミット）と、`runs/2026-12-10-memory-oracle/run_one.sh`
- 出力：`runs/2026-12-10-memory-oracle/<版>[_pro4500]/sam2_tiny/`

## 進み具合

### 2026-12-10
- 実装：`oracle_memory_mot.py`。runpy で `main_inference_mot.py` を包む。`sam2_base.py`・`sam2_video_predictor.py`・`main_inference_mot.py` は編集していない。
- CPU での確認：合成した output_dict に、SAM2.1 tiny の実際の重み（`memory_attention` だけ差し替えて入力を記録）を使った。
  - 除外フラグがないとき、a・d・e・de・r は元の `_prepare_memory_conditioned_features` と、記憶のテンソル・位置埋め込み・pointer のトークン数がビット単位で一致した。確かめたのは cond の直後、記憶が6枚に満たない時点、pointer の上限の前後を含む9時点。
  - フラグを付けたときの選び方：t-1・t-2 と 40〜50 を除外し、t=59 で確かめた。mask memory は 51〜56（t-1 を入れず、古い順に並ぶ）、pointer は 56〜51 と 39〜31 の15個になり、期待どおりだった。
  - c は、元の samurai_mode の分岐（KF のスコアなし）と6時点でビット単位で一致した。
  - テストスクリプト：`/tmp/claude-1123/-mnt-HDD10TB-2-aburatani-research-workspace/205d9038-80f9-4be9-8e5f-3ebb38c7aac5/scratchpad/test_oracle_cpu.py`（一時置き場）。
- GPU 1本での確認（a と T0_fill の md5 照合）：まだ回せていない。
  - 142 の2枚は、別のセッションの small の評価（`m2_small_20261210_fill`、50件）で埋まっている。
  - 141 GPU 2 は空いているが、141 のディスクには DanceTrack と `checkpoints/sam2.1_hiera_tiny.pt` がなく、起動直後に止まった。141 に tmux セッション `oracle_pilot` を作ったが、すぐに終了したので残っていない（12/10）。
