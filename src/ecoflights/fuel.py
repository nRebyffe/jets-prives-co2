"""Estimation du carburant brûlé par vol (hors roulage au sol).

Colonne `fuel_method` :
- "openap"             : montée + descente générées par OpenAP (modèle WRAP),
                         croisière intégrée avec le débit carburant OpenAP.
                         Vols courts : montée/descente tronquées à la distance.
- "openap_approx"      : type absent du modèle cinématique OpenAP -> débit de
                         croisière OpenAP (Mach borné par le MMO du type) + 0,35 h
                         forfaitaires pour montée/descente.
- "openap_proxy"       : avion de ligne absent d'OpenAP, calculé avec un modèle
                         de la même famille et de taille proche (FUEL_PROXY).
                         Pour les versions "neo"/remotorisées, le proxy est
                         l'ancienne génération : surestimation (~10-15 %),
                         donc prudente pour la comparaison jet privé / ligne.
- "openap_ajuste"      : avion sans équivalent proche dans OpenAP, calculé avec un
                         modèle de référence corrigé par un gain PAR SIÈGE publié
                         par le constructeur (FUEL_SCALED). Ex. A220 : A319 OpenAP
                         × 0,75 par siège (Airbus : -25 % par siège vs génération
                         précédente), 145 sièges (Airbus : 130-160).
                         A320neo/A321neo/A319neo : version ceo × 0,80 par siège
                         (Airbus : -20 %), le modèle neo d'OpenAP étant trop optimiste.
- "table_estimation"   : débit moyen (kg/h) de data/reference/bizjet_fuel_table.csv.
                         Source : moyennes Conklin & de Decker (gal/h, incluant
                         démarrage, roulage et décollage), 1 gal US = 3,04 kg.
                         Durée = distance / vitesse de croisière + 0,25 h.
- "non_couvert"        : type inconnu -> NaN, compté dans le rapport de couverture.
"""
from functools import lru_cache

import numpy as np
import pandas as pd
from openap import FlightGenerator, FuelFlow, prop

from . import config
from .classify import BIZJET_TYPES

KT_TO_MS = 0.514444
SOUND_SPEED_KT_FL350 = 573  # vitesse du son à ~FL350 (kt)
MACH_CRUISE_MAX = 0.80      # (HYPOTHÈSE) Mach de croisière plafonné, borné par le MMO du type
_TABLE = None

# Avions de ligne absents d'OpenAP -> modèle OpenAP de la même famille, taille proche.
# Pas de proxy quand l'écart est trop grand (A220, A340-600, turbopropulseurs...).
FUEL_PROXY = {
    "A338": "A332", "A339": "A333",   # A330neo -> A330 (ancienne génération)
    "A35K": "A359",                   # A350-1000 -> A350-900
    "B78X": "B789",                   # 787-10 -> 787-9
    "B753": "B752",                   # 757-300 -> 757-200
    "B764": "B763",                   # 767-400 -> 767-300
    "B736": "B737",                   # 737-600 -> 737-700
    "E295": "E195", "E75S": "E75L",   # E2 / variantes -> E-Jets
    "CRJ7": "CRJ9", "CRJX": "CRJ9",   # CRJ700 / CRJ1000 -> CRJ900
    "CRJ1": "CRJ2",                   # CRJ100 -> CRJ200
    "E135": "E145",                   # ERJ-135 -> ERJ-145 (recalage ERJ, écart -> +6/+7 %)
    # Proxys IMPOSÉS : sans eux, OpenAP substitue en silence un modèle inadapté
    # (A300-600 -> A330-200, A310 -> A318). Remplacés par le concurrent direct de
    # Boeing, de même taille et de même génération.
    "A306": "B763",                   # A300-600 -> 767-300ER
    "A310": "B762",                   # A310 -> 767-200ER
}

# Avions sans équivalent proche : (modèle OpenAP de référence, facteur carburant
# PAR SIÈGE vs la référence, sièges typiques du type). Sources dans journal_methodo.md.
# Recoupement A220-300 : ~2,7 t pour 1 000 km, cohérent avec les ordres de grandeur
# opérateurs ; le proxy A320neo d'OpenAP donnait 25 % de moins (jugé trop optimiste).
FUEL_SCALED = {
    "BCS3": ("A319", 0.75, 145),  # A220-300 : Airbus -25 %/siège, 130-160 sièges
    "BCS1": ("A319", 0.75, 120),  # A220-100 : Airbus -25 %/siège, 100-135 sièges
    # Famille A320neo : les modèles OpenAP a19n/a20n/a21n donnent -41 à -44 % par siège
    # vs la version "ceo", contre -20 % annoncés par Airbus (les MAX de Boeing, eux,
    # restent cohérents à -17/-21 %). Cause : le débit carburant en croisière est
    # extrapolé des mesures moteur au sol (LTO), où les moteurs neo gagnent bien plus
    # qu'en croisière. On repart donc de la version ceo, corrigée du gain Airbus.
    # Sièges = ceux d'OpenAP pour la version neo.
    "A19N": ("A319", 0.80, 135),
    "A20N": ("A320", 0.80, 165),
    "A21N": ("A321", 0.80, 200),
    # A340-600 : même consommation par siège que l'A340-300 (HYPOTHÈSE, pas de valeur
    # de référence publiée), 340 sièges (Airbus : 320-380). 6 vols sur la semaine.
    "A346": ("A343", 1.00, 340),
}

# Sièges typiques corrigés : OpenAP calcule l'ATR 72 via l'ERJ-145 et lui attribue
# 50 sièges, contre 68 à 78 en réalité (ATR).
SEATS_OVERRIDE = {"AT72": 70, "AT75": 70, "AT76": 70}

# Recalage sur valeurs de référence publiées (Wikipedia « Fuel economy in aircraft »,
# section Example values : données constructeurs, ICCT, presse spécialisée ; relevé
# du 01/12/2026). Appliqué seulement si l'écart médian du modèle dépasse 15 % ;
# facteur = 1 / (1 + écart médian). Détail : docs/journal_methodo.md.
FUEL_CALIBRATION = {
    "B772": 1 / 1.74,  # 777-200ER : modèle +74 % (4 références)
    "B77W": 1 / 1.53,  # 777-300ER : modèle +53 % (3 références)
    "B77L": 1 / 1.53,  # 777-200LR / 777F : même base OpenAP que le 777-300ER
    "B773": 1 / 1.53,  # 777-300 : idem
    "A359": 1 / 1.27,  # A350-900 : modèle +27 % (3 références)
    "B789": 1 / 1.27,  # 787-9 : modèle +27 % (6 références)
    "B78X": 1 / 1.22,  # 787-10 (proxy 787-9) : modèle +22 % (3 références)
    # Ajouts du 05/12/2026 (mêmes sources ; OpenAP calcule CRJ et ATR via l'ERJ-145)
    "CRJ2": 1 / 0.65,  # CRJ200 : modèle -35 % (2 références)
    "CRJ1": 1 / 0.65,  # CRJ100 (proxy CRJ200) : idem
    "CRJ9": 1 / 0.68,  # CRJ900 : modèle -32 % (2 références)
    "CRJ7": 1 / 0.77,  # CRJ700 (proxy CRJ900) : modèle -23 % (2 références)
    "CRJX": 1 / 0.79,  # CRJ1000 (proxy CRJ900) : modèle -21 % (1 référence)
    "E145": 1 / 0.78,  # ERJ-145 : modèle -22 % (2 références)
    "E135": 1 / 0.78,  # ERJ-135 (proxy ERJ-145) : même recalage
    "B762": 1 / 1.36,  # 767-200ER : modèle +36 % (3 références)
    "A310": 1 / 1.36,  # A310 (proxy 767-200ER) : même recalage
    "B763": 1 / 1.26,  # 767-300ER : modèle +26 % (3 références)
    "A306": 1 / 1.26,  # A300-600 (proxy 767-300ER) : même recalage
    "B764": 1 / 1.20,  # 767-400ER (proxy 767-300) : modèle +20 % (3 références)
    "B744": 1 / 1.23,  # 747-400 : modèle +23 % (4 références)
    "A343": 1 / 1.23,  # A340-300 : modèle +23 % (2 références)
    "A346": 1 / 1.23,  # A340-600 (A340-300 ajusté) : même recalage
}


def _table() -> pd.DataFrame:
    global _TABLE
    if _TABLE is None:
        _TABLE = pd.read_csv(config.REF / "bizjet_fuel_table.csv").set_index("typecode")
    return _TABLE


def openap_code(typecode: str) -> str | None:
    """Code OpenAP (minuscule) si le type est supporté, sinon None.

    Les synonymes OpenAP (ex. A21N -> A320) sont acceptés pour les avions de ligne,
    mais JAMAIS pour les jets d'affaires (GLF5 ne doit pas devenir GLF6).
    """
    t = (typecode or "").lower()
    try:
        prop.aircraft(t)
        return t
    except Exception:
        pass
    if t.upper() in BIZJET_TYPES:
        return None
    try:
        prop.aircraft(t, use_synonym=True)
        return t
    except Exception:
        return None


def _resolve(typecode: str) -> tuple[str | None, bool]:
    """(code OpenAP, via_proxy) : le proxy FUEL_PROXY s'il existe (prioritaire sur les
    synonymes silencieux d'OpenAP), sinon le type lui-même."""
    proxy = FUEL_PROXY.get((typecode or "").strip().upper())
    if proxy:
        return openap_code(proxy), True
    return openap_code(typecode), False


def _openap_seats(code: str) -> float:
    p = prop.aircraft(code, use_synonym=True)["pax"]
    return (p["low"] + p["high"]) / 2


def typical_seats(typecode: str) -> float | None:
    t = (typecode or "").strip().upper()
    if t in SEATS_OVERRIDE:
        return float(SEATS_OVERRIDE[t])
    if t in FUEL_SCALED:
        return float(FUEL_SCALED[t][2])
    code, _ = _resolve(typecode)
    if code:
        return _openap_seats(code)
    return float(_table().loc[t, "seats"]) if t in _table().index else None


@lru_cache(maxsize=None)
def _profiles(code: str):
    """Montée et descente complètes (jusqu'à l'altitude de croisière par défaut)."""
    fg = FlightGenerator(code, use_synonym=True)
    climb = fg.climb(dt=10)
    descent = fg.descent(dt=10)
    return climb, descent


def _flow(ff, mass, df):
    return ff.enroute(
        mass=np.full(len(df), mass),
        tas=df["groundspeed"].to_numpy(),  # kt, vent nul
        alt=df["altitude"].to_numpy(),
        vs=df["vertical_rate"].to_numpy(),
    )


@lru_cache(maxsize=None)
def _fuel_openap(code: str, dist_km: int, payload_kg: int):
    ac = prop.aircraft(code, use_synonym=True)
    ff = FuelFlow(code, use_synonym=True)
    dt = 10
    try:
        climb, descent = _profiles(code)
    except Exception:
        climb = None

    fuel = 2.0 * dist_km  # départ grossier (kg), affiné par itération
    for _ in range(3):
        mass = min(ac["oew"] + payload_kg + 0.5 * fuel, ac["mtow"])
        if climb is None:  # pas de modèle cinématique -> approximation
            mach = min(MACH_CRUISE_MAX, ac["mmo"] - 0.04)
            tas = mach * SOUND_SPEED_KT_FL350
            alt = min(35000, 0.85 * ac["ceiling"] * 3.281)
            flow = ff.enroute(mass=mass, tas=tas, alt=alt, vs=0)
            hours = dist_km / (tas * 1.852) + 0.35
            fuel = float(flow * 3600 * hours)
            method = "openap_approx"
            continue
        method = "openap"
        c = climb[climb["altitude"] > 0]
        d = descent[descent["altitude"] > 0]
        x_climb = c["s"].iloc[-1] / 1000 - c["s"].iloc[0] / 1000
        x_desc = d["s"].iloc[-1] / 1000 - d["s"].iloc[0] / 1000
        if dist_km >= x_climb + x_desc:
            # montée + croisière + descente complètes
            cruise_km = dist_km - x_climb - x_desc
            gs = c["groundspeed"].iloc[-1]
            alt = c["altitude"].iloc[-1]
            cr_flow = float(ff.enroute(mass=mass, tas=gs, alt=alt, vs=0))
            cruise_fuel = cr_flow * (cruise_km * 1000 / (gs * KT_TO_MS))
        else:
            # vol court : on tronque montée et descente proportionnellement
            share = x_climb / (x_climb + x_desc)
            c = c[(c["s"] - c["s"].iloc[0]) / 1000 <= dist_km * share]
            keep_from = (x_desc - dist_km * (1 - share)) * 1000
            d = d[(d["s"] - d["s"].iloc[0]) >= keep_from]
            cruise_fuel = 0.0
        fuel = float(
            np.nansum(_flow(ff, mass, c)) * dt
            + np.nansum(_flow(ff, mass, d)) * dt
            + cruise_fuel
        )
    return fuel, method


def estimate_fuel_kg(typecode: str, dist_km: float, pax: float) -> tuple[float, str]:
    """Carburant (kg) pour un vol de `dist_km` avec `pax` passagers.

    Les types dont le modèle s'écarte de plus de 15 % des valeurs de référence
    publiées sont recalés (FUEL_CALIBRATION) ; la méthode prend le suffixe "_recale".
    """
    fuel, method = _estimate_raw(typecode, dist_km, pax)
    t = (typecode or "").strip().upper()
    if t in FUEL_CALIBRATION and fuel == fuel:
        return fuel * FUEL_CALIBRATION[t], f"{method}_recale"
    return fuel, method


def _estimate_raw(typecode: str, dist_km: float, pax: float) -> tuple[float, str]:
    payload = int(round(pax * config.PAYLOAD_KG_PER_PAX, -2))  # pas de 100 kg
    d = int(round(dist_km / 25) * 25) or 25                    # pas de 25 km
    t = (typecode or "").strip().upper()
    if t in FUEL_SCALED:
        ref, per_seat_factor, seats = FUEL_SCALED[t]
        ref_code = openap_code(ref)
        fuel_ref, _ = _fuel_openap(ref_code, d, payload)
        return fuel_ref * per_seat_factor * seats / _openap_seats(ref_code), "openap_ajuste"
    code, via_proxy = _resolve(typecode)
    if code:
        fuel, method = _fuel_openap(code, d, payload)
        return fuel, ("openap_proxy" if via_proxy else method)
    if t in _table().index:
        r = _table().loc[t]
        hours = dist_km / r["cruise_kmh"] + 0.25  # +15 min montée/descente
        return float(r["fuel_kg_per_h"] * hours), "table_estimation"
    return float("nan"), "non_couvert"


def max_range_km(typecode: str) -> float | None:
    """Rayon d'action de croisière selon OpenAP (km), None si le type n'y est pas."""
    code, _ = _resolve(typecode)
    if not code:
        return None
    try:
        return float(prop.aircraft(code, use_synonym=True)["cruise"]["range"])
    except Exception:
        return None
