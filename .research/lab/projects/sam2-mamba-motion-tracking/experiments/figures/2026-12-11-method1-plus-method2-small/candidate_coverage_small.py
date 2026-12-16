"""12/08 の候補マスク分析（analyze.py）を、12/11 の small・閾値0・後処理ありの6行に当てる（修論4.2の表の条件にそろえるため）。

読み取りだけ。推論はやり直さない。集計の中身は analyze.py と同じで、RUNS と見出しだけ差し替える。
"""
import os.path as osp
import sys

sys.path.insert(0, osp.join(osp.dirname(__file__), "..", "2026-12-08-candidate-gt-coverage"))
import analyze  # noqa: E402

B = "results/m1m2_small_20261211"
analyze.RUNS = {
    "SAM2（P-SAM2）": f"{B}/P-SAM2/sam2_small",
    "SAMURAI（P-KF）": f"{B}/P-KF/samurai_small",
    "手法1（P-M1）": f"{B}/P-M1/samurai_mamba_stateful_small",
    "手法2（P-M2）": f"{B}/P-M2/sam2_small",
    "SAMURAI＋手法2（P-KFM2）": f"{B}/P-KFM2/samurai_small",
    "手法1＋手法2（P-M12）": f"{B}/P-M12/samurai_mamba_stateful_small",
}

if __name__ == "__main__":
    sys.argv = [sys.argv[0], "--out", osp.join(osp.dirname(osp.abspath(__file__)), "candidate_coverage_small.md")]
    analyze.main()
