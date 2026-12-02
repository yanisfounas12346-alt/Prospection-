"""CPU-first strategy search; optional local Ollama suggestions, never executes them."""
import json, random, math, time
from urllib.request import Request, urlopen
from pathlib import Path
from brain import CHANNELS, SERVICES

ANGLES=("devis installation","remplacement appareil","comparatif des solutions","préparation du projet","demande de rappel")
def candidates(cities, stats, budget, seed=0):
    rng=random.Random(seed)
    rows=[]
    for city in cities[:20]:
        for service in SERVICES:
            for channel in CHANNELS:
                st=next((x for x in stats if x["channel"]==channel),{})
                won=st.get("won",0); lost=st.get("lost",0)
                p=rng.betavariate(1+won,1+lost)
                value=st.get("margin",0)/won if won else 10000
                cost=st.get("cost",0)/max(1,won+lost)
                rows.append(dict(city=city,service=service,channel=channel,angle=rng.choice(ANGLES),score=round(p*value-cost,2),source="bandit_exploration"))
    rows.sort(key=lambda x:x["score"],reverse=True)
    chosen=[]; seen=set()
    for r in rows:
        key=(r["city"],r["channel"])
        if key in seen:continue
        seen.add(key); chosen.append(r)
        if len(chosen)==5:break
    cap=min(max(0,budget),5000)
    for i,r in enumerate(chosen):
        r["proposed_cents"]=cap//len(chosen)+(i<cap%len(chosen))
        r["status"]="draft"
    return chosen

def validate(data,cities):
    if not isinstance(data,list):return []
    result=[]
    for x in data[:5]:
        if not isinstance(x,dict):continue
        if x.get("city") not in cities or x.get("service") not in SERVICES or x.get("channel") not in CHANNELS:continue
        angle=x.get("angle")
        if not isinstance(angle,str) or not 1<=len(angle)<=160:continue
        result.append(dict(city=x["city"],service=x["service"],channel=x["channel"],angle=angle,source="local_llm_unverified",status="draft",proposed_cents=0))
    return result

class Strategist:
    def __init__(self,root,model=""):
        self.root=Path(root);self.model=model;self.last=0;self.error=""
    def generate(self,cities,snapshot):
        remaining=snapshot["cap"]-snapshot["used"]
        rows=candidates(cities,snapshot["channels"],remaining,int(time.time()//3600))
        result={"mode":"lightweight","strategies":rows,"llm":[],"warning":"Scores exploratoires non calibrés. Aucun achat ni diffusion."}
        if self.model and (not self.last or time.monotonic()-self.last>3600):
            self.last=time.monotonic()
            prompt="Propose 5 idées légales d'acquisition entrante, sans démarchage non sollicité, sans fausse promesse. JSON objet contenant strategies (liste de city,service,channel,angle). Villes: "+json.dumps(cities[:20],ensure_ascii=False)+" services: "+json.dumps(SERVICES)+" canaux: "+json.dumps(CHANNELS)
            try:
                payload=json.dumps({"model":self.model,"prompt":prompt,"stream":False,"format":"json","options":{"num_predict":700,"num_ctx":2048}}).encode()
                req=Request("http://127.0.0.1:11434/api/generate",data=payload,headers={"Content-Type":"application/json"})
                with urlopen(req,timeout=90) as r: raw=json.loads(r.read(1000000))
                result["llm"]=validate(json.loads(raw["response"]).get("strategies"),cities)
                result["mode"]="local_llm_and_bandit"
                self.error=""
            except Exception as e:self.error=str(e)
        elif self.model:
            try:result["llm"]=self.report().get("llm",[])
            except Exception:pass
        result["error"]=self.error
        self.root.mkdir(parents=True,exist_ok=True)
        tmp=self.root/"strategies.tmp";tmp.write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding="utf-8");tmp.replace(self.root/"strategies.json")
        return result
    def report(self):
        try:return json.loads((self.root/"strategies.json").read_text(encoding="utf-8"))
        except (OSError,ValueError):return {}
