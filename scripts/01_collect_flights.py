"""Collecte les départs OpenSky, un fichier JSON par aéroport et par jour (UTC).

Reprise automatique : un fichier déjà présent n'est pas re-téléchargé (économise
les crédits). Les départs ne sont disponibles qu'une fois le lot nocturne passé :
on collecte donc des jours révolus (hier ou avant).

Budget : environ 30 crédits par appel (jour UTC complet) d'après la doc ; le quota
gratuit est de 4 000 crédits/jour. --max-calls protège ce quota.
"""
import json
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from _common import base_parser, config
from ecoflights.opensky import OpenSky

DEFAULT_AIRPORTS = Path(config.REF / "collect_airports.txt")

if __name__ == "__main__":
    p = base_parser(__doc__)
    p.add_argument("--start", required=True, help="Premier jour UTC, AAAA-MM-JJ")
    p.add_argument("--days", type=int, default=1, help="Nombre de jours (défaut 1)")
    p.add_argument("--airports", type=Path, default=DEFAULT_AIRPORTS)
    p.add_argument("--max-calls", type=int, default=120, help="Plafond d'appels API")
    args = p.parse_args()

    airports = [
        l.split("#")[0].strip()
        for l in args.airports.read_text().splitlines()
        if l.split("#")[0].strip()
    ]
    start = date.fromisoformat(args.start)
    if start + timedelta(days=args.days - 1) >= datetime.now(timezone.utc).date():
        raise SystemExit("Choisis des jours révolus (hier ou avant).")

    out_dir = args.data_dir / "raw" / "departures"
    out_dir.mkdir(parents=True, exist_ok=True)
    api, calls = OpenSky(), 0

    for d in range(args.days):
        day = start + timedelta(days=d)
        begin = int(datetime(day.year, day.month, day.day, tzinfo=timezone.utc).timestamp())
        end = begin + 24 * 3600 - 1
        for icao in airports:
            f = out_dir / f"{icao}_{day.isoformat()}.json"
            if f.exists():
                continue
            if calls >= args.max_calls:
                raise SystemExit(f"Plafond de {args.max_calls} appels atteint. Relance demain.")
            flights = api.departures(icao, begin, end)
            calls += 1
            f.write_text(json.dumps(flights))
            print(f"{icao} {day}: {len(flights)} départs")
    print(f"Terminé ({calls} appels).")
