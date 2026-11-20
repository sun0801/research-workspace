"""本番版のノートを tools/notes_final_p*.json から差し替える（スライド本体は変えない）。
使い方: python tools/apply_notes_final.py  →  2026-11-20-quantization-study-final.pptx を上書き（変更前はバックアップ済み）。
build_final.py で再生成したあとにも，これを実行してノートを台本に置き換える。
"""
import glob
import json
import os

from pptx import Presentation

HERE = os.path.dirname(os.path.abspath(__file__))
PPTX = os.path.join(HERE, "..", "2026-11-20-quantization-study-final.pptx")

# 実践編の追加 6 枚（2026-11-20）: 旧番号キー（notes_final_p*.json）は INSERT_AFTER より後ろを N_NEW だけ後ろへずらし，
# 新規 6 枚のノートは notes_practical.json（キー 1〜6）から INSERT_AFTER+1〜 に割り当てる。
INSERT_AFTER, N_NEW = 48, 6
notes = {}
for f in sorted(glob.glob(os.path.join(HERE, "notes_final_p*.json"))):
    for k, v in json.load(open(f, encoding="utf-8")).items():
        k = int(k)
        notes[str(k + N_NEW if k > INSERT_AFTER else k)] = v
for k, v in json.load(open(os.path.join(HERE, "notes_practical.json"), encoding="utf-8")).items():
    notes[str(INSERT_AFTER + int(k))] = v
prs = Presentation(PPTX)
missing = []
for i, s in enumerate(prs.slides, 1):
    t = notes.get(str(i))
    if not t:
        missing.append(i)
        continue
    s.notes_slide.notes_text_frame.text = t
prs.save(PPTX)
print("applied", len(prs.slides) - len(missing), "missing", missing)
