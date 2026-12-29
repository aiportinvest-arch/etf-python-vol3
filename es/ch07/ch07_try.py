"""Capítulo 7: reglas de reequilibrio y entrada de una vez frente a
escalonada.

Solo biblioteca estándar. Rendimientos mensuales sintéticos (semilla 7,
720 meses) para cuatro partidas [acciones EE. UU., acciones Corea,
bonos, efectivo], reescribiendo target, run, stats y entry del libro
original en el mismo orden y con los mismos costos (comisión y costo de
operación del 0.1% anual cada uno).
Argumentos: python ch07_try.py [ancho de banda] [costo]  (0.05 0.001)
"""

import math
import random
import sys

BAND = (
    float(sys.argv[1]) if len(sys.argv) > 1 else 0.05
)  # ancho (peso total en acciones)
COST = (
    float(sys.argv[2]) if len(sys.argv) > 2 else 0.001
)  # costo por unidad de rotación
FEE = 0.001  # comisión anual (no al efectivo)
METHODS = ["never", "monthly", "quarterly", "annual", "band"]
NAMES = {
    "never": "Nunca",
    "monthly": "Mensual",
    "quarterly": "Trimestral",
    "annual": "Anual",
    "band": "Banda",
    "band_each": "Banda c/u",
}
GAMMAS = [2, 3, 5, 8]
T = 720


# ---- 1. Rendimientos mensuales sintéticos: cuatro partidas -----------
def make_data(seed=7, T=T):
    rng = random.Random(seed)
    X, months = [], []
    for t in range(T):
        z1, z2, z3 = (
            rng.gauss(0, 1),
            rng.gauss(0, 1),
            rng.gauss(0, 1),
        )
        us = 0.0085 + 0.042 * z1
        if rng.random() < 0.01:  # desplome raro
            us += -0.12
        kr = 0.0075 + 0.060 * (
            0.55 * z1 + math.sqrt(1 - 0.55**2) * z2
        )
        bond = 0.0035 + 0.016 * (
            0.10 * z1 + math.sqrt(1 - 0.10**2) * z3
        )
        cash = max(0.0, 0.0028 + 0.0006 * rng.gauss(0, 1))
        X.append([us, kr, bond, cash])
        months.append(
            t % 12 + 1
        )  # número de mes, desde enero
    return X, months


# ---- 2. Pesos objetivo -----------------------------------------------
def target(e, mkt="us"):
    return (
        [e, 0.0, 1 - e, 0.0]
        if mkt == "us"
        else [0.7 * e, 0.3 * e, 1 - e, 0.0]
    )


# ---- 3. Correr mes a mes con una regla (run original) ----------------
def run(X, months, w_t, method, band=BAND, cost_rate=COST, fee=FEE):
    feev = [fee / 12, fee / 12, fee / 12, 0.0]
    w = list(w_t)
    out, turn, n_reb, eq_path = [], 0.0, 0, []
    for t in range(len(X)):
        g = [X[t][i] - feev[i] for i in range(4)]
        rp = sum(w[i] * g[i] for i in range(4))
        w = [w[i] * (1 + g[i]) / (1 + rp) for i in range(4)]
        m = months[t]
        eq_now, eq_tgt = w[0] + w[1], w_t[0] + w_t[1]
        reb = {
            "never": False,
            "monthly": True,
            "quarterly": m in (3, 6, 9, 12),
            "annual": m == 12,
            "band": abs(eq_now - eq_tgt) > band,
            "band_each": any(
                abs(w[i] - w_t[i]) > band for i in range(4)
            ),
        }[method]
        cost = 0.0
        if reb:
            to = sum(abs(w_t[i] - w[i]) for i in range(4))
            turn += to
            n_reb += 1
            cost = cost_rate * to
            w = list(w_t)
        out.append((1 + rp) * (1 - cost) - 1)
        eq_path.append(w[0] + w[1])
    return out, turn / (len(X) / 12), w[0] + w[1], n_reb, eq_path, w


# ---- 4. Desempeño (stats original) -----------------------------------
def stats(r):
    w, peak, mdd, longest, cur = 1.0, 1.0, 0.0, 0, 0
    for x in r:
        w *= 1 + x
        peak = max(peak, w)
        dd = w / peak - 1
        mdd = min(mdd, dd)
        cur = cur + 1 if dd < 0 else 0
        longest = max(longest, cur)
    n = len(r)
    mean = sum(r) / n
    sd = math.sqrt(sum((x - mean) ** 2 for x in r) / (n - 1))
    ce = {
        g: (
            (sum((1 + x) ** (1 - g) for x in r) / n)
            ** (1 / (1 - g))
        )
        ** 12
        - 1
        for g in GAMMAS
    }
    return {
        "cagr": w ** (12 / n) - 1,
        "vol": sd * math.sqrt(12),
        "mdd": mdd,
        "under": longest,
        "ce": ce,
    }


# ---- 5. De una vez frente a escalonada (entry original) --------------
def staged_value(seg, mseg, wt, k, cost_rate=COST, fee=FEE):
    feev = [fee / 12, fee / 12, fee / 12, 0.0]
    inv, cash = 0.0, 1.0
    w = list(wt)
    for t in range(len(seg)):
        if (
            t < k
        ):  # pasar 1/k del efectivo cada uno de los k meses
            inv += 1.0 / k
            cash -= 1.0 / k
        g = [seg[t][i] - feev[i] for i in range(4)]
        rp = sum(w[i] * g[i] for i in range(4))
        w = [w[i] * (1 + g[i]) / (1 + rp) for i in range(4)]
        inv *= 1 + rp
        cash *= 1 + seg[t][3]
        if mseg[t] == 12:
            to = sum(abs(wt[i] - w[i]) for i in range(4))
            inv *= 1 - cost_rate * to
            w = list(wt)
    return inv + cash


def lump_values(X, months, wt, horizon=120):
    vals = []
    for s in range(len(X) - horizon + 1):
        seg, mseg = X[s : s + horizon], months[s : s + horizon]
        r = run(seg, mseg, wt, "annual")[0]
        v = 1.0
        for x in r:
            v *= 1 + x
        vals.append(v)
    return vals


def entry(X, months, e, k, horizon=120, mkt="us", lumps=None):
    wt = target(e, mkt)
    lumps = lumps or lump_values(X, months, wt, horizon)
    diffs = []
    for s in range(len(X) - horizon + 1):
        staged = staged_value(
            X[s : s + horizon], months[s : s + horizon], wt, k
        )
        diffs.append((s, lumps[s] / staged - 1))
    return diffs


def median(xs):
    xs = sorted(xs)
    n = len(xs)
    return (
        xs[n // 2] if n % 2 else (xs[n // 2 - 1] + xs[n // 2]) / 2
    )


def summarize(diffs):
    d = [x for _, x in diffs]
    worst = min(diffs, key=lambda p: p[1])
    return {
        "n": len(d),
        "win": sum(x > 0 for x in d) / len(d),
        "med": median(d),
        "worst": worst[1],
        "worst_s": worst[0],
        "best": max(d),
    }


def main():
    sys.stdout.reconfigure(
        encoding="utf-8"
    )  # salida en UTF-8
    X, months = make_data()
    col = list(zip(*X))
    print(
        f"Ajustes: banda {BAND * 100:.0f} pp, costo {COST:.2%}/rotación 1,\n"
        f"comisión {FEE:.1%}/año, {T} meses, semilla 7"
    )
    for name, c in zip(
        ("Acciones EE. UU.", "Acciones Corea", "Bonos", "Efectivo"), col
    ):
        m = sum(c) / len(c)
        sd = math.sqrt(sum((x - m) ** 2 for x in c) / (len(c) - 1))
        print(
            f"  {name}: media {m * 12:.1%}/año (arit.), volatilidad {sd * math.sqrt(12):.1%}/año"
        )
    print()

    print(
        "[Tabla 1] Objetivo 60% acciones (cuenta en USD) | rend. | vol |\n"
        "caída máx. | más tiempo bajo el agua | rotación/año |\n"
        "reequilibrios | peso final en acciones | CE(g=3)"
    )
    w60 = target(0.6)
    for m in METHODS:
        r, turn, eq_end, n_reb, _, _ = run(X, months, w60, m)
        s = stats(r)
        print(
            f"  {NAMES[m]} | {s['cagr']:.2%} | {s['vol']:.1%} | {s['mdd']:.1%} | {s['under']} meses | "
            f"{turn:.1%} | {n_reb} | {eq_end:.1%} | {s['ce'][3]:.2%}"
        )
    print()

    print(
        "[Tabla 2] Por peso en acciones, nunca vs anual | rend. | vol |\n"
        "caída máx. | peso final en acciones | CE(g=2,3,5,8)"
    )
    for e in (1.0, 0.8, 0.6, 0.4):
        for m in ("never", "annual"):
            r, turn, eq_end, n_reb, _, _ = run(
                X, months, target(e), m
            )
            s = stats(r)
            ce = ", ".join(f"{s['ce'][g]:.2%}" for g in GAMMAS)
            print(
                f"  Acciones {e:.0%} {NAMES[m]} | {s['cagr']:.2%} | {s['vol']:.1%} | {s['mdd']:.1%} | {eq_end:.1%} | {ce}"
            )
    print()

    print(
        "[Tabla 3] ¿Se activa la banda? | objetivo | regla |\n"
        "reequilibrios | rotación/año | pesos finales (US,KR,bonos,efec.)"
    )
    for mkt, e, m in (
        ("us", 1.0, "band"),
        ("kr", 1.0, "band"),
        ("kr", 1.0, "band_each"),
        ("kr", 0.6, "band"),
        ("kr", 0.6, "band_each"),
    ):
        r, turn, eq_end, n_reb, _, w = run(
            X, months, target(e, mkt), m
        )
        lab = "KRW (US70:KR30)" if mkt == "kr" else "USD"
        print(
            f"  {lab} acciones {e:.0%} | {NAMES[m]} | {n_reb} | {turn:.1%} | "
            + ", ".join(f"{x:.1%}" for x in w)
        )
    print()

    print(
        "[Tabla 4] De una vez vs escalonada (ventanas de 10 años, USD)\n"
        "| acciones | escalonado | ventanas | gana de una vez |\n"
        "brecha mediana | peor arrepentimiento (mes de inicio) | mejor"
    )
    for e in (1.0, 0.6):
        lumps = lump_values(X, months, target(e))
        for k in (6, 12, 24):
            d = summarize(entry(X, months, e, k, lumps=lumps))
            print(
                f"  {e:.0%} | {k} meses | {d['n']} | {d['win']:.1%} | {d['med']:+.1%} | {d['worst']:+.1%}({d['worst_s']}) | {d['best']:+.1%}"
            )


if __name__ == "__main__":
    main()
