"""Project assumptions and constants. Everything that can be tuned lives here.

Values marked (ASSUMPTION) are methodological choices: cite them whenever the
results are published.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data"
REF = DATA / "reference"
RAW = DATA / "raw"
PROCESSED = DATA / "processed"
OUTPUTS = DATA / "outputs"
DEMO = DATA / "demo"

# --- Fuel -> CO2 ------------------------------------------------------------
# Standard factor for jet fuel (kg of CO2 per kg of fuel burnt).
CO2_PER_KG_FUEL = 3.16
# Direct CO2 only. Non-CO2 effects (contrails, NOx) are excluded: say so in any
# communication of the results.

# --- Distance ---------------------------------------------------------------
# (ASSUMPTION) The distance actually flown exceeds the great circle (airways,
# approaches). 5 % is a common working value.
ROUTE_EXTENSION = 1.05

# --- Passengers -------------------------------------------------------------
SCENARIOS = ("low", "central", "high")  # low / high CO2 per passenger

# (ASSUMPTION) Load factor of airline flights, three scenarios.
LOAD_FACTOR = {"low": 0.90, "central": 0.82, "high": 0.70}

# Passengers on a private jet. Source: Transport & Environment, "Private jets"
# (2021, 2024 addendum), p. 12, citing an industry study: 41 % of private flights
# are empty (repositioning legs); the others carry 4.7 passengers on average.
# - central: average per flight, empty legs included: 0.59 x 4.7 = 2.77 passengers.
#            The CO2 of empty legs is thus allocated to the passengers carried.
# - low:     4.7 passengers (empty legs ignored).
# - high:    a single passenger (ASSUMPTION, upper bound).
PAX_PRIVATE = {"low": 4.7, "central": round(0.59 * 4.7, 2), "high": 1}

# Passenger + luggage mass (kg), used for the take-off mass.
PAYLOAD_KG_PER_PAX = 100

# --- Flights replaceable by train --------------------------------------------
# A flight is replaceable if its airport pair is listed in
# data/reference/train_alternatives.csv with a train time <= this threshold.
TRAIN_MAX_HOURS = 3.0

# --- "Average French person" equivalence -------------------------------------
# Average annual carbon footprint of a French resident (t CO2e / year).
# Insee/SDES value for 2024: 8.2 t. Sources vary (9.4 t for 2023 with another
# method): always cite the year and the source.
FR_FOOTPRINT_T_PER_YEAR = 8.2
