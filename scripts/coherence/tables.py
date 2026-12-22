"""Reproduce the two editable tables and the figure legends using the frozen display tables."""

import csv
import json

from docx import Document
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH as A
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Mm, Pt, RGBColor
from hr_equation import FIELD, add_word_equation
from legends import main
from prepare import ROOT


def data(section):
    with (ROOT / "main_tables" / (section + ".csv")).open(
        encoding="utf-8", newline=""
    ) as f:
        return list(csv.reader(f))


nav = "18394C"
deep = "066E68"
sub = "354F60"


def xml(x, tag, **a):
    e = OxmlElement("w:" + tag)
    for k, v in a.items():
        e.set(qn("w:" + k), str(v))
    x.append(e)
    return e


def run(p, s, pt, b=False, co=nav):
    r = p.add_run(s)
    r.font.name = "Arial"
    r.font.size = Pt(pt)
    r.bold = b
    r.font.color.rgb = RGBColor.from_string(co)
    return r


def para(s, pt=10.4, b=False, c=nav, after=5, before=0, lh=1.18, keep=False):
    p = d.add_paragraph()
    fmt = p.paragraph_format
    fmt.line_spacing = lh
    fmt.space_before = Pt(before)
    fmt.space_after = Pt(after)
    fmt.keep_with_next = keep
    fmt.widow_control = True
    run(p, s, pt, b, c)
    return p


def new(title):
    global d
    d = Document()
    d.core_properties.author = ""
    d.core_properties.last_modified_by = ""
    d.core_properties.title = title
    d.core_properties.comments = ""
    sec = d.sections[0]
    sec.page_height = Mm(297)
    sec.page_width = Mm(210)
    sec.left_margin = sec.right_margin = Mm(15)
    sec.top_margin = Mm(17)
    sec.bottom_margin = Mm(16)
    style = d.styles["Normal"]
    style.font.name = "Arial"
    style.font.size = Pt(10.3)


def head(i, t):
    para("TABLE " + str(i), 11, True, deep, 3, keep=True)
    para(t, 15, True, nav, 10, lh=1.13, keep=True)


def section(s):
    para(s, 10.8, True, deep, 5, 8, 1.15, True)


def tbl(headers, rows, widths, left=(0,), font=9.6, pad=54, emph=()):
    assert sum(widths) == 180
    t = d.add_table(rows=1 + len(rows), cols=len(widths))
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False
    pr = t._tbl.tblPr
    margins = xml(pr, "tblCellMar")
    for side in ["top", "bottom", "left", "right"]:
        xml(margins, side, w=pad if side in ["top", "bottom"] else 76, type="dxa")
    edges = xml(pr, "tblBorders")
    for side in ["top", "left", "right", "insideV"]:
        xml(edges, side, val="nil")
    for side in ["insideH", "bottom"]:
        xml(
            edges,
            side,
            val="single",
            sz="4" if side == "insideH" else "7",
            color="D6E0E4" if side == "insideH" else "8BA5B2",
        )
    for j, w in enumerate(widths):
        t.columns[j].width = Mm(w)
    for i, row in enumerate([headers, *rows]):
        assert len(row) == len(headers)
        tr = t.rows[i]._tr.get_or_add_trPr()
        xml(tr, "cantSplit")
        if i == 0:
            xml(tr, "tblHeader")
        for j, (s, w) in enumerate(zip(row, widths)):
            c = t.cell(i, j)
            c.width = Mm(w)
            c.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
            xml(
                c._tc.get_or_add_tcPr(),
                "shd",
                fill=nav
                if i == 0
                else (
                    "EAF5F2" if i in emph else ("F2F6F8" if i % 2 == 0 else "FFFFFF")
                ),
            )
            p = c.paragraphs[0]
            p.alignment = A.LEFT if j in left else A.RIGHT
            q = p.paragraph_format
            q.space_before = Pt(0)
            q.space_after = Pt(0)
            q.line_spacing = 1.10
            q.keep_with_next = i == 0
            run(
                p,
                str(s),
                font if i else font - 0.3,
                i == 0 or (i in emph and j in left),
                "FFFFFF" if i == 0 else nav,
            )


def note(s, sm=False):
    para(s, 9.25 if sm else 10, False, sub, 3, 4, 1.13 if sm else 1.18)


# Panel column widths in millimetres and left-aligned text columns.
LAYOUT = {
    "T1A": ([51, 31, 32, 33, 33], (0,)),
    "T1B": ([40, 13, 28, 30, 31, 38], (0,)),
    "T1C": ([49, 29, 22, 60, 20], (0,)),
    "T2A": ([12, 33, 19, 42, 27, 24, 23], (1,)),
    "T2B": ([16, 97, 67], (1,)),
    "T2C": ([45, 45, 30, 27, 33], (0,)),
}


def render(pub):
    tables = json.loads((ROOT / "main_tables/notes.json").read_text(encoding="utf-8"))
    for num, table in enumerate(tables, 1):
        new(table["title"])
        head(num, table["title"])
        for panel in table["sections"]:
            section(panel["heading"])
            widths, left = LAYOUT[panel["id"]]
            headers, *rows = data(panel["id"])
            tbl(headers, rows, widths, left=left, font=9.2, pad=39)
            note(panel["note"], True)
        note(table["footnote"], True)
        d.save(pub / f"Table_{num}.docx")
    legends(main, "Figure legends", pub / "Figure_legends.docx", True)


info = [
    (
        "Document S1 (PDF)",
        "Figures S1–S9 with legends and panel-level analysis labels.",
    ),
    (
        "Tables S1–S14 (XLSX)",
        "Aggregate results with a section index and cell addresses.",
    ),
]


def legends(data, title, file, mainlist):
    new(title)
    para(title, 15, True, nav, 10, keep=True)
    for j, (lab, s) in enumerate(data, 1):
        if j == 4:
            d.add_page_break()
        para(
            "Figure " + ("" if mainlist else "S") + str(j) + ". " + lab + ".",
            11.5,
            True,
            deep,
            4,
            7,
            1.18,
            True,
        )
        if FIELD in s:
            top, lower = s.split(FIELD)
            para(
                top.strip(), 10.5, False, nav, 0, 0, 1.15, True
            ).paragraph_format.keep_together = True
            add_word_equation(d)
            para(
                lower.strip(), 10.5, False, nav, 7, 0, 1.15
            ).paragraph_format.keep_together = True
        else:
            para(s, 10.5, False, nav, 7, 0, 1.15).paragraph_format.keep_together = True
    if mainlist:
        para("Supporting information", 13, True, nav, 6, 9, keep=True)
        for label, s in info:
            p = para(label + ". ", 10.7, True, deep, 5, 3, 1.22)
            run(p, s, 10.7)
    d.save(file)
