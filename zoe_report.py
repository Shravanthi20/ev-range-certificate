"""E33 report, written before the run. Also gives the same table on the development data."""
import sys, numpy as np, pandas as pd
import certificate as K, earned as Q, longfix as LF
from longpick import NEW  # noqa
g=K.load("L1"); sq=lambda m: np.sqrt(2+np.maximum(m,0))


def bands(r,s):
    o,y=r[f"o_{s}"],r["y"]; H=Q.spare_table(len(y)); G=(r["plan"]>20).astype(int); one=np.ones; sl,sh=r["src_lo"],r["src_hi"]
    ss,st=sq(r["smed"]),sq(o[:,1]); T=g["calib"](o[:,0],o[:,2],y,sl,sh); C=lambda **k: g["calib"](o[:,0],o[:,2],y,sl,sh,**k)
    old=LF.upper(o,y,sh,one(len(sh)),one(len(y)),H)
    return {"A3 raw":(np.clip(o[:,0],-10,100),np.clip(o[:,2],-10,100)),"RECAL":C(m0=0,aci=False),"ACI":C(m0=0,sym=True),"CQRmix":C(sym=True),"TCQR":T,"Earned":(T[0],old),
        "Earned, scaled":(LF.lower(o,y,sl,ss,st),LF.upper(o,y,sh,ss,st,H,G))}


def report(name,r):
    y,km=r["y"],r["km"]; L=km>20; rate=y.sum()/km.sum(); rows=[]; c={}
    for s in range(3):
        for m,(lo,hi) in bands(r,s).items():
            cov=(y>=lo)&(y<=hi); q=Q.stats(y,hi); ov=np.maximum(hi-y,0); c.setdefault(m,[]).append(np.c_[cov,y>hi,ov])
            rows.append(dict(platform=name,seed=s,method=m,first=q["first"],cert=q["cert_share"],cover=cov.mean(),first20=cov[:20].mean(),miss=(y>hi).mean(),over=ov.mean(),cover_long=cov[L].mean(),miss_long=(y>hi)[L].mean(),over_long=ov[L].mean(),over_km=ov.mean()/rate,over_long_km=ov[L].mean()/rate,mae=np.abs(y-r[f"o_{s}"][:,1]).mean(),alarm=q["alarm"]))
    d=pd.DataFrame(rows); a=d.groupby("method",sort=False).mean(numeric_only=True).drop(columns=["seed","first"]); a.insert(0,"first",d.groupby("method")["first"].apply(lambda x:"/".join("-" if np.isinf(i) else str(int(i)) for i in x)))
    print(f"\n{name}: {len(y)} trips, {L.sum()} long, {rate:.3f} pp/km"); print(a.round(3).to_string())
    if "t" in r:
        wk=pd.to_datetime(pd.Series(r["t"])).dt.strftime("%G%V").to_numpy(); u,inv=np.unique(wk,return_inverse=True); rng=np.random.default_rng(0); I=[np.flatnonzero(inv==i) for i in range(len(u))]
        for b in ("Earned","TCQR"):
            D=np.mean(c["Earned, scaled"],0)-np.mean(c[b],0); B=[]
            for _ in range(2000):
                k=np.concatenate([I[i] for i in rng.integers(0,len(u),len(u))]); l=L[k]; B.append(np.r_[D[k].mean(0),D[k][l].mean(0) if l.any() else np.full(3,np.nan)])
            print("scaled minus",b,"| cover, miss, over (all) then (long):",[f"{e:+.3f} [{x:+.3f},{z:+.3f}]" for e,x,z in zip(np.r_[D.mean(0),D[L].mean(0)],*np.nanpercentile(B,[2.5,97.5],0))])
    return d


if __name__=="__main__":
    A=[]
    for p in ("VW_ID3","CUPRA_Born"): r=LF.data(p); A.append(report(p,r))
    if "--zoe" in sys.argv: A.append(report("Renault_Zoe",dict(np.load("results/zoe_test/Renault_Zoe.npz"))))
    pd.concat(A).to_csv("results/zoe_test_summary.csv",index=False)
