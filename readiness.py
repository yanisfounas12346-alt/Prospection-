"""Operational gates, based on actual configuration and observed evidence."""
from pathlib import Path
import json
def report(pilot,snapshot):
    gateway=pilot.sync.ready()
    mail=pilot.mail.ready()
    ads=pilot.ads.ready()
    ad_data=pilot.ads.report()
    closed=sum(x["won"]+x["lost"] for x in snapshot["channels"])
    won=sum(x["won"] for x in snapshot["channels"])
    costs=sum(x["cost"] for x in snapshot["channels"])
    margin=sum(x["margin"] for x in snapshot["channels"])
    return dict(gates=[
        {"name":"Réception Internet","state":"configuré, non vérifié" if gateway else "non configuré"},
        {"name":"Réception e-mail","state":"configuré, non vérifié" if mail else "non configuré"},
        {"name":"Google Ads","state":"lecture constatée" if ads and ad_data.get("timestamp") and not pilot.ads.error else "configuration ou vérification nécessaire"},
        {"name":"Diffusion payante","state":"non implémentée"},
        {"name":"Confirmation des rendez-vous","state":"non implémentée"}],
        won=won,closed=closed,recorded_costs=costs,recorded_margin=margin,
        observed_net=margin-costs,profitability="non démontrée" if not won or not costs else "résultat enregistré, attribution à vérifier",
        spending_enabled=False)
