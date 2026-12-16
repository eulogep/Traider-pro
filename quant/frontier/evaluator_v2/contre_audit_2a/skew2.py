import numpy as np,sim,multiprocessing as mp,json
if __name__=="__main__":
    ss=np.random.SeedSequence(4242); out={}
    cells=[(f"{k}_q1/{d}_share{sh}",k,378,(1/d,sh)) for k in("negskew2","posskew2") for d in(250,750,1500) for sh in(0.5,0.97)]
    tasks=[(c[0],c[1],c[2],c[3],0,100,ss.spawn(1)[0]) for c in cells for _ in range(10)]
    with mp.Pool(4) as p:
        for cell,nw,r in p.imap_unordered(sim.task,tasks):
            d=out.setdefault(cell,[0,0,0]); d[0]+=nw; d[1]+=r["G0"]; d[2]+=r["G1"]
    for c in sorted(out): d=out[c]; print(c,d,[round(x,3) for x in sim.wilson(d[2],d[0])])
    json.dump(out,open("raw_skew2.json","w"))
