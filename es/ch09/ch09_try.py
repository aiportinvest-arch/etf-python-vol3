"""Capítulo 9, pruébelo usted mismo: cuánto de la prima long-short
queda en un producto long-only y cuántos años toma saberlo.

Solo biblioteca estándar. Con datos sintéticos (semilla 9)
 1) arma series long-short y long-only (menos mercado) por factor,
    descuenta la comisión y el costo de rotación del código original
    y ejecuta summ (media, t, meses necesarios para t = 2);
 2) mide hasta dónde unos años de datos estrechan el alfa de un
    producto con 5% al año de volatilidad residual;
 3) traslada ols_nw (regresión de Newey-West) y pasa cuatro ETF de
    factores sintéticos por una regresión de seis factores.
Uso: python ch09_try.py [rotación momentum] [costo de operar]
     (predeterminado 1.50 0.001)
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
    "value": "Valor",
    "size": "Tamaño",
    "profitability": "Rentabilidad",
    "momentum": "Momentum",
    "lowvol": "Baja volatilidad",
}
# media long-short, volatilidad long-short, parte que pasa a
# long-only, beta de mercado de la cartera long-only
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
)  # exceso y vol. de mercado, rf
T = 757  # meses, 1963-07..2026-07


# ---- 1. datos sintéticos ---------------------------------------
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
            )  # AR(1) débil
            x.append(mu / 12 + sd / math.sqrt(12) * prev)
        ls[f] = x
        # long-only - mercado = parte del long-short
        # + (beta-1) * mercado + ruido propio (2% al año)
        lo[f] = [
            share * x[t]
            + (beta - 1) * mkt[t]
            + 0.02 / math.sqrt(12) * rng.gauss(0, 1)
            for t in range(T)
        ]
    return mkt, ls, lo


# ---- 2. summ y nw_t originales ---------------------------------
def mean_sd(x):
    m = sum(x) / len(x)
    return m, math.sqrt(sum((v - m) ** 2 for v in x) / (len(x) - 1))


def nw_t(x, lag=12):
    n = len(x)
    m = sum(x) / n
    d = [v - m for v in x]
    s = sum(v * v for v in d) / n
    for k in range(1, lag + 1):
        w = 1 - k / (lag + 1)  # peso de Bartlett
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


# ---- 3. ols_nw original, con listas ----------------------------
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


# ---- 4. ancho del intervalo del alfa ---------------------------
def ci_halfwidth(years, resid_ann=0.05):
    n = years * 12
    return 1.96 * resid_ann / math.sqrt(12) / math.sqrt(n) * 12


def ci_sim(years, reps=400, resid_ann=0.05, seed=91):
    """Mitad de la dispersión 2.5-97.5% del alfa anual estimado
    en reps regresiones de un factor (alfa verdadero 0)."""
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


# ---- 5. cuatro ETF de factores sintéticos ----------------------
FAC = ["Mkt-RF", "SMB", "HML", "RMW", "CMA", "Mom"]
FAC_MS = {
    "Mkt-RF": (0.06, 0.15),
    "SMB": (0.01, 0.10),
    "HML": (0.02, 0.10),
    "RMW": (0.03, 0.07),
    "CMA": (0.02, 0.07),
    "Mom": (0.05, 0.15),
}
# alfa anual verdadero, cargas en los seis factores (mercado,
# tamaño, valor, rentabilidad, inversión, momentum), factor
ETFS = {
    "Tipo valor": (
        -0.004,
        [1.00, 0.10, 0.45, 0.05, 0.10, -0.15],
        "value",
    ),
    "Tipo momentum": (
        -0.005,
        [1.00, -0.05, -0.10, 0.10, 0.00, 0.40],
        "momentum",
    ),
    "Tipo calidad": (
        -0.003,
        [0.98, -0.10, -0.05, 0.35, 0.05, 0.05],
        "profitability",
    ),
    "Tipo baja volatilidad": (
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
            )  # residuo autocorrelado
            sys_part = sum(b * X[t][i] for i, b in enumerate(beta))
            y.append(
                alpha / 12
                + sys_part
                + resid_ann / math.sqrt(12) * prev
            )
            yp.append(
                sys_part
                + resid_ann / math.sqrt(12) * rng.gauss(0, 1)
            )  # long-only del paper, mismas cargas, alfa 0
        out[name] = (y, yp, f)
    return X, F, out


def main():
    sys.stdout.reconfigure(encoding="utf-8")  # salida UTF-8
    print(
        f"Parámetros: comisión {FEE:.2%} al año, costo de operar {TC:.2%} por unidad de rotación,\nrotación {TURN}, meses {T}, semilla 9"
    )
    mkt, ls, lo = make_factors()
    print()
    print(
        "[Tabla 1] factor | long-short (al año) | long-only menos mercado, con costos\n| retenido | costo | t (simple) | t (Newey-West) | años a t=2 | t, últ. 10 años"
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
            f"{b['months_for_t2'] / 12:.0f} años"
            if b["months_for_t2"]
            else "negativo: no se calcula"
        )
        print(
            f"  {NAMES[f]} | {a['ann_mean']:+.1%} | {b['ann_mean']:+.1%} | {keep} | {cost_month(f) * 12:.2%} | "
            f"{b['t']:.2f} | {b['t_nw']:.2f} | {need} | {last['t_nw']:.2f}"
        )
    print()
    print(
        "[Tabla 1-2] long-only menos mercado (con costos) sobre el exceso del mercado\n| factor | pendiente (beta-1) | intercepto (al año) | retenido, ajustado por beta"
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
        "[Tabla 2] largo de los datos | semiancho 95% del alfa anual, fórmula\n| simulación (400 corridas)"
    )
    for y in (5, 13, 30, 60):
        print(
            f"  {y} años | ±{ci_halfwidth(y) * 100:.1f}pp | ±{ci_sim(y) * 100:.1f}pp"
        )
    need = (
        1.96 * 0.05 / 0.003
    ) ** 2  # ancho = 1.96*vol/raíz(años)
    print(f"  años necesarios para un semiancho de ±0.3pp: {need:,.0f}")
    print()

    X, F, panel = make_etf_panel()
    print(
        "[Tabla 3] cuatro ETF de factores sintéticos (176 meses), regresión de\nseis factores, Newey-West | ETF | alfa verdadero | alfa estimado | intervalo 95%\n| beta de mercado | "
        "contra el mercado, al año | alfa long-only del paper, misma regresión"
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
