"""Download the reference data (run once).

- OurAirports: airport coordinates (public domain).
- OpenSky aircraft database: icao24 -> aircraft type, registration, operator.
  Uses the latest monthly snapshot ("aircraft-database-complete-YYYY-MM"), far
  more complete than the old aircraftDatabase.csv frozen in April 2024 (test on
  LFPO+LFPB, 2026-11-28: type known for 88 % of flights instead of 63 %).
  Snapshot list: https://s3.opensky-network.org/data-samples?prefix=metadata/

If a download fails, check the URLs below (datasets may move), and bump
AIRCRAFT_DB_MONTH when OpenSky publishes a newer snapshot.
"""
import sys

import pandas as pd
import requests
from _common import base_parser, config

AIRCRAFT_DB_MONTH = "2025-08"
S3 = "https://s3.opensky-network.org/data-samples/metadata"

SOURCES = {
    "airports.csv": "https://davidmegginson.github.io/ourairports-data/airports.csv",
    "aircraft_db.csv": f"{S3}/aircraft-database-complete-{AIRCRAFT_DB_MONTH}.csv",
}


def download(url, dest):
    with requests.get(url, stream=True, timeout=120) as r:
        r.raise_for_status()
        with open(dest, "wb") as f:
            for chunk in r.iter_content(chunk_size=1 << 20):
                f.write(chunk)


def normalize_aircraft_db(src, dest):
    """OpenSky snapshot (single quotes, camelCase columns) -> standard CSV, lower-case columns."""
    df = pd.read_csv(src, dtype=str, quotechar="'", low_memory=False)
    df.columns = [c.lower() for c in df.columns]
    df["icao24"] = df["icao24"].str.lower()
    if "timestamp" in df.columns:  # one aircraft = its latest row
        df = df.sort_values("timestamp")
    df = df.drop_duplicates("icao24", keep="last")
    df.to_csv(dest, index=False)
    return len(df)


if __name__ == "__main__":
    base_parser(__doc__).parse_args()
    config.REF.mkdir(parents=True, exist_ok=True)
    ok = True
    for name, url in SOURCES.items():
        dest = config.REF / name
        print(f"-> {name}  ({url})")
        try:
            if name == "aircraft_db.csv":
                tmp = dest.with_suffix(".download")
                download(url, tmp)
                n = normalize_aircraft_db(tmp, dest)
                tmp.unlink()
                print(f"   OK ({n} aircraft, {dest.stat().st_size / 1e6:.1f} MB)")
            else:
                download(url, dest)
                print(f"   OK ({dest.stat().st_size / 1e6:.1f} MB)")
        except Exception as e:  # noqa: BLE001
            ok = False
            print(f"   FAILED: {e}\n   Download it manually and save it as {dest}")
    sys.exit(0 if ok else 1)
