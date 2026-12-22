"""Build the numbered figures and tables from reviewed public aggregates."""

import argparse
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from capsaicin.final_artifacts import build as historical_build
from capsaicin.aligned_artifacts import build as aligned_build
from capsaicin.final_artifacts import load


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--config",
        type=Path,
        help="Optional custom rendering configuration for the general export library",
    )
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.config is None:
        command = [
            sys.executable,
            str(ROOT / "scripts/coherence/build.py"),
            "--output",
            str(args.output),
        ]
        raise SystemExit(subprocess.call(command))
    config = load(args.config)
    build = aligned_build if "table_sources" in config else historical_build
    build(ROOT, args.config, args.output)
