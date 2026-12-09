"""Hypothèses et constantes du projet. Tout ce qui est modifiable est ici.

Chaque valeur marquée (HYPOTHÈSE) est un choix méthodologique à citer
dans le dashboard / le post LinkedIn.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data"
REF = DATA / "reference"
RAW = DATA / "raw"
PROCESSED = DATA / "processed"
OUTPUTS = DATA / "outputs"
DEMO = DATA / "demo"

# --- Conversion carburant -> CO2 ---------------------------------------
# Facteur standard utilisé pour le kérosène (kg de CO2 par kg de carburant).
CO2_PER_KG_FUEL = 3.16
# NB : on ne compte que le CO2 direct. Les effets hors-CO2 (traînées, NOx)
# sont exclus de cette V1 ; à mentionner dans toute communication.

# --- Distance -----------------------------------------------------------
# (HYPOTHÈSE) La distance réelle volée dépasse l'orthodromie (routes aériennes,
# approches). 5 % est une valeur de départ à affiner/sourcer.
ROUTE_EXTENSION = 1.05

# --- Passagers ----------------------------------------------------------
# (HYPOTHÈSE) Taux de remplissage des vols commerciaux, trois scénarios.
LOAD_FACTOR = {"bas_impact": 0.90, "central": 0.82, "haut_impact": 0.70}
# Passagers dans un jet privé. Source : Transport & Environment, « Private jets »
# (2021, addendum 2024), p. 12, d'après une étude du secteur : 41 % des vols privés
# sont à vide (repositionnement), les autres transportent 4,7 passagers en moyenne.
# - central     : moyenne par vol, vols à vide compris : 0,59 x 4,7 = 2,77 passagers.
#                 Le CO2 des vols à vide est ainsi imputé aux passagers transportés.
# - bas_impact  : 4,7 passagers (vols à vide ignorés).
# - haut_impact : 1 seul passager (HYPOTHÈSE, borne haute).
PAX_PRIVATE = {"bas_impact": 4.7, "central": round(0.59 * 4.7, 2), "haut_impact": 1}
# Masse passager + bagages (kg) pour estimer la masse au décollage.
PAYLOAD_KG_PER_PAX = 100

# --- Vols évitables en train ---------------------------------------------
# Un vol est "évitable" si la paire d'aéroports figure dans
# data/reference/train_alternatives.csv avec un temps de train <= ce seuil.
TRAIN_MAX_HOURS = 3.0

# --- Équivalence "Français moyen" ------------------------------------------
# Empreinte carbone annuelle moyenne d'un Français (t CO2e / an).
# Valeur Insee/SDES pour 2024 : 8,2 t. Les sources varient (9,4 t en 2023
# selon une autre méthode) : citer l'année et la source dans la communication.
FR_FOOTPRINT_T_PER_YEAR = 8.2
