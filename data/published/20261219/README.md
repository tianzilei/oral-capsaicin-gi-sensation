# Evidence for the ten-minute analysis

The public inputs are whole-sample and subgroup summaries. The files in this directory use one figure and table numbering scheme. The same 82 aggregate CSVs support the v10.01 calculations and the V8 displays.

## Main figures

| Figure | Comparison | Supplemental sources |
| --- | --- | --- |
| [1](Figure_1.pdf) | Group trajectories and individual correlations | [S1–S3](index.md#s1) |
| [2](Figure_2.pdf) | Own versus same-month peer products | [S4–S5](index.md#s4) |
| [3](Figure_3.pdf) | Linear trends, residual variation and rank ordering | [S5–S7](index.md#s5) |
| [4](Figure_4.pdf) | Heart rate and optical signals | [S5](index.md#s5), [S12](index.md#s12), [S13](index.md#s13) |
| [5](Figure_5.pdf) | Held-out-month reconstruction error | [S8–S11](index.md#s8), [S13–S14](index.md#s13) |

[Panel captions](captions.json) identify the measures, populations and comparisons. The [evidence map](../../../docs/artifact_alignment.md) explains why some panels have different denominators.

## Main tables

| Table | Panel A | Panel B | Panel C |
| --- | --- | --- | --- |
| 1. Samples | [Nested samples](main_tables/T1A.csv) | [Optical coverage](main_tables/T1B.csv) | [Heart-rate coverage](main_tables/T1C.csv) |
| 2. Reconstruction | [Model comparisons](main_tables/T2A.csv) | [Paired contrasts](main_tables/T2B.csv) | [Separate detrended fits](main_tables/T2C.csv) |

These six CSVs preserve the displayed precision. Read the [headings and footnotes](main_tables/notes.json) for units, denominators and interval definitions. Source CSVs retain the underlying precision.

## Supplemental evidence

- [Document S1](Document_S1.pdf) contains nine figures, one per page. Each legend identifies the evidence category of each panel.
- [Tables S1–S14](Tables_S1-S14.xlsx) contains a Contents sheet and 4,255 data rows across 82 sections.
- The [section index](index.md) links each section to a source file and the matching workbook address. The [layout](layout.json) stores section order, titles, roles, notes and source names.

Use the [reproduction guide](../../../docs/coherence.md) to rebuild displays and check the estimators. The optical measurements refer to a common channel layout. The month labels are recording strata. Individual recordings and raw timing logs remain restricted.
