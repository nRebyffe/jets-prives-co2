"""Calcul carburant -> CO2 -> CO2 par passager (trois scénarios).

Cargo : CO2 calculé, mais aucun passager (colonnes par passager vides). La masse
transportée est approchée par celle d'un vol passager rempli au taux central :
le fret réel est souvent plus lourd, le CO2 cargo est donc probablement sous-estimé.
"""
import numpy as np
import pandas as pd

from . import config
from .fuel import estimate_fuel_kg, typical_seats

SCENARIOS = ("bas_impact", "central", "haut_impact")
CATEGORIES_CO2 = ("commercial", "jet_prive", "cargo")


def pax_scenarios(category: str, seats: float | None) -> dict:
    if category == "jet_prive":
        return dict(config.PAX_PRIVATE)
    if category == "cargo" or seats is None:
        return {s: np.nan for s in SCENARIOS}
    return {s: seats * lf for s, lf in config.LOAD_FACTOR.items()}


def compute_row(typecode: str, category: str, dist_km: float) -> dict:
    seats = typical_seats(typecode)
    pax = pax_scenarios(category, seats)
    if category == "cargo":  # masse équivalente à un vol passager au taux central
        load = seats * config.LOAD_FACTOR["central"] if seats else float("nan")
    else:
        load = pax["central"]
        if load is None or np.isnan(load):
            load = 2 if category == "jet_prive" else float("nan")
    fuel, method = (
        estimate_fuel_kg(typecode, dist_km, load)
        if not np.isnan(load)
        else (float("nan"), "non_couvert")
    )
    co2 = fuel * config.CO2_PER_KG_FUEL
    out = {
        "seats_typical": seats,
        "fuel_kg": fuel,
        "fuel_method": method,
        "co2_kg": co2,
    }
    for s in SCENARIOS:
        out[f"pax_{s}"] = pax[s]
        out[f"co2_kg_per_pax_{s}"] = co2 / pax[s] if pax[s] and not np.isnan(co2) else np.nan
    return out


def add_co2(df: pd.DataFrame) -> pd.DataFrame:
    """Ajoute les colonnes CO2 aux vols commerciaux, jets privés et cargo."""
    df = df[df["category"].isin(CATEGORIES_CO2)].copy()
    rows = [
        compute_row(t, c, d)
        for t, c, d in zip(df["typecode"], df["category"], df["dist_km"])
    ]
    return pd.concat([df.reset_index(drop=True), pd.DataFrame(rows)], axis=1)
