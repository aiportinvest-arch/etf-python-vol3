"""Cap. 13, sensibilidad: rebalanceo, semilla (otros 25 años con la misma
regla), largo de la muestra, método de cuantil y largo del bloque del
bootstrap.

Importa las funciones de ch13_try.py. Solo biblioteca estándar.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ch13_try as c  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8")
SEQ = ["M1", "M2", "M3", "M4", "M5"]
f = c.f

XK = c.make_krw()

print("Sens. 1. Rebalanceo (datos sintéticos en wones, semilla 20260923)")
print("método | " + " | ".join(f"{k} caída, peor12" for k in SEQ))
for reb in ("annual", "monthly", "none"):
    cells = []
    for k in SEQ:
        r = c.run(XK, c.MODELS[k][1], rebal=reb)
        cells.append(f"{f(c.max_drawdown(r)[0])} {f(min(c.rolling(r, 12)))}")
    print(f"{reb} | " + " | ".join(cells))

print("\nSens. 2. Misma regla, otros 25 años: 10 juegos sintéticos en wones")
print("semilla | M1 caída | M3 caída | M5 caída | M5 peor12 | "
      "M3 10 años 50% (vent.) | columnas fuera de orden")
for sd in range(1, 11):
    X = c.make_krw(seed=sd)
    rs = {k: c.run(X, c.MODELS[k][1]) for k in SEQ}
    md = [c.max_drawdown(rs[k])[0] for k in SEQ]
    p10 = [c.pct(c.rolling(rs[k], 12), 10) for k in SEQ]
    ov = [c.ten_year_overlap(rs[k])[0][0] for k in SEQ]
    bad = []
    if not all(md[i] >= md[i + 1] for i in range(4)):
        bad.append("caída")
    if not all(p10[i] >= p10[i + 1] for i in range(4)):
        bad.append("10% bajo 12m")
    if not all(ov[i] <= ov[i + 1] for i in range(4)):
        bad.append("10 años 10%")
    m3ov = c.ten_year_overlap(rs["M3"])[0][1]
    print(f"{sd} | {f(md[0])} | {f(md[2])} | {f(md[4])} | {f(min(c.rolling(rs['M5'], 12)))} | {f(m3ov)} | "
          f"{', '.join(sorted(set(bad))) or 'ninguna'}")

print("\nSens. 3. Largo de muestra: caída de M3 y M5 en los últimos T meses "
      "de los mismos datos en dólares (rebalanceo en diciembre, mes inicial "
      "enero)")
XU = c.make_usd()
for T in (120, 308, 600, 1111):
    r3 = c.run(XU[-T:], c.MODELS["M3"][1], start_month=1)
    r5 = c.run(XU[-T:], c.MODELS["M5"][1], start_month=1)
    print(f"últimos {T} m | M3 {f(c.max_drawdown(r3)[0])} | "
          f"M5 {f(c.max_drawdown(r5)[0])}")


def pct_nearest(xs, q):
    s = sorted(xs)
    return s[max(0, math.ceil(q / 100 * len(s)) - 1)]


def pct_lower(xs, q):
    s = sorted(xs)
    return s[math.floor((len(s) - 1) * q / 100)]


print("\nSens. 4. Método de cuantil: 10% más bajo a 12 meses (sintéticos)")
print("modelo | lineal | rango cercano | valor inferior | ventanas")
for k in SEQ:
    r12 = c.rolling(c.run(XK, c.MODELS[k][1]), 12)
    print(f"{k} | {f(c.pct(r12, 10), 2)} | {f(pct_nearest(r12, 10), 2)} | {f(pct_lower(r12, 10), 2)} | {len(r12)}")

print("\nSens. 5. Bloque medio del bootstrap: M3, M5 a 10 años 10/50/90%")
r3 = c.run(XK, c.MODELS["M3"][1])
r5 = c.run(XK, c.MODELS["M5"][1])
for mb in (1, 6, 12, 24, 60):
    P = c.boot_paths(len(XK), 2000, mean_block=mb)
    b3, b5 = c.ten_year_boot(r3, P), c.ten_year_boot(r5, P)
    print(f"bloque {mb} m | M3 {f(b3[0])}/{f(b3[1])}/{f(b3[2])} | "
          f"M5 {f(b5[0])}/{f(b5[1])}/{f(b5[2])}")

print("\nSens. 6. Número de trayectorias: oscilación del 10% de M5 a 10 años "
      "(5 semillas)")
for n in (200, 2000, 10000):
    vals = [c.ten_year_boot(r5, c.boot_paths(len(XK), n, seed=s))[0] for s in range(5)]
    print(f"{n} trayect. | " + " ".join(f(v, 2) for v in vals)
          + f" | amplitud {100 * (max(vals) - min(vals)):.2f}pp")
