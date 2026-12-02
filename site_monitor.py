"""Read aggregate public demo counters; never infer leads or revenue from requests."""
import json,time
from pathlib import Path
from datetime import datetime,timezone
from urllib.request import Request,build_opener,HTTPRedirectHandler
from traffic import BASE,CHANNELS
FIELDS=("page_requests","project_requests","call_intents")
class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):return None
def validate(data):
    if data.get("mode")!="volatile_demo":raise ValueError("Format statistiques inconnu")
    out={}
    for c in (*CHANNELS,"direct"):
        row=data["channels"][c]
        if any(type(row.get(k)) is not int or not 0<=row[k]<=10**12 for k in FIELDS):raise ValueError("Compteur invalide")
        out[c]={k:row[k] for k in FIELDS}
    return out
class SiteMonitor:
    def __init__(self,root):
        self.path=Path(root)/"site_traffic.json"
        self.last=-600
        self.error=""
    def report(self):
        try:return json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError,ValueError):return {}
    def cycle(self):
        now=time.monotonic()
        if now-self.last<300:return
        self.last=now
        try:
            with build_opener(NoRedirect()).open(Request(BASE+"stats",headers={"Accept":"application/json"}),timeout=10) as r:
                raw=r.read(65537)
            if len(raw)>65536:raise ValueError("Réponse trop longue")
            channels=validate(json.loads(raw))
            old=self.report().get("channels",{})
            reset=any(channels[c][k]<old.get(c,{}).get(k,0) for c in channels for k in FIELDS)
            data={"timestamp":datetime.now(timezone.utc).isoformat(),"channels":channels,"possible_reset":reset,"mode":"volatile_demo"}
            self.path.parent.mkdir(parents=True,exist_ok=True)
            tmp=self.path.with_suffix(".tmp")
            tmp.write_text(json.dumps(data,ensure_ascii=False),encoding="utf-8")
            tmp.replace(self.path)
            self.error=""
        except Exception as e:self.error=str(e)
