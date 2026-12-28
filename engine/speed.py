"""Time from raw logs to scores for 50,000 runs, on 1 core. usage: cd engine && OMP_NUM_THREADS=1 python speed.py   (needs phone/data, see phone/README.md)"""
import json,gzip,pickle,time,sys,os,random
import engine, collections as co, numpy as np
R=pickle.load(open('../phone/data/runs3.pkl','rb')); T=pickle.load(gzip.open('../phone/data/text3.pkl.gz')); L=[json.dumps([[w,x] for w,x in t]) for *_,t in T]; mb=sum(map(len,L))/1e6; key=[(r['job'],r['model']) for r in R]; K=50000/len(L)
t=time.process_time(); runs=[]
for s in L:
    m=json.loads(s); ch=set(); n=e=0
    for w,x in m:
        if ' CALLS ' in w: n+=1; ch.add(hash((w,x)))
        elif w=='ERROR': e+=1
    runs.append((frozenset(ch),'',n,e))
a=time.process_time()-t; g=co.defaultdict(list)
for i,k in enumerate(key): g[k].append(i)
t=time.process_time(); X=np.array([engine.signals(runs[i],[runs[j] for j in g[k] if j!=i][:6] or [runs[i]]) for i,k in enumerate(key)]); b=time.process_time()-t
h=co.defaultdict(list); [h[j].append(i) for i,(j,_) in enumerate(key)]
t=time.process_time(); [engine.risk(runs[i],[runs[j] for j in g[k] if j!=i] or [runs[i]],[runs[j] for j in h[k[0]] if key[j]!=k]) for i,k in enumerate(key)]; d=time.process_time()-t
y=np.random.default_rng(0).random(len(X))<.3; f=engine.learn(X[:500],y[:500]); Z=np.tile(X,(20,1))[:50000]; t=time.process_time(); f(Z); c=time.process_time()-t
print(f"{len(L)} runs {mb:.0f} MB. for 50,000: read logs {a*K:.1f}s ({mb*K/1000:.2f} GB), signals {b*K:.1f}s, model {c:.1f}s, total {a*K+b*K+c:.1f}s")
print(f"with other agents: read logs {a*K:.1f}s, risk against up to 15 runs {d*K:.1f}s, total {(a+d)*K:.1f}s")
