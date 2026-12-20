"""Vector multipage review file. SI1 consists of the nine supporting figure pages."""

import io
from pathlib import Path

import matplotlib
from hr_equation import FIELD, render_pdf
from legends import main, supp
from pypdf import PdfReader, PdfWriter, Transformation
from reportlab.lib.colors import HexColor
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics as fm
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas

fonts = Path(matplotlib.get_data_path()) / "fonts" / "ttf"
for k, f in [("Normal", "DejaVuSans"), ("Strong", "DejaVuSans-Bold")]:
    fm.registerFont(TTFont(k, fonts / (f + ".ttf")))


def wrap(txt, face, size, width):
    lines = []
    row = ""
    for t in txt.split():
        q = (row + " " + t).strip()
        if fm.stringWidth(q, face, size) > width:
            lines.append(row)
            row = t
        else:
            row = q
    if row:
        lines.append(row)
    return lines


def page(j, si, folder):
    lab = "S" + str(j) if si else str(j)
    pg = PdfReader(folder / ("Figure_" + lab + ".pdf")).pages[0]
    title, text = (supp if si else main)[j - 1]
    ht = float(pg.mediabox.height)
    x = 15 * mm
    w = 180 * mm
    ttl = wrap(title, "Strong", 13.5, w)
    eq = None
    if FIELD in text:
        top, lower = text.split(FIELD)
        stream = io.BytesIO()
        render_pdf(stream)
        stream.seek(0)
        eq = PdfReader(stream).pages[0]
        assert float(eq.mediabox.width) < w
        lines = wrap(top, "Normal", 10, w) + [None] + wrap(lower, "Normal", 10, w)
    else:
        lines = wrap(text, "Normal", 10, w)
    h = 40 + len(ttl) * 17.2 + ht + 20 + len(lines) * 15 + 51
    if eq is not None:
        h += float(eq.mediabox.height) + 10 - 15
        if 297 * mm < h < 300 * mm:
            h = 297 * mm  # absorb the extra space in the bottom margin
    h = max(h, 176 * mm if si else 230 * mm)
    bf = io.BytesIO()
    c = canvas.Canvas(
        bf, pagesize=(210 * mm, h), invariant=True, initialFontName="Normal"
    )
    c.setFont("Strong", 9)
    c.setFillColor(HexColor("#08746C"))
    c.drawString(x, h - 30, "FIGURE " + lab)
    c.setFont("Normal", 8.4)
    c.setFillColor(HexColor("#405971"))
    c.drawRightString(
        x + w, h - 30, "Supporting Information 1" if si else "Main figures"
    )
    y = h - 51
    c.setFont("Strong", 13.5)
    c.setFillColor(HexColor("#143349"))
    for t in ttl:
        c.drawString(x, y, t)
        y -= 17.2
    bottom = y - ht
    c.setStrokeColor(HexColor("#B1C6CB"))
    c.setLineWidth(0.6)
    c.line(x, bottom - 1, x + w, bottom - 1)
    y = bottom - 20
    c.setFont("Normal", 10)
    for t in lines:
        if t is None:
            eqx = x + (w - float(eq.mediabox.width)) / 2
            eqy = y + 8 - float(eq.mediabox.height)
            y -= float(eq.mediabox.height) + 10
        else:
            c.drawString(x, y, t)
            y -= 15
    assert y > 13, (j, y)
    c.showPage()
    c.save()
    p = PdfReader(io.BytesIO(bf.getvalue())).pages[0]
    p.merge_transformed_page(pg, Transformation().translate(x, bottom))
    if eq is not None:
        p.merge_transformed_page(eq, Transformation().translate(eqx, eqy))
    return p


def add(writer, p, name):
    writer.add_page(p)
    writer.add_outline_item(name, len(writer.pages) - 1)


def save(w, name, heading):
    w.add_metadata(
        {
            "/Title": heading,
            "/Author": "",
            "/Subject": "Gastrointestinal ratings and optical signals after an oral capsaicin challenge",
        }
    )
    w.write(name)


def render(folder):
    for supporting, count, name, title in [
        (False, 5, "Main_figures.pdf", "Figures 1–5"),
        (
            True,
            9,
            "Supporting_Information_1_Figures.pdf",
            "Supporting Information 1. Figures S1–S9",
        ),
    ]:
        w = PdfWriter()
        for i in range(1, count + 1):
            add(
                w,
                page(i, supporting, folder),
                ("Figure S" if supporting else "Figure ") + str(i),
            )
        save(w, folder / name, title)
