"""Read-only IMAP intake for explicitly requested, structured leads in a dedicated folder."""
import os, ssl, imaplib, email, json, hashlib, time, re
from email import policy
from brain import SERVICES
from intake import normalize_contact

def parse_message(raw):
    msg=email.message_from_bytes(raw,policy=policy.default)
    if msg.get("Subject","").strip()!="France Clim - Demande de devis":return None
    body=msg.get_body(preferencelist=("plain",))
    if body is None:return None
    text=body.get_content()
    if not isinstance(text,str) or len(text)>8000:return None
    fields={}
    for line in text.splitlines():
        key,sep,value=line.partition(":")
        if sep and key.strip() in ("postal","service","contact","urgency","consent"):
            key=key.strip()
            if key in fields:return None
            fields[key]=value.strip()
    if fields.get("consent")!="yes" or fields.get("service") not in SERVICES:return None
    if not re.fullmatch(r"13[0-9]{3}",fields.get("postal","")):return None
    try:
        urgency=int(fields.get("urgency","1"))
        if urgency not in (1,2,3):return None
        contact=normalize_contact(fields.get("contact",""))
    except (ValueError,TypeError):return None
    return dict(postal=fields["postal"],service=fields["service"],contact=contact,urgency=urgency,consent=True,channel="plateformes")

class MailRadar:
    def __init__(self,brain):
        self.brain=brain
        self.host=os.environ.get("HYPERBRAIN_IMAP_HOST","")
        self.user=os.environ.get("HYPERBRAIN_IMAP_USER","")
        self.password=os.environ.get("HYPERBRAIN_IMAP_PASSWORD","")
        self.folder=os.environ.get("HYPERBRAIN_IMAP_FOLDER","")
        self.last=0;self.count=0;self.error="";self.review=0
    def ready(self):
        return bool(self.host and self.user and self.password and self.folder and self.folder.upper()!="INBOX")
    def cycle(self):
        if not self.ready() or (self.last and time.monotonic()-self.last<300):return
        self.last=time.monotonic()
        client=None
        try:
            client=imaplib.IMAP4_SSL(self.host,993,ssl_context=ssl.create_default_context(),timeout=15)
            client.login(self.user,self.password)
            status,_=client.select(self.folder,readonly=True)
            if status!="OK":raise RuntimeError("Dossier IMAP inaccessible")
            uidvalidity=client.response("UIDVALIDITY")[1]
            if not uidvalidity or not uidvalidity[0]:raise RuntimeError("UIDVALIDITY indisponible")
            scope=hashlib.sha256((self.host+"|"+self.user+"|"+self.folder+"|"+repr(uidvalidity[0])).encode()).hexdigest()
            with self.brain.tx() as c:
                c.execute("CREATE TABLE IF NOT EXISTS mail_seen(scope TEXT, uid INTEGER, PRIMARY KEY(scope,uid))")
                seen={r[0] for r in c.execute("SELECT uid FROM mail_seen WHERE scope=?",(scope,))}
            status,data=client.uid("search",None,"ALL")
            if status!="OK":raise RuntimeError("Recherche IMAP impossible")
            uids=[int(x) for x in data[0].split() if x.isdigit()]
            for uid in [x for x in sorted(uids) if x not in seen][:30]:
                status,parts=client.uid("fetch",str(uid),"(RFC822.SIZE BODY.PEEK[]<0.65536>)")
                if status!="OK":continue
                raw=next((x[1] for x in parts if isinstance(x,tuple)),None)
                if raw is None:continue
                try:data=parse_message(raw) if len(raw)<65536 else None
                except (ValueError,TypeError,UnicodeError):data=None
                if data:
                    external=hashlib.sha256(("mail|"+scope+"|"+str(uid)).encode()).hexdigest()[:32]
                    if self.brain.import_gateway(external,data):self.count+=1
                else:self.review+=1
                with self.brain.tx() as c:
                    c.execute("INSERT OR IGNORE INTO mail_seen VALUES(?,?)",(scope,uid))
                    self.brain.event(c,"mail_intake",{"accepted":bool(data),"uid":uid})
            self.error=""
        except Exception as exc:
            self.error=type(exc).__name__+": connexion ou lecture IMAP impossible"
        finally:
            if client:
                try:client.logout()
                except Exception:pass
