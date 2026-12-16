---
date: 2026-12-16
project: sam2-mamba-motion-tracking
type: experiment
status: running
tags: [analysis, mose, object-pointer, no-obj-ptr, occlusion, reappearance, sam2.1-small, P0]
---

# MOSE で長く消える物体に、SAM2（P0）は「いない」と判定し続けるか

## 事前に決めた判断基準（2026-12-16、ユーザー決定、結果を見る前）

- 分子は「いない判定が続いた」（n_noobj15 = 15）のイベント数、分母は対象イベントの全数（174 の予定。違ったら実際の数）とする。
- 割合が 70% 以上なら、限定版を本線の候補にする。限定版は、隠れる前の pointer の要約を、直前フレームの no_obj_ptr の枠にだけ足す入れ方。
- 割合が 70% 未満なら、全部の枠に足す置き換え形か、トークン追加を本線の候補にする。
- 「直前だけいない」は分子に含めない。

（この節は、GPU で推論した結果を集計する前に書いた。集計時点で対象イベントは GT だけから数えて 174 件で、予定と一致している。）

## 目的

object pointer に Mamba を入れる案（pointer案）の入れ方を決める前の計測。本学習ではない。

SAM2 では、物体スコア logit ≤ 0（閾値 `min_obj_score_logits` = 0）のフレームの object pointer は定数 `no_obj_ptr` に差し替わる（`sam2/modeling/sam2_base.py` 719-729行）。memory attention には、初出の条件フレームの pointer と直近15フレームの pointer が入る。そこで、GT が16フレーム以上続けて空になって再び現れる区間（以下「イベント」）で、

1. 消えている間、モデル自身も「いない」（logit ≤ 0）と判定し続けるか、別の何かを追い続ける（logit > 0）か
2. 再出現後に本人へ戻れるか

を数えた。判断（どの入れ方にするか）はここではしない。

## 条件

- モデル：SAM2.1 Hiera-small 公式重み（P0、`checkpoints/sam2.1_hiera_small.pt`、SHA-256 `6d1aa6f3…`）。Mamba・adapter なし、samurai_mode なし、eval。`min_obj_score_logits = 0`。num_maskmem = 7、max_obj_ptrs_in_encoder = 16。
- 精度：fp32（autocast なし）、TF32 無効（`torch.backends.cuda.matmul.allow_tf32 = False`、`cudnn.allow_tf32 = False`）。
- GPU：マシン 142、`CUDA_DEVICE_ORDER=PCI_BUS_ID CUDA_VISIBLE_DEVICES=0`、torch のデバイス名 `NVIDIA RTX A4000`（開始時 nvidia-smi で空きを確認）。
- SAM2 リポジトリ：`/mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2`、ブランチ dev、HEAD `7c18048edbc6db667f9559a7b8fe6226d27a0d81`。開始時の `git status --porcelain` は空（未コミットの変更なし）。リポジトリは編集せず、import だけした。
- プロンプトと追跡の経路：MOSE の J&F 評価入口（`training/mose_adapter_eval.py` → `training/eval_mose_fulltrack.py` の `evaluate_track`）と同じ。
    - 物体ごとに、その物体が最初に見えたフレームから動画の最後までを1本の列にする（`training/mose_fulltrack.index_trajectories`）。
    - 最初に見えたフレームにだけ、GT マスクから作った箱プロンプト（`sample_box_points`、ノイズ 0.1・上限 20px、seed 固定）を与える。以降はプロンプトなしで追跡する。
    - 画像は 1024×1024 にリサイズ。評価入口と同じく、`load_frame` のフレームごとの明るさ・コントラスト・彩度の小さな揺らぎ（seed 固定）が入る。予測マスクは `pred_masks_high_res` を元解像度へ bilinear で戻して logit > 0。
    - prompt の seed は評価入口と同じ形（1000003 + 物体の通し番号）。通し番号は、イベントを含む120動画の全物体（450本）を動画リスト順・物体 ID 順に並べたときの番号。
    - 評価入口の関数は bf16 の autocast が中に書かれていて精度を変えられないので、`evaluate_track` の中身を写した関数を書き、精度の切り替えとフレームごとの記録だけを足した（[track_events.py](figures/2026-12-16-pointer-noobj-mose-events/track_events.py)）。写しが正しいことは、bf16 にしたときに `evaluate_track` と logit・J が完全に一致する（差 0.0、2物体・各81フレーム）ことで確かめた（[check_replication.py](figures/2026-12-16-pointer-noobj-mose-events/check_replication.py)）。同じ2物体で fp32 と bf16 の logit の差は最大 0.64、logit の符号が変わったフレームは 0。
- 推論した物体：イベントを持つ148物体だけ（120動画）。全450物体だと pilot の速さ（0.288 秒/フレーム、54,406 フレーム）で約4.35時間となり4時間を超えるため、spec で必須とされたイベントの物体に絞った（20,264 フレーム）。
- 各 (フレーム, 物体) で保存したもの：物体スコア logit、予測マスクと自分の GT の J（IoU。両方空なら 1）、予測マスクの面積、GT の面積、予測マスクが自分以外の GT 物体と最も重なる IoU とその物体 ID。プロンプトのフレーム（最初に見えたフレーム）も記録したが、イベントの集計には出てこない。

## イベントの定義（事前に固定）

- 動画リスト：`training/assets/MOSE_short_clip_train_list.txt`（1,121動画、学習用の fit 分割）。注釈は `MOSE_release/train/Annotations/<video>/*.png`（値 = 物体 ID）。`._` で始まるファイルは除く。
- 物体ごとに GT が空でないフレームの列を作り、最初と最後の出現の間で、空のフレームが L ≥ 16 フレーム続く区間を1イベントとする。再出現フレーム r = 区間の直後の最初の見えるフレーム。
- 数えると 174 イベント、148物体（全2,789物体の 5.3%）、120動画で、事前の CPU 集計と一致した（[list_events.py](figures/2026-12-16-pointer-noobj-mose-events/list_events.py)）。全動画でフレーム番号は連番（抜けなし）。
- n_noobj15：r−15〜r−1 の15フレームのうち logit ≤ 0（pointer が no_obj_ptr になる）だったフレーム数。L ≥ 16 なので15フレームはすべて GT が空の区間の中にある。
- 分類：
    - 「いない判定が続いた」：n_noobj15 = 15（r の時点で直近15個の pointer がすべて no_obj_ptr）
    - 「直前だけいない」：r−1 が logit ≤ 0 で、n_noobj15 < 15
    - 「何かを追い続けた」：r−1 が logit > 0。消えていた区間中に、予測マスクが他の GT 物体と IoU ≥ 0.5 で重なったフレームがあれば「他の GT 物体に乗った」、なければ「乗っていない」
- 戻れたか：r〜r+7 のうち GT が見えているフレームの J の平均 ≥ 0.5 を「戻れた」とする。r+7 が動画の外に出る場合は、動画の中にあるフレームだけで平均する。
- 集計：[summarize_events.py](figures/2026-12-16-pointer-noobj-mose-events/summarize_events.py)

<!-- 以下、集計後に追記する -->
