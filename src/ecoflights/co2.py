"""Fuel -> CO2 -> CO2 per passenger, in three scenarios.

Cargo: CO2 is computed but there are no passengers (per-passenger columns stay
empty). The payload is approximated by a passenger flight at the central load
factor: real freight is often heavier, so cargo CO2 is probably underestimated.
"""
import numpy as np
import pandas as pd

from . import config
from .config import SCENARIOS
from .fuel import estimate_fuel_kg, typical_seats

CO2_CATEGORIES = ("commercial", "private_jet", "cargo")


def pax_scenarios(category: str, seats: float | None) -> dict:
    if category == "private_jet":
        return dict(config.PAX_PRIVATE)
    if category == "cargo" or seats is None:
        return {s: np.nan for s in SCENARIOS}
    return {s: seats * lf for s, lf in config.LOAD_FACTOR.items()}


def compute_row(typecode: str, category: str, dist_km: float) -> dict:
    seats = typical_seats(typecode)
    pax = pax_scenarios(category, seats)
    if category == "cargo":  # payload of a passenger flight at the central load factor
        load = seats * config.LOAD_FACTOR["central"] if seats else float("nan")
    else:
        load = pax["central"]
        if load is None or np.isnan(load):
            load = 2 if category == "private_jet" else float("nan")
    fuel, method = (
        estimate_fuel_kg(typecode, dist_km, load)
        if not np.isnan(load)
        else (float("nan"), "not_covered")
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
    """Add the CO2 columns to commercial, private jet and cargo flights."""
    df = df[df["category"].isin(CO2_CATEGORIES)].copy()
    rows = [
        compute_row(t, c, d)
        for t, c, d in zip(df["typecode"], df["category"], df["dist_km"])
    ]
    return pd.concat([df.reset_index(drop=True), pd.DataFrame(rows)], axis=1)
