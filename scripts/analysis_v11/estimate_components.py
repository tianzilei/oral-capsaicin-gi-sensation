"""Compute participant-stratified trend contrasts and matched heart-rate effects.
Input CSV columns: person,month,minute,hbo,rating,hr. One complete 1..10 series per
person. For --strict, exclude a series with a rating after 10 or two adjacent zeros.
No subject-level data are exported. HR must be complete if --heart is supplied.
"""

import argparse, csv
from pathlib import Path
import numpy as np
from components import boot, split, moments, cor, estimate


def analyze(data, month, draws, seed, strict=False, heart=False):
    # Restore the caller's floating-point policy before yielding any rows.
    with np.errstate(divide="raise", invalid="raise", over="raise"):
        rows = list(_estimates(data, month, draws, seed, strict, heart))
    yield from rows


def _estimates(data, month, draws, seed, strict, heart):
    if not np.isfinite(data[:, :, :2]).all():
        raise ValueError("Incomplete optical or rating series")
    x = data.copy()
    g = month.copy()
    if strict:
        y = x[:, :, 1]
        use = ~(
            (y[:, :-1] == 10).any(1) | ((y[:, :-2] == 0) & (y[:, 1:-1] == 0)).any(1)
        )
        x, g = x[use], g[use]
    if heart and not np.isfinite(x).all():
        raise ValueError("Supply a matched complete HR subset")
    if not heart:
        x[:, :, 2] = 0
    if min(np.unique(g, return_counts=True)[1]) < 2:
        raise ValueError("Need 2 or more complete people in every included month")
    w = boot(g, draws, seed)
    if heart:
        results, _ = estimate(x, g, w)
    else:
        a, b = [cor(moments(z, g, w)[1]) for z in split(x)]
        results = {
            k: {"r": v}
            for k, v in [("trend", a), ("residual", b), ("difference", a - b)]
        }
    for k, obj in results.items():
        for metric, v in obj.items():
            if not np.isfinite(v).all():
                raise ValueError("Nonfinite estimate, check design")
            lo, hi = np.quantile(v[1:], [0.025, 0.975])
            yield dict(
                n=len(g),
                component=k,
                metric=metric,
                estimate=v[0],
                low=lo,
                high=hi,
                draws=draws,
                seed=seed,
            )


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("input", type=Path)
    p.add_argument("output", type=Path)
    p.add_argument("--strict", action="store_true")
    p.add_argument("--heart", action="store_true")
    p.add_argument("--seed", type=int, default=20261224)
    p.add_argument("--draws", type=int, default=19999)
    args = p.parse_args()
    with args.input.open(encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    people = {}
    for row in rows:
        if not row["person"] or not row["month"]:
            raise ValueError("Missing keys")
        people.setdefault(row["person"], []).append(row)
    raw = []
    months = []
    for name in sorted(people):
        obs = sorted(people[name], key=lambda r: int(r["minute"]))
        if [int(r["minute"]) for r in obs] != list(range(1, 11)) or len(
            {r["month"] for r in obs}
        ) != 1:
            raise ValueError("Check minute or month")
        months.append(obs[0]["month"])
        raw.append(
            [
                [float(r["hbo"]), float(r["rating"]), float(r.get("hr") or "nan")]
                for r in obs
            ]
        )
    res = list(
        analyze(
            np.array(raw),
            np.array(months),
            args.draws,
            args.seed,
            args.strict,
            args.heart,
        )
    )
    with args.output.open("x", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(res[0]))
        w.writeheader()
        w.writerows(res)


if __name__ == "__main__":
    main()
