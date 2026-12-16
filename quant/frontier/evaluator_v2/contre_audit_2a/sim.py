import numpy as np, math, sys, json, time
from statistics import NormalDist
ND=NormalDist(); G=0.5772156649015329; T=1260; Z90=ND.inv_cdf(0.9)
def sr_star(V,N): return math.sqrt(V)*((1-G)*ND.inv_cdf(1-1/N)+G*ND.inv_cdf(1-1/(N*math.e)))
def gate(R):
    N,T=R.shape; m=R.mean(1); x=R-m[:,None]; s2=(x*x).mean(1); sd=np.sqrt(s2); bad=sd<1e-9; sd=np.where(bad,1.0,sd)
    sr=np.where(bad,0.0,m/sd); g3=(x**3).mean(1)/sd**3; g4=(x**4).mean(1)/sd**4
    L=int(4*(T/100)**(2/9)); lrv=s2.copy()
    for k in range(1,L+1):
        lrv+=2*(1-k/(L+1))*(x[:,k:]*x[:,:-k]).mean(1)*1.0
    t=m/np.sqrt(np.maximum(lrv,1e-300)/T)
    den=1-g3*sr+(g4-1)/4*sr**2
    out={}
    den=np.where(bad,np.nan,den); t=np.where(bad,0.0,t)
    for name,V in (("G0",float(np.var(sr,ddof=1))),("G1",1.0/T)):
        z=(sr-sr_star(V,N))*math.sqrt(T-1)/np.sqrt(np.where(den>0,den,np.nan))
        ok=(t>=2.5)&(z>=Z90)&np.isfinite(z)
        out[name]=ok
    return out,float(np.var(sr,ddof=1))*T
def ar1(e,phi,rng):
    N,T=e.shape; x=np.empty_like(e); prev=rng.standard_normal(N)
    c=math.sqrt(1-phi*phi)
    for i in range(T): prev=phi*prev+c*e[:,i]; x[:,i]=prev
    return x
def markov(N,T,p,rng,common):
    k=1 if common else N
    u=rng.random((k,T)); s=np.empty((k,T)); cur=np.where(rng.random(k)<.5,1.,-1.)
    for i in range(T):
        flip=u[:,i]>p; cur=np.where(flip,-cur,cur); s[:,i]=cur
    return s
def gen(kind,N,T,rng,par=None):
    e=rng.standard_normal((N,T))
    if kind=="iid": return e
    if kind=="sparse": return e*(rng.random((N,T))<par)
    if kind=="ar": return ar1(e,par,rng)
    if kind in("regmean_c","regmean_i"):
        s=markov(N,T,0.98,rng,kind.endswith("_c")); return e+0.126*s
    if kind in("regvol_c","regvol_i"):
        s=markov(N,T,0.98,rng,kind.endswith("_c")); return e*np.where(s>0,2.0,0.5)
    if kind in("negskew","posskew"):
        q=par; b=math.sqrt((1-q)/q); a=math.sqrt(q/(1-q))
        rare=rng.random((N,T))<q
        x=np.where(rare,-b,a)
        return x if kind=="negskew" else -x
    if kind in("negskew2","posskew2"):
        q,share=par; size=math.sqrt(share/(q*(1-q)))
        c=(rng.random((N,T))<q)
        x=math.sqrt(1-share)*e-size*(c-q)
        return x if kind=="negskew2" else -x
    if kind=="costs":
        c=rng.uniform(0,1.0,N)/math.sqrt(252); c[0]=0; return e-c[:,None]
    if kind=="t3": return rng.standard_t(3,(N,T))/math.sqrt(3)
    if kind=="corr": f=rng.standard_normal(T); return math.sqrt(.5)*f+math.sqrt(.5)*e
    raise ValueError(kind)
def task(a):
    cell,kind,N,par,mu,nw,ss=a
    rng=np.random.default_rng(ss); r={"G0":0,"G1":0,"G0t":0,"G1t":0,"vr":[]}
    for _ in range(nw):
        R=gen(kind,N,T,rng,par)
        if mu: R[0]+=mu/math.sqrt(252)
        o,vr=gate(R)
        for g in("G0","G1"):
            r[g]+=int(o[g].any()); r[g+"t"]+=int(o[g][0])
        r["vr"].append(vr)
    r["vr"]=float(np.median(r["vr"])); return cell,nw,r
def wilson(k,n):
    if n==0: return (0,0)
    z=1.96;p=k/n;d=1+z*z/n;c=(p+z*z/2/n)/d;h=z*math.sqrt(p*(1-p)/n+z*z/4/n/n)/d
    return (max(0,c-h),min(1,c+h))
if __name__=="__main__":
    import multiprocessing as mp
    mode=sys.argv[1]; nworld=int(sys.argv[2]); chunk=100
    master=np.random.SeedSequence(90210)
    cells=[]
    if mode=="fw":
        for N in(10,50,378,1532): cells.append((f"iid_N{N}","iid",N,None,0))
        for p in(.1,.05,.02): cells.append((f"sparse_{p}","sparse",378,p,0))
        for p in(.1,.2,.3): cells.append((f"ar_{p}","ar",378,p,0))
        for k in("regmean_c","regmean_i","regvol_c","regvol_i","costs","t3","corr"): cells.append((k,k,378,None,0))
        for k in("negskew","posskew"):
            for d in(250,750,1500): cells.append((f"{k}_1/{d}",k,378,1/d,0))
    else:
        for N in(10,50,378,1532):
            for s in(.5,1,1.5,2,3): cells.append((f"pow_N{N}_s{s}","iid",N,None,s))
    tasks=[];
    for c in cells:
        nw=nworld
        if mode=="fw" and c[2]==1532: nw=max(1000,nworld) if False else nworld
        for j in range(0,nw,chunk):
            tasks.append((c[0],c[1],c[2],c[3],c[4],min(chunk,nw-j),master.spawn(1)[0]))
    t0=time.time(); res={}
    with mp.Pool(4) as p:
        for cell,nw,r in p.imap_unordered(task,tasks):
            d=res.setdefault(cell,{"n":0,"G0":0,"G1":0,"G0t":0,"G1t":0,"vr":[]})
            d["n"]+=nw
            for g in("G0","G1","G0t","G1t"): d[g]+=r[g]
            d["vr"].append(r["vr"])
    for c,d in res.items():
        d["vr"]=float(np.median(d["vr"]))
        for g in("G0","G1"): d[g+"_ci"]=wilson(d[g],d["n"])
        for g in("G0t","G1t"): d[g+"_ci"]=wilson(d[g],d["n"])
    json.dump(res,open(f"raw_{mode}.json","w"),indent=1)
    print("secs",time.time()-t0)
    for c,d in res.items(): print(c,d["n"],"G0",d["G0"],"G1",d["G1"],[round(x,3) for x in d["G1_ci"]],"G1t",d["G1t"],"vr",round(d["vr"],2))
