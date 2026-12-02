"""Outbound-only synchronization from the public gateway."""
import json, os, re, time
from urllib.parse import urlsplit
from urllib.request import Request,build_opener,HTTPRedirectHandler
class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,headers,newurl):
        return None
opener=build_opener(NoRedirect())
from intake import receive
class Sync:
    def __init__(self,brain):
        self.brain=brain;self.url=os.environ.get("HYPERBRAIN_GATEWAY_URL","").rstrip("/");self.key=os.environ.get("HYPERBRAIN_GATEWAY_KEY","");self.error="";self.count=0;self.last=0
    def ready(self):
        u=urlsplit(self.url)
        return u.scheme=="https" and bool(u.hostname) and not u.username and not u.password and not u.query and not u.fragment and len(self.key)>=32
    def request(self,path,data=None):
        req=Request(self.url+path,data=None if data is None else json.dumps(data).encode(),headers={"Authorization":"Bearer "+self.key,"Content-Type":"application/json"})
        with opener.open(req,timeout=12) as r:
            data=r.read(1000001)
            if len(data)>1000000:raise ValueError('Réponse trop volumineuse')
            return data
    def cycle(self):
        if not self.ready() or time.monotonic()-self.last<60:return
        self.last=time.monotonic()
        try:
            rows=json.loads(self.request("/api/pending"))
            for row in rows[:100]:
                i=row["id"]
                if not re.fullmatch("[a-f0-9]{32}",i):raise ValueError("Identifiant invalide")
                self.brain.import_gateway(i,row["data"])
                self.request("/api/ack",{"id":i})
                self.count+=1
            self.error=""
        except Exception as e:self.error=str(e)
