"""Clean the raw flights: aircraft type, coordinates, distance, category.

Output: <data-dir>/processed/flights_clean.csv + a coverage report.
"""
import json
import warnings

import pandas as pd
from _common import base_parser, ref_file

from ecoflights import config
from ecoflights.classify import classify_df, is_business_model, normalize_typecode
from ecoflights.fuel import max_range_km
from ecoflights.geo import haversine_km

# A flight longer than 1.2 x the type's OpenAP range is impossible without a stop:
# OpenSky then reported the final destination of a multi-leg flight (e.g. an A330
# London -> Melbourne). These flights are dropped and listed.
RANGE_MARGIN = 1.2

if __name__ == "__main__":
    warnings.filterwarnings("ignore")  # OpenAP synonym warnings
    args = base_parser(__doc__).parse_args()
    raw_dir = args.data_dir / "raw" / "departures"

    rows = []
    for f in sorted(raw_dir.glob("*.json")):
        rows += json.loads(f.read_text())
    if not rows:
        raise SystemExit(f"No flight in {raw_dir}. Run 01_collect_flights.py first.")
    df = pd.DataFrame(rows).rename(
        columns={"estDepartureAirport": "dep", "estArrivalAirport": "arr"}
    )
    n_raw = len(df)
    df["callsign"] = df["callsign"].fillna("").str.strip().str.upper()
    df["icao24"] = df["icao24"].str.lower()
    df = df.drop_duplicates(["icao24", "firstSeen"])
    df = df.dropna(subset=["dep", "arr"])
    df = df[df["dep"] != df["arr"]]  # drop circuits / local flights

    # Aircraft type
    adb = pd.read_csv(ref_file(args.data_dir, "aircraft_db.csv"), low_memory=False)
    adb.columns = [c.lower() for c in adb.columns]
    keep = [c for c in ("icao24", "typecode", "registration", "operator", "model") if c in adb.columns]
    adb = adb[keep].drop_duplicates("icao24")
    adb["icao24"] = adb["icao24"].str.lower()
    df = df.merge(adb, on="icao24", how="left")
    df["typecode"] = df["typecode"].fillna("").map(normalize_typecode)  # e.g. G650 -> GLF6

    # Coordinates + distance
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

    rng = df["typecode"].map({t: max_range_km(t) for t in df["typecode"].unique() if t})
    # Exception: business versions (ACJ, BBJ) carry extra fuel tanks.
    vip = df["model"].map(is_business_model) if "model" in df.columns else False
    too_far = (df["dist_gc_km"] > RANGE_MARGIN * rng) & ~vip
    (args.data_dir / "processed").mkdir(parents=True, exist_ok=True)
    df[too_far].assign(openap_range_km=rng[too_far]).to_csv(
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

    print(f"Raw flights: {n_raw} -> kept after cleaning: {len(df)}")
    print("By category:\n", df["category"].value_counts().to_string())
    print(f"Dropped (distance > {RANGE_MARGIN} x range, probable stopover): {n_far}")
    print(f"Aircraft type known: {(df['typecode'] != '').mean():.0%}")
    unk = df[(df["category"] == "other") & (df["typecode"] != "")]["typecode"].value_counts().head(10)
    if len(unk):
        print("Most frequent 'other' types (add them to classify.py if they are jets):")
        print(unk.to_string())
