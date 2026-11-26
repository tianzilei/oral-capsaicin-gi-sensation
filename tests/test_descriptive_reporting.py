"""Verify scheduled-minute summaries and selection on synthetic records."""

import csv
from pathlib import Path
import sys
import tempfile
import unittest

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from capsaicin.descriptive_reporting import (
    early_ratings,
    load_cohort,
    model_memberships,
    peak_correlations,
    physiology_inclusion,
)
from capsaicin.final_artifacts import load


class DescriptiveReportingTests(unittest.TestCase):
    def setUp(self):
        self.config = load(ROOT / "config/descriptive_reporting_20261126_v1.json")
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.source = Path(self.temp.name) / "synthetic.csv"
        self.rows = [
            ["SYN-E", "女", 20, 21, 0, 2, 0, 0, 1, "E", *([""] * 14)],
            ["SYN-T", "男", 21, 23, 3, "", 8, 10, "T", *([""] * 15)],
            ["SYN-C1", "女", 22, 24, *(list(range(1, 11)) * 2)],
            ["SYN-C2", "男", 23, 25, *([5] * 20)],
        ]
        self.write_cohort()

    def write_cohort(self):
        with self.source.open("w", newline="") as stream:
            writer = csv.writer(stream)
            writer.writerow(
                ["ID", "Sex", "Age", "BMI", *[f"VAS_{i}min" for i in range(1, 21)]]
            )
            writer.writerows(self.rows)

    def test_early_mean_requires_all_five_ratings(self):
        _, ratings, group = load_cohort(self.source, self.config)
        early = early_ratings(ratings, group, self.config).set_index(
            ["group", "rating"]
        )
        self.assertEqual(early.at[("E", "1"), "median"], 0)
        self.assertEqual(early.at[("E", "1-5 mean"), "median"], 0.6)
        self.assertEqual(early.at[("T", "2"), "n"], 0)
        self.assertEqual(early.at[("T", "1-5 mean"), "n"], 0)
        self.assertEqual(early.at[("Complete", "1-5 mean"), "median"], 4)

    def test_missing_unclassified_trajectory_is_not_a_complete_record(self):
        self.rows[3][-1] = ""
        self.write_cohort()
        with self.assertRaisesRegex(ValueError, "all scheduled ratings"):
            load_cohort(self.source, self.config)

    def test_correlations_align_subjects_and_require_complete_ten_minutes(self):
        _, ratings, _ = load_cohort(self.source, self.config)
        scores = pd.DataFrame(
            {"X1": [1, 2], "X2": [2, 1]},
            index=["SYN-C2", "SYN-C1"],
        )
        rows = peak_correlations(ratings, scores, self.config)
        self.assertEqual([row["n_subjects"] for row in rows], [2, 2])
        self.assertAlmostEqual(rows[0]["spearman"], 1.0)
        self.assertAlmostEqual(rows[1]["spearman"], -1.0)
        with self.assertRaisesRegex(ValueError, "complete-interval"):
            peak_correlations(ratings, scores.iloc[1:], self.config)

    def test_model_complement_and_recording_population(self):
        cohort, ratings, group = load_cohort(self.source, self.config)
        model = pd.DataFrame(
            [
                (roi, metric, person, block)
                for roi, metric in [
                    *self.config["ecg_targets"],
                    *self.config["left_hbr_targets"],
                ]
                for person, block in [("SYN-C1", 1), ("SYN-C1", 3), ("SYN-T", 1)]
            ],
            columns=["roi", "metric", "person_id", "block"],
        )
        flow = pd.DataFrame(
            [
                ("ECG" if roi == "ECG" else "Hb", roi, metric, 1, 2)
                for roi, metric in model[["roi", "metric"]]
                .drop_duplicates()
                .itertuples(index=False)
            ]
            + [("EGG", "two_channel_mean", "three_spectral_descriptors", 2, 4)],
            columns=["modality", "region", "metric", "final_people", "final_blocks"],
        )
        members = model_memberships(model, flow, 2)
        table = physiology_inclusion(
            cohort,
            ratings,
            group,
            {"SYN-C1", "SYN-T"},
            {"SYN-C1", "SYN-E"},
            members,
            self.config,
        ).set_index(["sample", "status"])
        self.assertEqual(table.at[("Selected ACQ", "Included"), "n"], 2)
        self.assertEqual(table.at[("Final ECG", "Included"), "n"], 1)
        self.assertEqual(table.at[("Final ECG", "Excluded"), "n"], 3)
        self.assertEqual(table.at[("Final ECG", "Excluded"), "early_mean_n"], 2)
        self.assertEqual(
            table.at[("Both left frontal HbR models", "Included"), "complete20"], 1
        )
        with self.assertRaisesRegex(ValueError, "unique"):
            model_memberships(pd.concat([model, model.iloc[[0]]]), flow, 2)
