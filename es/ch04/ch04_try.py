"""Capítulo 4, pruébelo: seguir el tema de moda (industrias ganadoras
recientes).

Sobre 49 industrias sintéticas en 100 años (1,200 meses desde 1926-07,
semilla 4) reescribe, solo con la biblioteca estándar, el flujo de
monthly_strategy, event_study, extreme_runs y nw_t del
ch04_theme_chasing.py original. Sin red ni archivos.

Uso:  python -I ch04_try.py [reversion] [trend]
      por defecto 0.025, 0.0045 (con argumentos se usan esos valores)
"""

import math
import random
import statistics
import sys

# ---- 1. supuestos (mismos valores, líneas 26-28 originales) -------
FEE, TC = 0.005, 0.001  # comisión del ETF temático 0.5% anual, 0.1% por cambio
HOLD, FORM, TOPN = [1, 12, 36, 60], [12, 36], [1, 3]
N_IND, T = 49, 1200  # 49 industrias, 100 años
EXTREME = 0.60  # marca de subida extrema (+60 puntos, ajustada a estos datos)

# fuerza del tirón de regreso
REVERT = float(sys.argv[1]) if len(sys.argv) > 1 else 0.025
# tamaño del choque de tendencia
TREND = float(sys.argv[2]) if len(sys.argv) > 2 else 0.0045


# ---- 2. datos sintéticos ------------------------------------------
def make_data(seed=4, revert=REVERT, trend=TREND):
    """Rendimientos mensuales (decimales): 1 mercado y 49 industrias.

    industria = beta x mercado + tendencia + choque propio
                - reversión x nivel relativo
    - la tendencia mu es AR(1) (0.92), dura unos meses
      -> momentum corto
    - el nivel relativo rel es el exceso log acumulado sobre el
      mercado; una industria muy adelantada es frenada
      -> reversión larga
    """
    rng = random.Random(seed)
    mkt = [0.008 + 0.045 * rng.gauss(0, 1) for _ in range(T)]
    beta = [0.7 + 0.6 * rng.random() for _ in range(N_IND)]
    ind = [[0.0] * N_IND for _ in range(T)]
    mu = [0.0] * N_IND
    rel = [0.0] * N_IND
    for t in range(T):
        for i in range(N_IND):
            mu[i] = 0.92 * mu[i] + trend * rng.gauss(0, 1)
            r = (
                beta[i] * (mkt[t] - 0.008)
                + 0.008
                + mu[i]
                + 0.050 * rng.gauss(0, 1)
                - revert * rel[i]
            )
            r = max(r, -0.95)
            ind[t][i] = r
            rel[i] += math.log1p(r) - math.log1p(mkt[t])
    return mkt, ind


def month_label(t):
    """t=0 -> 1926-07"""
    y, m = divmod(6 + t, 12)
    return 1926 + y, m + 1


# ---- 3. rendimiento de formación y estadística --------------------
def prefix_logs(ind):
    """log(1+r) acumulado por industria: tramos en O(1)."""
    cs = [[0.0] * N_IND]
    for row in ind:
        last = cs[-1]
        cs.append(
            [last[i] + math.log1p(row[i]) for i in range(N_IND)]
        )
    return cs


def formation(cs, t, F):
    """Rend. de F meses hasta fin del mes t; None si es corto."""
    if t + 1 < F:
        return None
    return [
        math.expm1(cs[t + 1][i] - cs[t + 1 - F][i])
        for i in range(N_IND)
    ]


def nw_t(x, lag):
    """t de Newey-West. Misma fórmula, líneas 56-63 originales
    (peso de Bartlett 1 - l/(lag+1))."""
    n = len(x)
    m = sum(x) / n
    e = [v - m for v in x]
    s = sum(v * v for v in e) / n
    for l in range(1, lag + 1):
        s += (
            2
            * (1 - l / (lag + 1))
            * sum(e[k] * e[k - l] for k in range(l, n))
            / n
        )
    return m / math.sqrt(s / n) if s > 0 else float("nan")


def plain_t(x):
    """t común (supone sin correlación), para comparar."""
    return statistics.mean(x) / (
        statistics.stdev(x) / math.sqrt(len(x))
    )


def top_bottom(f, N):
    order = sorted(range(N_IND), key=lambda i: f[i])
    return order[-N:], order[:N]


# ---- 4. cambiar a ganadoras cada mes (líneas 72-89 originales) ----
def monthly_strategy(mkt, ind, cs, F, N):
    """Por mes: (exceso sobre mercado, ganadoras, perdedoras, mdo.)."""
    out, prev = [], set()
    for t in range(T - 1):
        f = formation(cs, t, F)
        if f is None:
            continue
        top, bot = top_bottom(f, N)
        # parte cambiada
        to = len(set(top) ^ prev) / N if prev else 1.0
        prev = set(top)
        nxt = ind[t + 1]
        r_top = sum(nxt[i] for i in top) / N - FEE / 12 - TC * to
        r_bot = sum(nxt[i] for i in bot) / N - FEE / 12
        out.append(
            (r_top - mkt[t + 1], r_top, r_bot, mkt[t + 1], to)
        )
    return out


# ---- 5. comprar en diciembre, tener H meses (líneas 92-111) -------
def event_study(mkt, ind, cs, F, N, H):
    """Por evento: exceso acumulado sobre el mercado tras costos."""
    out = []
    for t in range(T):
        if month_label(t)[1] != 12 or t + H >= T:
            continue
        f = formation(cs, t, F)
        if f is None:
            continue
        top, _ = top_bottom(f, N)
        cum = (
            sum(
                math.exp(cs[t + 1 + H][i] - cs[t + 1][i])
                for i in top
            )
            / N
        )
        m = 1.0
        for k in range(t + 1, t + 1 + H):
            m *= 1 + mkt[k]
        cost = FEE * H / 12 + 2 * TC
        out.append(cum - cost - m)
    return out


# ---- 6. eventos de subida extrema (líneas 131-153) ----------------
def extreme_runs(mkt, ind, cs, thr=EXTREME):
    mcs = [0.0]
    for v in mkt:
        mcs.append(mcs[-1] + math.log1p(v))
    last, ev = {}, []
    for t in range(35, T):
        f = formation(cs, t, 36)
        m36 = math.expm1(mcs[t + 1] - mcs[t - 35])
        top = max(range(N_IND), key=lambda i: f[i])
        if f[top] - m36 >= thr:
            prev = last.get(top)
            if prev is None or t - prev > 12:
                row = {
                    "t": t,
                    "ind": top,
                    "run36": f[top],
                    "mkt36": m36,
                }
                for H in (36, 60):
                    if t + H < T:
                        g = math.exp(
                            cs[t + 1 + H][top] - cs[t + 1][top]
                        )
                        mm = math.exp(mcs[t + 1 + H] - mcs[t + 1])
                        row[f"x{H}"] = (
                            g - FEE * H / 12 - 2 * TC - mm
                        )
                ev.append(row)
            last[top] = t
    return ev


def summarise(x, periods_per_year, lag):
    """Media y mediana anualizadas, % ganado, t NW."""
    return {
        "n": len(x),
        "mean": statistics.mean(x) * periods_per_year,
        "median": statistics.median(x) * periods_per_year,
        "win": sum(v > 0 for v in x) / len(x),
        "t": nw_t(x, lag),
    }


def run_all(revert=REVERT, trend=TREND, seed=4, verbose=True):
    mkt, ind = make_data(seed, revert, trend)
    cs = prefix_logs(ind)
    rows = []
    for F in FORM:
        for H in HOLD:
            if H == 1:
                x = [
                    r[0]
                    for r in monthly_strategy(mkt, ind, cs, F, 3)
                ]
                s = summarise(x, 12, 12)
            else:
                ev = event_study(mkt, ind, cs, F, 3, H)
                # exceso acumulado / años de tenencia = por año
                x = [v / (H / 12) for v in ev]
                s = summarise(x, 1, max(1, H // 12))
            rows.append((F, H, s))
    ext = extreme_runs(mkt, ind, cs)
    return mkt, ind, cs, rows, ext


def main():
    mkt, ind, cs, rows, ext = run_all()
    print(
        f"49 industrias sintéticas, {T} meses, semilla 4, reversión "
        f"{REVERT}, tendencia {TREND}"
    )
    print(
        f"Rendimiento anual del mercado (aritmético) "
        f"{statistics.mean(mkt) * 12:+.1%}, volatilidad "
        f"{statistics.stdev(mkt) * math.sqrt(12):.1%}"
    )
    print()
    print(
        "[Tabla 1] 3 ganadoras, exceso sobre el mercado "
        "(anual, tras costos)"
    )
    print("Form. Ten.  Eventos    Media  Mediana   Gana    t NW")
    for F, H, s in rows:
        print(
            f"{F:>3}m {H:>3}m {s['n']:>7} {s['mean']:+8.1%} "
            f"{s['median']:+9.1%} {s['win']:>8.0%} {s['t']:6.1f}"
        )
    print()
    m1 = monthly_strategy(mkt, ind, cs, 12, 3)
    x = [r[0] for r in m1]
    print(
        "[Tabla 2] Formación 12 meses, cambio mensual en detalle"
    )
    print(
        f"  t común {plain_t(x):.2f}  /  "
        f"t de Newey-West (rezago 12) {nw_t(x, 12):.2f}"
    )
    print(
        f"  Parte media cambiada "
        f"{statistics.mean(r[4] for r in m1):.0%}  (costo mensual "
        f"{TC * statistics.mean(r[4] for r in m1) * 1e4:.1f}pb)"
    )
    spread = [r[1] - r[2] for r in m1]
    print(
        f"  Ganadoras - perdedoras al año "
        f"{statistics.mean(spread) * 12:+.1%}"
    )
    m1n = monthly_strategy(mkt, ind, cs, 12, 1)
    print(
        f"  Comprando solo 1 ganadora: al año "
        f"{statistics.mean(r[0] for r in m1n) * 12:+.1%}, "
        f"t NW {nw_t([r[0] for r in m1n], 12):.1f}"
    )
    ev60 = event_study(mkt, ind, cs, 12, 3, 60)
    print(
        f"  Form. 12m, tenencia 60m, {len(ev60)} eventos, exceso acumulado "
        f"a 5 años (puntos): media {statistics.mean(ev60):+.1%}, "
        f"mediana {statistics.median(ev60):+.1%}, "
        f"máx. {max(ev60):+.1%}, mín. {min(ev60):+.1%}"
    )
    print()
    x60 = [e["x60"] for e in ext if "x60" in e]
    x36 = [e["x36"] for e in ext if "x36" in e]
    print(
        f"[Tabla 3] Subidas extremas (+{EXTREME:.0%} o más sobre el "
        f"mercado en 3 años): {len(ext)} eventos"
    )
    print(
        f"  Siguientes 3 años, {len(x36)} eventos con datos: superan al "
        f"mercado {sum(v > 0 for v in x36) / len(x36):.1%}, "
        f"mediana {statistics.median(x36):+.1%}"
    )
    print(
        f"  Siguientes 5 años, {len(x60)} eventos con datos: superan al "
        f"mercado {sum(v > 0 for v in x60) / len(x60):.1%}, "
        f"mediana {statistics.median(x60):+.1%}, "
        f"media {statistics.mean(x60):+.1%}"
    )
    dec = {}
    for e in ext:
        y = month_label(e["t"])[0] // 10 * 10
        dec[y] = dec.get(y, 0) + 1
    print(
        "  Eventos por década: "
        + ", ".join(f"{k}s {v}" for k, v in sorted(dec.items()))
    )


if __name__ == "__main__":
    main()
