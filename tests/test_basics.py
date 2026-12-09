from pathlib import Path

import pandas as pd
from validate_fuel import TOLERANCE, validate

from ecoflights.classify import classify, normalize_typecode
from ecoflights.co2 import compute_row
from ecoflights.fuel import FUEL_PROXY, _resolve, estimate_fuel_kg, openap_code, typical_seats
from ecoflights.geo import haversine_km

ROOT = Path(__file__).resolve().parents[1]


def test_haversine_cdg_lyon():
    # CDG -> LYS (Saint-Exupery): about 412 km as the crow flies
    d = haversine_km(49.0097, 2.5479, 45.7256, 5.0811)
    assert 405 < d < 420


def test_classify():
    assert classify("A320", "AFR1234") == "commercial"
    assert classify("GLF5", "FHABC") == "private_jet"
    assert classify("C56X", "EJA123") == "private_jet"  # type wins over callsign
    assert classify("", "AFR1234") == "other"           # unknown type -> excluded


def test_classify_real_cases_le_bourget():
    # Cases seen at LFPB on 2026-11-28
    assert classify("G650", "LXA032B") == "private_jet"   # unofficial code of the GLF6
    assert classify("CRJ2", "VJT683") == "private_jet"    # VistaJet: Challenger 850
    assert classify("C208", "JMP902") == "other"          # Cessna Caravan, not an airliner
    assert classify("E145", "TLJ184U") == "commercial"    # regional airliner


def test_unknown_type_never_commercial_by_default():
    assert classify("ZZZZ", "AFR1234") == "other"


def test_normalize_typecode():
    assert normalize_typecode(" g650 ") == "GLF6"
    assert normalize_typecode("G200") == "G200"  # Giles G-200 (aerobatic), not a Gulfstream
    assert normalize_typecode(None) == ""


def test_cargo_is_a_separate_category():
    assert classify("B77L", "FDX10") == "cargo"                                # cargo carrier
    assert classify("A333", "THY6434", "Airbus A330-343(P2F)") == "cargo"     # converted freighter
    assert classify("B77L", "QTR8282", "Boeing 777-F") == "cargo"
    assert classify("A320", "AFR1234", "Airbus A320-214") == "commercial"
    assert classify("B738", "THY1", "737-8F2") == "commercial"  # Boeing customer code "F2"


def test_state_vip_and_regional():
    assert classify("TBM7", "CTM1287") == "state"           # French Air Force
    assert classify("A319", "AFR1234", "ACJ319 115X") == "private_jet"
    assert classify("A318", "JFA27Y", "Airbus ACJ318 112 Elite") == "private_jet"
    assert classify("B737", "ROJ006", "Boeing 737-7JZ(BBJ)") == "private_jet"
    assert classify("B190", "TJT123") == "commercial"       # Twin Jet
    assert classify("680A CITATION LATITUDE", "N123") == "private_jet"


def test_fuel_increases_with_distance():
    f1, _ = estimate_fuel_kg("A320", 300, 120)
    f2, _ = estimate_fuel_kg("A320", 1000, 120)
    f3, _ = estimate_fuel_kg("A320", 2000, 120)
    assert f1 < f2 < f3


def test_fuel_order_of_magnitude_a320_1000km():
    f, method = estimate_fuel_kg("A320", 1000, 120)
    assert method == "openap" and 2500 < f < 4500  # ~3.4 t expected


def test_bizjet_never_aliased_to_other_type():
    assert openap_code("GLF5") is None  # must not become a GLF6
    _, method = estimate_fuel_kg("GLF5", 500, 2)
    assert method == "bizjet_table"


def test_unknown_type_is_not_covered():
    f, method = estimate_fuel_kg("ZZZZ", 300, 40)  # made-up type
    assert method == "not_covered" and f != f  # NaN


def test_a330neo_uses_a330_proxy():
    f, method = estimate_fuel_kg("A339", 6800, 260)
    assert method == "openap_proxy" and f == f  # not NaN
    f_ceo, _ = estimate_fuel_kg("A333", 6800, 260)
    assert f == f_ceo  # same model as the A330-300


def test_all_proxies_known_to_openap():
    assert all(openap_code(p) for p in FUEL_PROXY.values())


def test_forced_proxy_beats_openap_synonym():
    assert _resolve("A306") == ("b763", True)   # not an A330-200 via synonym
    assert _resolve("A310") == ("b762", True)   # not an A318


def test_cargo_co2_without_passengers():
    r = compute_row("B77L", "cargo", 1000)
    assert r["co2_kg"] > 0 and r["co2_kg_per_pax_central"] != r["co2_kg_per_pax_central"]  # NaN


def test_a220_scaled_by_airbus_per_seat_gain():
    f, method = estimate_fuel_kg("BCS3", 1000, 120)
    f319, _ = estimate_fuel_kg("A319", 1000, 120)
    assert method == "openap_scaled" and 0.8 * f319 < f < 0.95 * f319


def test_neo_family_per_seat_gain_close_to_airbus():
    # Airbus claims -20 % per seat for the A320neo vs the A320
    for neo, ceo in (("A20N", "A320"), ("A21N", "A321")):
        f_neo, m = estimate_fuel_kg(neo, 1000, 130)
        f_ceo, _ = estimate_fuel_kg(ceo, 1000, 130)
        gain = (f_neo / typical_seats(neo)) / (f_ceo / typical_seats(ceo)) - 1
        assert m == "openap_scaled" and -0.25 < gain < -0.15


def test_citation_vii_covered():
    f, method = estimate_fuel_kg("C650", 600, 2)
    assert method == "bizjet_table" and f > 0


def test_frequent_jets_covered():
    for t in ["C68A", "E550", "F900", "FA8X", "PRM1", "C525", "C25M", "GA6C", "AT45", "B190"]:
        fuel, method = estimate_fuel_kg(t, 800, 2)
        assert fuel == fuel and method != "not_covered", t


def test_fuel_model_within_15pc_of_published_values():
    # Reference values: data/reference/fuel_references.csv (see scripts/validate_fuel.py)
    refs = pd.read_csv(ROOT / "data" / "reference" / "fuel_references.csv")
    med = validate(refs).groupby("type")["gap"].median()
    assert (med.abs() <= TOLERANCE).all(), med[med.abs() > TOLERANCE].to_dict()
