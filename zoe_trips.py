"""Trips from the Zenodo 7033914 Renault Zoe log. Same rule as tum_trips.py (5 min standstill or gap ends a trip). Prints counts and data quality only.
python -I zoe_trips.py <csv dir> <out csv>"""
import sys,glob,numpy as np,pandas as pd
P=[]
for f in sorted(glob.glob(sys.argv[1]+"/*.csv")):
    for c in pd.read_csv(f,sep=";",skiprows=1,header=0,usecols=[0,1,2,3,6,7,8,11],names=None,encoding="latin1",dtype=str,chunksize=2_000_000):
        c.columns=["date","time","avail","cons","odo","speed","soc","chg"]; x=c[["avail","odo","speed","soc"]]; P.append(c[(x!="ND").any(axis=1)&x.notna().any(axis=1)])
d=pd.concat(P); print("rows with data",len(d))
t=pd.to_datetime(d.date+" "+d.time,format="%d/%m/%Y %H:%M:%S",errors="coerce")
for k in ("avail","cons","odo","speed","soc","chg"): d[k]=pd.to_numeric(d[k].str.replace(",",".",regex=False),errors="coerce")
d["t"]=t; d=d[t.notna()].sort_values("t",kind="stable"); print(d[["avail","cons","odo","speed","soc","chg"]].notna().mean().round(3).to_dict(),d.t.min(),d.t.max(),"odo range",d.odo.min(),d.odo.max(),"speed max",d.speed.max(),"soc range",d.soc.min(),d.soc.max())
T=d.t.to_numpy().astype("datetime64[ns]").astype("int64")/1e9; g=lambda k,lo,hi:(lambda m:(T[m],d[k].to_numpy()[m]))((d[k]>lo).to_numpy()&(d[k]<=hi).to_numpy())
st,sv=g("soc",0,100); ot,ov=g("odo",0,1e6); vt,vv=g("speed",-1,200); m=vv>1; mt=vt[m]
br=np.flatnonzero(np.diff(mt)>300); a=mt[np.r_[0,br+1]]; b=mt[np.r_[br,len(mt)-1]]; R=[]
for s,e in zip(a,b):
    i,j=np.searchsorted(vt,[s,e]); j+=1; dt=np.diff(vt[i:j]); km=float(np.sum(np.where(dt<5,dt,0)*(vv[i:j][1:]+vv[i:j][:-1])/2)/3600)
    x,y=np.searchsorted(st,[s-120,e+120]); p,q=np.searchsorted(ot,[s-120,e+120]); ok=y>x
    R.append(dict(vehicle="ZOE1",start=pd.Timestamp(s,unit="s"),min=(e-s)/60,km=km,km_odo=ov[q-1]-ov[p] if q>p else np.nan,soc0=sv[x] if ok else np.nan,soc1=sv[y-1] if ok else np.nan,soc_lag0=st[x]-s if ok else np.nan,soc_lag1=e-st[y-1] if ok else np.nan,lost=float(dt[dt>=5].sum()/max(e-s,1))))
r=pd.DataFrame(R); r["dsoc"]=r.soc0-r.soc1; r.to_csv(sys.argv[2],index=False)
base=(r.km>=.5)&r.dsoc.notna(); ok=base&(r.lost<.1)&(r.soc_lag0.abs()<=120)&(r.soc_lag1.abs()<=120); u=r[ok]
print("raw",len(r),"km>=0.5 with soc",base.sum(),"usable",ok.sum(),"over20km",(u.km>20).sum(),"over50km",(u.km>50).sum(),"max km",round(u.km.max(),1),"median km",round(u.km.median(),1),"first",u.start.min(),"last",u.start.max())
print("lost quantiles",r[base].lost.quantile([.25,.5,.75,.9]).round(3).to_dict(),"km vs odometer (km>5)",((u.km/u.km_odo)[u.km>5]).quantile([.05,.5,.95]).round(2).to_dict()); print(u.groupby(u.start.dt.to_period("M")).size().to_dict())
