import os
import json
from traffic import Traffic, source
traffic=Traffic()
from urllib.parse import urlsplit, parse_qs, urlencode
from html import escape
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer

HTML="""<!doctype html><html lang="fr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex,nofollow"><title>France Clim Énergie | Climatisation et chauffe-eau dans le 13</title><style>
*{box-sizing:border-box}body{margin:0;font:17px/1.6 system-ui,sans-serif;color:#142f40;background:#f4f8fa}header,main,footer{max-width:1120px;margin:auto;padding:24px}header{display:flex;justify-content:space-between;align-items:center;gap:15px}.brand{font-size:26px;font-weight:850;letter-spacing:-1px}.brand span{color:#087d83}.notice{font-size:13px;color:#526b78}.hero{background:#123a4d;color:white;border-radius:26px;padding:clamp(24px,6vw,75px);margin-bottom:36px}.eyebrow{font-size:13px;text-transform:uppercase;letter-spacing:2px;color:#a8e7e2}h1{font-size:clamp(35px,5vw,62px);line-height:1.08;max-width:760px;margin:16px 0}h2{font-size:29px;line-height:1.2}h3{font-size:22px;line-height:1.25}.hero p{max-width:650px;color:#d9e9ef}.cta{display:inline-block;background:#a5eee0;color:#123a4d;text-decoration:none;padding:14px 22px;border-radius:10px;font-weight:750;margin:12px 0}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:18px}.card{background:white;border:1px solid #dfe9ed;border-radius:18px;padding:25px}.tag{color:#087d83;font-weight:750;font-size:13px}.section{margin:45px 0}details{background:white;padding:16px 20px;margin:10px 0;border-radius:10px}summary{cursor:pointer;font-weight:650}label{display:block;font-weight:650;margin-top:16px}select,button{font:inherit;padding:12px;width:100%;border-radius:8px;border:1px solid #aebfc7;background:white}button{background:#087d83;color:white;font-weight:700;border:0;margin-top:20px;cursor:pointer}footer{border-top:1px solid #dfe9ed;font-size:14px;color:#526b78}.demo{border-left:4px solid #087d83;padding:12px;background:#e3f3f2}a{color:inherit}@media(max-width:550px){header{display:block}main{padding:14px}}
.hero{position:relative;overflow:hidden;background:radial-gradient(ellipse at 95% 10%,#237d84 0,transparent 55%),linear-gradient(125deg,#0d293c,#123a4d);box-shadow:0 20px 50px #173a4d22}.hero h1{letter-spacing:-.045em}.card{box-shadow:0 7px 25px #173a4d09}.service-link{display:inline-block;color:#087d83;font-weight:750;margin-top:8px}.call{display:inline-block;border:1px solid #a5eee0;color:white;padding:13px 20px;border-radius:10px;text-decoration:none;font-weight:750}.local{padding:24px;border:1px solid #dfe9ed;border-radius:18px;background:#e6f4f3}.mobile-call{display:none}@media(max-width:650px){body{padding-bottom:80px}.mobile-call{display:block;position:fixed;bottom:0;left:0;right:0;background:#123a4d;color:white;text-align:center;padding:17px;font-weight:750;text-decoration:none;z-index:5}.hero .cta,.hero .call{display:block;text-align:center}.hero{border-radius:16px}}a:focus-visible,button:focus-visible,select:focus-visible{outline:3px solid #d18b27;outline-offset:3px}
</style></head><body><header><div class="brand">France<span> Clim Énergie</span></div><div class="notice">Bouches-du-Rhône · Aperçu technique</div></header><main><section class="hero"><div class="eyebrow">Confort thermique · Département 13</div><h1>Votre confort, été comme hiver.</h1><p>Installation et remplacement de climatisation et de chauffe-eau pour les particuliers dans les Bouches-du-Rhône.</p><p style="font-size:26px;font-weight:800;color:white">Installation de climatisation à partir de 1 400 €</p><p>Tarif de départ annoncé, sous réserve de configuration et de devis.</p><a class="cta" href="#projet">Préparer mon projet</a><a class="call" href="tel:+33683430120">Appeler le 06 83 43 01 20</a></section><section class="section"><h2>Nos prestations</h2><div class="grid"><article class="card"><span class="tag">CLIMATISATION</span><h3>Installation neuve</h3><p>Étudier la configuration du logement et le choix d'un équipement adapté.</p><a class="service-link" href="/?service=clim_neuve#projet">Préparer cette installation →</a></article><article class="card"><span class="tag">CLIMATISATION</span><h3>Remplacement</h3><p>Évaluer l'installation existante et les possibilités de remplacement.</p><a class="service-link" href="/?service=clim_remplacement#projet">Préparer ce remplacement →</a></article><article class="card"><span class="tag">EAU CHAUDE</span><h3>Installation de chauffe-eau</h3><p>Définir les besoins en eau chaude et les contraintes de pose.</p><a class="service-link" href="/?service=chauffe_eau_neuf#projet">Préparer cette installation →</a></article><article class="card"><span class="tag">EAU CHAUDE</span><h3>Remplacement de chauffe-eau</h3><p>Préparer le remplacement selon l'équipement actuel et le logement.</p><a class="service-link" href="/?service=chauffe_eau_remplacement#projet">Préparer ce remplacement →</a></article></div></section><section class="section"><h2>Votre projet en trois étapes</h2><div class="grid"><article class="card"><h3>01 · Votre besoin</h3><p>Précisez la prestation souhaitée.</p></article><article class="card"><h3>02 · Étude technique</h3><p>Vérifiez les contraintes et la faisabilité avec un professionnel.</p></article><article class="card"><h3>03 · Devis</h3><p>Obtenez une proposition adaptée après étude.</p></article></div></section><section class="section card" id="projet"><h2>Préparer une demande de devis</h2><p class="demo">Mode démonstration : aucun renseignement personnel demandé, aucun devis transmis.</p><form action="/projet" method="get"><label for="service">Votre prestation</label><select id="service" name="service"><option value="clim_neuve">Installation de climatisation</option><option value="clim_remplacement">Remplacement de climatisation</option><option value="chauffe_eau_neuf">Installation de chauffe-eau</option><option value="chauffe_eau_remplacement">Remplacement de chauffe-eau</option></select><label for="logement">Type de logement</label><select id="logement" name="logement"><option>Maison</option><option>Appartement</option><option>Autre</option></select><button>Voir les prochaines étapes</button></form></section><section class="section local"><h2>Votre projet dans les Bouches-du-Rhône</h2><p>Marseille, Aix-en-Provence, Arles, Salon-de-Provence, Martigues, Aubagne, La Ciotat, Maillane et les autres communes du 13. Disponibilité à confirmer par téléphone.</p></section><section class="section"><h2>Questions fréquentes</h2><details><summary>Intervenez-vous dans le département 13 ?</summary><p>Le projet France Clim cible les Bouches-du-Rhône. La disponibilité doit être confirmée pour chaque intervention.</p></details><details><summary>Quel est le prix d'une installation ?</summary><p>Il dépend notamment du matériel, du dimensionnement et des contraintes du logement. Une étude est nécessaire.</p></details><details><summary>Puis-je prendre rendez-vous ici ?</summary><p>Pas encore : cette version est un aperçu et ne transmet aucune demande.</p></details></section></main><footer>France Clim Énergie · Aperçu technique non commercial · Aucun suivi publicitaire ni collecte de coordonnées.</footer><a class="mobile-call" href="tel:+33683430120">Appeler France Clim Énergie · 06 83 43 01 20</a></body></html>"""
PROJECT="""<!doctype html><html lang="fr"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex,nofollow"><title>Votre projet | France Clim Énergie</title><style>body{font:18px/1.6 system-ui;background:#f4f8fa;color:#142f40;max-width:680px;margin:50px auto;padding:24px}main{background:white;padding:28px;border-radius:18px}a{color:#087d83}</style><main><h1>Votre projet : les prochaines étapes</h1><p>Préparez les informations suivantes pour une future étude :</p><ul><li>Surface et configuration du logement.</li><li>Équipement existant, le cas échéant.</li><li>Contraintes d'installation et délai souhaité.</li></ul><p>Cette démonstration ne transmet aucune demande et ne confirme aucun rendez-vous.</p><a href="/">Retour à France Clim Énergie</a></main></html>"""
SERVICES={
    "clim_neuve":("Installation de climatisation","Surface à climatiser, nombre de pièces, emplacement possible du groupe extérieur."),
    "clim_remplacement":("Remplacement de climatisation","Référence de l'appareil actuel, âge, symptômes et accès au groupe extérieur."),
    "chauffe_eau_neuf":("Installation de chauffe-eau","Nombre d'occupants, espace disponible, arrivée d'eau et alimentation électrique."),
    "chauffe_eau_remplacement":("Remplacement de chauffe-eau","Volume et type du ballon actuel, dimensions, accès et état de l'installation.")
}
def render_page(path,query,channel):
    try:q=parse_qs(query,max_num_fields=20)
    except ValueError:q={}
    service=q.get("service",[""])[0]
    if path=="/":
        page=HTML.replace('<form action="/projet" method="get">','<form action="/projet" method="get"><input type="hidden" name="source" value="'+channel+'">')
        for s in SERVICES:
            page=page.replace('href="/?service='+s+'#projet"','href="/?'+urlencode({"service":s,"source":channel})+'#projet"')
        if service in SERVICES:page=page.replace('<option value="'+service+'">','<option value="'+service+'" selected>')
        return page
    page=PROJECT
    if service in SERVICES:
        title,check=SERVICES[service]
        page=page.replace("Votre projet : les prochaines étapes",escape(title)).replace("<ul>","<p><strong>À préparer :</strong> "+escape(check)+"</p><ul>")
    return page.replace('<a href="/">Retour','<p><a href="tel:+33683430120">Appeler le 06 83 43 01 20 pour discuter de votre projet</a></p><a href="/">Retour')
class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args):pass
    def do_GET(self):
        path=urlsplit(self.path).path
        if path=="/stats":
            body=json.dumps(traffic.report()).encode()
            self.send_response(200)
            self.send_header("Content-Type","application/json")
            self.send_header("Cache-Control","no-store")
            self.send_header("X-Robots-Tag","noindex, nofollow")
            self.send_header("Content-Length",str(len(body)))
            self.end_headers();self.wfile.write(body);return
        traffic.record(self.path)
        if path not in ("/","/projet","/health","/robots.txt"):self.send_error(404);return
        try:channel=source(self.path)
        except ValueError:channel="direct"
        body=(render_page(path,urlsplit(self.path).query,channel) if path in ("/","/projet") else "ok" if path=="/health" else "User-agent: *\nDisallow: /").encode()
        self.send_response(200)
        self.send_header("Content-Type","text/html; charset=utf-8" if path in ("/","/projet") else "text/plain")
        self.send_header("X-Robots-Tag","noindex, nofollow")
        self.send_header("Content-Security-Policy","default-src 'none'; style-src 'unsafe-inline'; form-action 'self'; frame-ancestors 'none'")
        self.send_header("X-Content-Type-Options","nosniff")
        self.send_header("Content-Length",str(len(body)));self.end_headers();self.wfile.write(body)
if __name__=="__main__":ThreadingHTTPServer(("0.0.0.0",int(os.environ.get("PORT","8080"))),Handler).serve_forever()
