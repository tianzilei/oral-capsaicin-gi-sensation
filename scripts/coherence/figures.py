"""Rebuild 14 quantitative graphics from the frozen, aggregate-only source tables."""

from pathlib import Path

import matplotlib as mpl
import numpy as np
import pandas as pd

mpl.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import to_rgb
from matplotlib.lines import Line2D
from prepare import ROOT, sections

root = ROOT


def blend(c, t):
    return tuple(1 - t * (1 - x) for x in to_rgb(c))


def read(s):
    p = list((root / "aggregates").glob(s + "*.csv"))
    assert len(p) == 1, s
    return pd.read_csv(p[0])


ink = "#152F46"
red = "#007264"
blue = "#AA4527"
teal = "#75438C"
mut = "#465E70"
grey = "#D8E2E7"
gold = "#885610"
hb = ["HbO", "HbR"]
hc = [red, blue]
rms = ["original", "unit_rms", "unit_minus_original"]
mpl.rcParams.update(
    {
        "font.family": "DejaVu Sans",
        "font.size": 8.3,
        "axes.labelsize": 8.2,
        "axes.labelcolor": mut,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.spines.left": False,
        "axes.edgecolor": "#A5BAC3",
        "axes.linewidth": 0.65,
        "xtick.labelsize": 7.8,
        "ytick.labelsize": 7.7,
        "xtick.color": mut,
        "ytick.color": ink,
        "ytick.major.size": 0,
        "xtick.major.size": 2.4,
        "text.color": ink,
        "axes.axisbelow": True,
        "legend.frameon": False,
        "legend.fontsize": 7.8,
        "svg.fonttype": "none",
        "svg.hashsalt": "psy10",
        "pdf.fonttype": 42,
    }
)


def fig(h=4.12):
    return plt.figure(figsize=(180 / 25.4, h))


def ax(f, x, y, w, h, title, grid="x", pad=0.10):
    a = f.add_axes((x, y, w, h))
    if grid:
        a.grid(axis=grid, color=grey, lw=0.62)
    if title:
        f.text(
            x,
            y + h + pad / f.get_figheight(),
            title,
            ha="left",
            va="bottom",
            weight="bold",
            size=9.15,
        )
    return a


def zero(a, line="x"):
    (a.axvline if line == "x" else a.axhline)(0, ls=(0, (3, 2)), lw=0.85, color=mut)


def dot(a, y, v, l, r, c=ink, m="o", sz=5):
    a.plot([l, r], [y, y], lw=1.42, c=c, solid_capstyle="round")
    a.plot(v, y, m, ms=sz, mec="white", mew=0.6, mfc=c, zorder=3)


def labels(a, l):
    a.set(yticks=range(len(l)), yticklabels=l, ylim=(len(l) - 0.45, -0.55))


def key(f, x, y, names, cs, ms, open0=False):
    f.legend(
        handles=[
            Line2D(
                [0],
                [0],
                linestyle="none",
                marker=m,
                ms=5,
                mec=c,
                mfc="white" if open0 and j == 0 else c,
                label=lab,
            )
            for j, (lab, c, m) in enumerate(zip(names, cs, ms))
        ],
        loc="center",
        bbox_to_anchor=(x, y),
        handlelength=0.8,
        handletextpad=0.38,
        ncol=len(names),
        columnspacing=1.2,
        borderaxespad=0,
    )


def save(f, i, output, tiff):
    name = "Figure_" + str(i[1:] if i[0] == "F" else i)
    f.canvas.draw()
    for t in f.findobj(mpl.text.Text):
        if t.get_fontsize() < 8:
            t.set_fontsize(8)
    f.canvas.draw()
    ren = f.canvas.get_renderer()
    for obj in f.findobj(mpl.text.Text):
        if not obj.get_visible() or not obj.get_text().strip():
            continue
        bb = obj.get_window_extent(ren)
        if (
            bb.x0 < -0.1
            or bb.y0 < -0.1
            or bb.x1 > f.bbox.width + 0.1
            or bb.y1 > f.bbox.height + 0.1
        ):
            print("edge", i, obj.get_text(), bb.bounds)
    for a in f.axes:
        for line in a.lines:
            if line.get_transform() != a.transData:
                continue
            x, y = line.get_data()
            for xy, lim in [(x, a.get_xlim()), (y, a.get_ylim())]:
                if min(xy) < min(lim) - 1e-6 or max(xy) > max(lim) + 1e-6:
                    print("outside", name, xy, lim)
    f.savefig(output / (name + ".svg"), metadata={"Date": None})
    f.savefig(
        output / (name + ".pdf"),
        metadata={"Creator": "Matplotlib", "CreationDate": None, "ModDate": None},
    )
    if tiff:
        import io

        from PIL import Image

        mem = io.BytesIO()
        f.savefig(mem, dpi=600, format="png", facecolor="white")
        im = Image.open(mem).convert("RGB")
        im.save(output / (name + ".tif"), compression="tiff_lzw", dpi=(600, 600))
    plt.close(f)


def caption(f, x, y, s, c=ink, size=9.15, bold=True, ha="left"):
    return f.text(
        x,
        y,
        s,
        color=c,
        size=size,
        weight="bold" if bold else "normal",
        ha=ha,
        va="center",
    )


def rule(f, x, y, w):
    f.add_artist(
        Line2D([x, x + w], [y, y], transform=f.transFigure, lw=0.72, color="#BFD1D7")
    )


def groupcode():
    d = read("TableS07a").query(
        'n==135 and mode=="center" and adjust_hr==False and method=="marginal" and feature=="HbO"'
    )
    assert len(d) == 11 and d.region.nunique() == 11
    return {v: f"G{j + 1:02d}" for j, v in enumerate(d.region)}


def ci(z, dec=3, suffix=""):
    return (f"{z.point:.{dec}f} [{z.low:.{dec}f}, {z.high:.{dec}f}]" + suffix).replace(
        "-", "−"
    )


def f1(output, tiff):
    f = fig(4.49)
    d = read("group_minutes")
    hist = read("Fig1_histogram")
    s = read("Fig1_concordance")
    caption(f, 0.04, 0.956, "A   Participant-centered trajectories")
    caption(f, 0.97, 0.956, "n = 135     |     Mean and IQR", mut, 7.8, False, "right")
    for j, (lab, v, col) in enumerate(
        zip(["Rating"] + hb, [1, 1000, 1000], [ink] + hc)
    ):
        x = 0.083 + 0.315 * j
        a = ax(f, x, 0.624, 0.255, 0.204, "", "y")
        z = d[d.measure == lab]
        assert len(z) == 10 and z.n.eq(135).all()
        a.fill_between(
            z.minute,
            z.centered_p25 * v,
            z.centered_p75 * v,
            lw=0,
            color=blend(col, 0.18),
        )
        zero(a, "y")
        a.plot(z.minute, z.centered_mean * v, "o-", ms=3.1, lw=1.35, c=col)
        a.set(xticks=[1, 3, 5, 7, 10], xlim=(0.8, 10.2), xlabel="Nominal minute")
        if j:
            a.set(ylim=(-14, 14), yticks=[-10, 0, 10])
        caption(
            f,
            x,
            0.865,
            [
                "GI discomfort (points)",
                "HbO (relative units × 10³)",
                "HbR (relative units × 10³)",
            ][j],
            col,
            7.9,
        )
    rule(f, 0.04, 0.491, 0.93)
    caption(f, 0.04, 0.448, "B   Correlations with ratings")
    caption(
        f,
        0.97,
        0.448,
        "Group curves (n = 135)     /     Individual correlations (n = 132)",
        mut,
        7.7,
        False,
        "right",
    )
    for j, m in enumerate(hb):
        x = 0.087 + j * 0.48
        a = ax(f, x, 0.135, 0.405, 0.21, "", "y")
        z = hist[hist.measure == m]
        p = s[s.measure == m].iloc[0]
        assert z["count"].sum() == 132
        a.bar((z.low + z.high) / 2, z["count"], width=0.18, color=blend(hc[j], 0.94))
        zero(a)
        a.set(
            xticks=[-1, -0.5, 0, 0.5, 1],
            xlim=(-1.035, 1.035),
            ylim=(0, 35),
            yticks=[0, 10, 20, 30],
            xlabel="Within-person Pearson r",
        )
        assert z["count"].max() <= 35
        if not j:
            a.set_ylabel("Participants")
        caption(f, x, 0.384, m, hc[j], 8.3)
        caption(
            f,
            x + 0.053,
            0.384,
            f"Group r = {p.group_r:.3f}    |    Median r = {p['median']:.3f}".replace(
                "-", "−"
            ),
            mut,
            7.7,
            False,
        )
        a.text(
            0.5,
            0.955,
            ["43 negative", "61 positive"][j],
            ha="center",
            va="top",
            transform=a.transAxes,
            size=7.6,
            bbox=dict(facecolor="white", edgecolor="none", pad=0.6),
        )
    save(f, "F1", output, tiff)


from matplotlib.patches import Rectangle

vio = "#75438C"
U = sections()
Q = {s["id"]: s["body"] for t in U for s in t["sections"]}


def number(x, n=3):
    return f"{x:.{n}f}".replace("-", "−")


def span(r, n=3):
    return number(r[0], n) + "  [" + number(r[1], n) + ", " + number(r[2], n) + "]"


def label(f, x, y, s, c=ink, sz=8.1, bold=False, align="left"):
    return caption(f, x, 1 - y / f.get_figheight(), s, c, sz, bold, align)


def barline(f, y):
    rule(f, 0.03, 1 - y / f.get_figheight(), 0.94)


def head(f, y, l, r=""):
    label(f, 0.031, y, l, ink, 9.55, True)
    if r:
        label(f, 0.969, y, r, mut, 8.0, False, "right")


def forest(
    f,
    top,
    rows,
    lim,
    ticks,
    step=0.275,
    n=3,
    left=0.261,
    right=0.596,
    vx=0.623,
    lab="Estimate  [95% interval]",
    end="",
    accent=(),
    font=8.05,
):
    # Row = label, [estimate, low, high], colour, marker, optional suffix
    H = f.get_figheight()
    label(f, vx, top, lab, mut, 7.9, True)
    if end:
        label(f, 0.964, top, end, mut, 7.9, True, "right")
    h = step * len(rows)
    a = ax(f, left, 1 - (top + 0.111 + h) / H, right - left, h / H, "")
    a.set(xlim=lim, xticks=ticks, yticks=[], ylim=(len(rows) - 0.5, -0.5))
    zero(a)
    for j, (title, values, c, m, *tail) in enumerate(rows):
        y = top + 0.111 + (j + 0.5) * step
        assert lim[0] <= values[1] <= values[0] <= values[2] <= lim[1], (
            title,
            values,
            lim,
        )
        if j in accent:
            f.add_artist(
                Rectangle(
                    (0.023, 1 - (y + step * 0.46) / H),
                    0.954,
                    step * 0.92 / H,
                    transform=f.transFigure,
                    fc=blend(c, 0.067),
                    ec="none",
                    zorder=-2,
                )
            )
        label(f, 0.039, y, title, c, 8.25, True)
        dot(a, j, *values, c, m, 5.55)
        label(f, vx, y, span(values, n), ink, font, j in accent)
        if tail:
            label(f, 0.964, y, tail[0], mut, 7.95, False, "right")
    a.patch.set_alpha(0)
    return a


def f2(output, tiff):
    f = fig(4.63)
    d = Q["S5A"]
    head(
        f,
        0.205,
        "A   Centered trajectories within acquisition month",
        "135 participants, 8 months",
    )
    for x, t in zip(
        [0.045, 0.363, 0.586, 0.81],
        ["Signal", "Own product", "Others’ mean", "Difference D"],
    ):
        label(f, x, 0.561, t, mut, 8.1, True)
    for j, r in enumerate(d[:2]):
        y = 0.867 + j * 0.31
        label(f, 0.045, y, r[1], hc[j], 8.9, True)
        for k, x in enumerate([0.363, 0.586, 0.81]):
            label(f, x, y, number(r[4 + k]), ink, 9, k == 2)
    barline(f, 1.44)
    head(
        f, 1.715, "B   Pairing difference by transformation", "Six tests, BY adjustment"
    )
    label(f, 0.039, 2.065, "Series", mut, 7.9, True)
    label(f, 0.408, 2.065, "Own minus others", mut, 7.9, True, "center")
    forest(
        f,
        2.065,
        [
            (
                r[1] + "   " + ["Centered", "Detrended", "1-min change"][j // 2],
                [r[6], r[9], r[10]],
                hc[j % 2],
                "os"[j % 2],
                number(r[14], 4) if r[14] != 1 else "1",
            )
            for j, r in enumerate(d[:6])
        ],
        (-0.16, 0.31),
        [-0.1, 0, 0.1, 0.2, 0.3],
        step=0.311,
        left=0.264,
        right=0.562,
        vx=0.588,
        lab="D  [pointwise 95% interval]",
        end="BY q",
        accent=(0,),
    )
    label(
        f,
        0.035,
        4.447,
        "Positive D indicates a larger own product. Each transformation has its own scale.",
        mut,
        8,
    )
    save(f, "F2", output, tiff)


def f3(output, tiff):
    f = fig(6.42)
    d = Q["S5B"]
    y = Q["S7A"]
    a = Q["S6A1"]
    m = Q["S5D1"][0]
    head(
        f,
        0.192,
        "A   Contributions to the HbO pairing difference",
        "n = 135     D = 0.173",
    )
    label(f, 0.04, 0.49, "Common denominator", mut, 7.9, True)
    forest(
        f,
        0.49,
        [
            (l, r[2:5], c, p)
            for l, r, c, p in zip(
                ["Linear (L)", "Remainder (R)", "L minus R"],
                d[1:4],
                [red, mut, vio],
                "osD",
            )
        ],
        (-0.06, 0.285),
        [-0.05, 0, 0.1, 0.2],
        step=0.264,
        accent=(2,),
    )
    barline(f, 1.72)
    head(
        f,
        1.964,
        "B   Energy along the linear direction",
        "1 linear dimension, 8 remaining",
    )
    for i, (key0, value, c) in enumerate([("Rating", m[12], ink), ("HbO", m[11], red)]):
        x = 0.034 + 0.487 * i
        label(f, x, 2.278, key0, c, 8.1, True)
        a1 = ax(
            f,
            x + 0.085,
            1 - 2.38 / f.get_figheight(),
            0.26,
            0.21 / f.get_figheight(),
            "",
            None,
        )
        a1.barh([0], [100], color=grey, height=0.54)
        a1.barh([0], [value], height=0.54, color=c)
        a1.set(xlim=(0, 100), ylim=(-0.5, 0.5))
        a1.axis("off")
        label(f, x + 0.362, 2.28, number(value, 1) + "%", c, 8.6, True)
    barline(f, 2.585)
    head(
        f,
        2.821,
        "C   Alignment after normalization within each component",
        "Pointwise 95% intervals",
    )
    label(f, 0.04, 3.113, "HbO and rating", mut, 7.9, True)
    rows = [
        (l, y[i][4:7], c, mark)
        for l, i, c, mark in zip(
            [
                "Slope scores, r(L)",
                "Stacked residuals, r(R)",
                "Δr = r(L) − r(R)",
                "Δr with unit RMS",
                "Unit minus original",
            ],
            [0, 1, 2, 5, 8],
            [red, mut, vio, vio, gold],
            "osDDs",
        )
    ]
    forest(
        f,
        3.113,
        rows,
        (-0.09, 0.46),
        [0, 0.1, 0.2, 0.3, 0.4],
        step=0.263,
        left=0.302,
        right=0.596,
        accent=(2,),
        lab="Cosine or difference  [95% interval]",
    )
    label(
        f,
        0.037,
        4.89,
        "A and C use the same data and do not independently confirm each other.",
        mut,
        8,
    )
    label(
        f,
        0.037,
        5.05,
        "Both contrasts are exploratory and unadjusted for multiplicity. Component reliability is unknown.",
        mut,
        8,
    )
    barline(f, 5.24)
    head(
        f,
        5.478,
        "D   Within-month ordering of participant slopes",
        "Holm p = 0.00476 for HbO",
    )
    forest(
        f,
        5.757,
        [("Kendall τa", a[0][2:5], red, "o")],
        (-0.06, 0.36),
        [0, 0.1, 0.2, 0.3],
        step=0.239,
        lab="Rank association  [95% interval]",
    )
    label(f, 0.04, 5.757, "Two-signal family", mut, 7.85, True)
    save(f, "F3", output, tiff)


def f4(output, tiff):
    f = fig(6.19)
    a = Q["S5A"][6:9]
    z = Q["S12A"]
    head(
        f, 0.194, "A   Pairing with ratings within month", "102 participants, 7 months"
    )
    label(f, 0.039, 0.488, "Centered signal", mut, 7.9, True)
    forest(
        f,
        0.488,
        [
            (r[1], [r[6], r[9], r[10]], c, m, number(r[14]) if r[14] < 1 else "1")
            for r, c, m in zip(a, [red, blue, vio], "osD")
        ],
        (-0.185, 0.286),
        [-0.1, 0, 0.1, 0.2],
        n=4,
        left=0.215,
        right=0.503,
        vx=0.532,
        end="BY q",
        lab="D  [pointwise 95% interval]",
    )
    label(
        f,
        0.037,
        1.785,
        "Three of nine tests shown. None of the nine passed BY adjustment (Figure S5).",
        mut,
        8,
    )
    barline(f, 1.962)
    head(
        f,
        2.182,
        "B   Whole-trajectory HbO association with ratings",
        "103 participants, 8 months",
    )
    label(f, 0.04, 2.475, "HR adjustment", mut, 7.9, True)
    forest(
        f,
        2.475,
        [
            (l, r[4:7], c, m)
            for l, r, c, m in zip(
                ["Before HR adjustment", "After HR adjustment", "After minus before"],
                z[:3],
                [ink, red, vio],
                "osD",
            )
        ],
        (-0.10, 0.31),
        [-0.1, 0, 0.1, 0.2, 0.3],
        n=4,
        left=0.348,
        right=0.609,
        vx=0.633,
        lab="r or change  [95% interval]",
        accent=(2,),
    )
    label(
        f,
        0.037,
        3.796,
        "The paired change in residual correlation is exploratory. Its 95% interval is unadjusted for multiplicity.",
        mut,
        8,
    )
    label(
        f,
        0.037,
        3.956,
        "The month with one participant contributes no covariance.",
        mut,
        8,
    )
    barline(f, 4.15)
    head(f, 4.376, "C   HbO gain in held-out months", "Same 103 participants, 8 months")
    label(f, 0.04, 4.674, "Time-only denominator", mut, 7.9, True)
    orig = next(
        r
        for r in Q["S13B1"]
        if r[:3] == [103, 8, "Centered"]
        and r[4] == "T → O"
        and r[5] == "MSE reduction (%)"
    )
    cs = Q["S13C"]
    forest(
        f,
        4.674,
        [
            (l, r[6:9], c, m)
            for l, r, c, m in zip(
                [
                    "Without HR     T → O",
                    "With HR           H → HO",
                    "With minus without HR",
                ],
                [orig, cs[3], cs[1]],
                [ink, red, vio],
                "osD",
            )
        ],
        (-4, 10),
        [-4, 0, 4, 8],
        n=2,
        left=0.348,
        right=0.609,
        vx=0.633,
        lab="Percentage points  [95% interval]",
        accent=(2,),
    )
    label(
        f,
        0.037,
        6.009,
        "MSE reduction with HR alone (T → H)    0.96%  [−2.09%, 4.08%].",
        mut,
        8.05,
    )
    save(f, "F4", output, tiff)


def s1(output, tiff):
    f = fig(6.56)
    d = np.array([r[:4] for r in Q["S2A1"]])
    xx = d[:, 0]
    head(f, 0.19, "A   Rating availability by minute", "215 participants")
    a = ax(f, 0.104, 0.736, 0.841, 0.166, "", "y")
    prev = np.zeros(20)
    for j, (c, m, n) in enumerate(
        [
            (ink, None, "Observed"),
            ("#83B6AC", "///", "E   Protocol stop"),
            (gold, "...", "T   Intolerable sensation"),
        ]
    ):
        a.bar(
            xx,
            d[:, j + 1],
            bottom=prev,
            width=0.89,
            color=c,
            hatch=m,
            edgecolor="white",
            linewidth=0.4,
            label=n,
        )
        prev += d[:, j + 1]
    a.set(
        ylim=(0, 215),
        yticks=[0, 100, 215],
        xlim=(0.5, 20.5),
        xticks=xx,
        ylabel="People",
    )
    a.legend(
        loc="lower left",
        bbox_to_anchor=(0, 1.01),
        ncol=3,
        borderaxespad=0,
        handlelength=1.5,
    )
    label(f, 0.03, 2.114, "Zero", mut, 8, True)
    for i, r in enumerate(Q["S2A2"][:20]):
        label(
            f, 0.104 + 0.841 * (i + 0.5) / 20, 2.114, str(r[4]), mut, 8, False, "center"
        )
    label(
        f,
        0.52,
        2.355,
        "Nominal minute     /     Zero counts are included among observed ratings",
        mut,
        8.1,
        False,
        "center",
    )
    barline(f, 2.531)
    head(
        f,
        2.758,
        "B   Differences by optical coverage",
        "206 participants with complete ratings",
    )
    labels1 = ["Minute 1", "Mean", "Slope per min", "Block change"]
    for j in range(4):
        x = 0.227 + 0.19 * j
        a = ax(f, x, 0.393, 0.143, 0.122, "")
        data = Q["S1C1"][3 + j :: 8]
        vmax = max(abs(r[t]) for r in data for t in [8, 9])
        step = [2, 2, 0.5, 3][j]
        assert vmax < step * 1.12
        a.set(
            ylim=(2.5, -0.5),
            xticks=[-step, 0, step],
            xlim=(-step * 1.12, step * 1.12),
            yticks=[],
        )
        label(f, x + 0.0715, 3.033, labels1[j], mut, 8.0, True, "center")
        zero(a)
        for i, r in enumerate(data):
            dot(a, i, *r[7:10], ink, sz=4.6)
            if j == 0:
                label(
                    f,
                    0.035,
                    6.56 * (1 - 0.515 + 0.122 * (0.5 + i) / 3),
                    ["Full − absent", "Full − partial", "Absent − partial"][i],
                )
    label(
        f,
        0.955,
        4.324,
        "Mean difference in rating points or points per minute, with 95% intervals",
        mut,
        7.9,
        False,
        "right",
    )
    barline(f, 4.51)
    head(
        f,
        4.743,
        "C   HR availability within the imaging sample",
        "103 with HR vs 32 others",
    )
    names = [
        "Female fraction",
        "Age",
        "BMI",
        "Minute 1 rating",
        "Mean rating",
        "Slope per min",
        "Block change",
        "Minute 20 observed",
    ]
    for j in range(2):
        a = ax(f, 0.21 + j * 0.5, 0.105, 0.224, 0.143, "")
        a.set(yticks=[], xlim=(-0.5, 0.5), xticks=[-0.4, 0, 0.4], ylim=(3.5, -0.5))
        zero(a)
        for i, r in enumerate(Q["S1C2"][8 + j * 4 : 12 + j * 4]):
            s = r[9]
            y = 6.56 * (1 - 0.248 + 0.143 * (i + 0.5) / 4)
            label(f, 0.033 + j * 0.461, y, names[i + 4 * j], ink, 7.83)
            a.plot([0, s], [i, i], color=vio, lw=1.4)
            a.plot(s, i, "D", ms=4.2, color=vio)
            label(f, 0.479 + j * 0.501, y, number(s), vio, 7.69, False, "right")
    label(
        f,
        0.5,
        6.356,
        "Standardized mean difference (with HR minus others)",
        mut,
        8.1,
        False,
        "center",
    )
    save(f, "S1", output, tiff)


def s2(output, tiff):
    f = fig(5.58)
    head(f, 0.21, "A   Evidence for relative timing")
    assert (
        Q["S3B1"][1][2] == 134
        and Q["S3B1"][1][8] == 90
        and Q["S3A2"][1][9] == 115
        and Q["S3A2"][1][17] == 75
        and Q["S3A2"][-1][-2] == 94
        and Q["S3D2"][-1][-2:] == [86, 61]
    )
    for j, (ttl, ll, nn) in enumerate(
        [
            (
                "Optical sample (135)",
                ["First marker", "Regular intervals", "Log linked", "Regular + log"],
                [134, 90, 115, 75],
            ),
            (
                "Optical and HR sample (103)",
                ["ACQ within 2 s", "Also shared log", "Also optical timing"],
                [94, 86, 61],
            ),
        ]
    ):
        label(f, 0.039 + 0.493 * j, 0.545, ttl, ink, 8.65, True)
        a = ax(f, 0.222 + j * 0.495, 0.715, 0.19, 0.163, "")
        a.set(
            xticks=[0, 50, 100, 150],
            xlim=(0, 150),
            yticks=[],
            ylim=(len(nn) - 0.5, -0.5),
        )
        a.barh(range(len(nn)), nn, height=0.51, color=[mut, vio][j])
        for i, n in enumerate(nn):
            y = 5.58 * (1 - 0.878 + 0.163 * (0.5 + i) / len(nn))
            label(f, 0.035 + j * 0.493, y, ll[i], ink, 7.95)
            label(f, 0.447 + j * 0.495, y, str(n), ink, 8.1, True, "right")
    barline(f, 1.989)
    for v, ttl in enumerate(
        ["B   Difference in normalized alignment, Δr", "C   Pairing difference, D"]
    ):
        top = 2.229 + 1.666 * v
        head(f, top, ttl)
        key(
            f,
            0.783,
            1 - top / 5.58,
            ["File start", "Task marker"],
            [ink, ink],
            "oo",
            True,
        )
        for j, h in enumerate(hb):
            x = 0.272 + 0.387 * j
            label(f, x + 0.139, top + 0.265, h, hc[j], 8.3, True, "center")
            g = ax(f, x, 1 - (top + 1.156) / 5.58, 0.29, 0.77 / 5.58, "")
            g.set(
                yticks=[], ylim=(2.48, -0.52), xticks=[-0.2, 0, 0.2], xlim=(-0.31, 0.31)
            )
            zero(g)
            for i, key1 in enumerate(
                ["First available", "Regular first ten", "Log support"]
            ):
                rr = (
                    [
                        r
                        for r in Q["S4B"]
                        if r[0] == key1 and r[1] == h and "common channels" in r[2]
                    ]
                    if i < 2
                    else [r for r in Q["S4C"] if r[0] == h]
                )
                tv = [r[(-1 if v == 0 else (10 if i < 2 else 7))] for r in rr]
                assert len(tv) == 2 and max(map(abs, tv)) < 0.31
                if not j:
                    label(
                        f,
                        0.041,
                        top + 0.386 + 0.77 * (i + 0.52) / 3,
                        [
                            "Paired windows   133",
                            "Regular                   89",
                            "Log support            74",
                        ][i],
                        ink,
                        8,
                    )
                g.plot(tv, [i - 0.13, i + 0.13], c=hc[j], lw=1)
                for m, t in enumerate(tv):
                    g.plot(
                        t,
                        i + (m - 0.5) * 0.26,
                        marker="os"[j],
                        mec=hc[j],
                        mfc="white" if m == 0 else hc[j],
                        mew=1.1,
                        ms=4.25,
                    )
        if not v:
            barline(f, 3.693)
    label(
        f,
        0.5,
        5.435,
        "Each row compares the same participants and channels at both time origins.",
        mut,
        8,
        False,
        "center",
    )
    save(f, "S2", output, tiff)


def s4(output, tiff):
    f = fig(5.74)
    head(f, 0.181, "A   Component estimates by scale", "135 participants")
    key(
        f,
        0.52,
        0.918,
        ["Original", "Unit RMS", "Unit minus original"],
        [ink, vio, gold],
        "oDs",
    )
    for j, h in enumerate(hb):
        x = 0.185 + j * 0.466
        a = ax(f, x, 0.666, 0.292, 0.19, "")
        a.set(
            xlim=(-0.33, 0.5),
            xticks=[-0.3, -0.15, 0, 0.15, 0.3, 0.45],
            ylim=(3.49, -0.51),
            yticks=[],
        )
        zero(a)
        label(f, x + 0.146, 0.704, h, hc[j], 8.1, True, "center")
        for i, l in enumerate(["r(L)", "r(R)", "Δr", "Shift in Δr"]):
            label(f, x - 0.025, 0.826 + 0.273 * (i + 0.51), l, ink, 8, False, "right")
            for k in [0, 1] if i < 3 else [2]:
                row = Q["S7A"][j * 9 + k * 3 + min(2, i)]
                dot(
                    a,
                    i + ((k - 0.5) * 0.34 if i < 3 else 0),
                    *row[4:7],
                    [ink, vio, gold][k],
                    "oDs"[k],
                    4.8,
                )
    barline(f, 2.29)
    head(
        f, 2.507, "B   Signs of the rating and optical slopes", "Counts of participants"
    )
    for j, scope in enumerate(["Raw", "Relative to month"]):
        for col, (x, l) in enumerate(
            zip(
                [0.033, 0.189, 0.30, 0.431],
                ["Raw slopes" if not j else "Within month", "Same", "Opposite", "Zero"],
            )
        ):
            label(f, x + j * 0.49, 2.835, l, mut, 7.96, True)
        for i, h in enumerate(hb):
            rr = [r for r in Q["S6B"] if r[:2] == [scope, h]]
            v = [sum(r[4] for r in rr if r[2] * r[3] == k) for k in (1, -1, 0)]
            assert sum(v) == 135
            for x, w in zip([0.033, 0.189, 0.30, 0.431], [h, *v]):
                label(f, x + j * 0.49, 3.11 + i * 0.258, str(w), hc[i], 8.1, True)
    barline(f, 3.593)
    head(
        f,
        3.851,
        "C   Influence of omitting one acquisition month",
        "Overlapping seven-month samples",
    )
    key(f, 0.5, 0.285, ["Original", "Unit RMS"], [ink, vio], "oD")
    for j, h in enumerate(hb):
        a = ax(f, 0.106 + 0.48 * j, 0.105, 0.37, 0.122, "", "y")
        zero(a, "y")
        a.set(
            ylim=(-0.32, 0.34),
            yticks=[-0.3, 0, 0.3],
            ylabel=h + "    Δr",
            xticks=range(1, 9),
            xlabel="Month removed",
        )
        for i in range(1, 9):
            for k, sc in enumerate(["Original", "Unit RMS"]):
                r = next(r for r in Q["S7B"] if r[:2] == [h, i] and r[5] == sc)
                a.plot(i + (k - 0.5) * 0.22, r[8], "oD"[k], ms=4.4, color=[ink, vio][k])
    save(f, "S4", output, tiff)


def s5(output, tiff):
    f = fig(8.09)
    cc = hc + [vio]
    head(f, 0.178, "A   Within-month pairing across all nine tests", "102 participants")
    rows = [
        (
            r[1] + "  " + ["Centered", "Detrended", "1-min change"][i // 3],
            [r[6], r[9], r[10]],
            cc[i % 3],
            "osD"[i % 3],
        )
        for i, r in enumerate(Q["S5A"][6:])
    ]
    forest(
        f,
        0.502,
        rows,
        (-0.16, 0.28),
        [-0.1, 0, 0.1, 0.2],
        step=0.212,
        left=0.246,
        right=0.428,
        vx=0.447,
        n=4,
        lab="D  [95% interval]",
        font=7.83,
    )
    for x, ix, t in [(0.865, 13, "p"), (0.966, 14, "BY q")]:
        label(f, x, 0.502, t, mut, 7.85, True, "right")
        for j, r in enumerate(Q["S5A"][6:]):
            label(
                f,
                x,
                0.613 + 0.212 * (j + 0.5),
                number(r[ix], 5) if r[ix] != 1 else "1",
                mut,
                7.7,
                False,
                "right",
            )
    barline(f, 2.856)
    head(
        f,
        3.073,
        "B   Within-month associations before and after HR adjustment",
        "103 participants",
    )
    for j, (x, k) in enumerate(
        zip(
            [0.04, 0.297, 0.502, 0.732],
            ["Signal and series", "Unadjusted r", "Adjusted r", "Paired change in r"],
        )
    ):
        label(f, x, 3.388, k, mut, 7.78, True)
    for i in range(6):
        line = Q["S12A"][3 * i : 3 * i + 3]
        y = 3.63 + 0.226 * i
        label(
            f,
            0.04,
            y,
            hb[i % 2] + "   " + ["Centered", "Detrended", "1-min change"][i // 2],
            hc[i % 2],
            7.87,
            True,
        )
        for j, x in enumerate([0.297, 0.502, 0.732]):
            r = line[j]
            v = span(r[4:7], 4).replace("0.", ".").replace("  [", " [")
            label(f, x, y, v, ink, 7.66)
    label(
        f,
        0.04,
        5.008,
        "Change = adjusted minus unadjusted. Intervals are pointwise and use paired resampling.",
        mut,
        7.94,
    )
    barline(f, 5.218)
    head(
        f,
        5.46,
        "C   Changes between two 5-minute blocks",
        "Minutes 6–10 minus minutes 1–5",
    )
    for x, txt in [(0.038, "Measure"), (0.252, "n"), (0.315, "Mean Δ")]:
        label(f, x, 5.762, txt, mut, 7.95, True)
    rr = []
    for i, r in enumerate(Q["S12C"][1:]):
        y = 5.762 + 0.111 + 0.244 * (0.5 + i)
        label(f, 0.25, y, str(r[1]), ink, 8)
        label(
            f,
            0.404,
            y,
            number(r[5], [5, 5, 2, 2, 3, 3, 3][i]),
            ink,
            7.93,
            False,
            "right",
        )
        rr.append(
            (
                [
                    "HbO",
                    "HbR",
                    "HR (bpm)",
                    "RR-RMSSD (ms)",
                    "EGG peak (cpm)",
                    "EGG log power",
                    "EGG fraction",
                ][i],
                r[6:9],
                cc[i] if i < 3 else mut,
                "osDoooo"[i],
            )
        )
    forest(
        f,
        5.762,
        rr,
        (-0.28, 0.45),
        [-0.2, 0, 0.2, 0.4],
        step=0.244,
        n=4,
        left=0.429,
        right=0.625,
        vx=0.639,
        lab="Spearman ρ  [95% interval]",
        font=7.7,
    )
    label(
        f,
        0.04,
        7.946,
        "Correlations compare individual changes in each measure with changes in discomfort.",
        mut,
        7.94,
    )
    save(f, "S5", output, tiff)


def s7(output, tiff):
    f = fig(4.98)
    head(
        f,
        0.192,
        "A   Pairing by channel and signal",
        "42 channels, 112–135 participants",
    )
    key(f, 0.492, 0.91, hb, hc, "os")
    for j in range(2):
        a = ax(f, 0.111 + j * 0.477, 0.61, 0.357, 0.245, "", "y")
        for i, h in enumerate(hb):
            q = np.array([[r[0], r[3], r[6]] for r in Q["S11D1"] if r[1] == h])
            a.scatter(
                q[:, 0] + (i - 0.5) * 0.39,
                q[:, 1 + j],
                marker="os"[i],
                s=13,
                color=hc[i],
                ec="white",
                linewidths=0.32,
            )
        a.set(
            xticks=[1, 10, 20, 30, 42],
            xlabel="Channel number",
            ylabel="Participants" if not j else "Pairing difference, D",
            ylim=(110, 137) if not j else (-0.22, 0.22),
        )
        if j:
            zero(a, "y")
    barline(f, 2.604)
    head(f, 2.845, "B   Sensitivity to amplitude scaling", "135 participants")
    key(
        f,
        0.503,
        0.375,
        ["Equal-weight mean axis", "First spatial principal component"],
        [ink, vio],
        "oD",
    )
    for j, h in enumerate(hb):
        a = ax(f, 0.151 + j * 0.466, 0.137, 0.326, 0.166, "")
        labels(a, ["Original", "Capped", "Unit RMS"])
        a.set(xlim=(0, 75), xticks=[0, 20, 40, 60], xlabel=h + "    Variance share (%)")
        for i, r in enumerate(
            [r for r in Q["S10C2"] if r[0] == h and r[1] != "Median"]
        ):
            for k in range(2):
                a.plot(
                    r[3 + k], i + (k - 0.5) * 0.32, "oD"[k], ms=5, color=[ink, vio][k]
                )
    save(f, "S7", output, tiff)


def s9(output, tiff):
    f = fig(7.13)
    head(f, 0.191, "A   Refitting the time and mean HbO models", "135 participants")
    rows = []
    for i, t in enumerate(["Centered", "Detrended"]):
        r = next(
            r
            for r in Q["S13B1"]
            if r[0] == 135 and r[2] == t and r[5] == "MSE reduction (%)"
        )
        rows.append((t, r[6:9], [red, mut][i], "os"[i], ["0.0014", "0.0269"][i]))
    forest(
        f,
        0.524,
        rows,
        (-3, 11),
        [0, 3, 6, 9],
        n=2,
        step=0.263,
        end="Holm p",
        lab="MSE reduction (%)  [95%]",
        left=0.219,
        right=0.532,
        vx=0.555,
    )
    barline(f, 1.522)
    head(
        f,
        1.756,
        "B   Participant-level fivefold validation",
        "30 repeats per specification",
    )
    key(
        f, 0.52, 0.702, ["Adding mean HbO", "Adding group deviations"], [red, mut], "os"
    )
    for i, n in enumerate([135, 103]):
        for j, t in enumerate(["Centered", "Detrended"]):
            x = 0.103 + 0.474 * j
            y = 0.523 - 0.185 * i
            a = ax(f, x, y, 0.371, 0.123, "", "y")
            for m, model in enumerate(["O", "ORS"] if not i else ["HO", "HORS"]):
                q = [r for r in Q["S14A"] if r[0] == n and r[1] == t and r[3] == model]
                assert len(q) == 30
                a.scatter(
                    [r[2] for r in q],
                    [r[4] for r in q],
                    s=11,
                    marker="os"[m],
                    c=[red, mut][m],
                )
            zero(a, "y")
            a.set(xticks=[1, 10, 20, 30], ylim=(-6.3, 6.3), yticks=[-5, 0, 5])
            if not j:
                a.set_ylabel("MSE gain (%)", fontsize=7.9)
            if not i:
                a.tick_params(axis="x", labelbottom=False, bottom=False)
            else:
                a.set_xlabel("Repeat")
            caption(
                f,
                x,
                y + 0.145,
                t + "   /   n = " + str(n) + ("   with HR" if i else ""),
                mut,
                8,
                True,
            )
    label(
        f,
        0.04,
        5.26,
        "For 135 participants, the gain from group deviations ranged from −1.47% to +0.15% across rules.",
        mut,
        7.75,
    )
    barline(f, 5.382)
    head(
        f,
        5.606,
        "C   Change in HbO gain after including HR",
        "Common time-only denominator",
    )
    rows = [
        (
            str(r[0]) + "     " + r[2],
            r[6:9],
            vio if r[0] == 103 else ink,
            "D" if r[0] == 103 else "o",
        )
        for r in Q["S13C"]
        if r[5] == "Difference, common T (pp)"
    ]
    assert len(rows) == 4
    forest(
        f,
        5.878,
        rows,
        (-3.3, 1.6),
        [-3, -2, -1, 0, 1],
        n=2,
        step=0.188,
        left=0.234,
        right=0.571,
        vx=0.608,
        lab="Percentage points  [95% interval]",
    )
    save(f, "S9", output, tiff)


def f5(output, tiff):
    f = fig(5.55)
    caption(f, 0.046, 0.954, "A   Mean HbO added to the time model")
    caption(
        f, 0.966, 0.954, "n = 135     |     8 held-out months", mut, 7.7, False, "right"
    )
    a = ax(f, 0.104, 0.618, 0.488, 0.241, "", "y")
    d = read("TableS11c").query('sample_n==135 and mode=="center" and model=="HbO"')
    cv = (
        read("cv_gains")
        .query('n==135 and mode=="center" and comparison=="T-O"')
        .set_index("metric")
    )
    g = cv.loc["gain_pct"]
    w = read("cv_wins").query('n==135 and mode=="center" and comparison=="T-O"').iloc[0]
    zero(a, "y")
    for r in d.itertuples():
        c = red if r.gain > 0 else mut
        a.plot([r.month_index] * 2, [0, r.gain], lw=1.1, color=c, alpha=0.7)
        a.plot(r.month_index, r.gain, "o", color=c, ms=5)
    a.axvline(8.7, c=grey, lw=0.8)
    a.errorbar(
        9.55,
        g.point,
        yerr=[[g.point - g.low], [g.high - g.point]],
        fmt="D",
        ms=5.4,
        c=ink,
        lw=1.3,
        capsize=3,
    )
    a.set(
        xticks=[*range(1, 9), 9.55],
        xticklabels=[f"M{x.month_index}\n{x.n}" for x in d.itertuples()] + ["All\n135"],
        xlim=(0.5, 10.2),
        ylim=(-8.8, 13),
        yticks=[-6, 0, 6, 12],
        ylabel="MSE reduction (%)",
    )
    caption(
        f,
        0.105,
        0.894,
        "Month and n     |     Pooled estimate with 95% interval",
        mut,
        7.55,
        False,
    )
    rm = cv.loc["RMSE_reduction"]
    caption(f, 0.631, 0.907, "Pooled reductions   /   95% intervals", mut, 7.8)
    caption(f, 0.631, 0.858, "MSE", mut, 8.0)
    caption(f, 0.701, 0.858, f"{g.point:.2f}% [{g.low:.2f}%, {g.high:.2f}%]", ink, 8.7)
    caption(f, 0.631, 0.808, "RMSE", mut, 8.0)
    caption(f, 0.701, 0.808, ci(rm, 3, " points"), ink, 8.7)
    rule(f, 0.631, 0.773, 0.333)
    caption(f, 0.631, 0.735, "Individual RMSE reduction (points)", mut, 7.8)
    caption(
        f,
        0.631,
        0.685,
        f"{w.improve} lower RMSE    /    {w.worse} higher RMSE",
        ink,
        8.0,
        False,
    )
    caption(
        f,
        0.631,
        0.637,
        f"Median {w.RMSE_delta_median:.3f}    IQR {w.RMSE_delta_q25:.3f} to {w.RMSE_delta_q75:.3f}".replace(
            "-", "−"
        ),
        ink,
        7.75,
        False,
    )
    caption(f, 0.631, 0.584, "RMSE    1.364 → 1.330 points", ink, 8.2)
    rule(f, 0.036, 0.511, 0.93)
    caption(f, 0.04, 0.467, "B   Components of the error reduction")
    caption(f, 0.538, 0.467, "C   Gain from adding each feature set")
    b = ax(f, 0.165, 0.205, 0.308, 0.207, "")
    for i, code in enumerate(
        ["linear_gain_pp", "remainder_gain_pp", "linear_minus_remainder_pp"]
    ):
        p = cv.loc[code]
        dot(b, i, p.point, p.low, p.high, [red, mut, vio][i], "osD"[i])
    labels(b, ["Linear", "Remainder", "L − R"])
    zero(b)
    b.set(
        xlim=(-2, 11.6),
        xticks=[0, 3, 6, 9],
        xlabel="Gain over time only (percentage points)",
    )
    c = ax(f, 0.691, 0.205, 0.275, 0.207, "")
    ns = read("TableS11a").query(
        'n==135 and mode=="center" and model in ["both","spatial"]'
    )
    assert ns.model.tolist() == ["both", "spatial"]
    for i, r in enumerate(ns.itertuples()):
        dot(c, i, r.gain, r.gain_low, r.gain_high, [blue, mut][i], "so"[i])
    labels(c, ["Add mean HbR", "Add deviations"])
    zero(c)
    c.set(
        xlim=(-9.5, 3.8), xticks=[-9, -6, -3, 0, 3], xlabel="Gain vs previous step (%)"
    )
    direct = cv.loc["linear_minus_remainder_pp"]
    extra = ns.iloc[1].rename({"gain": "point", "gain_low": "low", "gain_high": "high"})
    caption(f, 0.04, 0.10, "L − R    " + ci(direct, 2, " percentage points"), ink, 7.65)
    caption(
        f,
        0.538,
        0.10,
        "Deviations    "
        + f"{extra.point:.2f}% [{extra.low:.2f}%, {extra.high:.2f}%]".replace("-", "−"),
        ink,
        7.65,
    )
    caption(f, 0.04, 0.049, "Errors projected without refitting", mut, 7.55, False)
    caption(f, 0.538, 0.049, "Mean HbO → add HbR → add 22 deviations", mut, 7.55, False)
    save(f, "F5", output, tiff)


def duo(s, t, x1=0.105, x2=0.635, w1=0.333, w2=0.329):
    f = fig(2.6)
    return (
        f,
        ax(f, x1, 0.254, w1, 0.537, "A   " + s),
        ax(f, x2, 0.254, w2, 0.537, "B   " + t),
    )


def s3(output, tiff):
    f = fig(4.65)
    a = ax(
        f, 0.086, 0.542, 0.343, 0.245, "A   Rating scale endpoints", grid="y", pad=0.30
    )
    b = ax(
        f, 0.592, 0.265, 0.363, 0.522, "B   Influence of minute omissions", "y", 0.30
    )
    x = np.arange(1, 11)
    source = read("G1_boundaries")
    for i, (n, grid) in enumerate(
        [("GI206", a), ("Hb135", ax(f, 0.086, 0.191, 0.343, 0.245, "", "y"))]
    ):
        z = source[(source.group == n) & source.minute.isin(list(map(str, x)))]
        assert len(z) == 10
        for j, m in enumerate(["zero", "ten"]):
            grid.bar(
                x + (j - 0.5) * 0.38,
                z[m],
                width=0.36,
                color=[ink, gold][j],
                hatch=["", "////"][j],
                edgecolor="white",
                linewidth=0,
            )
        grid.set(xticks=x, ylim=(0, 12), yticks=[0, 5, 10], ylabel="Participants")
        grid.set_title(
            ["Complete ratings (206)", "Imaging (135)"][i],
            fontsize=8.0,
            color=mut,
            loc="left",
            pad=2,
        )
        if i:
            grid.set_xlabel("Nominal minute")
    from matplotlib.patches import Patch

    f.legend(
        handles=[
            Patch(facecolor=ink, label="Score 0"),
            Patch(
                facecolor=gold,
                edgecolor="white",
                linewidth=0,
                hatch="////",
                label="Score 10",
            ),
        ],
        loc="center",
        bbox_to_anchor=(0.266, 0.949),
        handlelength=1.35,
        handletextpad=0.48,
        ncol=2,
        columnspacing=1.45,
        borderaxespad=0,
    )
    w = read("omit_minute")
    for j, h in enumerate(hb):
        t = w[(w.feature == h) & w.omit.isin([str(n) for n in x])]
        b.scatter(
            list(x) + [12],
            list(t.D) + [w[(w.feature == h) & (w.omit == "1+10")].D.item()],
            c=hc[j],
            marker="os"[j],
            s=20,
        )
        b.axhline(
            w[(w.feature == h) & (w.omit == "none")].D.iloc[0],
            lw=0.8,
            color=hc[j],
            ls=":",
        )
    zero(b, "y")
    b.set(
        xticks=list(x) + [12],
        xticklabels=list(map(str, x)) + ["1+10"],
        ylim=(-0.07, 0.215),
        xlabel="Minute removed",
        ylabel="D",
    )
    key(f, 0.78, 0.949, hb, hc, "os")
    caption(
        f,
        0.029,
        0.045,
        "Excluding minutes 1 and 10 together gives D = 0.148 for HbO. Dotted lines show all ten minutes.",
        mut,
        7.98,
        False,
    )
    save(f, "S3", output, tiff)


def s8(output, tiff):
    f = fig(3.74)
    a = ax(f, 0.094, 0.339, 0.345, 0.434, "A   FPCA screen")
    b = ax(f, 0.663, 0.339, 0.29, 0.434, "B   Common sample (n = 139)")
    rule(f, 0.031, 0.173, 0.934)
    caption(
        f,
        0.04,
        0.110,
        "G06 HbO (166)    BY q = 0.0086 initially, 0.0103 with more permutations and 0.0369 within month.",
        mut,
        7.72,
        False,
    )
    caption(
        f,
        0.04,
        0.049,
        "HR (n = 132)     RV = 0.0215, BY q = 1. The optical sample overlaps the main sample.",
        mut,
        7.72,
        False,
    )
    z = read("TableS04b")
    for j, (k, c) in enumerate(zip(["HbO", "HbR", "HR"], [red, blue, teal])):
        w = z[z.feature.str.startswith(k)]
        a.scatter(
            w.n, w.RV, s=24, c=c, marker="osD"[j], edgecolors="white", linewidths=0.35
        )
    a.set(
        xlim=(128, 170),
        ylim=(-0.005, 0.095),
        xticks=[132, 145, 155, 166],
        xlabel="Participants with available data",
        ylabel="RV",
    )
    key(f, 0.27, 0.952, ["HbO", "HbR", "HR"], [red, blue, teal], "osD")
    a.annotate(
        "G06",
        xy=(166, 0.080282),
        xytext=(154, 0.081),
        ha="center",
        va="center",
        color=red,
        fontsize=7.6,
        arrowprops=dict(arrowstyle="-", lw=0.8, color=red),
    )
    d = read("TableS04d")
    d = d[d.feature == "HbO__Frontal_Sup_Medial_L"].set_index("version")
    vals = d.loc[["raw", "others", "difference", "detrended"]].RV
    b.barh(range(4), vals, height=0.47, color=[red, mut, mut, mut])
    labels(b, ["G06", "Other 10 (mean)", "Difference curve", "Detrended"])
    b.set(xlim=(0, 0.126), xticks=[0, 0.03, 0.06, 0.09, 0.12], xlabel="RV, HbO")
    for i, val in enumerate(vals):
        b.text(val + 0.003, i, f"{val:.4f}", va="center", size=7.45, color=ink)
    save(f, "S8", output, tiff)


def s6(output, tiff):
    f = fig(7.65)
    a = ax(f, 0.092, 0.628, 0.369, 0.258, "A   Candidate channel layout", "both", 0.47)
    d = read("TableS05a")
    codes = groupcode()
    assert np.allclose(
        d.loc[d.channel.isin([14, 32]), "candidate_x"], [1.666667, 3.666667]
    )
    assert d.loc[d.channel.isin([14, 32]), "largest_overlap_aal_label"].str[
        -1
    ].tolist() == ["L", "R"]
    assert d.current_label_is_max_overlap.sum() == 25 and len(d) == 42
    caption(f, 0.092, 0.91, "42 channels, shared template", mut, 7.7, False)
    a.scatter(d.candidate_x, d.candidate_y, s=19, c=mut, lw=0.4, ec="white")
    for ch, target in [(14, (-32, 85)), (32, (23, 25)), (35, (-30, -31))]:
        row = d[d.channel == ch].iloc[0]
        x, y = row.candidate_x, row.candidate_y
        a.scatter([x], [y], s=22, c=ink, ec="white", lw=0.45, zorder=6)
        a.annotate(
            "CH" + str(ch) + " · " + codes[row.analysis_region],
            xy=(x, y),
            xytext=target,
            fontsize=7.1,
            va="center",
            ha="center",
            color=ink,
            bbox=dict(facecolor="white", pad=0.3, lw=0),
            arrowprops={"arrowstyle": "-", "color": mut, "lw": 0.7},
        )
    a.set(
        xlim=(-80, 80),
        ylim=(-40, 94),
        xticks=[-60, 0, 60],
        yticks=[-30, 0, 30, 60, 90],
        xlabel="Candidate x (mm)",
        ylabel="y (mm)",
    )
    a.set_aspect("equal", adjustable="box")
    b = ax(
        f, 0.617, 0.628, 0.35, 0.258, "B   Shared direction (1 of 11 axes)", pad=0.47
    )
    q = read("G2_dimension")
    q = q[q.level == "person_within_month"]
    labels(b, ["Original", "Capped", "Unit RMS"])
    for i, scale in enumerate(["original", "cap", "unit"]):
        for j, c in enumerate(hc):
            v = q[(q.Hb == hb[j]) & (q.scale == scale)].share_pct.iloc[0]
            y = i + (j - 0.5) * 0.36
            b.plot([0, v], [y, y], lw=1.1, c=c, alpha=0.55)
            b.plot(v, y, "os"[j], ms=4.8, c=c)
            b.text(v + 1.4, y, f"{v:.1f}%", va="center", size=7.5)
    b.set(
        xlim=(0, 50), xticks=range(0, 51, 10), xlabel="Within-month sum of squares (%)"
    )
    key(f, 0.744, 0.914, hb, hc, "os")
    caption(f, 0.041, 0.505, "Amplitude", gold, 7.85)
    caption(
        f,
        0.169,
        0.505,
        "One G08 record (CH35) accounts for 48.4% of the original HbR sum of squares across 11 groups.",
        ink,
        7.48,
        False,
    )
    rule(f, 0.033, 1 - (1 - 0.471) * 5.82 / 7.65, 0.935)
    ds = read("TableS07a").query('n==135 and mode=="center" and adjust_hr==False')
    for i, m in enumerate(["marginal", "partial_other10"]):
        a = ax(
            f,
            0.095 + 0.477 * i,
            0.099,
            0.395,
            0.304,
            ["C   Marginal associations", "D   Given the other 10 groups’ mean"][i],
            pad=0.13,
        )
        for j, c in enumerate(hc):
            z = ds[(ds.method == m) & (ds.feature == hb[j])]
            assert z.region.tolist() == list(codes)
            for k, o in enumerate(z.itertuples()):
                dot(a, k + (j - 0.5) * 0.4, o.r, o.simlow, o.simhigh, c, "os"[j], 3.7)
        labels(a, list(codes.values()))
        zero(a)
        a.set(
            xlim=(-0.43, 0.43),
            xticks=[-0.4, -0.2, 0, 0.2, 0.4],
            xlabel=["Residual r", "Partial r"][i] + "  (simultaneous 95% intervals)",
        )
    # Move all existing axes to upper space without distorting the data.
    for a in f.axes:
        x, y, w, h = a.get_position(original=True).bounds
        a.set_position([x, 1 - (1 - y) * 5.82 / 7.65, w, h * 5.82 / 7.65])
    for t in f.texts:
        x, y = t.get_position()
        t.set_position((x, 1 - (1 - y) * 5.82 / 7.65))
    for line in f.lines:
        line.set_ydata([1 - (1 - y) * 5.82 / 7.65 for y in line.get_ydata()])
    for l in f.legends:
        l.set_bbox_to_anchor((0.738, 1 - (1 - 0.914) * 5.82 / 7.65))
    barline(f, 5.889)
    head(
        f,
        6.086,
        "E   Associations after adjustment for HR",
        "Nested subset of 103 participants",
    )
    for x, t in [
        (0.04, "Spatial comparison"),
        (0.569, "Intervals excluding zero"),
        (0.873, "Joint p"),
    ]:
        label(f, x, 6.385, t, mut, 8, True)
    rr = [r for r in Q["S11B"] if r[1] == "Yes" and r[2] == "Centered"]
    assert len(rr) == 4
    for i, r in enumerate(rr):
        y = 6.63 + i * 0.242
        label(
            f,
            0.04,
            y,
            [
                "Marginal association",
                "Deviation from the group mean",
                "Controlling for the mean of all 11 groups",
                "Controlling for the mean of the other 10 groups",
            ][i],
            ink,
            7.95,
        )
        label(f, 0.67, y, f"{r[9]} of {r[4]}", ink, 8.05, True, "center")
        label(f, 0.873, y, number(r[8], 4), ink, 8)
    save(f, "S6", output, tiff)


def render(output: Path, tiff=False):
    for chart in [f1, f2, f3, f4, f5, s1, s2, s3, s4, s5, s6, s7, s8, s9]:
        chart(output, tiff)
