"""Reproduce the added aggregate descriptions from controlled input files."""

import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import platform
import shutil
import subprocess
import sys

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from capsaicin import descriptive_reporting as report
from capsaicin.final_artifacts import load, read_rows, write_rows


def build(paths, config_path, output):
    output = output.resolve()
    if output.is_relative_to(ROOT) or ROOT.is_relative_to(output):
        raise ValueError("Use a new output directory outside the repository")
    if output.exists():
        raise FileExistsError(output)
    config = load(config_path)

    def digest(path):
        with path.open("rb") as stream:
            return hashlib.file_digest(stream, "sha256").hexdigest()

    hashes = {name: digest(path) for name, path in paths.items()}
    configuration_sha256 = digest(config_path)
    cohort, ratings, group = report.load_cohort(paths["cohort"], config)
    scores = pd.read_csv(
        paths["fpca_scores"],
        dtype={"subject_id": str},
        usecols=["subject_id", *config["fpca_score_columns"]],
    ).set_index("subject_id", verify_integrity=True)
    model_rows = pd.read_csv(
        paths["eligible_blocks"],
        dtype={"person_id": str},
        usecols=["roi", "metric", "person_id", "block"],
    )
    flow = pd.read_csv(paths["population_flow"])

    def recorded_people(name):
        ids = pd.read_csv(paths[name], usecols=["person_id"], dtype=str)["person_id"]
        if ids.isna().any():
            raise ValueError(f"Missing participant identifier in {name}")
        return set(ids)

    members = report.model_memberships(
        model_rows, flow, config["minimum_distinct_blocks"]
    )
    early = report.early_ratings(ratings, group, config)
    inclusion = report.physiology_inclusion(
        cohort,
        ratings,
        group,
        recorded_people("acq_recordings"),
        recorded_people("hb_recordings"),
        members,
        config,
    )
    correlations = report.peak_correlations(ratings, scores, config)
    base = read_rows(paths["base_fpca_table"])
    if any(row["metric"] == "maximum_observed_score" for row in base):
        raise ValueError(
            "The base FPCA table already contains maximum-score correlations"
        )

    if hashes != {
        name: digest(path) for name, path in paths.items()
    } or configuration_sha256 != digest(config_path):
        raise RuntimeError("Inputs or configuration changed during the analysis")
    revision = subprocess.check_output(
        ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True
    ).strip()
    output.mkdir(mode=0o700)
    try:
        early.to_csv(output / "TableS30_early_ratings.csv", index=False, mode="x")
        inclusion.to_csv(
            output / "TableS31_physiology_inclusion.csv", index=False, mode="x"
        )
        write_rows(output / "TableS6_FPCA_redundancy.csv", base + correlations)
        manifest = {
            "created_utc": datetime.now(timezone.utc).isoformat(),
            "code_revision": revision,
            "code_sha256": {
                "command": digest(Path(__file__)),
                "descriptive_reporting": digest(Path(report.__file__)),
            },
            "python": platform.python_version(),
            "pandas": pd.__version__,
            "configuration_version": config["version"],
            "configuration_sha256": configuration_sha256,
            "input_sha256": hashes,
            "table_sha256": {
                path.name: digest(path) for path in sorted(output.glob("*.csv"))
            },
        }
        (output / "run_provenance.json").write_text(
            json.dumps(manifest, indent=2) + "\n"
        )
    except Exception:
        shutil.rmtree(output)
        raise


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for option in (
        "cohort",
        "fpca-scores",
        "acq-recordings",
        "hb-recordings",
        "eligible-blocks",
    ):
        parser.add_argument(f"--{option}", type=Path, required=True)
    previous = ROOT / "data/published/20261027/tables"
    parser.add_argument(
        "--population-flow",
        type=Path,
        default=previous / "TableS19_physiology_population_flow.csv",
    )
    parser.add_argument(
        "--base-fpca-table", type=Path, default=previous / "TableS6_FPCA_redundancy.csv"
    )
    parser.add_argument(
        "--config",
        type=Path,
        default=ROOT / "config/descriptive_reporting_20261126_v1.json",
    )
    parser.add_argument("--output", type=Path, required=True)
    args = vars(parser.parse_args())
    config_path = args.pop("config")
    output = args.pop("output")
    build(args, config_path, output)
