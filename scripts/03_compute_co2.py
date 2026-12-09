"""Compute fuel, CO2 and CO2 per passenger for each flight.

Input: processed/flights_clean.csv  ->  output: processed/flights_co2.csv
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

    print(f"{len(res)} flights processed (commercial, private jets, cargo)")
    print("Fuel method:\n", res["fuel_method"].value_counts().to_string())
    miss = res[res["fuel_method"] == "not_covered"]["typecode"].value_counts().head(10)
    if len(miss):
        print("Types not covered (fuel unknown, excluded from totals):")
        print(miss.to_string())
    table_share = (res.loc[res.fuel_method == "bizjet_table", "co2_kg"].sum()
                   / res["co2_kg"].sum())
    print(f"Share of CO2 from the business jet table (Conklin & de Decker): {table_share:.1%}")
