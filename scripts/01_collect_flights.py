"""Collect OpenSky departures, one JSON file per airport and per day (UTC).

Resumable: a file that already exists is never downloaded again (saves credits).
Departures are only available after OpenSky's nightly batch, so only past days
(yesterday or earlier) can be collected.

Budget: about 30 credits per call (full UTC day) according to the docs; the free
quota is 4,000 credits per day. --max-calls protects that quota.
"""
import json
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from _common import base_parser, config

from ecoflights.opensky import OpenSky

DEFAULT_AIRPORTS = Path(config.REF / "collect_airports.txt")

if __name__ == "__main__":
    p = base_parser(__doc__)
    p.add_argument("--start", required=True, help="First UTC day, YYYY-MM-DD")
    p.add_argument("--days", type=int, default=1, help="Number of days (default 1)")
    p.add_argument("--airports", type=Path, default=DEFAULT_AIRPORTS)
    p.add_argument("--max-calls", type=int, default=120, help="Maximum number of API calls")
    args = p.parse_args()

    airports = [
        line.split("#")[0].strip()
        for line in args.airports.read_text(encoding="utf-8").splitlines()
        if line.split("#")[0].strip()
    ]
    start = date.fromisoformat(args.start)
    if start + timedelta(days=args.days - 1) >= datetime.now(timezone.utc).date():
        raise SystemExit("Pick past days only (yesterday or earlier).")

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
                raise SystemExit(f"Cap of {args.max_calls} calls reached. Run again tomorrow.")
            flights = api.departures(icao, begin, end)
            calls += 1
            f.write_text(json.dumps(flights))
            print(f"{icao} {day}: {len(flights)} departures")
    print(f"Done ({calls} calls).")
