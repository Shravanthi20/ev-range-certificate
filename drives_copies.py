"""Files of the charging records that are copies of each other: same length to the second and same SOC at both ends, at one constant shift in time. python -I drives_copies.py <folder with data_train and data_test> <out.csv>"""
import sys, glob, os, re, itertools, numpy as np, pandas as pd
L = [(re.sub(r"_(fast|slow)_feature.xlsx", "", os.path.basename(f)), f) for d in ("data_train", "data_test") for f in glob.glob(f"{sys.argv[1]}/{d}/*.xlsx") if not os.path.basename(f).startswith("Lab")]
A = pd.concat([pd.read_excel(f, usecols=["t_start", "t_end", "soc_start", "soc_end"]).assign(file=v) for v, f in L]); A["t_start"], A["t_end"] = pd.to_datetime(A.t_start), pd.to_datetime(A.t_end); A["dur"] = (A.t_end - A.t_start).dt.total_seconds().round(); A = A.drop_duplicates(["file", "t_start"]); B = A[(A.dur > 600) & (A.soc_end - A.soc_start >= 5)]; F = {f: x[["dur", "soc_start", "soc_end", "t_start"]] for f, x in B.groupby("file")}; R = []
for a, b in itertools.combinations(sorted(F), 2):
    m = F[a].merge(F[b], on=["dur", "soc_start", "soc_end"], suffixes=("", "_2"))
    if len(m) >= 3:
        s = (m.t_start_2 - m.t_start).dt.total_seconds().round(); v, c = np.unique(s, return_counts=True); k = c.argmax()
        if c[k] >= 3: R.append((a, b, int(c[k]), len(F[a]), len(F[b]), v[k] / 86400))
R = pd.DataFrame(R, columns=["a", "b", "same", "n_a", "n_b", "shift_days"]); R.to_csv(sys.argv[2], index=False); G = {f: f for f in F}
def root(f):
    while G[f] != f: f = G[f]
    return f
for a, b in zip(R.a, R.b):
    x, y = root(a), root(b)
    if x != y: G[y] = x
C = {}
for f in F: C.setdefault(root(f), []).append(f)
print("pairs of files that are copies:", len(R), "| of these across battery types:", int((R.a.str[:5] != R.b.str[:5]).sum()), "| shifts that are whole days:", float((R.shift_days.sub(R.shift_days.round()).abs() < 1e-6).mean().round(3)), "| smallest number of shared charges:", R.same.min(), "| share of the smaller file, median:", round(float((R.same / R[["n_a", "n_b"]].min(axis=1)).median()), 2))
g = sorted(C.values(), key=len, reverse=True); print("files", len(F), "-> distinct records", len(g)); [print("  ", len(v), v) for v in g if len(v) > 1]
t = pd.Series({f: f[:5] for f in F}); one = [v for v in g]; print("files by type", t.value_counts().to_dict()); print("records that occur in one type only:", pd.Series([v[0][:5] for v in g if len({f[:5] for f in v}) == 1]).value_counts().to_dict(), "| records that occur in several types:", sum(len({f[:5] for f in v}) > 1 for v in g))
