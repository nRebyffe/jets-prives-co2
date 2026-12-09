"""Flight category: commercial / private_jet (business aviation) / cargo / state / other.

Rules, in order:
0. Callsign of a state or military operator -> state (excluded: neither business
   aviation nor airline; e.g. French Air Force TBM, callsign "CTM").
1. Airliner in a business configuration (ACJ, BBJ, A318 Elite: "model" field of
   the aircraft database) -> private_jet.
2. Business aircraft type -> private_jet. The TYPE wins over the callsign:
   NetJets, VistaJet... use airline-style callsigns.
3. Callsign of a business aviation operator + known type -> private_jet
   (e.g. a VistaJet CRJ2 is a Challenger 850).
4. Known type + (freighter "model" in the aircraft database OR cargo carrier
   callsign) -> cargo. Counted separately: CO2 is computed but there are no
   passengers, so cargo is left out of per-passenger and train comparisons.
5. Known AIRLINER type + airline callsign -> commercial.
6. Everything else (unknown type, light aircraft, helicopter...) -> other (excluded).

An unknown type is never "commercial" by default: that would inflate the category
with miscoded jets (e.g. "G650" instead of "GLF6").
"""
import re

import pandas as pd

# Unofficial codes of the OpenSky aircraft database -> ICAO type designator.
# Beware of collisions: "G200" is a Giles G-200 (aerobatic), not a Gulfstream.
TYPE_ALIASES = {
    "G650": "GLF6", "G650ER": "GLF6",
    "G550": "GLF5",
    "G300": "GLF4", "G350": "GLF4", "G400": "GLF4", "G450": "GLF4",
    "G3": "GLF3",
    "G250": "G280",
    "G500": "GA5C", "G600": "GA6C", "G800": "GA8C",
    "CL61": "CL60", "CL64": "CL60", "CL65": "CL60",
    "F2EX": "F2TH", "F2LX": "F2TH", "F2DX": "F2TH",
    "F9EX": "F900", "F9LX": "F900", "F9DX": "F900",
    "F5EX": "FA50",
    "FALCON 8X": "FA8X",
    "GL6T": "GLEX",  # Global 6000: official ICAO code GLEX
    "680A CITATION LATITUDE": "C68A",  # model name entered instead of the code
    "AT73": "AT72",  # ATR 72-200 (unofficial code)
}

# ICAO designators of common business aircraft (not exhaustive: extend it with
# the "other" types found in the data).
BIZJET_TYPES = {
    # Cessna Citation
    "C25A", "C25B", "C25C", "C25M", "C500", "C501", "C510", "C525", "C550",
    "C55B", "C560", "C56X", "C650", "C680", "C68A", "C700", "C750",
    # Embraer
    "E50P", "E55P", "E545", "E550", "E35L",
    # Gulfstream
    "GLF2", "GLF3", "GLF4", "GLF5", "GLF6", "G150", "G280", "GALX",
    "GA4C", "GA5C", "GA6C", "GA7C", "GA8C",
    # Bombardier
    "GLEX", "GL5T", "GL6T", "GL7T", "CL30", "CL35", "CL60", "CL85",
    "LJ24", "LJ25", "LJ31", "LJ35", "LJ40", "LJ45", "LJ55", "LJ60", "LJ70", "LJ75",
    # Dassault Falcon
    "FA10", "FA20", "FA50", "FA5X", "FA6X", "FA7X", "FA8X", "F900", "F2TH", "F2TS",
    # Other business jets
    "H25B", "HA4T", "PRM1", "BE40", "PC24", "SF50", "HDJT",
    # Business turboprops (counted as private jets)
    "PC12", "TBM7", "TBM8", "TBM9", "P180",
}

# Airliners: only these types can be classified "commercial".
AIRLINER_TYPES = {
    # Airbus
    "A318", "A319", "A320", "A321", "A19N", "A20N", "A21N",
    "A306", "A310", "A332", "A333", "A338", "A339", "A343", "A346",
    "A359", "A35K", "A388", "BCS1", "BCS3",
    # Boeing
    "B712", "B733", "B734", "B735", "B736", "B737", "B738", "B739",
    "B37M", "B38M", "B39M", "B3XM", "B744", "B748", "B752", "B753",
    "B762", "B763", "B764", "B772", "B773", "B77L", "B77W", "B788", "B789", "B78X",
    # Regional
    "E135", "E145", "E170", "E75S", "E75L", "E190", "E195", "E290", "E295",
    "CRJ1", "CRJ2", "CRJ7", "CRJ9", "CRJX", "RJ85", "RJ1H", "F70", "F100", "SU95",
    "AT43", "AT45", "AT72", "AT75", "AT76", "DH8A", "DH8B", "DH8C", "DH8D", "SB20",
    "B190",  # Beech 1900D, 19 seats: regional airliner (Twin Jet...)
    "MD11",
}

# Business aviation operators with airline-style callsigns (ICAO prefix).
BUSINESS_OPERATORS = {
    "VJT",  # VistaJet
    "NJE",  # NetJets Europe
    "EJA",  # NetJets (Executive Jet Aviation)
}

# State operators / armed forces (ICAO prefix): flights excluded from the analysis.
STATE_OPERATORS = {
    "CTM",  # French Air and Space Force (COTAM)
    "FAF",  # French Air Force
    "FMY",  # French Army
    "FNY",  # French Navy
    "GAF",  # Luftwaffe
    "BAF",  # Belgian Air Component
    "IAM",  # Italian Air Force
    "AME",  # Spanish Air Force
    "RRR",  # Royal Air Force
    "NAF",  # Royal Netherlands Air Force
    "SUI",  # Swiss Air Force
    "HUF",  # Hungarian Air Force
    "CFC",  # Canadian Forces
    "CEF",  # Czech Air Force
    "SSG",  # Slovak Government Flying Service
}

# Airliners fitted as business jets ("model" field of the aircraft database).
BUSINESS_MODEL = re.compile(r"\bACJ|\bBBJ|ELITE|CORPORATE")


def is_business_model(model: str | None) -> bool:
    if not isinstance(model, str):
        return False
    return bool(BUSINESS_MODEL.search(model.upper()))

# Airline callsign: 3-letter ICAO prefix + digits (e.g. AFR1234, EZY12AB).
AIRLINE_CALLSIGN = re.compile(r"^[A-Z]{3}[0-9]{1,4}[A-Z]{0,2}$")

# Cargo carriers (ICAO prefix). Mixed airlines (Qatar, Turkish...) are detected
# through the aircraft model, not the callsign.
CARGO_OPERATORS = {
    "FDX",  # FedEx
    "UPS",  # UPS
    "BCS",  # European Air Transport (DHL)
    "DHK",  # DHL Air UK
    "DHX",  # DHL Aero Expreso
    "DAE",  # DHL Aviation EEMEA
    "BOX",  # AeroLogic (DHL / Lufthansa)
    "GEC",  # Lufthansa Cargo
    "CLX",  # Cargolux
    "ICV",  # Cargolux Italia
    "CKS",  # Kalitta Air
    "GTI",  # Atlas Air
    "ABW",  # AirBridgeCargo
    "SWN",  # West Atlantic
    "NPT",  # West Atlantic UK
    "TAY",  # ASL Airlines Belgium
    "ABR",  # ASL Airlines Ireland
    "MPH",  # Martinair (cargo)
}

# Freighter models in the OpenSky aircraft database: 777F, 767-3S2F, A300B4-622R(F),
# 737-86N(BCF), A330-343(P2F), 767-375ER(BDSF)...
FREIGHTER_MODEL = re.compile(
    r"\dF\b|-F\b|\(F\)|FREIGHTER|\bBCF\b|\bBDSF\b|\bP2F\b|\bPCF\b|\bSF\)"
)


def is_freighter_model(model: str | None) -> bool:
    if not isinstance(model, str):  # None or NaN (pandas)
        return False
    return bool(FREIGHTER_MODEL.search(model.upper()))


def normalize_typecode(typecode: str | None) -> str:
    """Upper-case ICAO designator, after fixing unofficial codes."""
    t = (typecode or "").strip().upper()
    return TYPE_ALIASES.get(t, t)


def classify(typecode: str | None, callsign: str | None, model: str | None = None) -> str:
    t = normalize_typecode(typecode)
    c = (callsign or "").strip().upper()
    if c[:3] in STATE_OPERATORS:
        return "state"
    if t and is_business_model(model):
        return "private_jet"
    if t in BIZJET_TYPES:
        return "private_jet"
    if t and c[:3] in BUSINESS_OPERATORS:
        return "private_jet"
    if t and (c[:3] in CARGO_OPERATORS or is_freighter_model(model)):
        return "cargo"
    if t in AIRLINER_TYPES and AIRLINE_CALLSIGN.match(c):
        return "commercial"
    return "other"


def classify_df(df: pd.DataFrame) -> pd.Series:
    models = df["model"] if "model" in df.columns else [None] * len(df)
    return pd.Series(
        [classify(t, c, m) for t, c, m in zip(df["typecode"], df["callsign"], models)],
        index=df.index,
    )
