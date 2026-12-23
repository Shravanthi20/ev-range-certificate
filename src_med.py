"""Out-of-fold source medians (needed to scale scores by trip size). Same folds, seed and configuration as before; checked against the saved scores.
python src_med.py --inputs=L1 <platform|TUM>"""
import sys, json, ast, numpy as np, torch
tgt = sys.argv[-1]
import experiment as E
from sklearn.model_selection import GroupKFold
if tgt == "TUM":
    import final_test  # noqa: applies the reduced inputs
    S = E.T; ref = np.load("results/final_test/VW_ID3.npz"); cfg = ast.literal_eval(str(ref["cfg"]))
else:
    S = E.T[E.T.platform != tgt]; ref = np.load(f"results/ext_partial_L1/{tgt}_raw.npz", allow_pickle=True); cfg = ast.literal_eval(json.load(open(f"results/ext_partial_L1/{tgt}.json"))["cfg"])
q = np.zeros((len(S), 3))
for tr, va in GroupKFold(5).split(S, groups=S.block):
    net, sc, med, _ = E._b3_train(S.iloc[tr], 0, *cfg[0]); D = S.iloc[va]
    with torch.no_grad(): z = net(torch.tensor(sc.transform(D[E.FE].fillna(med)), dtype=torch.float32)).numpy()
    q[va] = np.sort(z, 1) * 100 / D.cap_kwh.to_numpy()[:, None]
y = S.dsoc.to_numpy(); print(tgt, "max difference from saved scores", np.abs(y - q[:, 2] - ref["src_hi"]).max())
np.savez(f"results/srcmed_{tgt}.npz", med=q[:, 1], lo=q[:, 0], hi=q[:, 2], y=y, km=S.dist_km.to_numpy())
