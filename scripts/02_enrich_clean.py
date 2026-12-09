"""Nettoie les vols bruts : type d'avion, coordonnées, distance, catégorie.

Sortie : <data-dir>/processed/flights_clean.csv + rapport de couverture.
"""
import json

import pandas as pd

from _common import base_parser, ref_file
from ecoflights import config
from ecoflights.classify import classify_df, is_business_model, normalize_typecode
from ecoflights.geo import haversine_km

# Un vol plus long que 1,2 x le rayon d'action OpenAP du type est physiquement
# impossible sans escale : OpenSky a alors attribué la destination finale d'un vol
# avec escale (ex. A330 Londres -> Melbourne). Ces vols sont écartés et listés.
RANGE_MARGIN = 1.2

if __name__ == "__main__":
    args = base_parser(__doc__).parse_args()
    raw_dir = args.data_dir / "raw" / "departures"

    rows = []
    for f in sorted(raw_dir.glob("*.json")):
        rows += json.loads(f.read_text())
    if not rows:
        raise SystemExit(f"Aucun vol dans {raw_dir}. Lance d'abord 01_collect_flights.py.")
    df = pd.DataFrame(rows).rename(
        columns={"estDepartureAirport": "dep", "estArrivalAirport": "arr"}
    )
    n_raw = len(df)
    df["callsign"] = df["callsign"].fillna("").str.strip().str.upper()
    df["icao24"] = df["icao24"].str.lower()
    df = df.drop_duplicates(["icao24", "firstSeen"])
    df = df.dropna(subset=["dep", "arr"])
    df = df[df["dep"] != df["arr"]]  # on retire les tours de piste / vols locaux

    # Type d'avion
    adb = pd.read_csv(ref_file(args.data_dir, "aircraft_db.csv"), low_memory=False)
    adb.columns = [c.lower() for c in adb.columns]
    keep = [c for c in ("icao24", "typecode", "registration", "operator", "model") if c in adb.columns]
    adb = adb[keep].drop_duplicates("icao24")
    adb["icao24"] = adb["icao24"].str.lower()
    df = df.merge(adb, on="icao24", how="left")
    df["typecode"] = df["typecode"].fillna("").map(normalize_typecode)  # ex. G650 -> GLF6

    # Coordonnées + distance
    ap = pd.read_csv(ref_file(args.data_dir, "airports.csv"))
    ap = ap.rename(columns={"ident": "icao", "latitude_deg": "lat", "longitude_deg": "lon"})
    ap = ap[["icao", "lat", "lon"]].drop_duplicates("icao")
    for side in ("dep", "arr"):
        df = df.merge(
            ap.rename(columns={"icao": side, "lat": f"{side}_lat", "lon": f"{side}_lon"}),
            on=side,
            how="left",
        )
    df = df.dropna(subset=["dep_lat", "arr_lat"])
    df["dist_gc_km"] = haversine_km(df.dep_lat, df.dep_lon, df.arr_lat, df.arr_lon)
    df["dist_km"] = df["dist_gc_km"] * config.ROUTE_EXTENSION
    df = df[df["dist_gc_km"] >= 20]

    import warnings
    warnings.filterwarnings("ignore")
    from ecoflights.fuel import max_range_km
    rng = df["typecode"].map({t: max_range_km(t) for t in df["typecode"].unique() if t})
    # Exception : les versions affaires (ACJ, BBJ) ont des réservoirs supplémentaires.
    vip = df["model"].map(is_business_model) if "model" in df.columns else False
    too_far = (df["dist_gc_km"] > RANGE_MARGIN * rng) & ~vip
    (args.data_dir / "processed").mkdir(parents=True, exist_ok=True)
    df[too_far].assign(rayon_openap_km=rng[too_far]).to_csv(
        args.data_dir / "processed" / "excluded_range.csv", index=False)
    n_far = int(too_far.sum())
    df = df[~too_far]

    df["category"] = classify_df(df)
    df["date"] = pd.to_datetime(df["firstSeen"], unit="s", utc=True).dt.date

    out = args.data_dir / "processed"
    out.mkdir(parents=True, exist_ok=True)
    cols = ["date", "icao24", "callsign", "registration", "operator", "typecode", "model",
            "category", "dep", "arr", "dist_gc_km", "dist_km", "firstSeen", "lastSeen"]
    df[[c for c in cols if c in df.columns]].to_csv(out / "flights_clean.csv", index=False)

    print(f"Vols bruts : {n_raw} -> conservés après nettoyage : {len(df)}")
    print("Par catégorie :\n", df["category"].value_counts().to_string())
    print(f"Écartés (distance > {RANGE_MARGIN} x rayon d'action, escale probable) : {n_far}")
    print(f"Type d'avion connu : {(df['typecode'] != '').mean():.0%}")
    unk = df[(df["category"] == "autre") & (df["typecode"] != "")]["typecode"].value_counts().head(10)
    if len(unk):
        print("Types classés 'autre' les plus fréquents (à ajouter à classify.py si jets) :")
        print(unk.to_string())
