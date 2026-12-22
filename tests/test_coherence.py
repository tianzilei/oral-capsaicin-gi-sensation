"""Synthetic checks for the temporal coherence estimators."""

import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from capsaicin.coherence import analyze, common, temporal


def synthetic_inputs():
    rng = np.random.default_rng(95)
    months = np.repeat([1, 3, 5, 8, 11], 6)
    x = rng.normal(size=(30, 10, 2, 11))
    y = rng.uniform(1, 9, (30, 10))
    h = rng.normal(70, 3, size=y.shape)
    h[1:6, 0] = np.nan
    return y, x, h, months


class CoherenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.y, cls.x, cls.h, cls.month = synthetic_inputs()
        cls.tables = analyze(
            cls.y,
            cls.x,
            cls.h,
            cls.month,
            bootstrap=15,
            permutations=29,
            extended=True,
            ridge_bootstrap=5,
            cv_permutations=39,
            repeats=2,
        )["tables"]

    def test_direct_peer_difference_and_components(self):
        def standardize(v):
            z = v - v.mean(axis=1, keepdims=True)
            return z / np.sqrt(np.mean(z * z))

        a = standardize(self.x[:, :, 0].mean(axis=-1))
        b = standardize(self.y)
        difference = []
        for i, month in enumerate(self.month):
            peers = (self.month == month) & (np.arange(len(b)) != i)
            difference.append(np.mean(a[i] * (b[i] - b[peers].mean(axis=0))))
        d = np.mean(difference)
        self.assertAlmostEqual(self.tables["pairing"][0]["delta"], d)
        linear, remainder, total = self.tables["G1_components"][:3]
        self.assertAlmostEqual(linear["D"] + remainder["D"], d)
        self.assertAlmostEqual(total["D"], d)
        for part in [linear, remainder, total]:
            self.assertAlmostEqual(part["norm_product"] * part["r"], part["D"])
        self.assertAlmostEqual(
            self.tables["A1_paired"][2]["estimate"], linear["r"] - remainder["r"]
        )
        self.assertEqual([r["n"] for r in self.tables["pairing"]], [30] * 6 + [24] * 9)

    def test_hr_with_singleton(self):
        keep = np.isfinite(self.h).all(axis=1)
        g = self.month[keep]

        def residual(z):
            a = z[keep] - z[keep].mean(1, keepdims=True)
            return np.stack(
                [row - a[g == month].mean(0) for row, month in zip(a, g)]
            ).ravel()

        rating, signal, hr = map(residual, [self.y, self.x[:, :, 0].mean(-1), self.h])

        def adjust(v):
            return v - hr * np.sum(v * hr) / np.sum(hr * hr)

        r = np.corrcoef(rating, signal)[0, 1]
        partial = np.corrcoef(adjust(rating), adjust(signal))[0, 1]
        for row, value in zip(self.tables["matched_HR"][:3], [r, partial, partial - r]):
            self.assertEqual(row["n"], 25)
            self.assertAlmostEqual(row["r"], value)

    def test_independent_leave_month_out_fits(self):
        use = np.isfinite(self.h).all(axis=1)
        g = self.month[use]

        def center(a):
            return (a[use] - a[use].mean(1, keepdims=True)).ravel()

        y = center(self.y)
        t = np.tile(np.eye(10), (len(g), 1))
        o = center(self.x[:, :, 0].mean(-1))
        h = center(self.h)
        mse = {}
        for model, design in {
            "T": t,
            "O": np.c_[t, o],
            "H": np.c_[t, h],
            "HO": np.c_[t, o, h],
        }.items():
            err = np.empty_like(y)
            for month in np.unique(g):
                held = np.repeat(g == month, 10)
                fit = np.linalg.lstsq(design[~held], y[~held], rcond=None)[0]
                err[held] = y[held] - np.sum(design[held] * fit, axis=1)
            mse[model] = np.mean(err**2)
        actual = {
            r["model"]: r["point"]
            for r in self.tables["cv_models"]
            if r["sample"] == "HR" and r["mode"] == "center" and r["metric"] == "MSE"
        }
        for key, expected in mse.items():
            self.assertAlmostEqual(actual[key], expected)
        delta = 100 * ((mse["H"] - mse["HO"]) - (mse["T"] - mse["O"])) / mse["T"]
        self.assertAlmostEqual(self.tables["cv_hr_paired"][1]["point"], delta)
        self.assertEqual(len(self.tables["regional_correlations"]), 528)
        self.assertEqual(len(self.tables["cv_nested"]), 14)
        self.assertEqual(len(self.tables["cv_5fold"]), 28)
        for row in self.tables["cv_permutation"]:
            self.assertEqual(row["p"], (1 + row["exceed"]) / (1 + row["perms"]))

    def test_preserve_flat_series_and_reject_incomplete_grids(self):
        data = np.stack((self.y, self.y), axis=2)
        data[0, :, :] = 5
        scaled, count = temporal.center_scale(data, 1e-12, True)
        np.testing.assert_array_equal(count, [1, 1])
        np.testing.assert_array_equal(scaled[0], 0)
        y = self.y.copy()
        y[1, 3] = np.nan
        with self.assertRaises(ValueError):
            common.validate(y, self.x, self.h, self.month)
        invalid = self.month.copy()
        invalid[0] = 99
        with self.assertRaises(ValueError):
            common.validate(self.y, self.x, self.h, invalid)

    def test_whole_participant_draws_stay_in_month(self):
        draws = temporal.subject_draws(self.month, 20, 301)
        self.assertTrue(np.all(self.month[draws] == self.month))
        np.testing.assert_array_equal(
            draws, temporal.subject_draws(self.month, 20, 301)
        )
