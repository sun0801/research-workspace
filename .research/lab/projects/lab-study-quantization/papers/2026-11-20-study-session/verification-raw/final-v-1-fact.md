# 検査① 事実照合: 本番版（2026-11-20-quantization-study-final.pptx / .pdf）

検査日: 2026-11-20。検査者は作者ではない。スライド・他ファイルは編集していない。
結論: 数値の誤りは見つからなかった。必須修正は 1 件（S41 の警告の記述がハンズオンの実際の出力と合わない可能性）。ほかは推奨・好み。

## 指摘表

| # | スライド | 指摘 | 根拠 | 重大度 | 修正案 |
|---|---|---|---|---|---|
| 1 | S41 | 「警告が出ても結果の行を見る（torch.ao は torchao へ移行中・削除予定，ライブラリ移行の実例）」と書いてあるが，`ex4_lowprec.py` は `warnings.filterwarnings("ignore", module=r"torch\.ao(\.|$)")` 等で警告を抑制している（L132-135）。本検査で `python ex4_lowprec.py fx_int8` を CPU で実行したところ，`PYTHONWARNINGS=default` でも warn/deprec を含む行は出なかった。聴衆の画面に警告が出ない可能性が高く，当日「警告が出る」と言うと食い違う（torchao モードの結果は末尾「追記」。そこでは別内容の警告が 1 行だけ出た） | ex4_lowprec.py L132-135，実行出力（fx_int8 は結果3行のみ） | 必須修正 | 「警告が出ても…」を「（スクリプトは警告を抑制している）torch.ao は torchao へ移行中・削除予定，ライブラリ移行の実例」に変更するか，警告の話をこの枚から外して発表者メモだけにする。移行・削除予定自体は practice_tools_verified.md §1 で確認済みの表現なので残してよい |
| 2 | S26 | 見出し行「各チャネルの max\|x\| ÷ 中央値は最大 4.26 倍」は，図の 2 層の最大。全 50 層の最大は 4.31（blocks.0.mlp.fc1）で，キャプションに併記されているが，主張の文だけを読むと「最大」が全層に見える | 再計算（下記）: blocks.0.mlp.fc2 4.2594，blocks.0.mlp.fc1 4.3144（Linear 49 層＋patch_embed の Conv で 50 層） | 推奨 | 「この 2 層では最大 4.26 倍（全 50 層でも最大 4.31 倍）」 |
| 3 | S26 | 図の横線「LLM の外れ値 約 20 倍」を縦軸「max\|x\| ÷ 中央値」と同じ物差しに置いている。LLM.int8() §1 の原文は「magnitudes up to 20x larger than in other dimensions」で，中央値比の定義ではなく，「up to（最大）」。作者メモも定義不一致を認めているが，スライド上に注記がない | LLM.int8() PDF §1 を直接確認（pdftotext）。SmoothQuant §3 Observation 2 は「∼ 100× larger than most of the activation values」で，出典欄の「SmoothQuant §3 は約 100 倍」は正しい | 推奨 | 横線ラベルを「LLM.int8() の報告: 他の次元より最大 約20倍（定義は完全には同じでない）」。口頭でも「同じ尺度ではないが目安」と一言 |
| 4 | S39 | 「活性は per-tensor しかできない」は強すぎる。SmoothQuant §3 は，activation の per-channel は GEMM kernel に載せにくい（scaling は外側の次元＝token 次元・出力チャネルでしか行えない）と述べ，per-token は使われている（Dettmers+, Yao+） | SmoothQuant §3（Eq. 2 前後） | 推奨 | 「活性の per-channel は kernel に載せにくい（per-tensor が基本）」 |
| 5 | S39 | 「s で割る処理は前の層（LayerNorm など）に組み込める → 推論コストは増えない」は，原典 §4 の「多くの場合」。入力が residual add から来る場合は残差側に追加のスケーリングが必要と原典に書かれている。「BN folding と同じ発想」は発表者の整理だが出典欄にタグがない（(h)） | SmoothQuant §4（Eq. 3 直後の 2 文） | 推奨 | 「多くの場合は前の層に組み込める」，出典欄に「／BN folding との類比は発表者の解釈」を追加 |
| 6 | S25 | 下段の「実用では最初の層を量子化しない選択肢も」は発表者の解釈だが，出典欄は「本環境の実測／説明用の計算」のみでタグがない（(h)） | 出典欄の確認 | 推奨 | 出典欄に「／実用への示唆は発表者の解釈」を追加 |
| 7 | S28 | MSE の説明「範囲を 91 通り試し」。コードは `[min, max]` を 0.1〜1.0 倍に縮めた 91 候補（`torch.linspace(0.1, 1.0, 91)`）。スライド本体には「何を 91 通りにするか」がない（出典欄は結果ログ §1 に誘導するのみ） | quant/calibrate.py `MSE_RATIOS`，結果ログ §1 | 好み | 「範囲を 0.1〜1.0 倍に縮めた 91 通りを試し」 |
| 8 | S12 | 「0.5 / 0.267 = 1.875」。0.267 で割ると 1.873（丸めた s を使った場合）。1.875 は s = 4/15 の正確値での計算。結果の番号 6・0.533 は変わらない | 計算 | 好み | 「0.5 / (4/15) = 1.875」または「≈ 1.87」。聴衆が電卓で確かめた場合に備える程度 |
| 9 | S46，S49（図） | 「W8A8 は無劣化」「A8 無劣化」。実測は W8 + A8 で −0.20〜+0.15 pp（結果ログ §4）。S24・S33 では「±0.3 pp 以内」と書いており，まとめだけ強い表現 | 結果ログ §4（R18: −0.10/−0.20/−0.05，DeiT: −0.10/−0.05/+0.15） | 好み | 「ほぼ無劣化（±0.3 pp 以内）」 |
| 10 | S32 | 「CPU 約 30〜40 秒」。結果ログ §2-4 の実測は 27 s / 39 s | 結果ログ §2-4 | 好み | 「約 27〜39 秒」または「約 40 秒以内」 |
| 11 | S47，S48 | ツール名・推奨は `practice_tools_verified.md` の「載せてよい」表の範囲内。ただし，同ファイル冒頭の注意（WebFetch は要約モデル経由，重要な 1〜2 点は目視推奨）の目視は未実施（作者メモにも記載）。本検査でも公式ページは取得していない（確認していない） | practice_tools_verified.md 冒頭，作者メモ「不確かな点」 | 推奨 | 発表前に NNCF の約 300 サンプル，ORT の S8S8+QDQ，Model Optimizer 改名の 3 点だけ公式ページで目視する（数分） |

注（#1 の補足）: torchao モード（DeiT-Tiny）の実行結果は末尾「追記」を参照。

## 確認した範囲と結果（問題なし）

### (a) 計算例の数値（Python で再計算）
範囲 [−1.0, 3.0]，4bit 非対称，s = 4/15 = 0.2667，z = round(3.75) = 4。
- x = 0.5: 0.5/s = 1.875 → 2，+4 = 6，読み戻し (6−4)·s = 0.5333，誤差 0.0333。最大誤差 s/2 = 0.1333。S12・S13（図）・S15 と一致。
- x = 3.2: 3.2/s = 12.0，12+4 = 16 → 15 にクリップ，読み戻し (15−4)·s = 2.9333，誤差 0.2667。S15 と一致。
- 表せる範囲 [(0−4)s, (15−4)s] = [−1.067, 2.933]。S11 の数直線（−1.07, −0.80, …, 2.93, 番号 0〜15, 実数 0 = 番号 4）と一致。
- S13 の式（q = clamp(round(x/s)+z, qmin, qmax)，x̂ = s(q−z)，対称 s = max|x|/qmax，qmax = 2^(b−1)−1）の符号・定義は正しい。
- S3: 14B × 2 byte = 28 GB，× 1 = 14 GB，× 0.5 = 7 GB。S3・S46 と一致。
- S10: 2^32 ≈ 43 億，2^16 = 65,536 など。S22: 32/64 = 0.5 bit（QLoRA §3 の Double Quantization の節に同式がある）。

### (b) 困りごと・総括（S3・S4・S46）
- S4・S46 の先出し値は結果ログ §2-5 と一致: ResNet18 INT8 FX 37〜38 ms（FP32 53〜55 ms，約 0.69 倍），DeiT-Tiny 重みのみ INT8 約 10% 遅い，動的 INT8 約 790 ms（約 16 倍）。S42 の表（サイズ 44.80 / 11.30 / 22.04 / 6.24 MB，精度 93.45 / 93.55 / 95.00 / 95.00 / 94.90）も一致。S43 の約 88%（aten::_int_mm）も一致。
- S4 の原典: 白書（Krishnamoorthi）§1 に「8-bit で model size 4 倍減」「moving 8-bit data is 4 times more efficient」「typical speedup of 2-3x」があり，一致（著者らの記述としているのも適切）。
- S46 の根拠欄の節番号: 90.7〜94.1% は §4（R18 per-channel W4 90.70 〜 DeiT group W4 94.05），QAT「+1.8〜2.5 pp」は §5（ResNet18 90.65→93.12 = +2.47，DeiT 91.90→93.70 = +1.80）で一致。per-tensor W4 約 29% も §4 と一致。
- S3 の「計算途中のメモリは含まない」の注記は適切（INT8 の 14 GB は重みだけで 16 GB に近いことは口頭で補うとよい，好み）。

### (c) 20 倍・100 倍と S26 の 2 グラフ
- LLM.int8() §1: 「large features with magnitudes up to 20x larger than in other dimensions」を PDF で確認。§4.1 は「feature outliers only occur in attention projection (key/query/value/output) and the feedforward network expansion layer」と述べており，S26 左の「qkv の入力＝LLM.int8() §4.1 が外れ値を報告する層の種類」は妥当。作者メモどおり「LayerNorm 後」とは書いていない点も正しい。
- SmoothQuant §3 Observation 2: 「∼ 100× larger than most of the activation values」を PDF で確認。
- 再計算（`plot_act_dist.py` を CPU で実行，および全 Linear の max/中央値）: blocks.11.attn.qkv max 7.23，中央値 3.95，比 1.83。blocks.0.mlp.fc2 max 11.04，中央値 2.59，比 4.26。全層最大は blocks.0.mlp.fc1 の 4.31。`figures/final/act-ratio.json`（1.8329，4.2594）と一致。結果ログ §3 の「4.3」と verification-raw/2-exercise-consistency.md の「4.31」とも整合。
- 「1 層だけ A4 で最も精度が落ちる層は blocks.0.mlp.fc2」: results/sensitivity.json で 95.00 → 92.55（mse）を確認。
- 参考（スライドの主張は崩れない）: 同じ指標で ResNet18 は全 21 層の最大が 5.14（layer1.0.conv2，2-exercise-consistency.md）と DeiT より大きい。スライドは ResNet18 と比べていないので問題なし。質疑で「ResNet は？」と聞かれたら 5.14 と答えられる。

### (d) 較正 3 手法と quant/calibrate.py
- minmax: `st.min, st.max`。percentile: `PERCENTILE = 0.9999`，`[1−p, p]` 分位を範囲とし，範囲外はクリップ（fake_quant）。0 を範囲に含める処理（`min(lo, 0)`，`max(hi, 0)`）が入っているが，スライドの説明（両端 0.01% ずつ無視）と矛盾しない。MSE: `torch.linspace(0.1, 1.0, 91)` 倍で 91 通り，二乗誤差平均が最小のもの。すべて S28 と一致（#7 は表現の好み）。
- S29 の数値: 合成データ（99.9% が N(0,1)，0.1% が N(0,6²)，n = 100000，seed 0，4bit 非対称）を a_data.py と同じ手順で再計算し，minmax 0.2133，percentile 0.0927，MSE 0.0267（採用比 0.24）を確認。S29 の 0.213 / 0.027 / 0.093 と一致。minmax の範囲 [−13.4, 10.5] も図と一致。
- percentile の原典: FP8 論文 §4.2 に「calibrated using the best calibration chosen from max, percentile, and MSE」とあり，「較正候補として挙げるのみ」の書き方は正確。minmax・MSE の白書 §3.1 は既存 A 案の引用（今回変更なし，ここでは再確認していない）。
- S31・S32 のコマンド: `ex2_weight.py -m -w -g {per_tensor,per_channel,per_group}`，`ex3_act.py -m -w -a -c`，`ex4_lowprec.py {fx_int8,torchao,nf4}`，`plot_act_dist.py --out`，`ex1_tensor.py --outlier` はすべて argparse の定義と一致。S23・S32 の所要時間（GPU 約 7 秒・CPU 約 13 秒，GPU 12 s / 16 s）は結果ログ §2-4 と一致（#10 を除く）。

### (e) 実践編（S47・S48・S50）
- S47 の 6 行は practice_tools_verified.md の「載せてよい」表の範囲内: torchao（quantize_，QATConfig）／ONNX Runtime（S8S8 + QDQ）・NNCF（約 300 サンプル）／NVIDIA Model Optimizer（旧名は書かず）+ TensorRT / vLLM／transformers + bitsandbytes（NF4）・PEFT／GPTQModel・llm-compressor・llama.cpp GGUF・AutoGPTQ/AutoAWQ は archive 済み／Brevitas・torchao QAT。
- 「載せない」項目の混入を検索: 「2.10 で削除」の断定，implicit quantization の非推奨，AMMO，K-quant の内部方式，fake_quantize 関数の詳細，TensorRT・PyTorch が感度分析を推奨するという主張は，S41・S47・S48・S50 と補足のいずれにもなかった。S41 と S47 の「移行中・削除予定」は表の許容表現と一致。
- S48 の感度分析の出所は NNCF ignored_scope・ORT nodes_to_exclude のみで，TensorRT は「代表的なデータ」の行にだけ登場。表と一致。「1 段ずつ進める順」「較正法を比べ，足りなければ短い QAT」は「発表者の解釈」と明記されている。
- S47 は「LLM の 4bit 配布」と「ローカル推論」を 1 行にまとめているが，表の内容の範囲内で，事実の誤りではない。
- 目視確認の未実施は #11。

### (f) FP4（S50）
- MXFP4: 要素 FP4（E2M1），32 要素ブロック，scale E8M0。NVFP4: 16 要素ブロック，scale E4M3 + テンソル単位 FP32 scale。practice_tools_verified.md §7（OCP MX Spec v1.0 Table 1 の PDF 本文，NVIDIA ブログ）と一致。出典欄に「OCP MX Spec v1.0 Table 1」「NVIDIA ブログ Introducing NVFP4」と「per-group との対応は発表者の整理」がある。URL・原文は私は開いていない（確認していない）。NVFP4 の出所は NVIDIA のブログ記事（仕様書ではない）なので，出典欄の「原典」表現を使うなら「NVIDIA ブログ」と明記されている現状のままでよい（好み）。

### (g) STE・QAT・SmoothQuant の説明文
- S37: round は階段で勾配がほぼ至る所で 0，逆伝播は傾き 1 の直線で近似（STE），丸めと元の値の差は最大 0.5 目盛り（|round(y)−y| ≤ 0.5）。算術・符号とも正しい。STE の出所: Bengio 2013 §4（Straight-Through Estimator の節）と白書 §4.1・Krishnamoorthi の「backward pass is modeled as a straight through estimator」を確認。量子化への適用は白書という書き方も妥当。クリップ範囲外で勾配を 0 にする扱いはスライドにないが，簡略化として許容（好み）。
- S39: s_j = √(max|X_j| / max|W_j|)（原典 Eq. 4 の α = 0.5 の特殊形），(x_j/s_j)(w_j s_j) = x_j w_j（Eq. 3）。表の数値を再計算: s = (1, 4, 1)，変換後の活性最大 = (2, 4, 4)，重み最大 = (2, 4, 4)。スライドと一致し，α = 0.5 で両者の最大がそろうのも正しい。活性の最大 16 → 4（テンソル全体の最大も 16 → 4）で物差し 4 倍細かい，も算術として正しい。重みのテンソル全体の最大は 4 → 4 で変わらない点もスライドの趣旨と矛盾しない。指摘は #4・#5 のみ。
- S36（PTQ・QAT）・S38・S59（QAT 結果）は A 案から変更なし。S38・S46 の値は結果ログ §5 と一致（ResNet18 90.65 → 93.12，DeiT 91.90 → 93.70，S59 の 3 seed 値）。

### (h) 4 種の区別（原典／本環境の実測／説明用の計算例／発表者の解釈）
- 全 50 枚の出典欄を通読。計算例の枚（S3，S10，S11〜S16，S25 下部，S29，S39，S46 の 14B 行）はすべて「説明用の計算例（実測ではない）」，実験の枚はすべて「本環境の実測：結果ログ §…」，原典の枚は文献名と節，解釈の枚（S5，S26，S34，S45，S47，S48，S49，S50）は「発表者の解釈／整理」が付いている。
- 欠けているタグは #5（S39 の BN folding との類比）と #6（S25 の実用への示唆）のみ。
- S11 の「5 段階評価」「身長と物差し」（S28）は「説明用のたとえ」と明記されている。

### 変更していない既存の数値のサンプル再確認（問題なし）
- 結果ログ §4 の全比較表と S24・S33・S52〜S55・S59 を突き合わせ（R18/DeiT の W4 per-tensor 29.20/28.55，per-channel 90.70/91.90，group 92.25/94.05；W8A4 の minmax/percentile/mse，W4A4 など）。一致。
- S25 の Ablation: sensitivity.json の weight_acc（conv1 92.50，fc 93.55，patch_embed.proj 93.70，head 95.10）と一致。−0.95，−2.75，+0.10 = 2000 枚中 2 枚（1 枚 = 0.05 pp）の算術も正しい。
- S18: 結果ログ §7-1/7-3（8bit 40.50 → 27.18 dB，4bit 15.47 → 2.59 dB）と一致。S60: 94.29/95.23，torch 2.15.0・torchao 0.18.0，GPU/CPU 差 ±0.1〜0.2 pp と A4 最大 0.55 pp も一致。
- S21: 白書 Table 2（MobileNetV1 per-layer 非対称 0.001，per-channel 非対称 0.704，FP 0.709 など）のグラフ値と一致。「範囲差 100 倍超」は Jacob+ §3 に「than 100×) in ranges of weights for different output channels」とあり一致。

### 確認していない範囲
- S1，S2，S9，S19，S27，S35，S44，S51 の章扉・表紙，S30（BN folding），S36 の原典の節番号，S40（分類表）・S56〜S58・S61（補足）の原典の細部は A 案から変更がないため，サンプル確認以外は再検査していない。
- 見た目（はみ出し・小さい図）は検査①の範囲外。ただし S26 の図は PDF 上で小さめ（作者メモにも記載）。
- 公式ツールページ（S47・S48）の現況は取得していない（tools/practice_tools_verified.md との一致のみ確認）。
- Nagel 白書の式番号・節番号（§2.2 式(4)(6)(7)，§4.1 式(36) など）は今回新規に追加した箇所ではなく，再確認していない。

## 追記（torchao モードの実行結果）
`ex4_lowprec.py torchao`（CPU，本検査での実行）: 出た警告は 1 行のみで，内容は torch の `_pytree.py`「`<enum 'KernelPreference'>` ... register_constant() on Enum subclasses is deprecated」（W1120）。torch.ao から torchao への移行を知らせる警告ではない。fx_int8 では警告は 0 行。したがって S41 の「警告が出ても…（torch.ao は torchao へ移行中…の実例）」は，当日の画面と対応しない（#1 のとおり必須修正）。移行中・削除予定の根拠は practice_tools_verified.md §1（公式 docs）と S47 に置けば足りる。
結果の行（本検査の 1 回の実行値，共有マシン）: DeiT-Tiny FP32 80.2 ms（初回）→ 再測定 50.5 ms，重みのみ INT8 54.3 ms，動的 INT8 869.4 ms，精度 95.00 / 95.00 / 94.90。サイズ 22.04 / 6.24 MB。S41・S42 の値（FP32 再測定 45〜49，重みのみ 50〜54，動的 約 790）と同じ傾向（初回 FP32 が遅い，動的は約 16〜17 倍遅い）。FP32 が 2 回出て 1 回目が遅いという S41 の説明も再現した。
