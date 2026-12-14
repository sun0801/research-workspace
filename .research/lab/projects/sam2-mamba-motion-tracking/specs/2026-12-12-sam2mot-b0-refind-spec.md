---
date: 2026-12-12
project: sam2-mamba-motion-tracking
type: spec
status: draft
tags: [spec, sam2mot, sam3, re-id, dancetrack]
---

# SAM2MOT に SAM 3 の拾い直しの処理を足した基準（B0）の spec（案）

## 目的

- [E0](../experiments/2026-12-12-reappearance-failure-types.md) では、S4 で16フレーム以上隠れた後の失敗 252件のうち、44% は元のトラックが消えた側だった。
  - その約半分は、最後の位置と再出現の位置が重なっていた。
  - S4 は lost が25フレーム続くとトラックを消し、lost のトラックは検出と合っても再プロンプトしない。この2つで取りこぼしていると見ている（未確認）。
- SAM 3 のトラッカーの処理を S4 に足した基準 B0 を作り、残った失敗で「再出現時の ID 付け直し（主手法の案）」の可否を決める。
- 学習はしない。

## 変更（SAM2MOT `2026_05_aburatani_sam2mot`、master から新しいブランチ `feat/b0-refind`）

各処理を config のフラグにし、既定は OFF にする（S4 と同じ出力）。値は SAM 3 の公式設定（`2026_04_aburatani_sam3/sam3/model_builder.py:745-762`）から取る。

| 略称 | 処理 | S4 との違い | 値 |
|---|---|---|---|
| B0-a | lost のトラックを消さない | `lost_tolerance` を無効にする | SAM 3 は hotstart の後は消さない |
| B0-b | lost・suspicious のトラックも、Object Addition の検出と合えば再プロンプトする | Q-R の `tr.status != "pending"` の条件を外す（`tracker.py:556`）。ただし1対1で合ったものだけ | IoU 0.1 超（`assoc_iou_thresh=0.1`）、曖昧な（1つの検出が複数のトラックと合う）ものは除く |
| B0-c | 新しいトラックの確定を遅らせる | 追加から15フレームは出力しない。その間に検出と合わないフレームが8以上なら消す | `hotstart_delay=15`、`hotstart_unmatch_thresh=8` |
| B0-d | 重なった2つのトラックのうち、最近隠れていた方を抑える | 新規 | `suppress_overlapping_based_on_recent_occlusion_threshold=0.7`。実装は SAM 3 の該当箇所を読んでから決める |

- 16フレームごとの再プロンプト（`recondition_every_nth_frame=16`）は、S4 の Q-R と役割が重なる。そのため、最初は入れない。B0-b の再プロンプトに `qr_min_interval=16` を付けるかは、パイロットで決める。

## 検証

1. 回帰確認：全フラグ OFF で、1系列の出力が S4 と md5 で一致すること（SAM2MOT の CLAUDE.md）。
2. smoke：dancetrack0043 で各フラグ ON。クラッシュせず、MOT 形式の検証を通ること。各処理の発動回数を stats に出す。
3. val 25系列：S4 → +a → +a+b → +a+b+c → +a+b+c+d の順に足す。HOTA・AssA・IDF1・IDSW を系列別にも保存する。
   - Hiera-large、o365tococo 検出、S4 と同じ設定。
4. 最も良い組み合わせの出力で、E0（`experiments/figures/2026-12-12-reappearance-failure-types/e0_failure_types.py`・`e0_oracle.py`）をやり直す。

## 主手法に進む基準（B0 の結果を見る前に固定）

- B0 の出力で、「消えた・重ならない」側（16フレーム以上）のオラクルが HOTA +1.0 以上なら、主手法（見失ったトラックと新しく現れた人の照合）の spec を書く。
- 未満なら、主手法は修論の今後の課題に回す。

## 計算の目安

- S4 の val 25系列は、large で1本あたり数時間（10/13 の記録を参照）。4本で 142 の2枚を1日。
- 手法1＋手法2の推論（12/11〜）が終わってから回す。

## 未決

- B0-d の実装の範囲（SAM 3 は全トラックをまとめて伝播する前提の処理なので、S4 の1トラック1 generator の形に移せるか）
- B0 を修論の比較に入れるか（SAM2MOT の改良として扱うと、本筋の「Mamba で時間方向の情報を持たせる」とは別の話になる）
