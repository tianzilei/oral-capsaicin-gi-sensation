# Temporal components and heart rate

The independent sample has 193 baselines. Ten ratings were available in 185. The primary analysis uses 164 records with common channels and the equal-region analysis uses 137. The samples share 136 participants. The primary rule was chosen after earlier results were examined. The heart rate samples contain 153 and 127, with 126 shared participants. The comparison in S6E removes numerical series that continue beyond a review threshold. The recorded data retain those observations when assessment continued.

## Aggregate evidence

- [Source index](index.md) with six main table sections and 97 additional sections
- [Workbook](Tables_S1-S14.xlsx) and [additional figures](Document_S1.pdf)
- [Sample](Figure_1.pdf), [components](Figure_2.pdf), [heart rate](Figure_3.pdf), [pairing](Figure_4.pdf) and [reconstruction](Figure_5.pdf)

S5D2 and S5E use 4,999 stratified bootstrap draws. S6E includes a 19,999-draw repeat and the stopping-threshold sensitivity. S12A reports the signed full-series shift with 4,999 draws. S12D–F report the opposite sign, before minus after, so that positive values indicate weaker agreement. S12D uses 19,999 draws. Component-specific partial correlations use different denominators. Only the terms of the full-series projection add to its reduction.

## Rebuild figures

Run from the repository root under Python 3.12. Supply two output paths that do not yet exist. These commands use the CSVs only. They use Arial on macOS or DejaVu Sans on Linux. Figure labels and the record flow follow this frozen sample.

```sh
python -m pip install -r dependencies/requirements-coherence.txt
python scripts/analysis_v11/plots.py data/published/20261224/aggregates ../main-displays
python scripts/analysis_v11/supporting.py data/published/20261224/aggregates ../additional-displays
```

## Controlled reanalysis

[Component calculations](../../../scripts/analysis_v11/estimate_components.py) require an authorized, locally prepared file. Each row contains person, month, minute, hbo, rating and hr. Use a stable sortable participant key and original consecutive minutes 1 to 10. Supply one optical sample at a time. For heart rate, use only complete matched observations and preserve the order used for resampling. The estimator does not build the sample from identifiable waveforms. The group sizes and intervals condition on the observed months. Input ordering affects finite Monte Carlo limits.

```sh
python scripts/analysis_v11/estimate_components.py INPUT.csv OUTPUT.csv --draws 4999 --seed 20261219
python scripts/analysis_v11/estimate_components.py INPUT.csv THRESHOLD.csv --strict
python scripts/analysis_v11/estimate_components.py MATCHED.csv HEART.csv --heart
```

The default for the last two commands is 19,999 draws with seed 20261224. The numerical analysis uses Python 3.12.13, NumPy 2.2.6, pandas 2.2.3, SciPy 1.15.3, NeuroKit2 0.2.13 and R 4.6.1. The figures use ReportLab 4.4.10. Existing [method modules](../../../src/capsaicin/coherence/) cover peer pairing, temporal decomposition, spatial statistics and reconstruction. Source and assessment records, linkage decisions and participant-level outputs are restricted. Aggregate data alone cannot reproduce the participant bootstrap or the held-out fits.

The [earlier snapshot](../20261219/) remains available for historical comparisons. Its sample and analysis roles differ.
