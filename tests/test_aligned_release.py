"""Protect complete current numbering, estimators and output isolation."""

import json
from pathlib import Path
import sys
import tempfile
import unittest

import numpy as np
import pandas as pd
from scipy import stats

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from capsaicin.aligned_artifacts import export_tables


class AlignedReleaseTests(unittest.TestCase):
    def test_complete_numbering_and_byte_preservation(self):
        # Exercise both numbering ranges using explicitly synthetic source rows.
        for count in (29, 31):
            with self.subTest(count=count), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                keys = ["1", "2"] + [f"S{k}" for k in range(1, count + 1)]
                mapping = {f"Table{k}_example.csv": f"synthetic_{k}.csv" for k in keys}
                for number, name in enumerate(mapping.values(), 1):
                    (root / name).write_bytes(
                        f"n,mean\\r\\n{number},1.20\\r\\n".encode()
                    )
                config = {
                    "main_tables": 2,
                    "supplement_tables": count,
                    "table_sources": mapping,
                    "inputs": list(mapping.values()),
                }
                destination = root / "tables"
                export_tables(root, config, destination)
                self.assertEqual(len(list(destination.glob("*.csv"))), len(keys))
                for name, source in mapping.items():
                    self.assertEqual(
                        (destination / name).read_bytes(), (root / source).read_bytes()
                    )
                with self.assertRaisesRegex(ValueError, "exactly"):
                    export_tables(
                        root,
                        {**config, "supplement_tables": count + 1},
                        root / "incomplete",
                    )
                with self.assertRaisesRegex(ValueError, "declared inputs"):
                    export_tables(root, {**config, "inputs": []}, root / "undeclared")

    def test_synthetic_cluster_covariance_and_multiplicity(self):
        from capsaicin import physiology as module

        rng = np.random.default_rng(17)
        groups = np.repeat(np.arange(12), 4)
        blocks = np.tile(np.arange(1, 5), 12)
        x = rng.normal(size=48)
        y = (
            0.7 * x
            + np.repeat(rng.normal(size=12), 4)
            + blocks * 0.2
            + rng.normal(size=48)
        )
        data = pd.DataFrame({"person_id": groups, "block": blocks, "x": x, "y": y})
        prepared = module.prepare(data, "y", ["x"])
        result = module.fit(prepared)
        design = np.column_stack(
            [x, pd.get_dummies(blocks, drop_first=True), pd.get_dummies(groups)]
        ).astype(float)
        bread = np.linalg.inv(np.einsum("ni,nj->ij", design, design))
        beta = np.einsum("ij,nj,n->i", bread, design, y)
        residual = y - np.einsum("ni,i->n", design, beta)
        scores = np.array(
            [
                np.einsum("ni,n->i", design[groups == g], residual[groups == g])
                for g in range(12)
            ]
        )
        projected = np.einsum("gi,ij->gj", scores, bread)
        covariance = (
            (12 / 11)
            * (47 / (48 - design.shape[1]))
            * np.einsum("gi,gj->ij", projected, projected)
        )
        self.assertAlmostEqual(result["b"][0], beta[0], places=11)
        self.assertAlmostEqual(result["se"][0], np.sqrt(covariance[0, 0]), places=11)
        for method in ["BY", "BH"]:
            values = np.array([0.001, 0.04, 0.2, 0.9])
            np.testing.assert_allclose(
                module.adjust(values, method),
                stats.false_discovery_control(values, method=method.lower()),
            )
        with self.assertRaisesRegex(ValueError, "duplicate"):
            module.prepare(pd.concat([data, data.iloc[[0]]]), "y", ["x"])
        data["x"] = 1.0
        with self.assertRaisesRegex(ValueError, "rank deficient"):
            module.prepare(data, "y", ["x"])

    def test_fresh_output_required(self):
        from capsaicin.aligned_artifacts import build

        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "existing"
            output.mkdir()
            config = Path(directory) / "synthetic.json"
            config.write_text(json.dumps({}))
            with self.assertRaises(FileExistsError):
                build(ROOT, config, output)


if __name__ == "__main__":
    unittest.main()
