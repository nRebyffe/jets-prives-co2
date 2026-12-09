# Jets privés et CO₂ : une semaine de vols européens passée au crible

Projet personnel de **Noah Rebyffé**. Il estime le CO₂ des vols au départ de 23 aéroports européens, à partir des données ouvertes de l'**API OpenSky Network** et du modèle de performance ouvert **OpenAP**. Il répond à deux questions :

1. Combien émet un passager de **jet privé**, comparé à un passager d'avion de ligne ?
2. Combien de vols auraient pu être remplacés par un **train de moins de 3 h** ?

Pas de scraping : toutes les données de vol viennent de l'API officielle OpenSky (compte gratuit, authentification OAuth2, quota respecté).

## Résultats (22 au 28 novembre 2026, 23 aéroports)

| Chiffre | Valeur |
|---|---|
| Vols analysés | 27 480 (sur 34 271 départs captés) |
| CO₂ par passager, jet privé vs avion de ligne (300–1 500 km, médianes) | **930 kg contre 69 kg, soit ×13** |
| Vols de jets privés | 1 898, soit 8 970 t de CO₂ (l'empreinte annuelle de 1 094 Français) |
| Jets privés de moins de 300 km | 275 |
| Jets privés sur un trajet faisable en train (< 3 h) | 143 vols, 655 kg de CO₂ par passager |
| Vol record par passager | Londres-Luton → Singapour en Bombardier Global 7500 : 23,7 t par passager, presque 3 ans d'empreinte d'un Français |
| Vols de ligne remplaçables par un train < 3 h | 984 vols, 0,6 % du CO₂ des vols commerciaux suivis |

Paris → Londres, CO₂ par personne : jet privé 693 kg, avion de ligne 34 kg, voiture 30 kg (2,2 occupants), car 17 kg, Eurostar 2 kg.

Ces chiffres sont des **minimums sur un échantillon** : une semaine, 23 aéroports, et certains jets masquent leur identité.

## Méthode en bref

- **Vols** : départs par aéroport et par jour (`/flights/departure`), type d'avion via la base d'immatriculations OpenSky.
- **Catégorie** : le type d'avion prime sur l'indicatif, car les opérateurs de jets utilisent souvent des indicatifs « compagnie ». Vols d'État et militaires exclus, cargo compté à part.
- **Carburant** :
  - avions de ligne : OpenAP, recalé sur 114 valeurs publiées (41 types, tous à moins de 15 % d'écart) ;
  - jets d'affaires : débits horaires moyens Conklin & de Decker et constructeurs (`data/reference/bizjet_fuel_table.csv`).
- **CO₂** : 3,16 kg par kg de kérosène. Combustion seule, sans traînées ni fabrication : l'estimation est prudente.
- **Passagers** (jamais observés) :
  - avion de ligne : sièges typiques × 82 % ;
  - jet privé : 2,77 passagers par vol, soit 41 % de vols à vide et 4,7 passagers sinon (Transport & Environment, 2021, mis à jour en 2024).
- **Équivalence** : 8,2 t CO₂e par Français et par an (Insee, 2024).

Le détail de chaque choix, des erreurs trouvées et de leur correction est dans le **[journal de méthode](docs/journal_methodo.md)**.

## Structure

```
src/ecoflights/      bibliothèque : client OpenSky, classification, carburant, CO₂, géographie
scripts/             pipeline numéroté 00 → 04, plus validation et données de démo
data/reference/      tables sourcées (débits des jets, références carburant, liaisons train, comparatif modes)
docs/                journal de méthode
tests/               tests du calcul (pytest)
visuel/              générateur du carrousel LinkedIn
```

| Étape | Script | Sortie |
|---|---|---|
| 0. Données de référence (une fois) | `scripts/00_fetch_reference.py` | `airports.csv`, `aircraft_db.csv` |
| 1. Collecte OpenSky | `scripts/01_collect_flights.py` | `data/raw/departures/*.json` |
| 2. Nettoyage, type, distance, catégorie | `scripts/02_enrich_clean.py` | `data/processed/flights_clean.csv` |
| 3. Carburant et CO₂ | `scripts/03_compute_co2.py` | `data/processed/flights_co2.csv` |
| 4. Analyses et chiffres clés | `scripts/04_analyze.py` | `data/outputs/` |

## Reproduire

Python 3.11 ou plus.

```bash
python -m venv .venv
source .venv/bin/activate          # Windows : .venv\Scripts\activate
pip install -r requirements.txt
pytest

# Essai sans compte OpenSky, sur des vols inventés (ne jamais publier ces chiffres)
python scripts/make_demo_data.py --data-dir data/demo
python scripts/02_enrich_clean.py --data-dir data/demo
python scripts/03_compute_co2.py --data-dir data/demo
python scripts/04_analyze.py --data-dir data/demo

# Vraies données
python scripts/00_fetch_reference.py
export OPENSKY_CLIENT_ID=...        # identifiants API de votre compte OpenSky
export OPENSKY_CLIENT_SECRET=...
python scripts/01_collect_flights.py --start 2026-11-22 --days 7
python scripts/02_enrich_clean.py && python scripts/03_compute_co2.py && python scripts/04_analyze.py
```

Quota OpenSky : 4 000 crédits par jour, environ 30 par appel. Une journée de collecte sur 23 aéroports coûte environ 700 crédits. Les fichiers déjà téléchargés ne sont jamais redemandés : la collecte reprend où elle s'était arrêtée.

Les données brutes et les résultats par vol ne sont pas versionnés : ils se régénèrent avec le pipeline, et les conditions d'OpenSky encadrent leur redistribution.

## Limites

- Échantillon : une semaine, 23 aéroports, couverture ADS-B inégale.
- Jets privés sous-comptés : certains sont masqués des sites de suivi.
- Passagers et remplissage : moyennes publiées, pas d'observation.
- Pas de vent, de masse réelle ni de trajectoire réelle ; traînées de condensation non comptées.

## Sources principales

- OpenSky Network, API REST : https://opensky-network.org
- OpenAP (TU Delft) : https://openap.dev
- Transport & Environment, *Private jets: can the super rich supercharge zero-emission aviation?* (2021, mis à jour en 2024)
- Conklin & de Decker, coûts d'exploitation des jets d'affaires
- ADEME, Base Empreinte et impactco2.fr ; SNCF Voyageurs, méthodologie Infoges (2025)
- Insee, empreinte carbone des Français (2024)

## Licence

Code sous licence MIT (voir [LICENSE](LICENSE)). Les données OpenSky restent soumises aux conditions d'utilisation d'OpenSky Network.
