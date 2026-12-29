"""Chapter 9, try it yourself: how much of a long-short premium is
left in a long-only product, and how many years it takes to know.

Standard library only. With synthetic data (random seed 9) it
 1) builds long-short and long-only (minus market) series per factor,
    deducts the fee and turnover cost of the original code, and runs
    summ (mean, t, months needed for t = 2);
 2) measures how far a few years of data can narrow the alpha of a
    product with 5% a year residual volatility;
 3) carries over ols_nw (Newey-West regression) and runs four
    synthetic factor ETFs through a six-factor regression.
Usage: python ch09_try.py [momentum turnover] [trading cost]
       (default 1.50 0.001)
"""

import math
import random
import sys

FEE = 0.0015
TC = float(sys.argv[2]) if len(sys.argv) > 2 else 0.001
TURN = {
    "value": 0.30,
    "size": 0.20,
    "profitability": 0.30,
    "momentum": 1.50,
    "lowvol": 0.50,
}
if len(sys.argv) > 1:
    TURN["momentum"] = float(sys.argv[1])
NAMES = {
    "value": "Value",
    "size": "Size",
    "profitability": "Profitability",
    "momentum": "Momentum",
    "lowvol": "Low volatility",
}
# long-short mean, long-short volatility, share that carries over\n# to long-only, market beta of the long-only portfolio
SPEC = {
    "value": (0.040, 0.11, 0.75, 1.05),
    "size": (0.020, 0.10, 0.80, 1.10),
    "profitability": (0.035, 0.08, 0.45, 0.95),
    "momentum": (0.090, 0.15, 0.50, 1.05),
    "lowvol": (0.020, 0.12, 0.30, 0.75),
}
MKT_MU, MKT_SD, RF = (
    0.06,
    0.15,
    0.003,
)  # market excess, market vol, rf
T = 757  # months, 1963-07..2026-07


# ---- 1. synthetic data -----------------------------------------------------------
def make_factors(seed=9, T=T, phi=0.10):
    rng = random.Random(seed)
    mkt = [
        MKT_MU / 12 + MKT_SD / math.sqrt(12) * rng.gauss(0, 1)
        for _ in range(T)
    ]
    ls, lo = {}, {}
    for f, (mu, sd, share, beta) in SPEC.items():
        x, prev = [], 0.0
        for t in range(T):
            prev = phi * prev + math.sqrt(1 - phi**2) * rng.gauss(
                0, 1
            )  # weak AR(1)
            x.append(mu / 12 + sd / math.sqrt(12) * prev)
        ls[f] = x
        # long-only - market = share of long-short\n        # + (beta-1) * market + own noise (2% a year)
        lo[f] = [
            share * x[t]
            + (beta - 1) * mkt[t]
            + 0.02 / math.sqrt(12) * rng.gauss(0, 1)
            for t in range(T)
        ]
    return mkt, ls, lo


# ---- 2. original summ and nw_t ----------------------------------------------------
def mean_sd(x):
    m = sum(x) / len(x)
    return m, math.sqrt(sum((v - m) ** 2 for v in x) / (len(x) - 1))


def nw_t(x, lag=12):
    n = len(x)
    m = sum(x) / n
    d = [v - m for v in x]
    s = sum(v * v for v in d) / n
    for k in range(1, lag + 1):
        w = 1 - k / (lag + 1)  # Bartlett weight
        s += 2 * w * sum(d[t] * d[t - k] for t in range(k, n)) / n
    return m / math.sqrt(s / n)


def summ(x, lag=12):
    m, sd = mean_sd(x)
    return {
        "ann_mean": m * 12,
        "t": m / (sd / math.sqrt(len(x))),
        "t_nw": nw_t(x, lag),
        "n": len(x),
        "months_for_t2": (2 * sd / m) ** 2 if m > 0 else None,
    }


def cost_month(f, fee=FEE, tc=TC, turn=None):
    turn = TURN if turn is None else turn
    return (fee + tc * turn[f]) / 12


# ---- 3. original ols_nw, on lists --------------------------------------
def inv(A):
    n = len(A)
    M = [
        row[:] + [1.0 if i == j else 0.0 for j in range(n)]
        for i, row in enumerate(A)
    ]
    for c in range(n):
        p = max(range(c, n), key=lambda r: abs(M[r][c]))
        M[c], M[p] = M[p], M[c]
        piv = M[c][c]
        M[c] = [v / piv for v in M[c]]
        for r in range(n):
            if r != c and M[r][c] != 0:
                k = M[r][c]
                M[r] = [a - k * b for a, b in zip(M[r], M[c])]
    return [row[n:] for row in M]


def matmul(A, B):
    return [
        [
            sum(A[i][k] * B[k][j] for k in range(len(B)))
            for j in range(len(B[0]))
        ]
        for i in range(len(A))
    ]


def ols_nw(y, X, lag=12):
    X = [[1.0] + list(row) for row in X]
    n, k = len(y), len(X[0])
    XtX = [
        [sum(X[t][i] * X[t][j] for t in range(n)) for j in range(k)]
        for i in range(k)
    ]
    Xty = [sum(X[t][i] * y[t] for t in range(n)) for i in range(k)]
    XtX_inv = inv(XtX)
    b = [
        sum(XtX_inv[i][j] * Xty[j] for j in range(k))
        for i in range(k)
    ]
    e = [
        y[t] - sum(X[t][i] * b[i] for i in range(k))
        for t in range(n)
    ]
    u = [[X[t][i] * e[t] for i in range(k)] for t in range(n)]
    S = [
        [
            sum(u[t][i] * u[t][j] for t in range(n)) / n
            for j in range(k)
        ]
        for i in range(k)
    ]
    for l in range(1, lag + 1):
        w = 1 - l / (lag + 1)
        G = [
            [
                sum(u[t][i] * u[t - l][j] for t in range(l, n)) / n
                for j in range(k)
            ]
            for i in range(k)
        ]
        S = [
            [S[i][j] + w * (G[i][j] + G[j][i]) for j in range(k)]
            for i in range(k)
        ]
    V = matmul(matmul(XtX_inv, S), XtX_inv)
    return b, [math.sqrt(n * V[i][i]) for i in range(k)]


# ---- 4. alpha interval width -------------------------------------------
def ci_halfwidth(years, resid_ann=0.05):
    n = years * 12
    return 1.96 * resid_ann / math.sqrt(12) / math.sqrt(n) * 12


def ci_sim(years, reps=400, resid_ann=0.05, seed=91):
    """Half the 2.5-97.5% spread of the annual alpha estimate\n    over reps one-factor regressions (true alpha 0)."""
    rng = random.Random(seed)
    n = years * 12
    est = []
    for _ in range(reps):
        x = [
            MKT_MU / 12 + MKT_SD / math.sqrt(12) * rng.gauss(0, 1)
            for _ in range(n)
        ]
        y = [
            0.9 * v + resid_ann / math.sqrt(12) * rng.gauss(0, 1)
            for v in x
        ]
        mx, my = sum(x) / n, sum(y) / n
        beta = sum((a - mx) * (c - my) for a, c in zip(x, y)) / sum(
            (a - mx) ** 2 for a in x
        )
        est.append((my - beta * mx) * 12)
    est.sort()
    return (est[int(0.975 * reps) - 1] - est[int(0.025 * reps)]) / 2


# ---- 5. four synthetic factor ETFs ------------------------------------------
FAC = ["Mkt-RF", "SMB", "HML", "RMW", "CMA", "Mom"]
FAC_MS = {
    "Mkt-RF": (0.06, 0.15),
    "SMB": (0.01, 0.10),
    "HML": (0.02, 0.10),
    "RMW": (0.03, 0.07),
    "CMA": (0.02, 0.07),
    "Mom": (0.05, 0.15),
}
# true annual alpha, loadings on the six factors (market,\n# size, value, profitability, investment, momentum), factor
ETFS = {
    "Value-type": (
        -0.004,
        [1.00, 0.10, 0.45, 0.05, 0.10, -0.15],
        "value",
    ),
    "Momentum-type": (
        -0.005,
        [1.00, -0.05, -0.10, 0.10, 0.00, 0.40],
        "momentum",
    ),
    "Quality-type": (
        -0.003,
        [0.98, -0.10, -0.05, 0.35, 0.05, 0.05],
        "profitability",
    ),
    "Low-vol-type": (
        -0.006,
        [0.73, -0.10, 0.15, 0.20, 0.25, 0.05],
        "lowvol",
    ),
}


def make_etf_panel(seed=19, n=176, resid_ann=0.05):
    rng = random.Random(seed)
    F = {
        k: [
            m / 12 + s / math.sqrt(12) * rng.gauss(0, 1)
            for _ in range(n)
        ]
        for k, (m, s) in FAC_MS.items()
    }
    X = [[F[k][t] for k in FAC] for t in range(n)]
    out = {}
    for name, (alpha, beta, f) in ETFS.items():
        prev, y, yp = 0.0, [], []
        for t in range(n):
            prev = 0.2 * prev + math.sqrt(1 - 0.04) * rng.gauss(
                0, 1
            )  # autocorrelated residual
            sys_part = sum(b * X[t][i] for i, b in enumerate(beta))
            y.append(
                alpha / 12
                + sys_part
                + resid_ann / math.sqrt(12) * prev
            )
            yp.append(
                sys_part
                + resid_ann / math.sqrt(12) * rng.gauss(0, 1)
            )  # paper long-only, same loadings, alpha 0
        out[name] = (y, yp, f)
    return X, F, out


def main():
    sys.stdout.reconfigure(encoding="utf-8")  # UTF-8 output
    print(
        f"Settings: fee {FEE:.2%} a year, trading cost {TC:.2%} per unit of turnover,\nturnover {TURN}, months {T}, seed 9"
    )
    mkt, ls, lo = make_factors()
    print()
    print(
        "[Table 1] factor | long-short (a year) | long-only minus market, after cost\n| retained | cost | t (simple) | t (Newey-West) | years to t=2 | t, last 10 yr"
    )
    for f in SPEC:
        net = [v - cost_month(f) for v in lo[f]]
        a, b = summ(ls[f]), summ(net)
        last = summ(net[-120:])
        keep = (
            f"{b['ann_mean'] / a['ann_mean']:.0%}"
            if a["ann_mean"] > 0
            else "long-short < 0"
        )
        need = (
            f"{b['months_for_t2'] / 12:.0f} yr"
            if b["months_for_t2"]
            else "negative: not computed"
        )
        print(
            f"  {NAMES[f]} | {a['ann_mean']:+.1%} | {b['ann_mean']:+.1%} | {keep} | {cost_month(f) * 12:.2%} | "
            f"{b['t']:.2f} | {b['t_nw']:.2f} | {need} | {last['t_nw']:.2f}"
        )
    print()
    print(
        "[Table 1-2] long-only minus market (after cost) on market excess return\n| factor | slope (beta-1) | intercept (a year) | retained, beta-adjusted"
    )
    for f in SPEC:
        net = [v - cost_month(f) for v in lo[f]]
        b, se = ols_nw(net, [[m] for m in mkt])
        lm = sum(ls[f]) / len(ls[f]) * 12
        print(
            f"  {NAMES[f]} | {b[1]:+.2f} | {b[0] * 12:+.1%} | {b[0] * 12 / lm:.0%}"
        )
    print()

    print(
        "[Table 2] data length | annual alpha 95% half-width, formula\n| simulation (400 runs)"
    )
    for y in (5, 13, 30, 60):
        print(
            f"  {y} yr | ±{ci_halfwidth(y) * 100:.1f}pp | ±{ci_sim(y) * 100:.1f}pp"
        )
    need = (
        1.96 * 0.05 / 0.003
    ) ** 2  # width = 1.96*vol/sqrt(years)
    print(f"  years needed for a half-width of ±0.3pp: {need:,.0f}")
    print()

    X, F, panel = make_etf_panel()
    print(
        "[Table 3] four synthetic factor ETFs (176 months), six-factor\nNewey-West regression | ETF | true alpha | estimated alpha | 95% interval\n| market beta | "
        "vs market, a year | paper long-only alpha, same regression"
    )
    mk = F["Mkt-RF"]
    for name, (y, yp, f) in panel.items():
        b, se = ols_nw(y, X)
        pb, pse = ols_nw(yp, X)
        lo_ci, hi_ci = (b[0] - 1.96 * se[0]) * 12, (
            b[0] + 1.96 * se[0]
        ) * 12
        diff = (sum(y) - sum(mk)) / len(y) * 12
        print(
            f"  {name} | {ETFS[name][0]:+.1%} | {b[0] * 12:+.2%} | [{lo_ci:+.1%}, {hi_ci:+.1%}] | {b[1]:.2f} | "
            f"{diff:+.1%} | {pb[0] * 12:+.2%} (±{1.96 * pse[0] * 12:.1%})"
        )


if __name__ == "__main__":
    main()
