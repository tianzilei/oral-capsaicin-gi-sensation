# Reproducing the psychophysiology displays and checking the estimators

## Rebuild from the public aggregates

Run these commands from the repository root in a Python 3.12 environment. Choose a new output directory each time.

```sh
python -m pip install -r dependencies/requirements-psychophysiology.txt
python scripts/psychophysiology/build.py --output ../v10-01-displays
```

Add `--tiff` for 600 dpi TIFFs. The [builder](../scripts/psychophysiology/build.py) writes 14 individual PDFs and editable SVGs, two PDF collections with legends, two editable main tables, a legend document, a workbook and a version record. The heart-rate equation is editable in the legend document. The [released files](../data/published/20261219/README.md) preserve the reviewed fonts, pagination and combined 16-page layout.

The source is the [December export](../data/published/20261219/). The builder converts 82 aggregate CSVs into labeled sections, verifies every header and 32,452 data cells against the released workbook, writes the CSV values into a copy of its styled template, then reopens and verifies the copy. The six main table panels supply printed values. Captions, annotations, axis ranges and some labels are specific to this export. Rendering on a different software stack may change glyph positions or PDF metadata.

## Check the analysis code with synthetic data

The [Python library](../src/capsaicin/coherence/) computes aggregate estimates in memory. It accepts aligned, prequalified grids. No raw files or private registry are needed for tests.

```sh
python -m pip install -r requirements.txt
python -m unittest discover -s tests -p 'test_coherence.py' -v
python -m unittest discover -s tests -p 'test_psychophysiology_export.py' -v
```

This synthetic example uses few draws for a quick check. Run it from the repository root.

```python
import sys
sys.path.insert(0, "src")
import numpy as np
from capsaicin.coherence import analyze

rng = np.random.default_rng(95)
month = np.repeat([1, 3, 5, 8, 11], 6)
optical = rng.normal(size=(30, 10, 2, 11))
rating = rng.uniform(1, 9, (30, 10))
hr = rng.normal(70, 3, size=rating.shape)
hr[1:6, 0] = np.nan
demo = analyze(rating, optical, hr, month, bootstrap=15, permutations=29)
print("Synthetic example", demo["tables"]["pairing"][0])
```

## Input contract and scope

A row represents one participant throughout. Columns represent consecutive nominal minutes 1–10. The function requires complete ratings on the 0–10 scale and complete optical grids. Preserve stopping codes and missing observations during input preparation. Exclude incomplete grids from this complete-window estimator. A flat but observed rating trajectory remains eligible.

| Argument | Shape | Meaning |
| --- | --- | --- |
| rating | N × 10 | Discomfort ratings |
| optical | N × 10 × 2 × 11 | HbO then HbR, each in group order G01–G11 from S9A |
| heart_rate | N × 10 | Beats per minute, with NaN for missing observations |
| month | N | Integer recording-month strata in shared participant order |

The combined function expects three or more months with peers for both the imaging and strict HR samples. A participant with incomplete HR can still contribute to the imaging analysis. A singleton month remains in matched HR correlations and reconstruction. The singleton contributes zero within-month covariance and is excluded from same-month pairing. Keep any controlled inputs and new analysis outputs outside the repository. The function returns tables, software versions and parameters without writing participant arrays.

| Calculation | Implementation | Related tables |
| --- | --- | --- |
| Own and peer products after pooled RMS scaling, whole-trajectory permutations, BY adjustment and max statistics | [pairing.py](../src/capsaicin/coherence/pairing.py) | S5 |
| Linear and remainder components, paired changes under unit RMS scaling, leave-one-month-out estimates and slope ranks | [temporal.py](../src/capsaicin/coherence/temporal.py) | S5–S7 |
| Within-month correlations before and after matched HR adjustment, spatial components and regional comparisons | [spatial.py](../src/capsaicin/coherence/spatial.py) | S10–S12 |
| Held-out-month reconstruction, paired gains, nested spatial ridge and participant folds | [reconstruction.py](../src/capsaicin/coherence/reconstruction.py) | S13–S14 |
| Independent QR projection and leave-month-out linear models | [coherence.R](../R/coherence.R) | S7 and S13 |

Use `extended=True` for spatial decomposition, regional inference, nested ridge and repeated participant splits. For an independent point check, source the R file and call `coherence_components(signal, rating, month)` or `coherence_cv(rating, hbo, month, hr)` with complete, matched matrices. Supply the equal-weight mean over the 11 optical groups for a single signal.

The own-minus-peer statistic D averages participant differences. Its linear and remainder contributions add to D. Each component cosine uses its own norms. The HR comparison subtracts the unadjusted whole-trajectory correlation from the adjusted one on the same rows. For reconstruction, T includes minute indicators, O adds mean HbO, H adds HR to T, and HO includes both signals. The paired percentage-point change is `100 * ((MSE_H - MSE_HO) - (MSE_T - MSE_O)) / MSE_T`. This task reconstructs concurrent centered trajectories. Held-out targets do not enter training.

## Archived randomization settings

The v10.01 functions retain the study's NumPy generator order. Whole participants are resampled within month. Pairing and rank bootstraps require at least two distinct participants per stratum. The normalized comparison resamples whole rows, keeping repeated draws together across scales. The sequence depends on participant order, month order and draw counts.

| Calculation | Initial seed | Draws |
| --- | ---: | --- |
| Imaging pairing and additive split | 20261222 | 4,999 bootstrap, 99,999 pairing permutations |
| HR subset pairing | 20261223 | 4,999 bootstrap, 99,999 permutations |
| Normalized components, rank checks and matched reconstruction | 20261219 per routine | 4,999 bootstrap, 99,999 rank permutations |
| Regional comparisons and matched HR | 20261254 for imaging, 20261255 for HR | 4,999 bootstrap |
| Extended reconstruction | 20261281 for imaging, 20261282 for HR | 1,999 bootstrap |
| T versus O permutation | 20261302 | 9,999 permutations |
| Repeated participant folds | 20261931 for imaging, 20261932 for HR | 30 repetitions of five folds |

The recorded seeds are integers. The tests use small synthetic examples and check independent least-squares fits, peer products, matched adjustment and aggregate identities. The released summaries cannot reconstruct individual trajectories. Raw-signal extraction, device linkage, screening and the original controlled-data runs are outside this public workflow.
