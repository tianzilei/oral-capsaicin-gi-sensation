"""Reconcile every supporting data cell and rebuild the tables in their original layout."""

from math import isclose

from openpyxl import load_workbook
from openpyxl.utils import range_boundaries
from prepare import ROOT, sections

NAME = "Tables_S1-S14.xlsx"


def equivalent(actual, expected):
    if isinstance(expected, (int, float)):
        return isinstance(actual, (float, int)) and isclose(
            actual, expected, rel_tol=2e-14, abs_tol=1e-28
        )
    return actual == expected


def reconcile(source=ROOT / NAME, destination=None):
    """Validate the archived template before replacing all 82 data ranges from CSV."""
    book = load_workbook(source)
    pages = sections()
    if book.sheetnames != ["Contents", *[p["name"] for p in pages]]:
        raise ValueError("Unexpected sheet names or order")
    if any(sheet.sheet_state != "visible" for sheet in book):
        raise ValueError("Unexpected hidden worksheet")
    index = {}
    for key, address, title in book["Contents"].iter_rows(
        min_row=31, min_col=2, max_col=4, values_only=True
    ):
        if isinstance(key, str) and key.startswith("ST"):
            if key in index:
                raise ValueError(f"Duplicate contents entry {key}")
            index[key] = (address, title)
    totals = dict(tables=0, rows=0, cells=0)
    for page in pages:
        sheet = book[page["name"]]
        if [sheet[key].value for key in ("B1", "B2", "B3")] != [
            f"Table {sheet.title}. {page['title']}",
            page["links"],
            page["notes"],
        ]:
            raise ValueError(f"Heading mismatch in {sheet.title}")
        if set(sheet.tables) != {"Data_" + s["id"] for s in page["sections"]}:
            raise ValueError(f"Unexpected table names in {sheet.title}")
        for section in page["sections"]:
            table = sheet.tables["Data_" + section["id"]]
            left, top, right, bottom = range_boundaries(table.ref)
            row = section["row"]
            label = f"{section['id']}. {section['title']} ({section['role'].lower()})"
            reference = f"{sheet.title}!B{row}    (row {row})"
            if (
                left != 2
                or top != row + 2
                or sheet[f"B{row}"].value != label
                or sheet[f"B{row + 1}"].value != section["note"]
                or index.pop("ST" + section["id"][1:], None)
                != (reference, section["title"])
            ):
                raise ValueError(f"Section or index mismatch for {section['id']}")
            if (
                right - left + 1 != len(section["header"])
                or bottom - top != section["rows"]
            ):
                raise ValueError(f"Dimension mismatch in {table.name}")
            totals["tables"] += 1
            totals["rows"] += bottom - top
            for row, values in enumerate([section["header"], *section["body"]], top):
                for column, expected in enumerate(values, left):
                    cell = sheet.cell(row, column)
                    if not equivalent(cell.value, expected):
                        raise ValueError(
                            f"{sheet.title}!{cell.coordinate} has {cell.value!r}, expected {expected!r}"
                        )
                    if row > top:
                        totals["cells"] += 1
                        if destination is not None:
                            cell.value = expected
    if index:
        raise ValueError(f"Unmatched contents entries {sorted(index)}")
    if destination is not None:
        with destination.open("xb") as stream:
            book.save(stream)
    book.close()
    return totals
