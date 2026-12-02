"""Tiny MLP architecture search on CPU. No contact identifiers used."""
import math, random, json, hashlib
from pathlib import Path
from brain import SERVICES, CHANNELS

def features(r):
    return [float(r["service"]==s) for s in SERVICES]+[float(r["channel"]==c) for c in CHANNELS]+[float(r["urgency"]==u) for u in (1,2,3)]

def forward(m,x):
    h=[math.tanh(sum(a*b for a,b in zip(w,x))+b) for w,b in zip(m["w"],m["b"])]
    z=sum(a*b for a,b in zip(m["v"],h))+m["a"]
    return h,1/(1+math.exp(-max(-40,min(40,z))))

def fit(rows,width,seed):
    rng=random.Random(seed); n=len(SERVICES)+len(CHANNELS)+3
    m=dict(w=[[rng.uniform(-.2,.2) for _ in range(n)] for _ in range(width)],b=[0.]*width,v=[rng.uniform(-.2,.2) for _ in range(width)],a=0.)
    data=[(features(r),float(r["status"]=="won")) for r in rows]
    for _ in range(25):
        rng.shuffle(data)
        for x,y in data:
            h,p=forward(m,x); e=p-y
            d=[e*v*(1-z*z) for v,z in zip(m["v"],h)]
            for j in range(width):
                m["v"][j]-=.04*(e*h[j]+.001*m["v"][j])
                m["b"][j]-=.04*d[j]
                for k in range(n):m["w"][j][k]-=.04*(d[j]*x[k]+.001*m["w"][j][k])
            m["a"]-=.04*e
    return m

def loss(rows,predict):
    return sum((predict(r)-float(r["status"]=="won"))**2 for r in rows)/len(rows)

def assess(rows):
    closed=sorted((r for r in rows if r["status"] in ("won","lost")),key=lambda r:r["id"])[-5000:]
    out=dict(mode="insufficient_data",closed=len(closed),scores=[])
    if len(closed)<80:return out
    a=int(len(closed)*.6);b=int(len(closed)*.8)
    train,val,test=closed[:a],closed[a:b],closed[b:]
    if any(len({r["status"] for r in part})<2 for part in (train,val,test)):return out
    prior=sum(r["status"]=="won" for r in train)/len(train)
    candidates=[]
    for width in (2,4,8):
        for seed in (17,29):
            m=fit(train,width,seed)
            candidates.append((loss(val,lambda r:forward(m,features(r))[1]),width,m))
    vl,width,m=min(candidates,key=lambda x:x[0])
    score=loss(test,lambda r:forward(m,features(r))[1]);base=loss(test,lambda r:prior)
    out.update(mode="experimental" if score<base and vl<loss(val,lambda r:prior) else "baseline_preferred",width=width,validation_brier=round(vl,4),test_brier=round(score,4),baseline_brier=round(base,4),test_count=len(test))
    if out["mode"]=="experimental":
        out["scores"]=sorted([dict(id=r["id"],score=round(forward(m,features(r))[1],3)) for r in rows if r["status"] in ("new","qualified")],key=lambda r:r["score"],reverse=True)
    return out

class Neural:
    def __init__(self,root):self.root=Path(root);self.fingerprint=None
    def report(self):
        try:return json.loads((self.root/"neural.json").read_text(encoding="utf-8"))
        except (OSError,ValueError):return {}
    def cycle(self,rows):
        clean=[{k:r[k] for k in ("id","service","channel","urgency","status")} for r in rows]
        key=hashlib.sha256(json.dumps(clean,sort_keys=True).encode()).hexdigest()
        if key==self.fingerprint:return self.report()
        out=assess(clean)
        self.root.mkdir(parents=True,exist_ok=True)
        tmp=self.root/"neural.tmp";tmp.write_text(json.dumps(out),encoding="utf-8");tmp.replace(self.root/"neural.json")
        self.fingerprint=key
        return out
