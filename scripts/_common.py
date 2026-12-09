"""Helpers shared by the scripts."""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from ecoflights import config  # noqa: E402


def base_parser(description: str) -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description=description)
    p.add_argument(
        "--data-dir",
        type=Path,
        default=config.DATA,
        help="Data folder (raw/, processed/, outputs/). "
        "Default: data/. Use data/demo for the demo.",
    )
    return p


def ref_file(data_dir: Path, name: str) -> Path:
    """Reference file: <data_dir>/reference/<name>, else data/reference/<name>."""
    local = data_dir / "reference" / name
    return local if local.exists() else config.REF / name
