import numpy as np,pandas as pd
d=pd.concat([pd.read_csv("results/longfix_dev.csv"),pd.read_csv("results/longfix_dev2.csv")]); m=d.groupby(["scale","gate","platform"])[["cert","miss","over","covL","missL","wink","cov"]].mean()
b=m.loc[("none0","pooled")]; NEW=["VW_ID3","CUPRA_Born"]
def table(drop=None):
    R=[]
    for k,x in m.groupby(level=[0,1]):
        x=x.droplevel([0,1]); keep=[p for p in x.index if p!=drop]; new=[p for p in NEW if p!=drop]
        R.append((*k,x.covL[new].mean(),x.cert[keep].mean()-b.cert[keep].mean(),(x.over/b.over)[keep].mean(),(x.wink/b.wink)[keep].mean(),x["cov"][keep].mean()))
    r=pd.DataFrame(R,columns=["scale","gate","covL","dcert","over_ratio","wink_ratio","cov"]); r["ok"]=(r.covL>=.85)&(r.dcert>=-.02); return r
t=table(); print(t.sort_values("over_ratio").round(3).to_string())
for p in [None]+list(b.index):
    x=table(p); x=x[x.ok].sort_values("over_ratio"); print("left out",p,"->",x.iloc[0].to_dict() if len(x) else "none")
