# 本番版 参考文献リンク76件の検査（検査者: 作者ではない）

対象: `2026-11-20-quantization-study-final.pptx` / `.pdf`（61枚）。検査日 2026-11-20。スライド・他ファイルは編集していない。

## 結論

- 必須修正: 2件（S28・S48 の出典欄から、4種タグ「設定」「実測」の出所が消えた）。リンク自体（URL・付き方・見た目）は必須修正なし。
- 全30一意URLは実在し、表示文字と一致。リンクなし文献の混入なし。PDFにもリンクが残る。overflow 0。

## 指摘表

| スライド | 指摘 | 根拠 | 重大度 | 修正案 |
|---|---|---|---|---|
| S28 | 短縮で `設定: 結果ログ §1` が消えた（原典・図の2タグだけになった）。作者報告の「白書→白書[Nagel+…]」以外の削除 | 変更前: 「…／図: 説明用のたとえ／設定: 結果ログ §1」、現在: 「…（候補のみ）／図: 説明用のたとえ」。本文表の「99.99%は今回選んだ値」「91通り」の出所が出典欄から落ちる | 必須修正 | 末尾に `／設定: 結果ログ §1` を戻す（1行に収まるか要確認。収まらなければ「（候補のみ）」をさらに削る方が先） |
| S48 | 短縮で `実測: 結果ログ §2-5，§4，§5` が消えた。表の「実測: 較正で大差，QAT は1設定」「演習④の実測」の出所が出典欄に無い | 変更前の出典欄に有り、現在無し。表本文は「実測」と書くが出所なし | 必須修正 | 末尾に `／実測: 結果ログ §2-5，§4，§5` を戻す（長ければ `実測: 結果ログ`）。「確認 2026-11-20，practice_tools_verified.md」を削る手もある |
| S37 | 「（量子化への適用は白書）」と「図:」→「概念図」へ。前者は意味の補足が1つ落ちた | 変更前→現在の差分。ただし同内容は S61 の表（「量子化への適用は白書」）に残る | 推奨 | 容認可。残すなら「Bengio…§4（量子化への適用は白書）」を戻す |
| S40 | `（各論文の会議名・年は補足の引用注意を参照）` が消え、補足 S61 への誘導が無い | 差分。S61 は存在するが S40 から辿れない | 推奨 | 容認可。余白があるので `（会議名・年は補足 S61）` 程度を戻す |
| S47 | 出典欄が「公式ドキュメント確認」→「確認」、`tools/` 削除。意味は変わらないが「公式」の語は先頭「原典（公式）」に残る | 差分 | 好み | 現状可 |
| S22 | `白書 [Nagel+]` は他枚の `[Nagel+, arXiv2021]` と表記不統一 | 差分 | 好み | 現状可（短縮の意図） |
| S47 | ModelOpt のリンクが末尾の全角「）」と空白まで下線（「（ModelOpt）」＋空白）。S50 の「PFN「…」」にも下線が末尾空白まで伸びる | レンダリング目視（S47 3行目，S50 6行目） | 好み | リンク範囲から末尾空白を外す。発表上の害なし |
| S28 | 「MSE は白書」のようにリンク文字が直前の語に隣接（空白なし） | 目視 | 好み | 現状可 |
| S50 | 「内容未確認」の6件は存在・主題とも表示と合致（下記）。ただし「内容は未確認を含む」の注記はフッターに残してあり適切 | 下記 | 問題なし | 変更不要 |

## (1) URL検査（30一意URL）

方法: curl（UAのみ。個人情報・研究室名はURLに含めず）で HTTP 状態とタイトルを取得、arXivは `citation_author` / 日付も確認。

- arXiv 10件: すべて 200、題名・筆頭著者が表示と一致。1308.3432=Bengio+ 2013（Estimating or Propagating Gradients Through Stochastic Neurons）、1712.05877=Jacob+（Integer-Arithmetic-Only Inference）、1806.08342=Krishnamoorthi 2018（白書）、2102.05426=BRECQ（Li+）、2106.08295=Nagel+ 白書、2111.12293=PTQ4ViT（Yuan+）、2209.05433=FP8 Formats（Micikevicius+）、2210.17323=GPTQ（Frantar+）、2302.04304=Q-Diffusion（Li+）。会議名（Jacob CVPR2018，PTQ4ViT ECCV2022，Q-Diffusion ICCV2023）は私の知識と一致するが、ページ上の確認はしていない（arXiv要旨ページに会議名は出ない）。
- ツール14件（S47・S48）: すべて 200 で公式。pytorch/ao、docs.pytorch.org 2.15（PyTorch 2.15 documentation が実在）、ONNX Runtime「Quantize ONNX models」公式、openvinotoolkit/nncf、NVIDIA/Model-Optimizer、NVIDIA TensorRT「Quantization Workflows」公式、HF Transformers の bitsandbytes と「Choose a method」、ModelCloud/GPTQModel、ggml-org/llama.cpp の tools/quantize/README.md、AutoGPTQ/AutoGPTQ、casper-hansen/AutoAWQ、Xilinx/brevitas。転載サイトなし。
- S50 の8件:
  - MIT 6.5940: 200。「6.5940 Fall 2024 TinyML and Efficient Deep Learning Computing」、Quantization Part I/II・Lab 2 あり。ページに「Previous Courses: 2026 Fall」もあるので、2024 Fall を指す点は表示文字からは分からない（好み）。
  - CUHK Mo03: 200。PDF 64ページ、表紙「CMSC 5743 / Mo03: Quantization / Bei Yu」。
  - Quantization in Depth: 200（/courses/quantization-in-depth へ転送。リンク切れではない）。DeepLearning.AI のコース。HF共催はページ本文の確認を省略（既存資料の調査に記載あり）。
  - Poznanski: 200。「Neural Network Quantization in PyTorch」著者 Arik Poznanski。「Notebook」の実体は GitHub 側で、リンク先はブログ（既存調査の記述どおり）。
  - joisino: 200。「深層モデルの高速化 by 佐藤竜馬」。
  - PFN: 200。「大規模言語モデル(LLM)における低精度数値表現 by Preferred Networks」。表示の「LLMと低精度数値表現」と一致。
  - OCP MX Spec: curl は Cloudflare で 403（ブラウザでは開ける見込み）。WebFetch でPDF本体を取得でき、「OCP Microscaling Formats (MX) Specification」、Date: Sep 2023、Table 1「Format names and parameters of concrete MX-compliant formats」、E8M0 の節あり。MXFP4=E2M1・32要素・E8M0 の表中の数値そのものは目視していない。
  - NVIDIA NVFP4 ブログ: 200。本文に「groups of 16 values each share an FP8 (E4M3) scale」。テンソル単位FP32 scale は未確認。
- 確認できなかったこと: ブラウザでの実クリック、各サイトの将来の移動。`docs.pytorch.org/docs/2.15` のような版固定は将来変わりうる。

## (2) 文字不変（変更前 vs 現在、python-pptx、本文・表・ノート、61枚）

差分は S22・S28・S37・S40・S47・S48・S50 の出典欄のみ（7枚）。S47 は作者の報告外（報告に挙がった6枚+S47）だが実質は語の整理。ノート差分0、表セル差分0、他54枚は完全一致。
- S22: 白書 → 白書 [Nagel+]（報告どおり）
- S28: 「§3.1，…§4.2（候補として挙げるのみ）…／設定: 結果ログ §1」→「（候補のみ）／」設定タグ削除
- S37: 「，STE の原典は…[Bengio+] §4（量子化への適用は白書）／図: 説明用の概念図」→「，STE は…§4／概念図」
- S40: 白書 → 白書 [Nagel+, arXiv2021]，「（各論文の会議名・年は補足の引用注意を参照）」削除，「軸の整理は」→「軸は」
- S47: 「公式ドキュメント確認 2026-11-20，tools/practice_tools_verified.md」→「確認 2026-11-20，practice_tools_verified.md」
- S48: 「公式ドキュメント確認…，tools/…」→「確認…」，「，段の順，較正比較→短い QAT／実測: 結果ログ §2-5，§4，§5」の後半を削除
- S50: 「さらに学ぶ候補（…）」→「さらに学ぶ:」ほか短縮。「内容は未確認」注記は残存。

## (3) リンクの付き方

- hlinkClick は全76件が出典欄「だけ」ではなく、S47 の表・S50 の箇条書き・S61 の表本文にも付く（作者の意図どおりなら問題なし）。各ランは表示文字そのもの（文献名のみ）で、周囲の文字に広がっていない（末尾空白を除く）。
- スライド別rels 61本、一意URL 30。PDF側の URI も同30件で、pptx と完全一致。
- リンクなしの8件（AdaRound、LLM.int8()、SmoothQuant、AWQ、QLoRA、llm-compressor、vLLM、PEFT）は、S40・S47・S22・S61 等でいずれもリンクなしを確認。混入なし。
- URL推測: 引用ノート付録C・ファイル一覧のarXiv IDと一致（links_report.md の出所と整合、ID→題名は上記で全件裏取り）。ツールURLは practice_tools_verified.md 由来で、全件実在。S50 の6件は既存資料の調査由来で、全件上記のとおり実在・主題一致。推測生成の疑いは無し。
- 保留: practice_tools_verified.md の記述との照合は、URLが全て実在し表示と合うことの確認までで、同ファイルの各節との1対1突合はしていない。

## (4) 見た目

- `tools/render.sh` で再描画（61ページ）、`check_overflow.py` は OVERFLOW 0。再描画PDFと同梱PDFのテキストは一致。
- 原寸目視: S22・S28・S37・S40・S47・S48・S50・S61。出典欄の折り返しは S50 のみ2行（下端切れなし、ページ番号とも干渉なし）。他は1行。リンク色（青＋下線）は表の薄い青背景・白背景のどちらでも読める。ヘッダ行は白文字で、リンクなし。
- S47 の「NVIDIA Model Optimizer（ModelOpt）＋TensorRT」は表セル内で折り返し、TensorRT の途中で改行（「Ten/sorRT」）。読めるが見栄えは悪い。推奨（好み寄り）: セル幅か語順の調整。変更前からの問題かは未比較。
- PDFのリンク: Link注釈 78、URI 78（pptx 76件より2多い＝折り返しで2分割された注釈と推定）。全URIが30一意URLと一致、PDFにリンクは残る。ビューアでのクリック動作は未確認。
- 未確認: PowerPoint 本体での表示（LibreOffice描画のみ）。S4・S6・S8 ほかリンク付き出典欄のある残りの枚の原寸目視は、overflow 0 とテキスト一致の確認にとどめ、全枚の原寸目視はしていない。
