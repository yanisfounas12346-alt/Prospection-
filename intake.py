"""Local landing page and authenticated lead ingestion. Not a public web server."""
import re, json, hmac
from html import escape
from brain import SERVICES, CHANNELS

LABELS=dict(zip(SERVICES,("Pose de climatisation","Remplacement de climatisation","Pose de chauffe-eau","Remplacement de chauffe-eau")))
def normalize_contact(value):
    value=str(value).strip()
    if re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+",value) and len(value)<=254:return value.lower()
    phone=re.sub(r"[ .()\-]","",value)
    if re.fullmatch(r"(?:0[1-9]\d{8}|\+33[1-9]\d{8})",phone):
        return "+33"+phone[1:] if phone.startswith("0") else phone
    raise ValueError("Adresse e-mail ou téléphone français invalide")
def availability(value):
    if value not in ("","morning","afternoon","evening"):raise ValueError("Disponibilité invalide")
    return value

def receive(brain,data):
    if not isinstance(data,dict):raise ValueError("Objet JSON attendu")
    if data.get("consent") is not True:raise ValueError("Demande de contact obligatoire")
    if data.get("company_website"):raise ValueError("Demande rejetée")
    return brain.lead(data["postal"],data["service"],normalize_contact(data["contact"]),int(data.get("urgency",1)),data.get("channel","seo_local"),True,availability(data.get("availability","")))
def authorized(header,key):
    return bool(key and len(key)>=32 and hmac.compare_digest(str(header),"Bearer "+key))
def landing(token,channel="seo_local",message=""):
    if channel not in CHANNELS:channel="seo_local"
    options="".join(f'<option value="{k}">{escape(v)}</option>' for k,v in LABELS.items())
    return f"""<!doctype html><html lang="fr"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex"><title>France Clim – Demande de devis</title><style>body{{font:18px system-ui;background:#eef4f7;color:#142738;max-width:680px;margin:40px auto;padding:20px}}form{{background:white;padding:25px;border-radius:16px}}label{{display:block;margin:14px 0}}input,select,button{{font:inherit;padding:10px;max-width:100%;box-sizing:border-box}}button{{background:#075e69;color:white;border:0;border-radius:8px}}small{{display:block}}</style><h1>Votre projet de climatisation ou chauffe-eau</h1><p>France Clim · Bouches-du-Rhône</p><p>Demandez à être recontacté pour étudier votre installation ou remplacement.</p><p>{escape(message)}</p><form method="post" action="/request"><input type="hidden" name="csrf" value="{escape(token)}"><input type="hidden" name="channel" value="{escape(channel)}"><label>Prestation<br><select name="service">{options}</select></label><label>Code postal<br><input name="postal" pattern="13[0-9]{{3}}" required></label><label>Téléphone ou e-mail<br><input name="contact" maxlength="254" required></label><label>Délai souhaité<br><select name="urgency"><option value="1">Projet à étudier</option><option value="2">Rapidement</option><option value="3">Urgent</option></select></label><label>Disponibilité pour un rappel<br><select name="availability"><option value="">Sans préférence</option><option value="morning">Matin</option><option value="afternoon">Après-midi</option><option value="evening">Fin de journée</option></select></label><div hidden><input name="company_website" tabindex="-1" autocomplete="off"></div><label><input type="checkbox" name="consent" required> Je demande à être contacté au sujet de ce projet.</label><small>Prototype local. Les coordonnées sont enregistrées dans la base locale pour traiter la demande. Aucun devis ni rendez-vous n'est confirmé par ce formulaire.</small><p><button>Envoyer ma demande</button></p></form></html>"""
