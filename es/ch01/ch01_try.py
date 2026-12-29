"""Capítulo 1, pruébelo: aportación mensual (DCA), múltiplo final y
el peor punto del camino.

Solo biblioteca estándar. Crea rendimientos mensuales sintéticos
(semilla 1, 1,200 meses) y reescribe dca (sumas acumuladas), irr
(bisección), inside_stats (doble bucle) y dist del libro original.
Argumentos: python ch01_try.py [media] [prob. caída] [comisión]
(por defecto 0.0095 0.01 0.001)
"""

import math
import random
import statistics
import sys

# rendimiento medio mensual
MU = float(sys.argv[1]) if len(sys.argv) > 1 else 0.0095
# probabilidad de intercalar una caída fuerte, cada mes
P_CRASH = float(sys.argv[2]) if len(sys.argv) > 2 else 0.01
# comisión anual
FEE = float(sys.argv[3]) if len(sys.argv) > 3 else 0.001
SIGMA, CRASH, T = 0.042, -0.15, 1200


# ---- 1. rendimientos mensuales sintéticos -------------------------
def make_returns(mu=MU, p_crash=P_CRASH, seed=1, T=T):
    rng = random.Random(seed)
    r = []
    for _ in range(T):
        x = rng.gauss(mu, SIGMA)
        if rng.random() < p_crash:
            x += CRASH
        r.append(max(x, -0.95))
    return r


# ---- 2. sumas acumuladas (misma fórmula que dca del original) -----
def dca_fast(r, years, fee=FEE):
    x = [v - fee / 12 for v in r]
    n, T = years * 12, len(x)
    L = [0.0]
    for v in x:
        L.append(
            L[-1] + math.log1p(v)
        )  # L[t] = crecimiento log antes de t
    G = [math.exp(v) for v in L]
    C = [0.0]
    for t in range(T):
        C.append(C[-1] + 1 / G[t])  # C[t] = suma_{k<t} 1/G[k]
    out = []
    for s in range(T - n + 1):
        e = s + n
        value = G[e] * (C[e] - C[s])
        lump = math.exp((L[e] - L[s]) * 12 / n) - 1
        out.append((s, value / n, value, lump))
    return out


# ---- 3. bucle simple (para comprobar) -----------------------------
def dca_loop(r, years, s, fee=FEE):
    v = 0.0
    for i in range(years * 12):
        v = (v + 1) * (1 + r[s + i] - fee / 12)
    return v


# ---- 4. rendimiento de los aportes: 70 pasos de bisección ---------
def irr(value, n):
    lo, hi = -0.2, 0.2
    for _ in range(70):
        x = (lo + hi) / 2
        f = sum((1 + x) ** k for k in range(1, n + 1)) - value
        if f > 0:
            hi = x
        else:
            lo = x
    return (1 + (lo + hi) / 2) ** 12 - 1


# ---- 5. el peor punto del camino ----------------------------------
def path(r, years, s, fee=FEE):
    v, q = 0.0, []
    for i in range(years * 12):
        v = (v + 1) * (1 + r[s + i] - fee / 12)
        q.append(v / (i + 1))  # valor / aportado hasta aquí
    return q


def inside_stats(r, years, fee=FEE):
    n = years * 12
    worst, worst_s, longest, longest_s = math.inf, None, 0, None
    for s in range(len(r) - n + 1):
        mn, run, below = math.inf, 0, 0
        for q in path(r, years, s, fee):
            mn = min(mn, q)
            run = run + 1 if q < 1 else 0
            below = max(below, run)
        if mn < worst:
            worst, worst_s = mn, s
        if below > longest:
            longest, longest_s = below, s
    return worst, worst_s, longest, longest_s


def pct(xs, q):
    xs = sorted(xs)
    k = (len(xs) - 1) * q / 100
    f = math.floor(k)
    c = min(f + 1, len(xs) - 1)
    return xs[f] + (xs[c] - xs[f]) * (k - f)


def dist(rows, years, T):
    m = [row[1] for row in rows]
    return {
        "n": len(rows),
        "n_nonoverlap": T // (12 * years),
        "p5": pct(m, 5),
        "p50": pct(m, 50),
        "p95": pct(m, 95),
        "below": sum(v < 1 for v in m) / len(m),
    }


def main():
    r = make_returns()
    print(
        f"Datos: media mensual {MU:.4f}, desv. mensual {SIGMA}, "
        f"prob. de caída {P_CRASH}, caída {CRASH}, comisión {FEE:.3%}, "
        f"meses {T}"
    )
    print(
        f"Datos sintéticos: media anual {statistics.mean(r) * 12:.1%}, "
        f"volatilidad anual {statistics.pstdev(r) * math.sqrt(12):.1%}, "
        f"meses bajo -10%: {sum(v < -0.10 for v in r)}"
    )

    rows20 = dca_fast(r, 20)
    d0 = abs(rows20[0][2] - dca_loop(r, 20, 0))
    d1 = abs(rows20[-1][2] - dca_loop(r, 20, rows20[-1][0]))
    print(
        f"Control: sumas acumuladas vs bucle, diferencia "
        f"(primera ventana, última) = {d0:.2e}, {d1:.2e}"
    )
    print()
    print(
        "Plazo | Solapadas | No solapadas | Múltiplo 5% | Mediana "
        "| 95% | Bajo lo aportado | Mínimo del camino (inicio) "
        "| Tramo más largo debajo (inicio)"
    )
    for y in (10, 20, 30):
        rows = dca_fast(r, y)
        d = dist(rows, y, len(r))
        w, ws, lg, ls = inside_stats(r, y)
        print(
            f"{y} años | {d['n']} | {d['n_nonoverlap']} | {d['p5']:.2f} "
            f"| {d['p50']:.2f} | {d['p95']:.2f} | "
            f"{d['below']:.1%} | {w:.2f}({ws}) | {lg} meses({ls})"
        )
    print()
    srt = sorted(rows20, key=lambda row: row[1])
    print(
        "Ventana de 20 años | Mes inicial (n.º) | Múltiplo "
        "| TIR aportes (anual) | Pago único, mismo tramo (anual)"
    )
    for name, row in (
        ("Peor", srt[0]),
        ("Mediana", srt[len(srt) // 2]),
        ("Mejor", srt[-1]),
    ):
        print(
            f"{name} | {row[0]} | {row[1]:.2f} "
            f"| {irr(row[2], 240):.1%} | {row[3]:.1%}"
        )
    lump_win = sum(
        row[3] > irr(row[2], 240) for row in rows20[::12]
    ) / len(rows20[::12])
    print(
        f"Ventanas de 20 años ({len(rows20[::12])} de ellas, cada 12 meses): "
        f"pago único supera a la TIR de los aportes en {lump_win:.0%}"
    )
    worst = srt[0][0]
    print(
        f"Peor ventana, meses bajo -10% en los últimos 5 años = "
        f"{sum(v < -0.10 for v in r[worst + 180: worst + 240])}, "
        f"primeros 5 años = "
        f"{sum(v < -0.10 for v in r[worst: worst + 60])}"
    )


if __name__ == "__main__":
    main()
