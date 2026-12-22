# Reproduction

Run the commands below from the root of the [oral-capsaicin-gi-sensation repository](../README.md).

## Study displays and estimator checks

The [reproduction guide](coherence.md) covers the 14 figures, two main tables, indexed workbook, analysis interfaces and synthetic checks. [Find a reported result](artifact_alignment.md) by population, outcome or figure number.

Run the following checks from the repository root. Supply a fresh path for each output directory.

```sh
python run.py doctor
python run.py demo --output ../synthetic-demo
python run.py inventory
python run.py plan
```

The inventory counts aggregate files. The plan describes the general method library. The [study index](../data/published/20261219/index.md) identifies the inputs that support the ten-minute analysis. Other method inputs under `data/aggregate_sources` serve independent analysis routines and regression checks.

## Controlled-input descriptions

Use [the descriptive configuration](../config/descriptive_reporting_20261126_v1.json) and the recorded Python dependencies to calculate peak-score correlations, early ratings and physiological inclusion summaries. The command writes `early_ratings.csv`, `physiology_inclusion.csv`, `fpca_correlations.csv` and a separate provenance record in a new directory outside this repository.

```sh
python scripts/build_descriptive_tables.py \
  --cohort ADJUDICATED_WIDE_COHORT_CSV \
  --fpca-scores RETAINED_COMPLETE_10_MINUTE_SCORE_CSV \
  --acq-recordings SELECTED_ACQ_RECORDING_CSV \
  --hb-recordings SELECTED_HB_RECORDING_CSV \
  --eligible-blocks NOMINAL_MODEL_ROWS_CSV \
  --output NEW_CONTROLLED_DIRECTORY
```

The cohort file uses the wide rating contract with `ID`, `Sex`, `Age` and `BMI`. The score file must contain `subject_id`, `X1` and `X2` from the reference fit on the complete minutes 1–10. The recording lists use `person_id`. Supply the nominal ECG and Hb model rows after the rating/window eligibility and quality checks, with `roi`, `metric`, `person_id` and `block`. The command requires two distinct blocks per participant and target and checks final participant and block counts against the population flow input. The base FPCA input provides the historical correlations to which the maximum-score rows are appended.

Keep the run provenance with the controlled inputs. It records hashes of the inputs and configuration, code revision and software versions. The public export reads the retained aggregates and requires no controlled files.

## New numerical runs

Supply controlled individual inputs separately, preserve actual observation times and define eligibility before fitting. Keep all individual outputs outside the public repository. Record the complete configuration and software environment in a new output directory. Historical private run inventories and recovery journals are not required by the supported library APIs.

The `logical-stream-v2` rule serializes the complete logical seed tuple as canonical UTF-8 JSON, includes its byte length, pads to 32-bit boundaries and supplies the resulting unsigned words to NumPy SeedSequence. Task identity and replicate number determine streams independently of scheduling order. This rule changes future draws relative to earlier software; it does not recreate historical replicate streams. Retained aggregate estimates are unchanged.

Recorded dependency pins describe the original environments. A different Python or numerical-library version must be reported as a different execution environment. Resource telemetry is optional for numerical workers; an unavailable monitor is labelled explicitly. Running the R subprocess resource guard requires psutil.

## Checks

Run the synthetic tests and both current-tree publication checks from the README. Test fixtures must remain synthetic. Statistical equivalence checks compare numerical arrays, coefficients and output tables directly. No publication success is implied by a local test result.
