"""Time of the calibration step: the rule of the article (scaling, distance groups, trips under way, severity certificate) against its first version.
Both run in turn in one process, so a slow or busy computer changes both. python final_cost.py --inputs=L1"""
import numpy as np, certificate as K, earned as Q


class Final:
    """state and two steps of the final rule; a trip is counted when it ends"""
    def __init__(s, r):
        q = np.argsort(r["start"], kind="stable"); s.y, s.o, st, en = r["y"][q].astype(float), r["o_0"][q], r["start"][q], r["end"][q]; s.g = (r["plan"][q] > 20).astype(int); s.ord = np.argsort(en, kind="stable"); s.k = np.minimum(np.searchsorted(en[s.ord], st, side="right"), np.arange(len(q)))
        w = np.sqrt(2 + np.maximum(r["smed"], 0)); s.sl, s.sh = r["src_lo"] / w, r["src_hi"] / w; s.eL, s.eH = [], []; s.S, s.T, s.m = [0] * 3, [0] * 3, [0] * 3; s.h = [-1] * 3; s.sev = np.zeros(19); s.b = np.arange(1, 20) / 20; s.done = 0; s.hi = np.full(len(q), np.nan); s.st = np.zeros(len(q))
    def bound(s, i):
        a = s.st[i] = np.sqrt(2 + max(s.o[i, 1], 0)); g = 1 + s.g[i]; h = min(s.h[0] - s.m[0], s.h[g] - s.m[g]); lev = .02 + .06 * min(max(h, 0) / 4, 1)
        lo = s.o[i, 0] - a * Q.quantile(s.sl, 20, np.array(s.eL), .95, False); s.hi[i] = min(max(s.o[i, 2] + a * Q.quantile(s.sh, 20, np.array(s.eH), 1 - lev, True), -10), 100); s.m[0] += 1; s.m[g] += 1; return max(lo, -10)
    def end(s, i):
        """trips that end before trip i starts"""
        for j in s.ord[s.done:s.k[i]]:
            s.eL.append((s.o[j, 0] - s.y[j]) / s.st[j]); s.eH.append((s.y[j] - s.o[j, 2]) / s.st[j]); s.eL, s.eH = s.eL[-200:], s.eH[-200:]; over = s.y[j] - s.hi[j]
            for g in (0, 1 + s.g[j]): s.m[g] -= 1; s.T[g] += s.hi[j] < 100; s.S[g] += over > 0 and s.hi[j] < 100; s.h[g] = int((K.log_evidence(np.arange(s.S[g], s.S[g] + 8), s.T[g] + 1, .1) >= Q.LOG).sum()) - 1
            s.sev += np.log1p(-s.b * min(max(over, 0) / 10, 1)) - np.log1p(-s.b * .05); s.ok = np.log(np.exp(s.sev - s.sev.max()).mean()) + s.sev.max() >= Q.LOG
        s.done = max(s.done, s.k[i])


if __name__ == "__main__":
    import time, fleet_core as C
    pc = time.perf_counter; r = C.load("VW_ID3"); z = C.Rec(r); n = len(z.y); H = Q.spare_table(n); y, o, sl, sh = z.y, z.o[0], r["src_lo"], r["src_hi"]; ratio = []
    for rep in range(7):
        R = Final(r); S = 0; A, B_ = [], []
        for i in range(n):
            def first():
                global S
                t = pc(); lev = .02 + .06 * min(max(H[min(S, 20), i], 0) / 4, 1); Q.quantile(sl, 20, (o[:, 0] - y)[max(i - 200, 0):i], .95, False); hi = o[i, 2] + Q.quantile(sh, 20, (y - o[:, 2])[max(i - 200, 0):i], 1 - lev, True)
                S += y[i] > hi; K.log_evidence(np.arange(3, 11), i + 1, .1) >= Q.LOG; A.append(pc() - t)
            def final(): t = pc(); R.bound(i); (R.end(i + 1) if i + 1 < n else None); B_.append(pc() - t)
            for f in ((first, final) if (i + rep) % 2 else (final, first)): f()
        a, b = (1e3 * np.median(v[300:]) for v in (A, B_)); ratio.append(b / a); print(f"round {rep + 1}: first version {a:.3f} ms, rule of the article {b:.3f} ms, ratio {b / a:.2f}")
    lo, hi, lev = z.method(0, C.limits(n), "Main"); print(f"ratio, median of 7 rounds: {np.median(ratio):.2f} (from {min(ratio):.2f} to {max(ratio):.2f}) | largest difference to the bounds of fleet_core.py on {n} trips: {np.abs(R.hi - hi).max():.1e}")
