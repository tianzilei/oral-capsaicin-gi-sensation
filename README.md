# Oral Capsaicin GI Sensation

`oral-capsaicin-gi-sensation` contains Python and R code for analyzing gastrointestinal sensation ratings after oral capsaicin under symptom-based stopping rules. The repository covers recorded score trajectories, functional variation, participant-level prediction and exploratory physiological associations. It includes aggregate figures and tables, method configurations and synthetic fixtures.

## Start here

```sh
git clone https://github.com/tianzilei/oral-capsaicin-gi-sensation.git
cd oral-capsaicin-gi-sensation
```

Run these commands from the repository root.

```sh
python run.py doctor
python run.py demo --output NEW_DIRECTORY
python run.py inventory
python run.py plan
```

The demo and input-format checks use the Python standard library. Install `requirements.txt` for the numerical methods and graphics; install `requirements-dev.txt` for developer checks.

## Aggregate output

The [current export](data/published/20261126/README.md) contains four main figures, six supporting figures, two main tables and 31 supporting tables. The PNGs match the images embedded in the November 26 documents. Tables S30 and S31 describe early ratings by stopping status and participant subsets for physiological recording and modeling. [Earlier exports](docs/artifact_alignment.md) retain their own numbering.

```sh
python scripts/build_final_artifacts.py --output NEW_DIRECTORY
```

Rendering copies the reviewed tables and PNGs and generates editable figures from public aggregates. Use a new output directory. The [reproduction guide](docs/reproducibility.md) also describes how to regenerate the November descriptive tables from controlled inputs.

## Methods and interfaces

- [Code guide](docs/code_guide.md) maps methods to source modules.
- [Input fields](docs/field_contract.md) describe scores, missing entries and categorical markers.
- [Method scope](docs/analysis_plan.md) distinguishes implemented calculations and unavailable inference.
- [Reproduction](docs/reproducibility.md) describes public rendering and controlled analysis inputs.
- [Physiological models](docs/physiology_20261017.md) describe the standalone numerical API.
- [Data handling](docs/data_privacy.md) describes restricted records and export requirements.

Random streams use the `logical-stream-v2` rule documented in [reproduction](docs/reproducibility.md). New resampling runs use this rule; retained historical aggregate results were not recomputed. Legacy private-run scheduling, recovery and content-signature inventories are outside the supported public interface.

## Verify a change

```sh
python -m unittest discover -s tests -v
python scripts/verify_repository_structure.py
python scripts/verify_public_release.py
```

The publication checks cover the current tree. Existing Git history and remote refs are handled separately. See [maintenance scope](docs/history_cleanup.md).
