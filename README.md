# HyperBrain Acquisition — France Clim

Prototype CPU-first pour l'acquisition de chantiers de climatisation et chauffe-eau dans le département 13. Python 3.10+, aucune dépendance obligatoire.

## Démarrage
```sh
python app.py
```
Ouvrir http://127.0.0.1:8765. Définir un budget total, puis utiliser le tableau de bord. Les données restent dans SQLite. Les montants sont en centimes.

## Fonctionnalités présentes
- Formulaire de demandes entrantes avec validation et consentement au contact demandé.
- Qualification par code postal, prestation et urgence.
- Attribution des prospects aux stratégies et retour sur chantiers signés.
- Sélection adaptative par échantillonnage de Thompson, avec apprentissage des conversions.
- Réservation atomique de budget, plafonnement et rapprochement des coûts.
- Planificateur de recommandations et journal des événements.
- Interface locale et tests unitaires.

## Limites importantes
Aucune campagne réelle, aucun achat, aucun envoi d'e-mail ni paiement PayPal n'est exécuté. Les recommandations ne sont pas des dépenses. Les connecteurs publicitaires, l'hébergement public du formulaire, l'authentification publique, les mentions légales et les intégrations CRM restent à développer. Le serveur local n'est pas destiné à être exposé directement sur Internet. Aucun prospect fictif n'est présenté comme réel. Ce prototype ne garantit aucun chantier.

## Architecture cible
Collecte consentie via formulaires et API autorisées → qualification → expériences marketing → attribution des signatures → optimisation de budget. Priorités : Google Ads Search, référencement local utile, partenariats et plateformes autorisées. Inspiration : River (apprentissage incrémental), MABWiser (bandits), llama.cpp (langage local), Playwright (tests), OpenEvolve (expériences hors production). Ces projets ne sont pas intégrés à ce stade. Pas de scraping de données personnelles ni de démarchage non sollicité. Les secrets ne doivent jamais être ajoutés au dépôt public.

## Tests
```sh
python -m unittest -v
```

## V0.2 — pilote local
Démarrer le pilote depuis le tableau de bord. Toutes les 60 secondes il prépare des brouillons pour 15 villes et quatre prestations, un CSV publicitaire et un rapport dans generated/. Il ne publie rien et ne dépense rien. Les textes sont des modèles déterministes, pas une IA générative. Le reste du département et les intégrations réelles restent à construire.

## V0.3 — Radar territorial
Le pilote interroge geo.api.gouv.fr pour les communes du 13 et Open-Meteo pour les 12 communes les plus peuplées, au maximum une fois par heure. Le classement heuristique combine population et températures disponibles. Les brouillons couvrent les communes retournées; en cas d'échec initial, les 15 villes d'origine restent disponibles. Aucun score ne constitue un prospect réel. Les conditions d'utilisation des données météo pour un usage commercial doivent être vérifiées avant production. Les appels réseau sont effectués uniquement au démarrage du pilote. Aucun achat ni publication.

## V0.4 — laboratoire de stratégies
Le moteur léger explore des combinaisons ville/prestation/canal, utilise les résultats enregistrés et propose jusqu'à cinq tests pour un total maximal de 50 euros (sans engager de fonds). Les scores reposent sur des hypothèses non calibrées. Option facultative : installer Ollama séparément, télécharger un modèle local compatible JSON, puis définir HYPERBRAIN_MODEL avec son nom avant python app.py. Seules les données agrégées de territoire et les catégories de prestation sont transmises au serveur local Ollama. Les suggestions génératives restent non vérifiées et ne sont jamais exécutées. Aucun réseau neuronal entraîné sur les données commerciales n'est fourni. Le modèle local peut nécessiter plusieurs Go de RAM.

## V0.5 — acquisition entrante
Le formulaire local http://127.0.0.1:8765/devis permet de recevoir des demandes volontaires, normalise les contacts et les attribue au canal déclaré (ex. /devis?channel=google_search). Le POST /api/leads reçoit un JSON postal, service, contact, urgency (1-3), channel et consent=true. Il exige un jeton Bearer d'au moins 32 caractères configuré via HYPERBRAIN_INGEST_KEY. Ne pas exposer ce serveur local sur Internet : prévoir une passerelle HTTPS authentifiée, limitation de débit, politique de confidentialité, vérification des mentions légales et durée de conservation avant mise en production. L'attribution par canal est déclarative, pas une preuve de clic. Aucun hébergement public ni campagne n'est activé.

## V0.6 — passerelle publique séparée
Dockerfile.gateway permet de construire le service client séparé. Héberger derrière HTTPS avec volume persistant /data, configurer HYPERBRAIN_GATEWAY_KEY (secret aléatoire >=32 caractères), FRANCE_CLIM_IDENTITY et FRANCE_CLIM_PRIVACY (mentions exactes vérifiées). Sur le PC, définir HYPERBRAIN_GATEWAY_URL (URL HTTPS) et la même clé, puis démarrer le pilote. Le PC récupère les demandes par connexion sortante et confirme leur réception après stockage transactionnel idempotent. Aucun port entrant du PC nécessaire. File d'attente limitée, expiration à 30 jours lors des opérations. Le service reste un prototype : vérifier notamment anti-abus derrière proxy, protection des données, rétention locale, mentions et conditions d'hébergement avant diffusion. Aucun déploiement, domaine ni publicité n'a été activé.

## V0.7 — mesure et optimisation
Importer les coûts effectivement constatés via le tableau de bord au format CSV reference,date,channel,cost_eur. Références uniques, dates ISO, montants EUR. L'import est transactionnel et idempotent. Les coûts historiques sont comptabilisés même si le plafond est dépassé : les recommandations de dépenses sont alors nulles. Ne pas importer des frais déjà enregistrés dans spend sous une autre référence. Les recommandations sont par canal, pas par campagne, et utilisent des seuils heuristiques (minimum cinq dossiers clos). Aucun connecteur publicitaire réel ni modification de campagnes n'est activé.

## V0.8 — micro-réseaux neuronaux
MLP en Python standard, recherche de 6 configurations (2/4/8 neurones cachés, deux initialisations), validation et test séparés par ordre d'arrivée des dossiers, erreur de Brier comparée au taux moyen historique. Minimum 80 dossiers clos avec les deux classes dans chaque partition. Les scores restent expérimentaux et ne pilotent ni refus de prospect ni dépense. Aucun nom, contact ou marge n'est utilisé comme caractéristique. Il ne s'agit pas encore de neuroévolution génétique ni de validation prospective; les dates de clôture ne sont pas disponibles.

## V0.9 — Radar e-mail
Connecteur IMAP TLS en lecture seule, toutes les cinq minutes, 30 nouveaux messages maximum par cycle. Configurer localement HYPERBRAIN_IMAP_HOST, HYPERBRAIN_IMAP_USER, HYPERBRAIN_IMAP_PASSWORD (mot de passe d'application si fournisseur compatible) et HYPERBRAIN_IMAP_FOLDER (dossier dédié, pas INBOX). Ne jamais commiter ces secrets. Ce dossier doit recevoir uniquement des demandes dont la provenance et le consentement ont été vérifiés via un filtre de messagerie de confiance. Le connecteur ne vérifie pas lui-même l'authenticité de l'expéditeur. Format strict : objet `France Clim - Demande de devis`, corps texte avec lignes `postal: 13001`, `service: clim_neuve`, `contact: client@example.com`, `urgency: 2`, `consent: yes`. Les autres formats sont ignorés (à traiter dans la messagerie). Aucun message envoyé, supprimé ou marqué lu. Pas de prise en charge universelle des notifications de plateformes ni d'OAuth IMAP à ce stade. Le service ne crée pas de demande commerciale par lui-même.

## V0.10 — évolution et Google Ads
Évolution génétique de 32 allocations sur 24 générations avec mutation, croisement et élitisme, sur une fonction de score heuristique et un plafond expérimental de 50 EUR. Ce n'est pas une neuroévolution des poids ni une mesure de profit futur. Connecteur optionnel Google Ads en lecture seule : installer `google-ads`, configurer un fichier officiel google-ads.yaml hors dépôt et HYPERBRAIN_ADS_CONFIG (chemin), HYPERBRAIN_ADS_CUSTOMER_ID (compte EUR). Le pilote lit les coûts, clics et conversions des campagnes sur 30 jours. Les coûts sont affichés séparément et ne sont pas automatiquement rapprochés avec le registre local afin d'éviter les doublons. Aucun changement de campagne ou paiement. Les identifiants API et accès doivent être obtenus auprès de Google; le connecteur n'a pas été testé sur un compte réel.

## V0.11 — file d’actions persistante
Le pilote transforme les stratégies légères en fiches d'exécution JSON dans generated/actions, dédupliquées par contenu et annulables depuis le tableau de bord. Aucun achat, publication ni appel publicitaire en écriture. Les budgets envisagés ne sont pas réservés et ne doivent pas être additionnés comme un budget autorisé. Les actions annulées restent en mémoire. Les fiches produites sont des préparations locales, pas des campagnes actives.

## V0.12 — demandes de rendez-vous
Le formulaire collecte une préférence de rappel (matin, après-midi, fin de journée) et la transmet au PC. Le tableau de bord permet de proposer un créneau interne de 30 minutes avec date ISO et décalage horaire explicite. Les conflits entre propositions locales sont contrôlés, mais pas les agendas externes. Aucun rendez-vous n'est confirmé au client, aucun message envoyé. Les anciennes demandes sans préférence peuvent être planifiées avec leur ID. Hébergement public et autorisations externes restent nécessaires.

## V0.13 — préparation de mise en service
Exécuter `python preflight.py` : vérifie un parcours local sur bases temporaires et la présence des paramètres, sans exposer de secrets. La synchronisation HTTPS refuse désormais les redirections afin de ne pas transmettre la clé à un autre hôte. Pour Render : service Docker depuis ce dépôt, Dockerfile.gateway, port 8080, disque persistant monté sur /data, endpoint /health, et variables HYPERBRAIN_GATEWAY_KEY, FRANCE_CLIM_IDENTITY, FRANCE_CLIM_PRIVACY. Vérifier le tarif du disque et du service avant création. Le service ne doit pas recevoir de trafic réel avant vérification juridique, sécurité et tests. Ne jamais placer les secrets dans GitHub. Le serveur local n'est jamais publié. Aucun hébergement n'est créé par cette mise à jour.

## V0.14 — état opérationnel
Le tableau de bord distingue les connecteurs configurés, les observations disponibles et les actions non implémentées. Aucune rentabilité n'est affirmée sans résultats enregistrés. Exécuter python -m unittest -v puis python preflight.py avant exploitation. Les contrôles GitHub disponibles ne permettent pas de confirmer le résultat des workflows push. Aucun changement de service Render ni dépense.
