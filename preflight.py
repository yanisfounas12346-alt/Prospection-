"""Local deployment readiness check; no network writes or costs."""
import os, sys, importlib.util
from urllib.parse import urlsplit
from pathlib import Path
import tempfile
from brain import Brain
from gateway import Queue
from intake import receive
def check():
    with tempfile.TemporaryDirectory() as tmp:
        b=Brain(str(Path(tmp)/"brain.db"))
        q=Queue(str(Path(tmp)/"queue.db"))
        i=q.submit(dict(postal="13001",service="clim_neuve",contact="test@example.invalid",consent=True,availability="morning"))
        row=q.pending()[0]
        assert b.import_gateway(i,row["data"])
        assert not b.import_gateway(i,row["data"])
        assert len(b.snapshot()["leads"])==1
        assert b.appointments()[0]["preference"]=="morning"
        q.ack(i)
        assert not q.pending()
    print("OK: parcours local de test (aucun prospect réel enregistré)")
    url=urlsplit(os.environ.get("HYPERBRAIN_GATEWAY_URL",""))
    checks={"URL HTTPS":url.scheme=="https" and bool(url.hostname) and not url.username and not url.password and not url.query and not url.fragment,
            "Clé passerelle":len(os.environ.get("HYPERBRAIN_GATEWAY_KEY",""))>=32,
            "Identité légale (serveur)":bool(os.environ.get("FRANCE_CLIM_IDENTITY")),
            "Confidentialité (serveur)":bool(os.environ.get("FRANCE_CLIM_PRIVACY"))}
    for name,ok in checks.items():print(("OK" if ok else "À CONFIGURER")+": "+name)
    print("Le contrôle ne prouve pas que le service est déployé ni accessible.")
if __name__=="__main__":check()
