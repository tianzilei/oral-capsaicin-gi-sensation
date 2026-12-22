"""Check the evidence workbook, aggregate identities, and publication boundaries."""

from collections import Counter
import csv
import json
import sys
import unittest
from pathlib import Path
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "coherence"))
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
            "Document_S1.pdf",
            *(f"Figure_{number}.pdf" for number in range(1, 6)),
        ):
            data = (EXPORT / name).read_bytes()
            self.assertTrue(data.startswith(b"%PDF-"))
            for token in (b"/EmbeddedFile", b"/JavaScript", b"/Launch"):
                self.assertNotIn(token, data)

    def test_evidence_map(self):
        pages = sections()
        index = (EXPORT / "index.md").read_text(encoding="utf-8")
        roles = Counter()
        for page in pages:
            self.assertIn(f"## {page['name']}\n", index)
            for entry in page["sections"]:
                roles[entry["role"]] += 1
                row = (
                    f"| {entry['id']} | {page['name']}!B{entry['row']} | "
                    f"[{entry['title']}](aggregates/{entry['file']}.csv) | "
                    f"{entry['role']} | {entry['rows']} |"
                )
                self.assertEqual(index.count(row), 1)
        self.assertEqual(
            roles,
            {
                "Core evidence": 33,
                "Sensitivity analysis": 30,
                "Exploratory analysis": 19,
            },
        )
        self.assertEqual(index.count("](aggregates/"), 82)
        captions = json.loads((EXPORT / "captions.json").read_text(encoding="utf-8"))
        self.assertEqual(len(captions["main"]), 5)
        self.assertEqual(len(captions["supplemental"]), 9)
        for figure in captions["supplemental"]:
            self.assertTrue(
                all(
                    panel["role"] in {"C", "S", "E", "ES"} for panel in figure["panels"]
                )
            )

    def test_main_table_links_and_denominators(self):
        q = {s["id"]: s["body"] for page in sections() for s in page["sections"]}
        folder = EXPORT / "main_tables"
        notes = json.loads((folder / "notes.json").read_text(encoding="utf-8"))
        tables = {}
        for table in notes:
            for panel in table["sections"]:
                key = panel["id"]
                with (folder / f"{key}.csv").open(
                    encoding="utf-8", newline=""
                ) as stream:
                    header, *rows = csv.reader(stream)
                self.assertTrue(rows and all(len(r) == len(header) for r in rows))
                tables[key] = rows
        self.assertEqual(set(tables), {"T1A", "T1B", "T1C", "T2A", "T2B", "T2C"})
        self.assertEqual(tables["T1A"][0], q["S1A1"][0])

        def estimate(section, n, measure, step=None):
            (value,) = [
                r[6]
                for r in q[section]
                if r[0] == n
                and r[2] == "Centered"
                and r[5] == measure
                and (step is None or r[4] == step)
            ]
            return f"{value:.2f}".replace("-", "−")

        for n, step in [(135, "T → O"), (103, "H → HO")]:
            (row,) = [r for r in tables["T2A"] if r[:2] == [str(n), step]]
            self.assertEqual(
                row[3].split()[0], estimate("S13B1", n, "MSE reduction (%)", step)
            )
        for row, label in zip(
            tables["T2B"][1:3],
            ("After HR, common T (pp)", "Difference, common T (pp)"),
            strict=True,
        ):
            self.assertEqual(row[2].split()[0], estimate("S13C", 103, label))
        for row, source in zip(tables["T2C"], q["S13D2"], strict=True):
            self.assertEqual(row[1].split()[0], f"{source[2]:.2f}")
            self.assertEqual(row[-1], f"{source[-1]:.4f}")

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
