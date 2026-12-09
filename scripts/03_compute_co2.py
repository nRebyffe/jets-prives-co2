"""Calcule carburant, CO2 et CO2 par passager pour chaque vol.

Entrée : processed/flights_clean.csv  ->  Sortie : processed/flights_co2.csv
"""
import pandas as pd

from _common import base_parser
from ecoflights.co2 import add_co2

if __name__ == "__main__":
    args = base_parser(__doc__).parse_args()
    src = args.data_dir / "processed" / "flights_clean.csv"
    df = pd.read_csv(src)
    res = add_co2(df)
    res.to_csv(args.data_dir / "processed" / "flights_co2.csv", index=False)

    print(f"{len(res)} vols (commerciaux, jets privés et cargo) traités")
    print("Méthode de calcul :\n", res["fuel_method"].value_counts().to_string())
    miss = res[res["fuel_method"] == "non_couvert"]["typecode"].value_counts().head(10)
    if len(miss):
        print("Types non couverts (carburant inconnu, exclus des totaux) :")
        print(miss.to_string())
    print(f"Part du CO2 estimé par table (Conklin & de Decker) : "
          f"{res.loc[res.fuel_method == 'table_estimation', 'co2_kg'].sum() / res['co2_kg'].sum():.1%}")
