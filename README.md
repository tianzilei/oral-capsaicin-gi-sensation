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

## Psychophysiology v10.01

The [December 19 export](data/published/20261219/README.md) covers within-month pairing, temporal components, heart-rate adjustment and held-out-month reconstruction. It includes five main figures, two main tables and all supporting displays.

- [Supporting figures S1–S9 with legends (PDF)](data/published/20261219/Supporting_Information_1_Figures.pdf)
- [Supporting tables S1–S14 (XLSX)](data/published/20261219/Supporting_Information_2_Tables.xlsx) and [82 source CSVs by section](data/published/20261219/index.md)
- [Main tables and all figures (PDF)](data/published/20261219/Figures_and_main_tables.pdf)
- [Python estimators](src/capsaicin/coherence/), [R checks](R/coherence.R) and [reproduction guide](docs/psychophysiology.md)

```sh
python -m pip install -r dependencies/requirements-psychophysiology.txt
python scripts/psychophysiology/build.py --output NEW_DIRECTORY
```

The builder uses public aggregate inputs. Individual trajectories and source recordings remain restricted.

## November 26 export

The [November export](data/published/20261126/README.md) contains four main figures, six supporting figures, two main tables and 31 supporting tables. The PNGs match the images embedded in the November 26 documents. Tables S30 and S31 describe early ratings by stopping status and participant subsets for physiological recording and modeling. [Earlier exports](docs/artifact_alignment.md) retain their own numbering.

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

The distributed analysis modules use the `logical-stream-v2` rule documented in [reproduction](docs/reproducibility.md). The psychophysiology routines retain their [archived randomization settings](docs/psychophysiology.md#archived-randomization-settings). Legacy private-run scheduling, recovery and content-signature inventories are outside the supported public interface.

## Verify a change

```sh
python -m unittest discover -s tests -v
python scripts/verify_repository_structure.py
python scripts/verify_public_release.py
```

The publication checks cover the current tree. Existing Git history and remote refs are handled separately. See [maintenance scope](docs/history_cleanup.md).
