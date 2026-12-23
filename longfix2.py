import sys, os, numpy as np, pandas as pd
from concurrent.futures import ProcessPoolExecutor
import certificate as K, earned as Q
PL=["PHEV_2.0L","PHEV_1.4L","Leaf_EV","PHEV_1.5L","PHEV_1.8L","BMW_i3","VW_ID3","CUPRA_Born"]
NEW=("VW_ID3","CUPRA_Born"); LONG=20.0


def data(p):
    m=np.load(f"results/srcmed_{'TUM' if p in NEW else p}.npz")
    if p in NEW: r=dict(np.load(f"results/final_test/{p}.npz")); r["plan"]=pd.read_csv("results/tum_plan.csv").query("platform==@p").dist_km.to_numpy()
    else:
        g=K.load("L1"); r=dict(g["RAW"][p]); r["plan"]=np.array(g["EXT"][p]["meta"]["dist_km"])
    return r|dict(smed=m["med"],swid=m["hi"]-m["lo"])


def scales(kind,c,med,wid):
    m=np.maximum(med,0)
    if kind=="knee": return np.maximum(c,m)/c
    if kind=="sqrt": return np.sqrt(c+m)
    return np.ones(len(med))


def upper(o,y,src,ss,st,H,groups=None,a0=.02,a1=.08,need=4,fixed=None):
    """Earned margin on scaled scores. groups: 0/1 per trip -> a trip needs spare misses both overall and in its own group."""
    n=len(y); hi=np.zeros(n); e=(y-o[:,2])/st; S=T=0; Sg=[0,0]; Tg=[0,0]; es=src/ss
    for i in range(n):
        h=H[S,T]
        if groups is not None: k=groups[i]; h=min(h,H[Sg[k],Tg[k]])
        a=fixed if fixed is not None else a0+(a1-a0)*min(max(h,0)/need,1)
        hi[i]=np.clip(o[i,2]+st[i]*Q.quantile(es,Q.M0,e[max(0,i-Q.W):i],1-a,True),-10,100)
        if hi[i]<K.CAP:
            x=int(y[i]>hi[i]); S+=x; T+=1
            if groups is not None: Sg[k]+=x; Tg[k]+=1
    return hi


def lower(o,y,src,ss,st,a=.05):
    e=(o[:,0]-y)/st; n=len(y); lo=np.zeros(n); es=src/ss
    for i in range(n): lo[i]=o[i,0]-st[i]*Q.quantile(es,Q.M0,e[max(0,i-Q.W):i],1-a,False)
    return np.clip(np.nan_to_num(lo,neginf=-10),-10,100)


def job(a):
    p,sd=a; r=data(p); y=r["y"]; o=r[f"o_{sd}"]; H=Q.spare_table(len(y)); G=(r["plan"]>LONG).astype(int); rows=[]
    V=[("knee",c) for c in (5,10,20,30)]+[("sqrt",2),("sqrt",5)]
    for k,c in V:
        ss,st=scales(k,c,r["smed"],r["swid"]),scales(k,c,o[:,1],o[:,2]-o[:,0]); lo=lower(o,y,r["src_lo"],ss,st)
        for gate in ("pooled","group"):
            hi=upper(o,y,r["src_hi"],ss,st,H,G if gate=="group" else None); L=G==1; big=o[:,1]>=20
            s=K.summary(y,lo,hi); q=Q.stats(y,hi); cov=(y>=lo)&(y<=hi); w=hi-lo+20*((lo-y)*(y<lo)+(y-hi)*(y>hi))
            _,_,cL,_=K.monitor(y[L],hi[L]); _,_,cS,_=K.monitor(y[~L],hi[~L]); m=lambda x,z: x[z].mean() if z.any() else np.nan
            rows.append(dict(platform=p,seed=sd,scale=f"{k}{c}",gate=gate,cert=q["cert_share"],miss=q["miss"],over=q["over"],pin=q["pin"],first=q["first"],alarm=q["alarm"],cov=cov.mean(),f20=cov[:20].mean(),wink=w.mean(),nL=L.sum(),missL=m(y>hi,L),covL=m(cov,L),overL=m(np.maximum(hi-y,0),L),overS=m(np.maximum(hi-y,0),~L),missBig=m(y>hi,big),covBig=m(cov,big),certL=cL.mean() if L.any() else np.nan,firstL=cL.argmax()+1 if cL.any() else np.inf,full=q["full"]))
    return rows


if __name__=="__main__":
    with ProcessPoolExecutor(4) as ex: d=pd.DataFrame(sum(ex.map(job,[(p,s) for p in PL for s in range(3)]),[]))
    d.to_csv("results/longfix_dev2.csv",index=False); d["set"]=np.where(d.platform.isin(NEW),"new","old")
    for s in ("old","new"):
        x=d[d.set==s]; a=x.groupby(["scale","gate","platform"]).mean(numeric_only=True).groupby(["scale","gate"]).mean().drop(columns=["seed","first","firstL"]); a["ncert"]=np.isfinite(x["first"]).groupby([x["scale"],x.gate]).sum(); a["LnC"]=np.isfinite(x.firstL).groupby([x["scale"],x.gate]).sum()
        print(s); print(a.round(3).to_string())
