"""Remaining comparators of tab:final on the saved E33 forecasts, and Earned vs TCQR bootstrap. No new forecasts."""
import numpy as np,pandas as pd,certificate as K,earned as Q,earned_eval as V,longfix as LF
g=K.load("L1"); r=dict(np.load("results/zoe_test/Renault_Zoe.npz")); y,km=r["y"],r["km"]; L=km>20; R=[]; D=[]; H=Q.spare_table(len(y))
for s in range(3):
    o=r[f"o_{s}"]; T=g["calib"](o[:,0],o[:,2],y,r["src_lo"],r["src_hi"]); e=Q.earned(o[:,2],y,r["src_hi"],H,**V.SET)[0]
    assert np.allclose(e,LF.upper(o,y,r["src_hi"],np.ones(len(r["src_hi"])),np.ones(len(y)),H))
    X={"PID":g["pid"](r,s,y,.1,False),"Fixed 0.02":(T[0],Q.earned(o[:,2],y,r["src_hi"],fixed=.02)[0]),"anytimeCP":(T[0],V.fang(o[:,2],y,r["src_hi"],"mixture"))}
    for m,(lo,hi) in X.items():
        c=(y>=lo)&(y<=hi); q=Q.stats(y,hi); R.append(dict(m=m,first=q["first"],cert=q["cert_share"],cover=c.mean(),f20=c[:20].mean(),miss=(y>hi).mean(),over=np.maximum(hi-y,0).mean(),full=(hi>=100).mean(),covL=c[L].mean()))
    f=lambda lo,hi: np.c_[(y>=lo)&(y<=hi),y>hi,np.maximum(hi-y,0)]; D.append(f(T[0],e)-f(*T))
d=pd.DataFrame(R); d.to_csv("results/zoe_test_extra.csv",index=False); print(d.round(3).to_string())
D=np.mean(D,0); wk=pd.to_datetime(pd.Series(r["t"])).dt.strftime("%G%V").to_numpy(); u,i=np.unique(wk,return_inverse=True); I=[np.flatnonzero(i==k) for k in range(len(u))]; q=np.random.default_rng(0)
B=[D[np.concatenate([I[k] for k in q.integers(0,len(u),len(u))])].mean(0) for _ in range(2000)]; print("earned - TCQR cover,miss,over",D.mean(0).round(3),np.percentile(B,[2.5,97.5],0).round(3).tolist(),"weeks",len(u))
print("medians km, dsoc",np.median(km).round(1),np.median(y).round(1),"total km",km.sum().round(),"early 45 misses per seed (earned)")
