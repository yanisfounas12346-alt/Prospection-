"""Local autonomous preparation worker. Never publishes or spends money."""
import threading, json, hashlib, csv, io
from datetime import datetime, timezone
from pathlib import Path
from html import escape
from radar import Radar
from search_campaign import draft as search_draft, csv_text as search_csv
from site_monitor import SiteMonitor
from readiness import report as readiness_report
from neural import Neural
from executor import Executor
from evolution import Evolution
from ads_reader import AdsReader
from sync import Sync
from mail_radar import MailRadar
from performance import decisions
from strategy import Strategist
import os

CITIES=("Marseille","Aix-en-Provence","Aubagne","Arles","Martigues","Istres","Salon-de-Provence","Vitrolles","Marignane","La Ciotat","Miramas","Gardanne","Châteaurenard","Allauch","Fos-sur-Mer")
OFFERS={"clim_neuve":"Installation de climatisation","clim_remplacement":"Remplacement de climatisation","chauffe_eau_neuf":"Installation de chauffe-eau","chauffe_eau_remplacement":"Remplacement de chauffe-eau"}

class Pilot:
    def __init__(self,brain,root,interval=60):
        self.brain=brain
        self.root=Path(root)
        self.interval=interval
        self.lock=threading.Lock()
        self.stop_event=threading.Event()
        self.thread=None
        self.error=""
        self.radar=Radar(self.root)
        self.site=SiteMonitor(self.root)
        self.neural=Neural(self.root)
        self.executor=Executor(brain,self.root/'actions')
        self.evolution=Evolution(self.root)
        self.ads=AdsReader(self.root)
        self.sync=Sync(brain)
        self.mail=MailRadar(brain)
        self.strategist=Strategist(self.root,os.environ.get('HYPERBRAIN_MODEL',''))
    def running(self):
        return self.thread is not None and self.thread.is_alive()
    def start(self):
        with self.lock:
            if self.running(): return
            self.stop_event.clear()
            self.thread=threading.Thread(target=self.loop,daemon=True)
            self.thread.start()
    def stop(self):
        self.stop_event.set()
    def loop(self):
        while not self.stop_event.is_set():
            try:
                self.sync.cycle()
                if not self.stop_event.is_set(): self.mail.cycle()
                if not self.stop_event.is_set(): self.ads.cycle()
                if not self.stop_event.is_set(): self.site.cycle()
                self.radar.refresh()
                if not self.stop_event.is_set(): self.cycle()
                self.error=""
            except Exception as exc:
                self.error=str(exc)
            self.stop_event.wait(self.interval)
    def write(self,path,content):
        tmp=path.with_suffix(path.suffix+".tmp")
        tmp.write_text(content,encoding="utf-8")
        tmp.replace(path)
    def cycle(self):
        self.root.mkdir(parents=True,exist_ok=True)
        campaign=search_draft()
        self.write(self.root/"search_campaign.json",json.dumps(campaign,ensure_ascii=False,indent=2))
        self.write(self.root/"search_keywords.csv",search_csv(campaign))
        s=self.brain.snapshot()
        plan=self.brain.plan()
        self.neural.cycle(s['leads'])
        self.evolution.cycle(s)
        pages=[]
        ads=[]
        radar=self.radar.report()
        cities=tuple(x['city'] for x in radar.get('ranking',[])) or CITIES
        strategies=self.strategist.generate(cities,s)
        self.executor.enqueue(strategies['strategies'])
        self.executor.cycle()
        for city in cities:
            for service,label in OFFERS.items():
                key=hashlib.sha256((city+service).encode()).hexdigest()[:12]
                title=f"{label} à {city}"
                html=f"""<!doctype html><html lang="fr"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><meta name="robots" content="noindex"><title>{escape(title)}</title><style>body{{font:18px system-ui;max-width:740px;margin:50px auto;padding:20px}}section{{background:#eef6fa;padding:24px;border-radius:12px}}</style><h1>{escape(title)}</h1><p>France Clim — Bouches-du-Rhône</p><section><h2>Préparez votre projet</h2><p>Indiquez le type de logement, la configuration existante, la capacité souhaitée et vos disponibilités. Un professionnel devra confirmer la faisabilité et le prix.</p><p>Contact professionnel à configurer avant publication.</p></section><p>Brouillon non publié.</p></html>"""
                self.write(self.root/(key+".html"),html)
                pages.append({"file":key+".html","title":title,"city":city,"service":service})
                ads.append([city,service,title,"Demandez un devis pour votre projet. Étude de faisabilité avant installation.",f"{label} {city}","draft"])
        buf=io.StringIO()
        w=csv.writer(buf);w.writerow(["ville","prestation","titre_brouillon","description","mot_cle","statut"]);w.writerows(ads)
        self.write(self.root/"campaigns.csv",buf.getvalue())
        report={"mode":"preparation_locale","timestamp":datetime.now(timezone.utc).isoformat(),"plan":plan,"pages":pages,"campaign_count":len(ads),"territory_count":len(cities),"strategy_count":len(strategies["strategies"]),"paid_actions":0,"published_pages":0}
        self.write(self.root/"performance.json",json.dumps(decisions(s),ensure_ascii=False,indent=2))
        self.write(self.root/"readiness.json",json.dumps(readiness_report(self,s),ensure_ascii=False,indent=2))
        self.write(self.root/"report.json",json.dumps(report,ensure_ascii=False,indent=2))
        with self.brain.tx() as c:
            self.brain.event(c,"pilot_cycle",{"pages":len(pages),"ads":len(ads),"channel":plan["channel"],"suggested_cents":plan["suggested_cents"],"mode":"draft"})
        return report
    def report(self):
        try:return json.loads((self.root/"report.json").read_text(encoding="utf-8"))
        except (OSError,ValueError):return {}
