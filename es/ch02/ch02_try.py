"""Capítulo 2, pruébelo: call cubierta sintética, un VIX inflado,
ajuste de k y prueba fuera de muestra, y retiros en la jubilación.

Solo biblioteca estándar. Crea un índice sintético (semilla 2, 440
meses) y fija una "volatilidad real" para cada mes.
Call cubierta "real" = vender calls valuadas con la volatilidad real
(el papel del índice de Cboe).
"VIX sintético" = volatilidad real x (1.25 + AMP*sin(t/70) + ruido).
El primer diseño usa este VIX tal cual.
Argumento: python ch02_try.py [AMP]   (por defecto 0.10; 0 significa
que la inflación no cambia con el tiempo)
"""

import math
import random
import sys

AMP = float(sys.argv[1]) if len(sys.argv) > 1 else 0.10
T, CAL = 440, 143  # meses; tramo de ajuste (143 = 1990-02..2001-12)
FEE_CC, FEE_IDX, OPT_COST = 0.0035, 0.001, 0.02
RF, Q = 0.03, 0.018  # tasa corta, dividendo (anual, fijos)
CAP, PASS = (
    0.01,
    0.015,
)  # tope mensual de reparto, umbral (brecha de rendimiento)
GRID_K = [round(0.50 + 0.05 * i, 2) for i in range(11)]


# ---- 1. call de Black-Scholes -------------------------------------
def ncdf(x):
    return 0.5 * (1 + math.erf(x / math.sqrt(2)))


def bs_call(S, K, T, r, q, s):
    d1 = (math.log(S / K) + (r - q + 0.5 * s * s) * T) / (
        s * math.sqrt(T)
    )
    d2 = d1 - s * math.sqrt(T)
    return S * math.exp(-q * T) * ncdf(d1) - K * math.exp(
        -r * T
    ) * ncdf(d2)


# ---- 2. mercado sintético: índice, vol. real, VIX inflado ---------
def make_market(amp=AMP, seed=2):
    rng = random.Random(seed)
    S, vol, vix = [100.0], [], []
    v = 0.16
    for t in range(T):
        v = min(
            max(
                0.16 + 0.75 * (v - 0.16) + rng.gauss(0, 0.035), 0.08
            ),
            0.70,
        )
        infl = 1.25 + amp * math.sin(t / 70) + rng.gauss(0, 0.04)
        vol.append(v)
        vix.append(v * infl)
        # rendimiento de precio esperado ~7.5% anual, sin dividendos
        mu = 0.075 / 12 - 0.5 * v * v / 12
        S.append(
            S[-1]
            * math.exp(mu + v / math.sqrt(12) * rng.gauss(0, 1))
        )
    return S, vol, vix


# ---- 3. un mes de call cubierta (misma fórmula que simulate) ------
def simulate(S, iv, m, c, fee=FEE_CC, cost=OPT_COST, skew=1.0):
    out = []
    for t in range(1, len(S)):
        S0, S1 = S[t - 1], S[t]
        K = S0 * (1 + m)
        C = bs_call(
            S0, K, 1 / 12, math.log1p(RF), Q, iv[t - 1] * skew
        )
        prem = c * C * (1 - cost)
        div = S0 * Q / 12
        r_cc = (
            S1
            - S0
            + div
            + prem * (1 + RF / 12)
            - c * max(S1 - K, 0)
        ) / S0 - fee / 12
        dist = (div + prem) / S0
        r_idx = (S1 - S0 + div) / S0 - FEE_IDX / 12
        out.append(
            {
                "r_cc": r_cc,
                "dist": dist,
                "r_price": r_cc - dist,
                "r_idx": r_idx,
            }
        )
    return out


def with_policy(rows, policy, cap=CAP):
    if policy != "capped":
        return rows
    return [
        {
            **o,
            "dist": min(o["dist"], cap),
            "r_price": o["r_cc"] - min(o["dist"], cap),
        }
        for o in rows
    ]


def cagr(rs):
    g = 1.0
    for x in rs:
        g *= 1 + x
    return g ** (12 / len(rs)) - 1


def capture(rows):
    up = [o for o in rows if o["r_idx"] > 0]
    dn = [o for o in rows if o["r_idx"] <= 0]
    m = lambda xs, k: sum(o[k] for o in xs) / len(xs)
    return (
        m(up, "r_cc") / m(up, "r_idx"),
        m(dn, "r_cc") / m(dn, "r_idx"),
    )


# ---- 4. ajustar k y probarlo fuera de muestra ---------------------
def diff(S, vix, vol, m, k, a, b):
    syn = [
        o["r_cc"] for o in simulate(S, vix, m, 1.0, 0.0, 0.0, k)
    ][a:b]
    act = [
        o["r_cc"] for o in simulate(S, vol, m, 1.0, 0.0, 0.0, 1.0)
    ][a:b]
    return cagr(syn) - cagr(act)


def calibrate(S, vol, vix):
    cal = {k: diff(S, vix, vol, 0.02, k, 0, CAL) for k in GRID_K}
    oos = {k: diff(S, vix, vol, 0.02, k, CAL, T) for k in GRID_K}
    k_star = min(GRID_K, key=lambda k: abs(cal[k]))
    return cal, oos, k_star


# ---- 5. tres jubilados: A gasta repartos, B vende índice por -----
# ----    el mismo dinero, C saca 4% de la suma inicial ------------
def retirement(rows, start, n=240, infl=0.025):
    a = b = c = 1.0
    for t in range(start, start + n):
        o = rows[t]
        pay = a * o["dist"]
        a = a * (1 + o["r_price"])
        b = max(b * (1 + o["r_idx"]) - pay, 0.0)
        c = max(c * (1 + o["r_idx"]) - 0.04 / 12, 0.0)
    real = (1 + infl) ** (-n / 12)
    return a * real, b * real, c * real


def median(xs):
    xs = sorted(xs)
    k = len(xs) // 2
    return xs[k] if len(xs) % 2 else (xs[k - 1] + xs[k]) / 2


def main():
    S, vol, vix = make_market()
    print(
        f"Datos: meses {T}, ajuste: primeros {CAL} meses, "
        f"vaivén de la inflación AMP={AMP}, umbral ±{PASS:.1%}"
    )
    print(
        f"Datos sintéticos: volatilidad real media {sum(vol) / T:.1%}, "
        f"VIX sintético medio {sum(vix) / T:.1%}, "
        f"VIX/real medio, ajuste "
        f"{sum(vix[t] / vol[t] for t in range(CAL)) / CAL:.3f}, "
        f"prueba "
        f"{sum(vix[t] / vol[t] for t in range(CAL, T)) / (T - CAL):.3f}"
    )
    print(
        f"Primer diseño (k=1.00), 2% OTM sintético - real = "
        f"{diff(S, vix, vol, 0.02, 1.0, 0, T):+.2%}/año (todo el tramo)"
    )
    print()
    cal, oos, k_star = calibrate(S, vol, vix)
    print("k | Brecha, ajuste | Brecha, prueba | Veredicto")
    for k in GRID_K:
        print(
            f"{k:.2f} | {cal[k]:+.2%} | {oos[k]:+.2%} "
            f"| {'pasa' if abs(oos[k]) <= PASS else 'falla'}"
        )
    print(f"k* elegido en el ajuste = {k_star:.2f}")
    atm = diff(S, vix, vol, 0.0, k_star, 0, T)
    print(
        f"k* probado en el dinero (ATM), todo el tramo: brecha {atm:+.2%} "
        f"-> {'pasa' if abs(atm) <= PASS else 'falla'}"
    )
    print()
    rows = with_policy(
        simulate(S, vix, 0.0, 1.0, skew=k_star), "capped"
    )
    raw = simulate(S, vix, 0.0, 1.0, skew=k_star)
    up, dn = capture(rows)
    print(
        "Concepto | Valor (k*, ATM, cobertura 100%, comisión 0.35%, "
        "costo de opción 2%)"
    )
    print(
        f"Rendimiento total del índice (anual) | "
        f"{cagr([o['r_idx'] for o in rows]):.1%}"
    )
    print(
        f"Rendimiento total call cubierta (anual) | "
        f"{cagr([o['r_cc'] for o in rows]):.1%}"
    )
    print(
        f"Tasa de reparto (todo repartido, anual) | "
        f"{sum(o['dist'] for o in raw) / len(raw) * 12:.1%}"
    )
    print(
        f"Tasa de reparto (tope 1%/mes, anual) | "
        f"{sum(o['dist'] for o in rows) / len(rows) * 12:.1%}"
    )
    print(
        f"Cambio del capital tras repartir (con tope, anual) | "
        f"{cagr([o['r_price'] for o in rows]):.1%}"
    )
    print(f"Captura al alza | {up:.0%}")
    print(f"Captura a la baja | {dn:.0%}")
    print()
    starts = list(range(0, T - 240 + 1, 12))
    res = [retirement(rows, s) for s in starts]
    print(
        f"20 años de jubilación ({len(starts)} inicios cada 12 meses, "
        f"real con inflación de 2.5%, suma inicial 1)"
    )
    print(
        f"A gasta los repartos: capital real restante, mediana "
        f"{median([x[0] for x in res]):.2f}, "
        f"mín. {min(x[0] for x in res):.2f}"
    )
    print(
        f"B vende índice por el mismo dinero: mediana "
        f"{median([x[1] for x in res]):.2f}, "
        f"mín. {min(x[1] for x in res):.2f}"
    )
    print(
        f"C saca 4% de la suma inicial del índice: mediana "
        f"{median([x[2] for x in res]):.2f}, "
        f"mín. {min(x[2] for x in res):.2f}"
    )
    print(
        f"Proporción de ventanas en que a B le queda más que a A = "
        f"{sum(x[1] > x[0] for x in res) / len(res):.0%}"
    )


if __name__ == "__main__":
    main()
