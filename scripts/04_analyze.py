"""Produce the two public-facing analyses and the key figures.

1. Flights replaceable by train (airport pairs with a train <= TRAIN_MAX_HOURS).
2. Private jets vs airliners: CO2 per passenger, in days of an average French
   person's footprint, for the three passenger scenarios.

Outputs in <data-dir>/outputs/: CSV files, headlines.md and summary.json.
"""
import json

import pandas as pd
from _common import base_parser, ref_file

from ecoflights import config
from ecoflights.config import SCENARIOS

BANDS = [(0, 500, "< 500 km"), (500, 1500, "500-1500 km"), (1500, 1e9, "> 1500 km")]
CMP_RANGE_KM = (300, 1500)  # distance range of the private jet / airliner comparison


def band(d):
    for lo, hi, name in BANDS:
        if lo <= d < hi:
            return name


def median_per_pax(df, category, scenario, lo, hi):
    sel = df[(df.category == category) & df.dist_gc_km.between(lo, hi)]
    return sel[f"co2_kg_per_pax_{scenario}"].median()


if __name__ == "__main__":
    args = base_parser(__doc__).parse_args()
    df = pd.read_csv(args.data_dir / "processed" / "flights_co2.csv")
    df = df.dropna(subset=["co2_kg"])
    out = args.data_dir / "outputs"
    out.mkdir(parents=True, exist_ok=True)
    kg_per_day = config.FR_FOOTPRINT_T_PER_YEAR * 1000 / 365  # average French person
    n_days = df["date"].nunique()
    # Actual coverage: airport-day files collected (a day can be partial)
    raw = sorted((args.data_dir / "raw" / "departures").glob("*.json"))
    n_files = len(raw)
    n_airports = len({f.stem.split("_")[0] for f in raw})

    # ---- 1. Flights replaceable by train ------------------------------------
    tr = pd.read_csv(ref_file(args.data_dir, "train_alternatives.csv"))
    tr = tr[tr["train_hours"] <= config.TRAIN_MAX_HOURS]
    pairs = {frozenset((a, b)): (ca, cb, h) for a, b, ca, cb, h in
             zip(tr.airport_a, tr.airport_b, tr.city_a, tr.city_b, tr.train_hours)}
    df["pair"] = [frozenset((a, b)) for a, b in zip(df.dep, df.arr)]
    av = df[df["pair"].isin(pairs)].copy()
    av["city_a"] = av["pair"].map(lambda p: pairs[p][0])
    av["city_b"] = av["pair"].map(lambda p: pairs[p][1])
    av["train_hours"] = av["pair"].map(lambda p: pairs[p][2])
    av_c = av[av["category"] == "commercial"]
    by_route = (
        av_c.groupby(["city_a", "city_b", "train_hours"])
        .agg(flights=("co2_kg", "size"), co2_total_t=("co2_kg", lambda s: s.sum() / 1000),
             co2_per_pax_kg=("co2_kg_per_pax_central", "mean"))
        .reset_index().sort_values("co2_total_t", ascending=False)
    )
    by_route.to_csv(out / "avoidable_by_train.csv", index=False)
    av_c.drop(columns="pair").to_csv(out / "avoidable_flights.csv", index=False)
    co2_av_t = av_c["co2_kg"].sum() / 1000
    av_j = av[av["category"] == "private_jet"]  # private jets on a train-feasible route
    av_j.drop(columns="pair").to_csv(out / "avoidable_private_jets.csv", index=False)
    co2_all_c_t = df[df["category"] == "commercial"]["co2_kg"].sum() / 1000

    # ---- 2. Private jets vs airliners ----------------------------------------
    df["band"] = df["dist_gc_km"].map(band)
    cmp_ = (
        df[df["category"].isin(["commercial", "private_jet"])].groupby(["category", "band"])
        .agg(flights=("co2_kg", "size"),
             **{f"co2_pax_{s}_kg": (f"co2_kg_per_pax_{s}", "mean") for s in SCENARIOS})
        .reset_index()
    )
    cmp_.to_csv(out / "private_vs_commercial.csv", index=False)

    jets = df[df["category"] == "private_jet"].copy()
    jets["days_of_french_footprint"] = jets["co2_kg_per_pax_central"] / kg_per_day
    jets_top = jets.sort_values("co2_kg_per_pax_central", ascending=False).head(25)
    jets_top[["date", "typecode", "dep", "arr", "dist_gc_km", "co2_kg",
              "co2_kg_per_pax_central", "days_of_french_footprint", "fuel_method"]].to_csv(
        out / "private_top_flights.csv", index=False)
    short = jets[jets["dist_gc_km"] < 300]

    # Ratio per scenario: both sides use the same scenario (low: 4.7 passengers per
    # jet and 90 % load factor; high: 1 passenger and 70 %).
    ratios = {}
    for s in SCENARIOS:
        p = median_per_pax(df, "private_jet", s, *CMP_RANGE_KM)
        c = median_per_pax(df, "commercial", s, *CMP_RANGE_KM)
        ratios[s] = {"private_jet_kg": round(p), "commercial_kg": round(c),
                     "ratio": round(p / c, 1)} if pd.notna(p) and pd.notna(c) and c else None
    p_med = ratios["central"]["private_jet_kg"] if ratios["central"] else None
    c_med = ratios["central"]["commercial_kg"] if ratios["central"] else None

    # ---- Key figures ----------------------------------------------------------
    summary = {
        "days_covered": int(n_days),
        "period": [str(df["date"].min()), str(df["date"].max())],
        "airport_day_files": n_files,
        "airports": n_airports,
        "flights_analysed": int(len(df)),
        "commercial": {"flights": int((df.category == "commercial").sum()),
                       "co2_total_t": round(co2_all_c_t, 1)},
        "replaceable_by_train": {
            "flights": int(len(av_c)), "co2_t": round(co2_av_t, 1),
            "share_of_commercial_co2": round(co2_av_t / co2_all_c_t, 4) if co2_all_c_t else None,
            "train_max_hours": config.TRAIN_MAX_HOURS},
        "cargo": {"flights": int((df.category == "cargo").sum()),
                  "co2_total_t": round(df.loc[df.category == "cargo", "co2_kg"].sum() / 1000, 1)},
        "private_jets_on_train_routes": {"flights": int(len(av_j)),
                                         "co2_t": round(av_j["co2_kg"].sum() / 1000, 1)},
        "private_jets": {"flights": int(len(jets)),
                         "co2_total_t": round(jets["co2_kg"].sum() / 1000, 1),
                         "flights_under_300km": int(len(short))},
        "private_vs_commercial_median_per_pax": {
            "distance_km": list(CMP_RANGE_KM), **ratios},
        "assumptions": {"private_jet_pax": config.PAX_PRIVATE,
                        "load_factor": config.LOAD_FACTOR,
                        "route_extension": config.ROUTE_EXTENSION,
                        "french_footprint_t_per_year": config.FR_FOOTPRINT_T_PER_YEAR},
        "share_of_co2_from_bizjet_table": round(
            df.loc[df.fuel_method == "bizjet_table", "co2_kg"].sum() / df["co2_kg"].sum(), 3),
    }
    (out / "summary.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False),
                                      encoding="utf-8")

    top = jets_top.iloc[0] if len(jets_top) else None
    lo_km, hi_km = CMP_RANGE_KM
    lines = ["# Key figures (collected sample, not all traffic)\n"]
    lines.append(f"- Period: {df['date'].min()} to {df['date'].max()}; {n_airports} airports, "
                 f"{n_files} airport-day files out of {n_airports * n_days}; "
                 f"{len(df)} flights analysed.")
    lines.append(f"- **Flights replaceable by train** (train <= {config.TRAIN_MAX_HOURS:g} h): "
                 f"{len(av_c)} flights, **{co2_av_t:,.0f} t of CO2**"
                 + (f" ({co2_av_t / co2_all_c_t:.1%} of commercial CO2)." if co2_all_c_t else "."))
    if len(av_j):
        lines.append(f"- **Private jets on a train-feasible route** (<= {config.TRAIN_MAX_HOURS:g} h): "
                     f"{len(av_j)} flights, {av_j['co2_kg'].sum() / 1000:,.0f} t of CO2, "
                     f"{av_j['co2_kg_per_pax_central'].median():,.0f} kg per passenger (median, "
                     f"{config.PAX_PRIVATE['central']} passengers).")
    if p_med and c_med:
        lines.append(f"- **Private jet vs airliner** ({lo_km}-{hi_km} km, central scenario: "
                     f"{config.PAX_PRIVATE['central']} passengers / "
                     f"{config.LOAD_FACTOR['central']:.0%} load factor): {p_med:,.0f} kg of CO2 "
                     f"per passenger vs {c_med:,.0f} kg, **x{p_med / c_med:.0f}** (medians).")
        if ratios["low"] and ratios["high"]:
            lines.append(f"  - Range across scenarios: x{ratios['low']['ratio']:.0f} "
                         f"({config.PAX_PRIVATE['low']} passengers per jet) to "
                         f"x{ratios['high']['ratio']:.0f} ({config.PAX_PRIVATE['high']} passenger).")
    if top is not None:
        lines.append(f"- Highest CO2 per passenger: {top.dep}->{top.arr} ({top.typecode}, "
                     f"{top.dist_gc_km:.0f} km), **{top.days_of_french_footprint:.1f} days** "
                     f"of an average French person's footprint, per passenger (central scenario).")
    if len(short):
        lines.append(f"- {len(short)} private jet flights under 300 km.")
    cargo = df[df["category"] == "cargo"]
    if len(cargo):
        lines.append(f"- Cargo (separate category, no passengers): {len(cargo)} flights, "
                     f"{cargo['co2_kg'].sum() / 1000:,.0f} t of CO2.")
    lines.append("\n_Limits: direct CO2 only; passengers and load factors are assumptions; "
                 "jets missing from OpenAP use Conklin & de Decker average fuel flows; "
                 "partial ADS-B and airport coverage._")
    (out / "headlines.md").write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))
