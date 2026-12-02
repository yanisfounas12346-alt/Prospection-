"""Separate public-facing service. Deploy behind HTTPS with persistent storage."""
import os, sqlite3, secrets, time, hmac, json, threading, re
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlsplit
from intake import landing, normalize_contact, authorized, availability
from brain import SERVICES, CHANNELS

class Queue:
    def __init__(self,path):
        self.path=path
        with self.db() as c:
            c.execute("CREATE TABLE IF NOT EXISTS queue(id TEXT PRIMARY KEY, created INTEGER NOT NULL, payload TEXT NOT NULL)")
    @contextmanager
    def db(self):
        c=sqlite3.connect(self.path,timeout=10)
        try:
            c.execute("BEGIN IMMEDIATE");yield c;c.commit()
        except Exception:c.rollback();raise
        finally:c.close()
    def submit(self,data):
        postal=str(data["postal"]); service=data["service"];channel=data.get("channel","seo_local")
        urgency=int(data.get("urgency",1))
        if not re.fullmatch(r"13[0-9]{3}",postal) or service not in SERVICES or channel not in CHANNELS or urgency not in (1,2,3) or data.get("consent") is not True or data.get("company_website"):raise ValueError("Invalid request")
        payload=dict(postal=postal,service=service,channel=channel,urgency=urgency,contact=normalize_contact(data["contact"]),consent=True,availability=availability(data.get("availability","")))
        i=secrets.token_hex(16)
        with self.db() as c:
            c.execute("DELETE FROM queue WHERE created<?",(int(time.time())-30*86400,))
            if c.execute("SELECT COUNT(*) FROM queue").fetchone()[0]>=5000:raise ValueError("Queue full")
            c.execute("INSERT INTO queue VALUES(?,?,?)",(i,int(time.time()),json.dumps(payload)))
        return i
    def pending(self):
        with self.db() as c:
            c.execute("DELETE FROM queue WHERE created<?",(int(time.time())-30*86400,))
            return [{"id":i,"data":json.loads(p)} for i,p in c.execute("SELECT id,payload FROM queue ORDER BY created LIMIT 100")]
    def ack(self,i):
        with self.db() as c:c.execute("DELETE FROM queue WHERE id=?",(i,))

def handler(queue,key,identity,privacy):
    csrf=secrets.token_urlsafe(32)
    lock=threading.Lock()
    hits={}
    from html import escape
    def customer(channel="seo_local",message=""):
        html=landing(csrf,channel,message)
        html=html.replace("Prototype local. Les coordonnées sont enregistrées dans la base locale pour traiter la demande.", "Vos coordonnées sont utilisées pour traiter votre demande.")
        return html.replace("</html>",f'<footer><p>{escape(identity)}</p><p>{escape(privacy)}</p></footer></html>')
    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*args):pass
        def send(self,data,status=200,kind="text/html; charset=utf-8"):
            if isinstance(data,str):data=data.encode()
            self.send_response(status);self.send_header("Content-Type",kind);self.send_header("Content-Length",str(len(data)));self.send_header("Cache-Control","no-store");self.send_header("X-Content-Type-Options","nosniff");self.send_header("Content-Security-Policy","default-src 'none'; style-src 'unsafe-inline'; form-action 'self'; frame-ancestors 'none'");self.end_headers();self.wfile.write(data)
        def auth(self):return authorized(self.headers.get("Authorization",""),key)
        def do_GET(self):
            u=urlsplit(self.path)
            if u.path=="/health":self.send("ok");return
            if u.path=="/api/pending":
                if not self.auth():self.send("Forbidden",403);return
                self.send(json.dumps(queue.pending()),kind="application/json");return
            if u.path in ("/","/devis"):
                self.send(customer(parse_qs(u.query).get("channel",["seo_local"])[0]));return
            self.send("Not found",404)
        def do_POST(self):
            try:
                n=int(self.headers.get("Content-Length","0"))
                if not 0<n<=8192:raise ValueError()
                raw=self.rfile.read(n)
                if self.path=="/api/ack":
                    if not self.auth():self.send("Forbidden",403);return
                    i=json.loads(raw)["id"]
                    if not isinstance(i,str) or not re.fullmatch("[a-f0-9]{32}",i):raise ValueError()
                    queue.ack(i);self.send("ok");return
                if self.path!="/request":self.send("Not found",404);return
                with lock:
                    now=time.monotonic()
                    for k,v in list(hits.items()):
                        if now-v[0]>60:del hits[k]
                    ip=self.client_address[0]
                    if ip not in hits and len(hits)>=10000:self.send("Réessayez plus tard",429);return
                    start,count=hits.get(ip,(now,0))
                    if count>=10:self.send("Réessayez plus tard",429);return
                    hits[ip]=(start,count+1)
                f={k:v[0] for k,v in parse_qs(raw.decode(),max_num_fields=20).items()}
                if not hmac.compare_digest(f.get("csrf",""),csrf):self.send("Forbidden",403);return
                queue.submit({**f,"consent":f.get("consent")=="on"})
                self.send(customer(message="Votre demande a été enregistrée."))
            except (ValueError,TypeError,KeyError):self.send(customer(message="Demande invalide. Vérifiez vos informations."),400)
    return Handler

if __name__=="__main__":
    key=os.environ.get("HYPERBRAIN_GATEWAY_KEY","")
    identity=os.environ.get("FRANCE_CLIM_IDENTITY","")
    privacy=os.environ.get("FRANCE_CLIM_PRIVACY","")
    if len(key)<32 or not identity or not privacy:raise SystemExit("Configurer la clé, les mentions légales et les informations de confidentialité avant démarrage.")
    queue=Queue(os.environ.get("GATEWAY_DB","gateway.db"))
    ThreadingHTTPServer(("0.0.0.0",int(os.environ.get("PORT","8080"))),handler(queue,key,identity,privacy)).serve_forever()
