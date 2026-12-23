"""Where do long trips fail? Development data: six old platforms + ID.3/CUPRA (now development too)."""
import numpy as np, pandas as pd, certificate as K, earned as Q, earned_eval as V
g=K.load("L1"); T=pd.read_parquet("data/trips.parquet"); R=[]
D={p:dict(g["RAW"][p],plan=np.array(g["EXT"][p]["meta"]["dist_km"])) for p in g["PL"]}
for p in ("VW_ID3","CUPRA_Born"): r=dict(np.load(f"results/final_test/{p}.npz")); r["plan"]=r["km"]; D[p]=r
for p,r in D.items():
    y=r["y"]; H=Q.spare_table(len(y))
    for s in range(3):
        o=r[f"o_{s}"]; lo,_=g["calib"](o[:,0],o[:,2],y,r["src_lo"],r["src_hi"]); h=Q.earned(o[:,2],y,r["src_hi"],H,**V.SET)[0]
        R.append(pd.DataFrame(dict(p=p,s=s,km=r["plan"],med=o[:,1],wid=o[:,2]-o[:,0],y=y,mh=y>h,ml=y<lo,over=np.maximum(h-y,0),res=y-o[:,1],e=y-o[:,2])))
d=pd.concat(R); new=d.p.isin(["VW_ID3","CUPRA_Born"])
for nm,k,b in (("km",d.km,[0,2,5,10,20,50,999]),("median forecast pp",d.med,[-99,2,5,10,20,40,999])):
    for q,m in (("old",~new),("new",new)): print(nm,q); print(d[m].groupby(pd.cut(k[m],b)).agg(n=("y","size"),miss_hi=("mh","mean"),miss_lo=("ml","mean"),bias=("res","mean"),sd=("res","std"),band=("wid","mean"),e95=("e",lambda x:x.quantile(.95)),over=("over","mean")).round(3).to_string())
