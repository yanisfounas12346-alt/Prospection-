"""Public aggregate signals, never individual leads."""
import json, math, time
from urllib.request import urlopen, Request
from urllib.parse import urlencode
from pathlib import Path
from datetime import datetime, timezone

GEO="https://geo.api.gouv.fr/departements/13/communes?fields=nom,code,population,centre,codesPostaux"
WEATHER="https://api.open-meteo.com/v1/forecast"
def fetch(url):
    with urlopen(Request(url,headers={"User-Agent":"FranceClim-HyperBrain/0.3"}),timeout=15) as response:
        return json.loads(response.read(4_000_001))
def rank(communes, temperatures):
    rows=[]
    for c in communes:
        name=c["nom"]; code=c["code"]
        pop=max(0,int(c.get("population") or 0))
        temp=temperatures.get(code)
        base=math.log1p(pop)
        heat=max(0,(temp-24)/10) if temp is not None else 0
        cold=max(0,(12-temp)/12) if temp is not None else 0
        rows.append({"city":name,"code":code,"population":pop,"temperature_max":temp,
                     "clim_score":round(base*(1+heat),2),"chauffe_eau_score":round(base*(1+0.15*cold),2)})
    return sorted(rows,key=lambda x:max(x["clim_score"],x["chauffe_eau_score"]),reverse=True)
class Radar:
    def __init__(self,root,fetcher=fetch):
        self.root=Path(root); self.fetcher=fetcher; self.last_attempt=0; self.error=""
    def report(self):
        try:return json.loads((self.root/"radar.json").read_text(encoding="utf-8"))
        except (OSError,ValueError):return {}
    def refresh(self):
        if self.last_attempt and time.monotonic()-self.last_attempt<3600:return self.report()
        self.last_attempt=time.monotonic()
        try:
            communes=self.fetcher(GEO)
            if not isinstance(communes,list) or not communes:raise ValueError("Liste de communes vide")
            selected=sorted(communes,key=lambda x:x.get("population") or 0,reverse=True)[:12]
            valid=[c for c in selected if c.get("centre",{}).get("coordinates")]
            temperatures={}
            weather_error=""
            if valid:
                try:
                    query=urlencode({"latitude":",".join(str(c["centre"]["coordinates"][1]) for c in valid),"longitude":",".join(str(c["centre"]["coordinates"][0]) for c in valid),"daily":"temperature_2m_max","forecast_days":3,"timezone":"Europe/Paris"})
                    values=self.fetcher(WEATHER+"?"+query)
                    if isinstance(values,dict):values=[values]
                    for c,v in zip(valid,values):
                        nums=[x for x in v.get("daily",{}).get("temperature_2m_max",[]) if isinstance(x,(int,float))]
                        if nums:temperatures[c["code"]]=max(nums)
                except Exception as e:weather_error=str(e)
            report={"timestamp":datetime.now(timezone.utc).isoformat(),"source_geo":GEO,"source_weather":WEATHER,"weather_error":weather_error,"communes":len(communes),"weather_count":len(temperatures),"ranking":rank(communes,temperatures),"note":"Scores heuristiques, pas des demandes de travaux ni des probabilités."}
            self.root.mkdir(parents=True,exist_ok=True)
            tmp=self.root/"radar.tmp";tmp.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8");tmp.replace(self.root/"radar.json")
            self.error=""
            return report
        except Exception as e:
            self.error=str(e)
            return self.report()
