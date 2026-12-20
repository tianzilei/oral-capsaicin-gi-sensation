"""Reconcile every supporting data cell and rebuild the tables in their original layout."""

from math import isclose

from openpyxl import load_workbook
from openpyxl.utils import range_boundaries
from prepare import ROOT, sections

NAME = "Supporting_Information_2_Tables.xlsx"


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
    totals = dict(tables=0, rows=0, cells=0)
    for page in pages:
        sheet = book[page["name"]]
        if set(sheet.tables) != {"Data_" + s["id"] for s in page["sections"]}:
            raise ValueError(f"Unexpected table names in {sheet.title}")
        for section in page["sections"]:
            table = sheet.tables["Data_" + section["id"]]
            left, top, right, bottom = range_boundaries(table.ref)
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
    if destination is not None:
        with destination.open("xb") as stream:
            book.save(stream)
    book.close()
    return totals
