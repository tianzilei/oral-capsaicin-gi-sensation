"""Check the v10.01 workbook, aggregate identities, and publication boundaries."""

import sys
import unittest
from pathlib import Path
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "psychophysiology"))
from prepare import ROOT as EXPORT
from prepare import sections
from workbook import NAME, reconcile


class DisplayTests(unittest.TestCase):
    def test_all_sections(self):
        pages = sections()
        sources = {
            section["file"] + ".csv" for page in pages for section in page["sections"]
        }
        self.assertEqual(len(sources), 82)
        self.assertEqual(
            sources,
            {
                p.name
                for p in (EXPORT / "aggregates").glob("*.csv")
                if not p.name.startswith(".")
            },
        )
        self.assertEqual(reconcile(), dict(tables=82, rows=4255, cells=32452))

    def test_files(self):
        with ZipFile(EXPORT / NAME) as archive:
            for item in archive.namelist():
                self.assertNotRegex(
                    item.lower(),
                    r"externallinks|vbaproject|embeddings|comments|connections",
                )
                if item.endswith(".rels"):
                    self.assertNotIn(b'TargetMode="External"', archive.read(item))
        for name in (
            "Supporting_Information_1_Figures.pdf",
            "Figures_and_main_tables.pdf",
        ):
            data = (EXPORT / name).read_bytes()
            self.assertTrue(data.startswith(b"%PDF-"))
            for token in (b"/EmbeddedFile", b"/JavaScript", b"/Launch"):
                self.assertNotIn(token, data)

    def test_estimates(self):
        q = {s["id"]: s["body"] for p in sections() for s in p["sections"]}
        for row in q["S5A"]:
            self.assertAlmostEqual(row[4] - row[5], row[6])
        self.assertAlmostEqual(q["S5B"][1][2] + q["S5B"][2][2], q["S5A"][0][6])
        for row in q["S5D1"]:
            self.assertAlmostEqual(row[6] * row[7] * row[9], row[3])
        for i in range(0, 18, 3):
            self.assertAlmostEqual(
                q["S7A"][i][4] - q["S7A"][i + 1][4], q["S7A"][i + 2][4]
            )
            self.assertAlmostEqual(
                q["S12A"][i + 1][4] - q["S12A"][i][4], q["S12A"][i + 2][4]
            )
        mse = {
            r[4]: r[6]
            for r in q["S13A1"]
            if r[0] == 103 and r[2] == "Centered" and r[5] == "MSE"
        }
        gain = 100 * ((mse["H"] - mse["HO"]) - (mse["T"] - mse["O"])) / mse["T"]
        self.assertAlmostEqual(gain, q["S13C"][1][6])
