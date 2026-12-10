import sys, torch
a, b = torch.load(sys.argv[1]), torch.load(sys.argv[2])
ok = True
for name in a:
    ra, sa = a[name]; rb, sb = b[name]
    same_params = sa.keys() == sb.keys() and all(torch.equal(sa[k], sb[k]) for k in sa)
    same_out = all(torch.equal(x, y) for fa, fb in zip(ra, rb) for x, y in zip(fa, fb))
    ok &= same_params and same_out
    print(f"{name}: params identical={same_params}, outputs/states bit-identical over 4 frames={same_out}")
print("PASS" if ok else "FAIL")
