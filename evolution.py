"""Genetic search of experimental allocations. No real execution."""
import random, json, hashlib
from pathlib import Path
from brain import CHANNELS

def evolve(snapshot, seed=13, generations=24):
    rng=random.Random(seed)
    stats={x["channel"]:x for x in snapshot["channels"]}
    cap=min(5000,max(0,snapshot["cap"]-snapshot["used"]))
    # Conservative utility proxy; unknown channels retain a small exploration weight.
    utility=[]
    for ch in CHANNELS:
        s=stats.get(ch,{})
        won=s.get("won",0);lost=s.get("lost",0);cost=s.get("cost",0);margin=s.get("margin",0)
        utility.append(max(-1,min(3,(margin-cost)/(cost+10000))) if won+lost>=5 else .1)
    def normalize(g):
        total=sum(g)
        return [v/total for v in g] if total else [1/len(g)]*len(g)
    def fitness(g):
        p=normalize(g)
        return sum(a*b for a,b in zip(p,utility))-.35*sum(x*x for x in p)
    pop=[[rng.random() for _ in CHANNELS] for _ in range(32)]
    initial=max(map(fitness,pop))
    for _ in range(generations):
        ranked=sorted(pop,key=fitness,reverse=True)
        elite=ranked[:8];pop=elite[:]
        while len(pop)<32:
            a,b=rng.sample(elite,2)
            child=[max(.01,(x if rng.random()<.5 else y)+rng.gauss(0,.12)) for x,y in zip(a,b)]
            pop.append(child)
    best=max(pop,key=fitness); weights=normalize(best)
    cents=[int(cap*w) for w in weights]
    for i in sorted(range(len(weights)),key=lambda i:cap*weights[i]-cents[i],reverse=True)[:cap-sum(cents)]:cents[i]+=1
    return {"mode":"experimental_proxy","generations":generations,"population":32,"initial_fitness":round(initial,5),"fitness":round(fitness(best),5),"proposed_cents":cap,"allocations":[{"channel":ch,"cents":v} for ch,v in zip(CHANNELS,cents)],"closed":sum(x.get("won",0)+x.get("lost",0) for x in stats.values())}

class Evolution:
    def __init__(self,root):self.root=Path(root);self.key=None
    def report(self):
        try:return json.loads((self.root/"evolution.json").read_text(encoding="utf-8"))
        except (OSError,ValueError):return {}
    def cycle(self,s):
        clean={k:s[k] for k in ("channels","cap","used")}
        key=hashlib.sha256(json.dumps(clean,sort_keys=True).encode()).hexdigest()
        if key==self.key:return self.report()
        out=evolve(clean)
        self.root.mkdir(parents=True,exist_ok=True)
        p=self.root/"evolution.tmp";p.write_text(json.dumps(out),encoding="utf-8");p.replace(self.root/"evolution.json")
        self.key=key
        return out
