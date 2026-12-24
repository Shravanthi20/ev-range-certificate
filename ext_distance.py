"""Long-trip extension by distance on the four test types, with the group taken from the planned distance as fixed for E33 and E34. No new forecasts."""
import sys; sys.argv = sys.argv[:1] + ["--inputs=L1"]
import numpy as np, pandas as pd, longfix as LF, zoe_report as ZR
from revise_eval import row
if __name__ == "__main__":
    R = []
    for p in ("VW_ID3", "CUPRA_Born", "Renault_Zoe", "Tesla_Model_3"):
        r = LF.data(p) if p in LF.NEW else dict(np.load(f"results/{'zoe' if 'Zoe' in p else 'tesla'}_test/{p}.npz")); km = r["km"]
        for s in range(3):
            lo, hi = ZR.bands(r, s)["Earned, scaled"]
            for b, k in {"0.5-5 km": km <= 5, "5-10 km": (km > 5) & (km <= 10), "10-20 km": (km > 10) & (km <= 20), "20-50 km": (km > 20) & (km <= 50), ">50 km": km > 50, ">20 km": km > 20}.items(): R.append(dict(platform=p, seed=s, method="Extension", bin=b) | row(r["y"], lo, hi, k))
    d = pd.DataFrame(R); d.to_csv("results/revise/dist_ext.csv", index=False); print(d.groupby(["platform", "bin"], sort=False)[["n", "cover", "miss", "over"]].mean().round(3).to_string())
