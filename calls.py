"""Anonymous, operator-confirmed inbound call funnel; independent of web clicks."""
from datetime import datetime,timezone
from brain import CHANNELS,SERVICES
SOURCES=(*CHANNELS,"unknown")
STAGES=("call","qualified","quote","won","lost")
class Calls:
    def __init__(self,brain):
        self.brain=brain
        with brain.tx() as c:
            c.execute("CREATE TABLE IF NOT EXISTS inbound_calls(id INTEGER PRIMARY KEY,stamp TEXT NOT NULL,channel TEXT NOT NULL,service TEXT NOT NULL,stage TEXT NOT NULL,margin INTEGER NOT NULL DEFAULT 0)")
    def add(self,channel,service):
        if channel not in SOURCES or service not in (*SERVICES,"unknown"):raise ValueError("Source ou prestation invalide")
        with self.brain.tx() as c:
            return c.execute("INSERT INTO inbound_calls(stamp,channel,service,stage) VALUES(?,?,?,'call')",(datetime.now(timezone.utc).isoformat(),channel,service)).lastrowid
    def advance(self,i,stage,margin=0):
        allowed={"call":("qualified","lost"),"qualified":("quote","lost"),"quote":("won","lost")}
        if type(margin) is not int or (stage!="won" and margin!=0):raise ValueError("Marge invalide")
        with self.brain.tx() as c:
            row=c.execute("SELECT stage FROM inbound_calls WHERE id=?",(i,)).fetchone()
            if not row or stage not in allowed.get(row["stage"],()):raise ValueError("Transition invalide")
            c.execute("UPDATE inbound_calls SET stage=?,margin=? WHERE id=?",(stage,margin,i))
    def report(self):
        with self.brain.tx() as c:
            rows=[dict(x) for x in c.execute("SELECT * FROM inbound_calls ORDER BY id DESC")]
        stats=[]
        for ch in SOURCES:
            r=[x for x in rows if x["channel"]==ch]
            stats.append({"channel":ch,"calls":len(r),"qualified_active":sum(x["stage"]=="qualified" for x in r),"quotes_active":sum(x["stage"]=="quote" for x in r),"won":sum(x["stage"]=="won" for x in r),"lost":sum(x["stage"]=="lost" for x in r),"margin":sum(x["margin"] for x in r)})
        return {"rows":rows,"channels":stats}
