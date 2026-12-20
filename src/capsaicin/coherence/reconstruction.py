"""Held-out-month refits, training-only spatial ridge and within-month permutations."""

import numpy as np

from .common import bootweight, groups, modes, tr


def fit_batch(z, g, w, details=False):
    n, t, d = z.shape
    assert np.isfinite(z).all() and d in (2, 3) and np.all(w.sum(1) == n)
    b = len(w)
    k = 2 if d == 2 else 4
    tx = np.arange(t) - (t - 1) / 2
    tx = tx / np.linalg.norm(tx)
    cross = np.einsum("nti,ntj->nij", z, z).reshape(n, -1)
    out = np.zeros((b, k, 2))
    per = np.empty((n, k))
    for ix in groups(g):
        wt = w.copy()
        wt[:, ix] = 0
        nt = wt.sum(1)
        assert (nt > 0).all()
        mu = (wt @ z.reshape(n, -1)).reshape(b, t, d) / nt[:, None, None]
        m = (wt @ cross).reshape(b, d, d) - nt[:, None, None] * (
            mu.transpose(0, 2, 1) @ mu
        )
        a = np.zeros((b, d, k))
        a[:, 0] = 1
        a[:, 1, 1] = -m[:, 1, 0] / m[:, 1, 1]
        if d == 3:
            a[:, 2, 2] = -m[:, 2, 0] / m[:, 2, 2]
            a[:, 1:, 3] = -np.linalg.solve(m[:, 1:, 1:], m[:, 1:, :1])[:, :, 0]
        err = (z[ix][None] - mu[:, None]) @ a[:, None]
        loss = (err**2).mean(2)
        lin = np.einsum("bitk,t->bik", err, tx) ** 2 / t
        assert np.min(loss - lin) > -1e-10
        out[:, :, 0] += np.einsum("bi,bik->bk", w[:, ix], loss) / n
        out[:, :, 1] += np.einsum("bi,bik->bk", w[:, ix], lin) / n
        if details:
            per[ix] = loss[0]
    if details:
        return per
    return out


def interval(v):
    assert np.isfinite(v).all()
    return dict(
        point=v[0], low=np.quantile(v[1:], 0.025), high=np.quantile(v[1:], 0.975)
    )


def matched(y, x, h, g, ok, strict, seed, bootstrap):
    o = x[:, :, 0].mean(2)
    models = []
    effect = []
    wins = []
    contrast = []
    rng = np.random.default_rng(seed)
    for use_hr, index in [(False, np.ones(len(g), bool)), (True, ok), (True, strict)]:
        n = int(index.sum())
        months = g[index]
        m = len(set(months))
        labels = ["T", "O"] + (["H", "HO"] if use_hr else [])
        z = np.stack([y, o] + ([h] if use_hr else []), axis=2)[index]
        w = np.vstack([np.ones(n), bootweight(months, bootstrap, rng)])
        for mode in (0, 1):
            u = tr(z, mode)
            hd = dict(
                sample="imaging"
                if not use_hr
                else ("HR" if index is ok else "HR_peers"),
                n=n,
                months=m,
                mode=modes[mode],
                B=bootstrap,
            )
            s = np.vstack(
                [
                    fit_batch(u, months, weight)
                    for weight in np.array_split(w, (len(w) + 127) // 128)
                ]
            )
            per = fit_batch(u, months, w[:1], True)
            np.testing.assert_allclose(s[0, :, 0], per.mean(0))
            mse = s[:, :, 0]
            line = s[:, :, 1]
            if mode:
                assert np.max(line) < 1e-20
            for i, l in enumerate(labels):
                for metric, val in {
                    "MSE": mse[:, i],
                    "RMSE": np.sqrt(mse[:, i]),
                    **(
                        {
                            "linear_MSE": line[:, i],
                            "remainder_MSE": mse[:, i] - line[:, i],
                        }
                        if not mode
                        else {}
                    ),
                }.items():
                    models.append(dict(**hd, model=l, metric=metric, **interval(val)))
            for i, j in [(0, 1)] + ([(2, 3), (0, 2), (1, 3), (0, 3)] if use_hr else []):
                lab = labels[i] + "-" + labels[j]
                base = mse[:, i]
                a = base - mse[:, j]
                dl = line[:, i] - line[:, j]
                dr = a - dl
                stats = dict(
                    MSE_reduction=a,
                    RMSE_reduction=base**0.5 - mse[:, j] ** 0.5,
                    gain_pct=100 * a / base,
                )
                if not mode:
                    stats.update(
                        linear_gain_pp=100 * dl / base,
                        remainder_gain_pp=100 * dr / base,
                        linear_minus_remainder_pp=100 * (dl - dr) / base,
                    )
                for key, value in stats.items():
                    effect.append(
                        dict(**hd, comparison=lab, metric=key, **interval(value))
                    )
                pi = per[:, i]
                pj = per[:, j]
                v = np.sqrt(pi) - np.sqrt(pj)
                bm = sum(int(np.mean(pi[z0] - pj[z0]) > 1e-12) for z0 in groups(months))
                wins.append(
                    dict(
                        **hd,
                        comparison=lab,
                        improve=sum(pi - pj > 1e-12),
                        ties=sum(np.abs(pi - pj) <= 1e-12),
                        worse=sum(pi - pj < -1e-12),
                        months_improved=bm,
                        RMSE_delta_q25=np.quantile(v, 0.25),
                        RMSE_delta_median=np.median(v),
                        RMSE_delta_q75=np.quantile(v, 0.75),
                    )
                )
            if not use_hr:
                continue
            t, o1, hr, ho = mse.T
            d1 = t - o1
            d2 = hr - ho
            for key, v in dict(
                diff_MSE=d2 - d1,
                diff_pp_common_T=100 * (d2 - d1) / t,
                diff_pp_own=100 * (d2 / hr - d1 / t),
                after_HR_pp_common_T=100 * d2 / t,
            ).items():
                contrast.append(
                    dict(
                        **hd,
                        contrast="(H-HO)-(T-O)" if "diff" in key else "H-HO",
                        metric=key,
                        **interval(v),
                    )
                )
    return dict(cv_models=models, cv_gains=effect, cv_wins=wins, cv_hr_paired=contrast)


pen = np.r_[np.inf, 10.0 ** np.arange(2, -5, -1)]


def design(y, x, h, g, hr, mode):
    ok = np.isfinite(h).all(1) if hr else np.ones(len(g), bool)
    r = x.mean(-1, keepdims=True)
    # all predictors are functions of each participant's own signal; validation scores are only evaluated.
    z = np.concatenate(
        [
            h[:, :, None] if hr else x[:, :, 0, :0],
            r[..., 0],
            (x - r).reshape(len(g), 10, 22),
            y[:, :, None],
        ],
        axis=2,
    )
    return tr(z[ok], mode), np.unique(g[ok], return_inverse=True)[1].ravel()


def coeff(M, d):
    # Last column response. The first d covariates remain unpenalized.
    n = len(M)
    base = M[:, :d, :d]
    proj = np.linalg.solve(base, M[:, :d, d:])
    Q = M[:, d:, d:] - M[:, d:, :d] @ proj
    sd = np.sqrt(np.maximum(0, np.diagonal(Q[:, :-1, :-1], axis1=1, axis2=2)))
    sd[sd < 1e-12] = 1
    r = Q[:, :-1, -1] / sd
    G = Q[:, :-1, :-1] / sd[:, None, :] / sd[:, :, None]
    lam, U = np.linalg.eigh(G)
    rhs = (U.transpose(0, 2, 1) @ r[:, :, None]) / (
        np.maximum(0, lam[:, :, None]) + pen
    )
    w = (U @ rhs) / sd[:, :, None]
    # residual = Y - base beta - (spatial - base projection) w
    a = proj[:, :, -1:] - proj[:, :, :-1] @ w
    return np.concatenate([-a, -w, np.ones((n, 1, len(pen)))], axis=1)


def basic(M, d):
    b = np.zeros((len(M), M.shape[-1], d + 1))
    b[:, -1, :] = 1
    for i in range(1, d + 1):
        b[:, :i, i : i + 1] = -np.linalg.solve(M[:, :i, :i], M[:, :i, -1:])
    return b


def errs(z, g, w=None, inner=None):
    # Sufficient statistics recomputed from the current person multiplicities.
    if w is None:
        w = np.ones(len(g))
    d = z.shape[-1] - 23
    t = z.shape[1]
    ix = groups(g)
    n = len(ix)
    D = z.shape[-1]
    A = np.einsum("nti,ntj->nij", z, z)
    S = np.array([np.einsum("n,ntd->td", w[j], z[j]) for j in ix])
    Q = np.array([np.einsum("n,nij->ij", w[j], A[j]) for j in ix])
    counts = np.array([w[j].sum() for j in ix])
    if inner is None:
        ai, aj = np.triu_indices(n, 1)
        train = counts.sum() - counts[ai] - counts[aj]
        mu = (S.sum(0) - S[ai] - S[aj]) / train[:, None, None]
        M = (
            (Q.sum(0) - Q[ai] - Q[aj]) / train[:, None, None]
            - mu.transpose(0, 2, 1) @ mu
        ) / t
        B = coeff(M, d)
        loss = np.zeros((n, len(pen)))
        for o, v in [(ai, aj), (aj, ai)]:
            R = (
                Q[v]
                - mu.transpose(0, 2, 1) @ S[v]
                - S[v].transpose(0, 2, 1) @ mu
                + (mu.transpose(0, 2, 1) @ mu) * counts[v, None, None]
            )
            np.add.at(loss, o, ((R @ B) * B).sum(1))
    else:
        loss = np.zeros((n, len(pen)))
        for k, j in enumerate(ix):
            mask = g != k
            for val in groups(inner[k]):
                val = val[mask[val]]
                trn = mask.copy()
                trn[val] = False
                m = z[trn].mean(0)
                xx = (z[trn] - m).reshape(-1, D)
                coef = coeff((xx.T @ xx / (len(xx)))[None], d)[0]
                loss[k] += (((z[val] - m) @ coef) ** 2).sum((0, 1))
    best = loss.argmin(1)
    # Fitting all outer training sets
    N = counts.sum() - counts
    m = (S.sum(0) - S) / N[:, None, None]
    M = ((Q.sum(0) - Q) / N[:, None, None] - m.transpose(0, 2, 1) @ m) / t
    b = coeff(M, d)
    c = basic(M, d)
    assert np.allclose(c[:, :, -1], b[:, :, 0], atol=1e-9)
    co = np.concatenate([c, b[np.arange(n), :, best][:, :, None]], 2)
    mse = (((z - m[g]) @ co[g]) ** 2).mean(1)
    return mse, best


def stats(e, w):
    q = w @ e / w.sum()
    a = np.sqrt(q)
    rel = 100 * (1 - q[1:] / q[:-1])
    dr = a[:-1] - a[1:]
    win = w @ (e[:, 1:] < e[:, :-1] - 1e-12) / w.sum()
    return np.stack(
        [a[1:], dr, rel, 100 * (1 - q[1:] / q[0]), win, np.repeat(a[0], len(rel))], 1
    )


def null_one(z, g, B, rng):
    # Permutation within month leaves training mean rating for each minute and baseline loss unchanged.
    x = z[:, :, 0]
    y = z[:, :, -1]
    ix = groups(g)
    tx = np.array([x[g != k].mean(0) for k in range(len(ix))])
    ty = np.array([y[g != k].mean(0) for k in range(len(ix))])
    den = np.array([np.sum((x[g != k] - tx[k]) ** 2) for k in range(len(ix))])
    Nx = np.array([len(a) for a in ix])
    train_cross = (tx * ty).sum(1) * (len(g) - Nx)
    valid_offset = np.array(
        [
            np.sum((x[a] - tx[k]) * (y[a] - ty[k]) - x[a] * y[a])
            for k, a in enumerate(ix)
        ]
    )
    vv = np.array([np.sum((x[a] - tx[k]) ** 2) for k, a in enumerate(ix)])
    offset = np.sum((y - ty[g]) ** 2)
    out = np.zeros((B + 1, len(ix)))
    for k, a in enumerate(ix):
        m = x[a] @ y[a].T
        idx = np.arange(len(a))
        sh = rng.permuted(np.broadcast_to(idx, (B, len(a))), axis=1)
        out[0, k] = np.trace(m)
        out[1:, k] = m[idx, sh].sum(1)
    slope = (out.sum(1, keepdims=True) - out - train_cross) / den
    return (
        100
        * np.sum(2 * slope * (out + valid_offset) - slope * slope * vv, axis=1)
        / offset
    )


def extended(y, x, h, g0, seed, ridge_bootstrap, cv_permutations, repeats):
    """Refit spatial terms within every split and permute T versus O in the full sample."""
    runs = []
    foldlog = []
    null = []
    reps = []
    for hr in [False, True]:
        rng = np.random.default_rng(seed + 60 + int(hr))
        ii = ["time"] + (["HR"] if hr else []) + ["HbO", "both", "spatial"]
        for mode in [0, 1]:
            z, g = design(y, x, h, g0, hr, mode)
            w = np.ones(len(g))
            e, pars = errs(z, g)
            point = stats(e, w)
            if not hr:
                v = null_one(z, g, cv_permutations, np.random.default_rng(seed + 81))
                assert np.isclose(point[0, 2], v[0])
                exc = (v[1:] >= v[0] - 1e-10).sum()
                null.append(
                    dict(
                        mode=modes[mode],
                        n=len(g),
                        gain=v[0],
                        exceed=exc,
                        perms=len(v) - 1,
                        p=(1 + exc) / len(v),
                        null_q95=np.quantile(v[1:], 0.95),
                    )
                )
            if mode == 0:
                W = bootweight(g, ridge_bootstrap, rng)
            bm = np.array(
                [stats(errs(z, g, multiplicity)[0], multiplicity) for multiplicity in W]
            )
            if not np.isfinite(bm).all():
                raise ArithmeticError("Undefined nested refit")
            lo, hi = np.quantile(bm, [0.025, 0.975], axis=0)
            for j, k in enumerate(ii[1:]):
                r = dict(
                    sample="HR" if hr else "imaging",
                    n=len(g),
                    mode=modes[mode],
                    model=k,
                    previous=ii[j],
                    B=len(bm),
                    persons_improved=int(round(point[j, 4] * len(g))),
                    months_improved=sum(
                        int(e[a, j].mean() - e[a, j + 1].mean() > 1e-12)
                        for a in groups(g)
                    ),
                    spatial_infinite_lambda_folds=int(sum(pars == 0))
                    if k == "spatial"
                    else None,
                )
                for l, name in enumerate(
                    [
                        "rmse",
                        "rmse_reduction",
                        "gain",
                        "gain_vs_time",
                        "win_frac",
                        "baseline_rmse",
                    ]
                ):
                    r.update(
                        {
                            name: point[j, l],
                            name + "_low": lo[j, l],
                            name + "_high": hi[j, l],
                        }
                    )
                runs.append(r)
            # Fold summaries cover the imaging sample only.
            for k, a in enumerate(groups(g)):
                if hr or len(a) < 2:
                    continue
                for j, met in enumerate(ii[1:]):
                    foldlog.append(
                        dict(
                            sample_n=len(g),
                            mode=modes[mode],
                            month_index=k + 1,
                            n=len(a),
                            model=met,
                            gain=stats(e[a], w[a])[j, 2],
                            lambda_spatial=pen[pars[k]] if met == "spatial" else None,
                        )
                    )
            gr = np.random.default_rng(seed + 710 + int(hr))
            for u in range(repeats):
                r = gr.permutation(len(g)) % 5
                inner = [np.zeros(len(g), int) for k in range(5)]
                for k in range(5):
                    inner[k][r != k] = gr.permutation((r != k).sum()) % 4
                loss, _ = errs(z, r, inner=inner)
                s = stats(loss, w)
                for j, k in enumerate(ii[1:]):
                    reps.append(
                        dict(
                            sample="HR" if hr else "imaging",
                            n=len(g),
                            mode=modes[mode],
                            repeat=u + 1,
                            model=k,
                            gain=s[j, 2],
                            rmse=s[j, 0],
                        )
                    )
    i = np.argsort([a["p"] for a in null])
    null[i[0]]["holm"] = min(1, 2 * null[i[0]]["p"])
    null[i[1]]["holm"] = max(null[i[0]]["holm"], null[i[1]]["p"])
    return dict(cv_nested=runs, cv_permutation=null, cv_by_month=foldlog, cv_5fold=reps)
