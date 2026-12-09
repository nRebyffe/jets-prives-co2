"""Compare the fuel model with published reference values.

References: data/reference/fuel_references.csv (fuel burn of a whole aircraft, in
kg/km, on a given stage length with a given number of seats). Source: Wikipedia
"Fuel economy in aircraft", Example values, which compiles manufacturer, ICCT and
trade press data (retrieved 2026-12-01).

Prints the gap per reference and the median gap per type. A type beyond +/-15 %
must be calibrated (FUEL_CALIBRATION in src/ecoflights/fuel.py).
"""
import warnings

import pandas as pd
from _common import base_parser, ref_file

warnings.filterwarnings("ignore")
from ecoflights.fuel import estimate_fuel_kg  # noqa: E402

TOLERANCE = 0.15


def validate(refs: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for r in refs.itertuples():
        fuel, method = estimate_fuel_kg(r.type, r.km, r.seats)
        rows.append({"calc_kg_km": fuel / r.km, "method": method})
    out = pd.concat([refs.reset_index(drop=True), pd.DataFrame(rows)], axis=1)
    out["gap"] = out["calc_kg_km"] / out["ref_kg_km"] - 1
    return out


if __name__ == "__main__":
    args = base_parser(__doc__).parse_args()
    res = validate(pd.read_csv(ref_file(args.data_dir, "fuel_references.csv")))
    pd.set_option("display.width", 200)
    pct = {"gap": lambda x: f"{x:+.0%}"}
    print(res[["type", "model", "seats", "km", "ref_kg_km", "calc_kg_km", "gap", "method"]]
          .round(2).to_string(index=False, formatters=pct))
    med = res.groupby("type")["gap"].median().sort_values()
    print("\nMedian gap per type:")
    print(med.map(lambda x: f"{x:+.0%}").to_string())
    bad = med[med.abs() > TOLERANCE]
    print(f"\n{len(med) - len(bad)}/{len(med)} types within +/-{TOLERANCE:.0%}."
          + (f" To calibrate: {', '.join(bad.index)}" if len(bad) else ""))
