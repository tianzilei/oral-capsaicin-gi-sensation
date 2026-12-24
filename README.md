# Oral capsaicin, optical signals and gastrointestinal discomfort

The [current analysis](data/published/20261224/README.md) compares participant slopes with deviations around individual trends across ten one-minute observations. The primary sample consists of 164 participants with usable common channels. Equal weighting of 11 regions is a sensitivity analysis in 137 participants.

## Current evidence

| Analysis | Display | Aggregate estimates |
| --- | --- | --- |
| Sample and observation windows | [Figure 1](data/published/20261224/Figure_1.pdf) | [Eligibility](data/published/20261224/index.md#s1) |
| Linear and residual agreement | [Figure 2](data/published/20261224/Figure_2.pdf) | [Components](data/published/20261224/index.md#s5) |
| Heart rate adjustment in 153 participants | [Figure 3](data/published/20261224/Figure_3.pdf) | [Matched contrasts](data/published/20261224/index.md#s12) |
| Individual and peer comparisons | [Figure 4](data/published/20261224/Figure_4.pdf) | [Pairing](data/published/20261224/aggregates/S5A.csv) |
| Concurrent rating reconstruction | [Figure 5](data/published/20261224/Figure_5.pdf) | [Held-out error](data/published/20261224/index.md#s13) |

- [Aggregate CSV index](data/published/20261224/index.md), [workbook](data/published/20261224/Tables_S1-S14.xlsx) and [additional displays](data/published/20261224/Document_S1.pdf)
- [Rebuild current figures and compute the temporal contrasts](data/published/20261224/README.md#rebuild-figures)
- [Analysis code](scripts/analysis_v11/), [core methods](src/capsaicin/coherence/) and [independent R checks](R/coherence.R)

## Historical analysis

The [previous sample and displays](data/published/20261219/) remain frozen. The original command in the [historical reproduction guide](docs/coherence.md) builds the earlier figures.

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
