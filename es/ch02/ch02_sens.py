"""Sensibilidad del capítulo 2: vaivén de la inflación, precio de
ejercicio y cobertura, costo de opción, tope y semilla."""

import os
import sys

# permite que "python -I" encuentre ch02_try
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ch02_try as m

S, vol, vix = m.make_market()
_, _, K0 = m.calibrate(S, vol, vix)

print(
    "[A] Cambiar AMP, el vaivén de la inflación del VIX (semilla 2)"
)
print(
    "AMP | VIX/real (ajuste) | VIX/real (prueba) | k* | Brecha, ajuste "
    "| Brecha, prueba | Veredicto"
)
for amp in (0.0, 0.05, 0.10, 0.20):
    s_, v_, x_ = m.make_market(amp=amp)
    cal, oos, k = m.calibrate(s_, v_, x_)
    rc = sum(x_[t] / v_[t] for t in range(m.CAL)) / m.CAL
    rv = sum(x_[t] / v_[t] for t in range(m.CAL, m.T)) / (
        m.T - m.CAL
    )
    print(
        f"{amp:.2f} | {rc:.3f} | {rv:.3f} | {k:.2f} | {cal[k]:+.2%} "
        f"| {oos[k]:+.2%} "
        f"| {'pasa' if abs(oos[k]) <= m.PASS else 'falla'}"
    )
print()

print(
    f"[B] Nueve mezclas de precio y cobertura (k*={K0:.2f}, comisión 0.35%, "
    f"costo de opción 2%, todo repartido)"
)
print(
    "Precio | Cobert. | Rend. total | Tasa de reparto | Capital "
    "tras repartir | Captura alza | Captura baja"
)
idx = m.cagr(
    [o["r_idx"] for o in m.simulate(S, vix, 0.0, 1.0, skew=K0)]
)
for mm in (0.0, 0.02, 0.05):
    for c in (1.0, 0.5, 0.3):
        rows = m.simulate(S, vix, mm, c, skew=K0)
        up, dn = m.capture(rows)
        print(
            f"{mm:.0%} OTM | {c:.0%} | "
            f"{m.cagr([o['r_cc'] for o in rows]):.1%} | "
            f"{sum(o['dist'] for o in rows) / len(rows) * 12:.1%} | "
            f"{m.cagr([o['r_price'] for o in rows]):+.1%} "
            f"| {up:.0%} | {dn:.0%}"
        )
print(f"(rendimiento total del índice en el mismo tramo {idx:.1%})")
print()

print("[C] Pérdida al vender la opción (ATM, cobertura 100%)")
print("Costo de opción | Rend. total call cubierta | Brecha vs índice")
for cost in (0.0, 0.02, 0.05, 0.10):
    cc = m.cagr(
        [
            o["r_cc"]
            for o in m.simulate(
                S, vix, 0.0, 1.0, cost=cost, skew=K0
            )
        ]
    )
    print(f"{cost:.0%} | {cc:.1%} | {cc - idx:+.1%}")
print()

print(
    "[D] Tope mensual de reparto (ATM, cobertura 100%): capital real "
    "del jubilado A a los 20 años, mediana"
)
print(
    "Tope (mensual) | Tasa de reparto | Capital tras repartir "
    "| Mediana A | Mediana B"
)
raw = m.simulate(S, vix, 0.0, 1.0, skew=K0)
for cap in (0.006, 0.008, 0.010, 0.012, 1.0):
    rows = m.with_policy(raw, "capped", cap)
    res = [
        m.retirement(rows, s) for s in range(0, m.T - 240 + 1, 12)
    ]
    lab = "sin tope" if cap >= 1 else f"{cap:.1%}"
    print(
        f"{lab} | "
        f"{sum(o['dist'] for o in rows) / len(rows) * 12:.1%} | "
        f"{m.cagr([o['r_price'] for o in rows]):+.1%} | "
        f"{m.median([x[0] for x in res]):.2f} "
        f"| {m.median([x[1] for x in res]):.2f}"
    )
print()

print("[E] Mismo escenario (AMP 0.10), solo cambia la semilla")
print("Semilla | k* | Brecha, ajuste | Brecha, prueba | Veredicto")
for seed in (2, 3, 4, 5, 6):
    s_, v_, x_ = m.make_market(seed=seed)
    cal, oos, k = m.calibrate(s_, v_, x_)
    print(
        f"{seed} | {k:.2f} | {cal[k]:+.2%} | {oos[k]:+.2%} "
        f"| {'pasa' if abs(oos[k]) <= m.PASS else 'falla'}"
    )
