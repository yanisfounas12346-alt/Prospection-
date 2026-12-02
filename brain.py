import sqlite3, random, json
from contextlib import contextmanager
from datetime import datetime, timezone

CHANNELS = ("google_search", "seo_local", "partenariats", "plateformes", "social_inbound")
SERVICES = ("clim_neuve", "clim_remplacement", "chauffe_eau_neuf", "chauffe_eau_remplacement")

class Brain:
    def __init__(self, path="hyperbrain.db"):
        self.path = path
        with self.tx() as c:
            c.executescript("""
            CREATE TABLE IF NOT EXISTS budget(id INTEGER PRIMARY KEY CHECK(id=1), cap INTEGER NOT NULL CHECK(cap>=0));
            INSERT OR IGNORE INTO budget VALUES(1,0);
            CREATE TABLE IF NOT EXISTS spend(id INTEGER PRIMARY KEY, channel TEXT NOT NULL, cents INTEGER NOT NULL CHECK(cents>0), status TEXT NOT NULL CHECK(status IN ('reserved','paid','cancelled')));
            CREATE TABLE IF NOT EXISTS leads(id INTEGER PRIMARY KEY, postal TEXT NOT NULL, service TEXT NOT NULL, contact TEXT NOT NULL, urgency INTEGER NOT NULL, channel TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'new', margin INTEGER NOT NULL DEFAULT 0);
            CREATE TABLE IF NOT EXISTS events(id INTEGER PRIMARY KEY, stamp TEXT NOT NULL, kind TEXT NOT NULL, detail TEXT NOT NULL);
            """)
    @contextmanager
    def tx(self):
        c=sqlite3.connect(self.path,timeout=10)
        c.row_factory=sqlite3.Row
        try:
            c.execute("BEGIN IMMEDIATE")
            yield c
            c.commit()
        except Exception:
            c.rollback()
            raise
        finally:
            c.close()
    def event(self,c,kind,detail):
        c.execute("INSERT INTO events(stamp,kind,detail) VALUES(?,?,?)",(datetime.now(timezone.utc).isoformat(),kind,json.dumps(detail,ensure_ascii=False)))
    def used(self,c):
        return c.execute("SELECT COALESCE(SUM(cents),0) FROM spend WHERE status!='cancelled'").fetchone()[0]
    def set_budget(self,cents):
        if type(cents) is not int or cents<0: raise ValueError("Budget invalide")
        with self.tx() as c:
            if cents<self.used(c): raise ValueError("Budget inférieur aux engagements")
            c.execute("UPDATE budget SET cap=? WHERE id=1",(cents,))
            self.event(c,"budget",{"cents":cents})
    def reserve(self,channel,cents):
        if channel not in CHANNELS or type(cents) is not int or cents<=0: raise ValueError("Réservation invalide")
        with self.tx() as c:
            cap=c.execute("SELECT cap FROM budget").fetchone()[0]
            if self.used(c)+cents>cap: raise ValueError("Plafond atteint")
            i=c.execute("INSERT INTO spend(channel,cents,status) VALUES(?,?,'reserved')",(channel,cents)).lastrowid
            self.event(c,"reserve",{"id":i,"cents":cents,"channel":channel})
            return i
    def settle(self,i,paid):
        with self.tx() as c:
            if c.execute("UPDATE spend SET status=? WHERE id=? AND status='reserved'",("paid" if paid else "cancelled",i)).rowcount!=1: raise ValueError("Réservation introuvable ou clôturée")
            self.event(c,"settle",{"id":i,"paid":paid})
    def lead(self,postal,service,contact,urgency,channel,consent):
        postal=str(postal).strip()
        contact=str(contact).strip()
        if len(postal)!=5 or not postal.isascii() or not postal.isdigit() or not postal.startswith("13"): raise ValueError("Hors secteur 13")
        if service not in SERVICES or channel not in CHANNELS or urgency not in (1,2,3) or consent is not True or not contact or len(contact)>254: raise ValueError("Demande invalide")
        with self.tx() as c:
            if c.execute("SELECT id FROM leads WHERE contact=? AND postal=? AND service=? AND status IN ('new','qualified')",(contact,postal,service)).fetchone(): raise ValueError("Demande déjà active")
            i=c.execute("INSERT INTO leads(postal,service,contact,urgency,channel) VALUES(?,?,?,?,?)",(postal,service,contact,urgency,channel)).lastrowid
            self.event(c,"lead",{"id":i,"channel":channel})
            return i
    def import_gateway(self,external_id,data):
        from intake import normalize_contact
        import re
        if not re.fullmatch("[a-f0-9]{32}",external_id):raise ValueError("Identifiant invalide")
        postal=str(data["postal"]);service=data["service"];channel=data["channel"];urgency=data["urgency"]
        contact=normalize_contact(data["contact"])
        if not re.fullmatch("13[0-9]{3}",postal) or service not in SERVICES or channel not in CHANNELS or urgency not in (1,2,3) or data.get("consent") is not True:raise ValueError("Demande invalide")
        with self.tx() as c:
            c.execute("CREATE TABLE IF NOT EXISTS gateway_imports(id TEXT PRIMARY KEY)")
            if c.execute("SELECT id FROM gateway_imports WHERE id=?",(external_id,)).fetchone():return False
            if not c.execute("SELECT id FROM leads WHERE contact=? AND postal=? AND service=? AND status IN ('new','qualified')",(contact,postal,service)).fetchone():
                i=c.execute("INSERT INTO leads(postal,service,contact,urgency,channel) VALUES(?,?,?,?,?)",(postal,service,contact,urgency,channel)).lastrowid
                self.event(c,"gateway_lead",{"id":i,"channel":channel})
            c.execute("INSERT INTO gateway_imports VALUES(?)",(external_id,))
            return True
    def outcome(self,i,status,margin=0):
        if status not in ("qualified","won","lost") or type(margin) is not int or (status!="won" and margin!=0): raise ValueError("Résultat invalide")
        with self.tx() as c:
            if c.execute("UPDATE leads SET status=?,margin=? WHERE id=? AND status IN ('new','qualified')",(status,margin,i)).rowcount!=1: raise ValueError("Prospect introuvable ou clôturé")
            self.event(c,"outcome",{"id":i,"status":status,"margin":margin})
    def snapshot(self):
        with self.tx() as c:
            cap=c.execute("SELECT cap FROM budget").fetchone()[0]
            stats=[]
            for ch in CHANNELS:
                won,lost,margin=c.execute("SELECT COALESCE(SUM(status='won'),0),COALESCE(SUM(status='lost'),0),COALESCE(SUM(margin),0) FROM leads WHERE channel=?",(ch,)).fetchone()
                cost=c.execute("SELECT COALESCE(SUM(cents),0) FROM spend WHERE channel=? AND status='paid'",(ch,)).fetchone()[0]
                stats.append(dict(channel=ch,won=won,lost=lost,margin=margin,cost=cost))
            return dict(cap=cap,used=self.used(c),channels=stats,leads=[dict(r) for r in c.execute("SELECT * FROM leads ORDER BY urgency DESC,id DESC")],events=[dict(r) for r in c.execute("SELECT * FROM events ORDER BY id DESC LIMIT 20")])
    def plan(self):
        s=self.snapshot()
        remaining=max(0,s["cap"]-s["used"])
        # Exploration prudente : conversions observées, marge et coût attribué.
        def score(x):
            p=random.betavariate(1+x["won"],1+x["lost"])
            avg=max(0,x["margin"]/x["won"]) if x["won"] else 10000
            cost=x["cost"]/max(1,x["won"]+x["lost"])
            return p*avg-cost
        ranked=sorted(s["channels"],key=score,reverse=True)
        return {"mode":"recommendation_only","channel":ranked[0]["channel"],"suggested_cents":min(2000,remaining//10),"remaining_cents":remaining}
