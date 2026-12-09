# Jets privés et CO₂ : une semaine de vols européens passée au crible

[![tests](https://github.com/nRebyffe/jets-prives-co2/actions/workflows/tests.yml/badge.svg)](https://github.com/nRebyffe/jets-prives-co2/actions/workflows/tests.yml)
![Python](https://img.shields.io/badge/python-3.10%2B-blue)
![Licence MIT](https://img.shields.io/badge/licence-MIT-green)

> **In English.** Personal data project estimating the CO₂ of 27,480 flights departing 23 European airports over one week (22–28 Nov 2026), using the official **OpenSky Network API** and the **OpenAP** aircraft performance model. Main result: a private jet passenger emits **13 times** more CO₂ than an airliner passenger on the same distance (median, 300–1,500 km; **×9 to ×32** depending on passenger assumptions). The fuel model is checked against 114 published values. The code is in English; the documentation is in French.

Projet personnel de **Noah Rebyffé**. Il estime le CO₂ des vols au départ de 23 aéroports européens, à partir des données ouvertes de l'**API OpenSky Network** et du modèle de performance ouvert **OpenAP**. Il répond à deux questions :

1. Combien émet un passager de **jet privé**, comparé à un passager d'avion de ligne ?
2. Combien de vols auraient pu être remplacés par un **train de moins de 3 h** ?

Pas de scraping : toutes les données de vol viennent de l'API officielle OpenSky (compte gratuit, authentification OAuth2, quota respecté).

## Résultats (22 au 28 novembre 2026, 23 aéroports)

| Chiffre | Valeur |
|---|---|
| Vols analysés | 27 480 (sur 34 271 départs captés) |
| CO₂ par passager, jet privé vs avion de ligne (300–1 500 km, médianes) | **930 kg contre 69 kg, soit ×13** (de ×9 à ×32 selon les hypothèses de passagers) |
| Vols de jets privés | 1 898, soit 8 970 t de CO₂ (l'empreinte annuelle de 1 094 Français) |
| Jets privés de moins de 300 km | 275 |
| Jets privés sur un trajet faisable en train (< 3 h) | 143 vols, 655 kg de CO₂ par passager |
| Vol record par passager | Londres-Luton → Singapour en Bombardier Global 7500 : 23,7 t par passager, presque 3 ans d'empreinte d'un Français |
| Vols de ligne remplaçables par un train < 3 h | 984 vols, 0,6 % du CO₂ des vols commerciaux suivis |

Paris → Londres, CO₂ par personne : jet privé 693 kg, avion de ligne 34 kg, voiture 30 kg (2,2 occupants), car 17 kg, Eurostar 2 kg.

Ces chiffres sont des **minimums sur un échantillon** : une semaine, 23 aéroports, et certains jets masquent leur identité.

### Sensibilité au nombre de passagers

Le nombre de passagers n'est jamais observé : c'est l'hypothèse la plus fragile. Le rapport est donc donné pour trois scénarios, appliqués des deux côtés.

| Scénario | Passagers par jet privé | Remplissage des avions de ligne | Jet privé / avion de ligne |
|---|---|---|---|
| bas | 4,7 (vols à vide ignorés) | 90 % | ×9 |
| **central** | **2,77** (41 % de vols à vide, T&E) | **82 %** | **×13** |
| haut | 1 | 70 % | ×32 |

## Méthode en bref

- **Vols** : départs par aéroport et par jour (`/flights/departure`), type d'avion via la base d'immatriculations OpenSky.
- **Catégorie** : le type d'avion prime sur l'indicatif, car les opérateurs de jets utilisent souvent des indicatifs « compagnie ». Vols d'État et militaires exclus, cargo compté à part.
- **Carburant** :
  - avions de ligne : OpenAP, recalé sur 114 valeurs publiées (41 types, tous à moins de 15 % d'écart) ;
  - jets d'affaires : débits horaires moyens Conklin & de Decker et constructeurs (`data/reference/bizjet_fuel_table.csv`).
- **CO₂** : 3,16 kg par kg de kérosène. Combustion seule, sans traînées ni fabrication : l'estimation est prudente.
- **Passagers** : avion de ligne, sièges typiques × 82 % ; jet privé, 2,77 passagers par vol (Transport & Environment, 2021, mis à jour en 2024).
- **Équivalence** : 8,2 t CO₂e par Français et par an (Insee, 2024).

Le détail de chaque choix, des erreurs trouvées et de leur correction est dans le **[journal de méthode](docs/journal_methodo.md)**.

## Structure

```
src/ecoflights/      bibliothèque : client OpenSky, classification, carburant, CO₂, géographie
scripts/             pipeline numéroté 00 → 04, lanceur, validation, données de démo
data/reference/      tables sourcées (débits des jets, références carburant, liaisons train, comparatif des modes)
docs/                journal de méthode
tests/               tests du calcul (pytest), lancés à chaque push (GitHub Actions)
carousel/            générateur du carrousel LinkedIn
```

| Étape | Script | Sortie |
|---|---|---|
| 0. Données de référence (une fois) | `scripts/00_fetch_reference.py` | `airports.csv`, `aircraft_db.csv` |
| 1. Collecte OpenSky | `scripts/01_collect_flights.py` | `data/raw/departures/*.json` |
| 2. Nettoyage, type, distance, catégorie | `scripts/02_enrich_clean.py` | `data/processed/flights_clean.csv` |
| 3. Carburant et CO₂ | `scripts/03_compute_co2.py` | `data/processed/flights_co2.csv` |
| 4. Analyses et chiffres clés | `scripts/04_analyze.py` | `data/outputs/` |

## Reproduire

Python 3.10 ou plus.

```bash
python -m venv .venv
source .venv/bin/activate          # Windows : .venv\Scripts\activate
pip install -r requirements.txt
pytest

# Essai complet sans compte OpenSky, sur des vols inventés (ne jamais publier ces chiffres)
python scripts/run_pipeline.py --demo

# Vraies données
python scripts/00_fetch_reference.py
export OPENSKY_CLIENT_ID=...        # identifiants API de votre compte OpenSky
export OPENSKY_CLIENT_SECRET=...
python scripts/01_collect_flights.py --start 2026-11-22 --days 7
python scripts/run_pipeline.py      # étapes 02 à 04
```

Quota OpenSky : 4 000 crédits par jour, environ 30 par appel. Une journée de collecte sur 23 aéroports coûte environ 700 crédits. Les fichiers déjà téléchargés ne sont jamais redemandés : la collecte reprend où elle s'était arrêtée.

Les données brutes et les résultats vol par vol ne sont pas versionnés : ils se régénèrent avec le pipeline, contiennent les immatriculations des avions, et les conditions d'OpenSky encadrent leur redistribution.

## Limites

- Échantillon : une semaine de novembre, 23 aéroports, couverture ADS-B inégale. Pas de vacances ni d'été, saison forte des jets privés.
- Jets privés sous-comptés : certains sont masqués des sites de suivi.
- Trou dans les données OpenSky : Bruxelles, lundi 23 novembre (~220 départs manquants, non récupérables).
- Passagers et remplissage : moyennes publiées, pas d'observation (voir la sensibilité ci-dessus).
- Pas de vent, de masse réelle ni de trajectoire réelle ; traînées de condensation non comptées.

## Sources principales

- OpenSky Network, API REST : https://opensky-network.org
- OpenAP (TU Delft) : https://openap.dev
- Transport & Environment, *Private jets: can the super rich supercharge zero-emission aviation?* (2021, mis à jour en 2024)
- Conklin & de Decker, coûts d'exploitation des jets d'affaires
- ADEME, Base Empreinte et impactco2.fr ; SNCF Voyageurs, méthodologie Infoges (2025)
- Insee, empreinte carbone des Français (2024)

## Crédits

Questions, choix de méthode, vérification des sources et des chiffres : Noah Rebyffé. Code écrit avec l'aide de Claude (Anthropic).

## Licence

Code sous licence MIT (voir [LICENSE](LICENSE)). Les données OpenSky restent soumises aux conditions d'utilisation d'OpenSky Network.
