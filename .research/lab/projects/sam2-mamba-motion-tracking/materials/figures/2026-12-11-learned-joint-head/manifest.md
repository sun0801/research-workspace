# Figure Manifest

## Source

- 資料：[../../2026-12-11-weekly-progress-mtg-materials.md](../../2026-12-11-weekly-progress-mtg-materials.md)（12/11 MTG，手法2の位置合わせ：学習ベース（簡易版）の中身）
- 生成：2026-12-10，`python3 -I learned_joint_head.py`．説明用の概念図で，データは使っていない
- 中身の根拠：[spec](../../../specs/2026-11-17-alignment-correspondence-adapter-spec.md) の 3.2・3.3・5章（12/09 版）

## Figures

| file | type | purpose | note |
|---|---|---|---|
| 00-method2-alignment-overview.png | concept | 手法2（SAM2 の memory attention と mask decoder の間の Temporal Mamba）と，state を運ぶ位置合わせの場所 | 中間発表の「提案手法2」の図（[11-method2.png](../../../papers/2026-midterm/figures/2026-10-13-midterm-diagrams/png/11-method2.png)）の SAM2 の部分を切り出し，上に位置合わせの箱を足した．`method2_overview_from_midterm.py` |
| 01-learned-joint-structure.png | concept | 学習ベース（簡易版）の構成：固定の部品・学習する部品と，追跡の損失の勾配が通る所 | 11/27 の [01a](../2026-11-27-learned-correspondence/01a-learned-head-structure.png) は11/24 案（外観の特徴・信頼度 c・ヘッドを別に学習）で，簡易版とは違う |
| 01b-learned-head-patch.png | concept | 1つのパッチの移動の直し方（u₀ ＋ Δu を周りの4パッチから双線形で引く） | 11/27 の [01b-learned-head-cell.png](../2026-11-27-learned-correspondence/01b-learned-head-cell.png) の「マス」を「パッチ」にした版．`learned_head_patch.py`（11/27 の `learned_head.py` の写しで，(a) は出力しない）．11/27 の図はそのまま残す |
| 02-head-cnn.png | concept | 位置の直しのヘッド（3×3 conv ×4）の層ごとの中身・受容野・パラメータ数 | `head_cnn.py`．spec 12/09 版 5章の f_θ（入力 29ch，91,778 パラメータ）に合わせた．ユーザーが例に出した図は 12/08 版（54ch，106,178）の値 |

## 確認

- 2026-12-10：入力 29ch（類似度 25・u₀ 2・u₀ − r(p) 2），3×3 conv ×4・GELU，パラメータ数（29·64·9+64 ＋ 2×(64·64·9+64) ＋ 64·2·9+2 ＝ 91,778），Δu ＝ 1.0 × tanh，最後の層は 0 から，u₀ と C は勾配なし，運ぶのは 64段だけ，補助の損失なし，を spec と照合した．PNG を開き，文字と矢印の重なりがないことを確認した
- 2026-12-10（作り直し）：上の段「① どこから state を引くかを決める」，下の段「② 引いて Mamba を進める」に分け，u ＝ u₀ ＋ Δu の足し算を ＋ の丸で，勾配の流れを損失 → Mamba，state を引く所 → ヘッドの2本で描いた．中身（部品・学習するか・勾配の流れ）は前の版と同じで，spec との照合結果は変わらない．PNG を開き，文字と矢印の重なりがないことを確認した
- 2026-12-10（2回目の作り直し，ユーザーの例に合わせた縦の図）：01 を，基準案＝緑・ヘッド＝紫・u＝青で色分けした縦の流れにした．ヘッドの入力は 29ch（ユーザーの例の 54ch は 12/08 版の値で，12/09 版で 29ch に変更済み）．00 を新しく作った．Mamba の位置はポスターの図（memory attention と mask decoder の間）と spec 3.1 で確認．両方の PNG を開き，文字と矢印の重なりがないことを確認した
- 2026-12-10（3回目，ユーザー指定）：00 を中間発表の図から作り直した．切り出した図のうち，左上の「SAM2 の中（拡大）」を「SAM2（固定）」に，「追加（手法2）」を Temporal Mamba の下に移し，手法1の図から来る矢印の先を消した．PNG を開き，元の図の部品が欠けていないこと，足した箱・矢印・文字が重ならないことを確認した
- 2026-12-11（ユーザー指定）：用語を「マス」から「パッチ」にそろえた．00・01 はスクリプトの文字だけを替えて作り直し，01b は上の写しから新しく作った．注記は「パッチは 64×64 の特徴マップの1点（画像の 16×16 px）」．3枚の PNG を開き，文字と矢印の重なりがないことを確認した
- 2026-12-11（ユーザー依頼）：02 を作った．層ごとのパラメータ数（16,768・36,928・36,928・1,154，合計 91,778）と受容野（3・5・7・9）を計算で確かめた．PNG を開き，文字と枠の重なりがないことを確認した
