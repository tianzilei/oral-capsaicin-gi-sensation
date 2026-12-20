"""Within-month linear and remainder alignment, paired scale contrasts and slope ranks."""

import numpy as np

from .common import bootweight, groups, hb


def project(z, t):
    assert (
        z.ndim == 3
        and np.isfinite(z).all()
        and z.shape[1] == len(t)
        and np.all(np.diff(t) > 0)
    )
    q = t - np.mean(t)
    q = q / np.linalg.norm(q)
    a = z - z.mean(1, keepdims=True)
    l = np.einsum("nte,t,s->nse", a, q, q)
    return a, l, a - l


def normalized(g, z, w, t):
    a, L, R = project(z, t)
    n, p, d = a.shape
    assert d == 2 and n == len(g) == w.shape[1] and (w >= 0).all()
    total = w @ np.sum(a * a, axis=1)

    def cov(x):
        sums = np.zeros((len(w), 2, 2))
        for j in groups(g):
            v = w[:, j]
            m = v.sum(1)
            if np.any(m < 2):
                raise ValueError("month lacking peers")
            M = (v @ x[j].reshape(len(j), -1)).reshape(-1, p, 2)
            outer = np.einsum("nti,ntj->nij", x[j], x[j])
            cov = (v @ outer.reshape(len(j), -1)).reshape(-1, 2, 2) - M.transpose(
                0, 2, 1
            ) @ M / m[:, None, None]
            sums += cov * (m / (m - 1))[:, None, None]
        return sums

    mats = [cov(L), cov(R)]
    full = mats[0] + mats[1]
    out = {}
    for key, F in zip(["linear", "remainder", "all"], mats + [full]):
        s = np.diagonal(F, axis1=1, axis2=2)
        with np.errstate(invalid="ignore", divide="ignore"):
            norm = np.sqrt(np.clip(s, 0, None) / total)
            energy = s / np.diagonal(full, axis1=1, axis2=2)
            cos = F[:, 0, 1] / np.sqrt(s[:, 0] * s[:, 1])
            ok = (norm > 1e-10).all(1) & (s > 0).all(1)
            cos[~ok] = np.nan
            Dk = F[:, 0, 1] / np.sqrt(total.prod(1))
        np.testing.assert_allclose((norm.prod(1) * cos)[ok], Dk[ok], atol=2e-12)
        assert (np.abs(cos[ok]) <= 1 + 1e-10).all()
        out[key] = dict(
            r=cos,
            D=Dk,
            Hb_energy=energy[:, 0],
            GI_energy=energy[:, 1],
            Hb_norm=norm[:, 0],
            GI_norm=norm[:, 1],
            norm_product=norm.prod(1),
        )
    return out


def subject_draws(g, count, seed):
    rng = np.random.default_rng(seed)
    draws = np.empty((count, len(g)), dtype=int)
    for j in groups(g):
        m = len(j)
        if m < 2:
            raise ValueError("Month lacking a comparison subject")
        w = rng.multinomial(m, np.full(m, 1 / m), size=count)
        draws[:, j] = np.repeat(
            j[None, :].repeat(count, axis=0).ravel(), w.ravel()
        ).reshape(count, m)
    assert np.all(g[draws] == g[None, :])
    return draws


def center_scale(z, eps, unit):
    if z.ndim != 3 or z.shape[2] != 2 or not np.isfinite(z).all():
        raise ValueError("Need two complete observed series")
    x = z - z.mean(axis=1, keepdims=True)
    rms = np.sqrt(np.mean(x**2, axis=1, keepdims=True))
    if unit:
        x = np.divide(x, rms, out=np.zeros_like(x), where=rms > eps)
    return x, (rms[:, 0, :] <= eps).sum(0)


def solve(x, g, t, draws, eps):
    if (
        len(g) != len(x)
        or len(t) != x.shape[1]
        or len(t) < 3
        or not np.isfinite(t).all()
        or not np.all(np.diff(t) > 0)
    ):
        raise ValueError("Incorrect subject/time alignment")
    if (
        draws.ndim != 2
        or draws.shape[1] != len(g)
        or not np.all(g[draws] == g[None, :])
    ):
        raise ValueError("Draws must stay within month")
    q = t - t.mean()
    q = q / np.linalg.norm(q)
    strata = groups(g)
    if min(map(len, strata)) < 2:
        raise ValueError("No peer")

    def batch(ix):
        # Explicit row expansion preserves repeated individuals, including within-month ties.
        z = x[ix]
        den = np.sqrt(np.einsum("bnti,bnti->bi", z, z))
        for j in strata:
            a = z[:, j]
            z[:, j] = (a - a.mean(axis=1, keepdims=True)) * np.sqrt(
                len(j) / (len(j) - 1)
            )
        coeff = np.einsum("bnti,t->bni", z, q)
        rem = z - coeff[:, :, None, :] * q[None, None, :, None]

        def cos(a):
            a = a.reshape(len(ix), -1, 2)
            dot = np.sum(a[:, :, 0] * a[:, :, 1], axis=1)
            norms = np.sqrt(np.sum(a * a, axis=1))
            ok = np.all((den > 0) & (norms > den * eps), axis=1)
            u = np.divide(dot, norms.prod(1), out=np.full(len(ix), np.nan), where=ok)
            if not np.all(np.abs(u[ok]) < 1 + 2e-12):
                raise ArithmeticError("cosine range")
            return u

        L, R = cos(coeff), cos(rem)
        return np.column_stack((L, R, L - R))

    return np.concatenate(
        [batch(draws[a : a + 150]) for a in range(0, len(draws), 150)]
    )


def pair(z, g, t, draws, cfg):
    # Within-person centering and scaling are fixed by that person's curve alone.
    x, n0 = center_scale(z, cfg["rms_epsilon"], False)
    u, _ = center_scale(z, cfg["rms_epsilon"], True)
    a = solve(x, g, t, draws, cfg["relative_norm_epsilon"])
    b = solve(u, g, t, draws, cfg["relative_norm_epsilon"])
    return dict(original=a, unit_rms=b, unit_minus_original=b - a), n0


def summary(values, cfg):
    pt = values[0]
    b = values[1:]
    ok = np.isfinite(b)
    limits = [np.nan, np.nan]
    if np.isfinite(pt) and ok.mean() >= cfg["min_valid_fraction"]:
        limits = np.quantile(b[ok], cfg["quantiles"], method="linear")
    return dict(
        estimate=pt, low=limits[0], high=limits[1], draws=len(b), valid=int(ok.sum())
    )


def slopes(z, t):
    time = np.asarray(t) - np.mean(t)
    return np.einsum("nt...,t->n...", z, time) / (time @ time)


def tau(z, g, W, rng, N):
    n = len(g)
    a = np.zeros((len(W), 2))
    sim = np.zeros((N, 2))
    for ix in groups(g):
        m = len(ix)
        assert m > 1
        i, j = np.triu_indices(m, 1)
        x = z[ix]
        delta = np.sign(np.round(x[:, None] - x[None], 12))
        signals = delta[i, j, 1:]
        v = W[:, ix]
        pairs = v[:, i] * v[:, j]
        assert (pairs.sum(1) > 0).all()
        a += m / n * (pairs @ (signals * delta[i, j, :1])) / pairs.sum(1, keepdims=True)
        for start in range(0, N, 1024):
            k = min(1024, N - start)
            p = rng.permuted(np.broadcast_to(np.arange(m), (k, m)), axis=1)
            sim[start : start + k] += (
                (m / n) * (delta[p[:, i], p[:, j], 0] @ signals) / len(i)
            )
    return a, sim


def rank(z, g, seed, bootstrap, permutations):
    rng = np.random.default_rng(seed)
    n = len(g)
    W = np.vstack([np.ones(n), bootweight(g, bootstrap, rng, True)])
    N = permutations
    obs, sim = tau(z, g, W, rng, N)
    cnt = (abs(sim) >= abs(obs[0]) - 1e-12).sum(0)
    p = (cnt + 1) / (N + 1)
    holm = np.maximum(p, min(1, 2 * min(p)))
    l, h = np.quantile(obs[1:], [0.025, 0.975], axis=0)
    return [
        dict(
            feature=k,
            n=n,
            tau_a=obs[0, j],
            low=l[j],
            high=h[j],
            B=len(W) - 1,
            perms=N,
            exceed=cnt[j],
            p=p[j],
            Holm=holm[j],
        )
        for j, k in enumerate(hb)
    ]
