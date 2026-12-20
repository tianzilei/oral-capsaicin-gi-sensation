"""Same-month own-minus-peer products, permutation tests and additive components."""

import numpy as np
from scipy.stats import false_discovery_control

from .common import adjust, bootweight, corr, groups, modes, tr


def sims(x, y, g, w=None):
    if np.mean(x * x) == 0 or np.mean(y * y) == 0:
        raise ValueError("Undefined pooled RMS")
    # Matrix of standardized curve products. Rows represent signals.
    a = x / np.sqrt(np.mean(x * x))
    b = y / np.sqrt(np.mean(y * y))
    M = a @ b.T / x.shape[1]
    own = M.diagonal()
    other = np.zeros(len(g))
    Z = np.zeros_like(M)
    variance = 0
    if w is not None:
        cf = w @ np.mean(a**2, axis=1)
        df = w @ np.mean(b**2, axis=1)
        den = np.sqrt(cf * df)
        res = w @ own
    for idx in groups(g):
        n = len(idx)
        if n < 2:
            raise ValueError("Each participant needs a same-month peer")
        t = M[np.ix_(idx, idx)]
        other[idx] = (t.sum(1) - t.diagonal()) / (n - 1)
        z = (t - t.mean(0) - t.mean(1)[:, None] + t.mean()) * n / (n - 1) / len(g)
        Z[np.ix_(idx, idx)] = z
        variance += (z * z).sum() / (n - 1)
        if w is not None:
            u = w[:, idx]
            res -= (u * ((u @ t.T) - t.diagonal() * u) / (n - u)).sum(1)
    eff = (own - other).mean()
    assert np.isclose(eff, np.trace(Z), atol=1e-12)
    point = dict(
        n=len(g),
        own=own.mean(),
        other=other.mean(),
        delta=eff,
        residual_r=corr(adjust(x, g), adjust(y, g)),
        permutation_sd=variance**0.5,
    )
    if w is not None:
        q = np.quantile(res / den, [0.025, 0.975])
        point.update(low=q[0], high=q[1])
    return point, Z


def family(xs, y, g, label, seed, bootstrap, permutations):
    rng = np.random.default_rng(seed)
    w = bootweight(g, bootstrap, rng, True)
    tests = []
    Z = []
    for mode in range(3):
        for k, x in xs.items():
            d, z = sims(tr(x, mode), tr(y, mode), g, w)
            tests.append(dict(sample=label, feature=k, mode=modes[mode], **d))
            Z.append(z)
    # A whole trajectory, never a minute, is moved in a permutation.
    M = np.stack(Z, axis=-1)
    sd = np.array([t["permutation_sd"] for t in tests])
    if not np.all(np.isfinite(sd) & (sd > 0)):
        raise ValueError("Undefined permutation SD")
    obs = np.abs([v["delta"] for v in tests]) / sd
    N = permutations
    cnt = np.zeros(len(Z), int)
    mx = cnt.copy()
    sm = np.zeros_like(sd)
    ss = sm.copy()
    for a in range(0, N, 1024):
        B = min(1024, N - a)
        u = np.zeros((B, len(Z)))
        for i in groups(g):
            pick = rng.permuted(np.broadcast_to(i, (B, len(i))), axis=1)
            u += M[i, pick].sum(1)
        v = np.abs(u) / sd
        cnt += (v >= obs - 1e-11).sum(0)
        mx += (v.max(1)[:, None] >= obs - 1e-11).sum(0)
        ss += (u * u).sum(0)
        sm += u.sum(0)
    p = (1 + cnt) / (N + 1)
    adj = false_discovery_control(p, method="by")
    for j, d in enumerate(tests):
        d.update(
            reps=N,
            exceed=cnt[j],
            p=p[j],
            BY=adj[j],
            maxT=(1 + mx[j]) / (1 + N),
            sim_sd=np.sqrt(ss[j] / N - (sm[j] / N) ** 2),
        )

    return tests


def splitD(x, y, g, W):
    def cov(a, b):
        M = a @ b.T / a.shape[1]
        s = W @ M.diagonal()
        for i in groups(g):
            m = M[np.ix_(i, i)]
            u = W[:, i]
            s -= (u * ((u @ m.T) - m.diagonal() * u) / (len(i) - u)).sum(1)
        return s

    def unit(x):
        s = np.sqrt((x * x).mean(1, keepdims=True))
        return np.divide(x, s, out=np.zeros_like(x), where=s > 1e-12)

    a = tr(x)
    b = tr(y)
    den = np.sqrt((W @ (a * a).mean(1)) * (W @ (b * b).mean(1)))
    l = a - tr(a, 1)
    k = b - tr(b, 1)
    z = cov(a, b) / den
    linear = cov(l, k) / den
    rest = cov(a - l, b - k) / den
    np.testing.assert_allclose(z, linear + rest, atol=1e-10)
    return dict(
        full=z,
        linear=linear,
        nonlinear=rest,
        linear_minus_nonlinear=linear - rest,
        direction_only=cov(unit(a), unit(b)) / len(g),
    )
