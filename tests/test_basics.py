import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from ecoflights.classify import classify, normalize_typecode  # noqa: E402
from ecoflights.fuel import estimate_fuel_kg, openap_code  # noqa: E402
from ecoflights.geo import haversine_km  # noqa: E402


def test_haversine_cdg_lyon():
    # CDG -> LYS (Saint-Exupéry) : environ 412 km à vol d'oiseau
    d = haversine_km(49.0097, 2.5479, 45.7256, 5.0811)
    assert 405 < d < 420


def test_classify():
    assert classify("A320", "AFR1234") == "commercial"
    assert classify("GLF5", "FHABC") == "jet_prive"
    assert classify("C56X", "EJA123") == "jet_prive"  # type prime sur l'indicatif
    assert classify("", "AFR1234") == "autre"           # type inconnu -> exclu


def test_fuel_increases_with_distance():
    f1, _ = estimate_fuel_kg("A320", 300, 120)
    f2, _ = estimate_fuel_kg("A320", 1000, 120)
    f3, _ = estimate_fuel_kg("A320", 2000, 120)
    assert f1 < f2 < f3


def test_fuel_order_of_magnitude_a320_1000km():
    f, method = estimate_fuel_kg("A320", 1000, 120)
    assert method == "openap" and 2500 < f < 4500  # ~3,4 t attendu


def test_bizjet_never_aliased_to_other_type():
    assert openap_code("GLF5") is None  # ne doit pas devenir GLF6
    _, method = estimate_fuel_kg("GLF5", 500, 2)
    assert method == "table_estimation"


def test_unknown_type_is_not_covered():
    f, method = estimate_fuel_kg("ZZZZ", 300, 40)  # type fictif
    assert method == "non_couvert" and f != f  # NaN


def test_classify_cas_reels_le_bourget():
    # Cas relevés à LFPB le 2026-11-28
    assert classify("G650", "LXA032B") == "jet_prive"    # code non officiel du GLF6
    assert classify("CRJ2", "VJT683") == "jet_prive"     # VistaJet : Challenger 850
    assert classify("C208", "JMP902") == "autre"         # Cessna Caravan, pas un avion de ligne
    assert classify("E145", "TLJ184U") == "commercial"   # avion de ligne régional


def test_type_inconnu_jamais_commercial_par_defaut():
    assert classify("ZZZZ", "AFR1234") == "autre"


def test_normalize_typecode():
    assert normalize_typecode(" g650 ") == "GLF6"
    assert normalize_typecode("G200") == "G200"  # Giles G-200 (voltige), pas un Gulfstream
    assert normalize_typecode(None) == ""


def test_a330neo_calcule_via_proxy_a330():
    f, method = estimate_fuel_kg("A339", 6800, 260)
    assert method == "openap_proxy" and f == f  # pas NaN
    f_ceo, _ = estimate_fuel_kg("A333", 6800, 260)
    assert f == f_ceo  # même modèle que l'A330-300


def test_tous_les_proxies_sont_reconnus_par_openap():
    from ecoflights.fuel import FUEL_PROXY, openap_code
    assert all(openap_code(p) for p in FUEL_PROXY.values())


def test_cargo_categorie_a_part():
    assert classify("B77L", "FDX10") == "cargo"                                  # transporteur de fret
    assert classify("A333", "THY6434", "Airbus A330-343(P2F)") == "cargo"       # compagnie mixte, avion converti
    assert classify("B77L", "QTR8282", "Boeing 777-F") == "cargo"
    assert classify("A320", "AFR1234", "Airbus A320-214") == "commercial"
    assert classify("B738", "THY1", "737-8F2") == "commercial"  # code client Boeing "F2", pas un cargo


def test_cargo_co2_sans_passagers():
    from ecoflights.co2 import compute_row
    r = compute_row("B77L", "cargo", 1000)
    assert r["co2_kg"] > 0 and r["co2_kg_per_pax_central"] != r["co2_kg_per_pax_central"]  # NaN


def test_a220_calcule_via_gain_par_siege_airbus():
    f, method = estimate_fuel_kg("BCS3", 1000, 120)
    f319, _ = estimate_fuel_kg("A319", 1000, 120)
    assert method == "openap_ajuste" and 0.8 * f319 < f < 0.95 * f319


def test_citation_vii_couvert():
    f, method = estimate_fuel_kg("C650", 600, 2)
    assert method == "table_estimation" and f > 0


def test_famille_neo_gain_par_siege_proche_airbus():
    # Airbus annonce -20 % par siège pour l'A320neo vs l'A320 : on doit en être proche
    from ecoflights.fuel import typical_seats
    for neo, ceo in (("A20N", "A320"), ("A21N", "A321")):
        f_neo, m = estimate_fuel_kg(neo, 1000, 130)
        f_ceo, _ = estimate_fuel_kg(ceo, 1000, 130)
        gain = (f_neo / typical_seats(neo)) / (f_ceo / typical_seats(ceo)) - 1
        assert m == "openap_ajuste" and -0.25 < gain < -0.15


def test_modele_carburant_dans_15pc_des_references_publiees():
    # Valeurs de référence : data/reference/fuel_references.csv (voir scripts/validate_fuel.py)
    import pandas as pd
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
    from validate_fuel import TOLERANCE, validate
    refs = pd.read_csv(Path(__file__).resolve().parents[1] / "data/reference/fuel_references.csv")
    med = validate(refs).groupby("type")["ecart"].median()
    assert (med.abs() <= TOLERANCE).all(), med[med.abs() > TOLERANCE].to_dict()


def test_etat_vip_et_regionaux():
    from ecoflights.classify import classify
    assert classify("TBM7", "CTM1287") == "etat"          # Armée de l'air
    assert classify("A319", "AFR1234", "ACJ319 115X") == "jet_prive"
    assert classify("A318", "JFA27Y", "Airbus ACJ318 112 Elite") == "jet_prive"
    assert classify("B737", "ROJ006", "Boeing 737-7JZ(BBJ)") == "jet_prive"
    assert classify("B190", "TJT123") == "commercial"     # Twin Jet
    assert classify("680A CITATION LATITUDE", "N123") == "jet_prive"


def test_jets_frequents_couverts():
    from ecoflights.fuel import estimate_fuel_kg
    for t in ["C68A", "E550", "F900", "FA8X", "PRM1", "C525", "C25M", "GA6C", "AT45", "B190"]:
        fuel, method = estimate_fuel_kg(t, 800, 2)
        assert fuel == fuel and method != "non_couvert", t


def test_proxy_impose_avant_synonyme_openap():
    from ecoflights.fuel import _resolve
    assert _resolve("A306") == ("b763", True)   # et non A330-200 par synonyme
    assert _resolve("A310") == ("b762", True)   # et non A318
