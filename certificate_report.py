import numpy as np, pandas as pd
D=pd.read_csv("results/cert_streams.csv"); out=[]
def P(h,x): out.append(f"\n## {h}\n{x.to_markdown() if hasattr(x,'to_markdown') else x}")
med=lambda s: np.quantile(s,.5,method="higher")
o=["A3 raw","RECAL","ACI","PID","CQRmix","TCQR no update","TCQR","FL-A3 raw","FL-A3 + TCQR"]
M=D[D.tau==.10]
for l in ("L1","L0","L2"):
    P(f"{l} median trips to certificate, tau 0.10",M[M.level==l].groupby(["method","platform"])["first"].agg(med).unstack().reindex([m for m in o if m in set(M[M.level==l].method)]))
g=M.assign(got=np.isfinite(M["first"])).groupby(["level","method"]).agg(got=("got","sum"),of=("got","size"),held=("held","mean"),alarms=("alarm",lambda s:np.isfinite(s).sum()),skipped=("skipped","mean"),width_at=("width_at","mean"))
pa=M[M.n_after>=20].groupby(["level","method"]).miss_after.agg(["mean","max","size"])
P("Totals tau 0.10 (18 platform-seed streams per level)",g.join(pa).round(3))
P("L1 TCQR/A3 per seed",M[(M.level=="L1")&M.method.isin(["A3 raw","TCQR","PID"])].pivot_table(index=["platform","n"],columns=["method","seed"],values="first"))
P("L1 all tau",D[(D.level=="L1")&D.method.isin(["A3 raw","TCQR"])].groupby(["method","tau","platform"])["first"].agg(med).unstack())
x=M[(M.level=="L1")&(M.method.isin(["TCQR","A3 raw"]))].groupby(["method","platform"]).agg(n=("n","first"),miss=("miss","mean"),U_end=("U_end","mean"),end=("end_cert","sum"),held=("held","mean"),miss_after=("miss_after","mean"),n_after=("n_after","mean"),width=("width_at","mean"),alarm=("alarm","min"))
P("L1 detail",x.round(3))
V=pd.read_csv("results/cert_vehicles.csv"); v=V.groupby(["method","platform","vehicle"]).agg(n=("n","first"),first=("first",med),miss=("miss","mean"),alarm=("alarm",med)).reset_index()
P("Vehicles",v.assign(got=np.isfinite(v["first"]),al=np.isfinite(v.alarm)).groupby("method").agg(vehicles=("got","size"),certified=("got","sum"),alarmed=("al","sum"),median_first=("first",med)))
P("Vehicle detail TCQR",v[v.method=="TCQR"].round(3))
P("Driver change",pd.read_csv("results/cert_driver_change.csv").groupby(["method","platform"]).agg(change_at=("change_at","first"),cert_before=("cert_before","sum"),withdrawn=("withdrawn","sum"),alarm=("alarm","sum"),miss=("miss_changed_vehicle","mean")).round(3))
open("results/certificate.md","w",encoding="utf-8").write("# Extensions VI: trust certificate\n"+"\n".join(out)); print("\n".join(out))
