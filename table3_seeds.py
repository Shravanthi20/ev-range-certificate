"""Consistent 3-seed values for the A3 family in Table 3 (first-20 trips, worst cell, cell gap)."""
import sys
src = open("posthoc.py", encoding="utf-8").read().split("# ------------------------------------------------------------------ E6/E7")[0]
exec(src)
rows = {}
def add(name, fn):
    f20, wc, gap = [], [], []
    for p in PL:
        r = RAW[p]; y = r["y"]
        cs = [c for c in cells_(p)]
        for sd in SEEDS:
            lo, hi = fn(r, sd, y)
            cov = ((y >= lo) & (y <= hi)).astype(float)
            f20.append(cov[:20].mean() / 1); cv = np.array([cov[c].mean() for c in cs])
            wc.append(cv.min()); gap.append(np.abs(cv - .9).mean())
    rows[name] = dict(first20=np.mean(f20), worst_cell=np.mean(wc), cell_gap=np.mean(gap))
def cells_(p):
    meta = EXT[p]["meta"]
    t = pd.qcut(pd.Series(meta["oat_c"]).rank(method="first"), 3, labels=False).to_numpy()
    d = pd.qcut(pd.Series(meta["dist_km"]).rank(method="first"), 3, labels=False).to_numpy()
    return [c for c in [np.where((t == i) & (d == j))[0] for i in range(3) for j in range(3)] if len(c) >= 10]
add("A3", lambda r, sd, y: (np.clip(r[f"o_{sd}"][:, 0], -10, 100), np.clip(r[f"o_{sd}"][:, 2], -10, 100)))
add("A3+TCQR", lambda r, sd, y: calib(r[f"o_{sd}"][:, 0], r[f"o_{sd}"][:, 2], y, r["src_lo"], r["src_hi"]))
add("A3+TCQR-G", lambda r, sd, y: calib(r[f"o_{sd}"][:, 0], r[f"o_{sd}"][:, 2], y, r["src_lo"], r["src_hi"], key_src=r["g_src"], key_t=r["g_t"]))
add("FL-A3", lambda r, sd, y: (np.clip(r[f"of_{sd}"][:, 0], -10, 100), np.clip(r[f"of_{sd}"][:, 2], -10, 100)))
add("FL-A3+TCQR", lambda r, sd, y: calib(r[f"of_{sd}"][:, 0], r[f"of_{sd}"][:, 2], y, r[f"fl_src_lo_{sd}"], r[f"fl_src_hi_{sd}"]))
add("FL-A3+TCQR-G", lambda r, sd, y: calib(r[f"of_{sd}"][:, 0], r[f"of_{sd}"][:, 2], y, r[f"fl_src_lo_{sd}"], r[f"fl_src_hi_{sd}"], key_src=r[f"fl_g_src_{sd}"], key_t=r["g_t"]))
print(L); print(pd.DataFrame(rows).T.round(3).to_markdown())
