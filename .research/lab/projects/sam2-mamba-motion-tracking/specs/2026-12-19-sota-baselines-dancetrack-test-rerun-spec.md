---
date: 2026-12-19
project: sam2-mamba-motion-tracking
source: chat
status: approved
approved: 2026-12-19（ユーザーがチャットで「その内容で承認して汎用wsに渡して」と承認。U2 は入れない、U3 は記録して進む。段階0〜3を汎用ws の CLI に任せる）
tags: [spec, experiment, master-thesis, experiment2, sota, sambamotr, motip, dancetrack, test, codabench]
---

# 比較手法（SambaMOTR・MOTIP）を自分の環境で DanceTrack test に推論する Spec

## 目的

修論の実験2（手法2を組み込んだ SAM2MOT を最先端手法と比べる）の比較表に載せる値を、論文から写すのではなく、公開コードと公開重みを手元で推論して得る。公開コードでも手元で回すと性能が下がる場合があるので、論文の値との差も記録する。

- 本番の評価は DanceTrack test（CodaBench に提出）にする。論文・README の値は test だけなので、test でないと論文と比べられない。val は動作確認だけに使う（12/19 のチャットで決定）。
- 公開重み・既定の設定のまま推論するだけで、test を見て設定を変えることはしない。
- 修論の表に論文の値を併記するかどうかは、載せるときに決める（このspecでは決めない）。結果が論文より良くても悪くても、そのまま記録する。

## 対象

| | SambaMOTR（ICLR 2025） | MOTIP（CVPR 2025） |
|---|---|---|
| コード | <https://github.com/mattiasegu/sambamotr>（`main`） | <https://github.com/MCG-NJU/MOTIP>（`main`。`prev-engine` は使わない） |
| 重み | Hugging Face `mattiasegu/sambamotr` の `sambamotr_pretrained/dancetrack/def_detr/sambamotr_dancetrack.pth`（514 MB） | GitHub Releases v0.1 の `r50_deformable_detr_motip_dancetrack.pth`（Traj Aug あり、追加データなし） |
| 設定 | `configs/sambamotr/dancetrack/def_detr/train_residual_masking_sync_longer.yaml` | `configs/r50_deformable_detr_motip_dancetrack.yaml` |
| 論文・README の test 値 | HOTA 67.2 / AssA 57.7 / DetA 78.6 / IDF1 71.3 / MOTA 88.1 | HOTA 69.6 / DetA 80.4 / AssA 60.4（README の Model Zoo） |
| 学習に使った範囲 | DanceTrack train（データの読み込みが train／test しか受け付けず、CrowdHuman を使わない設定。論文本文では未確認） | DanceTrack train（設定に `DATASET_SPLITS: [train]`） |
| 作者の test 出力 | Hugging Face に公開（`.../def_detr/test/tracker`） | なし |
| 推論の主な既定値 | DET/TRACK/RESULT の閾値 0.5、`MISS_TOLERANCE: 45` | `DET_THRESH 0.3`、`NEWBORN_THRESH 0.6`、`ID_THRESH 0.2`、`MISS_TOLERANCE 30`、FP32 |

- 主にするのは、論文の表の値に対応する重み（SambaMOTR は Deformable DETR 版、MOTIP は Traj Aug あり）。
- SambaMOTR の DAB-D-DETR 版（README の test 69.0、論文の後で追加）は範囲外。入れるかは未決事項 U2。
- clone した時点のコミットのハッシュを記録し、以後は固定する。

## 置き場所・環境

- 置き場所（12/19 ユーザー決定）：`/mnt/HDD10TB-2/aburatani/2026_12_aburatani_sota_baselines/` に1つにまとめ、`sambamotr/`・`MOTIP/` を `git clone` する。2本で共有するデータのリンク・提出用 zip・ログを1か所に置き、用が済んだら消しやすくするため。ほかに次を置く。
  - `data/DanceTrack/{train,val,test}`：既存の `/mnt/HDD10TB-2/aburatani/dataset/DanceTrack` へのシンボリックリンク（複製しない）。test は `test1/test1`（20系列）と `test2/*`（15系列）を系列ごとのリンクで1つにまとめ、計35系列。seqmap は各リポジトリの手順で作る。
  - `runs/`：推論の出力・ログ・提出用 zip。
  - `pretrained/`：重み。sha256 を記録する。
- 既存のリポジトリ（SAM2・SAM2MOT など）には触らない。
- conda の環境を手法ごとに分ける（`/home/aburatani/anaconda3`）。
  - `sambamotr`：Python 3.11、PyTorch 2.5.1（CUDA 12.1 版）、README のとおり。
  - `motip`：Python 3.12、PyTorch 2.4.0（CUDA 12.1 版）、`docs/INSTALL.md` のとおり。
  - Deformable Attention の部品は `TORCH_CUDA_ARCH_LIST="8.6"` でコンパイルし、付属の `test.py` を通す。システムの CUDA は 13 系なので、PyTorch に合わせて CUDA 12.1 の nvcc を conda で環境に入れる。
- GPU：142 の RTX A4000（nvidia-smi の 0 番、sm_86）。`CUDA_DEVICE_ORDER=PCI_BUS_ID` を付け、開始時にデバイス名を確かめる。RTX PRO 4500 Blackwell（sm_120）は CUDA 12.1 版の PyTorch が対応していない見込みなので使わない。使う必要が出たら、環境を変えることになるので、このspecを改訂する。
- 推論は1 GPU で行う（README の8 GPU のコマンドは `--nproc_per_node=1` にする）。
- 動かすために外部リポジトリのコードを直す必要が出たら、直す前にユーザーに確認し、直した差分を記録する。パスの指定のような設定の変更は確認なしでよい。

## 手順

### 段階0：環境を作る（担当の CLI）

- 0-1：clone してコミットを記録し、重みをダウンロードして sha256 を記録する。
- 0-2：環境を作り、部品のコンパイルと `test.py` を通す。
- 0-3：データの置き場所（リンク）と seqmap を作る。test が35系列、val が25系列あることを確かめる。
- 作業の上限は手法ごとに1日。超えても動かないときは、その手法を止めて原因を記録し、ユーザーに相談する。

### 段階1：val での動作確認（担当の CLI）

- 1-1：各手法で val を1系列だけ2回推論し、出力がバイト単位で同じか確かめる。同じでなければ、ずれの大きさ（行数・ID の数・box の差）を記録する。結果は判定に使わず、「test の1回の値がどれだけ揺れうるか」の目安として残す。
- 1-2：val 25系列を推論する。各リポジトリに入っている評価と、これまでの SAM2 の実験で使っている TrackEval の両方で採点し、2つの値が一致すること（HOTA の差 0.01 未満）を確かめる。一致しなければ、採点の設定の違いを調べる。
- 1-3：論文・付録・GitHub の issue に val の値があれば、参考として並べる（判定には使わない）。
- 1-4：1系列あたりの推論時間と GPU メモリを測り、test の所要時間を見積もる。

### 段階2：test の推論（担当の CLI が tmux で起動する）

- 仕事を CLI に渡したので、本評価も CLI が tmux で起動してよい（12/09 に決めた例外）。始める前に GPU の空きを `nvidia-smi` で確かめ（ほかのセッションが手法2の実験で A4000 を使うことがある）、gpu-monitor に登録する。
- 出力は `tee` でログにも残す。起動したら、tmux のセッション名・GPU・出力先・ログの場所を実験ログに書く。
- ジョブが終わり、結果とログがファイルにあることを確かめたら、AGENTS.md のルールどおり tmux のセッションを片付け、実験ログに1行書く。
- 2-1：各手法で test 35系列を推論する。
- 2-2：提出用の zip を作る。形式は、10月に CodaBench が受け付けた SAM2MOT の `tracker.zip` と同じにする（系列ごとの `dancetrack00xx.txt`、35ファイル）。ファイル数・行の形式を確かめる。

### 段階3：提出前の照合（担当の CLI）

- SambaMOTR は、自分の test 出力を作者の公開 test 出力と系列ごとに比べる（行数、ID の数、フレームごとに box を IoU で対応付けたときの一致の割合と IoU の分布）。ここで大きくずれていれば、提出する前に原因を調べる。
- MOTIP には照合できる公開出力がないので、行わない。

### 段階4：CodaBench への提出（ユーザー）

- 担当の CLI は段階3までで止まる。提出用の zip の場所と、段階3の照合の結果をユーザーに報告する。提出はユーザーが行う（CLI からは提出できない）。

- 提出先は 10月の SAM2MOT と同じ CodaBench（<https://www.codabench.org/competitions/14885/>）。上限は1日3件。
- 提出するのは次の3件。1日で出し切れる。
  1. SambaMOTR の作者の公開 test 出力（作者の出力を同じ採点にかけた値）
  2. SambaMOTR の自分の test 出力
  3. MOTIP の自分の test 出力
- 手法2を組み込んだ SAM2MOT の提出と重なる日は、そちらを優先して日をずらす。
- 総数の上限があるかは、提出の前に CodaBench の画面で確かめる。上限が近ければ、1（作者の出力）を出すかどうかをユーザーが決める。
- Submission ID と、採点ログの COMBINED 行を必ず記録する（10月は ID を記録し忘れた）。

## 記録

- 実験ログ：`experiments/2026-12-XX-sota-baselines-test-rerun.md`（始めた日の日付で作る）。
- test の表：手法、論文・README の値、作者の出力を採点した値（SambaMOTR のみ）、自分の環境の値、差。指標は HOTA・DetA・AssA・MOTA・IDF1。
- 差の読み方：
  - 「作者の出力の採点 − 論文の値」は、採点側の違いとして読む。
  - 「自分の環境 − 作者の出力の採点」は、環境の違いとして読む。
  - MOTIP は両方が混ざった「自分の環境 − README の値」だけになる。
  - どれも1回の推論の値で、段階1-1で見た揺れの範囲を併記する。
- clone のコミット、重みの sha256、conda 環境（`conda env export`）、GPU 名、コマンドを残す。

## 範囲外

- 学習・追加学習、閾値の調整、別の重みの選び直し。
- ほかの手法（MOTRv2・ColTrack・ByteTrack など）。必要になったら別のspecにする。
  - 12/19 に検討して外した手法：FDTA（CVPR 2026、コード・重みあり。ユーザーが追加しないと判断）、MOTRv2 の公開重み（69.9、CrowdHuman を使用）。SAM2MOT（75.5）と MOTIP2（BMVC 2026、74.8）はコードが公開されていないので推論できない。
  - val も学習に使った重みも、test で推論するなら比較に使ってよい（表で条件を区別し、val での動作確認は動くかどうかだけにする）。ただし、今回の2本はどちらも train だけで学習した重みを使う。
- 修論の表の作り方（論文の値を併記するかどうか）。

## 中止の基準

- 段階0で、手法ごとの上限（1日）を超えても動かない。
- 段階1で、評価が2つの方法で一致せず、原因が分からない。
- 段階3で、SambaMOTR の自分の出力が作者の出力と大きくずれ、原因が分からない（提出しない）。
- いずれも、止めたことと原因の見込みを記録してユーザーに相談する。

## 未決事項（承認のときに決める）

- U1：置き場所 → 決定済み（`/mnt/HDD10TB-2/aburatani/2026_12_aburatani_sota_baselines/` にまとめる、12/19）。
- U2：SambaMOTR の DAB-D-DETR 版（README の test 69.0）も入れるか → **入れない**（12/19）。
- U3：段階1-1で出力がバイト単位で一致しなかった場合も、test に進んでよいか → **揺れの大きさを記録して進む**（12/19）。

## 開始ゲートの確認

- 承認済みspec：このファイル（12/19 承認）。
- 変更対象と範囲：新しく clone する2つのリポジトリと conda 環境2つだけ。既存のリポジトリ・データは変えない（データはリンクで参照する）。
- 検証方法：段階1（決定的かの確認、2つの評価の一致）と段階3（作者の出力との照合）。
- 実装開始の承認：12/19、ユーザーが承認（段階0〜3を汎用ws の CLI に任せる）。

## 変更履歴

- 2026-12-19：初版（draft）。12/19 のチャットで、test を本番にし、val は動作確認だけにする方針を決めた。公開重み・依存環境の下調べの結果を「対象」と「置き場所・環境」に入れた。同日、DanceTrack test で HOTA 70 以上の手法を調べ直し、対象は SambaMOTR と MOTIP の2本のままにすることをユーザーが決めた（外した手法と理由は「範囲外」）。
- 2026-12-19：承認。U2（入れない）・U3（記録して進む）を決め、段階0〜3の担当を汎用ws の CLI にした。段階2は CLI が tmux で起動し、段階4（提出）の前で止まる。
