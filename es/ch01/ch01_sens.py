"""Sensibilidad del capítulo 1: cambia la media mensual, la
probabilidad de caída, la comisión y la semilla, y vuelve a medir
las ventanas de 20 años."""

import os
import sys

# permite que "python -I" encuentre ch01_try
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ch01_try as m


def one(mu, p, fee, seed):
    r = m.make_returns(mu=mu, p_crash=p, seed=seed)
    rows = m.dca_fast(r, 20, fee=fee)
    d = m.dist(rows, 20, len(r))
    w, _, lg, _ = m.inside_stats(r, 20, fee=fee)
    return d, w, lg


def show(title, cases):
    print(title)
    print(
        "Caso | Múltiplo mediano | Múltiplo 5% | Bajo lo aportado "
        "| Mínimo del camino | Tramo más largo debajo"
    )
    for label, (mu, p, fee, seed) in cases:
        d, w, lg = one(mu, p, fee, seed)
        print(
            f"{label} | {d['p50']:.2f} | {d['p5']:.2f} "
            f"| {d['below']:.1%} | {w:.2f} | {lg} meses"
        )
    print()


show(
    "[A] Media mensual menor (caída 1%, comisión 0.1%, semilla 1)",
    [
        (f"media {mu}", (mu, 0.01, 0.001, 1))
        for mu in (0.0095, 0.008, 0.006, 0.004)
    ],
)
show(
    "[B] Cambia la probabilidad de caída (media mensual 0.0095)",
    [
        (f"prob. de caída {p}", (0.0095, p, 0.001, 1))
        for p in (0.0, 0.01, 0.02, 0.03)
    ],
)
show(
    "[C] Cambia la comisión anual (media mensual 0.0095)",
    [
        (f"comisión {fee:.1%}", (0.0095, 0.01, fee, 1))
        for fee in (0.001, 0.005, 0.01, 0.02)
    ],
)
show(
    "[D] Mismo escenario, solo cambia la semilla",
    [
        (f"semilla {s}", (0.0095, 0.01, 0.001, s))
        for s in (1, 2, 3, 4, 5)
    ],
)
show(
    "[E] Tipo Japón (media mensual 0.006), solo cambia la semilla",
    [
        (f"semilla {s}", (0.006, 0.01, 0.001, s))
        for s in (1, 2, 3, 4, 5)
    ],
)
