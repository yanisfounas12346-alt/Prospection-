"""Reconcile observed acquisition costs and recommend channel-level actions."""
import csv, io, re
from decimal import Decimal, InvalidOperation
from datetime import date
from brain import CHANNELS

def parse_costs(text):
    if len(text)>120000:raise ValueError("CSV trop volumineux")
    reader=csv.DictReader(io.StringIO(text))
    if reader.fieldnames!=["reference","date","channel","cost_eur"]:raise ValueError("Colonnes attendues : reference,date,channel,cost_eur")
    rows=[];seen=set()
    for row in reader:
        ref=row["reference"]; day=row["date"];channel=row["channel"]
        if not ref or not re.fullmatch(r"[A-Za-z0-9_.:-]{1,100}",ref) or ref in seen or channel not in CHANNELS:raise ValueError("Référence ou canal invalide")
        try:
            if date.fromisoformat(day)>date.today():raise ValueError("Date future")
            amount=Decimal(row["cost_eur"])*100
            if not amount.is_finite() or amount!=amount.to_integral_value() or not 0<amount<=100000000:raise ValueError("Coût invalide")
        except (InvalidOperation,TypeError):raise ValueError("Coût invalide")
        seen.add(ref);rows.append((ref,day,channel,int(amount)))
        if len(rows)>1000:raise ValueError("1000 lignes maximum")
    if not rows:raise ValueError("CSV vide")
    return rows

def record_costs(brain,text):
    rows=parse_costs(text)
    added=0
    with brain.tx() as c:
        c.execute("CREATE TABLE IF NOT EXISTS observed_costs(reference TEXT PRIMARY KEY, day TEXT NOT NULL, channel TEXT NOT NULL, cents INTEGER NOT NULL)")
        for ref,day,channel,cents in rows:
            existing=c.execute("SELECT day,channel,cents FROM observed_costs WHERE reference=?",(ref,)).fetchone()
            if existing:
                if tuple(existing)!=(day,channel,cents):raise ValueError("Référence déjà importée avec un montant différent")
                continue
            c.execute("INSERT INTO observed_costs VALUES(?,?,?,?)",(ref,day,channel,cents))
            c.execute("INSERT INTO spend(channel,cents,status) VALUES(?,?,'paid')",(channel,cents))
            added+=1
        brain.event(c,"cost_import",{"new_rows":added,"total_rows":len(rows)})
    return added

def decisions(snapshot):
    remaining=max(0,snapshot["cap"]-snapshot["used"])
    result=[]
    for s in snapshot["channels"]:
        won=s["won"];lost=s["lost"];cost=s["cost"];margin=s["margin"]
        closed=won+lost
        if snapshot["used"]>=snapshot["cap"]:
            action="stop_budget"
        elif closed<5:
            action="collect_data"
        elif cost>0 and margin<cost:
            action="review_pause"
        elif won>=3 and cost>0 and margin>=2*cost:
            action="review_scale"
        else:action="hold"
        result.append(dict(channel=s["channel"],closed=closed,won=won,cost=cost,net=margin-cost,
                           cpa_cents=round(cost/won) if won else None,
                           action=action,remaining_cents=remaining))
    return result
