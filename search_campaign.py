"""Draft search acquisition campaign, never uploads or spends."""
import csv,io,json
from traffic import BASE
GROUPS={
 "clim_neuve":(["installateur climatisation","devis installation climatisation","pose climatisation"],["Installation Climatisation","Climatisation dès 1 400 €","France Clim Énergie"]),
 "clim_remplacement":(["remplacement climatisation","changer climatisation","devis remplacement clim"],["Remplacement Climatisation","Votre Devis Climatisation","France Clim Énergie"]),
 "chauffe_eau_neuf":(["installation chauffe eau","pose ballon eau chaude","devis chauffe eau"],["Installation Chauffe-Eau","Devis Chauffe-Eau","France Clim Énergie"]),
 "chauffe_eau_remplacement":(["remplacement chauffe eau","changer ballon eau chaude","devis remplacement ballon"],["Remplacement Chauffe-Eau","Votre Projet Eau Chaude","France Clim Énergie"])
}
NEGATIVES=["emploi","formation","stage","salaire","occasion","notice","tutoriel","pièce détachée","location","réparation"]
def draft():
    groups=[]
    for service,(keywords,titles) in GROUPS.items():
        groups.append({"service":service,"keywords":[{"text":k,"match":"PHRASE"} for k in keywords],
          "headlines":titles+["Particuliers dans le 13","Appelez France Clim Énergie"],
          "descriptions":["Installation ou remplacement dans le 13. Appelez pour discuter de votre devis.","France Clim Énergie : votre projet de confort thermique chez vous."],
          "url":BASE+"?source=google_search&service="+service+"#projet"})
    return {"status":"DRAFT_NOT_UPLOADED","daily_budget_cents":0,"target":"Bouches-du-Rhône, France","location_mode":"presence_only_requested","network":"search_only_requested","phone":"+33683430120","negative_keywords":NEGATIVES,"groups":groups,"warning":"Vérifier mentions légales, prix TTC, disponibilité, compte Ads et ciblage avant diffusion. Aucun appel ni rendement garanti."}
def csv_text(plan):
    b=io.StringIO();w=csv.writer(b)
    w.writerow(["service","keyword","match","landing_url","status"])
    for g in plan["groups"]:
        for k in g["keywords"]:w.writerow([g["service"],k["text"],k["match"],g["url"],plan["status"]])
    return b.getvalue()
