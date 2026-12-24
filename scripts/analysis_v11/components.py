"""Paired inference for two orthogonal time components. All arrays are participant x minute x [HbO, rating, HR]."""

import numpy as np


def split(z):
    assert z.shape[1:] == (10, 3) and np.isfinite(z).all()
    v = z - z.mean(1, keepdims=True)
    t = np.arange(10, dtype=float) - 4.5
    slope = np.einsum("nti,t->ni", v, t) / np.sqrt((t * t).sum())
    linear = slope[:, None, :] * t[None, :, None] / np.sqrt((t * t).sum())
    residual = v - linear
    np.testing.assert_allclose(
        np.einsum("nti,ntj->nij", linear, residual), 0, atol=1e-9
    )
    return linear, residual


def boot(g, B, seed):
    rng = np.random.default_rng(seed)
    w = np.ones((B + 1, len(g)), dtype="f8")
    for k in np.unique(g):
        ix = np.flatnonzero(g == k)
        w[1:, ix] = rng.multinomial(len(ix), np.full(len(ix), 1 / len(ix)), size=B)
    return w


def moments(z, g, w):
    # Retain the original factor n_m/(n_m-1) for the component correlations.
    # Use unweighted month-demeaned cross-products for the previously reported full association.
    S = np.zeros((len(w), 3, 3))
    P = np.zeros_like(S)
    for k in np.unique(g):
        ix = np.flatnonzero(g == k)
        u = z[ix]
        h = w[:, ix]
        n = h.sum(1)
        assert n.min() >= 2
        a = np.einsum("nti,ntj->nij", u, u)
        for j in range(0, len(h), 800):
            q = slice(j, j + 800)
            cross = np.einsum("wn,nij->wij", h[q], a)
            sums = np.einsum("wn,nti->wti", h[q], u)
            b = cross - np.einsum("wti,wtj->wij", sums, sums) / n[q, None, None]
            S[q] += b
            P[q] += b * (n[q] / (n[q] - 1))[:, None, None]
    return S, P


def cor(M, i=0, j=1):
    return M[:, i, j] / np.sqrt(M[:, i, i] * M[:, j, j])


def adjust(M):
    return M[:, :2, :2] - M[:, :2, 2:] * M[:, 2:, :2] / M[:, 2:, 2:]


def estimate(z, g, w):
    sL, pL = moments(split(z)[0], g, w)
    sR, pR = moments(split(z)[1], g, w)
    out = {}
    for key, C in [("trend", pL), ("residual", pR)]:
        r = cor(C)
        a = cor(C, 0, 2)
        b = cor(C, 1, 2)
        partial = cor(adjust(C))
        np.testing.assert_allclose(
            partial, (r - a * b) / np.sqrt((1 - a * a) * (1 - b * b)), atol=1e-10
        )
        out[key] = dict(
            before=r,
            after=partial,
            reduction=r - partial,
            hbo_hr=a,
            rating_hr=b,
            shared_projection=a * b,
            remaining_covariance=r - a * b,
        )
    out["difference"] = {
        k: out["trend"][k] - out["residual"][k]
        for k in ["before", "after", "reduction", "shared_projection"]
    }
    # Exact decomposition of total correlations: regress entire traces on entire HR,
    # then project the residualised signals onto the two orthogonal time spaces.
    C = sL + sR
    den0 = np.sqrt(C[:, 0, 0] * C[:, 1, 1])
    T = adjust(C)
    den1 = np.sqrt(T[:, 0, 0] * T[:, 1, 1])
    a = C[:, 0, 2] / C[:, 2, 2]
    b = C[:, 1, 2] / C[:, 2, 2]
    r = cor(C)
    p = cor(T)
    out["full_series"] = dict(before=r, after=p, reduction=r - p)
    for key, D in [("trend_term", sL), ("residual_term", sR)]:
        v = D[:, 0, 1] / den0
        u = (D[:, 0, 1] - a * D[:, 1, 2] - b * D[:, 0, 2] + a * b * D[:, 2, 2]) / den1
        out[key] = dict(before=v, after=u, reduction=v - u)
    for key in out["full_series"]:
        np.testing.assert_allclose(
            out["full_series"][key],
            out["trend_term"][key] + out["residual_term"][key],
            rtol=1e-10,
            atol=1e-12,
        )
    out["term_difference"] = {
        k: out["trend_term"][k] - out["residual_term"][k] for k in out["full_series"]
    }
    # Full multivariate vectorized regression checked independently at the point estimate.
    central = z - z.mean(1, keepdims=True)
    weighted = central.copy()
    for k in np.unique(g):
        use = g == k
        central[use] -= central[use].mean(0)
        weighted[use] = central[use] * np.sqrt(use.sum() / (use.sum() - 1))

    def residualize(x):
        a = x.reshape(-1, 3)
        q = a[:, 2, None]
        v = a[:, :2]
        return np.column_stack(
            [v - q * np.linalg.lstsq(q, v, rcond=None)[0], q]
        ).reshape(x.shape)

    def direct(x):
        x = x.reshape(-1, 3)
        return (x[:, 0] * x[:, 1]).sum() / np.sqrt(
            (x[:, 0] ** 2).sum() * (x[:, 1] ** 2).sum()
        )

    ck = []
    for key, x in zip(["trend", "residual"], split(weighted)):
        for lab, v in zip(["before", "after"], [x, residualize(x)]):
            ck.append(abs(out[key][lab][0] - direct(v)))
    for lab, x in zip(["before", "after"], [central, residualize(central)]):
        ck.append(abs(out["full_series"][lab][0] - direct(x)))
        den = np.sqrt(np.prod((x[:, :, :2] ** 2).sum((0, 1))))
        for name, sub in zip(["trend_term", "residual_term"], split(x)):
            ck.append(
                abs(out[name][lab][0] - (sub[:, :, 0] * sub[:, :, 1]).sum() / den)
            )
    assert max(ck) < 1.0e-10
    return out, max(ck)
