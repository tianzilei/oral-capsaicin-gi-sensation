"""Aggregate estimates for prequalified minute grids. No data discovery or storage."""

import platform
from importlib.metadata import version

import numpy as np

from . import pairing, reconstruction, spatial, temporal
from .common import bootweight, hb, validate


def _components(y, means, g, seed, base_seed, bootstrap):
    minutes = np.arange(1, 11, dtype=float)
    cfg = dict(
        rms_epsilon=1e-12,
        relative_norm_epsilon=1e-10,
        min_valid_fraction=0.99,
        quantiles=[0.025, 0.975],
    )
    # D requires distinct peers. The normalized component analysis uses expanded rows.
    weights = np.vstack(
        [
            np.ones(len(g)),
            bootweight(g, bootstrap, np.random.default_rng(base_seed + 1), True),
        ]
    )
    draws = np.vstack([np.arange(len(g)), temporal.subject_draws(g, bootstrap, seed)])
    splits = []
    components = []
    paired = []
    omissions = []
    for j, key in enumerate(hb):
        z = np.stack((means[:, :, j], y), axis=-1)
        splits.append(pairing.splitD(means[:, :, j], y, g, weights))
        parts = temporal.normalized(g, z, weights[:1], minutes)
        for name, row in parts.items():
            components.append(
                dict(
                    Hb=key,
                    component=name,
                    n=len(y),
                    D=row["D"][0],
                    r=row["r"][0],
                    Hb_norm=row["Hb_norm"][0],
                    GI_norm=row["GI_norm"][0],
                    norm_product=row["norm_product"][0],
                    Hb_energy_pct=100 * row["Hb_energy"][0],
                    GI_energy_pct=100 * row["GI_energy"][0],
                )
            )
        scales, _ = temporal.pair(z, g, minutes, draws, cfg)
        for scale, vals in scales.items():
            for index, metric in enumerate(("r_L", "r_R", "delta")):
                paired.append(
                    dict(
                        Hb=key,
                        n=len(y),
                        scale=scale,
                        metric=metric,
                        **temporal.summary(vals[:, index], cfg),
                    )
                )
        for month in np.unique(g):
            keep = g != month
            reduced, _ = temporal.pair(
                z[keep], g[keep], minutes, np.arange(keep.sum())[None, :], cfg
            )
            for scale, values in reduced.items():
                left, right, delta = values[0]
                omissions.append(
                    dict(
                        Hb=key,
                        omitted_month_index=month + 1,
                        omitted_n=sum(~keep),
                        n=sum(keep),
                        months=len(np.unique(g[keep])),
                        scale=scale,
                        r_L=left,
                        r_R=right,
                        delta=delta,
                        delta_change_vs_full=delta - scales[scale][0, 2],
                    )
                )
    splits.append({key: splits[0][key] - splits[1][key] for key in splits[0]})
    rows = []
    for key, result in zip([*hb, "HbO_minus_HbR"], splits):
        for part, samples in result.items():
            lo, hi = np.quantile(samples[1:], [0.025, 0.975])
            rows.append(
                dict(feature=key, component=part, estimate=samples[0], low=lo, high=hi)
            )
    return dict(
        linear_split=rows,
        G1_components=components,
        A1_paired=paired,
        A2_omit_month=omissions,
    )


def analyze(
    rating,
    optical,
    heart_rate,
    month,
    *,
    seed=20261219,
    base_seed=20261221,
    bootstrap=4999,
    permutations=99999,
    extended=False,
    ridge_bootstrap=1999,
    cv_permutations=9999,
    repeats=30,
):
    """Return aggregate rows and settings for the v10.01 estimators.

    The ten columns represent consecutive nominal minutes 1 through 10.
    Inputs must share participant order. Supply optical signals as
    N x 10 x 2 x 11 (HbO, HbR, then groups G01 to G11).
    Pass NaN for missing HR. Use only synthetic or authorized controlled inputs.
    """
    if not __debug__:
        raise RuntimeError("Numerical checks require Python assertions")
    settings = dict(
        seed=seed,
        base_seed=base_seed,
        bootstrap=bootstrap,
        permutations=permutations,
        extended=extended,
        ridge_bootstrap=ridge_bootstrap,
        cv_permutations=cv_permutations,
        repeats=repeats,
    )
    for key in (
        "bootstrap",
        "permutations",
        "ridge_bootstrap",
        "cv_permutations",
        "repeats",
    ):
        if not isinstance(settings[key], int) or settings[key] < 2:
            raise ValueError(f"At least two draws required for {key}")
    y, x, h, g, ok, strict = validate(rating, optical, heart_rate, month)
    means = x.mean(axis=3)
    signals = dict(zip(hb, means.transpose(2, 0, 1)))
    common = {key: v[strict] for key, v in signals.items()}
    common["HR"] = h[strict]
    tables = _components(y, means, g, seed, base_seed, bootstrap)
    tables["pairing"] = pairing.family(
        signals, y, g, "imaging", base_seed + 1, bootstrap, permutations
    )
    tables["pairing"] += pairing.family(
        common, y[strict], g[strict], "HR_peers", base_seed + 2, bootstrap, permutations
    )
    slopes = temporal.slopes(np.dstack([y, means]), np.arange(1, 11))
    tables["slope_rank"] = temporal.rank(slopes, g, seed, bootstrap, permutations)
    tables["matched_HR"] = spatial.hrmatch(y, x, h, g, base_seed, bootstrap)
    tables.update(reconstruction.matched(y, x, h, g, ok, strict, seed, bootstrap))
    if extended:
        names = [f"G{i:02d}" for i in range(1, 12)]
        tables.update(spatial.changes(y, x, g, names))
        tables.update(spatial.associate(y, x, h, g, names, base_seed, bootstrap))
        tables.update(
            reconstruction.extended(
                y, x, h, g, base_seed, ridge_bootstrap, cv_permutations, repeats
            )
        )
    return dict(
        parameters=settings,
        software=dict(
            python=platform.python_version(),
            numpy=np.__version__,
            scipy=version("scipy"),
        ),
        tables=tables,
    )
