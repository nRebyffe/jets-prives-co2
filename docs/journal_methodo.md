# Journal de méthode

Trace des choix, corrections et exclusions, pour la section « Méthode et limites » du visuel final.
Chaque entrée : ce qui a changé, pourquoi, effet mesuré.

> **Noms dans le code.** Depuis le 09/12/2026, le code est en anglais (section 16). Les entrées plus anciennes citent les noms d'origine. Correspondances : `jet_prive` → `private_jet`, `etat` → `state`, `autre` → `other` ; scénarios `bas_impact` / `haut_impact` → `low` / `high` ; méthodes `table_estimation` → `bizjet_table`, `openap_ajuste` → `openap_scaled`, `non_couvert` → `not_covered`, suffixe `_recale` → `_calibrated` ; `pour_les_reticents.csv` → `mode_comparison.csv` ; dossier `visuel/` → `carousel/`.

## Périmètre de la collecte principale

- **Aéroports** : 23 (liste dans `data/reference/collect_airports.txt`) : 11 français, 8 grands hubs européens (Londres, Amsterdam, Bruxelles, Madrid, Barcelone, Milan, Rome, Genève), 4 aéroports d'aviation d'affaires (Le Bourget, Cannes-Mandelieu, Farnborough, Luton).
- **Période** : semaine du 22 au 28/11/2026 (UTC). Départs uniquement.
- **Coût** : 161 appels OpenSky, répartis sur 2 jours de quota (130 le 05/12, le reste le 06/12).
- **Collecte terminée le 06/12** : 161 fichiers aéroport-jour sur 161. 34 271 départs bruts, 31 291 après nettoyage, **27 480 vols analysés** (24 808 commerciaux, 1 898 jets privés, 794 cargo ; 3 725 « autre » et 66 « État » exclus ; 8 escales invisibles écartées ; 20 sans consommation).

## Premier test (1 journée, 3 aéroports)

- **Aéroports** : Paris-Le Bourget (LFPB, aviation d'affaires), Paris-Orly (LFPO) et Paris-CDG (LFPG).
- **Période** : 1 journée, le 28/11/2026 (UTC). Départs uniquement.
- **Coût** : 3 appels à l'API OpenSky (~90 crédits sur 4 000/jour).
- **Volume** : 779 départs bruts (LFPB 29, LFPO 189, LFPG 561) → 673 après nettoyage → 575 vols analysés (520 commerciaux, 27 jets privés, 30 cargo ; 96 « autre » exclus).
- **Pourquoi CDG** : seul aéroport parisien avec encore des vols courts vers des villes à moins de 3 h de train (voir « Loi Climat »).
- **Pourquoi ces deux aéroports** : comparer, le même jour et vers les mêmes villes (Nice, Marseille, Genève, Milan, Barcelone, Madrid), un passager de jet privé et un passager d'avion de ligne.
- **Ce que le test ne permet pas de conclure** : une seule journée, deux aéroports. Les chiffres sont des ordres de grandeur, pas une statistique représentative.

## Corrections apportées (01/12/2026)

### 1. Classification jet privé / commercial
- **Problème** : un type d'avion inconnu, avec un indicatif « style compagnie », était classé commercial. Un Gulfstream G650, un Challenger 850 de VistaJet et un Cessna Caravan se retrouvaient en « commercial ».
- **Correction** :
  - « commercial » seulement si le type figure dans une liste d'avions de ligne ;
  - les codes non officiels de la base OpenSky sont traduits vers le code OACI (G650 → GLF6, G550 → GLF5…) ;
  - la liste des jets d'affaires est complétée ;
  - l'indicatif d'un opérateur de jets (VistaJet, NetJets) suffit à classer en jet privé.
- **Effet** à LFPB : 4 → 1 vol commercial, 15 → 17 jets privés.

### 2. Base des avions (icao24 → type)
- **Problème** : la base OpenSky utilisée datait d'avril 2024. Il manquait les avions récents : 70 vols d'Orly sans type (Transavia, Iberia…).
- **Correction** : instantané OpenSky d'août 2025 (`aircraft-database-complete-2025-08`).
- **Effet** : type connu pour 89 % des vols, contre 66 %.

### 3. Avions de ligne absents du modèle OpenAP
- **Problème** : les A330neo et A350-1000 d'Orly (long-courriers vers La Réunion et les Antilles) étaient exclus faute de modèle.
- **Correction** : calcul avec le modèle le plus proche de la même famille (A330neo → A330-300, A350-1000 → A350-900, etc.). Méthode `openap_proxy`.
- **Biais** : surestimation d'environ 10 à 15 % pour les « neo ». Elle va dans le sens prudent : elle réduit l'écart jet privé / ligne.
- **Effet** : 4 vols réintégrés, soit 24 % du CO₂ commercial collecté.

### 4. Consommation des jets d'affaires absents d'OpenAP
- **Problème** : la table de consommation n'était pas sourcée et sous-estimait les petits jets (Citation Excel à 470 kg/h contre ~740). 10 types n'y figuraient pas, dont les Global Express et Global 7500, les plus gros.
- **Correction** : toute la table est reprise sur une source unique, les moyennes **Conklin & de Decker**, avec recoupement par Flycraft (octobre 2026). Ces moyennes incluent démarrage, roulage et décollage. Conversion : 1 gallon US = 3,04 kg. L'ancienne valeur est conservée dans la colonne `old_fuel_kg_per_h`.
- **Limite** : vitesses de croisière et nombre de sièges de la table = valeurs constructeur approximatives, non sourcées ligne à ligne.
- **Effet** : jets privés non couverts passés de 16 à 1. Le rapport jet privé / ligne (médianes, 300-1 500 km) passe de **×7 à ×12** (LFPB + LFPO). L'ancien chiffre était sous-estimé.

## Exclusions (vols retirés et pourquoi)

| Étape | Règle | Vols concernés (test) |
|---|---|---|
| Nettoyage | aéroport d'arrivée inconnu (OpenSky n'a pas pu l'estimer) | 39 à Orly (~20 %), surtout hors couverture radio |
| Nettoyage | départ = arrivée (tour de piste, vol local) | 4 |
| Nettoyage | distance < 20 km | — |
| Nettoyage | distance > 1,2 × rayon d'action OpenAP du type (escale non vue par OpenSky), sauf versions affaires ACJ/BBJ | 7 sur la semaine (liste : `data/processed/excluded_range.csv`) |
| Classification | type d'avion inconnu ou hors catégories (avion léger, Caravan…) → « autre » | 21 (test) ; 3 136 (semaine) |
| Classification | vol d'État ou militaire (indicatif CTM, FAF, GAF, RRR…) → « etat » | 63 (semaine) |
| Carburant | type sans modèle ni consommation publiée (`non_couvert`) | 18 sur la semaine (Fokker 100 : 11 ; Dash 8-100, Saab 2000, Diamond DA40/42) |

### 5. Global 6000 (code GL6T)
- **Problème** : un Global 6000 codé `GL6T` n'avait pas de consommation, alors que son code OACI officiel est `GLEX`, qui est dans la table.
- **Correction** : `GL6T` → `GLEX`.

### 6. Catégorie cargo
- **Problème** : les avions cargo étaient comptés comme des vols de passagers. Exemple : un A300 de DHL vers Londres, compté « évitable en train ».
- **Correction** : nouvelle catégorie `cargo`, attribuée si le modèle de l'avion dans la base OpenSky est un cargo (777F, A330 P2F, 737 BCF…) **ou** si l'indicatif appartient à un transporteur de fret (FedEx, UPS, DHL, Cargolux…). Le modèle permet de repérer aussi les cargos des compagnies mixtes (Qatar, Turkish).
- **Traitement** : CO₂ calculé et affiché à part. Pas de passagers, donc pas de CO₂ par passager. Exclu des vols évitables en train et de la comparaison jet privé / ligne.
- **Limite** : la masse transportée est approchée par celle d'un vol passager rempli à 82 %. Le fret réel est souvent plus lourd, donc le CO₂ cargo est probablement **sous-estimé**.
- **Effet (test)** : 30 vols cargo (dont 22 FedEx), 5 386 t de CO₂. Les long-courriers 777F pèsent lourd.

### 7. Avions encore inconnus : recherche de sources
- **A220-300 / A220-100 (BCS3 / BCS1)**, 85 vols Air France à CDG :
  - aucune consommation officielle publiée par heure ou par distance ;
  - Airbus publie un gain de **−25 % de carburant par siège** par rapport à la génération précédente ;
  - **méthode** : A319 d'OpenAP (génération précédente, même taille) × 0,75 par siège, 145 sièges (A220-300, plage Airbus 130-160) ou 120 sièges (A220-100). Méthode `openap_ajuste`. Résultat : environ 2,7 t pour 1 000 km.
  - Écarté : le proxy A320neo d'OpenAP donnait 25 % de moins, ce qui paraît trop optimiste (voir « Problèmes ouverts »).
- **Citation III/VI/VII (C650)** : 275 gal/h (Flycraft, moyenne Liberty Jet / Jet Advisors). Pas de chiffre Conklin & de Decker pour ce type.
- **Dash 8 Q400 (DH8D)**, 2 vols : aucune source fiable réutilisable (seulement des forums). **Laissés exclus.**
- **Sources examinées et non retenues** :
  - *EMEP/EEA Master emissions calculator 2023* (EUROCONTROL) : données idéales, mais la mention légale interdit leur usage hors inventaires officiels et « pour une analyse comparative entre modèles d'avions ». Non utilisé.
  - Méthodologie du calculateur carbone de l'OACI : document introuvable en ligne (lien mort).
  - Valeurs CO₂ certifiées (Transports Canada, EASA) : normalisées par la taille du fuselage, donc pas convertibles directement en consommation.
  - OpenAP (dernière version 2.6.2) : ne couvre ni l'A220, ni le Q400, ni l'ATR.

### 8. Famille A320neo (A19N, A20N, A21N) recalibrée
- **Contrôle** : gain par siège de la nouvelle génération par rapport à l'ancienne, calculé par OpenAP, comparé au gain annoncé par le constructeur.
  - 737 MAX contre 737 NG : −17 à −21 %, cohérent avec Boeing.
  - A320neo / A321neo / A319neo contre A320 / A321 / A319 : **−41 à −44 %**, contre **−20 %** annoncés par Airbus.
- **Cause** : à traînée égale, le moteur neo d'OpenAP consomme 40 % de moins en croisière, quel que soit le moteur choisi (PW1100G ou LEAP-1A). OpenAP extrapole la croisière à partir des mesures moteur certifiées au sol (cycle LTO), où les moteurs neo gagnent beaucoup plus qu'en croisière.
- **Correction** : version ceo d'OpenAP × 0,80 par siège (gain Airbus). Méthode `openap_ajuste`. Un test vérifie que le gain reste entre −15 et −25 %.
- **Effet** : 67 vols sur 520 concernés. A320neo : environ 2,0 t/h en croisière. Rapport jet privé / ligne inchangé (×18, médiane ligne de 66 à 67 kg/passager).

### 9. Validation du modèle carburant sur des valeurs publiées
- **Référence** : 82 valeurs de consommation d'avions entiers sur des trajets donnés, pour 27 types. Source : Wikipedia *Fuel economy in aircraft*, section *Example values*, qui compile des données constructeurs, ICCT et presse spécialisée. Relevé du 01/12/2026, enregistré dans `data/reference/fuel_references.csv`.
- **Outil** : `scripts/validate_fuel.py`, plus un test automatique qui échoue si un type dépasse ±15 % d'écart médian.
- **Résultat avant recalage** :
  - court et moyen-courriers (A320, A321, 737, A220, ATR…) : entre −11 % et +10 %, la plupart à moins de ±7 % ;
  - A330, A380, 787-8 : ±8 % ;
  - hors tolérance : 777-200ER **+74 %**, 777-300ER **+53 %**, A350-900 **+27 %**, 787-9 **+27 %**, 787-10 **+22 %**.
- **Note** : les corrections précédentes (A320neo, A220) sont confirmées (+2 à +5 %). L'ATR, modélisé par OpenAP avec un jet régional, ressort tout de même à −8 % : pas de correction nécessaire.
- **Non vérifié** : le calculateur carbone de l'OACI est protégé contre l'interrogation automatique. Il n'a pas été utilisé.

### 10. Recalage des long-courriers hors tolérance
- **Correction** : consommation divisée par (1 + écart médian) pour 777-200ER, 777-300ER, A350-900, 787-9 et 787-10. Le 777-300 classique (+59 % mesuré) et le 777F / 777-200LR (même base OpenAP) reçoivent le facteur du 777-300ER. Méthode suffixée `_recale`.
- **Résultat** : les **27 types validés sont dans ±15 %**, 24 d'entre eux dans ±10 %.
- **Effet** : 101 vols recalés. Le CO₂ cargo passe de 5 386 à 3 796 t (777F). Le rapport jet privé / ligne ne change pas (×18), car ces avions volent au-delà de 1 500 km.
- **Dash 8 Q400** : ajouté à la table de consommation (1 160 kg/h, ajusté sur 3 valeurs de référence, écart de −11 à +9 %). **Plus aucun vol `non_couvert`.**

### 11. Durées de train vérifiées et liaisons complétées
- **Durées** : meilleur temps affiché, de centre-ville à centre-ville, sans le trajet jusqu'à l'aéroport.
  - SNCF Connect : Lyon, Nantes et Bordeaux en environ 2 h ; Marseille en un peu plus de 3 h, donc **hors seuil**.
  - Eurostar : Londres 2 h 16, Bruxelles 1 h 22, Amsterdam 3 h 20 (hors seuil).
  - TGV Lyria : Genève 3 h 11 (hors seuil).
  - Strasbourg 1 h 46 à 1 h 50 : à revérifier.
- **Liaisons ajoutées** :
  - les 3 aéroports parisiens, **dont Le Bourget** ;
  - les 8 aéroports londoniens, dont ceux d'aviation d'affaires (Farnborough, Biggin Hill, Denham) ;
  - Lyon-Bron, Bruxelles-Londres, Milan Malpensa-Rome.
  - Le fichier passe de 21 à 70 paires.
- **Nouvelle statistique** : jets privés sur un trajet faisable en train, distincte des vols commerciaux.
- **Effet (test du 28/11)** :
  - vols commerciaux évitables : 29 → **35 vols, 170 t** (0,7 % du CO₂ commercial). Paris–Londres en représente 18 ;
  - **8 jets privés** sur des trajets faisables en train : 7 Le Bourget → Londres, 1 Le Bourget → Lyon. Au total 13 t, soit **641 kg par passager** en médiane, contre 36 kg pour un passager d'avion de ligne sur Paris–Londres.

### 12. Test sur 23 aéroports (05/12/2026) : trous révélés et corrigés
L'échantillon d'un jour ne montrait pas ces problèmes ; 5,5 jours sur 23 aéroports, si.
- **32 % des jets privés sans consommation** (563 vols sur 1 737) : types absents de la table (Citation Latitude, Praetor 500/600, Falcon 900/8X/6X, Premier, CJ1/M2/CJ4, G500/G600/G700, Learjet, HondaJet, TBM…). Le Falcon 900 était un oubli : ses variantes étaient renvoyées vers `F900`, absent de la table.
  - **Correction** : 31 types ajoutés. Priorité à **Conklin & de Decker** (via privatejetcardcomparisons.com), sinon moyenne des deux pages Flycraft (oct. 2026). Source indiquée ligne par ligne dans la table.
  - **Limite** : TBM (57 gal/h) issu d'une ligne groupée TBM 700 à 960 ; Falcon 900 pris à 310 gal/h (série EX/LX ; le 900 d'origine est à 335).
- **Erreurs de classement** :
  - Beech 1900D de Twin Jet et autres compagnies régionales comptés en jets privés (127 vols) → reclassés avions de ligne.
  - TBM de l'Armée de l'air (CTM) et de l'Armée de terre (FMY) comptés en jets privés → nouvelle catégorie **`etat`**, exclue (13 indicatifs d'armées et de gouvernements).
  - **Avions de ligne en version affaires** (Airbus ACJ, Boeing BBJ, A318 Elite) comptés en commercial → **jets privés** (8 vols). Repérés par le modèle dans la base avions.
- **Substitutions silencieuses d'OpenAP** : sans modèle pour un type, OpenAP prend un autre avion sans prévenir. A300-600 → A330-200 (+40 % environ), A310 → A318 (deux fois trop peu), ATR 72 / CRJ200 → ERJ-145 avec 50 sièges.
  - **Correction** : proxys imposés, prioritaires sur ces synonymes : A300-600 → 767-300ER, A310 → 767-200ER (concurrents directs, même taille, même époque). ATR 72 : 70 sièges (ATR : 68 à 78).
- **Validation élargie** : 32 références Wikipedia de plus (ATR 42, CRJ100 à CRJ1000, ERJ-135/145, 767, 747-400, A340-300). Nouveaux types hors tolérance, recalés selon la même règle qu'au point 10 :
  - **sous-estimés** : CRJ200 −35 %, CRJ900 −32 %, CRJ700 −23 %, ERJ-145 −22 %, CRJ1000 −21 % ;
  - **surestimés** : 767-200ER +36 %, 767-300ER +26 %, 747-400 +23 %, A340-300 +23 %, 767-400ER +20 %.
  - **Contrôles indépendants** (types non recalés sur leurs propres valeurs) : CRJ100 −3 %, ERJ-135 +4 %, ATR 42 +1 %.
  - **Résultat** : 41 types validés, tous dans ±15 %. Les types recalés sont à 0 % par construction.
  - **A340-600** : pas de référence, A340-300 recalé × 340/262 sièges (hypothèse : même consommation par siège). 6 vols.
- **Escales invisibles** : OpenSky attribue parfois la destination finale d'un vol avec escale (A330 SriLankan Londres → Melbourne, 16 900 km). Filtre ajouté : 7 vols exclus. Les versions ACJ/BBJ (réservoirs supplémentaires) sont exemptées.
- **Effet** :
  - vols `non_couvert` : 625 → **18** ;
  - CO₂ des jets privés désormais mesuré sur 1 577 vols (7 335 t) au lieu de 1 174 ;
  - rapport jet privé / ligne : ×20 → **×19** (1 285 contre 69 kg/passager). La médiane ligne monte un peu, car les CRJ et ERJ étaient sous-estimés ;
  - jets privés sur trajet faisable en train : 95 → **119 vols, 227 t, 890 kg/passager** ;
  - CO₂ cargo : 38 088 → 34 106 t (A300-600 et 767 recalés).

### 13. Passagers en jet privé : hypothèse sourcée (08/12/2026)
- **Avant** : 2 passagers par vol (scénario central), hypothèse non sourcée. Rapport ×19.
- **Source** : Transport & Environment, *Private jets: can the super rich supercharge zero-emission aviation?* (2021, addendum 2024), p. 12, d'après une étude du secteur : « 41 % des vols privés sont des vols à vide (*empty legs*), et pour les autres, l'occupation moyenne est de 4,7 passagers par vol ».
- **Nouveau scénario central** : 0,59 × 4,7 = **2,77 passagers par vol**, vols à vide compris. Le CO₂ des repositionnements à vide fait partie du coût réel d'un trajet en jet privé : il est imputé aux passagers transportés.
- **Autres scénarios** : bas impact 4,7 passagers (vols à vide ignorés) ; haut impact 1 passager (borne haute, hypothèse).
- **Effet** :
  - rapport jet privé / ligne : ×19 → **×13** (930 contre 69 kg/passager). Cohérent avec la fourchette publiée par T&E (5 à 14 fois) ;
  - jets privés sur trajet faisable en train : 908 → **655 kg/passager** ;
  - vol record (Global 7500 Luton → Singapour) : 1 462 → **1 056 jours** d'empreinte d'un Français, par passager.
- **Choix validé par l'auteur** : privilégier le chiffre sourcé, même moins spectaculaire.
- **Argument pour le visuel** : « 4 vols privés sur 10 volent à vide ».

### 14. Données « Pour les réticents » (08/12/2026)
- **Fichier** : `data/reference/pour_les_reticents.csv`. 4 trajets (les plus fréquents parmi les vols faisables en train) × 5 modes (train, car, voiture, avion, jet privé). Pour chacun : prix, durée et CO₂ par personne, avec la source de chaque valeur.
- **Sources CO₂** :
  - train, car, voiture : ADEME (impactco2.fr, Base Empreinte), **fabrication comprise** ; Eurostar pour Paris–Londres ;
  - avion et jet : ce projet, **CO₂ de combustion seul**. La comparaison est donc défavorable au train : elle est prudente.
- **Constat à afficher honnêtement** : une voiture avec une seule personne émet plus qu'un passager d'avion de ligne (66 contre 40 kg sur Paris–Lyon). À deux, elle fait jeu égal ; le train et le car restent 20 à 30 fois plus sobres.
- **Trous restants** :
  - durées en voiture (pages de calcul d'itinéraire bloquées) ;
  - péages Paris–Calais ;
  - prix d'un jet privé hors Paris–Londres ;
  - CO₂ de l'AVE espagnol : seule valeur trouvée, une étude de 2007 ;
  - consommation de la voiture : hypothèse de 6 L/100 km.
- **Taux de remplissage supposé par chaque facteur** (vérifié le 09/12/2026, méthodologie SNCF Voyageurs « Infoges », 2025) :
  - **Train** : remplissage **réel moyen**, pas un train plein. SNCF divise la consommation d'énergie de l'année précédente par les voyageurs-km réellement transportés. TGV 2,1 g/voy.km en traction seule, 3,0 avec fabrication et maintenance. Eurostar 5,8 g (valeur 2024, même principe).
  - **Car** : remplissage **moyen**, pas un car plein. Le transporteur calcule sur ses consommations et fréquentations réelles, sinon la valeur par défaut Base Empreinte « autocar gazole » : 33 g/voy.km, 37,6 avec fabrication.
  - **Voiture** : facteur **par véhicule**. Nous avons pris 1 seul occupant, cas défavorable assumé (« voiture seule »). L'ADEME retient en moyenne 2,2 personnes par voiture sur les longs trajets, soit environ 29 kg au lieu de 65 sur Paris–Londres.
  - **Avion de ligne** : 82 % de remplissage, notre hypothèse centrale. **Jet privé** : 2,77 passagers par vol (T&E).
  - **Conclusion** : tous les modes sont comptés à leur remplissage moyen, sauf la voiture, comptée avec 1 occupant (corrigé en section 15 : 2,2 occupants).
- **Remarque de l'auteur** : les vols de ligne faisables en train sont souvent des **correspondances** (passagers en transit vers le long-courrier). Ce levier reste donc limité, et il faut le présenter ainsi.

### 15. Voiture au remplissage moyen, prix en euros (09/12/2026)
- **Voiture** : on passe de 1 occupant à **2,2 occupants**, la moyenne ADEME des longs trajets. Tous les modes sont désormais comptés à leur remplissage moyen. Paris–Londres : 142 g/km × ~460 km ÷ 2,2 = **30 kg** par personne (65 kg seul). Le prix est lui aussi divisé par 2,2 (carburant + Le Shuttle ≈ 55 € par personne).
- **Conséquence** : la phrase « seul en voiture, on émet plus qu'en avion » disparaît du visuel. La voiture (30 kg) et l'avion de ligne (34 kg) sont proches.
- **Prix en euros uniquement**, taux Banque de France début décembre 2026 : 1 € = 1,0856 USD ; 1 € = 0,8341 GBP. Les montants d'origine restent dans `prix_note`.
- **Jet privé** : on affiche le prix de **l'avion entier** (5 000 à 9 000 €, jet léger), plus un prix par passager. Raisons :
  - ce sont des **estimations de courtiers** (Blade, LunaJets), pas des devis fermes ;
  - beaucoup de passagers ne paient pas leur place : jet d'entreprise, invités du propriétaire, salariés. Diviser par 2,77 donnait un « prix par siège » qui n'existe pas.
- **Notes de bas de slide** réécrites en langage courant.

### 16. Nettoyage pour publication (09/12/2026)
- **Code en anglais** : identifiants, commentaires, messages, catégories, colonnes de sortie et en-têtes des tables de référence. La documentation reste en français. Pipeline 02 → 04 relancé : **chiffres identiques** (×13, 984 vols, 0,6 %, 1 056 jours, 1 898 jets dont 1 896 avec CO₂).
- **Fourchette du ×13**, calculée sur les mêmes vols, même scénario des deux côtés :

  | Scénario | Passagers par jet | Remplissage des avions de ligne | Rapport |
  |---|---|---|---|
  | bas | 4,7 | 90 % | **×9** |
  | central | 2,77 | 82 % | **×13** |
  | haut | 1 | 70 % | **×32** |

  Ajoutée en note de la slide 1 et dans le README.
- **Samedi 28/11 vérifié** (sans appel API, sur les fichiers déjà collectés) : les départs bruts ne baissent que de 10 % (4 405 contre ~4 900), et tous les aéroports ont leur fichier. Seuls les jets privés chutent de moitié (157 contre ~290). C'est donc le trafic réel, pas un trou de collecte : le samedi est un jour creux pour l'aviation d'affaires (le dimanche, lui, est normal : 287 jets).
- **Trou de collecte trouvé : Bruxelles, lundi 23/11**, 19 départs contre ~240 les autres jours. Le fichier existe mais OpenSky n'a presque rien renvoyé pour ce jour. Redemandé le 09/12 (1 appel, ~30 crédits) : toujours 19 vols. Le trou est dans les données d'OpenSky, il n'est pas récupérable. Environ 220 vols manquent, surtout commerciaux. Effet négligeable sur les rapports (médianes), léger sous-comptage sur les totaux. Ajouté aux limites du README.
- **Outillage** : `pyproject.toml`, lint `ruff`, tests lancés automatiquement sur GitHub (GitHub Actions) avec un passage complet du pipeline sur données de démonstration, script `scripts/run_pipeline.py` pour enchaîner les étapes 02 à 04.

## Loi Climat et vols « évitables en train »

- **Contexte** : depuis 2023, la loi Climat et résilience (article 145) interdit les vols intérieurs quand un train fait le trajet en moins de 2 h 30. Les vols assurant surtout des **correspondances** en sont exemptés. Résultat : plus aucun vol Orly → Lyon, Bordeaux ou Nantes. À CDG, les vols courts restants sont des correspondances vers le long-courrier.
- **Seuil du projet** : 3 h de train, au-delà du seuil légal de 2 h 30. À présenter comme un choix de scénario, pas comme une règle légale.
- **Ce que montre le test (CDG, 28/11/2026)** :
  - **29 vols** évitables, **139 t de CO₂**, soit **0,4 %** du CO₂ des vols commerciaux collectés (après réintégration des A220 et exclusion du cargo). Les long-courriers dominent les émissions.
  - Les vols intérieurs restants (Lyon, Bordeaux, Nantes) sont des correspondances autorisées par la loi. Les supprimer coûterait cher (report sur TGV-air depuis la gare CDG) pour un gain de CO₂ très faible.
  - Les liaisons **internationales** (Londres, Bruxelles) ne sont pas couvertes par la loi française. Ce sont les plus nombreuses parmi les vols évitables.
- **À formuler dans le visuel** : le levier « vols courts » est déjà en grande partie exploité en France. Ce qu'il reste est marginal en CO₂. L'enjeu se situe dans le long-courrier et dans l'aviation privée.

## Points d'attention à expliquer dans le visuel

- **Aéroport d'arrivée approximatif** : OpenSky attribue l'aéroport le plus proche du dernier point reçu. Exemple : un Legacy Paris → Tripoli est enregistré vers une piste agricole libyenne à ~50 km. La distance reste juste à quelques dizaines de km près.
- **Jets privés sous-représentés** : certains jets masquent leur identité ; 3 jets de Le Bourget restent sans type, dont un vrai Paris → Séoul de 10,8 h.
- **Train** : 0 vol évitable à Orly, c'est un vrai résultat. Depuis 2023, la loi Climat interdit les vols Orly → Lyon, Bordeaux et Nantes. À tester sur CDG (correspondances exemptées) et les liaisons étrangères.
- **Passagers** : jamais observés. Ce sont des hypothèses en trois scénarios, toujours présenter la fourchette.
- **CO₂ direct uniquement** (carburant × 3,16) : traînées de condensation et NOx exclus.

## Évolution du chiffre clé (jet privé / ligne, médianes 300-1 500 km)

| Étape | Aéroports | Jet privé (kg/pax) | Ligne (kg/pax) | Rapport |
|---|---|---|---|---|
| Table non sourcée | LFPB + LFPO | 555 | 80 | ×7 |
| Table Conklin & de Decker | LFPB + LFPO | 946 | 78 | ×12 |
| + CDG | 3 aéroports | 946 | 68 | ×14 |
| + A220, Citation VII, cargo à part | 3 aéroports | 1 197 | 66 | ×18 |
| + A320neo recalibré | 3 aéroports | 1 197 | 67 | ×18 |
| + long-courriers recalés, Q400 | 3 aéroports | 1 197 | 67 | ×18 |
| Semaine partielle, avant corrections du point 12 | 23 aéroports, 5,5 jours | 1 335 | 67 | ×20 |
| + 31 jets ajoutés, CRJ/ERJ/767/747 recalés, État et ACJ/BBJ | 23 aéroports, 5,5 jours | 1 285 | 69 | ×19 |
| Semaine complète (2 passagers, non sourcé) | 23 aéroports, 7 jours | 1 288 | 69 | ×19 |
| **Semaine complète, passagers sourcés T&E (2,77)** | 23 aéroports, 7 jours | 930 | 69 | **×13** |

Avec 2 passagers, le rapport est resté entre ×18 et ×20 à chaque correction de consommation : le calcul est robuste. Le passage à ×13 vient uniquement de l'hypothèse de passagers, désormais sourcée. **Chiffre retenu pour le visuel : ×13.**

## Problèmes ouverts

- **Types sans valeur de référence** : E-Jets (E170 à E195), 747-8, A300/A310 (proxy 767), A340-600, et tous les jets d'affaires (table Conklin & de Decker, non confrontée à des mesures de vol). Pas de source publique trouvée.
- **Vols sans type d'avion** (11 % des vols, absents de la base OpenSky) : non récupérables avec les sources actuelles.
- **Turbopropulseurs d'affaires classés « autre »** : King Air (BE20, B350), Dornier 328Jet (J328). Ils sont exclus des jets privés, ce qui est prudent.
- **Bruxelles, lundi 23/11** : ~220 départs absents des données OpenSky (section 16). Non récupérable.
- **Type d'avion erroné dans la base** : quelques icao24 pointent vers un mauvais modèle (un ATR 72 « China Airlines » Rome → Taipei ; un DA40 sous indicatif VistaJet). Rares, non corrigeables automatiquement.

## Points techniques (sans effet sur les chiffres)

- pandas limité à < 3 : la version 3.1.2 est bloquée par Smart App Control (Windows).
- Base avions 2025 : format différent (apostrophes), convertie par `00_fetch_reference.py`.
