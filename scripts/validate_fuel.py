"""Compare le modèle carburant aux valeurs de référence publiées.

Références : data/reference/fuel_references.csv (consommation d'un avion entier,
en kg/km, sur un trajet donné, avec un nombre de sièges donné). Source :
Wikipedia « Fuel economy in aircraft », section Example values, qui compile des
données constructeurs, ICCT et presse spécialisée (relevé du 01/12/2026).

Affiche l'écart par référence et l'écart médian par type. Un type au-delà de
±15 % doit être recalé (FUEL_CALIBRATION dans src/ecoflights/fuel.py).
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
        fuel, method = estimate_fuel_kg(r.type, r.km, r.sieges)
        rows.append({"calc_kg_km": fuel / r.km, "methode": method})
    out = pd.concat([refs.reset_index(drop=True), pd.DataFrame(rows)], axis=1)
    out["ecart"] = out["calc_kg_km"] / out["ref_kg_km"] - 1
    return out


if __name__ == "__main__":
    args = base_parser(__doc__).parse_args()
    res = validate(pd.read_csv(ref_file(args.data_dir, "fuel_references.csv")))
    pd.set_option("display.width", 200)
    pct = {"ecart": lambda x: f"{x:+.0%}"}
    print(res[["type", "modele", "sieges", "km", "ref_kg_km", "calc_kg_km", "ecart", "methode"]]
          .round(2).to_string(index=False, formatters=pct))
    med = res.groupby("type")["ecart"].median().sort_values()
    print("\nÉcart médian par type :")
    print(med.map(lambda x: f"{x:+.0%}").to_string())
    bad = med[med.abs() > TOLERANCE]
    print(f"\n{len(med) - len(bad)}/{len(med)} types dans ±{TOLERANCE:.0%}."
          + (f" À recaler : {', '.join(bad.index)}" if len(bad) else ""))
