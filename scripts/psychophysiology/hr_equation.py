"""One correlation identity for both native Word math and vector PDF."""

FIELD = "[[HR_PARTIAL_R]]"
# The five right-hand-side terms are the same paired residual correlations.
PARTIAL = "XY·H"
NUM = ("XY", "XH", "YH")
DEN = ("XH", "YH")


def as_mathtext():
    xy, xh, yh = NUM
    den = "".join(r"(1-r_{" + q + r"}^{2})" for q in DEN)
    return (
        "$r_{"
        + PARTIAL.replace("·", r"\,\cdot\,")
        + r"} = \dfrac{r_{"
        + xy
        + "}-r_{"
        + xh
        + r"}\times r_{"
        + yh
        + r"}}{\sqrt{"
        + den
        + r"}}\,.$"
    )


def render_pdf(target):
    import matplotlib as mpl

    mpl.use("Agg")
    from matplotlib.backends.backend_agg import FigureCanvasAgg
    from matplotlib.figure import Figure

    mpl.rcParams.update(
        {
            "pdf.fonttype": 42,
            "mathtext.fontset": "dejavuserif",
            "font.family": "DejaVu Serif",
        }
    )
    f = Figure(figsize=(340 / 72, 52 / 72), dpi=144)
    canvas = FigureCanvasAgg(f)
    r = f.text(
        0.50,
        0.50,
        as_mathtext(),
        ha="center",
        va="center",
        fontsize=12.7,
        color="#143349",
    )
    canvas.draw()
    b = r.get_window_extent(canvas.get_renderer())
    assert b.x0 > 4 and b.y0 > 4 and b.x1 < 676 and b.y1 < 100, b.bounds
    f.savefig(target, format="pdf", metadata={"CreationDate": None, "ModDate": None})


def el(parent, name, **attrs):
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn

    x = OxmlElement("m:" + name)
    for k, v in attrs.items():
        x.set(qn("m:" + k), str(v))
    parent.append(x)
    return x


def symbol(parent, txt, normal=False):
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn

    rr = el(parent, "r")
    if normal:
        el(el(rr, "rPr"), "sty", val="p")
    w = OxmlElement("w:rPr")
    for k, v in [("rFonts", "Cambria Math"), ("color", "143349"), ("sz", "26")]:
        obj = OxmlElement("w:" + k)
        if k == "rFonts":
            for a in ("ascii", "hAnsi"):
                obj.set(qn("w:" + a), v)
        else:
            obj.set(qn("w:val"), v)
        w.append(obj)
    rr.append(w)
    el(rr, "t").text = txt


def corr(parent, idx, squared=False):
    n = el(parent, "sSubSup" if squared else "sSub")
    symbol(el(n, "e"), "r")
    sym = el(n, "sub")
    if "·" in idx:
        left, right = idx.split("·")
        symbol(sym, left)
        symbol(sym, "·", True)
        symbol(sym, right)
    else:
        symbol(sym, idx)
    if squared:
        symbol(el(n, "sup"), "2", True)


def add_word_equation(doc):
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.shared import Pt

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    fmt = p.paragraph_format
    fmt.space_before = Pt(5)
    fmt.space_after = Pt(6)
    fmt.line_spacing = 1.13
    fmt.keep_together = True
    fmt.keep_with_next = True
    para = el(p._p, "oMathPara")
    el(el(para, "oMathParaPr"), "jc", val="center")
    expr = el(para, "oMath")
    corr(expr, PARTIAL)
    symbol(expr, "=", True)
    frac = el(expr, "f")
    el(el(frac, "fPr"), "type", val="bar")
    n = el(frac, "num")
    for i, index in enumerate(NUM):
        if i:
            symbol(n, "−" if i == 1 else "×", True)
        corr(n, index)
    rad = el(el(frac, "den"), "rad")
    el(el(rad, "radPr"), "degHide", val="1")
    el(rad, "deg")
    e = el(rad, "e")
    for idx in DEN:
        bracket = el(e, "d")
        pr = el(bracket, "dPr")
        el(pr, "begChr", val="(")
        el(pr, "endChr", val=")")
        term = el(bracket, "e")
        symbol(term, "1−", True)
        corr(term, idx, True)
    symbol(expr, ".", True)
    return p
