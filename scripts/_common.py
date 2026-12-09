"""Utilitaires partagés par les scripts."""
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
        help="Dossier de données (raw/, processed/, outputs/). "
        "Défaut : data/. Utiliser data/demo pour la démo.",
    )
    return p


def ref_file(data_dir: Path, name: str) -> Path:
    """Fichier de référence : <data_dir>/reference/<name> sinon data/reference/<name>."""
    local = data_dir / "reference" / name
    return local if local.exists() else config.REF / name
