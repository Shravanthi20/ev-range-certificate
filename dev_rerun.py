"""PROTOCOL.md, Extensions XXIV: settings, forecasts and results of the six development types with outcomes that become known at the end of a trip.
python dev_rerun.py tune  --inputs=L1 [--trips=...]                     settings chosen again -> tuned_settings_new.json (compared with tuned_settings.json)
python dev_rerun.py ext   --inputs=L1 [--trips=... --out=...]           forecasts of extensions.py, one process per type
python dev_rerun.py merge results/lgb_new                                LightGBM rows of `experiment.py --no-stack --only=<type> --out=results/lgb_new`, run once per type and input level
SOC_TRIP_ORDER=1 ... ext --out=results/check_old                        old order; compared with the saved forecasts"""
import sys, os, json, time
from concurrent.futures import ProcessPoolExecutor
DEV = ["PHEV_2.0L", "PHEV_1.4L", "Leaf_EV", "PHEV_1.5L", "PHEV_1.8L", "BMW_i3"]


def tune(p):
    os.environ["SOC_RETUNE"] = "1"; import experiment as E; S = E.T if p == "all" else E.T[E.T.platform != p]
    return "|".join([E.INPUTS, os.path.basename(E.TRIPS)[:-8], "full" if "elev_gain_m" in E.FE else "reduced", ",".join(sorted(S.platform.unique()))]), E.tune_b3(S)


def ext(p):
    import extensions as X; d = X.run(p); json.dump(d, open(f"{X.PART}/{p}.json", "w")); return p, d["res"]["B3+TCQR"]["picp"], d["cfg"]


def merge(new):
    """rows of experiment.py --no-stack (one file per type) into results/lopo_*; the two stacking rows need CatBoost and InterpretML and are kept"""
    import pandas as pd
    for L in ("L0", "L1", "L2"):
        t = "" if L == "L0" else "_" + L; M, C = [json.load(open(f"results/lopo_{k}{t}.json")) for k in ("metrics", "curves")]
        for p in M:
            d = json.load(open(f"{new}/partial{t}/{p}.json")); assert set(M[p]) - set(d["res"]) == {"B1_stacking_A1feats", "B1plus_stacking_ourfeats"}
            M[p] |= d["res"]; C[p]["curves"] |= d["curves"]; C[p]["meta"] = d["meta"]
        json.dump(M, open(f"results/lopo_metrics{t}.json", "w"), indent=1); json.dump(C, open(f"results/lopo_curves{t}.json", "w")); pd.concat({k: pd.DataFrame(v).T for k, v in M.items()}).groupby(level=1).mean(numeric_only=True).to_csv(f"results/lopo_macro{t}.csv"); print(L, "merged")


if __name__ == "__main__":
    t0 = time.time(); m = sys.argv[1]
    if m == "merge": merge(sys.argv[2]); sys.exit()
    with ProcessPoolExecutor(4) as ex:
        if m == "tune":
            old = json.load(open("tuned_settings.json")); f = "tuned_settings_new.json"; new = json.load(open(f)) if os.path.exists(f) else {}
            for k, v in ex.map(tune, DEV): new[k] = v; print(k, v, "| saved:", old.get(k), "| same" if json.loads(json.dumps(v)) == old.get(k) else "| CHANGED", flush=True)
            json.dump(new, open(f, "w"), indent=1)
        else:
            import extensions as X; os.makedirs(X.PART, exist_ok=True)
            for r in ex.map(ext, DEV): print(*r, flush=True)
    print(round(time.time() - t0), "s")
