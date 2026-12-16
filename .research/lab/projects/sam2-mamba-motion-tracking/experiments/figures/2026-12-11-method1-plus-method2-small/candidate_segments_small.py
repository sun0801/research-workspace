"""12/08 の segments.py（外れている区間ごとの、候補に正解があった割合）を、12/11 の small の6行に当てる。

読み取りだけ。segments.py をそのまま実行し、RUNS だけ差し替える。出力は candidate_segments_small.md。
"""
import os
import os.path as osp
import runpy
import sys

HERE = osp.dirname(osp.abspath(__file__))
SRC = osp.join(HERE, "..", "2026-12-08-candidate-gt-coverage")
sys.path.insert(0, SRC)
import analyze  # noqa: E402
import candidate_coverage_small  # noqa: E402,F401  RUNS を small の6行に差し替える

os.chdir(HERE)
runpy.run_path(osp.join(SRC, "segments.py"), run_name="__main__")
os.replace("segments.md", "candidate_segments_small.md")
