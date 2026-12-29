"""Capítulo 9, sensibilidad: rotación, costo de operar, comisión,
rezago de Newey-West, autocorrelación y semilla aleatoria.

Reutiliza las funciones de ch09_try.py (solo biblioteca estándar).
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ch09_try as c  # noqa: E402


def net_mean(lo, f, fee=c.FEE, tc=c.TC, turn=None):
    x = [v - c.cost_month(f, fee, tc, turn) for v in lo[f]]
    return sum(x) / len(x) * 12, x


def main():
    sys.stdout.reconfigure(encoding="utf-8")  # salida UTF-8
    mkt, ls, lo = c.make_factors()
    ls_m = {f: sum(ls[f]) / len(ls[f]) * 12 for f in c.SPEC}

    print(
        "[Sensibilidad 1] rotación del momentum | costo de rotación (al año)\n| long-only menos mercado, con costos | retenido | años a t=2"
    )
    for tv in (0.5, 0.8, 1.0, 1.5, 2.0, 3.0):
        turn = dict(c.TURN, momentum=tv)
        m, x = net_mean(lo, "momentum", turn=turn)
        s = c.summ(x)
        print(
            f"  {tv:.2f} | {c.TC * tv:.2%} | {m:+.2%} | {m / ls_m['momentum']:.1%} | {s['months_for_t2'] / 12:.1f} años"
        )
    print()

    print(
        "[Sensibilidad 2] costo de operar | Valor | Tamaño | Rentab. | Mom. | Baja vol.\n(proporción retenida)"
    )
    for tc in (0.001, 0.003, 0.005, 0.010):
        row = []
        for f in c.SPEC:
            m, _ = net_mean(lo, f, tc=tc)
            row.append(f"{m / ls_m[f]:.0%}")
        print(f"  {tc:.1%} | " + " | ".join(row))
    print()

    print(
        "[Sensibilidad 3] comisión | Valor | Tamaño | Rentab. | Mom. | Baja vol.\n(long-only menos mercado, con costos, al año)"
    )
    for fee in (0.0015, 0.0030, 0.0050):
        row = []
        for f in c.SPEC:
            m, _ = net_mean(lo, f, fee=fee)
            row.append(f"{m:+.2%}")
        print(f"  {fee:.2%} | " + " | ".join(row))
    print()

    print(
        "[Sensibilidad 4] rezago de Newey-West (valor, long-only menos mercado,\ncon costos) | rezago | t"
    )
    _, xv = net_mean(lo, "value")
    for lag in (0, 3, 6, 12, 24):
        print(f"  {lag} | {c.nw_t(xv, lag):.2f}")
    print()

    print(
        "[Sensibilidad 5] autocorrelación phi (long-short de valor) | phi\n| t (simple) | t (Newey-West, 12) | simple / Newey-West"
    )
    for phi in (0.0, 0.1, 0.3, 0.5):
        _, ls2, _ = c.make_factors(phi=phi)
        s = c.summ(ls2["value"])
        print(
            f"  {phi:.1f} | {s['t']:.2f} | {s['t_nw']:.2f} | {s['t'] / s['t_nw']:.2f}"
        )
    print()

    print(
        "[Sensibilidad 6] semilla | Valor | Tamaño | Rentab. | Mom. | Baja vol.\n(proporción retenida) | factores con t>2 en los últimos 10 años"
    )
    for seed in (9, 10, 11, 12, 13):
        mk2, ls2, lo2 = c.make_factors(seed=seed)
        row, n2 = [], 0
        for f in c.SPEC:
            lm = sum(ls2[f]) / len(ls2[f]) * 12
            m, x = net_mean(lo2, f)
            row.append(f"{m / lm:.0%}" if lm > 0 else "LS<0")
            n2 += c.summ(x[-120:])["t_nw"] > 2
        print(f"  {seed} | " + " | ".join(row) + f" | {n2}")


if __name__ == "__main__":
    main()
