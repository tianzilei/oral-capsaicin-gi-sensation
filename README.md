# Oral capsaicin, optical signals and gastrointestinal discomfort

How much of the agreement between oxygenated hemoglobin and discomfort reflects a person's overall trend across ten minutes? How much does the optical signal improve estimates of that person's discomfort at each minute?

This repository provides the aggregate data, figures and analysis code for those two questions. The first analysis compares each recording with the same person's ratings and with ratings from other participants tested that month. The second reconstructs concurrent ratings relative to each person's ten-minute mean, holding out one month at a time.

## Find a result

| Question | Figures | Data |
| --- | --- | --- |
| Who contributed to each analysis? | [Figure 1](data/published/20261219/Figure_1.pdf) | [Table 1A–C](data/published/20261219/README.md#main-tables) and [S1–S3](data/published/20261219/index.md#s1) |
| How do own and same-month peer pairings differ? | [Figure 2](data/published/20261219/Figure_2.pdf) | [S5A](data/published/20261219/aggregates/TableS03a_pairing.csv) |
| How much do linear trends contribute? | [Figure 3](data/published/20261219/Figure_3.pdf) | [S5–S7](data/published/20261219/index.md#s5) |
| What changes after heart-rate adjustment? | [Figure 4](data/published/20261219/Figure_4.pdf) | [S12](data/published/20261219/index.md#s12) and [Table 2B](data/published/20261219/main_tables/T2B.csv) |
| How much does the signal improve reconstruction? | [Figure 5](data/published/20261219/Figure_5.pdf) | [Table 2A–C](data/published/20261219/README.md#main-tables) and [S13–S14](data/published/20261219/index.md#s13) |

- [Browse all displays and source files](data/published/20261219/README.md)
- [Figures S1–S9 with legends (PDF)](data/published/20261219/Document_S1.pdf)
- [Tables S1–S14 (Excel)](data/published/20261219/Tables_S1-S14.xlsx) and [82 sections with source CSVs](data/published/20261219/index.md)
- [Analysis functions in Python](src/capsaicin/coherence/), [independent checks in R](R/coherence.R) and [reproduction guide](docs/coherence.md)

The analysis version is v10.01. The V8 figures and table labels use the same aggregate estimates. The date in the data directory identifies the frozen inputs.

## Rebuild the displays

Run these commands from the repository root with Python 3.12. Choose an output directory that does not exist.

```sh
python -m pip install -r dependencies/requirements-coherence.txt
python scripts/build_final_artifacts.py --output ../capsaicin-displays
```

The build reads aggregate data only. It checks every supplemental table against its source and generates figures, editable tables and a software version record. See [the evidence map](docs/artifact_alignment.md) for the calculation and denominator behind each comparison.

## Data access

Individual ratings and physiological recordings are restricted. Requests go to the study's lead contact and require ethics approval, compatibility with participant consent and a signed data-use agreement. The repository excludes participant-level predictions, identity maps and source signals. See [data handling](docs/data_privacy.md).

## Check the software

```sh
python -m pip install -r requirements.txt -r requirements-dev.txt
python -m unittest discover -s tests -v
python scripts/verify_repository_structure.py
python scripts/verify_public_release.py
```

The [code guide](docs/code_guide.md) covers the study estimators and the broader method library. See [input fields](docs/field_contract.md), [method scope](docs/analysis_plan.md) and [reproduction](docs/reproducibility.md) for synthetic examples and controlled-input workflows.
