"""Capítulo 8, sensibilidad: forma de la curva, velocidad de un alza, nivel
del rendimiento y semilla aleatoria.

Usa las funciones de ch08_try.py (solo biblioteca estándar).
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ch08_try as c  # noqa: E402


def r12(start, shift, M):
    """Rendimiento acumulado a 12 meses del plazo M si el rendimiento
    se mueve shift en línea recta desde start."""
    return c.cum(c.par(c.linear(start, start + shift, 12), M)[1:])


def breakeven(y3, y10):
    """Desplazamiento paralelo que iguala 10 y 3 años a 12 meses
    (bisección)."""
    lo, hi = -0.04, 0.04
    for _ in range(60):
        mid = (lo + hi) / 2
        f = r12(y10, mid, 10) - r12(
            y3, mid, 3
        )  # f baja si mid (alza) crece
        if f > 0:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def main():
    sys.stdout.reconfigure(
        encoding="utf-8"
    )  # salida en UTF-8
    print(
        "[Sensibilidad 1] 12 meses tras el primer recorte, finales cada\n"
        "0.5 pp (curva plana, 4.5%) | final | 3 años | 10 años | 10-3"
    )
    for k in range(30, 51, 5):
        end = k / 10
        a, b = r12(0.045, end / 100 - 0.045, 3), r12(
            0.045, end / 100 - 0.045, 10
        )
        print(
            f"  {end:.1f}% | {a:+.2%} | {b:+.2%} | {(b - a) * 100:+.2f} pp"
        )
    print()

    print(
        "[Sensibilidad 2] Forma de la curva: cuánto deben bajar los\n"
        "rendimientos en 12 meses para que 10 años supere a 3 (paralelo)"
    )
    print("  3 años | 10 años | brecha 10-3 | cambio de equilibrio")
    for y3, y10 in (
        (0.050, 0.043),
        (0.048, 0.045),
        (0.045, 0.045),
        (0.042, 0.047),
        (0.040, 0.050),
    ):
        be = breakeven(y3, y10)
        print(
            f"  {y3:.1%} | {y10:.1%} | {(y10 - y3) * 100:+.1f} pp | {be * 100:+.2f} pp"
        )
    print()

    print(
        "[Sensibilidad 3] Velocidad del alza de 0.7% a 4.5% | duración |\n"
        "caída 10 años | recupera | caída 30 años | recupera (en 96 meses)"
    )
    for months in (6, 12, 24, 48):
        y = (
            [0.007] * 12
            + c.linear(0.007, 0.045, months)[1:]
            + [0.045] * (96 - months)
        )
        row = []
        for M in (10, 30):
            mdd, below, back = c.path_stats(
                c.par(y, M)[1:], horizon=96
            )
            row += [f"{mdd:.1%}", f"mes {back}" if back else "no"]
        print(f"  {months} meses | " + " | ".join(row))
    print()

    print(
        "[Sensibilidad 4] Nivel y convexidad (30 años, +/-1 pp en un mes) |\n"
        "inicio | +1 pp | -1 pp | ganancia/pérdida"
    )
    for y0 in (0.02, 0.03, 0.05, 0.08):
        up = c.par([y0, y0 + 0.01], 30)[1]
        dn = c.par([y0, y0 - 0.01], 30)[1]
        print(
            f"  {y0:.0%} | {up:+.1%} | {dn:+.1%} | {abs(dn / up):.2f}x"
        )
    print()

    print(
        "[Sensibilidad 5] Semilla (datos sintéticos) | semilla |\n"
        "corr. móvil positiva | ambos negativos (infl. alta) |\n"
        "ambos negativos (resto)"
    )
    for seed in (8, 9, 10, 11, 12):
        eq, bd, hi, _ = c.make_stock_bond(seed=seed)
        s = c.stock_bond(eq, bd, hi)
        print(
            f"  {seed} | {s['share_pos']:.1%} | {s['share_hi']:.1%} | {s['share_lo']:.1%}"
        )


if __name__ == "__main__":
    main()
