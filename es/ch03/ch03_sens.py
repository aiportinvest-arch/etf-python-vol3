"""Sensibilidad del capítulo 3: tasa corta, quitar los años duros
(40%), múltiplo L, un tercio en el fondo 3x y semilla."""

import os
import sys

# permite que "python -I" encuentre ch03_try
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ch03_try as m


def row(label, r, L=3.0, rf=0.03, PL=None):
    P1 = m.one_x(r)
    PL = PL or m.lever(r, L=L, rf=rf)
    out = [label]
    for y in (1, 10):
        w = m.windows(P1, PL, y, L=L)
        out += [
            f"{w['above_Ltimes']:.1%}",
            f"{w['below_1x']:.1%}",
            f"{w['mdd90']:.1%}",
        ]
    d, _ = m.drag(r, L=L, rf=rf)
    out += [
        f"{d['slope']:.3f}",
        f"{d['r2']:.3f}",
        f"{PL[-1] ** (1 / m.YEARS) - 1:+.1%}",
    ]
    print(" | ".join(out))


HEAD = (
    "Caso | 1a: Lx supera L x índice | 1a: <1x | 1a: -90% "
    "| 10a: Lx supera L x índice | 10a: <1x | 10a: -90% "
    "| Pend. arrastre | R cuadrado | Rend. 40 años (Lx)"
)
r, yvol = m.make_days()

print("[A] Cambiar la tasa corta (L=3, semilla 3)")
print(HEAD)
for rf in (0.0, 0.03, 0.05):
    row(f"tasa {rf:.0%}", r, rf=rf)
print()

print("[B] Quitar 40% de la lista de volatilidades (misma semilla)")
print(HEAD)
row("con 40%", r)
r2, yv2 = m.make_days(vols=m.VOLS[:-1])
print(
    f"(años sorteados de la lista sin 40%: "
    + ", ".join(f"{v:.0%}: {yv2.count(v)}" for v in m.VOLS[:-1])
    + ")"
)
row("sin 40%", r2)
print()

print(
    "[C] Cambiar el múltiplo L (tasa 3%). Con L=-3 la comparación "
    "con -3 veces el índice significa otra cosa; lea solo "
    "arrastre y caída"
)
print(HEAD)
for L in (2.0, 3.0, -3.0):
    row(f"L={L:g}", r, L=L)
print()

print(
    "[D] Un tercio en el fondo 3x, el resto a la tasa corta "
    "(reajuste mensual) vs índice 1x"
)
PL3 = m.lever(r)
mix, v = [1.0], 1.0
a, b = v / 3, 2 * v / 3
for t in range(len(r)):
    if t % 21 == 0:
        a, b = v / 3, 2 * v / 3
    a *= PL3[t + 1] / PL3[t] if PL3[t] > 0 else 0.0
    b *= 1 + m.RF / m.D
    v = a + b
    mix.append(v)
P1 = m.one_x(r)
print(
    "Plazo | Rend. mediano 1x | Rend. mediano mezcla "
    "| Mezcla bajo 1x | Mezcla caída -90% | 3x caída -90%"
)
for y in (1, 5, 10):
    w1 = m.windows(P1, mix, y, L=1.0)
    w3 = m.windows(P1, PL3, y)
    print(
        f"{y} año(s) | {w1['c1_med']:.1%} | {w1['cL_med']:.1%} "
        f"| {w1['below_1x']:.1%} | {w1['mdd90']:.1%} "
        f"| {w3['mdd90']:.1%}"
    )
print(
    f"Rendimiento anual a 40 años: 1x {P1[-1] ** (1 / m.YEARS) - 1:.1%}, "
    f"mezcla {mix[-1] ** (1 / m.YEARS) - 1:.1%}, "
    f"3x {PL3[-1] ** (1 / m.YEARS) - 1:.1%}"
)
print()

print("[E] Mismo escenario, solo cambia la semilla (L=3, tasa 3%)")
print(HEAD)
for seed in (3, 4, 5, 6, 7):
    rs, ys = m.make_days(seed=seed)
    row(f"semilla {seed} (años al 40%: {ys.count(0.40)})", rs)
