"""Persistent local execution queue. Only allowlisted, zero-cost actions execute."""
import json, hashlib, csv, io
from pathlib import Path
from datetime import datetime, timezone
from brain import CHANNELS, SERVICES

class Executor:
    def __init__(self,brain,root):
        self.brain=brain;self.root=Path(root)
        with brain.tx() as c:
            c.execute("CREATE TABLE IF NOT EXISTS actions(id TEXT PRIMARY KEY, payload TEXT NOT NULL, state TEXT NOT NULL, created TEXT NOT NULL)")
    def enqueue(self,strategies):
        with self.brain.tx() as c:
            for x in strategies:
                if x.get("channel") not in CHANNELS or x.get("service") not in SERVICES:continue
                city=x.get("city",""); angle=x.get("angle","")
                if not isinstance(city,str) or not isinstance(angle,str) or not 1<=len(city)<=100 or not 1<=len(angle)<=160:continue
                amount=x.get("proposed_cents",0)
                if type(amount) is not int or not 0<=amount<=5000:continue
                payload=dict(city=city,service=x["service"],channel=x["channel"],angle=angle,proposed_cents=amount)
                raw=json.dumps(payload,ensure_ascii=False,sort_keys=True)
                i=hashlib.sha256(raw.encode()).hexdigest()[:24]
                c.execute("INSERT OR IGNORE INTO actions VALUES(?,?,'queued',?)",(i,raw,datetime.now(timezone.utc).isoformat()))
    def list(self):
        with self.brain.tx() as c:
            return [dict(id=r["id"],state=r["state"],created=r["created"],**json.loads(r["payload"])) for r in c.execute("SELECT * FROM actions ORDER BY created DESC LIMIT 50")]
    def cycle(self):
        self.root.mkdir(parents=True,exist_ok=True)
        with self.brain.tx() as c:
            rows=c.execute("SELECT id,payload FROM actions WHERE state='queued' ORDER BY created LIMIT 20").fetchall()
            for r in rows:
                x=json.loads(r["payload"])
                # Only a local execution brief; never a live ad, payment or external message.
                out=dict(x,action_id=r["id"],execution="local_brief_only",spent_cents=0,
                         next_step="Configurer un canal autorisé puis valider la diffusion",
                         checklist=["Vérifier la zone et la prestation","Vérifier la page de destination","Vérifier les mentions et le budget","Mesurer les demandes et signatures"])
                p=self.root/(r["id"]+".json")
                tmp=p.with_suffix(".tmp");tmp.write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding="utf-8");tmp.replace(p)
                c.execute("UPDATE actions SET state='brief_ready' WHERE id=?",(r["id"],))
                self.brain.event(c,"action_prepared",{"id":r["id"],"spent_cents":0})
    def cancel(self,i):
        with self.brain.tx() as c:
            if c.execute("UPDATE actions SET state='cancelled' WHERE id=? AND state IN ('queued','brief_ready')",(i,)).rowcount!=1:raise ValueError("Action introuvable ou annulée")
            self.brain.event(c,"action_cancelled",{"id":i})
