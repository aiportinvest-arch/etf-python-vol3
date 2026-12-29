"""Capítulo 11, pruébelo usted mismo: cuándo reducir (cuatro
reglas), ordenar un registro en vivo y el veredicto de etapa de un
registro prospectivo.

Solo biblioteca estándar. Tres partes:
  A. índice diario sintético (semilla 11): weights y backtest
     reescritos.
  B. siete registros en vivo sintéticos: rendimiento por periodo,
     referencia y cambios de ajustes de la función del registro.
  C. confidence_sequence y status de forward.py para una estrategia
     sintética con exceso mensual verdadero EDGE.
Uso: python ch11_try.py [EDGE] [ventana SMA] [costo]
     (predeterminado 0.004 10 0.001)
"""

import math
import random
import statistics
import sys

EDGE = (
    float(sys.argv[1]) if len(sys.argv) > 1 else 0.004
)  # C: exceso mensual verdadero
SMA_N = (
    int(sys.argv[2]) if len(sys.argv) > 2 else 10
)  # A: ventana de la media móvil
COST = (
    float(sys.argv[3]) if len(sys.argv) > 3 else 0.001
)  # A: costo por peso operado
RULES = ["sma10", "tsmom12", "voltarget", "ensemble"]
MONTHS, DAYS = 600, 21
PROMOTE_MONTHS, WATCH_MONTHS = 6, 3
ALPHA = 0.05


# ==== A. cuatro reglas =======================================
def make_daily(seed=11, months=MONTHS):
    """Rendimientos diarios sintéticos (volatilidad agrupada, bajas
    largas y raras) y rendimientos libres de riesgo mensuales."""
    rng = random.Random(seed)
    var, bear, out, rf = 0.01**2, False, [], []
    for m in range(months):
        rf.append(
            0.0028 + 0.0018 * math.sin(2 * math.pi * m / 180)
        )  # tasa mensual del efectivo
        for _ in range(DAYS):
            if bear:
                bear = rng.random() > 1 / (
                    21 * 10
                )  # baja: 10 meses en promedio
            else:
                bear = rng.random() < 1 / (
                    21 * 96
                )  # una vez cada 8 años
            mu = -0.0009 if bear else 0.00050
            r = mu + math.sqrt(var) * rng.gauss(0, 1)
            var = (
                0.0000015
                + 0.07 * r * r
                + 0.90 * var
                + (0.000003 if bear else 0.0)
            )
            out.append(max(r, -0.25))
    return out, rf


def monthly(daily, rf):
    tri, lvl, r, rv = [], 1.0, [], []
    for m in range(len(rf)):
        d = daily[m * DAYS : (m + 1) * DAYS]
        g = math.prod(1 + x for x in d) - 1
        lvl *= 1 + g
        tri.append(lvl)
        r.append(g)
        rv.append(
            statistics.stdev(d) * math.sqrt(252)
        )  # vol. 21 días, anualizada
    return {"tri": tri, "r": r, "rf": rf, "rv21": rv}


def weights(m, n_sma=SMA_N):
    T = len(m["r"])
    W = {k: [None] * T for k in RULES}
    for t in range(T):
        if t >= n_sma - 1:
            sma = statistics.mean(m["tri"][t - n_sma + 1 : t + 1])
            W["sma10"][t] = 1.0 if m["tri"][t] > sma else 0.0
        if t >= 12:
            dep12 = (
                math.prod(1 + x for x in m["rf"][t - 11 : t + 1])
                - 1
            )
            mom12 = m["tri"][t] / m["tri"][t - 12] - 1
            W["tsmom12"][t] = 1.0 if mom12 > dep12 else 0.0
        if t >= 35:  # expanding(min_periods=36)
            tgt = statistics.median(m["rv21"][: t + 1])
            W["voltarget"][t] = min(tgt / m["rv21"][t], 1.0)
        parts = [W[k][t] for k in RULES[:3]]
        W["ensemble"][t] = (
            statistics.mean(parts) if None not in parts else None
        )
    return W


def stats(r):
    w, peak, mdd, run, longest = 1.0, 1.0, 0.0, 0, 0
    for x in r:
        w *= 1 + x
        peak = max(peak, w)
        mdd = min(mdd, w / peak - 1)
        run = run + 1 if w < peak else 0
        longest = max(longest, run)
    return {
        "cagr": w ** (12 / len(r)) - 1,
        "mdd": mdd,
        "under": longest,
    }


def backtest(m, n_sma=SMA_N, cost=COST):
    W = weights(m, n_sma)
    W = {
        k: [None] + v[:-1] for k, v in W.items()
    }  # shift(1): peso de t, se usa en t+1
    start = next(
        t
        for t in range(len(m["r"]))
        if all(W[k][t] is not None for k in RULES)
    )
    r, rf = m["r"][start:], m["rf"][start:]
    T = len(r)
    out = {"months": T, "buy_hold": stats(r), "start": start}
    f3 = [None] * T  # índice menos efectivo, t..t+2
    for t in range(T - 2):
        f3[t] = math.prod(1 + x for x in r[t : t + 3]) - math.prod(
            1 + x for x in rf[t : t + 3]
        )
    for k in RULES:
        w = W[k][start:]
        dw = [0.0] + [w[t] - w[t - 1] for t in range(1, T)]
        rr = [
            w[t] * r[t] + (1 - w[t]) * rf[t] - abs(dw[t]) * cost
            for t in range(T)
        ]
        cut = [t for t in range(T) if dw[t] < -1e-9]
        rai = [t for t in range(T) if dw[t] > 1e-9]
        hit_cut = (
            sum(f3[t] is not None and f3[t] < 0 for t in cut)
            / len(cut)
            if cut
            else None
        )
        hit_rai = (
            sum(f3[t] is not None and f3[t] > 0 for t in rai)
            / len(rai)
            if rai
            else None
        )
        d = [a - b for a, b in zip(rr, r)]
        md, sd = statistics.mean(d), statistics.stdev(d)
        n2 = (
            (2 * sd / md) ** 2 if md != 0 else math.inf
        )  # meses para t=2
        out[k] = {
            **stats(rr),
            "switch": len(cut + rai) / (T / 12),
            "hit_cut": hit_cut,
            "hit_raise": hit_rai,
            "mdiff": md,
            "n2": n2,
            "avg_w": statistics.mean(w),
            "ret": rr,
        }
    out["hold_ret"] = r
    return out


# ==== B. registro en vivo ====================================
LIVE = [  # 7 registros sintéticos: precios, pesos,
# efectivo y un hash del criterio
    {
        "date": "D1",
        "prices": {
            "SPY": 500.0,
            "QQQ": 430.0,
            "KOSPI": 2600,
            "USD": 1.0,
            "KRW": 1.0,
        },
        "weights": {"SPY": 0.03, "QQQ": 0.01, "KOSPI": 0.01},
        "cash": {"USD": 0.60, "KRW": 0.35},
        "equity": 0.050,
        "basis": "a1",
    },
    {
        "date": "D2",
        "prices": {
            "SPY": 503.0,
            "QQQ": 434.0,
            "KOSPI": 2611,
            "USD": 1.0,
            "KRW": 1.0,
        },
        "weights": {"SPY": 0.03, "QQQ": 0.01, "KOSPI": 0.01},
        "cash": {"USD": 0.60, "KRW": 0.35},
        "equity": 0.050,
        "basis": "b2",
    },
    {
        "date": "D3",
        "prices": {
            "SPY": 507.5,
            "QQQ": 441.0,
            "KOSPI": 2598,
            "USD": 1.0,
            "KRW": 1.0,
        },
        "weights": {"SPY": 0.51, "QQQ": 0.17, "KOSPI": 0.174},
        "cash": {"USD": 0.10, "KRW": 0.046},
        "equity": 0.854,
        "basis": "c3",
    },
    {
        "date": "D4",
        "prices": {
            "SPY": 505.0,
            "QQQ": 436.5,
            "KOSPI": 2630,
            "USD": 1.0,
            "KRW": 1.0,
        },
        "weights": {"SPY": 0.51, "QQQ": 0.17, "KOSPI": 0.174},
        "cash": {"USD": 0.10, "KRW": 0.046},
        "equity": 0.854,
        "basis": "c4",
    },
    {
        "date": "D5",
        "prices": {
            "SPY": 499.0,
            "QQQ": 428.0,
            "KOSPI": 2615,
            "USD": 1.0,
            "KRW": 1.0,
        },
        "weights": {"SPY": 0.45, "QQQ": 0.15, "KOSPI": 0.15},
        "cash": {"USD": 0.15, "KRW": 0.10},
        "equity": 0.750,
        "basis": "d4",
    },
    {
        "date": "D6",
        "prices": {
            "SPY": 504.0,
            "QQQ": 437.0,
            "KOSPI": 2640,
            "USD": 1.0,
            "KRW": 1.0,
        },
        "weights": {"SPY": 0.45, "QQQ": 0.15, "KOSPI": 0.15},
        "cash": {"USD": 0.15, "KRW": 0.10},
        "equity": 0.750,
        "basis": "e5",
    },
    {
        "date": "D7",
        "prices": {
            "SPY": 509.0,
            "QQQ": 445.0,
            "KOSPI": 2652,
            "USD": 1.0,
            "KRW": 1.0,
        },
        "weights": {"SPY": 0.45, "QQQ": 0.15, "KOSPI": 0.15},
        "cash": {"USD": 0.15, "KRW": 0.10},
        "equity": 0.750,
        "basis": "f6",
    },
]


def live(rows):
    recs, changes = [], []
    for a, b in zip(rows[:-1], rows[1:]):
        g = {
            k: b["prices"][k] / a["prices"][k] - 1
            for k in ("SPY", "QQQ", "KOSPI", "USD", "KRW")
        }
        w = {
            **a["weights"],
            "USD": a["cash"].get("USD", 0),
            "KRW": a["cash"].get("KRW", 0),
        }
        rp = sum(w.get(k, 0) * g[k] for k in g)
        rb = 0.6 * g["SPY"] + 0.2 * g["QQQ"] + 0.2 * g["KOSPI"]
        recs.append((a["date"], b["date"], rp, rb, a["equity"]))
        if a["basis"] != b["basis"]:
            changes.append(
                (a["date"], b["date"], a["basis"], b["basis"])
            )
    return recs, changes


# ==== C. etapa del registro prospectivo ======================
def confidence_sequence(d, alpha=ALPHA):
    """Secuencia de confianza de mezcla normal (forward.py, líneas
    172-181): (media, inferior, superior) en cada punto."""
    t = len(d)
    sig, rows = [], []
    for k in range(1, t + 1):
        x = d[:k]
        sig.append(
            max(
                (
                    statistics.stdev(x)
                    if k > 1
                    else statistics.mean(abs(v) for v in d)
                ),
                1e-6,
            )
        )
    rho = statistics.median(sig) ** 2 * 12
    for k in range(1, t + 1):
        mean = statistics.mean(d[:k])
        v = k * sig[k - 1] ** 2
        rad = math.sqrt(
            2
            * (v + rho)
            / k**2
            * math.log(math.sqrt((v + rho) / rho) / alpha)
        )
        rows.append((mean, mean - rad, mean + rad))
    return rows


def status(strategy, spy):
    months = len(strategy)
    cum = (
        math.prod(1 + x for x in strategy)
        / math.prod(1 + x for x in spy)
        - 1
        if months
        else 0.0
    )
    active = [a - b for a, b in zip(strategy, spy)]
    lo = confidence_sequence(active)[-1][1] if months else None
    stage = (
        "promovida"
        if months >= PROMOTE_MONTHS and lo is not None and lo > 0
        else (
            "vigilancia"
            if months >= WATCH_MONTHS and cum > 0
            else "en espera"
        )
    )
    return months, cum, lo, stage


def forward_path(edge=EDGE, seed=8660, n=240):
    rng = random.Random(seed)
    spy = [rng.gauss(0.008, 0.045) for _ in range(n)]
    strat = [
        s + rng.gauss(edge, 0.02) for s in spy
    ]  # vol. del exceso 2%/mes
    return strat, spy


def first_promotion(strat, spy):
    for m in range(PROMOTE_MONTHS, len(strat) + 1):
        if status(strat[:m], spy[:m])[3] == "promovida":
            return m
    return None


def main():
    daily, rf = make_daily()
    m = monthly(daily, rf)
    bt = backtest(m)
    h = bt["buy_hold"]
    print(
        f"[A] índice sintético: {MONTHS} meses, ventana {SMA_N}, costo {COST:.1%}"
    )
    print(
        f"evaluados {bt['months']} meses (primeros {bt['start']} de arranque). Mantener: {h['cagr']:.1%} al año,\ncaída máxima {h['mdd']:.1%}, más tiempo bajo un máximo {h['under']} meses"
    )
    print(
        "regla | rend. - mantener | caída máxima | bajo máximo | acciones (media)\n| cambios al año | acierto al reducir | acierto al subir | tiempo a t=2"
    )
    for k in RULES:
        s = bt[k]
        yrs = s["n2"] / 12
        need = "más de 1000 años" if yrs > 1000 else f"{yrs:.0f} años"
        print(
            f"{k} | {(s['cagr'] - h['cagr']) * 100:+.1f}pp | {s['mdd']:.1%} | {s['under']} meses | {s['avg_w']:.0%} | {s['switch']:.1f} | "
            f"{s['hit_cut']:.0%} | {s['hit_raise']:.0%} | {need} (brecha mensual {s['mdiff'] * 100:+.3f}pp)"
        )
    print()
    recs, changes = live(LIVE)
    print(
        "[B] 7 registros en vivo sintéticos: periodo | cartera\n| referencia (60/20/20) | brecha | peso en acciones"
    )
    for a, b, rp, rb, eq in recs:
        print(
            f"{a}→{b} | {rp:+.2%} | {rb:+.2%} | {(rp - rb) * 100:+.2f}pp | {eq:.1%}"
        )
    cp = math.prod(1 + x[2] for x in recs) - 1
    cb = math.prod(1 + x[3] for x in recs) - 1
    print(
        f"acumulado: cartera {cp:+.2%}, referencia {cb:+.2%}, brecha {(cp - cb) * 100:+.2f}pp\n/ cambios de ajustes: {len(changes)}: "
        + ", ".join(f"{a}→{b}({x}→{y})" for a, b, x, y in changes)
    )
    print()
    strat, spy = forward_path()
    print(
        f"[C] estrategia sintética, exceso verdadero {EDGE:+.1%} al mes (semilla 8660),\npromoción desde {PROMOTE_MONTHS} meses, vigilancia desde {WATCH_MONTHS}, α={ALPHA}"
    )
    print(
        "meses | exceso acumulado | límite inferior (mensual) | etapa"
    )
    for n in (0, 2, 4, 6, 12, 24, 60, 120, 240):
        mo, cum, lo, st = status(strat[:n], spy[:n])
        print(
            f"{mo} | {cum:+.1%} | {'ninguno' if lo is None else f'{lo:+.2%}'} | {st}"
        )
    fp = first_promotion(strat, spy)
    print(
        f"primera promoción, mes: {fp if fp else 'ninguna en 240'}"
    )


if __name__ == "__main__":
    main()
