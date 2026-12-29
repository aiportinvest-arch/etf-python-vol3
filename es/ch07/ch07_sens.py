"""Capítulo 7, sensibilidad: ancho de banda, costo de operación,
rendimiento esperado de las acciones, horizonte y semilla aleatoria.

Usa las funciones de ch07_try.py (solo biblioteca estándar).
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ch07_try as c  # noqa: E402


def shifted(X, d):
    """Datos con d restado a las acciones de EE. UU. (lo demás igual)."""
    return [[row[0] - d, row[1], row[2], row[3]] for row in X]


def main():
    sys.stdout.reconfigure(
        encoding="utf-8"
    )  # salida en UTF-8
    X, months = c.make_data()
    w60 = c.target(0.6)

    print(
        "[Sensibilidad 1] Ancho de banda (60% acciones, USD) | rend. |\n"
        "vol | caída máx. | rotación/año | reequilibrios | CE(g=3)"
    )
    for b in (0.02, 0.05, 0.10, 0.20):
        r, turn, eq_end, n_reb, _, _ = c.run(
            X, months, w60, "band", band=b
        )
        s = c.stats(r)
        print(
            f"  ±{b * 100:.0f} pp | {s['cagr']:.2%} | {s['vol']:.1%} | {s['mdd']:.1%} | {turn:.1%} | {n_reb} | {s['ce'][3]:.2%}"
        )
    print()

    print(
        "[Sensibilidad 2] Costo por rotación | rend. mensual | trimestral |\n"
        "anual | banda 5 pp | mensual menos anual"
    )
    for cr in (0.001, 0.005, 0.010, 0.020):
        res = {}
        for m in ("monthly", "quarterly", "annual", "band"):
            res[m] = c.stats(
                c.run(X, months, w60, m, cost_rate=cr)[0]
            )["cagr"]
        print(
            f"  {cr:.1%} | {res['monthly']:.2%} | {res['quarterly']:.2%} | {res['annual']:.2%} | {res['band']:.2%} | "
            f"{(res['monthly'] - res['annual']) * 100:+.2f} pp"
        )
    print()

    print(
        "[Sensibilidad 3] Menor rendimiento de acciones de EE. UU. (100%,\n"
        "escalonado 12 meses, ventanas de 10 años) | media arit./año |\n"
        "gana de una vez | mediana | peor arrepentimiento"
    )
    for d in (0.0, 0.003, 0.006, 0.009):
        Xs = shifted(X, d)
        mean = sum(row[0] for row in Xs) / len(Xs) * 12
        s = c.summarize(c.entry(Xs, months, 1.0, 12))
        print(
            f"  -{d:.3f}/mes | {mean:.1%} | {s['win']:.1%} | {s['med']:+.1%} | {s['worst']:+.1%}"
        )
    print()

    print(
        "[Sensibilidad 4] Horizonte (100% acciones, 12 meses) | ventanas |\n"
        "gana de una vez | mediana | peor arrepentimiento"
    )
    for h in (36, 60, 120, 180):
        s = c.summarize(c.entry(X, months, 1.0, 12, horizon=h))
        print(
            f"  {h // 12} años | {s['n']} | {s['win']:.1%} | {s['med']:+.1%} | {s['worst']:+.1%}"
        )
    print()

    print(
        "[Sensibilidad 5] Semilla (100% acciones, 12 meses, 10 años) |\n"
        "gana de una vez | mediana | peor arrepentimiento |\n"
        "rendimiento mensual menos anual (60%)"
    )
    for seed in (7, 8, 9, 10, 11):
        Xs, ms = c.make_data(seed=seed)
        s = c.summarize(c.entry(Xs, ms, 1.0, 12))
        gm = c.stats(c.run(Xs, ms, w60, "monthly")[0])["cagr"]
        ga = c.stats(c.run(Xs, ms, w60, "annual")[0])["cagr"]
        print(
            f"  {seed} | {s['win']:.1%} | {s['med']:+.1%} | {s['worst']:+.1%} | {(gm - ga) * 100:+.2f} pp"
        )


if __name__ == "__main__":
    main()
