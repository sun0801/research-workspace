---
date: 2026-12-14
project: kaggle-name-that-llm
source: brainstorm
status: approved
approval_basis: ユーザー依頼 2026-12-14（「GPU両方使っていいよ、GLM-Flashの生成pilotのspec書いて」）、ユーザー承認 2026-12-15（「両方承認するから、Codexに指示送って」）
tags: [spec, experiment, gpu, synthetic-data, glm, permissive]
---

# GLM-5.3-Flash 自前生成データ pilot Spec

## 目的

GLM-5.3-Flash（公開重み、MIT）でローカルに回答を生成し、それを学習データに足すと、GLM 系と Claude 系の取り違えが減るかを、1〜3日で確かめる。続けるか（量を増やす、GLM-5.3 にも広げる、`.737` 基準に組み込む）を決めるための pilot で、提出はしない。

## 背景

- 目標はメダル圏（[主spec 2026-12-14節](2026-11-06-gpu-autonomous-first-place-spec.md)）。公開 `.737` 系に上積みするには、公開 Notebook にない信号が要る。
- 弱いクラスは GLM-5.3、GLM-5.3-Flash、claude-fable-5 で、互いの取り違えが多い（[11/08 OOF誤り](../experiments/2026-11-06-gpu-autonomous-initial-check.md)、[11/12 Mistral screen](../experiments/2026-11-12-mistral-spectral-complementarity-screen.md)）。train は1クラス約150行しかない。
- 同じ pool で reader を増やしても `.6x` 以上では効かなかった。足りないのはモデルではなくデータ、という仮説で、新しいデータを作る。
- 有料 API は使わない（11/21節）。GLM-5.3-Flash は重みが公開されていて、一次ライセンスは MIT と確認済み（[11/21 ログ](../experiments/2026-11-21-glm-likelihood-full-coverage.md)）。
- train に prompt 本文はない。prompt を推定したもの（`data/external/train-prompts-reconstructed-v1/train_prompts_reconstructed.csv`、150件。`inferred_prompt`・`length_instruction`・`words_median` など）がある。

## 検証したい問い

1. ローカルで生成した GLM-5.3-Flash の回答は、train の本物の glm-5.3-flash 行に似ているか（既存の分類器が glm-5.3-flash と判定するか）。
2. 生成データを学習に足すと、prompt-grouped OOF で glm-5.3-flash（と GLM・Claude の境界）の recall が上がり、全体の BA が下がらないか。

## 仮説

生成設定がそれなりに合っていれば、生成データは本物に近い。これを学習に足すと、glm-5.3-flash の recall が上がり、全体の BA も上がる。

## 実験・実装内容

### 段階0：準備と gate（半日以内）

- **Rules の確認**：生成データ（自前で作る外部データ）を学習に使ってよいかを、Rules の外部データの条項（3.6 前後）の原文で確かめる。公開や forum での開示が条件なら、その条件と、満たすのに要る作業を記録し、ユーザーに1行で報告する。公開はユーザーの承認を得てから行う。使えないなら、ここで止める。
- **生成できる重みを用意する**：手元の重み（`artifacts/model-cache/glm53-iq3xxs-segs/glm53-flash-iq3xxs-segs-mirror/`）は、尤度計算用に層で分割したもので、普通の llama.cpp ではそのまま生成に使えない可能性が高い。次の順に試し、どれを使ったかを記録する。
  1. 分割した GGUF を、普通の llama.cpp で読める1本に戻せるか確かめる。
  2. だめなら、Hugging Face にある GLM-5.3-Flash の通常の GGUF（Z.AI 公式、または広く使われている量子化。ライセンスが MIT のまま、出所の分かるもの）をダウンロードする。量子化は Q4 相当以上を優先し、IQ3 は最後の手段にする。
- **生成用の build**：既存の `third_party/llama.cpp-b12247-ntl` と同じ source から、`llama-server`（または `llama-cli`）を build する。GLM 用の patch が要るかもここで確かめる。既存の `ntl-segrun` の build は変えない。
- **速度を測る**：Host142 の GPU0（A4000）と GPU1（RTX PRO 4500）の2枚に載せ、載らない分（MoE の expert など）は RAM に置く。`CUDA_DEVICE_ORDER=PCI_BUS_ID` を付け、開始時に GPU 名を確かめる。5件を生成して、1件あたりの秒数と tok/s を記録する。
- **gate**：段階1の600件を24時間以内に生成できる速さ（1件あたり約140秒以下）なら進む。遅ければ件数を減らす案を1行で報告し、そこで止める。

### 段階1：生成（最大24時間）

- **prompt**：推定 prompt 150件のすべて。`inferred_prompt` に `length_instruction` を足す。長さの指示がなければ、その prompt の `words_median` 付近の長さで答えるよう指示する。指示文の型は1つに決めて、記録する。
- **件数**：1 prompt あたり4件、計600件。
- **生成設定**：Z.AI が公開している推奨の sampling（なければ temperature 0.7、top_p 0.95）と、公式の chat template を使う。thinking（推論）モードがあるなら切り、最終回答だけを取る。設定は1つに決めて、途中で変えない。seed も記録する。
- **後処理**：前後の定型句（「Sure, here is…」など）や Markdown の装飾が、train の glm-5.3-flash 行にないものなら除く。ルールは事前に決め、全件に同じルールを当てる。
- **保存**：`artifacts/gpu-glm-flash-synth-pilot-v1/`（Git 対象外）に、`prompt_id`・生成文・設定・seed・秒数を parquet で保存する。

### 段階2：本物に似ているか（CPU、数時間）

- 既存の確率が出せる分類器のうち、最も良いもの（手元の採用済み blend の OOF モデル、または TF-IDF+SVC の基準）で生成600件を予測し、次を記録する。
  - glm-5.3-flash と判定された割合と、GLM の2クラスのどちらかと判定された割合。比べる基準として、本物の glm-5.3-flash 行の OOF recall を並べる。
  - 長さの分布（語数）を、同じ prompt の本物の glm-5.3-flash 行と比べる。
- 本物に似ていないとき（glm-5.3-flash 判定の割合が、本物の recall の半分未満）は、生成設定を1回だけ見直してよい（例：thinking の扱い、system prompt の有無）。見直しは100件で確かめ、それでも似ていなければ段階3に進まず、「似せられなかった」として終える。

### 段階3：学習に足して効くか（CPU 中心、必要なら GPU1 で1回）

- **比較**：同じ分類器、同じ prompt-grouped 5-fold で、「train だけ」と「train ＋生成データ」を比べる。生成データには元の prompt の `prompt_id` を付け、その prompt と同じ fold に入れる。生成データは学習側にだけ入れ、評価は本物の行だけで行う（評価に生成データを入れない）。
- **分類器**：まず CPU の TF-IDF+SVC 基準で比べる。効きそうなら、既存の GPU reader（Host142 GPU1 の32GB で）の1つで、同じ比較を1回だけ行う。
- **クラスの偏り**：生成データの分だけ glm-5.3-flash の行が増えるので、class weight を元の train の比に揃える。重みの付け方は事前に1つに決める。
- **cut-k**：[cut-k OOF 評価器](2026-11-21-cutk-oof-evaluator-spec.md)の k=2,3 の判定も出す。

## 使用データ・モデル

- train.csv（2,699行、150 prompt、18クラス）、推定 prompt 150件。
- GLM-5.3-Flash（MIT）。重みの出所は段階0で決めて記録する。
- Host142 の GPU0・GPU1 と RAM（約209GB 空き）、disk（約6TB 空き）。Host141 も、計算プロセスのない GPU なら使ってよい（主spec「GPU・メモリ安全」、2026-12-15 訂正）。

## 比較対象・ベースライン

同じ分類器・同じ fold で、生成データを足さないもの。

## 評価指標

- 主：prompt-grouped 5-fold OOF の balanced accuracy（本物の行だけ）。
- 副：glm-5.3-flash、glm-5.3、claude-fable-5 の recall と、この3クラスの間の混同の数。ほかのクラスの recall の変化。
- cut-k（k=2,3）の平均差と、正の割合。
- 生成の速さ（1件あたりの秒数）。

## 成功/失敗の判断基準

- **続ける（次の spec を書く）**：段階3で、OOF BA が `+.005` 以上、glm-5.3-flash の recall が上がり、ほかのクラスの recall の平均が下がらない。cut-k の k=2,3 の判定にも通る。
- **見送る**：段階2で本物に似せられない、または段階3で上の条件を満たさない。結果と、なぜ効かなかったかの見立てを記録して終える。
- どちらでも提出はしない。`.737` 基準への組み込み、件数の増加、GLM-5.3（permissive のみ、重みが大きい）への拡張は、結果を見てユーザーと決め、別の短い spec にする。

## 実施手順

1. 段階0（Rules、重み、build、速度）→ gate の結果を実験ログに書き、ユーザーに1行で報告する。
2. 段階1（600件の生成）を tmux で回す。出力は `tee` でログにも書く。
3. 段階2 → 段階3。
4. 結果を実験ログにまとめ、続けるか見送るかの判定を1行で報告する。

## 期待される結果

本物に似た生成ができれば、glm-5.3-flash の recall が数ポイント上がる。GLM-5.3 や Claude の混同も少し減るかもしれない。

## リスク・懸念

- 本物の生成設定（system prompt、temperature、量子化していない重み）が分からないので、文体がずれる。段階2で検出する。
- prompt は推定したもので、本物の prompt と違う。
- 生成で効くのは glm-5.3-flash だけ。Claude 側は生成できない（有料 API を使わない）ので、境界の片側しか増えない。
- 量子化で文体がずれる。Q4 相当以上を優先する。
- Rules の外部データ条件によっては、生成データを公開する必要がある。公開はユーザーが決める。
- 長時間の GPU を使う。Host142 GPU0 はユーザーの研究にも使われる。ユーザーの研究のジョブが始まったら GPU0 から退き、GPU1 と RAM だけで続ける。

## 範囲と安全

- 期間は合わせて最大3日。超えそうなら、その時点の結果で判定する。
- 提出、Kaggle 枠の使用、有料 API は使わない。生成データの外部公開は、ユーザーの承認なしに行わない。
- GPU・メモリの安全、自動コミット、記録は主 spec に従う。tmux と worktree の片付けは AGENTS.md に従う。
- 記録：実験ログ `experiments/2026-12-14-glm-flash-synthetic-pilot.md` に書く。README の「現在の状況」に1行足す。

## 改訂（2026-12-15、ユーザー承認）：速度 gate の測り直し（1回だけ）

- 12/15 の段階0は、GPU に4層だけ載せた配置で約 2.1 token/s、1件目が194秒（415 token）でも終わらず、gate 不合格だった。配置と出力の設定が原因の可能性が高いため、次の設定で速度 gate を1回だけ測り直す。
  - MoE の expert だけを RAM（CPU）に置き、それ以外（attention、共有の層、KV cache）を GPU0・GPU1 に載せる（llama.cpp の `--n-cpu-moe` または `-ot` で expert の tensor を CPU に指定）。GPU の空きの規則（主 spec「GPU・メモリ安全」）は守る。
  - thinking（推論）の出力を切る（chat template の指定や、推論出力を無効にする設定）。最終回答だけが出ていることを、1件目の出力で確かめる。
  - 出力の上限を約350 token にする（train の glm-5.3-flash の中央値は112語）。
- 判定は元の gate と同じ（5件で、1件あたり約140秒以下）。超えたら pilot は見送りとして記録して終える。通れば段階1へ進む。

## 未決事項

- 生成データの公開が要るか（段階0の Rules 確認で決まる）。
- 段階3で GPU reader まで試すかは、CPU の結果を見て決める（このspecの範囲で1回まで）。

## 関連brainstorm

- [2026-11-21 改善調査](../../../../secretary/notes/brainstorm/2026-11-21-kaggle-improvement-research-findings.md)
- 2026-12-14 の壁打ち（会話内。メモは未保存）
