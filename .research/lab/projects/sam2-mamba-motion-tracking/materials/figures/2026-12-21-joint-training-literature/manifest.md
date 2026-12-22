# Figure Manifest

## Source

- エントリ：[../../entries/2026-12-21-joint-training-literature.md](../../entries/2026-12-21-joint-training-literature.md)（12/23 MTG，手法1・手法2をつないだ学習の文献調査）．エントリは 01・05 だけを使い，全5枚は [詳しい説明版](../../2026-12-21-joint-training-literature-detail.md) で使う（2026-12-22）
- 生成：2026-12-21，`python3 -I joint_training_figs.py`．説明用の概念図で，データは使っていない
- 中身の根拠：[文献調査メモ](../../../../../../secretary/notes/brainstorm/2026-12-21-joint-training-literature.md)，[12/19 の検討メモ](../../../../../../secretary/notes/brainstorm/2026-12-19-method1-method2-joint-finetune.md)，[案A の spec 案](../../../specs/2026-12-19-method1-ft-on-m12-outputs-spec.md)，[案0a の実験ログ](../../../experiments/2026-12-19-m1m2-input-shift.md)

## Figures

| file | type | purpose | note |
|---|---|---|---|
| 01-current-structure.png | concept | 今の構成（推論の流れ）と，手法1・手法2を別々のデータ・損失で学習していること，argmax で勾配が切れること | 選択の式は `sam2_base.py` の重み付きスコア（12/19 メモで確認済み）．手法2の位置は 12/11 の図の注記（memory attention と mask decoder の間）に合わせた |
| 02-alternating-schemes.png | concept | 交互更新の仕方の比較（GAN・WGAN・TTUR・Faster R-CNN・先生の案）と収束の扱い | ブロックの長さは模式．GAN は論文の実験の k＝1，WGAN は n_critic＝5，Faster R-CNN は4段 |
| 03-dagger-retrain.png | concept | 左：実際の出力で学び直すループ（DAgger・DaD の考え方）．右：正解の付け方 (a)(b)(c) を box の中心の x 座標1本で比べた例 | 右の値（入力 8，GT 10，最良候補 12，次の GT 13）は説明用の例 |
| 04-selection-gradient.png | concept | 選択（argmax）の扱い3通り：定数として扱う，選択の期待損失，Gumbel・ST | 0.2・0.7・0.1 は説明用の例（各候補を選ぶ確率） |
| 05-plan-roadmap.png | concept | 進め方の案．上の段が本線の交互学習（案A → 案B → 案C），下の段が比較（案0d・案N）と別の手（案D・E） | GPU 時間は 12/19 の spec 案と検討メモの見積もり（未確認） |

## 確認

- 2026-12-21：5枚の PNG を開き，文字・矢印・枠の重なりがないことを確認した．03 の右で，(b)＝青の矢印が GT(t+1) の中心，(c)＝緑の矢印が正解候補の中心，(a)＝灰色の破線が「入力(t)＋GT の動き」の点に向くことを確認した（(a) の点は入力(t) の中心に GT(t)→GT(t+1) の移動を足した位置）
- 2026-12-21（ChatGPT のレビューの反映，ユーザー依頼）：02 の「先生の案」の右の文を「目的は和として立てられるが，argmax で勾配を切るので各更新はその勾配でない」に，03 の (a)〜(c) の説明を「(a) は比較に残す」形に，04 の中央の列を CE から期待損失 Σ p_i(1 − q_i) に変えた．05 は段階0（案0c・案0d）を先頭に置き，案S を案D＋E に，案C を MOSE の同じ動画での交互に替えた．4枚の PNG を開き，文字・矢印・枠の重なりがないことを確認した
- 2026-12-22（ChatGPT の説明を参考に分かりやすくする，ユーザー依頼）：03 の右を2次元の box の図から，数直線の例（入力 8・GT 10 → 最良候補 12・GT 13，(a)→11，(b)→13，(c)→12）に替えた．PNG を開き，矢印の先が目盛り 11・12・13 に合うこと，文字の重なりがないことを確認した
- 2026-12-22（案0c の結果の反映，ユーザー依頼）：05 の段階0 を案0c の結果（崩れた瞬間の 51% は予測＝GT で救える，30% はどこに置いても選べない）に，段階1 を案D・案E，段階2 を案A・案N に替えた．数値は [案0c の実験ログ](../../../experiments/2026-12-22-selection-oracle.md) と一致．PNG を開き，文字・矢印・枠の重なりがないことを確認した．スクリプトを回し直したので 01〜04 も作り直したが，中身は変えていない
- 2026-12-22（交互学習を本線にする，ユーザー依頼）：05 を，上の段に案0c → 案A → 案B → 案C（交互学習①〜③），下の段に案0d・案N・案D・案E を置く形に組み直した．PNG を開き，文字・矢印・枠の重なりがないことを確認した
