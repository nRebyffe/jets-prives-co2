"""Produit les deux analyses "grand public" + les chiffres-clés.

1. Vols évitables en train (paires d'aéroports avec alternative <= TRAIN_MAX_HOURS).
2. Jets privés vs vols commerciaux : CO2 par passager, en "jours d'un Français moyen".

Sorties dans <data-dir>/outputs/ : CSV pour le dashboard + headlines.md + summary.json.
"""
import json

import pandas as pd

from _common import base_parser, ref_file
from ecoflights import config

BANDS = [(0, 500, "< 500 km"), (500, 1500, "500-1500 km"), (1500, 1e9, "> 1500 km")]


def band(d):
    for lo, hi, name in BANDS:
        if lo <= d < hi:
            return name


if __name__ == "__main__":
    args = base_parser(__doc__).parse_args()
    df = pd.read_csv(args.data_dir / "processed" / "flights_co2.csv")
    df = df.dropna(subset=["co2_kg"])
    out = args.data_dir / "outputs"
    out.mkdir(parents=True, exist_ok=True)
    day_t = config.FR_FOOTPRINT_T_PER_YEAR * 1000 / 365  # kg CO2e par jour, Français moyen
    n_days = df["date"].nunique()
    # Couverture réelle : fichiers aéroport-jour collectés (un jour peut être partiel)
    raw = sorted((args.data_dir / "raw" / "departures").glob("*.json"))
    n_files = len(raw)
    n_airports = len({f.stem.split("_")[0] for f in raw})

    # ---- 1. Vols évitables en train ---------------------------------------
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
        .agg(vols=("co2_kg", "size"), co2_total_t=("co2_kg", lambda s: s.sum() / 1000),
             co2_par_passager_kg=("co2_kg_per_pax_central", "mean"))
        .reset_index().sort_values("co2_total_t", ascending=False)
    )
    by_route.to_csv(out / "avoidable_by_train.csv", index=False)
    av_c.drop(columns="pair").to_csv(out / "avoidable_flights.csv", index=False)
    co2_av_t = av_c["co2_kg"].sum() / 1000
    av_j = av[av["category"] == "jet_prive"]  # jets privés sur un trajet faisable en train
    av_j.drop(columns="pair").to_csv(out / "avoidable_private_jets.csv", index=False)
    co2_all_c_t = df[df["category"] == "commercial"]["co2_kg"].sum() / 1000

    # ---- 2. Jets privés vs commerciaux --------------------------------------
    df["tranche"] = df["dist_gc_km"].map(band)
    cmp_ = (
        df[df["category"].isin(["commercial", "jet_prive"])].groupby(["category", "tranche"])
        .agg(vols=("co2_kg", "size"),
             co2_pax_bas_kg=("co2_kg_per_pax_bas_impact", "mean"),
             co2_pax_central_kg=("co2_kg_per_pax_central", "mean"),
             co2_pax_haut_kg=("co2_kg_per_pax_haut_impact", "mean"))
        .reset_index()
    )
    cmp_.to_csv(out / "private_vs_commercial.csv", index=False)

    jets = df[df["category"] == "jet_prive"].copy()
    jets["jours_francais_moyen"] = jets["co2_kg_per_pax_central"] / day_t
    jets_top = jets.sort_values("co2_kg_per_pax_central", ascending=False).head(25)
    jets_top[["date", "typecode", "dep", "arr", "dist_gc_km", "co2_kg",
              "co2_kg_per_pax_central", "jours_francais_moyen", "fuel_method"]].to_csv(
        out / "private_top_flights.csv", index=False)
    short = jets[jets["dist_gc_km"] < 300]

    # ---- Chiffres-clés ----------------------------------------------------------
    med = lambda c, lo, hi: df[(df.category == c) & (df.dist_gc_km.between(lo, hi))][
        "co2_kg_per_pax_central"].median()
    p_med, c_med = med("jet_prive", 300, 1500), med("commercial", 300, 1500)
    summary = {
        "jours_couverts": int(n_days),
        "periode": [str(df["date"].min()), str(df["date"].max())],
        "fichiers_aeroport_jour": n_files,
        "aeroports": n_airports,
        "vols_analyses": int(len(df)),
        "commercial": {"vols": int((df.category == "commercial").sum()),
                       "co2_total_t": round(co2_all_c_t, 1)},
        "vols_evitables_train": {"vols": int(len(av_c)), "co2_t": round(co2_av_t, 1),
                                 "part_du_co2_commercial": round(co2_av_t / co2_all_c_t, 4) if co2_all_c_t else None,
                                 "seuil_train_heures": config.TRAIN_MAX_HOURS},
        "cargo": {"vols": int((df.category == "cargo").sum()),
                  "co2_total_t": round(df.loc[df.category == "cargo", "co2_kg"].sum() / 1000, 1)},
        "jets_prives_evitables_train": {"vols": int(len(av_j)),
                                        "co2_t": round(av_j["co2_kg"].sum() / 1000, 1)},
        "jets_prives": {"vols": int(len(jets)), "co2_total_t": round(jets["co2_kg"].sum() / 1000, 1),
                        "vols_moins_de_300km": int(len(short)),
                        "co2_pax_median_300_1500km_kg": round(p_med, 0) if pd.notna(p_med) else None,
                        "commercial_co2_pax_median_300_1500km_kg": round(c_med, 0) if pd.notna(c_med) else None,
                        "ratio_median": round(p_med / c_med, 1) if pd.notna(p_med) and c_med else None},
        "hypotheses": {"pax_jet_prive_central": config.PAX_PRIVATE["central"],
                       "taux_remplissage_central": config.LOAD_FACTOR["central"],
                       "extension_route": config.ROUTE_EXTENSION,
                       "empreinte_francais_t_an": config.FR_FOOTPRINT_T_PER_YEAR},
        "part_co2_estimee_par_table": round(
            df.loc[df.fuel_method == "table_estimation", "co2_kg"].sum() / df["co2_kg"].sum(), 3),
    }
    (out / "summary.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False))

    ex = jets_top.iloc[0] if len(jets_top) else None
    lines = ["# Chiffres-clés (échantillon collecté, pas l'ensemble du trafic)\n"]
    lines.append(f"- Période : du {df['date'].min()} au {df['date'].max()} ; {n_airports} aéroports, "
                 f"{n_files} fichiers aéroport-jour sur {n_airports * n_days} possibles ; "
                 f"{len(df)} vols analysés.")
    lines.append(f"- **Vols évitables en train** (alternative <= {config.TRAIN_MAX_HOURS:g} h) : "
                 f"{len(av_c)} vols, **{co2_av_t:,.0f} t de CO2**"
                 + (f" ({co2_av_t / co2_all_c_t:.1%} du CO2 des vols commerciaux collectés)." if co2_all_c_t else "."))
    if len(av_j):
        lines.append(f"- **Jets privés sur un trajet faisable en train** (<= {config.TRAIN_MAX_HOURS:g} h) : "
                     f"{len(av_j)} vols, {av_j['co2_kg'].sum() / 1000:,.0f} t de CO2, soit "
                     f"{av_j['co2_kg_per_pax_central'].median():,.0f} kg par passager (médiane, "
                     f"{config.PAX_PRIVATE['central']} passagers).")
    if pd.notna(p_med) and pd.notna(c_med) and c_med:
        lines.append(f"- **Jet privé vs avion de ligne** (300-1500 km, scénario central : "
                     f"{config.PAX_PRIVATE['central']} passagers / taux de remplissage "
                     f"{config.LOAD_FACTOR['central']:.0%}) : {p_med:,.0f} kg de CO2 par passager "
                     f"contre {c_med:,.0f} kg, soit **x{p_med / c_med:.0f}** (médianes).")
    if ex is not None:
        lines.append(f"- Vol le plus émetteur par passager : {ex.dep}->{ex.arr} ({ex.typecode}, "
                     f"{ex.dist_gc_km:.0f} km), **{ex.jours_francais_moyen:.1f} jours** "
                     f"de l'empreinte moyenne d'un Français, par passager (scénario central).")
    if len(short):
        lines.append(f"- {len(short)} vols de jets privés de moins de 300 km.")
    cargo = df[df["category"] == "cargo"]
    if len(cargo):
        lines.append(f"- Cargo (catégorie à part, sans passagers) : {len(cargo)} vols, "
                     f"{cargo['co2_kg'].sum() / 1000:,.0f} t de CO2.")
    lines.append("\n_Limites : CO2 direct uniquement ; passagers et taux de remplissage = hypothèses ; "
                 "jets absents d'OpenAP = débits moyens Conklin & de Decker ; "
                 "couverture ADS-B et aéroports collectés partielle._")
    (out / "headlines.md").write_text("\n".join(lines))
    print("\n".join(lines))
