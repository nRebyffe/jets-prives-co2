"""Classement d'un vol : commercial / jet privé (aviation d'affaires) / cargo / autre.

Règles, dans l'ordre :
0. Indicatif d'un opérateur d'État ou militaire -> etat (exclu des totaux : ni
   aviation d'affaires, ni ligne ; ex. TBM de l'Armée de l'air "CTM").
1. Avion de ligne en version affaires (ACJ, BBJ, A318 Elite : champ "model" de la
   base avions) -> jet_prive.
1 bis. Type d'avion d'affaires              -> jet_prive (le TYPE prime sur l'indicatif :
   NetJets, VistaJet... utilisent des indicatifs "style compagnie").
2. Indicatif d'un opérateur d'aviation d'affaires + type connu -> jet_prive
   (ex. CRJ2 de VistaJet = Challenger 850).
3. Type connu + (modèle "cargo" dans la base avions OU indicatif d'un transporteur
   de fret) -> cargo. Compté à part : CO2 calculé, mais pas de passagers, et exclu
   des comparaisons par passager et des vols évitables en train.
4. Type d'AVION DE LIGNE connu + indicatif de compagnie -> commercial.
5. Tout le reste (type inconnu, avion léger, hélicoptère...) -> autre (exclu des totaux).

Un type inconnu n'est jamais classé "commercial" par défaut : cela gonflerait la
catégorie avec des jets mal codés (ex. "G650" au lieu de "GLF6").
"""
import re

import pandas as pd

# Codes non officiels de la base avions OpenSky -> code OACI.
# Attention aux collisions : "G200" y désigne un Giles G-200 (voltige), pas un Gulfstream.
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
    "GL6T": "GLEX",  # Global 6000 : code OACI officiel GLEX
    "680A CITATION LATITUDE": "C68A",  # modèle saisi à la place du code
    "AT73": "AT72",  # ATR 72-200 (code non officiel)
}

# Codes OACI de types courants en aviation d'affaires (liste non exhaustive,
# à compléter au fil des "autre" rencontrés dans les données).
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
    # Autres jets d'affaires
    "H25B", "HA4T", "PRM1", "BE40", "PC24", "SF50", "HDJT",
    # Turbopropulseurs d'affaires (comptés avec les jets privés)
    "PC12", "TBM7", "TBM8", "TBM9", "P180",
}

# Avions de ligne : seuls ces types peuvent être classés "commercial".
AIRLINER_TYPES = {
    # Airbus
    "A318", "A319", "A320", "A321", "A19N", "A20N", "A21N",
    "A306", "A310", "A332", "A333", "A338", "A339", "A343", "A346",
    "A359", "A35K", "A388", "BCS1", "BCS3",
    # Boeing
    "B712", "B733", "B734", "B735", "B736", "B737", "B738", "B739",
    "B37M", "B38M", "B39M", "B3XM", "B744", "B748", "B752", "B753",
    "B762", "B763", "B764", "B772", "B773", "B77L", "B77W", "B788", "B789", "B78X",
    # Régionaux
    "E135", "E145", "E170", "E75S", "E75L", "E190", "E195", "E290", "E295",
    "CRJ1", "CRJ2", "CRJ7", "CRJ9", "CRJX", "RJ85", "RJ1H", "F70", "F100", "SU95",
    "AT43", "AT45", "AT72", "AT75", "AT76", "DH8A", "DH8B", "DH8C", "DH8D", "SB20",
    "B190",  # Beech 1900D, 19 sièges : avion de ligne régional (Twin Jet...)
    "MD11",
}

# Opérateurs d'aviation d'affaires à indicatif "style compagnie" (préfixe OACI).
# À compléter au fil des données.
BUSINESS_OPERATORS = {
    "VJT",  # VistaJet
    "NJE",  # NetJets Europe
    "EJA",  # NetJets (Executive Jet Aviation)
}

# Opérateurs d'État / forces armées (préfixe OACI) : vols exclus de l'analyse.
STATE_OPERATORS = {
    "CTM",  # Armée de l'air et de l'espace (COTAM)
    "FAF",  # Armée de l'air (France)
    "FMY",  # Armée de terre (France)
    "FNY",  # Marine nationale
    "GAF",  # Luftwaffe
    "BAF",  # Composante air belge
    "IAM",  # Aeronautica Militare (Italie)
    "AME",  # Ejército del Aire (Espagne)
    "RRR",  # Royal Air Force
    "NAF",  # Armée de l'air néerlandaise
    "SUI",  # Forces aériennes suisses
    "HUF",  # Armée de l'air hongroise
    "CFC",  # Forces canadiennes
    "CEF",  # Armée de l'air tchèque
    "SSG",  # Service aérien du gouvernement slovaque
}

# Avions de ligne aménagés en jets d'affaires (champ "model" de la base avions).
BUSINESS_MODEL = re.compile(r"\bACJ|\bBBJ|ELITE|CORPORATE")


def is_business_model(model: str | None) -> bool:
    if not isinstance(model, str):
        return False
    return bool(BUSINESS_MODEL.search(model.upper()))

# Indicatif de compagnie : 3 lettres OACI + chiffres (ex. AFR1234, EZY12AB).
AIRLINE_CALLSIGN = re.compile(r"^[A-Z]{3}[0-9]{1,4}[A-Z]{0,2}$")

# Transporteurs de fret (préfixe OACI). Les compagnies mixtes (Qatar, Turkish...)
# sont repérées par le modèle de l'avion, pas par l'indicatif.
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

# Modèle "cargo" dans la base avions OpenSky : 777F, 767-3S2F, A300B4-622R(F),
# 737-86N(BCF), A330-343(P2F), 767-375ER(BDSF)...
FREIGHTER_MODEL = re.compile(
    r"\dF\b|-F\b|\(F\)|FREIGHTER|\bBCF\b|\bBDSF\b|\bP2F\b|\bPCF\b|\bSF\)"
)


def is_freighter_model(model: str | None) -> bool:
    if not isinstance(model, str):  # None ou NaN (pandas)
        return False
    return bool(FREIGHTER_MODEL.search(model.upper()))


def normalize_typecode(typecode: str | None) -> str:
    """Code OACI en majuscules, après correction des codes non officiels."""
    t = (typecode or "").strip().upper()
    return TYPE_ALIASES.get(t, t)


def classify(typecode: str | None, callsign: str | None, model: str | None = None) -> str:
    t = normalize_typecode(typecode)
    c = (callsign or "").strip().upper()
    if c[:3] in STATE_OPERATORS:
        return "etat"
    if t and is_business_model(model):
        return "jet_prive"
    if t in BIZJET_TYPES:
        return "jet_prive"
    if t and c[:3] in BUSINESS_OPERATORS:
        return "jet_prive"
    if t and (c[:3] in CARGO_OPERATORS or is_freighter_model(model)):
        return "cargo"
    if t in AIRLINER_TYPES and AIRLINE_CALLSIGN.match(c):
        return "commercial"
    return "autre"


def classify_df(df: pd.DataFrame) -> pd.Series:
    models = df["model"] if "model" in df.columns else [None] * len(df)
    return pd.Series(
        [classify(t, c, m) for t, c, m in zip(df["typecode"], df["callsign"], models)],
        index=df.index,
    )
