"""Generate SYNTHETIC data to test the pipeline without OpenSky access.

Warning: these flights are made up. Never publish figures computed from data/demo.
"""
import json
import random
from datetime import datetime, timezone

import pandas as pd
from _common import base_parser

AIRPORTS = {  # approximate coordinates
    "LFPG": (49.0097, 2.5479), "LFPO": (48.7233, 2.3794), "LFLL": (45.7256, 5.0811),
    "LFBD": (44.8283, -0.7156), "LFML": (43.4393, 5.2214), "LFQQ": (50.5619, 3.0894),
    "LFST": (48.5383, 7.6282), "LFRS": (47.1532, -1.6107), "LFMN": (43.6584, 7.2159),
    "LFPB": (48.9694, 2.4414), "EBBR": (50.9014, 4.4844), "EGLL": (51.4706, -0.4619),
    "LFBO": (43.6292, 1.3638), "LSGG": (46.2381, 6.1089), "LFRN": (48.0695, -1.7348),
    "LFMD": (43.5420, 6.9535), "EGLF": (51.2758, -0.7763),
}
COMMERCIAL = [("A320", "AFR"), ("A20N", "EZY"), ("B738", "RYR"), ("E190", "AFR"),
              ("A319", "BAW"), ("A359", "AFR"), ("DH8D", "SKW")]
JETS = ["C56X", "GLF5", "E55P", "C550", "GLF6", "FA7X", "PC12", "GL5T"]
AIRLINE_ROUTES = [("LFPG", "LFLL"), ("LFPO", "LFLL"), ("LFPG", "LFBD"), ("LFPO", "LFBD"),
                  ("LFPG", "LFRS"), ("LFPG", "LFML"), ("LFPG", "LFMN"), ("LFPG", "EGLL"),
                  ("LFPG", "EBBR"), ("LFPG", "LFBO"), ("LFLL", "LFML"), ("LFPG", "LFST"),
                  ("LFPG", "LFQQ"), ("LFPG", "LSGG")]
JET_ROUTES = [("LFPB", "LFMN"), ("LFPB", "LFMD"), ("LFPB", "EGLF"), ("LFPB", "LSGG"),
              ("LFMN", "LFMD"), ("LFPB", "LFLL"), ("LFPB", "LFPG"), ("LFPB", "LFBD")]

if __name__ == "__main__":
    args = base_parser(__doc__).parse_args()
    random.seed(42)
    d = args.data_dir
    (d / "raw" / "departures").mkdir(parents=True, exist_ok=True)
    (d / "reference").mkdir(parents=True, exist_ok=True)

    ap = pd.DataFrame([(k, v[0], v[1]) for k, v in AIRPORTS.items()],
                      columns=["ident", "latitude_deg", "longitude_deg"])
    ap.to_csv(d / "reference" / "airports.csv", index=False)

    db, flights = [], {}
    t0 = int(datetime(2026, 11, 20, 6, tzinfo=timezone.utc).timestamp())
    for i in range(500):
        jet = random.random() < 0.25
        dep, arr = random.choice(JET_ROUTES if jet else AIRLINE_ROUTES)
        if random.random() < 0.5:
            dep, arr = arr, dep
        hexid = f"{0x300000 + i:06x}"
        if jet:
            typ = random.choice(JETS)
            cs = random.choice(["FHABC", "GXYZA", f"EJA{random.randint(100, 999)}",
                                f"N{random.randint(100, 999)}AB"])
        else:
            typ, op = random.choice(COMMERCIAL)
            cs = f"{op}{random.randint(1, 9999)}"
        db.append((hexid, typ, f"REG{i}"))
        first = t0 + random.randint(0, 12 * 3600)
        flights.setdefault(dep, []).append({
            "icao24": hexid, "firstSeen": first, "estDepartureAirport": dep,
            "lastSeen": first + 3600, "estArrivalAirport": arr, "callsign": cs + "  "})
    pd.DataFrame(db, columns=["icao24", "typecode", "registration"]).to_csv(
        d / "reference" / "aircraft_db.csv", index=False)
    for icao, fl in flights.items():
        (d / "raw" / "departures" / f"{icao}_2026-11-20.json").write_text(json.dumps(fl))
    print(f"{sum(map(len, flights.values()))} synthetic flights written to {d}")
