"""Capítulo 10, sensibilidad: peso de convicción, escalón de
evidencia, periodo de observación, referencia y un satélite con
ventaja real.

Llama a las funciones de ch10_try.py; promedia 20 historias
(semillas 10 a 29).
"""

import os
import statistics
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ch10_try as c  # noqa: E402

HS = {sd: c.make_history(sd) for sd in c.SEEDS}


def core_m(H):
    return [
        0.7 * a + 0.3 * b
        for a, b in zip(
            H["core_eq"][c.WARM :], H["core_bd"][c.WARM :]
        )
    ]


def avg(rule, hist=HS, **kw):
    rows, base = [], []
    for sd, H in hist.items():
        r, satw, _ = c.simulate(H, rule, **kw)
        s = c.stats(r, core_m(H))
        s["satw"] = statistics.mean(satw)
        rows.append(s)
        base.append(c.stats(c.simulate(H, "core")[0], core_m(H)))
    m = lambda k: statistics.mean(x[k] for x in rows)
    win = sum(x["ce8"] > b["ce8"] for x, b in zip(rows, base))
    return f"{m('cagr'):.1%} | {m('mdd'):.1%} | {m('ce8'):.1%} | {m('satw'):.1%} | {m('te'):.1%} | {win}/20"


print(
    "Columnas: rendimiento | caída máxima | CE(γ=8) | satélite medio\n| error de seguimiento | historias con CE8 sobre el núcleo"
)
print("Solo núcleo | " + avg("core"))
print()
print("[1] Tamaño de la apuesta por convicción")
for w in (0.30, 0.20, 0.10, 0.05):
    print(f"convicción {w:.2f} | " + avg("conviction", conv_w=w))
print()
print("[2] Escalón de evidencia")
for e in (0.05, 0.10, 0.20):
    print(f"evidencia {e:.2f} | " + avg("evidence", ev_step=e))
print()
print("[3] Periodo de observación de la convicción (meses)")
for lk in (120, 60, 36):
    print(f"convicción {lk} meses | " + avg("conviction", look=lk))
print()
print(
    "[4] Referencia: 70/30 mensual (original) vs anual (como simulate)"
)
for name, rule in (
    ("Solo núcleo", "core"),
    ("Evidencia", "evidence"),
    ("Convicción", "conviction"),
):
    te_m, te_a = [], []
    for H in HS.values():
        r = c.simulate(H, rule)[0]
        te_m.append(c.stats(r, core_m(H))["te"])
        te_a.append(c.stats(r, c.core_annual(H))["te"])
    print(
        f"{name} | TE vs mensual {statistics.mean(te_m):.2%} | TE vs anual {statistics.mean(te_a):.2%}"
    )
print()
print("[5] Sumar una ventaja real (+a al mes) al satélite de tema")
for a in (0.0, 0.002, 0.004, 0.008):
    H2 = {}
    for sd, H in HS.items():
        G = dict(H)
        G["theme"] = [x + a for x in H["theme"]]
        H2[sd] = G
    print(
        f"a={a:.3f} | evidencia | "
        + avg("evidence", hist=H2)
        + "\n        || convicción | "
        + avg("conviction", hist=H2)
    )
