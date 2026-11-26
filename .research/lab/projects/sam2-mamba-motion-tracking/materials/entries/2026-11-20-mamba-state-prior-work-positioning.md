---
date: 2026-11-20
project: sam2-mamba-motion-tracking
type: mtg-entry
status: used
used_in: .research/lab/projects/sam2-mamba-motion-tracking/materials/2026-11-27-weekly-progress-mtg-materials.md
---

<!-- 11/20 MTG の資料用に下書きしたが、先行研究を読み込む時間がなく、ユーザーの判断で 11/27 以降に回した。11/17 のエントリ（stateの持ち方）の先行研究の部分を、位置づけ中心に組み直したもの。TV3S は window ごと（11/20 訂正済み）。AUSM・イベントカメラの SSM は、ユーザー自身はまだ論文を確認していない。 -->

## マスごとにstateを持つMambaの先行研究と、本研究の位置づけ

- 前回の宿題「Mambaの入れ方（シリアル＝ラスタースキャン／並列＝マスごと）を、入れる場所ごとに検討する。Vision Mamba系の先行研究を調べる」への答え。論文を開いて確かめた
- 結論：今の場所（デコーダの入口）は、今のままマスごとにstateを持つ形（並列）にする。マスごとにstateを持つMambaはすでにあるが、stateを動きに合わせて運ぶ例は見つからなかった

![](../figures/2026-11-20-state-transport-positioning/00-state-transport-positioning.png)

- 図の見方：濃い青が物体で、t−1 → t で右へ1マス動く。オレンジはMambaのstate、紫はRNNのhidden state、線はそのマスの記憶が次のフレームでどこへ行くか。黒の両矢印は、空間方向に混ぜる部品（attention）。4×4に簡略化した説明用の図
- 左（先行研究のMamba）：記憶は同じ位置に残り、物体が動くと背景のマスに残る。ずれは、空間方向に混ぜる部品で吸収している。TV3Sは単位がマスではなく20×20のwindowだが、位置が固定な点は同じ
- 中（RNN）：位置ごとの記憶をflowで運ぶ考え方は、Mamba以前からある
- 右（本研究）：Mambaのstateを、対応（A-b・位置合わせ）に沿って運ぶ

| 論文 | 何をしているか | 空間方向のずれの扱い |
|---|---|---|
| [TV3S](https://arxiv.org/abs/2503.20824)（動画セマンティックセグメンテーション。英論文紹介で発表済み） | 特徴マップを20×20のwindowに分け、windowの中のtokenを1列に並べてMambaに通す。stateはwindowごとに1つで、次のフレームへ持ち越す。マスごとではなく、windowの中はシリアル、windowの間は並列 | Swinと同じく、windowを半分ずらしたもう1系統（別のstate）で隣のwindowと混ぜる。attentionではない。windowの位置は固定で、動きに合わせて動かさない |
| [AUSM](https://arxiv.org/abs/2508.19242)（動画セグメンテーション） | 時間方向のMambaをピクセルごとに動かす（1/8解像度）。16フレームまでで学習 | self-attentionで混ぜる。動きの補正は書かれていない。MOSEではSAM2を下回る（62.1 対 76.6〜77.9） |
| [State Space Models for Event Cameras](https://arxiv.org/abs/2402.15584)（CVPR 2024） | マスごとに系列を並べ、stateを持ち越す（公式コードで確認） | 各時刻のattentionで混ぜる |
| [BasicVSR](https://arxiv.org/abs/2012.02181)・[STGRU](https://arxiv.org/abs/1612.08871)・[Memory Warps](https://arxiv.org/abs/1803.10861)（RNN） | 再帰する特徴・hidden stateをflowで運んでから更新する | 運ぶ（BasicVSRで、位置合わせなしだと −1.19 dB） |

- Mambaのstateをflowや対応で運ぶ例は、11/17の検索でも11/2のサーベイでも見つからなかった（検索は数回で、「ない」とは断定できない）
- シリアル（画面を1列に読む）にしない理由：stateが半分に減るまでは、学習済みのV3で約11ステップ。シリアルでは1ステップ＝1マスなので、64×64の1フレーム分先に残るのは最大でも2%で、前のフレームの情報がほぼ届かない。stateがマスに結び付かないので、位置合わせも使えない
- シリアルと並列を、未来を見ない設定で直接比べたのは1本だけ（[動画生成](https://arxiv.org/abs/2505.20171)）。並列が最も悪かった（SSIM 並列 0.766、シリアル 0.845）。論文が挙げる理由は「空間の相関を失う」ことで、動きによるずれではない
- 気になること
    - 新しさは「Mambaのstateを運ぶ」点にあり、比べる相手はRNNで記憶を運ぶ手法になる。RNNとの違い（長い記憶、選択的な更新）を示す必要がある
    - 検討した場所はデコーダの周りだけ。デコーダ以外（画像エンコーダの中、メモリ側、token側）はまだ検討していない
- 詳細: [検討メモ](../../../../../secretary/notes/brainstorm/2026-11-17-state-design-serial-vs-parallel.md)（2.2節・2.4節に論文ごとの確認内容）、[stateの残り方の実験ログ](../../experiments/2026-11-17-mamba-state-time-constants.md)
- **→ 相談（時間があれば）：手法2の新しさを「Mambaのstateを動きに合わせて運ぶ」とし、比べる相手をRNNの記憶を運ぶ手法（BasicVSRなど）に置く、でよいか（ViEW・修論の関連研究）**
