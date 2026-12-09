"""2つの MOT 形式の出力ディレクトリを系列ごとに比べ、md5 の一致と最初に食い違うフレームを出す。

使い方: python first_diff.py <基準のdir> <比べるdir> [--out-json path]
最初に食い違うフレーム = そのフレームの行の集合（id, x, y, w, h を含む全列）が両者で違う最小のフレーム番号。
"""
import argparse, collections, glob, hashlib, json, os


def load(p):
    d = collections.defaultdict(list)
    for line in open(p):
        line = line.strip()
        if line:
            d[int(float(line.split(",")[0]))].append(line)
    return d


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("ref"); ap.add_argument("new"); ap.add_argument("--out-json")
    a = ap.parse_args()
    rows = []
    for p in sorted(glob.glob(os.path.join(a.ref, "dancetrack*.txt"))):
        s = os.path.basename(p)[:-4]
        q = os.path.join(a.new, s + ".txt")
        if not os.path.exists(q):
            rows.append({"seq": s, "missing": True}); continue
        m1 = hashlib.md5(open(p, "rb").read()).hexdigest(); m2 = hashlib.md5(open(q, "rb").read()).hexdigest()
        r = {"seq": s, "md5_match": m1 == m2}
        if m1 != m2:
            A, B = load(p), load(q)
            fs = sorted(set(A) | set(B))
            first = next((f for f in fs if sorted(A.get(f, [])) != sorted(B.get(f, []))), None)
            r.update(first_diff_frame=first, n_frames=max(fs),
                     rows_ref=sum(map(len, A.values())), rows_new=sum(map(len, B.values())),
                     n_diff_frames=sum(sorted(A.get(f, [])) != sorted(B.get(f, [])) for f in fs))
            if first is not None:
                r["ref_rows_at_first"] = sorted(A.get(first, []))[:6]
                r["new_rows_at_first"] = sorted(B.get(first, []))[:6]
        rows.append(r)
    for r in rows:
        print(json.dumps({k: v for k, v in r.items() if not k.endswith("_at_first")}, ensure_ascii=False))
    if a.out_json:
        json.dump(rows, open(a.out_json, "w"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
