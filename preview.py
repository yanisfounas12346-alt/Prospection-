import os
from urllib.parse import urlsplit
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
HTML="""<!doctype html><html lang="fr"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex,nofollow"><title>France Clim — aperçu technique</title><style>body{font:18px system-ui;background:#eef5f7;color:#153342;max-width:740px;margin:60px auto;padding:24px}section{background:white;border-radius:16px;padding:24px;margin:16px 0}small{color:#536b75}</style><h1>France Clim</h1><p>Climatisation et chauffe-eau · Bouches-du-Rhône</p><section><h2>Installation et remplacement de climatisation</h2><p>Préparez votre projet de confort thermique.</p></section><section><h2>Installation et remplacement de chauffe-eau</h2><p>Étude de votre projet d'eau chaude sanitaire.</p></section><small>Aperçu technique non commercial. Aucun formulaire actif, aucune collecte de données, aucune réservation.</small></html>"""
class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        path=urlsplit(self.path).path
        if path not in ("/","/health","/robots.txt"):self.send_error(404);return
        body=("ok" if path=="/health" else "User-agent: *\nDisallow: /" if path=="/robots.txt" else HTML).encode()
        self.send_response(200);self.send_header("Content-Type","text/html; charset=utf-8" if path=="/" else "text/plain");self.send_header("X-Robots-Tag","noindex, nofollow");self.send_header("Content-Length",str(len(body)));self.end_headers();self.wfile.write(body)
if __name__=="__main__":ThreadingHTTPServer(("0.0.0.0",int(os.environ.get("PORT","8080"))),Handler).serve_forever()
