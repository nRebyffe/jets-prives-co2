"""Run the processing pipeline in one command: clean -> CO2 -> analysis.

Collection (01_collect_flights.py) is left out on purpose: it spends OpenSky
credits and is run separately.

    python scripts/run_pipeline.py                 # real data in data/
    python scripts/run_pipeline.py --demo          # synthetic data in data/demo/
"""
import argparse
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
STEPS = ["02_enrich_clean.py", "03_compute_co2.py", "04_analyze.py"]

if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--demo", action="store_true", help="generate and use synthetic data (data/demo)")
    args = p.parse_args()
    extra = ["--data-dir", str(HERE.parent / "data" / "demo")] if args.demo else []
    steps = (["make_demo_data.py"] if args.demo else []) + STEPS
    for step in steps:
        print(f"\n=== {step} ===", flush=True)
        subprocess.run([sys.executable, str(HERE / step), *extra], check=True)
