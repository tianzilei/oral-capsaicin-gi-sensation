"""Build the nine additional figures in a fresh directory."""

from pypdf import PdfWriter
from plots import (
    new,
    OUT,
    box,
    t,
    ln,
    panel,
    end,
    rows,
    one,
    arr,
    nums,
    fmt,
    ax,
    chart,
    gn,
    ci,
    forest,
    dot,
    ink,
    gray,
    blue,
    teal,
    red,
    grid,
    violet,
)
from reportlab.lib.utils import simpleSplit


def page(k, title, refs):
    global idx
    idx = k
    new("Supplement_" + str(k), 670)
    t(10, 24, "Figure S" + str(k) + ". " + title, 13, ink, True, "l", 489)
    t(10, 44, "Related to " + refs, 9, gray)
    ln(10, 55, 500, 55)


def finish(caption):
    y = 523
    ln(10, 500, 500, 500)
    for s in caption.split("\n"):
        for st in simpleSplit(s, "R", 10, 483):
            t(11, y, st, 10)
            y += 14
        y += 4
    assert y < 656, y
    t(500, 655, "S" + str(idx), 9, gray, False, "r")
    end()


page(1, "Rating availability after oral capsaicin", "Figure 1 and Table 1")
panel(85, "A", "Participants with an observed rating")
rr = rows("S2A1")
chart(
    40,
    106,
    454,
    136,
    arr(rr, "observed"),
    [0, 50, 100, 150, 200],
    nums(20),
    [teal] * 10 + [gray] * 10,
    "bar",
)
t(268, 276, "Minute after ingestion", 9, ink, False, "c")
panel(318, "B", "Mean rating among those observed (points)")
chart(40, 341, 454, 112, arr(rr, "mean"), [2.5, 3, 3.5, 4, 4.5], nums(20), blue)
t(268, 484, "Minute after ingestion", 9, ink, False, "c")
finish(
    "A. The 193 independent baselines yielded 3,056 ratings. Teal bars mark the first ten minutes. At minute 10, 185 participants still contributed ratings. At minute 20, 48 did.\nB. The denominator varies by minute. Staff reviewed a score of 10 or two consecutive zeros. E and T mark confirmed stops. Further ratings were retained when assessment continued (Table S6E). Later missing values were left blank. The late averages therefore describe those still responding. See Tables S1 and S2."
)
page(2, "Optical timing and the trend–residual contrast", "Figures 1 and 2")
panel(88, "A", "Matched windows at two time origins")
panel(291, "B", "First task marker as origin in the verified subset")
for j, (cap, co) in enumerate([("Recording onset", blue), ("First marker", teal)]):
    box(298 + j * 105, 100, 9, 9, co)
    t(312 + j * 105, 108, cap, 8.5)
for i, (q, name) in enumerate(
    [("S4A", "Any marker"), ("S4B", "Regular series"), ("S4C", "Verified subset")]
):
    y = 139 + 41 * i
    d = rows(q, Hb="HbO")[1:]
    t(10, y + 5, name + "  (n = " + d[-1]["n"] + ")", 9)
    for j, w in enumerate(d):
        z = y + j * 12 - 5
        w0 = float(w["r_difference"])
        box(160, z - 6, 760 * w0, 8, [blue, teal][j])
        t(165 + 760 * w0, z + 1, fmt(w0), 8.5)
ln(160, 123, 160, 241, gray)
t(307, 259, "Trend minus residual correlation for HbO", 9, ink, False, "c")
forest(
    329,
    [
        (hb + "  ·  n = 88", ci(one("S7D", signal=hb, rule="Task onset")), co)
        for hb, co in [("HbO", blue), ("HbR", gray)]
    ],
    (-0.3, 0.5),
    [-0.2, 0, 0.2, 0.4],
    "Trend minus residual",
    43,
)
finish(
    "A. Recording onset and first-marker estimates use the same people and eligible channels within each comparison. Ten successive task markers with gaps of 60 ± 2 s define a regular series. The final subset also passed the task-log timing checks. The subsets overlap.\nB. Pointwise intervals use 4,999 participant resamples within acquisition month. These comparisons change the origin of the optical windows. Heart rate timing was checked separately. See Tables S3, S4 and S7D."
)
page(3, "Optical eligibility and weighting", "Figure 2")
panel(87, "A", "Trend minus residual correlation for HbO")
forest(
    115,
    [
        (w["rule"] + "  (" + w["n"] + ")", ci(w), blue if i in (1, 3) else teal)
        for i, w in enumerate(rows("S7D", signal="HbO"))
    ],
    (-0.1, 0.5),
    [-0.1, 0, 0.1, 0.2, 0.3, 0.4, 0.5],
    "Analysis rule (n)",
    31,
    166,
    362,
)
finish(
    "Common channels met the coverage threshold for both hemoglobin signals in every minute. Equal regional weights gave each of the 11 regions the same weight. Matched estimates apply both rules to the same 136 participants. Each remaining row changes one aspect of eligibility, timing or processing.\nThe final three rows retain signal resets, impose additional optical quality checks or add one independently converted recording, respectively. Pointwise intervals use 4,999 within-month resamples. See Table S7D–E."
)
page(4, "Influence of minutes and acquisition months", "Figure 2")
panel(88, "A", "HbO contrast after omitting one minute")
panel(291, "B", "HbO contrast after omitting one month")
for y, vv in [
    (113, arr(rows("S6D1", feature="HbO")[1:11], "r_difference")),
    (314, arr(rows("S7B", Hb="HbO", scale="original"), "delta")),
]:
    chart(
        46, y, 442, 119, vv, [0.1, 0.125, 0.15, 0.175, 0.2, 0.225], nums(len(vv)), teal
    )
    yy = y + 119 - 119 * (gn("S5D2", "HbO", "r_L_minus_r_R")[0] - 0.1) / 0.125
    ln(46, yy, 488, yy, red, 1)
    t(
        264,
        y + 148,
        "Omitted " + ("minute" if y == 113 else "acquisition month index"),
        9,
        ink,
        False,
        "c",
    )
finish(
    "A. All 164 participants remain in each estimate. The remaining nine time points retain their original times.\nB. Each point removes all participants from the indicated month. The horizontal line in both panels marks the estimate from all observations (0.168). The vertical axis gives the trend correlation minus the residual correlation. See Tables S6D1 and S7B."
)
page(5, "Heart rate adjustment under different inclusion rules", "Figure 3")
for base_y, l, k, co in [(82, "A", "Trend", teal), (297, "B", "Residual", blue)]:
    panel(base_y, l, k + " correlation reduction")
    items = []
    for s, rule, lab in [
        ("B", "Primary", "Common channels"),
        ("A", "Primary", "Equal regions"),
        ("B", "Native only", "Native recordings"),
        ("B", "Strict timing", "Strict timing"),
        ("B", "95% RR coverage", "95% RR coverage"),
        ("B", "Cue alignment", "Cue alignment"),
        ("B", "Omit month 1", "Omit first month"),
    ]:
        w = one(
            "S12D" if rule == "Primary" else "S12E",
            sample=s,
            component=k,
            statistic="Reduction",
            rule=rule,
        )
        items.append((lab + "  (" + w["n"] + ")", ci(w), co))
    forest(
        base_y + 22,
        items,
        (-0.06, 0.19),
        [-0.05, 0, 0.05, 0.1, 0.15],
        "Before minus after (n)",
        20,
    )
finish(
    "A and B. Each estimate compares the same participants before and after adjusting both signals for the corresponding heart rate component. Positive values indicate weaker agreement after adjustment. Native-only estimates require at least two records per month. Strict timing also requires direct clock and marker checks. Cue alignment changes the windows of additional ECG exports only.\nIntervals use 19,999 paired draws for the first two rows and 4,999 for the others. The first month contained all additional records. See Table S12D–I."
)
page(6, "Pairing differences across optical channels", "Figures 2 and 4")
for j, (sig, co) in enumerate([("HbO", teal), ("HbR", blue)]):
    y = 87 + j * 209
    panel(y, "AB"[j], sig + " pairing difference D")
    chart(
        44,
        y + 22,
        450,
        126,
        arr(rows("S11D1", feature=sig), "delta"),
        [-0.2, -0.1, 0, 0.1, 0.2],
        [str(i) if i % 5 == 0 or i in (1, 42) else "" for i in nums(42)],
        co,
        "bar",
    )
    t(271, y + 179, "Channel number", 9, ink, False, "c")
finish(
    "A and B. Bars show the difference between the mean standardized product with the participant’s own ratings and the mean with other participants’ ratings in the same month. Positive values favor the participant’s own ratings. Each channel uses its eligible observations, so the contributing samples vary. These are descriptive contrasts, with channel assignments in Table S9 and sample sizes and optode checks in Table S11D."
)
page(7, "Regional associations before and after adjustment", "Figure 4")
names = [
    "Inferior frontal, opercular R",
    "Inferior frontal, triangular L",
    "Middle frontal L",
    "Middle frontal R",
    "Superior frontal L",
    "Superior frontal, medial L",
    "Superior frontal R",
    "Postcentral L",
    "Postcentral R",
    "Precentral L",
    "Precentral R",
]
regions = [
    w["region"]
    for w in rows(
        "S11A", adjust_hr="False", mode="center", method="marginal", feature="HbO"
    )
]
for j, (k, tt) in enumerate(
    [("marginal", "Marginal"), ("partial_other10", "Other regions held fixed")]
):
    x = 169 + j * 173
    panel(88, "AB"[j], tt, x - 11)
    X = lambda val: x + (val + 0.4) * 180
    for val in [-0.4, -0.2, 0, 0.2, 0.4]:
        xx = X(val)
        ln(xx, 111, xx, 445, gray if val == 0 else grid)
        t(xx, 457, ax(val), 8, gray, False, "c")
    for i, r in enumerate(regions):
        y = 125 + i * 30
        if j == 0:
            t(8, y + 2, names[i], 9, ink, False, "l", 143)
        for m, (signal, col) in enumerate([("HbO", teal), ("HbR", violet)]):
            w = one(
                "S11A",
                adjust_hr="False",
                mode="center",
                method=k,
                feature=signal,
                region=r,
            )
            p, l, u = ci(w, "r", "simlow", "simhigh")
            z = y + 9 * m - 5
            ln(X(l), z, X(u), z, col, 1.2)
            dot(X(p), z, col, 2.6)
dot(12, 479, teal)
t(21, 482, "HbO", 9)
dot(74, 479, violet)
t(83, 482, "HbR", 9)
t(325, 483, "Within-month correlation", 9, gray, False, "c")
finish(
    "A. Associations of each optical group with ratings in the 136 participants with full regional coverage in the primary sample. B. Partial correlations hold the mean of the other ten regions for that hemoglobin signal fixed. Both panels use participant-centered trajectories after subtracting the monthly mean at each minute.\nEach panel shows simultaneous 95% intervals across 22 estimates (4,999 resamples). L and R indicate left and right. Group labels describe the optical array. See Tables S9–S11."
)
page(8, "Similarity between rating and optical curve shapes", "Figures 2 and 4")
panel(88, "A", "Similarity by region (RV coefficient)")
for j, (sig, co) in enumerate([("HbO", teal), ("HbR", violet)]):
    x = 310 + 85 * j
    box(x, 103, 8, 8, co)
    t(x + 12, 111, sig, 8.5)
    for i, r in enumerate(regions):
        z = 138 + 20 * i
        w = one("S8B1", feature=sig + "__" + r)
        if j == 0:
            t(10, z + 3, names[i], 8.5)
        box(158, z - 7 + 8 * j, float(w["RV"]) * 3150, 6, co)
for i in range(6):
    t(158 + i * 63, 362, ax(i * 0.02), 8, gray, False, "c")
panel(389, "B", "Medial superior frontal HbO and the other ten groups (n = 136)")
for i, (key, lab) in enumerate(
    [
        ("raw", "G06"),
        ("others", "Other groups"),
        ("detrended", "Detrended G06"),
        ("difference", "Differenced G06"),
    ]
):
    z = 413 + 19 * i
    t(10, z, lab, 8.8)
    d0 = float(one("S8C", feature="HbO__" + regions[5], version=key)["RV"])
    box(158, z - 8, d0 * 3100, 8, teal)
    t(162 + d0 * 3100, z, fmt(d0), 8)
finish(
    "A. The RV coefficient compares the first two functional principal component scores for each signal with the scores for ratings. Each group uses available records. The coefficient is unsigned. B. The same 136 participants contribute to all four comparisons. The comparison for the other ten groups uses their average.\nThe similar RV values for the regional signal and the other groups limit anatomical interpretation. See Table S8 for permutation tests, multiplicity corrections and checks on score stability."
)
page(
    9,
    "Rating reconstruction under alternative validation schemes",
    "Figure 5 and Table 2",
)
panel(85, "A", "Participant-level fivefold validation")
vals = arr(rows("S14A", sample="imaging", mode="center", model="HbO"), "gain")
chart(
    45,
    112,
    440,
    120,
    vals,
    [-5, -3, -1, 0, 1, 3, 5],
    [str(i) if i == 1 or i % 5 == 0 else "" for i in nums(len(vals))],
    blue,
)
t(268, 263, "Repetition", 9, ink, False, "c")
panel(294, "B", "Held-out months under different optical summaries")
vals = arr(rows("S14B", model="HbO"), "pct_gain")
chart(
    45,
    321,
    440,
    119,
    vals,
    [0, 1, 2, 3, 4, 5, 6],
    ["Mean", "Median", "Capped", "Unit RMS"],
    teal,
    "bar",
)
t(268, 478, "Optical summary", 9, ink, False, "c")
for y0 in [105, 314]:
    t(14, y0, "%", 8, gray)
finish(
    "A. The same 164 participants were assigned to five folds in each of 30 repetitions. B. Each acquisition month was held out once under each averaging or scaling rule. RMS denotes root mean square.\nBoth axes show the percentage reduction in mean squared error for participant-centered ratings when HbO is added to a time-only model. The outcome is a concurrent rating from the same ten-minute interval. See Tables S13 and S14."
)
writer = PdfWriter()
for i in range(1, 10):
    writer.append(str(OUT / ("Supplement_" + str(i) + ".pdf")))
writer.write(str(OUT / "Document_S1.pdf"))
