---
date: 2026-12-11
project: sam2-mamba-motion-tracking
source_todo: 空間方向の Mamba（ラスタスキャン）を試し、入れる・入れないをアブレーションで比べる（12/11 MTG）
topic: 空間スキャン案（空間方向の Mamba をマスクデコーダの前に入れる）の spec の論点
status: exploratory
tags: [brainstorm, research, sam2, temporal-mamba, spatial-scan]
---

# 空間スキャン案の spec の論点

呼び方：この案は「空間スキャン案」と呼ぶ。11/6 以降の記号の B（conv で近傍と混ぜる、旧②・②'）と混同しない。

## 読み込んだ文脈

- [12/11 MTG 議事録](../../../lab/projects/sam2-mamba-motion-tracking/meetings/2026-12-11-mtg.md)「今後の方針：object pointer と空間方向の Mamba」
- [12/11 MTG 後の進め方](2026-12-11-post-mtg-task-plan.md)
- [11/4 の B の spec](../../../lab/projects/sam2-mamba-motion-tracking/specs/2026-11-04-temporal-mamba-spatial-mixing-spec.md)と README の「11/5 空間方向の混合」（I ≈ +0.01〜+0.07、区間は0を含む）
- [12/09 の P0 の上の4本](../../../lab/projects/sam2-mamba-motion-tracking/experiments/2026-12-09-alignment-p0-training.md)
- [11/17 シリアルか並列か](2026-11-17-state-design-serial-vs-parallel.md)（先行研究の表、state の時定数の計測）、[11/13 MTG](../../../lab/projects/sam2-mamba-motion-tracking/meetings/2026-11-13-mtg.md)の「state の持ち方」
- SAM2 repo `dev`（`7c18048`）の `sam2/modeling/temporal_adapters.py`（`PyramidAdapter`＝V3、`SpatialPyramidAdapter`＝B）。読み取りだけ
- `.venv-sam2` で `sam2._C` が読めること（torch 2.10.0+cu128、12/11 確認）。`mamba_ssm` 2.3.1、`causal_conv1d` はない（`Mamba` の並列スキャンは `nn.Conv1d` の経路で動く）

## 前提（今の手法2）

- V3：memory attention を通った後の物体ごとの特徴（64段 `pix_feat`、128・256段の高解像度特徴）で、**マスごとに独立した時間方向の Mamba** を持つ（並列）。出力は `feature + α·W_out(h)`、`W_out` は 0 初期化。マスどうしは混ざらない。
- 対応なし(10ep)（`P0_none_f8_e10`、A4000 で学習）：持ち越し J&F 77.71、単独の R +0.06 [−0.66, +0.82]。P0 は 76.98。
- 12/09 の4本はどれも P0 との差 +0.35〜+0.94pp、区間の幅は ±0.8〜1.1pp 程度。単一 seed で判定がつくのは、おおよそ +1pp 前後から。

## 論点1：B と何が違うか

| | B（11/5、②・②'） | 空間スキャン案 |
|---|---|---|
| 混ぜる範囲 | 7×7（±3マス。②は書き込み・読み出しで ±6マス） | 64×64 の画面全体（4,096マスを1列にして読む） |
| 混ぜ方 | 学習後は固定の重み。どの画像・どの場所でも同じ足し方 | Mamba の選択的スキャン。何を運び何を忘れるか（Δ・B・C）が、マスごとの中身で変わる |
| 遠くまで届くか | 届かない（カーネルの外はゼロ） | 原理上は画面全体。実際に届く距離は入力しだいで、初期値の時定数は半減が中央値で約11マス、長いチャネルは数百マス（11/17 の計測） |
| 先行研究での位置 | ConvS5 型 | Vision Mamba・VMamba 型。11/13 MTG で先生が言った「シリアルが主流」の形 |
| 部品の統一 | Mamba とは別の conv | 時間方向も空間方向も Mamba |

- 先生の不評は「固定位置の畳み込みで混ぜるだけ」（11/6）。空間スキャン案の違いは、**範囲（局所→画面全体）**と**中身で選ぶか（固定→選択的）**の2点で言う。
- 置く場所は B の読み出し側（②）に近い（下の推奨）。これは隠さず、「同じ場所で、混ぜ方を局所の固定 conv から画面全体の選択的スキャンに替えた」と言う方が、アブレーションとして読みやすい。

## 論点2：入れる位置とスキャンの順序

### 位置の候補

| 候補 | 中身 | 評価 |
|---|---|---|
| **A. V3 の後（推奨）** | 64段の V3 の出力 h（`W_out` の前）を空間スキャンで画面全体に混ぜ、h' を `W_out` と128段への上からのつなぎに渡す | memory attention の self-attention より後ろなので役割が重ならない。マスごとの state から読んだもの（物体が動くと古いマスに残る）を、画面全体に配れる |
| B'. V3 の前 | 64段の V3 の入力を先にスキャンで混ぜる | 直前の memory attention がすでに画面全体の self-attention をしているので、ほぼ同じことの繰り返しになる |
| C. 置き換え（10/18 の V4） | V3 をやめ、4,096マスを1列に読んで最後の state を次のフレームへ渡す | 11/17 の計測で、1フレーム（4,096マス）先に残るのは最大2%。時間方向の記憶にならず、「長い系列を扱える」という軸と合わない。マスごとの state（位置合わせの土台）もなくなる |

- 推奨は A。時間方向の記憶は V3 のマスごとの state（物体ごと）が持ち、空間スキャンはそれを画面全体から読めるようにする部品、と役割を分ける。11/17 の調査で、マスごとの state を使う先行例（AUSM：attention、TV3S：shift、ConvS5：conv）はどれも空間を混ぜる部品を別に持っていた。B はその局所版、空間スキャン案は大域版にあたる。
- スキャンの state はフレームをまたがない（毎フレーム0から）。持ち越しても届かない（上の C の理由）ので、学習を単純にする。
- 128・256段は変えない。
- 恒等の初期化：スキャンの出力層を0で始め、h' = h + スキャンの出力 とする。学習前は V3（対応なし）と一致し、V3 の `W_out` も0なので P0 とも一致する。

### スキャンの順序

| 候補 | 中身 | 評価 |
|---|---|---|
| 1方向（ラスタ） | 左上→右下 | 各マスは自分より前（上・左）のマスからしか受け取れない。物体が上・左へ動くと、古い位置の情報を新しい位置で読めない |
| **2方向（推奨）** | ラスタ順と逆順。方向ごとに別の重み（Vim と同じ） | どのマスも画面全体から受け取れる最小の形。Vim の双方向化はセグメンテーションで +3.6 mIoU（ADE20K、Table 4） |
| 4方向 | 行優先・列優先 × 順・逆（VMamba の cross-scan） | 縦の隣が近くなる。計算は2倍。VMamba の ImageNet で単方向との差 0.34（DWConv あり） |

- 推奨は2方向。4方向は、余裕があるときの追加の条件にする（主の比較には入れない）。
- 位置埋め込みは足さない（VMamba と同じ）。Mamba の causal conv と減衰が位置の手がかりになる（Demystify Mamba）。縦の隣が64マス離れる弱点は残る。

## 論点3：比較の設定

- 学習：対応なし(10ep) と同じ（P0 固定、閾値 0、8フレーム、10 epoch＝11,210更新、seed 123、checkpointing あり、LR・weight decay の規則も同じ）。違いは adapter の種類とスキャンの設定だけにする。
- **学習の GPU を RTX A4000 にそろえる**（対応なしは A4000 で学習）。12/09 の比較2・5は学習の GPU が違い、差を GPU と分けられなかった。
- 評価：MOSE tuning 125動画・313物体、持ち越しと reset1、A4000、同じ評価入口。`checkpoint_10.pt`（val-25 は選択に使わない）。
- 比べるもの（動画単位の paired bootstrap、10,000回、seed 123）
  - 主：空間スキャン − 対応なし（持ち越しの J&F）＝「入れる・入れない」
  - 副：R(空間スキャン) − R(対応なし)、空間スキャン − P0、単独の R、内訳分析・logit（既存の `compare.py`・`breakdown.py`・`secondary_table.py`）
- DanceTrack val 25系列の HOTA（余裕があれば）：空間スキャンと対応なし(10ep) の両方を、閾値 0・後処理あり（ログに「Skipping the post-processing」が出ないこと）で回し、系列単位の paired bootstrap。
- 条件つきの対照：主が「上がった」ときだけ、**混ぜない版**（同じ Mamba を各マスに長さ1の系列として当てる。パラメータの数は同じで、空間方向には混ぜない）を1本学習し、上がった分が「混ぜたこと」によるのか「パラメータが増えたこと」によるのかを分ける。主が判定できなかったときは回さない。

## 論点4：判断の基準と、効かなかったときの扱い

- 判定（結果を見る前に決める）：主の 95% 区間の下限 > 0 で「上がった」、上限 < 0 で「下がった」、それ以外は「判定できなかった」。
- 判定できなかったとき
  - seed を足さない。設定を変えて回し直さない（締切。4方向などは別の条件として、余裕があるときだけ）。
  - 修論ではアブレーションの1行にする：「空間スキャンを入れる・入れない：差 x [区間]、判定できなかった」。
  - 11/5 の B と合わせて、「局所（B）でも画面全体（空間スキャン）でも、空間方向に混ぜることでは state の寄与は増えなかった」と書ける。これは「足りないのは空間ではなく時間方向（長い系列）」という読みの材料になり、object pointer の案を本文にする理由の1つに使える（ただし B は F0・22 epoch で条件が違うので、数値は並べない）。
- 下がったとき：同じくアブレーションに載せ、内訳分析で何が増えたかを書く。
- pointer 案との本文・アブレーションの決め方（案）
  - 片方だけ「上がった」→ その方を本文。
  - 両方「上がった」／両方「判定できなかった」→ 点推定では決めない。両方の差と区間、「長い系列」の軸との合い方を並べて MTG で決める。
  - 2つの案で共通の基準（P0、対応なし(10ep)）と評価の設定をそろえる必要がある。pointer 案のチャットにも伝える。

## 反例・リスク

- memory attention の self-attention がすでに画面全体を混ぜている。V3 の後に置いても、V3 の出力が小さい（state の寄与が 0 付近）ままなら、配るものがなく、効かない可能性が高い。
- パラメータが増える（推定で約0.9M。V3 は 570,563）。上がっても、混ぜたことの効果とは限らない（上の条件つきの対照で分ける）。
- 4,096 の長さの選択的スキャンの速さとメモリは未計測（`causal_conv1d` なし）。pilot で測る。
- 位置埋め込みがないので、縦方向の関係は弱い。
- 単一 seed。

## Spec 化候補

- 題（案）：空間スキャン案：V3 の後に双方向の空間 Mamba を入れる（P0、8フレーム、10 epoch）
- 実装の範囲（案。実装開始の承認後）：`temporal_adapters.py` に新しいクラスを追加（既存のクラスは変えない）、`build_temporal_adapter` に `adapter_type: v3_scan`、設定 `P0_scan_f8_e10.yaml`・pilot、単体確認のスクリプト
- 単体確認（案）：学習前の出力が対応なしと一致、学習の経路と streaming の経路の一致、逆方向の並べ方の確認（1マスだけ値を入れて、順方向は後ろへ・逆方向は前へ届くこと）、1更新でスキャンに勾配が届くこと、既存の adapter の出力がビット単位で変わらないこと
- pilot：本番と同じコマンドに `stop_after_steps: 20`。学習前の val-25 が対応なしの pilot（A4000、0.788531）と全桁一致すること、loss が有限、1更新の秒数と VRAM
- 中止の基準：loss が有限でない、固定した重みが変わる、プロセスが落ちる。学習前の val-25 が一致しなければ本学習に進まない

## ユーザーの判断が要る点

- 位置は A（V3 の後）、順序は2方向でよいか
- 条件つきの対照（混ぜない版）を、主が「上がった」ときだけ回す形でよいか
- pointer 案との本文・アブレーションの決め方（上の案）でよいか
- DanceTrack を spec に入れるか（余裕があれば、の扱い）

## 未解決の問い

- 空間スキャンの届く距離（入力に依存する Δ）を、学習後に記録するか
- small で学習した空間スキャンを large（SAM2MOT）に載せられるか（pointer 案と共通の問い）

## 関連ファイル

- [12/11 MTG 議事録](../../../lab/projects/sam2-mamba-motion-tracking/meetings/2026-12-11-mtg.md)
- [12/11 MTG 後の進め方](2026-12-11-post-mtg-task-plan.md)
- [B の spec](../../../lab/projects/sam2-mamba-motion-tracking/specs/2026-11-04-temporal-mamba-spatial-mixing-spec.md)・[B の実験ログ](../../../lab/projects/sam2-mamba-motion-tracking/experiments/2026-11-04-temporal-mamba-spatial-mixing.md)
- [P0 の上の4本](../../../lab/projects/sam2-mamba-motion-tracking/experiments/2026-12-09-alignment-p0-training.md)
- [11/17 シリアルか並列か](2026-11-17-state-design-serial-vs-parallel.md)・[state の時定数](../../../lab/projects/sam2-mamba-motion-tracking/experiments/2026-11-17-mamba-state-time-constants.md)

---

## 追記 2026-12-16：入れ方の候補を広げ直した（12/11 の続き）

ユーザーの当初の想定は「デコーダの前に、新しく空間方向の Mamba だけを入れる」（下の①）で、上の推奨（V3 の中）とは違っていた。

| 形 | 中身 | 比べる相手 |
|---|---|---|
| ① 空間だけ | memory attention → 空間スキャン → デコーダ（V3 なし） | P0 |
| ② V3 の後ろに独立して足す | memory attention → V3（今のまま） → 空間スキャン → デコーダ | 対応なし(10ep) |
| ③ V3 の中（上の推奨） | V3 の 64段の出力 h を混ぜて、`W_out`・128段へ | 対応なし(10ep) |

- ③ は B の読み出し側にそろえただけで、② に対する利点ははっきりしない。②・③ なら ② の方がよい。
- ① の問題は、昔の情報を保てないこと。フレーム内で 4,096 ステップ進むので、今の時定数（半減が中央値で約11ステップ）では前のフレームがほぼ届かない。
- 既存研究（11/17 の調査）：画像の Vim・VMamba は空間を混ぜる部品と割り切っている。VideoMamba はクリップ全体を両方向に読む（オンライン不可）。オンラインで1本の state を持ち越す FlashDepth・MambaLCT は系列を短くしている。Long-Context SSM World Models はブロックごとに読み、局所 attention を併用する。AUSM・TV3S は時間をマスごと、空間を別の部品にしている（② の形）。高解像度の画面全体を1列に読み、state を長期記憶として持ち越して効かせた例は見つからなかった。
- ① のまま昔の情報を持たせる案
  - a. 長く持つチャネル：スキャンの state をフレームをまたいで持ち越し、一部のチャネルの dt の初期値を2桁ほど小さくする。state は物体ごとに約1万個。持ち越しあり／評価だけ毎フレーム0に戻す版の差で、昔の情報を使っているかを測れる。心配：8フレームの学習では信号が弱い、学習で長いチャネルが短くなるかもしれない。`mamba_ssm` 2.3.1 の `selective_scan_fn` は初期 state を受け取れない（Mamba2 のスキャンを使うか、持ち越し分を別に足す）
  - b. 系列を短くする：縮めた地図（16×16 など）やブロックごとに読んで持ち越す
  - c. 要約を別に運ぶ：各フレームの最後の state を時間方向の Mamba でつなぐ（pointer 案とほぼ重なる）
- 12/16：ユーザーの依頼で、①に縛らずどの案を採るべきかを Codex（astra）に意見を求める。

## 追記 2026-12-16：Codex（gpt-6.2-astra、reasoning effort high、読み取り専用）の意見

- 推奨は②、2番手は①。② は V3（位置合わせなし）で ID ごとの時間方向の state を持ち、V3 が返す 64×64 の特徴に、ラスタ順・逆順の空間 Mamba を残差で足す（毎フレーム0から、出力射影は0初期化）。新しい学習1本で「時間方向の state を持つ手法に、デコーダ直前の空間スキャンを足す価値があるか」を問え、論の軸と先生の「入れる・入れない」の両方に合う。
- 空間案に2本使えるなら、② と同じ空間部品で ① も学習する。既存の P0・V3（対応なし(10ep)）と合わせて 2×2（時間方向の V3 の有無 × 空間スキャンの有無）になり、② の改善が V3 なしでも出るかを分けられる。
- Claude の分析への指摘
  - 「4,096 ステップで最大2%」は、時間方向に学習した V3 の bias 由来の Δ を同じ成分に 4,096 回かけた値。前フレームの末尾から次の先頭までは1ステップで、空間用に学習したモデルの上限でもない（Claude の補足：同じマスの情報が届かない点と、持ち越されるのが主に前フレームの右下の情報になる点は変わらない）。
  - ①a：小さい Δ は保持を延ばすが、更新式上は新しい書き込み（Δ·B·x）も弱める。`selective_scan_fn` は初期 state を受け取らず、返す末尾の state の勾配も逆伝播しない（docstring "the gradient of the last state is not considered in the backward pass" を Claude も確認）。フレーム間の勾配と causal conv の履歴まで扱うには追加実装が要り、今回の本命には重い。
  - memory attention の self-attention との重なりの程度は未検証。② は過去の記憶との cross-attention と V3 を経た特徴を読む。
  - ③ にも 64段の h を 128段以降へ渡せる利点はあるが、高解像度側の時間方向の state への入力まで変わるので、差が出たときに ② より説明しにくい。
- 比較と判定：主は持ち越し J&F の「② − 対応なし(10ep)」（77.71）、副は「R(②) − R(対応なし)」。動画単位の paired bootstrap の 95% 区間で、正側なら改善、負側なら悪化、0を含めば判定保留。主だけ上がったら「空間処理で精度が改善」までしか言わない。
- リスク：双方向でも縦の隣は64ステップ離れる。パラメータが増えただけでも精度は変わりうる。学習時間・VRAM は未計測なので pilot で測る。判定保留なら「この設定で空間スキャンの上積みは確認できなかった」とアブレーションに残す。条件の違う 11/5 の B と合わせて「空間情報は不要」と結論する根拠はない（Claude の 12/11 の「B と合わせて書ける」は言いすぎだった）。

## 追記 2026-12-16：spec 化・承認と CLI への依頼文

- 2×2（① P0＋空間スキャン、② V3＋空間スキャン。P0・対応なし(10ep) は 12/09 を再利用）で spec を書いた：[spec](../../../lab/projects/sam2-mamba-motion-tracking/specs/2026-12-16-spatial-scan-2x2-spec.md)。
- レビュー：第1回 astra（要修正12件）→ 第2版、第2回 Claude のサブエージェント（要修正1件・要検討4件・軽微6件）→ 第3版（[レビュー](../../../lab/projects/sam2-mamba-motion-tracking/specs/2026-12-16-spatial-scan-2x2-spec-review.md)）。
- pointer 案と合わせた多重性は、Bonferroni ではなく、修論で「2案から選んだので楽観的になりうる。単一 seed」と明記する方を採った。
- ユーザーは第3版で spec を承認し、worktree を作って実装を始めること、実行を CLI の Claude に任せることにした（12/16）。
- CLI への依頼文（下）

```text
sam2-mamba-motion-tracking の承認済み spec を実装・実行してほしい。
spec: .research/lab/projects/sam2-mamba-motion-tracking/specs/2026-12-16-spatial-scan-2x2-spec.md（第3版、12/16 承認）
レビュー: 同じフォルダの 2026-12-16-spatial-scan-2x2-spec-review.md（第1回 astra、第2回サブエージェント）
背景: .research/secretary/notes/brainstorm/2026-12-11-spatial-scan-mamba.md

中身: SAM2.1 small（P0）固定の上で、空間スキャン（64段の特徴をラスタ順・逆順の Mamba で読む残差）を入れた ①（P0＋空間スキャン、scan）と ②（V3＋空間スキャン、v3_scan）を、対応なし(10ep) と同じ設定（8フレーム・10 epoch・閾値0・seed 123、A4000）で学習し、MOSE tuning 125動画で評価する。P0 と対応なし(10ep) は 12/09 の結果を再利用する。呼び方は「空間スキャン案」で、記号の B（conv で近傍と混ぜる）とは別物。

Implementation Gate（12/16 ユーザー承認済み）
- spec: 上のパス（第3版）
- 変更対象: SAM2 repo の sam2/modeling/temporal_adapters.py（新しいクラス2つと factory。既存クラスは変えない）、training/mose_adapter_eval.py（load_trainer_checkpoint の種類の判定）、training/mose_adapter_train.py（param_group_name に scan_dirs）、設定（P0_scan_f8_e10・P0_v3scan_f8_e10 と pilot）、training/check_spatial_scan.py
- 検証: spec の 5（単体確認 1〜8）と 7（pilot。新しい評価入口での読み直しを含む）

決まっていること
- worktree を作ってよい（ユーザー承認済み）。理由は、本学習の約8時間のあいだコミットを固定することと、SAM2 repo の dev を触る別チャット（pointer 案など）と作業場所を分けること。dev（7c18048 以降）から feat/spatial-scan を切り、/mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2_scan に置く。消すのは評価と集計が終わったとき（dev へマージしてから。消す前に worktree の中に本体にないファイルがないか照合する）。作ったこと・消したことは実験ログに1行ずつ書く
- worktree には venv がないので、PYTHON_BIN は本体の .venv-sam2、PYTHONPATH は worktree にする。学習・評価の結果とログは本体の runs/ に書く（worktree の中に残さない）。checkpoints/ は本体のものを使う
- sam2/_C.so が読めることを最初に確かめる（MOSE の学習・評価は後処理を使わないが、DanceTrack に進むときに要る）

進め方
1. 実装と単体確認（spec の 1〜5）。どれかが落ちたら止めて私に報告
2. GPU を使う前に空きを確認し、私に聞く（確認 5・6 の GPU を使うものと pilot も含む）。学習は A4000 にそろえる（対応なしが A4000 で学習したため）。①・② を並べるなら pilot も同時に回す。141 を使うなら worktree を作る前に確認
3. pilot（spec の 7）を①・②で回し、照合がすべて通ったら結果と本学習の時間の見積もりを私に見せてから本学習に進む。14時間を超える見積もりなら相談
4. 本学習・本評価は CLI が tmux で起動してよい。起動したらセッション名・GPU・run・ログの場所を実験ログに書いて私に伝える。出力は tee でログにも残す
5. 終わったら評価（spec の 8）→ 集計 → 実験ログ（experiments/YYYY-MM-DD-spatial-scan-2x2.md）→ meeting-materials の記録モードでエントリ。tmux と worktree の片付けは AGENTS.md のとおり
- DanceTrack（spec の 9）は始める前に私に確認する
- pilot・本学習は dirty なしのコミットで回す（manifest に commit が残るため）。feat/spatial-scan へのコミットは、単体確認が通った時点で、コミットの計画を見せて私に確認してから行う。dev へのマージと push はしない（マージは私に確認してから）。research-workspace 側はコミットしない
```
