"""Spatial variation, regional associations and matched heart-rate comparisons."""

import numpy as np

from .common import adjust, bootweight, corr, groups, hb, modes, tr
from .pairing import sims


def changes(y, x, g, names):
    rows = []
    pca = []
    loadings = []
    infos = []
    for k, key in enumerate(hb):
        for mode in [0, 1, 2]:
            a = tr(x[:, :, k], mode)
            b = tr(y, mode)
            overall = np.broadcast_to(a.mean(0), a.shape)
            indiv = adjust(a, g)
            batch = a - indiv - overall
            denom = (a * a).sum()
            parts = []
            for lab, z in [
                ("group", overall),
                ("month_within_group", batch),
                ("person_within_month", indiv),
            ]:
                meanpart = np.broadcast_to(z.mean(-1, keepdims=True), z.shape)
                specific = z - meanpart
                for tag, c in [
                    ("shared_mean", meanpart),
                    ("regional_contrast", specific),
                ]:
                    parts.append(c)
                    rows.append(
                        dict(
                            feature=key,
                            mode=modes[mode],
                            level=lab,
                            component=tag,
                            percent_total=100 * (c * c).sum() / denom,
                            percent_level=100 * (c * c).sum() / (z * z).sum(),
                        )
                    )
            assert np.allclose(sum(parts), a) and np.isclose(
                sum((v * v).sum() for v in parts), denom
            )
            # Signed share of rating--signal inner product before RMS normalization.
            w = a.mean(-1)
            res = adjust(w, g)
            r = adjust(b, g)
            gm = np.broadcast_to(w.mean(0), w.shape)
            sm = np.broadcast_to(b.mean(0), b.shape)
            total = np.sqrt(np.sum(w * w) * np.sum(b * b))
            contrib = (
                np.array(
                    [
                        np.sum(gm * sm),
                        np.sum((w - gm - res) * (b - sm - r)),
                        np.sum(res * r),
                    ]
                )
                / total
            )
            assert np.isclose(contrib.sum(), np.sum(w * b) / total)
            infos.append(
                dict(
                    feature=key,
                    mode=modes[mode],
                    group=contrib[0],
                    month=contrib[1],
                    individual=contrib[2],
                    own_standardized_product=contrib.sum(),
                    residual_r=corr(res, r),
                )
            )
            vv = indiv.reshape(-1, len(names))
            ev, U = np.linalg.eigh(vv.T @ vv)
            ev = ev[::-1]
            U = U[:, ::-1]
            for c in range(11):
                v = U[:, c]
                v *= 1 if v.sum() >= 0 else -1
                d = sims(a @ v, b, g)[0]
                pca.append(
                    dict(
                        feature=key,
                        mode=modes[mode],
                        pc=c + 1,
                        percent=100 * ev[c] / ev.sum(),
                        abs_cos_to_mean=v.sum() / np.sqrt(11),
                        min_loading=v.min(),
                        max_loading=v.max(),
                        D=d["delta"],
                        residual_r=d["residual_r"],
                    )
                )
                for j, rn in enumerate(names):
                    loadings.append(
                        dict(
                            feature=key,
                            mode=modes[mode],
                            pc=c + 1,
                            region=rn,
                            loading=v[j],
                        )
                    )
    return dict(
        ss_decomposition=rows,
        spatial_pca=pca,
        pca_weights=loadings,
        cross_product_parts=infos,
    )


def covs(z, g, W):
    # Sum of cross products after subtracting the month-specific minute mean.
    B, N = W.shape
    d = z.shape[-1]
    raw = (W @ np.einsum("ntd,ntj->ndj", z, z).reshape(N, -1)).reshape(B, d, d)
    for ix in groups(g):
        q = W[:, ix]
        u = (q @ z[ix].reshape(len(ix), -1)).reshape(B, -1, d)
        raw -= u.transpose(0, 2, 1) @ u / q.sum(1)[:, None, None]
    return raw


def conditional(M):
    # All ROI signals are treated symmetrically. Two legitimate nuisance choices are tabulated.
    vx = np.diagonal(M[:, 1:, 1:], axis1=1, axis2=2)
    vy = M[:, 0, 0:1]
    xy = M[:, 0, 1:]
    xg = M[:, 1:, 1:].mean(-1)
    gg = xg.mean(-1, keepdims=True)
    yg = xy.mean(-1, keepdims=True)

    def partial(xg, yg, gg):
        return (xy - xg * yg / gg) / np.sqrt((vx - xg * xg / gg) * (vy - yg * yg / gg))

    return dict(
        marginal=xy / np.sqrt(vx * vy),
        contrast=(xy - yg) / np.sqrt((vx - 2 * xg + gg) * vy),
        partial_all=partial(xg, yg, gg),
        partial_other10=partial(11 * xg - vx, 11 * yg - xy, 121 * gg - 22 * xg + vx),
        shared=yg / np.sqrt(gg * vy),
    )


def associate(y, x, h, g, names, seed, bootstrap):
    rows = []
    tests = []
    agg = []
    for j, hr in enumerate([False, True]):
        ok = np.isfinite(h).all(1) if hr else np.ones(len(y), bool)
        group = g[ok]
        n = ok.sum()
        B = bootstrap
        W = np.vstack(
            [np.ones(n), bootweight(group, B, np.random.default_rng(seed + 33 + j))]
        )
        for mode in range(3):
            mats = []
            for k in range(2):
                z = np.concatenate(
                    [
                        y[ok, :, None],
                        x[ok, :, k],
                        h[ok, :, None] if hr else x[ok, :, k, :0],
                    ],
                    axis=-1,
                )
                G = covs(tr(z, mode), group, W)
                if hr:
                    G = (
                        G[:, :-1, :-1]
                        - G[:, :-1, -1:] @ G[:, -1:, :-1] / G[:, -1:, -1:]
                    )
                mats.append(conditional(G))
            for meth in mats[0]:
                M = np.hstack([v[meth] for v in mats])
                assert np.isfinite(M).all()
                est = M[0]
                bt = M[1:]
                low, high = np.quantile(bt, [0.025, 0.975], axis=0)
                head = dict(n=n, adjust_hr=hr, mode=modes[mode], method=meth)
                if meth == "shared":
                    for k in [0, 1]:
                        agg.append(
                            dict(
                                **head,
                                feature=hb[k],
                                r=est[k],
                                low=low[k],
                                high=high[k],
                            )
                        )
                    continue
                se = bt.std(0, ddof=1)
                maxima = np.max(np.abs((bt - est) / se), axis=1)
                crit = np.quantile(maxima, 0.95)
                score = np.abs(est / se)
                tests.append(
                    dict(
                        **head,
                        k=22,
                        B=B,
                        maxT=score.max(),
                        max_critical=crit,
                        joint_p=(1 + (maxima >= score.max()).sum()) / (B + 1),
                        n_exclude0=(score > crit).sum(),
                    )
                )
                for i, name in enumerate(names * 2):
                    rows.append(
                        dict(
                            **head,
                            feature=hb[i // 11],
                            region=name,
                            r=est[i],
                            low=low[i],
                            high=high[i],
                            simlow=est[i] - crit * se[i],
                            simhigh=est[i] + crit * se[i],
                            p_max=(1 + (maxima >= score[i]).sum()) / (B + 1),
                        )
                    )
    return dict(
        regional_correlations=rows, regional_omnibus=tests, shared_correlations=agg
    )


def hrmatch(y, x, h, g, seed, bootstrap):
    ok = np.isfinite(h).all(1)
    g = g[ok]
    q = x[ok].mean(3)
    w = np.vstack(
        [np.ones(len(g)), bootweight(g, bootstrap, np.random.default_rng(seed + 34))]
    )
    hr = []
    for mode in range(3):
        for k, key in enumerate(hb):
            zz = np.stack([y[ok], q[:, :, k], h[ok]], axis=2)
            z = tr(zz, mode)
            a = covs(z, g, w)
            b = a[:, :2, :2] - a[:, :2, 2:] @ a[:, 2:, :2] / a[:, 2:, 2:]
            rr = lambda v: v[:, 0, 1] / np.sqrt(v[:, 0, 0] * v[:, 1, 1])
            for name, val in [
                ("before", rr(a)),
                ("after", rr(b)),
                ("change", rr(b) - rr(a)),
            ]:
                ql, qh = np.quantile(val[1:], [0.025, 0.975])
                hr.append(
                    dict(
                        feature=key,
                        n=len(g),
                        mode=modes[mode],
                        adjustment=name,
                        r=val[0],
                        low=ql,
                        high=qh,
                    )
                )
    return hr
