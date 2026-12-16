import sys,random,gzip,csv,multiprocessing as mp
sys.path.insert(0,"/Users/eulogemabiala/traider-pro-evaluator/quant/frontier/calibration_2026-12")
import calibrate as C
def run(j): return C.one(j)
if __name__=="__main__":
    rows=list(csv.DictReader(gzip.open("/Users/eulogemabiala/traider-pro-evaluator/quant/frontier/calibration_2026-12/results/worlds.csv.gz","rt")))
    rnd=random.Random(31337); sel=rnd.sample(rows,200)
    sc=C.SCENARIOS; ed=C.EDGES
    jobs=[(sc.index(r["scenario"]),ed.index(float(r["edge"])),int(r["world"])) for r in sel]
    with mp.get_context("spawn").Pool(4) as p: out=p.map(run,jobs,chunksize=5)
    bad=0
    for r,o in zip(sel,out):
        for k,v in o.items():
            if str(v)!=r[k]:
                try:
                    if abs(float(v)-float(r[k]))<1e-9: continue
                except: pass
                bad+=1; print("DIFF",r["scenario"],r["edge"],r["world"],k,v,r[k])
    print("compared 200 worlds, mismatching fields:",bad)
