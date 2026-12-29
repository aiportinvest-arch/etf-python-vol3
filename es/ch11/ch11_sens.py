"""Capítulo 11, sensibilidad: exceso verdadero y meses hasta la
promoción, ventana de la media móvil, costo y otras historias del
índice.

Usa ch11_try.py. Recalcular la secuencia de confianza desde cero
cada mes es lento, así que lo_path calcula una vez las desviaciones
estándar acumuladas; la primera semilla la verifica con el original.
"""

import math
import os
import statistics
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ch11_try as c  # noqa: E402


def lo_path(d, alpha=c.ALPHA):
    """Límite inferior que usaría status en cada m = 1..n."""
    n = len(d)
    s1, s2, sig, out = 0.0, 0.0, [], []
    abs_sum = 0.0
    for k in range(1, n + 1):
        x = d[k - 1]
        s1 += x
        s2 += x * x
        abs_sum += abs(x)
        sig.append(
            math.sqrt(max((s2 - s1 * s1 / k) / (k - 1), 0.0))
            if k > 1
            else None
        )
        sg = [max(abs_sum / k, 1e-6)] + [
            max(v, 1e-6) for v in sig[1:]
        ]
        rho = statistics.median(sg) ** 2 * 12
        v = k * sg[-1] ** 2
        rad = math.sqrt(
            2
            * (v + rho)
            / k**2
            * math.log(math.sqrt((v + rho) / rho) / alpha)
        )
        out.append(s1 / k - rad)
    return out


def promote_month(edge, seed, n=240):
    strat, spy = c.forward_path(edge, seed, n)
    lo = lo_path([a - b for a, b in zip(strat, spy)])
    for m in range(c.PROMOTE_MONTHS, n + 1):
        if lo[m - 1] > 0:
            return m
    return None


def main():
    strat, spy = c.forward_path(0.004, 8660)
    fast = lo_path([a - b for a, b in zip(strat, spy)])
    slow = [
        c.status(strat[:m], spy[:m])[2] for m in (6, 60, 168, 240)
    ]
    print(
        "Verificación (semilla 8660, meses 6/60/168/240): original "
        + ", ".join(f"{x:+.5f}" for x in slow)
        + "\n  rápida "
        + ", ".join(
            f"{fast[m - 1]:+.5f}" for m in (6, 60, 168, 240)
        )
    )
    print(
        f"primera promoción: original {c.first_promotion(strat, spy)} / rápida {promote_month(0.004, 8660)}"
    )
    print()
    print(
        "[1] Exceso mensual verdadero y meses hasta la promoción:\n200 estrategias sintéticas, semillas 8660-8859, hasta 240 meses"
    )
    print(
        "exceso | promovidas a 24 | a 60 | a 120 | a 240\n| mes mediano de las promovidas"
    )
    for e in (0.0, 0.004, 0.01, 0.02):
        ms = [promote_month(e, sd) for sd in range(8660, 8860)]
        got = sorted(m for m in ms if m)
        share = lambda lim: sum(1 for m in got if m <= lim) / len(
            ms
        )
        med = statistics.median(got) if got else None
        print(
            f"{e:+.3f} | {share(24):.0%} | {share(60):.0%} | {share(120):.0%} | {share(240):.0%} | {med if med else '-'}"
        )
    print()

    daily, rf = c.make_daily()
    m = c.monthly(daily, rf)
    print(
        "[2] Ventana de la media móvil (meses), índice semilla 11, regla sma"
    )
    print(
        "ventana | rend. - mantener | caída máxima | cambios/año | acierto al reducir"
    )
    for n in (6, 8, 10, 12, 20):
        bt = c.backtest(m, n_sma=n)
        s = bt["sma10"]
        print(
            f"{n} | {(s['cagr'] - bt['buy_hold']['cagr']) * 100:+.1f}pp | {s['mdd']:.1%} | {s['switch']:.1f} | {s['hit_cut']:.0%}"
        )
    print()
    print("[3] Costo, índice semilla 11, rendimiento anual - mantener")
    print("costo | sma10 | tsmom12 | voltarget | ensemble")
    for cost in (0.0, 0.001, 0.003, 0.01):
        bt = c.backtest(m, cost=cost)
        print(
            f"{cost:.1%} | "
            + " | ".join(
                f"{(bt[k]['cagr'] - bt['buy_hold']['cagr']) * 100:+.2f}pp"
                for k in c.RULES
            )
        )
    print()
    print("[4] Otras 20 historias del índice (semillas 11-30)")
    acc = {k: [] for k in c.RULES}
    hold = []
    for sd in range(11, 31):
        d, r_ = c.make_daily(sd)
        bt = c.backtest(c.monthly(d, r_))
        hold.append(bt["buy_hold"])
        for k in c.RULES:
            acc[k].append(bt[k])
    print(
        f"mantener | rend. medio {statistics.mean(h['cagr'] for h in hold):.1%} | caída máxima media {statistics.mean(h['mdd'] for h in hold):.1%}"
    )
    print(
        "regla | historias que superan a mantener | brecha media\n| caída máxima media | caída menor | acierto medio al reducir"
    )
    for k in c.RULES:
        a = acc[k]
        win = sum(x["cagr"] > h["cagr"] for x, h in zip(a, hold))
        shal = sum(x["mdd"] > h["mdd"] for x, h in zip(a, hold))
        print(
            f"{k} | {win}/20 | {statistics.mean(x['cagr'] - h['cagr'] for x, h in zip(a, hold)) * 100:+.2f}pp | "
            f"{statistics.mean(x['mdd'] for x in a):.1%} | {shal}/20 | {statistics.mean(x['hit_cut'] for x in a):.0%}"
        )


if __name__ == "__main__":
    main()
