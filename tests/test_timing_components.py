"""Synthetic analysis checks and aggregate identities for the current sample."""

import csv
from pathlib import Path
import sys
import unittest
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
CODE = ROOT / "scripts" / "analysis_v11"
DATA = ROOT / "data" / "published" / "20261224" / "aggregates"
sys.path.insert(0, str(CODE))
from estimate_components import analyze

sys.path.pop(0)


class ComponentTests(unittest.TestCase):
    def test_partial_and_sum(self):
        x = np.random.default_rng(13).normal(size=(28, 10, 3))
        x[:, :, 0] += 1.1 * x[:, :, 2]
        x[:, :, 1] += 0.6 * x[:, :, 2]
        g = np.arange(28) // 14
        z = list(analyze(x, g, 99, 57, heart=True))
        result = {(v["component"], v["metric"]): v["estimate"] for v in z}
        for m in ("before", "after", "reduction"):
            self.assertAlmostEqual(
                result["trend_term", m] + result["residual_term", m],
                result["full_series", m],
            )
        x -= x.mean(1, keepdims=True)
        for m in (0, 1):
            x[g == m] -= x[g == m].mean(0)
        p = x.reshape(-1, 3)
        corr = np.corrcoef(p.T)
        expected = (corr[0, 1] - corr[0, 2] * corr[1, 2]) / np.sqrt(
            (1 - corr[0, 2] ** 2) * (1 - corr[1, 2] ** 2)
        )
        self.assertAlmostEqual(float(expected), result["full_series", "after"])

    def test_error_state(self):
        x = np.random.default_rng(19).uniform(1, 9, (24, 10, 3))
        with np.errstate(all="warn"):
            original = np.geterr()
            rows = analyze(x, np.arange(24) // 12, 29, 65)
            next(rows)
            self.assertEqual(np.geterr(), original)
            with self.assertRaises(FloatingPointError):
                list(analyze(x * 0, np.arange(24) // 12, 29, 65))
            self.assertEqual(np.geterr(), original)

    def test_threshold(self):
        x = np.random.default_rng(19).uniform(1, 9, (24, 10, 3))
        x[0, 0, 1] = 10
        x[1, 4:6, 1] = 0
        x[2, 9, 1] = 10
        self.assertEqual(
            list(analyze(x, np.arange(24) // 12, 29, 65, strict=True))[0]["n"], 22
        )

    def test_frozen_source(self):
        with (DATA / "S12D.csv").open() as f:
            v = {
                (r["sample"], r["component"], r["statistic"]): float(r["estimate"])
                for r in csv.DictReader(f)
            }
        for s in ("A", "B"):
            self.assertAlmostEqual(
                v[s, "Trend", "Reduction"] - v[s, "Residual", "Reduction"],
                v[s, "Difference", "Reduction"],
            )
            self.assertAlmostEqual(
                v[s, "Trend term", "Reduction"] + v[s, "Residual term", "Reduction"],
                v[s, "Full series", "Reduction"],
            )
        for name, n in [("S5D2", 164), ("S5E", 137)]:
            with (DATA / (name + ".csv")).open() as f:
                r = [k for k in csv.DictReader(f) if k["Hb"] == "HbO"]
            self.assertEqual(int(r[0]["n"]), n)
            self.assertAlmostEqual(
                float(r[0]["value"]) - float(r[1]["value"]), float(r[2]["value"])
            )
