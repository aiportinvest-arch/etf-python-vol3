"""Sensibilidad del capítulo 4: cambia la reversión y la tendencia
(como sugiere el libro original), los costos y la semilla.

Llama a las funciones de ch04_try.py (solo biblioteca estándar).
Uso: python -I ch04_sens.py
"""

import os
import statistics
import sys

# -I saca la carpeta del script de la ruta: se agrega
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ch04_try as m


def key_numbers(revert, trend, seed=4):
    mkt, ind, cs, rows, ext = m.run_all(revert, trend, seed)
    d = {(F, H): s for F, H, s in rows}
    x60 = [e["x60"] for e in ext if "x60" in e]
    beat = (
        sum(v > 0 for v in x60) / len(x60) if x60 else float("nan")
    )
    med = statistics.median(x60) if x60 else float("nan")
    return d[(12, 1)], d[(12, 60)], d[(36, 60)], len(ext), beat, med


def line(label, r):
    a, b, c, n, beat, med = r
    print(
        f"{label:<22} {a['mean']:+7.1%} ({a['t']:4.1f}) "
        f"{b['mean']:+7.1%} {b['median']:+7.1%} "
        f"{c['mean']:+7.1%} {n:>5} {beat:6.0%} {med:+8.1%}"
    )


HEAD = (
    "Cambio                12m/1m (t NW) 12m/60m media mediana"
    " 36m/60m  extr. 5a gana mediana 5a"
)

print("[Prueba 1] Reversión y tendencia (semilla 4, costos base)")
print(HEAD)
for rv in (0.0, 0.0125, 0.025, 0.04):
    for tr in (0.0, 0.0045):
        line(f"rev {rv:<6} tend. {tr}", key_numbers(rv, tr))
print()

print(
    "[Prueba 2] Solo cambia la semilla (reversión 0.025, "
    "tendencia 0.0045)"
)
print(HEAD)
for sd in (1, 2, 3, 4, 5, 6):
    line(f"semilla {sd}", key_numbers(0.025, 0.0045, sd))
print()

print("[Prueba 3] Costos (semilla 4, modelo base)")
print(HEAD)
for fee, tc in (
    (0.0, 0.0),
    (0.002, 0.001),
    (0.005, 0.001),
    (0.005, 0.005),
    (0.009, 0.003),
):
    m.FEE, m.TC = fee, tc
    line(
        f"com. {fee:.1%} oper. {tc:.1%}", key_numbers(0.025, 0.0045)
    )
m.FEE, m.TC = 0.005, 0.001
