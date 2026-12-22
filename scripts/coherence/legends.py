"""Read the same figure captions for both editable and PDF displays."""

import json

from prepare import ROOT

ROLE = {
    "C": "Core evidence",
    "S": "Sensitivity analysis",
    "E": "Exploratory analysis",
    "ES": "Exploratory and sensitivity analyses",
}


def table_list(items):
    if len(items) < 3:
        return " and ".join(items)
    return ", ".join(items[:-1]) + ", and " + items[-1]


def supplemental_text(figure):
    parts = [f"Related to {figure['related']}."]
    for item in figure["panels"]:
        parts.append(f"({item['panel']}) {ROLE[item['role']]}. {item['text']}")
    parts.append(f"See Tables {table_list(figure['tables'])}.")
    return " ".join(parts)


captions = json.loads((ROOT / "captions.json").read_text(encoding="utf-8"))
main = [(fig["title"], " ".join(fig["panels"])) for fig in captions["main"]]
supp = [(fig["title"], supplemental_text(fig)) for fig in captions["supplemental"]]
