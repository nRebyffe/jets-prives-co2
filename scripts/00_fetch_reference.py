"""Télécharge les données de référence (à lancer une fois, depuis ta machine).

- OurAirports : coordonnées des aéroports (domaine public).
- OpenSky aircraft database : icao24 -> type d'avion, immatriculation, opérateur.
  On prend l'instantané mensuel le plus récent ("aircraft-database-complete-AAAA-MM"),
  bien plus complet que l'ancien aircraftDatabase.csv figé en avril 2024
  (test sur LFPO+LFPB le 2026-11-28 : type connu pour 88 % des vols contre 63 %).
  Liste des instantanés : https://s3.opensky-network.org/data-samples?prefix=metadata/

Les URL ci-dessous sont à vérifier si un téléchargement échoue (les jeux de
données peuvent être déplacés), et AIRCRAFT_DB_MONTH à mettre à jour quand
OpenSky publie un instantané plus récent.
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
    """Instantané OpenSky (apostrophes, colonnes camelCase) -> CSV standard, colonnes en minuscules."""
    df = pd.read_csv(src, dtype=str, quotechar="'", low_memory=False)
    df.columns = [c.lower() for c in df.columns]
    df["icao24"] = df["icao24"].str.lower()
    if "timestamp" in df.columns:  # un avion = sa ligne la plus récente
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
                print(f"   OK ({n} avions, {dest.stat().st_size / 1e6:.1f} Mo)")
            else:
                download(url, dest)
                print(f"   OK ({dest.stat().st_size / 1e6:.1f} Mo)")
        except Exception as e:  # noqa: BLE001
            ok = False
            print(f"   ÉCHEC : {e}\n   Télécharge-le à la main et place-le dans {dest}")
    sys.exit(0 if ok else 1)
