"""輪講 最終回（8.4.5〜8.6, p320〜329）のスライドを作る。
使い方: <venv>/bin/python tools/build.py   （このフォルダの親 = 2026-11-26-rinko-final で実行）
出力: 2026-11-26-rinko-8.4.5-8.6.pptx
"""
import copy
import os
import sys

from lxml import etree
from pptx.oxml.ns import qn

from pptx.enum.text import PP_ALIGN

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rinkokit as K  # noqa: E402
from rinkokit import (BLUE, C_FROZEN, C_TEXT, C_TODAY, C_TRAIN, GRAY, RED, arrow, box, callout, eq, picture, table, text)  # noqa: E402
from slidekit import L_CONTENT, L_TITLEONLY, Deck, _tag_runs  # noqa: E402

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FIG = os.path.join(HERE, "figures")
OUT = os.path.join(HERE, "2026-11-26-rinko-8.4.5-8.6.pptx")

K.CITES.update({
    "[Dai+, NeurIPS2023]": "https://arxiv.org/abs/2305.06500",
    "[Liu+, NeurIPS2023]": "https://arxiv.org/abs/2304.08485",
    "[Liu+, CVPR2024]": "https://arxiv.org/abs/2310.03744",
    "[Luo+, NeurIPS2023]": "https://arxiv.org/abs/2305.15023",
    "[Luo+, arXiv2023]": "https://arxiv.org/abs/2302.08106",
    "[Houlsby+, ICML2019]": "https://arxiv.org/abs/1902.00751",
    "[Hu+, ICLR2022]": "https://arxiv.org/abs/2106.09685",
    "[Aghajanyan+, ACL2021]": "https://arxiv.org/abs/2012.13255",
    "[Sanh+, ICLR2022]": "https://arxiv.org/abs/2110.08207",
    "[Iyer+, arXiv2022]": "https://arxiv.org/abs/2212.12017",
    "[Chung+, arXiv2022]": "https://arxiv.org/abs/2210.11416",
    "[Alayrac+, NeurIPS2022]": "https://arxiv.org/abs/2204.14198",
    "[Li+, ICML2023]": "https://arxiv.org/abs/2301.12597",
    "[Lu+, NeurIPS2022]": "https://arxiv.org/abs/2209.09513",
    "[Shazeer, arXiv2020]": "https://arxiv.org/abs/2002.05202",
    "[Dettmers+, NeurIPS2023]": "https://arxiv.org/abs/2305.14314",
    "[Liu+, ICML2024]": "https://arxiv.org/abs/2402.09353",
    "[Jain+, CVPR2023]": "https://arxiv.org/abs/2211.06220",
    "[Liu+, ECCV2024]": "https://arxiv.org/abs/2303.05499",
    "[McKinzie+, ECCV2024]": "https://arxiv.org/abs/2403.09611",
    "[Radford+, ICML2021]": "https://arxiv.org/abs/2103.00020",
    "[Goyal+, CVPR2017]": "https://arxiv.org/abs/1612.00837",
    "[Antol+, ICCV2015]": "https://arxiv.org/abs/1505.00468",
    "[Carion+, arXiv2025]": "https://arxiv.org/abs/2511.16719",
    "[Chiang+, Blog2023]": "https://lmsys.org/blog/2023-03-30-vicuna/",
})

d = Deck()
_orig_notes = d._notes
d._notes = lambda s_, notes: _orig_notes(s_, notes.strip().replace("，", "、").replace("．", "。") if notes else notes)
TOC = []  # (節, スライド番号)


def new(title, notes="", src=""):
    """「タイトルとコンテンツ」レイアウトで作る．本文の箇条書きは bl() がプレースホルダーに流し込む．"""
    s = d._new(L_CONTENT)
    s.shapes.title.text = title
    _tag_runs(s.shapes.title.text_frame._txBody)
    # src は出典の控え（スライドには出さない．見本どおり本文中にリンクで書く）
    d._notes(s, notes)
    return s


_used = set()


def bl(s, items, x=0.92, y=3.5, w=32.0, h=13.8, size=None):
    """研究室テンプレートの本文プレースホルダー（■ / • の段落スタイル，字下げ，色はマスターのまま）に箇条書きを入れる．
    size を省くとマスターの大きさ（■ 28pt，• 24pt）．指定すると ■ は size，• は size−2．"""
    ph = next(p for p in s.placeholders if p.placeholder_format.idx == 1)
    if id(s) in _used:  # 2つ目の箇条書き：同じプレースホルダーを複製して使う
        el = copy.deepcopy(ph._element)
        s.shapes._spTree.append(el)
        new_id = max(int(i) for i in s.shapes._spTree.xpath("//p:cNvPr/@id")) + 1
        el.xpath("./p:nvSpPr/p:cNvPr")[0].set("id", str(new_id))
        ph = s.shapes[-1]
        ph.text_frame.clear()
    _used.add(id(s))
    ph.left, ph.top, ph.width, ph.height = K.Emu(K.cm(x)), K.Emu(K.cm(y)), K.Emu(K.cm(w)), K.Emu(K.cm(h))
    tf = ph.text_frame
    first = True
    for it in items:
        t, lvl = (it, 0) if isinstance(it, str) else it
        p = tf.paragraphs[0] if first else tf.add_paragraph()
        first = False
        p.level = lvl
        # 行頭が赤字でも記号はマスターの色（灰）のままにする
        pPr = p._p.get_or_add_pPr()
        bc = etree.SubElement(pPr, qn("a:buClr"))
        sc = etree.SubElement(bc, qn("a:schemeClr"), val="tx1")
        etree.SubElement(sc, qn("a:lumMod"), val="75000" if lvl == 0 else "65000")
        etree.SubElement(sc, qn("a:lumOff"), val="25000" if lvl == 0 else "35000")
        sz = None if size is None else [size, size - 2, size - 2][lvl]
        for k, line in enumerate(t.split("\n")):
            if k:
                p.add_line_break()
            K.add_rich(p, line, size=sz, math_size=sz or [28, 24, 24][lvl])
    _tag_runs(tf._txBody)
    return ph


def drop_empty_placeholders():
    """bl() を使わなかったスライドの空の本文プレースホルダーを消す．"""
    for sl in d.prs.slides:
        for ph in list(sl.placeholders):
            if ph.placeholder_format.idx == 1 and not ph.text_frame.text.strip():
                ph._element.getparent().remove(ph._element)


# =====================================================================
# 0. 導入
# =====================================================================
d.title_slide("8.4.5~8.6 p320~329", "2026/11/26　油谷 陽樹", notes="""
最終回．担当は 8.4.5 指示学習から章末の 8.6 まで．
BLIP-2（8.4.4）までは前回の範囲なので，今日は「BLIP-2 の次に何が起きたか」から入る．
""")

s = new("（復習）8.2〜8.4.4 の流れ", notes="""
8章は「画像と自然言語（V&L）」．流れを一度おさらいしてから入る．
8.2：Transformer 以前．CNN で画像，RNN で質問文を符号化して，要素積や注意で混ぜ，VQA を分類として解いていた．タスクごとにモデルを設計していた．
8.3：Transformer 以後．Web の画像・キャプションで大規模に事前学習（ITC，ITM，MLM，キャプション生成）し，色々なタスクに使い回す．CLIP もここ．
8.4：大規模言語モデル（LLM）を V&L に持ち込む．8.4.3 で本が挙げた課題は2つ．(1) LLM は画像を見たことがないので，画像エンコーダと LLM の間を橋渡しする必要がある．(2) LLM は大きいので，丸ごと学習すると高いし，元の能力を忘れる（破滅的忘却）．
BLIP-2 は (1) を Q-Former で解いた例．今日の範囲は，(1) の発展として InstructBLIP と LLaVA，(2) の答えとして LaVIN（アダプタ）と LoRA，と整理できる．
最後の 8.5 は「V&L の話を，普通の画像認識の側から見るとどううれしいか」という話．
""")
y0 = 3.6
for i, (t, sub, fill) in enumerate([
    ("8.2\nTransformer 台頭前", "CNN＋RNN\nタスクごとに設計", C_FROZEN),
    ("8.3\nTransformer 台頭後", "大規模事前学習\nITC・ITM・MLM，CLIP", C_FROZEN),
    ("8.4.1〜8.4.4\nLLM を利用", "LLM とは\nBLIP-2（Q-Former）", C_FROZEN),
    ("8.4.5〜8.6\n⟪今日はここ⟫", "指示学習・アダプタ\n自然言語で画像認識", C_TODAY),
]):
    x = 0.9 + i * 8.25
    box(s, t, x, y0, 7.3, 1.9, fill=fill, size=18, bold=True)
    text(s, sub, x, y0 + 2.0, 7.3, 1.6, size=15, align=PP_ALIGN.CENTER)
    if i < 3:
        arrow(s, x + 7.35, y0 + 0.95, x + 8.2, y0 + 0.95)
text(s, "8.4.3 で挙げられた，LLM を V&L に使うときの課題 → 今日の手法の位置づけ", 0.9, 8.1, 32, 0.9, size=20, bold=True)
box(s, "① LLM は画像を見たことがない\n→ 画像エンコーダと LLM の橋渡しを学習", 0.9, 9.3, 15.6, 2.4, fill=C_TEXT, size=18)
box(s, "② LLM は大きい：丸ごと学習すると高い・忘れる\n→ 一部だけを効率よく学習", 17.4, 9.3, 15.6, 2.4, fill=C_TEXT, size=18)
box(s, "BLIP-2（前回）：Q-Former\n8.4.5 指示学習：InstructBLIP，LLaVA", 0.9, 12.4, 15.6, 2.2, fill=C_TRAIN, size=17)
box(s, "8.4.6 アダプタ：LaVIN（RepAdapter）\n低ランク適応：LoRA", 17.4, 12.4, 15.6, 2.2, fill=C_TRAIN, size=17)
arrow(s, 8.7, 11.75, 8.7, 12.35)
arrow(s, 25.2, 11.75, 25.2, 12.35)
text(s, "8.5：自然言語を使うと，画像分類や物体検出のような「普通の画像認識」もうれしい（3つの恩恵）", 0.9, 15.2, 32, 0.9, size=18)
text(s, "8.6：章のまとめ", 0.9, 16.1, 32, 0.9, size=18)

s = new("今日の範囲と教科書の対応", notes="""
今日の範囲は10ページ．このうち 8.4.6（アダプタ）が一番重くて，式が7本ある．
スライドでは，本に書いてあることに加えて「本にない補足」を入れている．補足のスライドはタイトルに（補足）と書くか，吹き出しで示す．
""")
TOC_TABLE = s

# =====================================================================
# A. 8.4.5 指示学習
# =====================================================================
s = new("8.4.5 指示学習（教示学習）とは", src="教科書 p.320，脚注37．例：T0 [Sanh+, ICLR2022]，OPT-IML [Iyer+, arXiv2022]", notes="""
本の主張：LLM を上手く使うには，モデルの中に眠っている知識や能力を引き出すことが大事．
引き出し方として，プロンプトの工夫（プロンプトエンジニアリング）と本文内学習（in-context learning．8.4.2 の Few-shot の例）はすでに出てきた．もう1つが指示学習．
指示学習は「指示文（プロンプト）に従ってタスクを解く」ように LLM をファインチューニングすること．色々なタスクを「指示＋回答」の形にそろえて一緒に学習する．
ポイントは，特定のタスクを覚えさせるのではなく「指示に従う」こと自体を覚えさせる点．なので，学習に使っていないタスクや指示にも強くなる．
下の表は（補足）．4つの方法を「パラメータを更新するか」「何を用意するか」で並べた．指示学習は，FT（パラメータ更新）をするけれど，その目的が「1つのタスク」ではなく「指示に従う力」という点が通常の FT と違う．
脚注37の例：文献[363] は T0．11B のモデルが，学習に使っていない11個のデータセットのうち9個で GPT-3（175B）と同等以上だった（約16分の1のサイズ）．文献[364] は OPT-IML．指示学習した 30B のモデルが，指示学習していない元の OPT 175B を複数のベンチマークで上回った．
つまり「大きさ」より「指示に従うように学習したか」が効く場合がある，というのが脚注の言いたいこと．
想定質問：Flan-T5 も指示学習？ → そう．BLIP-2 の LLM として出てきた FlanT5 [360] は，T5 を指示学習したもの（Scaling Instruction-Finetuned Language Models）．
""")
bl(s, [
    "LLM の知識・能力を引き出す方法",
    ("プロンプトの工夫，本文内学習（8.4.2）", 1),
    ("指示学習：指示に従って解くように LLM を FT", 1),
    ("→ ⟪未知のタスクや指示⟫にも強くなる", 1),
], y=3.3, h=4.9)
table(s, [
    ["方法", "更新", "何を用意するか", "身につくもの"],
    ["プロンプトエンジニアリング", "なし", "入力文の書き方", "（引き出すだけ）"],
    ["本文内学習（Few-shot）", "なし", "入力に解き方の例を並べる", "（引き出すだけ）"],
    ["通常のファインチューニング", "あり", "1つのタスクの正解データ", "そのタスクを解く力"],
    ["指示学習", "あり", "多数のタスクを「指示＋回答」の形にしたデータ", "⟪指示に従う力⟫"],
], 0.92, 8.3, 32.0, [8.0, 2.4, 11.0, 6.0], row_h=1.15, size=16, fills={(4, 0): C_TODAY, (4, 1): C_TODAY, (4, 2): C_TODAY, (4, 3): C_TODAY})
text(s, "（補足）脚注37：T0 [Sanh+, ICLR2022]（11B）は未知の11データ中9個で GPT-3（175B）以上．\nOPT-IML [Iyer+, arXiv2022]（30B）は OPT（175B）を上回る", 0.92, 15.0, 32, 1.8, size=16, color=GRAY)

s = new("8.4.5 （補足）答えの「形式」", src="VQA の評価指標：VQA v1 [Antol+, ICCV2015]（v2 [Goyal+, CVPR2017] も同じ指標）", notes="""
これは本にない補足．指示学習のうれしさを具体的にイメージするための例．
LLM を載せた V&L モデル（BLIP-2 など）は，VQA の答えを「選ぶ」のではなく「文章で生成する」．8.1 の脚注1にもあった話．
一方，VQA のデータセットの正解は「red」「2」「yes」のような短い単語．評価は，10人のアノテータの回答と照らし合わせて，一致した人数に応じて点をつける（3人以上と一致すれば満点．min(一致人数/3, 1)．正確には10人から9人を選ぶ10通りで平均する．比べる前に小文字化や句読点・冠詞の除去といった正規化をしてから完全一致を見る）．この指標は VQA v1 の論文で定義され，v2 でも同じものを使う．
上の図は説明のための架空の例．だから，中身は合っていても「The bus is red and white.」のように文章で答えると，正解の文字列と一致せず点にならない．
この「答えの形式」を合わせるのが指示文の役割の1つ．次のスライドの表8.1 にある「A short answer to the question is」は，まさに短く答えさせるための指示．
LLaVA-1.5 でも「Answer the question using a single word or phrase.」のような短答用の指示を学習データに入れて，VQA の点が上がった（後で出てくる）．
注意：BLIP-2 のゼロショット VQA が FT モデルより低かった理由は形式だけではない．あくまで「指示に従わせる意味」の一例として出している．
""")
box(s, "画像：赤いバス\n質問：What color is the bus?", 0.9, 3.6, 9.0, 2.6, fill=C_TEXT, size=18)
arrow(s, 9.95, 4.9, 11.3, 4.9)
box(s, "生成モデルの回答\n「The bus is red and white.」", 11.4, 3.6, 10.0, 2.6, fill=C_FROZEN, size=18)
arrow(s, 21.45, 4.9, 22.8, 4.9)
box(s, "正解（アノテータ10人）\nred ×8，red and white ×2", 22.9, 3.6, 10.1, 2.6, fill=C_FROZEN, size=18)
text(s, "（架空の例）", 28.0, 6.3, 5.0, 0.8, size=15, color=GRAY, align=PP_ALIGN.RIGHT)
callout(s, "中身は合っているのに⟪文字列が一致しない⟫ → 点にならない", 11.0, 6.8, 13.0, 1.4, tail=(16.4, 6.25), size=17)
bl(s, [
    "VQA [Antol+, ICCV2015]：10人の回答と照合して採点",
    ("点 ＝ min(一致人数 / 3, 1)．答えは「red」「2」などの短い句", 1),
    "LLM を載せた V&L モデルは答えを文章で生成する（8.1 脚注1）",
    ("→ 「どんな形で答えるか」も指示で伝える必要がある", 1),
    ("例：表8.1 の「A short answer to the question is」", 1),
    ("例：LLaVA-1.5 の短答の指示 [Liu+, CVPR2024]", 1),
], y=8.6, h=8.6)

s = new("8.4.5 指示学習のデータ（表8.1）", src="教科書 p.321 表8.1（[365] InstructBLIP [Dai+, NeurIPS2023] の例）", notes="""
本の説明：指示学習のデータは，人手か学習済み LLM を使って，既存の V&L データセットを「タスクの指示文＋回答文」の形に変換して作るのが一般的．
InstructBLIP では，タスクごとに 10〜15 個の指示文のテンプレートを用意する．表8.1 はその例で，上がキャプション生成，下が VQA．<Image> の位置に画像（から作ったトークン）が入り，{Question} に元のデータセットの質問が入る．
テンプレートを複数用意するのは（補足），言い回しが少し違うだけで答えられなくなるのを防ぐため．人がどう聞いてくるかは分からないので，色々な聞き方に慣れさせておく．
VQA のテンプレートがどれも「short answer」と短答を求めているのは，前のスライドで話した評価形式に合わせるため．
""")
picture(s, f"{FIG}/book/tab8_1.png", 0.92, 3.4, w=19.5)
text(s, "表8.1：InstructBLIP [Dai+, NeurIPS2023] の指示文の例", 0.92, 13.7, 19.5, 0.9, size=18)
bl(s, [
    "既存データセットを変換",
    ("人手か LLM で作る", 1),
    "タスクごとに10〜15個のテンプレート",
    ("<Image>：画像", 1),
    ("{Question}：質問", 1),
], x=20.8, y=3.4, w=12.3, h=7.5)
callout(s, "（補足）言い回しを何通りも用意して，聞き方が変わっても答えられるようにする", 20.8, 11.3, 12.2, 3.0, size=16)
callout(s, "VQA の指示はどれも⟪短く答えさせる⟫形（前のスライドの話）", 0.92, 15.0, 19.5, 1.5, size=16)

s = new("8.4.5 損失は回答部分だけ", src="教科書 p.321 脚注38", notes="""
脚注38の補足．指示学習では，入力の系列は「画像のトークン，指示文，回答文」がつながったもの．
LLM の学習は次単語予測（言語モデル損失）だが，損失を計算するのは回答の部分だけ．指示文は「条件として与える入力」であって，モデルに作らせたい出力ではないから．
実装では，指示文の部分の正解ラベルを「無視する値」にして損失から外すのが普通（PyTorch の CrossEntropyLoss なら ignore_index=-100）．
もし指示文の部分も損失に入れると，「指示文そのものを書く」練習もしてしまい，学習が回答以外に引っ張られる．
InstructBLIP は Q-Former だけを最適化するので，指示学習自体は A100（40G）16枚で 1.5 日以内に終わる，と本にある．比較的安い．
""")
toks = [("画像\nトークン", C_FROZEN, 3.0), ("Write", C_TEXT, 2.0), ("a short", C_TEXT, 2.5), ("description…", C_TEXT, 4.2),
        ("A", C_TRAIN, 1.4), ("sheep", C_TRAIN, 2.4), ("walking", C_TRAIN, 2.9), ("…", C_TRAIN, 1.3), ("<EOS>", C_TRAIN, 2.5)]
x = 1.5
for t, f, w in toks:
    box(s, t, x, 4.2, w, 1.6, fill=f, size=16)
    x += w + 0.25
text(s, "入力 ⟶", 1.5, 3.3, 5, 0.8, size=16, color=GRAY)
box(s, "指示文：損失を計算しない（条件として与えるだけ）", 1.5, 6.3, 14.0, 1.2, fill=None, size=16, color=GRAY, dash=True)
box(s, "回答文：ここだけで次単語予測の損失", 16.0, 6.3, 12.5, 1.2, fill=None, size=16, line=RED)
bl(s, [
    "損失を計算するのは⟪回答部分だけ⟫",
    ("指示文はモデルに作らせたい出力ではなく，条件として与える入力", 1),
    ("（補足）実装では指示文の位置の正解ラベルを無視する値にする（PyTorch の ignore_index=-100 など）", 1),
    "InstructBLIP は Q-Former だけを最適化 → 指示学習はA100（40G）×16 で 1.5 日以内",
], y=8.6, h=8.5)

s = new("8.4.5 InstructBLIP：概要", src="教科書 p.321．[365] InstructBLIP [Dai+, NeurIPS2023]，BLIP-2 [Li+, ICML2023]", notes="""
本の説明：InstructBLIP は，前回出てきた BLIP-2 を指示学習したもの．学習済みの BLIP-2 に指示文と画像を入れて，続く回答部分を正しく出せるように，Q-Former だけを言語モデル損失で最適化する．画像エンコーダと LLM は凍結のまま．
（補足）本には書かれていないが，InstructBLIP の一番の工夫は「指示文を Q-Former にも入れる」こと（instruction-aware Q-Former）．
BLIP-2 の Q-Former は，質問が何であっても，画像から同じ32個のクエリ特徴を取り出していた．でも「何色？」と聞かれたときと「何匹？」と聞かれたときでは，必要な画像の情報は違うはず．
InstructBLIP では，指示文のトークンを Q-Former の中でクエリと一緒に自己注意させる．するとクエリが指示に合わせて，画像から取り出す情報を変えられる．
指示文は LLM にも入る（右側の矢印）．Q-Former 側は「何を見るか」，LLM 側は「どう答えるか」に使われるイメージ．
""")
box(s, "画像エンコーダ\n（凍結）", 1.0, 6.0, 5.2, 2.4, fill=C_FROZEN, size=17)
box(s, "Q-Former\n（学習）", 8.0, 5.4, 6.4, 3.6, fill=C_TRAIN, size=18, bold=True)
box(s, "学習可能なクエリ\n（32個）", 8.0, 10.4, 3.0, 1.9, fill=C_TRAIN, size=13)
box(s, "指示文\n「What color…」", 11.4, 10.4, 3.0, 1.9, fill=C_TEXT, size=13)
box(s, "全結合層\n（凍結）", 16.2, 6.3, 3.4, 1.8, fill=C_FROZEN, size=15)
box(s, "LLM\n（凍結）", 21.4, 5.4, 5.0, 3.6, fill=C_FROZEN, size=18, bold=True)
box(s, "回答\n「red」", 28.2, 6.2, 4.2, 2.0, fill=C_TEXT, size=16)
box(s, "指示文", 21.4, 10.4, 5.0, 1.9, fill=C_TEXT, size=15)
arrow(s, 6.25, 7.2, 7.95, 7.2)
arrow(s, 9.5, 10.35, 9.5, 9.05)
arrow(s, 12.9, 10.35, 12.9, 9.05, color=RED, width=2.5)
arrow(s, 14.45, 7.2, 16.15, 7.2)
arrow(s, 19.65, 7.2, 21.35, 7.2)
arrow(s, 23.9, 10.35, 23.9, 9.05)
arrow(s, 26.45, 7.2, 28.15, 7.2)
text(s, "InstructBLIP [Dai+, NeurIPS2023]：学習済みの BLIP-2 [Li+, ICML2023] に指示文と画像を入れ，⟪Q-Former だけ⟫を最適化", 0.92, 3.3, 32, 1.6, size=19)
callout(s, "（補足）指示文を⟪Q-Former にも入れる⟫\n→ 指示に合わせて，画像から取り出す情報を変える\n（instruction-aware Q-Former．BLIP-2 では質問に関係なく同じ特徴）", 1.0, 13.0, 22.0, 3.8, tail=(12.9, 12.4), size=16)

s = new("8.4.5 InstructBLIP：性能", src="教科書 p.321．[365] [Dai+, NeurIPS2023]，Flamingo [366] [Alayrac+, NeurIPS2022]", notes="""
本の説明：原論文では VQA，キャプション生成，視覚推論などからなる26個のベンチマークを用意し，13個を指示学習に，残り13個を評価用（学習で見ていない未知のベンチマーク）に使った．
結果，ほとんどの評価用タスクで BLIP-2 より数〜十数%改善．さらに一番小さい InstructBLIP（4B）が，多くのタスクで Flamingo（80B）を上回った．
ここで大事なのは「評価用の13個は学習に使っていない」こと．つまり指示学習で「未知のタスクに強くなる」ことを，V&L でも確かめた，という実験になっている．
Flamingo（[366]）は DeepMind の V&L モデルで，画像を見ながら Few-shot（本文内学習）ができることで有名．原論文では，両方で評価できた6個のデータセットすべてで，4B の InstructBLIP（FlanT5-XL）が Flamingo-80B を上回り，相対的な改善は平均 24.8%．20分の1のサイズで上回ったことになる．
本文の「InsutructionBLIP」は InstructBLIP の誤植．
""")
bl(s, [
    "26個のベンチマーク（VQA，キャプション生成，視覚推論 など）",
    ("13個を指示学習に，残り13個を評価用（未知）に使う", 1),
    ("→ 「学習で見ていないタスク」にどれだけ強いかを測る", 1),
    "結果",
    ("ほとんどの評価用タスクで BLIP-2 より数〜十数%改善", 1),
    ("Flamingo [Alayrac+, NeurIPS2022]（⟪80B⟫）を，最小の InstructBLIP（⟪4B⟫）が多くのタスクで上回る", 1),
], y=3.5, h=9.5)
box(s, "学習用 13個", 4.0, 13.2, 9.0, 1.5, fill=C_TRAIN, size=18)
box(s, "評価用 13個（学習で見ない）", 13.6, 13.2, 11.5, 1.5, fill=C_TEXT, size=18)
callout(s, "本文の「InsutructionBLIP」は InstructBLIP の誤植", 22.5, 15.3, 10.5, 1.6, tail=(24.0, 14.75), size=15)

s = new("8.4.5 LLaVA：モデル構成", src="教科書 p.322 図8.20．[367] LLaVA [Liu+, NeurIPS2023]，[368] Vicuna [Chiang+, Blog2023]", notes="""
本の説明：InstructBLIP のほかにも指示学習を使った V&L モデルはたくさんあり，代表例が LLaVA．
画像エンコーダは CLIP（ViT-L/14），LLM は Vicuna．Vicuna は LLaMA を ChatGPT との対話データでファインチューニングしたオープンなチャットモデル．
画像エンコーダの出力系列（画像特徴）を，全結合層 W で LLM の単語埋め込みと同じ次元に変換する．変換した画像特徴の系列と，プロンプトの単語埋め込み系列をつなげて LLM に入れる．
（補足）BLIP-2 との違いを比べると分かりやすい．BLIP-2 は Q-Former で画像を32個のトークンに「要約」してから LLM に渡す．LLaVA は要約せずに，ViT のパッチトークン全部（224px，パッチ14 なら 16×16=256個）を線形変換して渡す．
LLaVA は構造がとても簡単．トークン数が多い分 LLM の計算は増えるが，画像の情報を落としにくい．
""")
picture(s, f"{FIG}/book/fig8_20.png", 0.92, 3.3, h=13.9)
bl(s, [
    "LLaVA [Liu+, NeurIPS2023]",
    ("画像：CLIP ViT-L/14", 1),
    ("LLM：Vicuna [Chiang+, Blog2023]", 1),
    ("画像特徴を全結合層 $\\boldsymbol{W}$ で単語埋め込みの次元へ変換し，プロンプトとつなげて LLM へ", 1),
], x=17.0, y=3.3, w=16.0, h=7.4)
table(s, [
    ["（補足）", "BLIP-2", "LLaVA"],
    ["橋渡し", "Q-Former＋全結合層", "⟪全結合層 $\\boldsymbol{W}$ だけ⟫"],
    ["LLM に渡す画像トークン", "32個に要約", "パッチ全部（256個）"],
], 16.6, 11.4, 16.5, [5.2, 5.8, 5.5], row_h=1.3, size=15)

s = new("8.4.5 LLaVA：2段階の指示学習", src="教科書 p.323．[367] [Liu+, NeurIPS2023]", notes="""
本の説明：LLaVA の指示学習は2段階．
1段階目：画像エンコーダ（CLIP）と LLM（Vicuna）は固定して，全結合層 W だけを画像キャプション生成タスクで最適化する．データは Conceptual Captions をフィルタリングした 59万5千の画像・キャプションペア．指示文は，あらかじめ用意したキャプション生成用の指示文リストからランダムに選ぶ．
2段階目：主なタスクは対話，詳細な画像キャプション生成，視覚推論の3種類（データの作り方は次のスライド）．W と LLM をファインチューニングする．画像エンコーダは固定のまま．
（補足）1段階目の目的は，画像特徴を LLM の「単語埋め込みの空間」に合わせること（特徴のアライメント）．W しか学習しないので，「この画像特徴は LLM にとってこういう単語の並びに相当する」という対応表を作る段階と言える．
2段階目は，その上で「指示に従って答える」力を学ぶ段階．ここでは LLM も学習する．
1段階目で W を合わせておかないと，ランダムな W から出てくる意味不明なトークンのせいで，2段階目で LLM が壊れやすい．
本の評価：BLIP-2 よりシンプルな構成だが優れた性能を示す．改良版の LLaVA-1.5 もすでに提案されている．
「Coceptual Caption」は Conceptual Captions の誤植．
""")
table(s, [
    ["", "1段階目", "2段階目"],
    ["目的（補足）", "画像特徴を LLM の単語埋め込みの空間に合わせる\n（特徴のアライメント）", "指示に従って答える力をつける"],
    ["タスク", "画像キャプション生成", "対話，詳細なキャプション生成，視覚推論"],
    ["データ", "Conceptual Captions をフィルタした\n59.5万の画像・キャプションペア", "GPT-4 で作った対話データ\n（次のスライド）"],
    ["学習する部分", "⟪全結合層 $\\boldsymbol{W}$ だけ⟫", "⟪$\\boldsymbol{W}$ と LLM⟫（画像エンコーダは固定）"],
], 0.92, 3.5, 32.0, [5.0, 13.5, 13.5], row_h=1.75, size=17)
callout(s, "本文の「Coceptual Caption」は\nConceptual Captions の誤植", 22.0, 13.7, 11.0, 2.2, size=15)
text(s, "LLaVA は BLIP-2 よりシンプルな構成だが，優れた性能を示す（改良版 LLaVA-1.5 [369]）", 0.92, 13.9, 20.5, 1.8, size=18)

s = new("8.4.5 LLaVA：2段階目のデータ", src="教科書 pp.322–323．[367] [Liu+, NeurIPS2023]", notes="""
本の説明：LLaVA の指示学習データは「人間とエージェントの対話」の形．Human の発言に指示文，Assistant の発言に正解を書く．LLM の出力はテキストなので，Assistant の発言部分を正しく出せるように次単語予測で学習する（ここでも損失は回答部分だけ）．
データの作り方（前のスライドの2段階目で使うもの）：COCO の画像に付いているキャプションと物体のバウンディングボックスを使い，GPT-4 の本文内学習で対話データを作る．
（補足）ここがおもしろいところで，GPT-4 は画像を見ていない．当時の GPT-4 はテキストしか入力できなかったので，画像の代わりに「キャプション5文」と「物体名と座標の一覧」を文字で渡し，それを元に会話・詳細な説明・複雑な推論の3種類のデータを書かせた．
原論文では「テキストしか入力できない GPT-4 または ChatGPT」と書かれている．つまり「画像の内容を文字で表したもの」から，言語の得意な LLM に V&L の学習データを作らせた．これでアノテーションの手間をかけずに，大量の指示学習データを用意できた．
件数：会話 58K，詳細な説明 23K，複雑な推論 77K，計 158K（原論文）．
""")
box(s, "Human：Describe the image concisely.\nAssistant：A sheep walking around a bench.", 0.92, 3.5, 20.0, 2.0, fill=C_TEXT, size=17)
text(s, "← Assistant の発言部分を出力できるように次単語予測で学習", 21.2, 3.9, 12.0, 1.5, size=16)
text(s, "2段階目のデータの作り方：COCO のキャプション・物体の位置＋GPT-4", 0.92, 6.3, 32, 0.9, size=19, bold=True)
box(s, "COCO の画像", 0.92, 8.6, 4.6, 2.6, fill=C_FROZEN, size=17)
box(s, "キャプション（5文）\n＋\n物体名と座標の一覧\n（文字だけ）", 7.2, 7.7, 7.6, 4.4, fill=C_TEXT, size=17)
box(s, "GPT-4\n（テキストのみ）", 16.2, 8.6, 6.2, 2.6, fill=C_FROZEN, size=17, bold=True)
box(s, "会話　58K\n詳細な説明　23K\n複雑な推論　77K\n計 158K", 23.6, 7.7, 9.4, 4.4, fill=C_TRAIN, size=17)
arrow(s, 5.55, 9.9, 7.15, 9.9)
arrow(s, 14.85, 9.9, 16.15, 9.9)
arrow(s, 22.45, 9.9, 23.55, 9.9)
callout(s, "（補足）GPT-4 は⟪画像を見ていない⟫．画像の中身を文字にして渡し，データを書かせた\n→ アノテーションなしで大量の指示学習データ", 4.5, 13.3, 21.0, 2.6, tail=(19.2, 11.25), size=17)

s = new("8.4.5 （補足）どこを学習するか", src="BLIP-2 [Li+, ICML2023]，InstructBLIP [Dai+, NeurIPS2023]，LLaVA [Liu+, NeurIPS2023]，LaVIN [Luo+, NeurIPS2023]", notes="""
ここまでの3モデルと，次に出てくる LaVIN を「どこを学習するか」でそろえた表．
共通点：画像エンコーダはどれも凍結．画像の見方は CLIP などの事前学習で十分にできている，という前提．
違い：LLM を学習するかどうか．LLM を丸ごと学習するのは LLaVA の2段階目だけ．
LLM まで学習すると性能は出やすいが，数十億パラメータを更新するので，GPU メモリも学習時間も保存容量もかかる．しかもタスクごとに LLM の重みを丸ごと持つことになる．
そこで 8.4.6：LLM を凍結したまま，小さな部品（アダプタ）だけを学習して同じくらいの性能を出したい．それが LaVIN．
""")
F, T = C_FROZEN, C_TRAIN
table(s, [
    ["モデル", "画像エンコーダ", "橋渡し", "LLM"],
    ["BLIP-2（前回）", "凍結", "Q-Former＋全結合層", "凍結"],
    ["InstructBLIP", "凍結", "Q-Former", "凍結"],
    ["LLaVA 1段階目", "凍結", "全結合層 $\\boldsymbol{W}$", "凍結"],
    ["LLaVA 2段階目", "凍結", "全結合層 $\\boldsymbol{W}$", "全部"],
    ["LaVIN（次の節）", "凍結＋アダプタ", "アダプタ", "凍結＋アダプタ"],
], 0.92, 3.5, 32.0, [6.5, 7.5, 9.5, 8.5], row_h=1.35, size=18,
    fills={(1, 1): F, (1, 2): T, (1, 3): F, (2, 1): F, (2, 2): T, (2, 3): F, (3, 1): F, (3, 2): T, (3, 3): F,
           (4, 1): F, (4, 2): T, (4, 3): T, (5, 1): T, (5, 2): T, (5, 3): T})
box(s, "凍結", 0.92, 12.2, 2.6, 1.0, fill=C_FROZEN, size=15)
box(s, "学習", 3.8, 12.2, 2.6, 1.0, fill=C_TRAIN, size=15)
callout(s, "LLM を丸ごと学習するのは LLaVA（2段階目）だけ\n→ 重い．LLM は凍結したまま，⟪小さな部品だけ⟫学習できないか？ → 8.4.6", 9.0, 13.3, 24.0, 2.6, size=17)

s = new("8.4.5 （補足）その後の LLaVA", src="LLaVA-1.5 [369] [Liu+, CVPR2024]，MM1 [McKinzie+, ECCV2024]", notes="""
本は LLaVA-1.5 を名前だけ紹介しているので，中身を補足．
LLaVA-1.5 の主な変更（学習は8枚の A100 で約1日）：(1) 橋渡しを全結合層1つから2層の MLP に．(2) 画像エンコーダを CLIP ViT-L/14 の 336px 版に（解像度アップ）．(3) 学術的な VQA データを学習に追加し，「Answer the question using a single word or phrase.」のような短答の指示を付けた．これで短答式のベンチマークでも強くなった（さっきの答えの形式の話）．
その後の流れ：BLIP-2 型の Q-Former と LLaVA 型の MLP のどちらがいいかは色々調べられた．Apple の MM1 の調査では，橋渡しの種類よりも，画像の解像度や LLM に渡す画像トークンの数の方が性能に効く，という結論だった．
実際，2024年以降のオープンな V&L モデルの多くは「ViT＋MLP＋LLM」という LLaVA 型の構成をとっている．
（補足の内容は原論文で確認済み．MM1 の原文：the type of VL connector has little effect）
""")
bl(s, [
    "LLaVA-1.5 [Liu+, CVPR2024]（本では名前のみ）",
    ("橋渡し：全結合層1つ → 2層の MLP", 1),
    ("画像エンコーダ：CLIP ViT-L/14 を 336px に（解像度アップ）", 1),
    ("学術 VQA データ＋短答の指示（「Answer the question using a single word or phrase.」）", 1),
    "橋渡しは Q-Former と MLP のどちらがいい？",
    ("MM1 [McKinzie+, ECCV2024] の調査：橋渡しの種類より，⟪画像の解像度と画像トークン数⟫が効く", 1),
    ("その後のオープンな V&L モデルの多くは「ViT＋MLP＋LLM」の LLaVA 型", 1),
], y=3.5, h=13.5)

# =====================================================================
# B. 8.4.6 アダプタ
# =====================================================================
s = new("8.4.6 アダプタによる効率的な FT", src="教科書 p.323，p.326 脚注41．[370] LaVIN [Luo+, NeurIPS2023]", notes="""
本の説明：InstructBLIP や LLaVA は比較的低コストだが，アダプタを使った LaVIN（large vision-language instructed model）という，さらに効率的な方法がある．
アダプタ（[371]）は2層程度の小さな MLP．ファインチューニングのときに学習済みモデルの一部に差し込み，アダプタだけを最適化する．
脚注41の数字：原論文によると，学習時間は LLaVA が7時間，LaVIN が2時間．保存に必要な容量は LLaVA が 26GB，LaVIN が 20MB ほど．
（補足）保存容量が千分の一以下になるのは，LaVIN が LLM を凍結していて，学習したアダプタの分だけ保存すればいいから．元の LLM は1つを使い回して，タスクごとに小さなアダプタを差し替えられる．
（補足）下の図は，こうした「パラメータ効率の良いファインチューニング（PEFT）」の地図．今日出てくるのは，部品を足すアダプタ型と，重みの差分を低ランクで表す LoRA 型．入力側に学習可能なトークンを足すプロンプト型もある（今日は扱わない）．
""")
table(s, [
    ["", "LLaVA", "LaVIN"],
    ["学習時間", "7 時間", "2 時間"],
    ["保存に必要な容量", "26 GB", "⟪20 MB⟫"],
], 0.92, 3.5, 15.5, [5.5, 5.0, 5.0], row_h=1.3, size=18)
text(s, "（脚注41．LaVIN [Luo+, NeurIPS2023] による）", 0.92, 7.6, 15.5, 0.8, size=15, color=GRAY)
bl(s, [
    "アダプタ：2層程度の小さな MLP",
    ("差し込んだ⟪アダプタだけ⟫を学習", 1),
    ("（補足）保存はアダプタの分だけ", 1),
], x=17.0, y=3.3, w=16.0, h=5.6)
text(s, "（補足）パラメータ効率の良いファインチューニング（PEFT）の地図", 0.92, 9.4, 32, 0.9, size=19, bold=True)
box(s, "アダプタ型\n部品を差し込む\n例：Houlsby のアダプタ，RepAdapter（LaVIN）", 0.92, 10.6, 10.3, 3.6, fill=C_TRAIN, size=16)
box(s, "低ランク型\n重みの差分を低ランクで表す\n例：LoRA，QLoRA", 11.8, 10.6, 10.3, 3.6, fill=C_TRAIN, size=16)
box(s, "プロンプト型\n学習可能なトークンを入力に足す\n例：プロンプトチューニング（今日は扱わない）", 22.7, 10.6, 10.3, 3.6, fill=C_FROZEN, size=16)
text(s, "共通点：元のモデルの重みは凍結し，少しのパラメータだけを学習する", 0.92, 14.8, 32, 1.0, size=18)

s = new("8.4.6 （補足）そもそもアダプタとは", src="[371] [Houlsby+, ICML2019]，RepAdapter [372] [Luo+, arXiv2023]", notes="""
本で [371] として引かれている元祖のアダプタを補足．
元祖のアダプタは，Transformer の各層に2か所（注意のあと，FFN のあと）差し込む．中身は「次元を下げる全結合層 → 非線形の活性化関数 → 次元を戻す全結合層」＋スキップ接続．
次元を一度小さくする（ボトルネック）ので，パラメータが少なくて済む．スキップ接続があるので，アップ側をゼロ付近で初期化すれば最初はほぼ恒等写像で，元のモデルを壊さずに学習を始められる．
弱点：非線形があるので，推論のときに前後の層と1つにまとめられない．各層に部品が増えるので，推論が少し遅くなる．特にバッチサイズが小さいとき（LLM の対話のように1件ずつ出力する場合）に効いてくる．
RepAdapter（LaVIN が使うアダプタ）は，ここの非線形を取り除いて線形にした．線形なら推論のときに前後の全結合層と掛け算でまとめられる（再パラメータ化）．これが次のスライドからの話．
""")
box(s, "自己注意", 2.0, 4.0, 6.0, 1.3, fill=C_FROZEN, size=17)
box(s, "アダプタ", 2.0, 6.0, 6.0, 1.3, fill=C_TRAIN, size=17, bold=True)
box(s, "FFN", 2.0, 8.0, 6.0, 1.3, fill=C_FROZEN, size=17)
box(s, "アダプタ", 2.0, 10.0, 6.0, 1.3, fill=C_TRAIN, size=17, bold=True)
for y in (5.35, 7.35, 9.35):
    arrow(s, 5.0, y, 5.0, y + 0.6)
text(s, "元祖のアダプタ\n[Houlsby+, ICML2019]\n（Transformer の1層．加算・層正規化は省略）", 0.6, 11.6, 9.8, 2.4, size=14, color=GRAY, align=PP_ALIGN.CENTER)
box(s, "次元を下げる全結合層（d → r）", 12.0, 4.0, 10.0, 1.3, fill=C_TRAIN, size=16)
box(s, "非線形の活性化関数", 12.0, 6.0, 10.0, 1.3, fill=C_TRAIN, size=16)
box(s, "次元を戻す全結合層（r → d）", 12.0, 8.0, 10.0, 1.3, fill=C_TRAIN, size=16)
box(s, "＋（スキップ接続）", 12.0, 10.0, 10.0, 1.3, fill=None, size=16)
for y in (5.35, 7.35, 9.35):
    arrow(s, 17.0, y, 17.0, y + 0.6)
arrow(s, 8.05, 6.65, 11.9, 6.65, color=GRAY, width=1.5)
text(s, "中身", 9.0, 5.7, 2.5, 0.8, size=14, color=GRAY)
callout(s, "非線形があるので推論時に\n前後の層と⟪まとめられない⟫\n→ 層が増えた分，遅くなる", 22.6, 4.4, 10.4, 3.6, tail=(22.0, 6.65), size=16)
callout(s, "RepAdapter [Luo+, arXiv2023]：非線形を外して線形に\n→ 推論時は隣の全結合層に⟪統合⟫できる（再パラメータ化）", 14.5, 12.6, 18.5, 3.2, tail=(19.0, 11.35), size=16)

s = new("8.4.6 LaVIN：RepAdapter", src="教科書 pp.323–324 式(8.21)，図8.21(b)，脚注39．[372] [Luo+, arXiv2023]", notes="""
本の説明：LaVIN は RepAdapter というアダプタを使う．式(8.21) のとおり，2層の全結合層とスキップ接続でできている．
記号：X は入力系列（d 次元のベクトルが N 個）．W_d は d 次元を r 次元に下げる全結合層，W_u は r 次元を d 次元に戻す全結合層．b_d，b_u はバイアス．
中間の次元 r は入力の次元 d より小さくする（例：d=512，r=8）ので，図8.21(b) のようなボトルネック構造になる．
（補足）パラメータ数の感覚：d=512，r=8 なら，W_d と W_u で 2×512×8 = 8,192 個（＋バイアス 520 個）．普通の d×d の全結合層（262,144 個）の約3%．
（補足）元祖のアダプタと違って，W_d と W_u の間に活性化関数がない．だから式全体が X の1次式（線形）になっている．これが後の再パラメータ化の前提．
図8.21(b) は，この RepAdapter を2つ（f1，f2）並べて，ルータで混ぜる形．これは次のスライド．
""")
eq(d, s, r"f(\boldsymbol{X}) = \boldsymbol{X} + \boldsymbol{W}_u(\boldsymbol{W}_d\boldsymbol{X} + \boldsymbol{b}_d) + \boldsymbol{b}_u", 0.92, 3.7, 20.0, size=30)
bl(s, [
    "$\\boldsymbol{X} \\in \\mathbb{R}^{d\\times N}$：入力系列",
    "$\\boldsymbol{W}_d \\in \\mathbb{R}^{r\\times d}$：次元を下げる",
    "$\\boldsymbol{W}_u \\in \\mathbb{R}^{d\\times r}$：次元を戻す",
    "$r < d$ → ⟪ボトルネック⟫",
    ("例：$d = 512$，$r = 8$（脚注39）", 1),
], y=6.2, w=20.5, h=6.6)
picture(s, f"{FIG}/book/fig8_21b.png", 22.0, 3.4, w=11.0)
callout(s, "（補足）パラメータ数：$2\\times 512\\times 8 \\approx$ 8千個\n（$d\\times d$ の全結合層の約3%）", 0.92, 12.9, 10.3, 3.0, size=16)
callout(s, "（補足）間に活性化関数が⟪ない⟫\n→ $\\boldsymbol{X}$ の1次式（線形）", 11.5, 12.9, 9.8, 3.0, size=16)

s = new("8.4.6 LaVIN：ルータ付き RepAdapter", src="教科書 pp.324–325 式(8.22)(8.23)", notes="""
本の説明：LaVIN は「画像と言語の2入力」と「言語だけの1入力」の両方を扱えるように，RepAdapter にルータ機能を付ける．
式(8.22)：f1 と f2 は式(8.21) の RepAdapter を2つ用意したもの．ただし図8.21(b) を見ると，次元を下げる W_d は2つで共通で，別々なのは戻す側の W_u1，W_u2 だけ．s はスカラ（どれくらいアダプタの出力を足すかの強さ）．m は入力のモダリティ（2入力か1入力か）を表す潜在ベクトル．
m の作り方：入力モダリティを表すワンホットベクトル y（2次元）に全結合層 W_o をかけて m = W_o y．
式(8.23)：ルータは，m から2つの重み ŵ1，ŵ2 を softmax で作り，f1 と f2 の出力を重み付きで足す．τ は温度パラメータで，小さいほど片方に寄る（ほぼ切り替えになる）．
（補足）注意：式(8.21) どおり f1，f2 の中にもスキップ接続の X が入っていると読むと，softmax で ŵ1 + ŵ2 = 1 なのでルータの中では X は1回分（ŵ1 X + ŵ2 X = X）にまとまる．ただし式(8.22) の外側でもう1回 X を足すので，全体では X の係数が (1 + s) になる．原論文（LaVIN）も f_a1，f_a2 を「RepAdapter」とだけ書き，RepAdapter 論文の定義はスキップ接続込みなので，同じ読み方になる（原論文の式から来ている）．公開実装では X は1回しか足していないので，スライドの計算例は実装に合わせている．本の式は「f_i の X 以外の部分をルータで混ぜる」と読むのが実態に近い．
（補足）直感的には「画像付きの入力用のアダプタ」と「文だけの入力用のアダプタ」を用意して，入力の種類に応じて混ぜ方を変える仕組み．画像付きの指示と文だけの指示で必要な調整は違うだろう，という発想．
（補足）大事な点：ルータの重み ŵ は m だけで決まり，入力 X の中身には依存しない．だから推論のとき，入力の種類が決まれば ŵ は定数になる（LaVIN の公開実装でも，LLM 側のルータの入力は先頭のモダリティトークンで，これは自分自身にしか注意を向けないので定数になる．画像エンコーダ側は確認できていない）．定数を掛けて足すだけなので f_r 全体も X の1次式のまま．これが次の再パラメータ化に効いてくる．
""")
eq(d, s, r"f_r(\boldsymbol{X}) = \boldsymbol{X} + s\cdot \mathrm{router}\left(f_1(\boldsymbol{X}), f_2(\boldsymbol{X}), \boldsymbol{m}\right)", 0.92, 3.6, 21.0, size=26)
eq(d, s, r"\mathrm{router}(f_1, f_2, \boldsymbol{m}) = \hat{w}_1 f_1(\boldsymbol{X}) + \hat{w}_2 f_2(\boldsymbol{X}),\quad \hat{\boldsymbol{w}} = \mathrm{softmax}\left(\frac{\boldsymbol{W}_m\boldsymbol{m} + \boldsymbol{b}_m}{\tau}\right)", 0.92, 5.6, 21.0, size=24)
bl(s, [
    "$f_1$，$f_2$：RepAdapter を2つ",
    ("図では$\\boldsymbol{W}_d$ は共通，$\\boldsymbol{W}_u$ だけ別", 1),
    "$\\boldsymbol{m}$：入力が画像＋文か文だけか",
    "$\\hat{\\boldsymbol{w}}$：$f_1$ と $f_2$ の混ぜ方（$\\tau$ は温度）",
], y=7.8, w=21.5, h=5.8)
picture(s, f"{FIG}/book/fig8_21b.png", 23.3, 3.4, w=9.0)
callout(s, "（補足）$\\hat{\\boldsymbol{w}}$ は ⟪$\\boldsymbol{m}$ だけ⟫で決まり，入力 $\\boldsymbol{X}$ の中身に依存しない\n→ 推論時，入力の種類が決まれば ⟪定数⟫\n→ $f_r$ も $\\boldsymbol{X}$ の1次式のまま（次の再パラメータ化の前提）", 0.92, 14.2, 32.0, 2.8, size=16)

def H(s, t, y, w=32.0):
    """■ の見出し行（28pt）。"""
    return text(s, "■ " + t, 0.92, y, w, 1.2, size=28)


def B(s, t, y, w=31.0, x=1.8):
    """• の説明行（24pt）。"""
    return text(s, "• " + t, x, y, w, 1.0, size=24)


T = "8.4.6 （補足）ルータの計算"
s = new(T + "（1）設定", notes="""
18枚目のルータ付き RepAdapter が実際にどんな計算をしているかを，小さな数字で1トークン分だけ追う．全部で6枚．
実際のモデルでは d は数千次元だが，ここでは d = 2，r = 1 に縮める．入力 X は1トークン分のベクトル [2, 1]．
右側は学習で決まる値の例．W_d は2次元を1次元に下げる層で，f1 と f2 で共通（図8.21(b) のとおり）．戻す層 W_u1，W_u2 は別々．
バイアスはすべて 0，足す強さ s = 1，温度 τ = 1 とする．
X は1回だけ足す（公開実装と同じ読み方）．
""")
H(s, "小さな数で1トークン分を計算する", 3.2)
B(s, "実際は $d$ が数千．ここでは縮める", 4.5, w=15.5)
eq(d, s, r"d = 2,\quad r = 1", 1.8, 5.8, 14.0, size=28, align="left")
eq(d, s, r"\boldsymbol{X} = \begin{bmatrix} 2 \\ 1 \end{bmatrix}", 1.8, 7.6, 14.0, size=28, align="left")
B(s, "$\\boldsymbol{X}$ は1回だけ足す（実装どおり）", 10.6, w=15.5)
text(s, "学習で決まる値の例", 17.5, 4.4, 15.0, 1.0, size=24, bold=True)
eq(d, s, r"\boldsymbol{W}_d = \begin{bmatrix} 1 & 1 \end{bmatrix}", 17.5, 5.6, 15.0, size=26, align="left")
text(s, "下げる層．$f_1$ と $f_2$ で⟪共通⟫", 17.5, 7.0, 15.0, 0.9, size=20, color=GRAY)
eq(d, s, r"\boldsymbol{W}_{u1} = \begin{bmatrix} 1 \\ 0 \end{bmatrix},\quad \boldsymbol{W}_{u2} = \begin{bmatrix} 0 \\ 2 \end{bmatrix}", 17.5, 8.0, 15.5, size=26, align="left")
text(s, "戻す層（図8.21(b) の表記）．別々", 17.5, 10.4, 15.5, 0.9, size=20, color=GRAY)
eq(d, s, r"\boldsymbol{b}_d = \boldsymbol{b}_u = \boldsymbol{0},\quad s = 1,\quad \tau = 1", 17.5, 11.5, 15.5, size=26, align="left")

s = new(T + "（2）アダプタ", notes="""
ステップ1：2つのアダプタ f1，f2 の出力を計算する．
まず次元を下げる．W_d は共通なので1回だけ計算すればよい．W_d X = 1×2 + 1×1 = 3．2次元の入力が1次元（r = 1）の値 3 になった．
次に次元を戻す．戻す層は別々なので，f1 は W_u1 に 3 を掛けて [3, 0]，f2 は W_u2 に 3 を掛けて [0, 6]．
ここではまだルータは出てこない．2つのアダプタがそれぞれ別の調整案を出している，というイメージ．
""")
H(s, "ステップ1：次元を下げる（$\\boldsymbol{W}_d$ は共通なので1回）", 3.2)
eq(d, s, r"\boldsymbol{W}_d\boldsymbol{X} = \begin{bmatrix} 1 & 1 \end{bmatrix}\begin{bmatrix} 2 \\ 1 \end{bmatrix} = 1 \cdot 2 + 1 \cdot 1 = 3", 1.8, 4.6, 30.0, size=28, align="left")
B(s, "2次元の入力が，1次元（$r = 1$）の値 3 になる", 7.0)
H(s, "ステップ1：次元を戻す（$\\boldsymbol{W}_{u1}$，$\\boldsymbol{W}_{u2}$ は別々）", 8.6)
eq(d, s, r"f_1(\boldsymbol{X}) = \boldsymbol{W}_{u1} \cdot 3 = \begin{bmatrix} 1 \\ 0 \end{bmatrix} \cdot 3 = \begin{bmatrix} 3 \\ 0 \end{bmatrix}", 1.8, 10.0, 30.0, size=28, align="left")
eq(d, s, r"f_2(\boldsymbol{X}) = \boldsymbol{W}_{u2} \cdot 3 = \begin{bmatrix} 0 \\ 2 \end{bmatrix} \cdot 3 = \begin{bmatrix} 0 \\ 6 \end{bmatrix}", 1.8, 12.6, 30.0, size=28, align="left")
B(s, "2つのアダプタが，それぞれ別の「調整案」を出す", 15.4)

s = new(T + "（3）ルータ", notes="""
ステップ2：ルータで，f1 と f2 をどれくらいずつ混ぜるか（ŵ）を決める．
入力の種類をワンホットで表す．画像＋文なら y = [1, 0]，文だけなら y = [0, 1]．
本の記号では，まず m = W_o y を作り，式(8.23) の W_m m + b_m で2つの点数（ロジット）を作る．y はワンホットなので，この点数は入力の種類ごとに学習された2つの数を取り出しているだけ．学習の結果，画像＋文なら [2, 0]，文だけなら [0, 2] になったとする．
softmax で割合にする．e^2 ≈ 7.39，e^0 = 1 なので，画像＋文なら [7.39/8.39, 1/8.39] ≈ [0.88, 0.12]．主に f1 を使う．文だけなら逆で [0.12, 0.88]．主に f2 を使う．
温度 τ を 0.5 にすると点数が2倍の [4, 0] になり，softmax は [0.98, 0.02]．ほぼ f1 だけの「切り替え」になる．τ が小さいほど片方に寄る．
大事なのは，ここで X を一度も使っていないこと．ŵ を決めるのは入力の種類 y だけ．
""")
H(s, "ステップ2：入力の種類をワンホット $\\boldsymbol{y}$ で表し，$\\boldsymbol{m} = \\boldsymbol{W}_o\\boldsymbol{y}$ に", 3.2)
eq(d, s, r"\boldsymbol{y}_{\text{画像＋文}} = \begin{bmatrix} 1 \\ 0 \end{bmatrix},\quad \boldsymbol{y}_{\text{文だけ}} = \begin{bmatrix} 0 \\ 1 \end{bmatrix}", 1.8, 4.5, 30.0, size=26, align="left",
   fallback=r"\boldsymbol{y}_{\mathrm{img+txt}} = \left[\genfrac{}{}{0}{0}{1}{0}\right],\quad \boldsymbol{y}_{\mathrm{txt}} = \left[\genfrac{}{}{0}{0}{0}{1}\right]")
H(s, "ステップ2：式(8.23) で混ぜる割合 $\\hat{\\boldsymbol{w}}$ を計算（画像＋文）", 7.0)
B(s, "$\\boldsymbol{W}_m\\boldsymbol{m} + \\boldsymbol{b}_m$ が $[2, 0]^\\top$ になったとする（文だけなら $[0, 2]^\\top$）", 8.3)
eq(d, s, r"\hat{\boldsymbol{w}} = \mathrm{softmax}\left(\frac{\boldsymbol{W}_m\boldsymbol{m} + \boldsymbol{b}_m}{\tau}\right) = \mathrm{softmax}\left(\begin{bmatrix} 2 \\ 0 \end{bmatrix}\right)", 1.8, 9.5, 31.0, size=26, align="left")
eq(d, s, r"= \begin{bmatrix} e^{2}/(e^{2}+e^{0}) \\ e^{0}/(e^{2}+e^{0}) \end{bmatrix} \approx \begin{bmatrix} 7.39/8.39 \\ 1/8.39 \end{bmatrix} \approx \begin{bmatrix} 0.88 \\ 0.12 \end{bmatrix}", 3.0, 11.6, 30.0, size=26, align="left")
B(s, "画像＋文 → 主に $f_1$，文だけ → 主に $f_2$（$\\hat{\\boldsymbol{w}} \\approx [0.12, 0.88]^\\top$）", 14.1)
B(s, "ここで⟪$\\boldsymbol{X}$ は使っていない⟫（$\\hat{\\boldsymbol{w}}$ は入力の種類だけで決まる）", 15.3)

s = new(T + "（4）混ぜて足す", notes="""
ステップ3：ルータの割合 ŵ で f1 と f2 を混ぜ，元の入力 X に足す（s = 1）．
画像＋文の場合：0.88×[3, 0] + 0.12×[0, 6] = [2.64, 0] + [0, 0.72] = [2.64, 0.72]．これを X = [2, 1] に足して [4.64, 1.72]．
文だけの場合：0.12×[3, 0] + 0.88×[0, 6] = [0.36, 5.28]．X に足して [2.36, 6.28]．
同じ X でも，入力の種類によってかかる調整が違う．画像＋文では1番目の成分が，文だけでは2番目の成分が大きく動いている．
""")
H(s, "ステップ3：画像＋文（$\\hat{\\boldsymbol{w}} = [0.88, 0.12]^\\top$）", 3.2)
eq(d, s, r"f_r(\boldsymbol{X}) = \boldsymbol{X} + s(\hat{w}_1 f_1(\boldsymbol{X}) + \hat{w}_2 f_2(\boldsymbol{X})) = \begin{bmatrix} 2 \\ 1 \end{bmatrix} + 0.88\begin{bmatrix} 3 \\ 0 \end{bmatrix} + 0.12\begin{bmatrix} 0 \\ 6 \end{bmatrix} = \begin{bmatrix} 2 \\ 1 \end{bmatrix} + \begin{bmatrix} 2.64 \\ 0.72 \end{bmatrix} = \boxed{\begin{bmatrix} 4.64 \\ 1.72 \end{bmatrix}}", 1.0, 4.5, 32.0, size=24, align="left")
H(s, "ステップ3：文だけ（$\\hat{\\boldsymbol{w}} = [0.12, 0.88]^\\top$）", 7.8)
eq(d, s, r"f_r(\boldsymbol{X}) = \begin{bmatrix} 2 \\ 1 \end{bmatrix} + 0.12\begin{bmatrix} 3 \\ 0 \end{bmatrix} + 0.88\begin{bmatrix} 0 \\ 6 \end{bmatrix} = \begin{bmatrix} 2 \\ 1 \end{bmatrix} + \begin{bmatrix} 0.36 \\ 5.28 \end{bmatrix} = \begin{bmatrix} 2.36 \\ 6.28 \end{bmatrix}", 1.0, 9.1, 32.0, size=24, align="left")
B(s, "同じ $\\boldsymbol{X}$ でも，入力の種類で⟪違う調整⟫がかかる", 12.6)
B(s, "画像＋文では1番目の成分，文だけでは2番目の成分が大きく動く", 13.8)

s = new(T + "（5）s と τ", notes="""
式(8.22)(8.23) に出てくる s と τ は，学習で決まる値ではなく，あらかじめ人が決めておく定数（ハイパーパラメータ）．本には値の決め方は書かれていない．ここまでの例ではどちらも 1 にしていた．
s はアダプタの効きの強さ．混ぜた結果に s を掛けてから X に足す．画像＋文の例で，s = 1 なら [2, 1] + [2.64, 0.72] = [4.64, 1.72]．s = 0.5 なら効きが半分で [2, 1] + 0.5×[2.64, 0.72] = [3.32, 1.36]．s = 0 ならアダプタが効かず，元のモデルの [2, 1] のまま．
τ は温度．softmax にかける前に点数 W_m m + b_m を τ で割る．画像＋文の点数 [2, 0] で比べると，τ = 2 なら [1, 0] になり ŵ ≈ [0.73, 0.27]（e/(e+1)）で両方をそこそこ混ぜる．τ = 1 なら割らないのと同じで [0.88, 0.12]．τ = 0.5 なら [4, 0] になり ŵ ≈ [0.98, 0.02]（e^4 ≈ 54.6，54.6/55.6）で，ほぼ f1 だけの切り替えになる．
まとめると，s は「どれくらい強く調整するか」，τ は「2つのアダプタをどれくらいはっきり切り替えるか」のつまみ．
（補足）実際の値（原論文）：LaVIN の論文では温度 τ は LaVIN-7B で 10，13B で 5．例の 1 よりかなり大きく，ルータは「はっきり切り替える」より「なめらかに混ぜる」設定になっている．s の値は LaVIN の論文には書かれていない（RepAdapter の論文では s を 0.1，0.5，1，5，10 から探索して決めている）．
（補足）記号の対応：論文では本の W_o にあたるものを「モダリティ埋め込み E_m」と呼び，混ぜる割合を ŵ_0，ŵ_1 と0から番号付けしている．2つのアダプタの次元を下げる層（W_d）を共有することも論文に明記されている．
""")
H(s, "$s$ と $\\tau$ は学習しない定数（ここまでの例ではどちらも 1）", 3.2)
eq(d, s, r"f_r(\boldsymbol{X}) = \boldsymbol{X} + s\,(\hat{w}_1 f_1(\boldsymbol{X}) + \hat{w}_2 f_2(\boldsymbol{X})),\qquad \hat{\boldsymbol{w}} = \mathrm{softmax}\left(\frac{\boldsymbol{W}_m\boldsymbol{m} + \boldsymbol{b}_m}{\tau}\right)", 1.0, 4.5, 32.0, size=24, align="left")
text(s, "■ $s$：アダプタの効きの強さ", 0.92, 7.0, 15.5, 1.1, size=24)
table(s, [
    ["$s$", "出力（画像＋文）"],
    ["1", "$[2, 1] + [2.64, 0.72] = [4.64, 1.72]$"],
    ["0.5", "$[2, 1] + 0.5\\,[2.64, 0.72] = [3.32, 1.36]$"],
    ["0", "$[2, 1]$（元のモデルのまま）"],
], 0.92, 8.3, 15.5, [2.0, 13.5], row_h=1.1, size=18)
text(s, "■ $\\tau$：切り替えのはっきりさ", 17.2, 7.0, 15.8, 1.1, size=24)
table(s, [
    ["$\\tau$", "点数 ÷ $\\tau$", "$\\hat{\\boldsymbol{w}}$", "意味"],
    ["2", "$[1, 0]$", "$[0.73, 0.27]$", "両方を混ぜる"],
    ["1", "$[2, 0]$", "$[0.88, 0.12]$", "普通の softmax"],
    ["0.5", "$[4, 0]$", "$[0.98, 0.02]$", "ほぼ $f_1$ だけ"],
], 17.2, 8.3, 15.8, [2.0, 3.6, 4.6, 5.6], row_h=1.1, size=18)
B(s, "$s$：0 なら元のモデルのまま，大きいほど強く調整", 13.4)
B(s, "$\\tau$：小さいほど片方に寄る（切り替え），大きいほど均等に混ぜる", 14.6)

s = new(T + "（6）割合は入力に依らない", notes="""
ŵ が X に依存しないことを確かめる．
X を [0, 5] に変えると，W_d X = 5 なので f1 = [5, 0]，f2 = [0, 10] とアダプタの出力は変わる．
しかし ŵ は画像＋文なら [0.88, 0.12] のまま．ŵ を決めるのは入力の種類 y だけで，X を使っていないから．
だから推論のときは，入力の種類が決まれば ŵ をただの定数として扱える．これが次のスライドで1つの行列にまとめられる理由．
""")
H(s, "$\\boldsymbol{X}$ を $[0, 5]^\\top$ に変えると", 3.2)
eq(d, s, r"\boldsymbol{W}_d\boldsymbol{X} = 1 \cdot 0 + 1 \cdot 5 = 5", 1.8, 4.6, 30.0, size=28, align="left")
eq(d, s, r"f_1(\boldsymbol{X}) = \begin{bmatrix} 1 \\ 0 \end{bmatrix} \cdot 5 = \begin{bmatrix} 5 \\ 0 \end{bmatrix},\quad f_2(\boldsymbol{X}) = \begin{bmatrix} 0 \\ 2 \end{bmatrix} \cdot 5 = \begin{bmatrix} 0 \\ 10 \end{bmatrix}", 1.8, 6.4, 30.0, size=28, align="left")
B(s, "アダプタの出力は変わる", 9.2)
H(s, "でもルータの割合は変わらない（画像＋文）", 10.6)
eq(d, s, r"\hat{\boldsymbol{w}} = \mathrm{softmax}\left(\frac{\boldsymbol{W}_m\boldsymbol{m} + \boldsymbol{b}_m}{\tau}\right) = \mathrm{softmax}\left(\begin{bmatrix} 2 \\ 0 \end{bmatrix}\right) \approx \begin{bmatrix} 0.88 \\ 0.12 \end{bmatrix}", 1.8, 12.0, 30.0, size=28, align="left")
B(s, "$\\hat{\\boldsymbol{w}}$ を決めるのは入力の種類 $\\boldsymbol{y}$ だけ → 推論時は⟪定数⟫", 14.9)

s = new(T + "（7）1つの行列に", notes="""
推論時は ŵ が定数なので，計算全体を1つの行列にまとめられる．
f_r(X) = X + s(ŵ1 W_u1 + ŵ2 W_u2) W_d X なので，X でくくると (I + s(ŵ1 W_u1 + ŵ2 W_u2) W_d) X．
中身を計算する：0.88 W_u1 + 0.12 W_u2 = [0.88, 0] + [0, 0.24] = [0.88, 0.24]．これに W_d = [1, 1] を掛けると [[0.88, 0.88], [0.24, 0.24]]．単位行列を足して [[1.88, 0.88], [0.24, 1.24]]．
確かめ：X = [2, 1] なら [1.88×2 + 0.88×1, 0.24×2 + 1.24×1] = [4.64, 1.72] で，（4）の結果と一致する．
入力の種類ごとにこの行列を1つずつ（計2組）用意しておけばよい．これが少し後の「数式理解：再パラメータ化（1）」の中身．
""")
H(s, "$\\hat{\\boldsymbol{w}}$ が定数なら，$\\boldsymbol{X}$ でくくれる", 3.2)
eq(d, s, r"f_r(\boldsymbol{X}) = \left(\boldsymbol{I} + s(\hat{w}_1\boldsymbol{W}_{u1} + \hat{w}_2\boldsymbol{W}_{u2})\boldsymbol{W}_d\right)\boldsymbol{X}", 1.8, 4.5, 30.0, size=28, align="left")
eq(d, s, r"= \left(\begin{bmatrix} 1 & 0 \\ 0 & 1 \end{bmatrix} + \begin{bmatrix} 0.88 \\ 0.24 \end{bmatrix}\begin{bmatrix} 1 & 1 \end{bmatrix}\right)\boldsymbol{X} = \boxed{\begin{bmatrix} 1.88 & 0.88 \\ 0.24 & 1.24 \end{bmatrix}}\,\boldsymbol{X}", 3.0, 6.3, 29.0, size=28, align="left")
H(s, "確かめ（$\\boldsymbol{X} = [2, 1]^\\top$）", 9.6)
eq(d, s, r"\begin{bmatrix} 1.88 & 0.88 \\ 0.24 & 1.24 \end{bmatrix}\begin{bmatrix} 2 \\ 1 \end{bmatrix} = \begin{bmatrix} 1.88 \cdot 2 + 0.88 \cdot 1 \\ 0.24 \cdot 2 + 1.24 \cdot 1 \end{bmatrix} = \begin{bmatrix} 4.64 \\ 1.72 \end{bmatrix}", 1.8, 10.9, 30.0, size=28, align="left")
B(s, "（4）の結果と一致", 13.8)
B(s, "入力の種類ごとに1つずつ（計2組）用意 → 再パラメータ化の中身", 15.0)

s = new("8.4.6 LaVIN：モデル構造", src="教科書 p.324 図8.21(a)，p.325 式(8.24)", notes="""
本の説明：LaVIN の全体像は図8.21(a)．
画像エンコーダ（ViT）と LLM の中の，各自己注意機構の前に，ルータ機能付きの RepAdapter を差し込む．画像エンコーダのあとには，後で出てくる普通のアダプタ（f_s）を入れる．
式(8.24)：l 層目では，前の層の出力 X_{l-1} を層正規化（LN）し，ルータ付き RepAdapter f_r を通してから自己注意（SA）に入れ，スキップ接続で X_{l-1} を足す．
図の雪の結晶のマークは凍結の意味．ViT の SA と FFN，LLM の SA と FFN はすべて凍結で，学習するのはアダプタだけ．
（補足）LaVIN の LLM は LLaMA．
（補足）LLaVA と比べると，橋渡し（画像エンコーダのあとのアダプタ）は LLaVA の W と同じ役割．違いは，ViT と LLM の中身も「アダプタ経由で少しだけ」調整できる点．LLM 本体を学習しない代わりに，各層にアダプタを差して調整している．
""")
picture(s, f"{FIG}/book/fig8_21a.png", 0.92, 3.3, w=18.5)
eq(d, s, r"\boldsymbol{X}'_l = \mathrm{SA}\left(f_r(\mathrm{LN}(\boldsymbol{X}_{l-1}))\right) + \boldsymbol{X}_{l-1}", 20.0, 3.8, 13.0, size=24)
bl(s, [
    "各自己注意の前にRepAdapter",
    "画像エンコーダの後にアダプタ $f_s$",
    "SA・FFN は凍結，学習は⟪アダプタだけ⟫",
], x=19.8, y=5.8, w=13.4, h=9.0)
callout(s, "（補足）画像エンコーダ後のアダプタは，LLaVA の $\\boldsymbol{W}$ と同じ橋渡しの役割", 0.92, 15.0, 18.5, 1.6, size=16)

s = new("8.4.6 数式理解：再パラメータ化（1）", src="教科書 p.325 式(8.25)", notes="""
本の説明：推論のときは，アダプタ f の中の全結合層と，自己注意の中のクエリ・キー・バリューを計算する全結合層を，再パラメータ化で1つの全結合層に統合できる．
まず f の中の全結合層を式(8.25) のように書き直す．1行目は式(8.21) そのもの．2行目で括弧を展開し，スキップ接続の X を単位行列 I を使って書く．3行目で X の係数をまとめると (W_u W_d + I)．4行目でそれを W，定数の部分（W_u b_d + b_u）を b と置く．
（補足）結局「スキップ接続＋2つの全結合層」が，ただの1つの全結合層 W X + b になった．活性化関数がないから展開して括れる．元祖のアダプタのように間に ReLU などがあると，この変形はできない．
（補足）W は d×d の行列になる．学習中は W_d，W_u（小さい）を学習し，推論のときだけ W にまとめる．
（補足）本の式(8.25)の2行目の「X I」は，I を N×N の単位行列と読めば式としては成り立つ．ただし3行目で I を d×d として左から括っているので，「I X」と書くのが一貫している．誤植というより表記の不整合．
（補足）ルータ付きの f_r も，推論時は ŵ が定数なので，同じように1つの全結合層にまとまる．
""")
bl(s, ["アダプタを1つの全結合層に（式(8.25)）"], y=3.2, w=22.0, h=1.5)
eq(d, s, r"f(\boldsymbol{X}) = \boldsymbol{X} + \boldsymbol{W}_u(\boldsymbol{W}_d\boldsymbol{X} + \boldsymbol{b}_d) + \boldsymbol{b}_u", 1.5, 4.8, 21.0, size=30, align="left")
text(s, "• 括弧を展開し，$\\boldsymbol{X}$ の係数をまとめると", 1.5, 6.7, 21.0, 1.0, size=24)
eq(d, s, r"= \boxed{(\boldsymbol{W}_u\boldsymbol{W}_d + \boldsymbol{I})}\,\boldsymbol{X} + \boxed{\boldsymbol{W}_u\boldsymbol{b}_d + \boldsymbol{b}_u}", 1.5, 7.9, 21.0, size=30, align="left")
text(s, "• 赤枠をそれぞれ $\\boldsymbol{W}$，$\\boldsymbol{b}$ と置くと $f(\\boldsymbol{X}) = \\boldsymbol{W}\\boldsymbol{X} + \\boldsymbol{b}$", 1.5, 9.9, 21.5, 1.0, size=24)
text(s, "• 活性化関数がないから括れる\n　→ スキップ接続も $\\boldsymbol{I}$ として中に入り，⟪全結合層1つ⟫", 1.5, 11.1, 21.5, 2.0, size=24)
picture(s, f"{FIG}/made/loc_repadapter.png", 23.2, 3.3, w=9.8)
text(s, "モデル内の位置（図8.21(a) の赤枠）", 23.2, 8.9, 9.8, 0.8, size=14, color=GRAY, align=PP_ALIGN.CENTER)
picture(s, f"{FIG}/book/fig8_21b.png", 25.0, 9.9, w=6.2)
text(s, "（補足）本の2行目の「$\\boldsymbol{X}\\boldsymbol{I}$」は，次の行で $\\boldsymbol{I}$ を左から括るなら「$\\boldsymbol{I}\\boldsymbol{X}$」と書くのが一貫（表記の不整合）", 1.5, 13.3, 23.0, 2.0, size=18, color=GRAY)
text(s, "（補足）ルータ付きの $f_r$ も，推論時は $\\hat{\\boldsymbol{w}}$ が定数なので同じく1つにまとまる", 1.5, 15.4, 23.0, 2.0, size=18, color=GRAY)

s = new("8.4.6 数式理解：再パラメータ化（2）", src="教科書 p.325 式(8.26)．4.4.2 の再パラメータ化と同じ発想", notes="""
本の説明：(1) で作った全結合層 W，b は，さらに自己注意 SA の中でクエリ・キー・バリューを計算する全結合層 W_sa，b_sa と統合できる（式(8.26)）．
（補足）ここでの SA(f(X)) は，自己注意全体ではなく「Q，K，V を作る全結合層の部分」のこと．softmax を含む注意の計算はその後に行うので統合の対象外．Q，K，V それぞれの全結合層について同じことをする．
変形：W_sa (W X + b) + b_sa = W_sa W X + W_sa b + b_sa = W_rep X + b_rep．全結合層を2回続けて掛けるのは，行列を先に掛け合わせた1回と同じ．
結果：推論時は，アダプタを差す前とほぼ同じ形の全結合層になる．行列の値が変わるだけなので，推論の計算量・速度は元のモデルとほぼ同じ．
（補足）「ほぼ」の理由：(1) ŵ は入力の種類（画像付き／文だけ）で違うので，まとめた重みは2組必要．(2) LLaMA の Q・K・V の全結合層にはもともとバイアスがないので，b_rep の足し算が1つ増える．どちらも計算量としてはごくわずか．
（補足）4.4.2 で出てきた「再パラメータ化による高速化」と同じ発想．あのときは，学習中は分岐（スキップ接続や BN）のある構造で学習し，推論時は畳み込み1つにまとめた．今回は，学習中はアダプタ付きで学習し，推論時は Q，K，V の全結合層にまとめる．
式(8.24) の並びにも注意：LN → f_r → Q,K,V の全結合層．LN 自体は統合されずに残るが，f_r と Q・K・V の全結合層の間に非線形がないので，この2つはまとめられる．また f_r の出力は Q・K・V にしか入らず，スキップ接続で足すのは元の X_{l-1} なので，まとめても結果は変わらない．
""")
bl(s, ["自己注意の Q・K・V の全結合層ともまとめる（式(8.26)）"], y=3.2, w=32.0, h=1.5)
eq(d, s, r"\mathrm{SA}(f(\boldsymbol{X})) = \boldsymbol{W}_{\mathrm{sa}}(\boldsymbol{W}\boldsymbol{X} + \boldsymbol{b}) + \boldsymbol{b}_{\mathrm{sa}}", 1.5, 4.8, 30.0, size=30, align="left")
text(s, "• $\\mathrm{SA}(\\cdot)$ はここでは Q・K・V を作る全結合層の部分（softmax はこの後）", 1.5, 6.7, 31.0, 1.0, size=24)
eq(d, s, r"= \boxed{\boldsymbol{W}_{\mathrm{sa}}\boldsymbol{W}}\,\boldsymbol{X} + \boxed{\boldsymbol{W}_{\mathrm{sa}}\boldsymbol{b} + \boldsymbol{b}_{\mathrm{sa}}} = \boldsymbol{W}_{\mathrm{rep}}\boldsymbol{X} + \boldsymbol{b}_{\mathrm{rep}}", 1.5, 7.9, 30.0, size=30, align="left")
text(s, "• 赤枠を $\\boldsymbol{W}_{\\mathrm{rep}}$，$\\boldsymbol{b}_{\\mathrm{rep}}$ と置くと，推論時は⟪全結合層1つ⟫", 1.5, 9.9, 31.0, 1.0, size=24)
box(s, "学習時", 1.5, 11.4, 4.0, 1.2, fill=None, size=17, bold=True)
box(s, "LN", 6.0, 11.4, 2.4, 1.2, fill=C_FROZEN, size=16)
box(s, "$f_r$（アダプタ）", 9.0, 11.4, 5.0, 1.2, fill=C_TRAIN, size=16)
box(s, "Q・K・V の全結合層", 14.6, 11.4, 6.4, 1.2, fill=C_FROZEN, size=16)
box(s, "注意の計算", 21.6, 11.4, 4.6, 1.2, fill=C_FROZEN, size=16)
box(s, "推論時", 1.5, 13.3, 4.0, 1.2, fill=None, size=17, bold=True)
box(s, "LN", 6.0, 13.3, 2.4, 1.2, fill=C_FROZEN, size=16)
box(s, "$\\boldsymbol{W}_{\\mathrm{rep}}$（まとめた全結合層）", 9.0, 13.3, 12.0, 1.2, fill=C_TRAIN, size=16)
box(s, "注意の計算", 21.6, 13.3, 4.6, 1.2, fill=C_FROZEN, size=16)
for x1, x2 in [(8.45, 8.95), (14.05, 14.55), (21.05, 21.55)]:
    arrow(s, x1, 12.0, x2, 12.0, width=1.5)
for x1, x2 in [(8.45, 8.95), (21.05, 21.55)]:
    arrow(s, x1, 13.9, x2, 13.9, width=1.5)
picture(s, f"{FIG}/made/loc_repadapter_sa.png", 26.5, 10.7, w=6.6)
text(s, "赤枠：モデル内の位置", 26.0, 14.5, 7.6, 0.8, size=14, color=GRAY, align=PP_ALIGN.CENTER)
text(s, "→ 推論時は元のモデルとほぼ同じ形．追加コストはほぼゼロ（4.4.2 の再パラメータ化と同じ発想）", 1.5, 15.6, 31.0, 1.0, size=18, color=GRAY)

s = new("8.4.6 LaVIN：画像側のアダプタ", src="教科書 p.325 式(8.27)，p.326 脚注40．SwiGLU [373] [Shazeer, arXiv2020]", notes="""
本の説明：画像エンコーダの直後のアダプタは，式(8.27) のように，スキップ接続とルータ機能を取り除き，代わりに活性化関数 SwiGLU（σ）を入れたモデルを使う．
記号：V は画像エンコーダの出力系列（v 次元が L 個）．W_vd は次元を d_h に減らす全結合層，W_vu は出力の次元を LLM の単語埋め込みの次元 d にそろえる全結合層．LaVIN では d_h = 128（脚注40）．
（補足）ここには活性化関数があるので再パラメータ化はできない．でも差し込むのは1か所だけ（層ごとではない）なので，推論の遅さはほとんど問題にならない．
（補足）役割は LLaVA の全結合層 W と同じ「画像特徴を LLM の単語埋め込みの次元に合わせる橋渡し」．画像エンコーダ（v 次元）と LLM（d 次元）は次元が違うので，入力をそのまま足すスキップ接続はできない（射影を挟めば作れるが，本はスキップ接続を外した理由までは書いていない）．
（補足）SwiGLU：Swish（なめらかな ReLU のような関数）で作ったゲートを，もう1つの線形変換に掛け合わせる活性化．LLaMA などの LLM の FFN でよく使われる．本の式では σ(・) と1つの関数で書いているが，元の定義 SwiGLU(x) = Swish(xW) ⊗ (xV) では入力を2通りに線形変換して掛け合わせる．FFN に使うと重み行列は3つになる．
（補足）注意：LaVIN の公開実装のこのアダプタは conv_B(SiLU(conv_A(x))) で，ゲートのない SiLU（Swish）になっている．本の「SwiGLU」と実装は一致しない．
""")
eq(d, s, r"f_s(\boldsymbol{V}) = \boldsymbol{W}_{\mathrm{vu}}\,\sigma(\boldsymbol{W}_{\mathrm{vd}}\boldsymbol{V} + \boldsymbol{b}_{\mathrm{vd}}) + \boldsymbol{b}_{\mathrm{vu}}", 0.92, 3.6, 20.0, size=28)
bl(s, [
    "$\\boldsymbol{V} \\in \\mathbb{R}^{v\\times L}$：画像エンコーダの出力",
    "$\\boldsymbol{W}_{\\mathrm{vd}}$：次元を $d_h$ に減らす（$d_h = 128$）",
    "$\\boldsymbol{W}_{\\mathrm{vu}}$：LLM の次元 $d$ にそろえる",
    "スキップ接続・ルータなし，SwiGLU",
], y=6.0, w=21.0, h=7.0)
callout(s, "（補足）非線形なので統合不可\nだが差すのは⟪1か所だけ⟫\n→ 遅さはほぼ問題にならない", 22.3, 3.3, 10.7, 3.4, size=16)
callout(s, "（補足）役割は LLaVA の $\\boldsymbol{W}$ と同じ「橋渡し」\n画像（$v$ 次元）と LLM（$d$ 次元）は次元が違うので，そのままでは足せない", 0.92, 13.2, 21.0, 3.0, size=15)
callout(s, "（補足）SwiGLU\n[Shazeer, arXiv2020]\nSwish のゲートを別の\n線形変換に掛ける活性化\n（LLaMA の FFN で使用）", 22.3, 7.1, 10.7, 4.7, size=16)
text(s, "モデル内の位置（図8.21(a) の赤枠）", 22.3, 11.9, 10.7, 0.8, size=14, color=GRAY, align=PP_ALIGN.CENTER)
picture(s, f"{FIG}/made/loc_adapter.png", 23.4, 12.7, w=8.5)

s = new("8.4.6 LaVIN：性能", src="教科書 p.326，脚注41．[370] [Luo+, NeurIPS2023]，ScienceQA [374] [Lu+, NeurIPS2022]", notes="""
本の説明：LaVIN もこれまでと同様，ファインチューニング用のデータセットで言語モデル損失を最小化する．ScienceQA というベンチマークでファインチューニングしたところ，LLaVA と同等の精度で，学習時間を 71.4%，ストレージコストを 99.9% 削減できた．
脚注41：学習時間は LLaVA 7時間 → LaVIN 2時間（5/7 = 71.4% 減）．保存は 26GB → 20MB．
（補足）ScienceQA は，小学校〜高校の理科（自然・社会・言語の科学）から集めた約2万1千問の多肢選択問題のベンチマーク．約半分が画像付き．大半の問題に講義（背景知識）と解説が付いている．画像と文の両方，または文だけの問題があるので，LaVIN のルータ（2入力／1入力の切り替え）が活きる設定．
（補足）原論文の数字：ScienceQA の正答率は LLaVA が 90.92%，LaVIN-13B が 90.50%（学習するパラメータは数百万個程度）．LaVIN が LLM を丸ごと学習していないのに LLaVA に並んだ，という点がポイント．
（補足）注意：LLaVA の「7時間」は LaVIN の論文がメモリ節約の設定で測った値．LLaVA 自身の論文では ScienceQA の微調整は8枚の A100 で4時間以内と書かれている．比べる条件で数字が変わるので，質問されたらこの点を言う．
また 2時間・20MB は LaVIN-13B の値（7B なら 1.4時間・15MB）．
""")
table(s, [
    ["", "LLaVA", "LaVIN", "削減"],
    ["ScienceQA の正答率", "90.92%", "90.50%（13B）", "⟪同等⟫"],
    ["学習時間", "7 時間", "2 時間", "71.4%"],
    ["保存（ストレージ）", "26 GB", "20 MB", "⟪99.9%⟫"],
], 0.92, 3.6, 20.0, [6.5, 4.5, 5.0, 4.0], row_h=1.35, size=18)
bl(s, [
    "（補足）ScienceQA [Lu+, NeurIPS2022]：小学校〜高校の理科などの多肢選択問題",
    ("（補足）LLaVA の 7 時間は LaVIN の論文がメモリ節約の設定で測った値．数字は LaVIN-13B のもの", 1),
    ("画像付きの問題と文だけの問題がある → ルータの2入力／1入力が活きる", 1),
    ("約2万1千問．大半の問題に講義（背景知識）と解説が付く", 1),
], y=10.0, h=6.0)

s = new("8.4.6 低ランク適応（LoRA）", src="教科書 p.326 図8.22．[375] LoRA [Hu+, ICLR2022]", notes="""
本の説明：LaVIN で使われている RepAdapter は，低ランク適応（LoRA）に基づいたファインチューニング方法．
LoRA は図8.22 のように，学習済みの重み行列 W0（d×k）の更新を，低ランクに分解した行列 ΔW = BA で表して，W0 + ΔW = W0 + BA とする．ファインチューニング中は W0 を更新せず，B と A だけを更新する．
A と B の間の次元 r は，d や k よりずっと小さくする．A は正規分布で，B はゼロ行列で初期化するので，学習の開始時は ΔW = 0（元のモデルそのもの）．
（補足）なぜ片方だけゼロなのか：両方ゼロにすると，B の勾配は A に，A の勾配は B に比例するので，どちらの勾配もゼロになって学習が始まらない．片方だけゼロなら，開始時は元のモデルと同じで，しかもゼロの側に勾配が流れる．
なお A をゼロ・B を乱数にしても学習は始まる．どちらをゼロにするかに必然性はなく，B をゼロにしたのは原論文の選択．
（補足）本文では A ∈ R^(r×d) となっているが，W0 ∈ R^(d×k) と足すには BA が d×k である必要があるので，A ∈ R^(r×k) のはず（原論文もそう）．d = k の正方行列なら一致する．
（補足）原論文では ΔW に α/r の係数を掛ける．また主に注意の W_q と W_v に適用した．
""")
picture(s, f"{FIG}/book/fig8_22.png", 0.92, 3.4, w=13.5)
text(s, "LoRA [Hu+, ICLR2022]（図8.22）", 0.92, 12.3, 13.5, 0.9, size=16, align=PP_ALIGN.CENTER)
eq(d, s, r"\boldsymbol{W}_0 + \Delta\boldsymbol{W} = \boldsymbol{W}_0 + \boldsymbol{B}\boldsymbol{A}", 15.5, 3.6, 17.5, size=28)
bl(s, [
    "$\\boldsymbol{W}_0 \\in \\mathbb{R}^{d\\times k}$：凍結",
    "$\\boldsymbol{B} \\in \\mathbb{R}^{d\\times r}$，$\\boldsymbol{A} \\in \\mathbb{R}^{r\\times k}$：学習",
    ("$r \\ll d, k$", 1),
    "$\\boldsymbol{A}$ は正規分布，⟪$\\boldsymbol{B} = \\boldsymbol{0}$⟫",
    ("→ 開始時は $\\Delta\\boldsymbol{W} = \\boldsymbol{0}$", 1),
], x=15.5, y=5.4, w=17.5, h=6.3)
callout(s, "（補足）本文の $\\boldsymbol{A} \\in \\mathbb{R}^{r\\times d}$ は，$\\boldsymbol{W}_0 \\in \\mathbb{R}^{d\\times k}$ に\n足すなら⟪$\\boldsymbol{A} \\in \\mathbb{R}^{r\\times k}$⟫のはず（原論文もこちら）", 15.5, 11.9, 17.5, 2.3, size=16)
callout(s, "（補足）なぜ片方を 0？ 両方 0 だと勾配がどちらも 0 で学習が始まらない\n（$\\boldsymbol{A}$ を 0 にしてもよい．$\\boldsymbol{B}$ を 0 にしたのは原論文の選択）", 0.92, 14.6, 22.0, 2.3, size=16)

s = new("8.4.6 LoRA：なぜ低ランクで十分か", src="教科書 pp.326–327．[376] [Aghajanyan+, ACL2021]，[375] [Hu+, ICLR2022]", notes="""
本の説明：LoRA は，BERT のような巨大な事前学習済みモデルでは，下流タスクに適応するのに必要な重み空間の次元（部分空間）がとても小さい，という既存の実験結果に基づいて提案された．
例えば [376] では，事前学習済みの RoBERTa が文章分類タスクで十分な精度を出すには，数百次元の重みパラメータを更新すれば十分だと示された（内在次元，intrinsic dimension）．原論文の正確な言い方：RoBERTa-Large で，ランダム射影で作った約200次元の部分空間だけを最適化して，MRPC でフル FT の90%の性能に届いた．200個の元の重みを選んで動かしたのではなく，全部の重みを「200次元の方向の組み合わせ」でしか動かさない，という実験．
実際 LoRA は r = 1〜64 のような非常に低いランクで，BERT や GPT-2/3 を複数の下流タスクでファインチューニングしても，既存のアダプタやファインチューニングと同等以上の精度が出る．
LoRA の最大の強みはメモリとストレージ．GPT-3（175B）に LoRA（r=4）を使うと，学習中のメモリが 1.2TB → 350GB，保存するパラメータが 350GB → 35MB．学習もフル FT より約25%速い．
（補足）直感：事前学習で「だいたいの能力」はできているので，タスクに合わせるには「少しの方向」だけ動かせばいい．その少しの方向を，ランク r の行列で表している．
（補足）推論時は W0 + BA を計算して1つの行列にしておけば，元のモデルと同じ速さで動く．RepAdapter の再パラメータ化と同じ利点．
脚注42：既存のファインチューニングとは，例えば出力層の直近数層だけを学習するようなもの．
""")
bl(s, [
    "適応に必要な⟪部分空間は小さい⟫（内在次元）",
    ("RoBERTa は数百次元の更新で文章分類に十分 [Aghajanyan+, ACL2021]", 1),
    ("LoRA は $r = 1$〜64 でも既存の FT と同等以上", 1),
    "最大の強み：メモリとストレージ（GPT-3，$r = 4$）",
], y=3.3, h=6.0)
table(s, [
    ["", "フル FT", "LoRA"],
    ["学習中のメモリ", "1.2 TB", "350 GB"],
    ["保存するパラメータ", "350 GB", "⟪35 MB⟫"],
    ["学習速度", "—", "約 25% 速い"],
], 0.92, 9.6, 17.0, [6.0, 5.0, 5.0], row_h=1.2, size=17)
callout(s, "（補足）推論時は $\\boldsymbol{W}_0 + \\boldsymbol{B}\\boldsymbol{A}$ を1つの行列に\nしておけば，元のモデルと同じ速さ\n（RepAdapter の再パラメータ化と同じ利点）", 18.8, 9.6, 14.2, 3.4, size=16)
callout(s, "（補足）直感：大まかな能力は事前学習で\nできている → 動かすのは「少しの方向」だけ", 18.8, 13.5, 14.2, 2.6, size=16)

s = new("8.4.6 （補足）RepAdapter と LoRA", src="教科書 p.326「RepAdapter は LoRA に基づいた方法」の補足", notes="""
本には「RepAdapter は LoRA に基づいたファインチューニング方法」と1行だけ書かれている．どういう意味で LoRA と同じなのかを式で確かめる．
再パラメータ化の結果（式8.25，8.26）を使うと，推論時の Q（K，V も同じ）の全結合層は W_rep = W_sa (W_u W_d + I) = W_sa + W_sa W_u W_d．
つまり元の重み W_sa に，ΔW = W_sa W_u W_d を足したものになっている．
W_d は r×d なので，ΔW のランクは r 以下．つまり「元の重み＋低ランクの差分」という LoRA と同じ形．B に当たるのが W_sa W_u，A に当たるのが W_d．
ルータ付きでも，W_d が共通（図8.21(b)）なら ΔW = s W_sa (ŵ1 W_u1 + ŵ2 W_u2) W_d でランクは r 以下のまま．W_d が別々なら 2r 以下．
違い：LoRA は W_q，W_v ごとに独立な B，A を学習する．RepAdapter は Q，K，V の手前に1つのアダプタを置くので，A（W_d）が Q，K，V で共通なだけでなく，B も B_q = W_q W_u のように同じ W_u から作られていて独立ではない．つまり「LoRA の特殊な場合（制約付きの LoRA）」と言うのが正確．また RepAdapter はルータやバイアスも持つ．
（補足）本の式(8.21)(8.22) を文字どおり読むと，softmax でルータの中の X は1回分にまとまるが，外側の X と合わせて係数が (1 + s) になり，ΔW にフルランクの s W_sa が入ってしまう．公開実装は X を1回しか足さないので，この問題は起きない．
まとめると，RepAdapter も LoRA も「凍結した重み＋低ランクの更新」で，推論時は1つの行列にまとめられる，という点で同じ仲間．
""")
eq(d, s, r"\boldsymbol{W}_{\mathrm{rep}} = \boldsymbol{W}_{\mathrm{sa}}(\boldsymbol{W}_u\boldsymbol{W}_d + \boldsymbol{I}) = \boldsymbol{W}_{\mathrm{sa}} + (\boldsymbol{W}_{\mathrm{sa}}\boldsymbol{W}_u)\,\boldsymbol{W}_d", 0.92, 3.4, 21.5, size=28)
box(s, "$\\boldsymbol{W}_{\\mathrm{sa}}\\boldsymbol{W}_u$ ＝ LoRA の $\\boldsymbol{B}$ に相当\n$\\boldsymbol{W}_d$ ＝ LoRA の $\\boldsymbol{A}$ に相当", 22.8, 3.4, 10.2, 2.4, fill=C_TEXT, size=17)
bl(s, [
    "推論時の重み ＝ $\\boldsymbol{W}_{\\mathrm{sa}}$ ＋ $\\Delta\\boldsymbol{W} = \\boldsymbol{W}_{\\mathrm{sa}}\\boldsymbol{W}_u\\boldsymbol{W}_d$",
    ("$\\Delta\\boldsymbol{W}$ の⟪ランクは $r$ 以下⟫ → 「凍結＋低ランクの差分」", 1),
    "違い：LoRA は $\\boldsymbol{W}_q$，$\\boldsymbol{W}_v$ ごとに別々の $\\boldsymbol{B}$，$\\boldsymbol{A}$",
    ("RepAdapter：$\\boldsymbol{A}$ は共通，$\\boldsymbol{B}$ も同じ $\\boldsymbol{W}_u$ から → ⟪LoRA の特殊な場合⟫", 1),
    "共通点：推論時は1つの行列にまとめられる",
], y=6.6, h=10.2)

s = new("8.4.6 （補足）その後の効率的な FT", src="QLoRA [Dettmers+, NeurIPS2023]，DoRA [Liu+, ICML2024]", notes="""
本の範囲の後の発展を2つだけ．
QLoRA：凍結する LLM 本体を 4bit（NF4 という形式）に量子化して，その上に LoRA を付けて学習する．本体の重みのメモリが 16bit の約4分の1になるので，65B のモデルを 48GB の GPU 1枚でファインチューニングできた．11/20 の量子化の勉強会でやった「重みを少ないビットで持つ」話と，今日の LoRA の組み合わせ．
DoRA：重みを「大きさ」と「方向」に分解し，方向の更新を LoRA で行う（大きさのベクトルも学習する）．LoRA よりフル FT に近い学習の仕方になり，精度が上がると報告されている．推論時にまとめられる点は LoRA と同じ．
今では LoRA 系の方法は，LLM だけでなく画像生成モデル（拡散モデル）の追加学習などでも広く使われている．
""")
bl(s, [
    "QLoRA [Dettmers+, NeurIPS2023]：本体を⟪4bit に量子化⟫＋LoRA",
    ("65B のモデルを 48GB の GPU 1枚でファインチューニング", 1),
    ("11/20 の量子化勉強会 × 今日の LoRA の組み合わせ", 1),
    "DoRA [Liu+, ICML2024]：「大きさ」と「方向」に分けて更新",
    ("方向は LoRA で，大きさは直接学習", 1),
    ("フル FT に近い学習．推論時にまとめられる", 1),
    "LoRA 系は画像生成モデルの追加学習でも定番",
], y=3.5, h=13.5)

# =====================================================================
# C. 8.5
# =====================================================================
s = new("8.5 自然言語を利用した画像認識", src="教科書 p.327．CLIP（8.3.8）[Radford+, ICML2021]", notes="""
本の説明：ここまでは入出力に画像と自然言語を扱う V&L タスクの話だった．V&L タスクで自然言語を学習に使うのは当然だが，画像分類や物体検出のような「純粋な画像認識器」の学習でも，自然言語を使うと大きな恩恵がある．恩恵は3つ．
1つ目，アノテーションコストの削減．Web のテキストやキャプションを学習に使えると，アノテーションのコストを大幅に下げられる．Web にはすでに膨大な画像・キャプションのペアがあり，集めるコストはゼロからアノテーションするより圧倒的に安い．だから大規模な学習データを比較的簡単に作れて，大規模なモデルを学習できる．
2つ目，ラベルの表現力（次のスライド）．3つ目，言語で制御可能（その次）．
（補足）8.3.8 の CLIP がまさにこの3つを全部やっていた．Web から集めた4億ペアで学習し（1つ目），「a photo of a {label}」の文でクラスを表すので決まったクラス集合に縛られず（2つ目），プロンプトを変えればゼロショットで別のタスクの分類器になる（3つ目）．
""")
bl(s, [
    "⟪普通の画像認識器⟫の学習でも自然言語が役立つ",
    "① アノテーションコストの削減",
    ("Web の画像・キャプションを大量に使える", 1),
    "② ラベルの表現力（次のスライド）",
    "③ 言語で制御可能（その次）",
], y=3.3, h=7.8)
callout(s, "（補足）8.3.8 の CLIP [Radford+, ICML2021] がまさに3つとも実現していた\n① Web から集めた 4億ペア　② クラスを文で表す（決まったクラス集合に縛られない）\n③ プロンプトを変えるとゼロショットで別の分類器になる", 0.92, 11.6, 32.0, 3.6, size=18)

s = new("8.5 ラベルの表現力", src="教科書 pp.327–328 図8.23", notes="""
本の説明：キャプションには，従来のワンホットベクトルや2値ベクトルでは表しきれない豊かな情報が含まれていて，学習に使うとモデルの表現力向上が期待できる．
図8.23 の上段のキャプション「二人になでられて，気持ち良さそうなネコ」には，人やネコの「数」，両者の「関係性」（なでられている），ネコの「状態」（気持ち良さそう）が自然に表れている．
これを2値ベクトルで表そうとすると，「ネコと二人？」「なでられる？」「気持ち良さそう？」のような項目を全部用意する必要がある．しかもラベル付けの前に，あらゆるラベルのパターンを網羅しておかないといけない．これは一般的に難しい．
（補足）言い換えると，2値ベクトルは「あらかじめ決めたクラスの集合」の中でしか答えられない（closed-set）．文なら，学習時に決めていなかった組み合わせや概念も表せる（open-vocabulary）．8.3.8 の CLIP が ImageNet にないクラスでもゼロショットで分類できたのはこのおかげ．
""")
picture(s, f"{FIG}/book/fig8_23.png", 0.92, 3.3, w=24.0)
bl(s, [
    "文：「数」「関係性」「状態」を自然に表せる",
    "2値ベクトル：全パターンを事前に網羅する必要",
    "（補足）文なら決めていない概念も表せる",
    ("⟪open-vocabulary⟫（2値ベクトルは closed-set）", 1),
], y=9.8, h=7.4)

s = new("8.5 言語で制御可能", src="教科書 p.328．[247] OneFormer [Jain+, CVPR2023]．Grounding DINO [Liu+, ECCV2024]，SAM 3 [Carion+, arXiv2025]", notes="""
本の説明：自然言語で画像認識器を訓練すると，視覚と言語を結び付けられ，自然言語で画像認識器を制御できるようになる．言語は人間が情報をやり取りする最も基本的なツールなので，言語で制御できると画像認識器の汎用性が格段に上がる．例えば，プロンプトによって領域分割タスクを切り替えられるモデルがある [247]．LLM の成功を考えると，画像認識器が言語を理解できることは重要な特性．
（補足）この [247] は OneFormer で，6章（6.4.4 の性能比較の表）で出てきたモデル．私が前に担当した範囲．
OneFormer は「the task is {panoptic / instance / semantic}」というタスクを表す文を入力に加えて，1つのモデルで総括的・インスタンス・意味的領域分割を切り替える．学習には総括的領域分割のアノテーションだけを使い，意味的・インスタンスのラベルはそこから作る．6章では Mask2Former がタスクごとに別々に学習していたのに対し，OneFormer は1回の学習で3つをこなす．
（補足）その後：文で対象を指定して検出する Grounding DINO（「赤い車」のような任意の文で検出できる）や，SAM 3（2025年11月公開）のように短い名詞句（概念）や画像の例で，該当する物体を全部検出・分割・追跡できるモデルも出てきている．SAM 2 の後継なので，自分の研究にも近い話．
""")
bl(s, [
    "言語で訓練 → 言語で画像認識器を制御できる",
    ("例：⟪プロンプトで領域分割タスクを切り替え⟫ [247]", 1),
], y=3.3, w=32.0, h=3.2)
box(s, "the task is panoptic", 1.5, 7.0, 8.5, 1.3, fill=C_TEXT, size=17)
box(s, "the task is instance", 1.5, 8.7, 8.5, 1.3, fill=C_TEXT, size=17)
box(s, "the task is semantic", 1.5, 10.4, 8.5, 1.3, fill=C_TEXT, size=17)
box(s, "OneFormer\n（1つのモデル）", 12.5, 8.0, 6.5, 2.8, fill=C_TRAIN, size=18, bold=True)
box(s, "総括的領域分割", 21.5, 7.0, 7.0, 1.3, fill=C_FROZEN, size=17)
box(s, "インスタンス領域分割", 21.5, 8.7, 7.0, 1.3, fill=C_FROZEN, size=17)
box(s, "意味的領域分割", 21.5, 10.4, 7.0, 1.3, fill=C_FROZEN, size=17)
for yy in (7.65, 9.35, 11.05):
    arrow(s, 10.05, yy, 12.45, 9.4, width=1.5)
    arrow(s, 19.05, 9.4, 21.45, yy, width=1.5)
callout(s, "（補足）[247] は OneFormer\n[Jain+, CVPR2023]\n6章（6.4.4）の表に出てきたモデル", 21.8, 12.3, 11.2, 3.2, size=16)
bl(s, [
    "（補足）その後：文で対象を指定",
    ("Grounding DINO [Liu+, ECCV2024]：文で検出", 1),
    ("SAM 3 [Carion+, arXiv2025]：名詞句で分割", 1),
], y=12.3, w=20.5, h=5.0)

# =====================================================================
# D. 8.6
# =====================================================================
s = new("8.6 本章のまとめ", src="教科書 p.329", notes="""
本のまとめ：本章では，深層学習モデルが扱う対象を画像と自然言語に拡張した Vision and Language（V&L）を紹介した．V&L では2つの異なるモダリティである画像と自然言語をいかにうまく整合させるか（アライメント）が成功の鍵．Transformer 前の伝統的なモデルから，Transformer を主軸にした V&L モデルまで代表的な方法論を紹介した．特に伝統的な方法ではモデルのネットワーク構造の改良に焦点が当たっていたのに対し，近年の Transformer による方法では，学習データの大規模化や学習方法の改良に焦点が当たっていることを説明した．
また，近年は GPT-3 や ChatGPT などの LLM の成功に伴い，LLM を利用した V&L 研究も盛ん．本章の最後では BLIP-2 や LLaVA，LaVIN などを紹介した．一般に LLM の計算コストは高いため，効果的かつ効率的に LLM を利用するための道具として，指示学習とアダプタによるファインチューニングについても説明した．
最初の地図にもう一度戻ると，今日の範囲は「LLM を使う」段階の中で，(1) 橋渡しと指示学習，(2) 効率的な学習，の2つだった．
""")
for i, (t, sub, fill) in enumerate([
    ("Transformer 台頭前", "ネットワーク構造の改良\n（どう混ぜるか）", C_FROZEN),
    ("Transformer 台頭後", "データの大規模化と\n学習方法の改良", C_FROZEN),
    ("LLM の利用", "BLIP-2，LLaVA，LaVIN\n指示学習・アダプタで効率よく", C_TODAY),
]):
    x = 0.9 + i * 11.0
    box(s, t, x, 3.6, 9.8, 1.5, fill=fill, size=19, bold=True)
    text(s, sub, x, 5.3, 9.8, 1.8, size=17, align=PP_ALIGN.CENTER)
    if i < 2:
        arrow(s, x + 9.85, 4.35, x + 10.95, 4.35)
bl(s, [
    "V&L の鍵：モダリティ間の⟪整合（アライメント）⟫",
    "焦点：構造 → データと学習方法 → ⟪LLM の活用⟫",
    "今日の範囲",
    ("指示学習：InstructBLIP，LLaVA", 1),
    ("効率化：LaVIN（RepAdapter），LoRA", 1),
    ("8.5：自然言語は普通の画像認識にも効く", 1),
], y=7.6, h=9.8)

s = new("8.6 （補足）2024年3月以降の変化", notes="""
本は「本書執筆時点（2024年3月）において最も活発な研究分野の一つ」と書いている．その後の大きな流れを3つだけ．
1つ目：画像を最初から入力として扱えるマルチモーダルな LLM が当たり前になった．商用では GPT-4o や Gemini など．
2つ目：オープンなモデルでは，今日の LLaVA 型（ViT＋MLP＋LLM）の構成が標準になり，高解像度の画像や動画を扱えるように発展した（Qwen2-VL，InternVL，LLaVA-OneVision など）．
3つ目：LoRA や QLoRA は，LLM や画像生成モデルを手元で追加学習するときの標準的な手段になった．
今日の内容（橋渡し・指示学習・効率的な FT）は，こうした今のモデルの基本部品としてそのまま使われている．
（名前・時期は発表前に確認済みのものだけ載せている）
""")
bl(s, [
    "画像を最初から扱えるマルチモーダル LLMが当たり前に（GPT-4o，Gemini など）",
    "オープンなモデルはLLaVA 型（ViT＋MLP＋LLM）が標準に",
    ("高解像度の画像・動画へ（Qwen2-VL，InternVL，LLaVA-OneVision など）", 1),
    "LoRA・QLoRAは LLM や画像生成モデルを追加学習するときの標準的な手段に",
    "→ 今日の「橋渡し・指示学習・効率的な FT」は，今のモデルの⟪基本部品⟫",
], y=3.5, h=13.5)

s = new("参考文献（教科書の番号）", notes="")
refs = [
    "[247] J. Jain+, OneFormer: One transformer to rule universal image segmentation, CVPR 2023",
    "[358] J. Li+, BLIP-2, ICML 2023",
    "[360] H. W. Chung+, Scaling instruction-finetuned language models, arXiv 2022",
    "[363] V. Sanh+, Multitask prompted training enables zero-shot task generalization (T0), ICLR 2022",
    "[364] S. Iyer+, OPT-IML: Scaling language model instruction meta learning, arXiv 2022",
    "[365] W. Dai+, InstructBLIP, arXiv 2023 (NeurIPS 2023)",
    "[366] J.-B. Alayrac+, Flamingo, NeurIPS 2022",
    "[367] H. Liu+, Visual instruction tuning (LLaVA), NeurIPS 2023",
    "[368] W.-L. Chiang+, Vicuna, 2023",
    "[369] H. Liu+, Improved baselines with visual instruction tuning (LLaVA-1.5), arXiv 2023 (CVPR 2024)",
    "[370] G. Luo+, Cheap and quick: Efficient vision-language instruction tuning for LLMs (LaVIN), NeurIPS 2023",
    "[371] N. Houlsby+, Parameter-efficient transfer learning for NLP, ICML 2019",
    "[372] G. Luo+, Towards efficient visual adaption via structural re-parameterization (RepAdapter), arXiv 2023",
    "[373] N. Shazeer, GLU variants improve transformer, arXiv 2020",
    "[374] P. Lu+, Learn to explain (ScienceQA), NeurIPS 2022",
    "[375] E. J. Hu+, LoRA: Low-rank adaptation of large language models, ICLR 2022",
    "[376] A. Aghajanyan+, Intrinsic dimensionality explains the effectiveness of language model fine-tuning, arXiv 2020 (ACL 2021)",
    "（補足で使用）VQA [Antol+, ICCV2015]，MM1 [McKinzie+, ECCV2024]，QLoRA [Dettmers+, NeurIPS2023]，DoRA [Liu+, ICML2024]，Grounding DINO [Liu+, ECCV2024]，SAM 3 [Carion+, arXiv2025]",
]
text(s, "\n".join(refs), 0.92, 3.2, 32.0, 14.5, size=13)

# ---------------------------------------------------------------------
# 対応表（スライド3）を、実際のスライド番号で埋める
# ---------------------------------------------------------------------
titles = [sl.shapes.title.text if sl.shapes.title is not None else "" for sl in d.prs.slides]


def rng(pred):
    idx = [i + 1 for i, t in enumerate(titles) if pred(t)]
    return f"{idx[0]}–{idx[-1]}" if len(idx) > 1 else str(idx[0])


def between(a, b):
    ia = next(i for i, t in enumerate(titles) if i > 0 and t.startswith(a))
    ib = next(i for i, t in enumerate(titles) if i > 0 and t.startswith(b))
    return f"{ia + 1}–{ib}"


table(TOC_TABLE, [
    ["節", "内容", "教科書", "スライド"],
    ["8.4.5 指示学習", "InstructBLIP，LLaVA", "pp.320–323", between("8.4.5", "8.4.6")],
    ["8.4.6 アダプタ", "LaVIN（RepAdapter），LoRA", "pp.323–327", between("8.4.6", "8.5")],
    ["8.5", "自然言語を利用した画像認識", "pp.327–328", between("8.5", "8.6")],
    ["8.6", "本章のまとめ", "p.329", between("8.6", "参考文献")],
], 0.92, 3.5, 32.0, [7.0, 12.0, 6.0, 5.0], row_h=1.4, size=19)
text(TOC_TABLE, "各スライドのタイトルの先頭に節番号．本にない情報は「（補足）」か吹き出しで示す", 0.92, 11.3, 32, 1.0, size=19)

drop_empty_placeholders()
d.save(OUT)
print("saved", OUT, len(d.prs.slides), "slides")
