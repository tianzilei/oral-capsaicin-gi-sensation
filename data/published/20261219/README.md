# Psychophysiology v10.01

This export covers the temporal alignment of gastrointestinal discomfort ratings, optical hemoglobin signals and heart rate during an oral capsaicin challenge. The main analysis uses nominal minutes 1 through 10.

| File | Contents |
| --- | --- |
| [Supporting Information 1](Supporting_Information_1_Figures.pdf) | Nine vector figures S1–S9 with legends |
| [Supporting Information 2](Supporting_Information_2_Tables.xlsx) | Contents and Tables S1–S14, with 82 sections and 4,255 data rows |
| [Tables and figures](Figures_and_main_tables.pdf) | Main Tables 1–2 on pages 1–2, Figures 1–5 on pages 3–7 and Figures S1–S9 on pages 8–16 |
| [Section index](index.md) | One link per section to the source CSV in [aggregates](aggregates/) |
| [Main table panels](main_tables/) | Six CSVs containing the displayed values and units for Tables 1A–2C |

Use the [reproduction guide](../../../docs/psychophysiology.md) for the [figure and table scripts](../../../scripts/psychophysiology/), [Python estimators](../../../src/capsaicin/coherence/) and [R checks](../../../R/coherence.R).

## Reading the files

Use the section index to look up a CSV. Historical source filenames can refer to earlier table numbers. For example, section S5A uses [TableS03a_pairing.csv](aggregates/TableS03a_pairing.csv). The [layout](layout.json) maps the displayed sections to the input filenames, notes, row counts and display order. The CSVs retain their original numerical precision. The main table panels retain their printed rounding.

The nested sample counts are 215 enrolled, 206 with ten ratings, 135 with complete imaging and 103 with complete heart rate in that imaging sample. Same-month comparisons in the heart rate subset require a peer, leaving 102 participants. The month numbers are stratum indices. Channel coordinates refer to a common layout. Deletion diagnostics report ranges or group summaries.

The archive contains aggregate data only. Individual records, identity mappings, recordings, collection logs and participant-level predictions are excluded. The [November export](../20261126/README.md) has a separate numbering scheme and prediction task.
