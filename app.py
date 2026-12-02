from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlsplit
from html import escape
from pathlib import Path
import secrets, hmac, json, os
from intake import receive, authorized, landing
from performance import record_costs, decisions
from readiness import report as readiness_report
from decimal import Decimal, InvalidOperation
from pilot import Pilot
from brain import Brain, CHANNELS, SERVICES
from calls import Calls, SOURCES

brain=Brain(str(Path(__file__).with_name("hyperbrain.db")))
calls=Calls(brain)
token=secrets.token_urlsafe(32)
pilot=Pilot(brain,Path(__file__).with_name("generated"))
def euros(n): return f"{n/100:.2f} €"
def options(values): return "".join(f'<option value="{escape(x)}">{escape(x.replace("_"," "))}</option>' for x in values)
def form(action,body):
    return f'<form method="post" action="/{action}"><input type="hidden" name="csrf" value="{token}">{body}<button>{ {"start":"Démarrer le cerveau","stop":"Arrêter le cerveau"}.get(action,"Valider") }</button></form>'
def page(message=""):
    cr=calls.report()
    call_form=form("call_add",f'<select name="channel">{options(SOURCES)}</select><select name="service">{options((*SERVICES,"unknown"))}</select><p>Enregistrer un appel réellement reçu, sans nom ni numéro client.</p>')
    call_rows="".join(f'<tr><td>{x["id"]}</td><td>{escape(x["channel"])}</td><td>{escape(x["service"])}</td><td>{escape(x["stage"])}</td></tr>' for x in cr["rows"][:50])
    call_stats="".join(f'<tr><td>{escape(x["channel"])}</td><td>{x["calls"]}</td><td>{x["qualified_active"]}</td><td>{x["quotes_active"]}</td><td>{x["won"]}</td><td>{x["lost"]}</td><td>{euros(x["margin"])}</td></tr>' for x in cr["channels"])
    call_update=form("call_update",\'<input type="number" name="id" placeholder="ID appel" required><select name="stage"><option value="qualified">Qualifié</option><option value="quote">Devis réalisé</option><option value="won">Signé</option><option value="lost">Perdu</option></select><input name="margin" type="number" step="0.01" value="0" placeholder="Marge EUR">\')
    s=brain.snapshot()
    p=brain.plan()
    rows="".join(f'<tr><td>{escape(x["channel"])}</td><td>{x["won"]}</td><td>{x["lost"]}</td><td>{euros(x["cost"])}</td><td>{euros(x["margin"]-x["cost"])}</td></tr>' for x in s["channels"])
    leads="".join(f'<article>#{x["id"]} · {escape(x["postal"])} · {escape(x["service"])} · {escape(x["contact"])} · {escape(x["status"])}</article>' for x in s["leads"])
    budget=form("budget",'<label>Budget total en euros <input type="number" step="0.01" min="0" name="euros" required></label>')
    report=pilot.report()
    controls=form("stop" if pilot.running() else "start","<p>"+("Pilote en activité" if pilot.running() else "Pilote arrêté")+"</p>")
    radar=pilot.radar.report()
    radar_rows="".join(f'<tr><td>{escape(x["city"])}</td><td>{x["population"]}</td><td>{x["temperature_max"] if x["temperature_max"] is not None else "—"}</td><td>{x["clim_score"]}</td><td>{x["chauffe_eau_score"]}</td></tr>' for x in radar.get("ranking",[])[:20])
    strategies=pilot.strategist.report()
    strategy_rows="".join(f'<tr><td>{escape(x["city"])}</td><td>{escape(x["service"])}</td><td>{escape(x["channel"])}</td><td>{escape(x["angle"])}</td><td>{euros(x["proposed_cents"])}</td></tr>' for x in strategies.get("strategies",[])+strategies.get("llm",[]))
    perf_rows="".join(f'<tr><td>{escape(x["channel"])}</td><td>{x["closed"]}</td><td>{euros(x["net"])}</td><td>{euros(x["cpa_cents"]) if x["cpa_cents"] is not None else "—"}</td><td>{escape({"stop_budget":"Budget épuisé","collect_data":"Collecter des résultats","review_pause":"Envisager une suspension","review_scale":"Envisager un renforcement","hold":"Maintenir"}[x["action"]])}</td></tr>' for x in decisions(s))
    costs=form("costs",'<p>CSV de dépenses réellement constatées (EUR), référence unique par ligne. Ne pas importer une dépense déjà comptabilisée.</p><textarea name="csv" rows="5" cols="55" required placeholder="reference,date,channel,cost_eur"></textarea>')
    neural=pilot.neural.report()
    neural_scores="".join(f'<li>Demande #{int(x["id"])} : score {x["score"]:.3f}</li>' for x in neural.get("scores",[])[:20])
    evo=pilot.evolution.report()
    ads=pilot.ads.report()
    evo_rows="".join(f'<li>{escape(x["channel"])} : {euros(x["cents"])}</li>' for x in evo.get("allocations",[]))
    action_rows="".join(f'<tr><td>{escape(x["city"])}</td><td>{escape(x["channel"])}</td><td>{escape(x["state"])}</td><td>{euros(x["proposed_cents"])}</td><td>{form("cancel_action", "<input type=hidden name=id value="+x["id"]+">") if x["state"]!="cancelled" else ""}</td></tr>' for x in pilot.executor.list())
    appt_rows="".join(f'<li>#{x["lead_id"]} · {escape(x["postal"])} · {escape(x["preference"] or "Sans préférence")} · {escape(x["slot"] or "À planifier")}</li>' for x in brain.appointments())
    appointment_form=form("schedule",'<input type="number" name="id" placeholder="ID demande" required><input name="slot" placeholder="2026-12-10T14:00:00+01:00" required>')
    site=pilot.site.report()
    site_rows="".join(f'<tr><td>{escape(c)}</td><td>{int(x["page_requests"])}</td><td>{int(x["project_requests"])}</td><td>{int(x["call_intents"])}</td></tr>' for c,x in site.get("channels",{}).items())
    ready=readiness_report(pilot,s)
    gates="".join(f'<li>{escape(x["name"])} : {escape(x["state"])}</li>' for x in ready["gates"])
    journal="".join(f'<p>{escape(x["stamp"])} · {escape(x["kind"])} · {escape(x["detail"])}</p>' for x in s["events"])
    lead=form("lead",f'<input name="postal" placeholder="Code postal" required><select name="service">{options(SERVICES)}</select><input name="contact" placeholder="Contact" required><select name="channel">{options(CHANNELS)}</select><select name="urgency"><option value="1">Normal</option><option value="2">Rapide</option><option value="3">Urgent</option></select><label><input type="checkbox" name="consent" required> Contact demandé par le particulier</label>')
    outcome=form("outcome",'<input type="number" name="id" placeholder="ID prospect" required><select name="status"><option value="qualified">Qualifié</option><option value="won">Signé</option><option value="lost">Perdu</option></select><input type="number" name="margin" value="0" placeholder="Marge en centimes">')
    return f"""<!doctype html><html lang="fr"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>HyperBrain Acquisition</title><style>body{{font:16px system-ui;background:#101827;color:#e5edf6;max-width:1000px;margin:40px auto;padding:16px}}section{{background:#1d293b;padding:20px;margin:16px 0;border-radius:12px}}input,select,button{{padding:10px;margin:5px;border-radius:6px;border:1px solid #718096}}button{{background:#5eead4;color:#10242b;font-weight:bold}}table{{width:100%;text-align:left}}td,th{{padding:8px}}small{{color:#a7bacd}}</style><h1>HyperBrain · France Clim</h1><p>Acquisition locale — Bouches-du-Rhône</p><p><strong>{escape(message)}</strong></p><section><h2>Appels entrants réels — V0.17</h2>{call_form}<table><tr><th>Source</th><th>Appels</th><th>Qualifiés en cours</th><th>Devis en cours</th><th>Signés</th><th>Perdus</th><th>Marge</th></tr>{call_stats}</table>{call_update}<table><tr><th>ID</th><th>Source</th><th>Prestation</th><th>État</th></tr>{call_rows}</table><small>Appels déclarés par toi, indépendants des clics et des anciens prospects. Aucune identité client enregistrée.</small></section><section><h2>État opérationnel V0.17</h2><ul>{gates}</ul><p>Chantiers signés enregistrés : {ready["won"]} · dépenses enregistrées : {euros(ready["recorded_costs"])}</p><p>Rentabilité : {escape(ready["profitability"])}</p><p>Aucune dépense automatique autorisée par le logiciel.</p></section><section><h2>Capital disponible : {euros(s["cap"]-s["used"])}</h2><p>Engagements : {euros(s["used"])}</p>{budget}</section><section><h2>Pilote autonome V0.14</h2>{controls}<p>Brouillons locaux : {len(report.get("pages",[]))} pages · {report.get("campaign_count",0)} annonces</p><p>Publication et dépenses réelles : désactivées.</p><p>{escape(pilot.error)}</p><p>Dossier generated/ : pages HTML, campagnes CSV et rapport JSON.</p></section><section><h2>Activité du site public</h2><p>Dernière lecture : {escape(site.get("timestamp","aucune"))} · {escape(pilot.site.error)}</p><p>{ "Réinitialisation possible des compteurs" if site.get("possible_reset") else "" }</p><table><tr><th>Canal</th><th>Pages</th><th>Projets</th><th>Intentions appel</th></tr>{site_rows}</table><small>Compteurs temporaires, non uniques, non vérifiés commercialement. Aucun prospect ni chantier déduit.</small></section><section><h2>Radar 13 — données publiques</h2><p>{radar.get("communes",0)} communes · météo disponible pour {radar.get("weather_count",0)} communes</p><p>{escape(pilot.radar.error or radar.get("weather_error",""))}</p><small>Dernière collecte : {escape(radar.get("timestamp","aucune"))}. Scores heuristiques, pas de prospects détectés.</small><table><tr><th>Commune</th><th>Population</th><th>Max °C (3 jours)</th><th>Clim</th><th>Chauffe-eau</th></tr>{radar_rows}</table></section><section><h2>Laboratoire de stratégies V0.4</h2><p>Mode : {escape(strategies.get("mode","en attente"))}</p><p>{escape(strategies.get("error",""))}</p><small>Propositions uniquement, non validées et non diffusées.</small><table><tr><th>Ville</th><th>Service</th><th>Canal</th><th>Angle</th><th>Budget proposé</th></tr>{strategy_rows}</table></section><section><h2>File d’actions V0.11</h2><p>Préparation locale automatique uniquement. Aucun engagement financier.</p><table><tr><th>Ville</th><th>Canal</th><th>État</th><th>Budget envisagé</th><th>Annuler</th></tr>{action_rows}</table></section><section><h2>Décision adaptative</h2><p>Canal suggéré : {escape(p["channel"])} · test proposé : {euros(p["suggested_cents"])}</p><small>Recommandation uniquement. Aucun paiement ni campagne exécuté.</small></section><section><h2>Évolution génétique V0.10</h2><p>Population : {evo.get("population",0)} · générations : {evo.get("generations",0)}</p><ul>{evo_rows}</ul><small>Optimisation simulée sur une fonction heuristique, pas un rendement réel.</small></section><section><h2>Google Ads — lecture seule</h2><p>{"Configuré" if pilot.ads.ready() else "Non configuré"} · coût observé sur 30 jours : {euros(ads["total_cost_micros"]/10000) if "total_cost_micros" in ads else "—"}</p><p>{escape(pilot.ads.error)}</p><small>Coût affiché séparément, non rapproché du budget local. Aucune campagne modifiée.</small></section><section><h2>Réseau neuronal V0.8</h2><p>Mode : {escape(neural.get("mode","en attente"))} · dossiers clos : {neural.get("closed",0)}</p><p>Erreur de Brier test : {neural.get("test_brier","—")} · référence : {neural.get("baseline_brier","—")}</p><small>Scores expérimentaux. Aucune exclusion de prospect ni dépense automatique. Minimum 80 dossiers clos.</small><ul>{neural_scores}</ul></section><section><h2>Optimisation publicitaire V0.7</h2><p>Décisions indicatives par canal, aucune modification de campagne réelle.</p><table><tr><th>Canal</th><th>Dossiers clos</th><th>Marge nette acquisition</th><th>Coût par chantier</th><th>Décision</th></tr>{perf_rows}</table>{costs}</section><section><h2>Performance réelle enregistrée</h2><table><tr><th>Canal</th><th>Signés</th><th>Perdus</th><th>Coût</th><th>Marge - coût</th></tr>{rows}</table></section><section><h2>Acquisition entrante V0.6</h2><p><a style="color:#5eead4" href="/devis">Ouvrir le formulaire client local</a></p><p>Réception API : {"configurée" if len(os.environ.get("HYPERBRAIN_INGEST_KEY",""))>=32 else "désactivée"}. Passerelle externe : {'configurée' if pilot.sync.ready() else 'non configurée'} · demandes synchronisées : {pilot.sync.count}.</p><p>{escape(pilot.sync.error)}</p></section><section><h2>Radar e-mail V0.9</h2><p>Connexion : {"configurée" if pilot.mail.ready() else "non configurée"} · imports traités : {pilot.mail.count} · messages non conformes : {pilot.mail.review}</p><p>{escape(pilot.mail.error)}</p><small>Lecture seule du dossier dédié. Aucun envoi automatique.</small></section><section><h2>Nouvelle demande entrante</h2>{lead}</section><section><h2>Rendez-vous V0.12</h2><p>Propositions internes de rappel de 30 minutes. Aucun créneau confirmé au client ni synchronisé avec un agenda externe.</p><ul>{appt_rows}</ul>{appointment_form}</section><section><h2>Retour commercial</h2>{outcome}{leads}</section><section><h2>Journal des actions</h2>{journal}</section></html>"""
class Handler(BaseHTTPRequestHandler):
    def send_page(self,msg="",status=200):
        self.send_html(page(msg),status)
    def send_html(self,html,status=200):
        b=html.encode()
        self.send_response(status)
        self.send_header("Content-Type","text/html; charset=utf-8")
        self.send_header("Cache-Control","no-store")
        self.send_header("Content-Security-Policy","default-src 'none'; style-src 'unsafe-inline'; form-action 'self'; frame-ancestors 'none'")
        self.send_header("Content-Length",str(len(b)))
        self.end_headers()
        self.wfile.write(b)
    def valid_host(self):
        return self.headers.get("Host") in ("127.0.0.1:8765","localhost:8765")
    def do_GET(self):
        if not self.valid_host(): self.send_error(403); return
        u=urlsplit(self.path)
        if u.path=="/devis":
            channel=parse_qs(u.query).get("channel",["seo_local"])[0]
            self.send_html(landing(token,channel)); return
        if u.path!="/": self.send_error(404); return
        self.send_page()
    def do_POST(self):
        if not self.valid_host(): self.send_error(403); return
        try:
            n=int(self.headers.get("Content-Length","0"))
            if not 0<n<=125000: raise ValueError("Requête invalide")
            raw=self.rfile.read(n)
            if self.path=="/api/leads":
                if not authorized(self.headers.get("Authorization",""),os.environ.get("HYPERBRAIN_INGEST_KEY","")): self.send_error(403); return
                i=receive(brain,json.loads(raw))
                body=json.dumps({"id":i,"status":"received"}).encode()
                self.send_response(201); self.send_header("Content-Type","application/json"); self.send_header("Cache-Control","no-store"); self.send_header("Content-Length",str(len(body))); self.end_headers(); self.wfile.write(body); return
            f={k:v[0] for k,v in parse_qs(raw.decode(),max_num_fields=20).items()}
            if not hmac.compare_digest(f.get("csrf",""),token): self.send_error(403); return
            if self.path=="/request":
                receive(brain,{**f,"consent":f.get("consent")=="on"})
                self.send_html(landing(token,f.get("channel","seo_local"),"Votre demande a été enregistrée.")); return
            if self.path=="/budget":
                amount=Decimal(f["euros"])*100
                if not amount.is_finite() or amount!=amount.to_integral_value() or not 0<=amount<=100000000: raise ValueError("Budget invalide")
                brain.set_budget(int(amount))
            elif self.path=="/call_add": calls.add(f["channel"],f["service"])
            elif self.path=="/call_update":
                amount=Decimal(f["margin"])*100
                if not amount.is_finite() or amount!=amount.to_integral_value() or abs(amount)>100000000:raise ValueError("Marge invalide")
                calls.advance(int(f["id"]),f["stage"],int(amount))
            elif self.path=="/cancel_action": pilot.executor.cancel(f["id"])
            elif self.path=="/schedule": brain.schedule(int(f["id"]),f["slot"])
            elif self.path=="/costs": record_costs(brain,f["csv"])
            elif self.path=="/start": pilot.start()
            elif self.path=="/stop": pilot.stop()
            elif self.path=="/lead": brain.lead(f["postal"],f["service"],f["contact"],int(f["urgency"]),f["channel"],f.get("consent")=="on")
            elif self.path=="/outcome": brain.outcome(int(f["id"]),f["status"],int(f["margin"]))
            else: self.send_error(404); return
            self.send_response(303); self.send_header("Location","/"); self.end_headers()
        except (ValueError,KeyError,InvalidOperation,TypeError) as e:
            if self.path=="/request": self.send_html(landing(token,message="Demande invalide ou déjà enregistrée."),400)
            elif self.path=="/api/leads": self.send_error(400,"Invalid or duplicate lead")
            else: self.send_page(str(e),400)
if __name__=="__main__":
    print("HyperBrain : http://127.0.0.1:8765")
    ThreadingHTTPServer(("127.0.0.1",8765),Handler).serve_forever()
