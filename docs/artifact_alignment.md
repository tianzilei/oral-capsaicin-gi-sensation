# Evidence map

Use the [section index](../data/published/20261219/index.md) to match each identifier to a worksheet address and a CSV. A section's role describes its use in this analysis. The analyses were developed after data collection.

| Claim or check | Display | Source and calculation |
| --- | --- | --- |
| Sample formation | Table 1, Figures 1 and S1 | S1–S2. Of 215 participants, 206 provided ten ratings. Of those, 135 had complete optical coverage, 29 had no optical file and 42 had incomplete coverage. |
| Group means and individual correlations | Figure 1B | S2C1–C2. All 135 contribute to mean curves. Three constant rating series have no individual correlation, leaving 132. |
| Recording times and window choice | Figures S2–S3 | S2–S4 and S6. The first ten nominal minutes define the analysis window. The observation counts extend to minute 20. |
| Difference between pairings | Figure 2 | S5A. Subtract the same-month peer product from the own product under a shared scaling rule. |
| Time components | Figures 3 and S4 | S5B and S5D1. Linear and remainder contributions sum to D. S5D2 uses separate norms. S6–S7 cover slope ranks, omission and scaling checks. |
| Heart-rate adjustment | Figures 4 and S5 | S5A and S12. A same-month peer is available to 102 people. The matched adjustment uses all 103 with complete heart rate. |
| Spatial and functional comparisons | Figures S6–S8 | S8–S11. Check the sample size, channel group, adjustment and multiplicity family for each comparison. |
| Held-out reconstruction | Table 2, Figures 5 and S9 | S13–S14. Relative to elapsed time alone, adding mean HbO reduced MSE by 4.94% and RMSE by 0.034 rating points among 135 participants. |

## Comparing model gains

Table 2A uses the preceding model's mean squared error (MSE). For the 103 participants with heart rate, the incremental HbO gain after including heart rate is 2.30%. Table 2B and Figure 4C express both gains as percentages of the time-only MSE. On that scale the gain is 2.28 percentage points with heart rate and 3.39 without it. Their paired difference is −1.11 percentage points.

The projected components in Table 2B partition a single set of held-out errors. Table 2C refits models after detrending. Both comparisons use concurrent measurements. A held-out participant's mean rating defines the target and is excluded from fitting.

See the [study estimators and resampling settings](coherence.md) and [all display files](../data/published/20261219/README.md).
