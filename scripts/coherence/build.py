"""Rebuild the aggregate figures and tables in a fresh directory."""

import argparse
import json
import platform
from importlib.metadata import version
from pathlib import Path

from workbook import NAME, reconcile


def build(output, tiff=False):
    if not __debug__:
        raise RuntimeError("Display checks require Python assertions")
    import figures
    import plates
    import tables

    output.mkdir(parents=True, exist_ok=False)
    stats = reconcile(destination=output / NAME)
    if reconcile(output / NAME) != stats:
        raise ValueError("Workbook round trip failed")
    figures.render(output, tiff)
    plates.render(output)
    tables.render(output)
    packages = (
        "numpy",
        "pandas",
        "matplotlib",
        "Pillow",
        "python-docx",
        "pypdf",
        "reportlab",
        "openpyxl",
    )
    record = {
        "analysis_version": "v10.01",
        "display_version": "V8",
        "python": platform.python_version(),
        "packages": {p: version(p) for p in packages},
        "workbook": stats,
        "figures": 14,
        "tiff_dpi": 600 if tiff else None,
    }
    (output / "build.json").write_text(
        json.dumps(record, indent=2) + "\n", encoding="utf-8"
    )
    return record


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--tiff", action="store_true", help="Add 600 dpi TIFFs")
    args = parser.parse_args()
    print(json.dumps(build(args.output, args.tiff), indent=2))
