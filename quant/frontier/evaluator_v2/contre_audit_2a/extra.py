import numpy as np,sim,multiprocessing as mp,json
if __name__=="__main__":
    ss=np.random.SeedSequence(777); out={}
    cells=[("ar_0.05","ar",378,.05),("ar_0.15","ar",378,.15),("ar_0.2_N50","ar",50,.2),("ar_0.1_N1532","ar",1532,.1)]
    tasks=[(c[0],c[1],c[2],c[3],0,100,ss.spawn(1)[0]) for c in cells for _ in range(10)]
    with mp.Pool(4) as p:
        for cell,nw,r in p.imap_unordered(sim.task,tasks):
            d=out.setdefault(cell,[0,0,0]); d[0]+=nw; d[1]+=r["G0"]; d[2]+=r["G1"]
    for c,d in out.items(): print(c,d,[round(x,3) for x in sim.wilson(d[2],d[0])])
    json.dump(out,open("raw_extra.json","w"))
