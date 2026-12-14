---
date: 2026-12-11
project: sam2-mamba-motion-tracking
source_todo: 12/11 MTG の次やること（今日のTODOの9件）
topic: 12/11 MTG 後の残りタスクの進め方
status: exploratory
tags: [brainstorm, research]
---

# 12/11 MTG 後の残りタスクの進め方

## 読み込んだ文脈

- [12/11 MTG 議事録](../../../lab/projects/sam2-mamba-motion-tracking/meetings/2026-12-11-mtg.md)、[今日のTODO](../../todos/2026-12-11.md)、プロジェクト README
- [修論の構成案](../../../lab/projects/sam2-mamba-motion-tracking/papers/master-thesis/2026-10-30-master-thesis-outline.md)
- [古い object pointer の試験（11/21、DanceTrack は保留）](../../../lab/projects/sam2-mamba-motion-tracking/experiments/2026-11-21-old-pointer-identity-probe.md)
- SAM2MOT の実験ログ（Hiera-large）、位置合わせの実験ログ（P0 = Hiera-small）

## 相談の出発点

12/11 MTG の次やること9件を、締切に合わせてどう進めるか。

## 締切（ユーザー確認 12/11）

- 修論のレビュー: 12/17（木）
- 定例 MTG: 12/18（金）
- 中間発表: 12/21（月）。修論発表の練習として、本番（11分＋2分）に合わせる

## 今回見えた方向性

### 3本の並行

| 本 | 中身 | 〜12/17 | 12/18〜12/21 | 12/22〜 |
|---|---|---|---|---|
| ① 修論・発表 | はじめに・関連研究・データセットの分析、結論の章の今後の課題、中間発表のスライド | 修論（本線） | スライド（12/18 MTG で見てもらう案） | 手法・実験の章、初稿 |
| ② 新しい手法 | object pointer の Mamba、空間方向の Mamba（ラスタスキャン） | 両方の spec と承認。空間方向は学習を先に回す | ― | pointer の実装・学習。良い方を本文、もう一方をアブレーション |
| ③ 結果の穴埋め | 手法1＋手法2、SAM2MOT に手法2 | 手法1＋2（推論だけ）。SAM2MOT は差し替えるだけで回る形に | ― | 決まった手法2を large で学習し SAM2MOT へ |

### 決まったこと（ユーザー 12/11）

- object pointer と空間方向は**ほぼ並列**で進める（pointer が本命扱いでも困らない）
- 位置合わせの損失は**手が空いたら1本だけ試す**（結論の章に回す案は採らない）

### 土台のサイズ（12/11 ユーザー承認）

- 開発・アブレーションは **small**（P0 = 公式 SAM2.1 small、位置合わせの4本と同じ）
- 実験1（手法1・手法2の比較）も small にそろえる。手法1は推論だけなので small で回し直せる。ViEW の tiny の表は参考扱い
- 実験2（SAM2MOT）は **large** のまま。最終の手法2だけ large でも学習する（本学習の前に、本番と同じコマンドで数更新を通して時間とメモリを測る）
- 全部 large にする案は、学習1本が重く、締切までに比べる本数が足りないので採らない。SAM2MOT を tiny/small に下げる案は、再現の値（68〜69）が使えなくなるので採らない

## object pointer の Mamba の spec の論点

1. 学習する系列の長さ: 今の8フレームの区間では、15フレームより先の記憶が学習されない。SAM2 固定なので pointer を書き出し、32〜64フレームで Mamba だけを学習する案（Mamba の出力が後の pointer を変える点は無視する近似）
2. 学習データ: MOSE で足りるか、DanceTrack train を使うか
3. 入れ方: pointer の列にトークンを足すか、古い pointer と置き換えるか
4. 11/21 の試験（保留）との関係は、性能で直接確かめると書く

## 空間方向の Mamba の spec の論点

- 11/5 の conv で空間を混ぜる②・②'は state の寄与を増やさなかった（I ≈ +0.01〜+0.07）。ラスタスキャン（画面全体を見る）との違いと、効かなかったときの扱いを先に書く

## 次アクション候補

- 空間方向の Mamba の spec 案
- object pointer の Mamba の spec 案
- 手法1＋手法2 の評価（small、推論だけ）
- 中間発表を 12/18 MTG で見てもらうかの確認

## 追記 12/11：並列の進め方

- object pointer の Mamba、空間方向の Mamba、手法1＋手法2（small の推論）は、ユーザーが別チャット3つで並列に進める。各チャットへの依頼文はこの会話で作った
- 空間方向の Mamba は、11/6 の記号の B（近傍と混ぜる、先生に不評）と混同しないよう「空間スキャン案」と呼ぶ

## 未解決の問い

- 中間発表に、新しい手法の途中経過を入れるか（12/21 までに結果は出ない見込み）
- small の学習済み Mamba を large にそのまま載せられるか（memory attention の幅はどのサイズも 256 だが、特徴の分布は違う）

## 関連ファイル

- [12/11 MTG 議事録](../../../lab/projects/sam2-mamba-motion-tracking/meetings/2026-12-11-mtg.md)
- [12/11 MTG 資料](../../../lab/projects/sam2-mamba-motion-tracking/materials/2026-12-11-weekly-progress-mtg-materials.md)
