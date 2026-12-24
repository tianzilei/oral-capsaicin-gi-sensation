"""Vector displays of aggregate estimates. Run with INPUT_CSV and a new OUTPUT folder."""

from pathlib import Path
import sys, csv, re
from reportlab.pdfgen.canvas import Canvas
from reportlab.pdfbase import pdfmetrics as fm
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.colors import HexColor

ROOT = Path(sys.argv[1])
OUT = Path(sys.argv[2])
OUT.mkdir(exist_ok=False, parents=True)
for key, file, alt in [
    ("R", "Arial", "DejaVuSans"),
    ("B", "Arial Bold", "DejaVuSans-Bold"),
]:
    opts = [
        Path("/System/Library/Fonts/Supplemental", file + ".ttf"),
        Path("/usr/share/fonts/truetype/dejavu", alt + ".ttf"),
    ]
    fm.registerFont(TTFont(key, str(next(p for p in opts if p.is_file()))))


def rows(q, **kw):
    with (ROOT / (q + ".csv")).open(encoding="utf-8-sig") as f:
        return [r for r in csv.DictReader(f) if all(r[k] == v for k, v in kw.items())]


def one(q, **kw):
    (r,) = rows(q, **kw)
    return r


def arr(rr, key):
    return [float(d[key]) for d in rr]


blue = "#22578B"
teal = "#00766F"
red = "#B65024"
ink = "#172F46"
gray = "#536675"
grid = "#D2DDE1"
pale = "#ECF3F4"
violet = "#65518B"
W = 510


def new(k, ht):
    global c, H
    H = ht
    c = Canvas(str(OUT / (k + ".pdf")), pagesize=(W, H), invariant=True)
    c.setTitle(k.replace("_", " "))
    c.setAuthor("")


def end():
    c.showPage()
    c.save()


def t(x, y, s, size=9, col=ink, b=False, align="l", width=None):
    s = str(s)
    font = "B" if b else "R"
    if width:
        size = min(size, width * size / max(1, fm.stringWidth(s, font, size)))
    w = fm.stringWidth(s, font, size)
    x = x - ({"r": 1, "c": 0.5, "l": 0}[align] * w)
    assert -1 < x and x + w < W + 1 and 0 < y < H - 1 and size >= 6.75, (
        s,
        x,
        w,
        y,
        size,
    )
    c.setFont(font, size)
    c.setFillColor(HexColor(col))
    c.drawString(x, H - y, s)


def ln(x, y, X, Y, col=grid, w=0.6):
    c.setLineWidth(w)
    c.setStrokeColor(HexColor(col))
    c.line(x, H - y, X, H - Y)


def box(x, y, w, h, col):
    c.setFillColor(HexColor(col))
    c.rect(x, H - y - h, w, h, fill=1, stroke=0)


def dot(x, y, col, r=3):
    c.setFillColor(HexColor(col))
    c.circle(x, H - y, r, stroke=0, fill=1)


def panel(y, lab, title, x=8):
    t(x, y, lab, 13, ink, True)
    t(x + 19, y, title, 10.5, ink, True)


def fmt(v, p=3):
    return f"{v:.{p}f}".replace("-", "−")


def ax(a):
    return ("%g" % round(a, 6)).replace("-", "−")


def ci(d, key="estimate", lo="low", hi="high"):
    return tuple(float(d[k]) for k in (key, lo, hi))


def forest(y, items, limits, ticks, heading, step=22, start=170, stop=360, dig=3):
    l, h = limits
    xx = lambda v: start + (v - l) / (h - l) * (stop - start)
    top = y + 8
    bottom = top + len(items) * step
    t(11, y, heading, 8.5, gray, True)
    t(500, y, "Estimate [95% CI]", 8.5, gray, True, "r")
    for j, v in enumerate(ticks):
        x = xx(v)
        ln(x, top, x, bottom, gray if v == 0 else grid, 0.8 if v == 0 else 0.45)
        t(x, bottom + 12, ax(v), 8, gray, False, "c")
    for i, (name, (p, a, b), color) in enumerate(items):
        assert l <= a <= p <= b <= h, (name, l, a, p, b, h)
        z = top + step * (i + 0.5)
        t(11, z + 3, name, 9, ink, False, "l", start - 19)
        ln(xx(a), z, xx(b), z, color, 1.45)
        for x in (xx(a), xx(b)):
            ln(x, z - 3, x, z + 3, color, 0.95)
        dot(xx(p), z, color, 3.25)
        t(
            500,
            z + 3,
            f"{fmt(p, dig)}  [{fmt(a, dig)}, {fmt(b, dig)}]",
            8.8,
            ink,
            False,
            "r",
            490 - stop,
        )
    return bottom + 12


def chart(x, y, w, h, vals, ticks, labels, col, kind="line", size=8):
    l = ticks[0]
    u = ticks[-1]
    assert min(vals) >= l and max(vals) <= u, (min(vals), max(vals), ticks)
    Y = lambda v: y + h - h * (v - l) / (u - l)
    for a in ticks:
        ln(x, Y(a), x + w, Y(a), gray if a == 0 else grid, 0.65 if a == 0 else 0.45)
        t(x - 6, Y(a) + 2.8, ax(a), 8, gray, False, "r")
    dx = w / len(vals)
    last = None
    for i, v in enumerate(vals):
        X = x + (i + 0.5) * dx
        z = Y(v)
        color = col if isinstance(col, str) else col[i]
        if kind == "line":
            if last:
                ln(*last, X, z, color, 1.55)
            dot(X, z, color, 2.45)
            last = (X, z)
        else:
            box(X - 0.34 * dx, min(Y(0), z), 0.68 * dx, abs(z - Y(0)), color)
        t(X, y + h + 12, labels[i], size, gray, False, "c")


def nums(n):
    return list(range(1, n + 1))


def flowbox(x, y, w, caption, num, alt=False):
    color = blue if alt else teal
    box(x, y, w, 28, "#EFF4F9" if alt else "#E9F4F2")
    box(x, y, 2.7, 28, color)
    t(x + 10, y + 17, caption, 9, ink, True, "l", w - 56)
    t(x + w - 8, y + 18, num, 12, color, True, "r")


def down(x, y, z):
    ln(x, y, x, z, gray, 0.9)
    ln(x - 3, z - 4, x, z, gray, 0.9)
    ln(x + 3, z - 4, x, z, gray, 0.9)


def figure1():
    new("Figure_1", 457)
    panel(19, "A", "Baseline records and analysis samples")
    for y, title, n in [
        (32, "Baseline records", 215),
        (73, "Independent baselines", 193),
        (114, "Ten complete ratings", 185),
    ]:
        flowbox(12, y, 222, title, n)
        if y != 114:
            down(123, y + 28, y + 41)
    t(255, 49, "22 redundant records removed", 9)
    t(255, 90, "8 incomplete rating series", 9)
    t(255, 124, "159 with paired heart rate and ratings", 9, teal, True)
    t(255, 136, "129 native recordings + 30 additional exports", 8.5, gray)
    ln(123, 142, 123, 155, gray)
    ln(123, 155, 383, 155, gray)
    down(123, 155, 167)
    down(383, 155, 167)
    flowbox(12, 167, 222, "Common channels", 164)
    flowbox(273, 167, 225, "Equal regional weights", 137, True)
    t(12, 210, "6 unavailable exports, 10 short recordings,", 8.5)
    t(12, 222, "3 with <21 channels and 2 signal resets", 8.5)
    t(273, 210, "Coverage required in all 11 regions", 8.5)
    t(273, 222, "136 also met the common-channel rule", 8.5)
    flowbox(12, 235, 222, "Paired with heart rate", 153)
    flowbox(273, 235, 225, "Paired with heart rate", 127, True)
    ln(10, 279, 500, 279)
    panel(301, "B", "Mean rating (points)")
    panel(301, "C", "Mean HbO change (×10³)", 261)
    for x, m, mul, ticks, col in [
        (36, "Rating", 1, [2.5, 3, 3.5, 4, 4.5], teal),
        (287, "HbO", 1000, [-6, -3, 0, 3, 6], blue),
    ]:
        chart(
            x,
            320,
            207,
            95,
            [v * mul for v in arr(rows("S2B1", measure=m), "original_mean")],
            ticks,
            nums(10),
            col,
        )
        t(x + 103, 446, "Minute", 9, ink, False, "c")
    end()


def gn(tag, hb, key):
    return ci(one(tag, Hb=hb, metric=key), "value")


def figure2():
    new("Figure_2", 407)
    panel(20, "A", "Association with ratings within each temporal component")
    items = [
        (name, gn(tag, hb, k), co)
        for tag, hb, cap, co in [
            ("S5D2", "HbO", "HbO, channels", teal),
            ("S5E", "HbO", "HbO, regions", blue),
            ("S5D2", "HbR", "HbR, channels", gray),
        ]
        for name, k in [(cap + "  ·  trend", "r_L"), (cap + "  ·  residual", "r_R")]
    ]
    forest(43, items, (-0.2, 0.5), [-0.2, 0, 0.2, 0.4], "Correlation", 20, 155, 367)
    panel(215, "B", "Trend minus residual correlation")
    items = [
        (row["rule"] + "  (n = " + row["n"] + ")", ci(row), co)
        for row, co in zip(rows("S7D", signal="HbO")[:4], [teal, blue, teal, blue])
    ]
    items.append(("HbR, channels  (n = 164)", gn("S5D2", "HbR", "r_L_minus_r_R"), gray))
    forest(
        239, items, (-0.2, 0.5), [-0.2, 0, 0.2, 0.4], "Paired difference", 23, 155, 367
    )
    t(
        11,
        398,
        "Matched estimates use the 136 people who met both optical rules.",
        8.8,
        gray,
    )
    end()


def hr(k, m="Reduction", s="B", rule="Primary"):
    return ci(
        one(
            "S12D" if rule == "Primary" else "S12E",
            component=k,
            sample=s,
            statistic=m,
            rule=rule,
        )
    )


def figure3():
    new("Figure_3", 413)
    panel(20, "A", "Component correlations before and after heart rate adjustment")
    forest(
        42,
        [
            (k + "  ·  " + m.lower(), hr(k, m), teal if m == "Before" else red)
            for k in ["Trend", "Residual"]
            for m in ["Before", "After"]
        ],
        (-0.1, 0.4),
        [-0.1, 0, 0.1, 0.2, 0.3, 0.4],
        "Correlation, n = 153",
        20,
        154,
        365,
    )
    panel(169, "B", "Reduction after separate adjustment of each component")
    forest(
        190,
        [
            (l, hr(k), co)
            for l, k, co in [
                ("Linear trend", "Trend", teal),
                ("Residual deviations", "Residual", blue),
                ("Trend minus residual", "Difference", gray),
            ]
        ],
        (-0.06, 0.16),
        [-0.05, 0, 0.05, 0.1, 0.15],
        "Before minus after",
        20,
        154,
        365,
    )
    panel(300, "C", "Contributions to the reduction in full-series correlation")
    forest(
        320,
        [
            (k, hr(k), co)
            for k, co in [
                ("Trend term", teal),
                ("Residual term", blue),
                ("Full series", ink),
            ]
        ],
        (-0.02, 0.1),
        [-0.02, 0, 0.02, 0.04, 0.06, 0.08, 0.1],
        "Common denominator",
        19,
        154,
        365,
        4,
    )
    end()


def figure4():
    new("Figure_4", 416)
    for j, m in enumerate(["HbO", "HbR"]):
        x = 9 + j * 254
        panel(21, "AB"[j], m + " and rating correlations", x)
        w = one("S2C1", measure=m)
        t(
            x + 20,
            41,
            "Group r = "
            + fmt(float(w["group_r"]))
            + "     Median individual r = "
            + fmt(float(w["median"])),
            8.25,
            gray,
        )
        vv = arr(rows("S2C2", measure=m), "count")
        chart(
            x + 25,
            60,
            208,
            100,
            vv,
            [0, 10, 20, 30, 40],
            [""] * 10,
            [red] * 5 + [teal] * 5,
            "bar",
        )
        for i in range(5):
            t(x + 25 + i * 52, 174, ax(-1 + i * 0.5), 8, gray, False, "c")
    t(
        255,
        194,
        "Participants per bin of within-person r  (159 defined correlations per signal)",
        9,
        gray,
        False,
        "c",
    )
    panel(226, "C", "Own minus peer agreement by signal and transformation")
    items = []
    for sig in ["HbO", "HbR", "HR"]:
        for mode in ["center", "detrend"]:
            d = one(
                "S5A",
                sample="imaging" if sig != "HR" else "HR_peers",
                feature=sig,
                mode=mode,
            )
            items.append(
                (
                    sig
                    + "  ·  "
                    + ("centered" if mode == "center" else "detrended")
                    + "  ("
                    + d["n"]
                    + ")",
                    ci(d, "delta"),
                    teal if mode == "center" else blue,
                )
            )
    forest(
        249,
        items,
        (-0.15, 0.25),
        [-0.1, 0, 0.1, 0.2],
        "Product difference D (n)",
        20,
        157,
        362,
    )
    end()


def triplet(s):
    a = re.findall(r"-?[\d.]+", s)
    assert len(a) == 3
    return tuple(map(float, a))


def figure5():
    new("Figure_5", 404)
    panel(20, "A", "Held-out rating error relative to the time-only model")
    items = [
        (r["T → O target and input"], triplet(r["MSE reduction, % [95% CI]"]), co)
        for r, co in zip(rows("T2C"), [teal, blue])
    ]
    forest(
        45, items, (-3, 8), [-2, 0, 2, 4, 6, 8], "MSE reduction (%)", 24, 149, 367, 2
    )
    panel(136, "B", "HbO gain in each held-out month")
    vals = arr(rows("S13D1", sample_n="164", mode="center", model="HbO"), "gain")
    chart(
        45,
        160,
        452,
        102,
        vals,
        [-12, -8, -4, 0, 4, 8],
        nums(8),
        [teal if v >= 0 else red for v in vals],
        "bar",
    )
    t(270, 290, "Acquisition month index", 9, ink, False, "c")
    t(13, 152, "%", 8.5, gray)
    panel(319, "C", "HbO gain with and without heart rate in the same 153 participants")
    items = [
        (k, triplet(list(r.values())[2]), co)
        for k, r, co in zip(
            ["Without heart rate", "With heart rate"], rows("T2B")[:2], [teal, red]
        )
    ]
    forest(
        338,
        items,
        (-3, 8),
        [-2, 0, 2, 4, 6, 8],
        "Gain (% of time-only MSE)",
        20,
        149,
        367,
        2,
    )
    end()


if __name__ == "__main__":
    for fn in [figure1, figure2, figure3, figure4, figure5]:
        fn()
