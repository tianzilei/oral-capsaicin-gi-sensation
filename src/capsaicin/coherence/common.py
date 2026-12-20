"""Numerical utilities for complete, aligned, participant-by-minute arrays."""

import numpy as np


def validate(rating, optical, heart_rate, month):
    """Accept prequalified, equally spaced ten-minute grids in shared row order."""
    y, x, h = (np.asarray(v, dtype=float) for v in (rating, optical, heart_rate))
    month = np.asarray(month)
    if month.ndim != 1 or month.dtype.kind not in "iu":
        raise ValueError("Supply one integer month stratum per participant")
    n = len(month)
    if y.shape != (n, 10) or h.shape != y.shape or x.shape != (n, 10, 2, 11):
        raise ValueError("Expected rating and HR (N,10), optical (N,10,2,11)")
    if not np.isfinite(y).all() or not np.isfinite(x).all() or np.isinf(h).any():
        raise ValueError(
            "Complete optical and rating grids required. Use NaN for missing HR."
        )
    if np.any((y < 0) | (y > 10)):
        raise ValueError("Ratings must be between 0 and 10")
    _, g = np.unique(month, return_inverse=True)
    g = g.ravel()
    if len(np.unique(g)) < 3 or np.min(np.bincount(g)) < 2:
        raise ValueError("Require three or more months with same-month peers")
    ok = np.isfinite(h).all(axis=1)
    strict = ok & (np.bincount(g[ok], minlength=len(np.unique(g)))[g] >= 2)
    if len(np.unique(g[strict])) < 3:
        raise ValueError("Need three or more HR months with same-month peers")
    return y, x, h, g, ok, strict


def tr(x, mode=0):
    """Center, detrend, or center adjacent changes on the complete minute grid."""
    if mode == 2:
        x = np.diff(x, axis=1)
    z = x - x.mean(1, keepdims=True)
    if mode == 1:
        t = np.arange(z.shape[1]) - (z.shape[1] - 1) / 2
        z = z - np.einsum("nt...,t,s->ns...", z, t, t) / (t @ t)
    return z


def groups(g):
    return [np.flatnonzero(g == i) for i in np.unique(g)]


def adjust(x, g):
    z = x.copy()
    for a in groups(g):
        z[a] -= x[a].mean(0)
    return z


def bootweight(g, B, rng, unique=False):
    w = np.zeros((B, len(g)))
    for a in groups(g):
        f = rng.multinomial(len(a), np.full(len(a), 1 / len(a)), size=B)
        if unique:
            if len(a) < 2:
                raise ValueError(
                    "Resampling distinct peers requires at least two participants"
                )
            while True:
                ii = f.max(1) == len(a)
                if not ii.any():
                    break
                f[ii] = rng.multinomial(
                    len(a), np.full(len(a), 1 / len(a)), size=ii.sum()
                )
        w[:, a] = f
    return w


def corr(x, y):
    return np.mean(x * y) / np.sqrt(np.mean(x * x) * np.mean(y * y))


modes = ["center", "detrend", "diff"]
hb = ["HbO", "HbR"]
