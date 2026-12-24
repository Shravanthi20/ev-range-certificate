"""Independent rewrite of TCQR, certificate, earned margin and extension from the paper text only (no project imports).
Needs results/clean from clean_run.py and review3_eval.py. python independent_check.py"""
import numpy as np, pandas as pd, sys
B=np.arange(1,20)*.05; L=np.log(20)
def logK(S,T,tau=.1): v=S*np.log1p(-B)-T*np.log1p(-B*tau); m=v.max(); return m+np.log(np.exp(v-m).mean())
def spare(S,T):
    j=-1
    while j+1+S<=T+1 and logK(S+j+1,T+1)>=L-1e-12: j+=1
    return j
def q(src,tgt,level,inf):
    v=np.r_[src,tgt]; w=np.r_[np.full(len(src),20/len(src)),np.ones(len(tgt))]
    if inf: v=np.r_[v,np.inf]; w=np.r_[w,1.]
    if level>=1: return np.inf if inf else v.max()
    if level<=0: return -np.inf
    o=np.argsort(v,kind="stable"); c=np.cumsum(w[o])/w.sum(); return v[o][np.searchsorted(c,level-1e-12)]
def run(r,s,method,ymin=-10):
    o=r[f"o_{s}"]; y=r["y"]; n=len(y); sl,sh=r["src_lo"],r["src_hi"]; el=o[:,0]-y; eh=y-o[:,2]; al=ah=.05; S=T=0; lo=np.empty(n); hi=np.empty(n); cert=np.zeros(n,bool)
    st=np.sqrt(2+np.maximum(o[:,1],0)) if method=="ext" else np.ones(n); ss=np.sqrt(2+np.maximum(r["smed"],0)) if method=="ext" else np.ones(len(sl)); g=(r["plan"]>20).astype(int); G=[[0,0],[0,0]]
    for t in range(n):
        w=slice(max(0,t-200),t); cl=q(sl/ss,el[w]/st[w],.95 if method=="ext" else 1-al,True)*st[t]
        if method=="tcqr": ch=q(sh,eh[w],1-ah,True)
        else:
            h=spare(S,T)
            if method=="ext": h=min(h,spare(*G[g[t]]))
            a=.02+.06*min(max(h,0)/4,1); ch=q(sh/ss,eh[w]/st[w],1-a,False)*st[t]
        u=o[t,0]-cl; lo[t]=np.clip(u,ymin,100); hi[t]=np.clip(o[t,2]+ch,ymin,100)
        al+=.01*(.05-(y[t]<u)); ah+=.01*(.05-(y[t]>hi[t]))
        if hi[t]<100: T+=1; S+=y[t]>hi[t]; G[g[t]][1]+=1; G[g[t]][0]+=y[t]>hi[t]
        cert[t]=logK(S,T)>=L-1e-12
    # certified trips: trip driven under a certificate valid before departure
    f=np.flatnonzero(cert); drv=np.r_[False,cert[:-1]]
    return dict(cover=((y>=lo)&(y<=hi)).mean(),miss=(y>hi).mean(),over=np.maximum(hi-y,0).mean(),first=f[0]+1 if len(f) else np.inf,cert=cert.mean(),cert_before=drv.mean())
if __name__=="__main__":
    M=pd.read_csv("results/clean/methods.csv"); M=M[M.L==-10]; bad=0
    for k in ("raw","clean"):
        for p in ("VW_ID3","CUPRA_Born","Renault_Zoe","Tesla_Model_3","PHEV_2.0L","PHEV_1.4L","PHEV_1.5L","PHEV_1.8L","Leaf_EV","BMW_i3"):
            r=dict(np.load(f"results/clean/{k}/{p}.npz"))
            for m,n in (("tcqr","TCQR"),("earned","Earned"),("ext","Extension")):
                a=pd.DataFrame([run(r,s,m) for s in range(3)]); b=M[(M.kind==k)&(M.platform==p)&(M.method==n)].sort_values("seed").reset_index(drop=True); d={c:float(np.nan_to_num((a[c].replace(np.inf,0)-b[c].replace(np.inf,0).fillna(0)).abs().max())) for c in ("cover","miss","over","first","cert")}
                f=max(d.values())>1e-6; bad+=f; print(("DIFF " if f else "same "),k,p,m,{x:round(v,4) for x,v in d.items()} if f else "")
    print("rows that differ:",bad)
