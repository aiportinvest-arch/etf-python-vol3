"""Capítulo 12, sensibilidad: largo de los datos, largo de bloque,
número de sorteos y caída tolerable.

Llama a ch12_try.py. Misma semilla, así que los primeros 300 meses de
T=1200 son la historia de T=300.
"""

import os
import statistics
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ch12_try as c  # noqa: E402


def build(T):
    X = c.make_blocks(T)
    return {
        f"{m}:plain": c.run_path(X, base)[0]
        for m, (_, base) in c.LADDER.items()
    }


def summary(rows):
    width = statistics.mean(
        (hi - lo) * 100 for *_, lo, hi, _d in rows
    )
    n = sum(r[7] for r in rows)
    firsts = " ".join(f"{r[0]}:{r[2]}" for r in rows)
    return width, n, firsts


print("[1] Largo de los datos T (pesos fijos, 300 sorteos, bloque 12)")
print("T | ancho medio 95% | γ separables | primer lugar por γ")
for T in (300, 600, 1200):
    rows = c.gamma_table(build(T), nb=300, sets=("plain",))
    w, n, f = summary(rows)
    print(
        f"{T} meses ({T // 12} años) | {w:.2f}pp | {n}/{len(rows)} | {f}"
    )
print()
print("Veredictos por γ con T=1200")
for g, sset, b, ru, gap, lo, hi, d in c.gamma_table(
    build(1200), nb=300, sets=("plain",)
):
    print(
        f"γ={g} | {b} vs {ru} | {gap * 100:+.2f}pp | {lo * 100:+.2f} ~ {hi * 100:+.2f}pp | {'sí' if d else 'no'}"
    )
print()
S300 = build(300)
print("[2] Largo de bloque (T=300, 500 sorteos)")
print("bloque | ancho medio 95% | γ separables")
for bl in (1, 3, 6, 12, 24):
    rows = c.gamma_table(S300, nb=500, block=bl, sets=("plain",))
    w, n, _ = summary(rows)
    print(f"{bl} meses | {w:.2f}pp | {n}/{len(rows)}")
print()
print("[3] Número de sorteos (T=300, bloque 12): intervalo 95% con γ=2")
for nb in (200, 500, 2000):
    rows = c.gamma_table(S300, nb=nb, gammas=[2], sets=("plain",))
    g, s, b, ru, gap, lo, hi, d = rows[0]
    print(
        f"{nb} sorteos | {b} vs {ru} | {lo * 100:+.2f} ~ {hi * 100:+.2f}pp"
    )
print()
print("[4] Rango según la caída tolerable (muestra sintética, T=300)")
deep = {m: c.stats(S300[f"{m}:plain"])["mdd"] for m in c.LADDER}
print(
    "caída máxima por modelo: "
    + ", ".join(f"{m} {v:.1%}" for m, v in deep.items())
)
for tol in (-0.05, -0.10, -0.15, -0.20, -0.25, -0.35):
    print(
        f"tolerable {tol:.0%} → {'~'.join(c.pick_range(tol, deep)) or 'ninguno (efectivo)'}"
    )
