"""Volatile aggregate demo counters. No identifiers, cookies or raw URLs stored."""
from collections import Counter
from threading import Lock
from urllib.parse import parse_qs,urlsplit,urlencode
CHANNELS=("seo_local","partenariats","social_inbound","plateformes","google_search")
BASE="https://france-clim-hyperbrain-preview.onrender.com/"
def links():
    return {c:BASE+"?"+urlencode({"source":c}) for c in CHANNELS}
def source(url):
    q=parse_qs(urlsplit(url).query,max_num_fields=20)
    v=q.get("source",["direct"])[0]
    return v if v in CHANNELS else "direct"
class Traffic:
    def __init__(self):
        self.counts=Counter()
        self.lock=Lock()
    def record(self,url):
        try:s=source(url)
        except ValueError:s="direct"
        path=urlsplit(url).path
        if path not in ("/","/projet","/call"):return
        with self.lock:self.counts[(s,path)]+=1
    def report(self):
        with self.lock:
            return {"mode":"volatile_demo","channels":{c:{"page_requests":self.counts[c,"/"],"project_requests":self.counts[c,"/projet"],"call_intents":self.counts[c,"/call"]} for c in (*CHANNELS,"direct")}}
