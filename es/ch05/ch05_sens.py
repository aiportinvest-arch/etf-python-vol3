"""Capítulo 5, sensibilidad: tamaño de la aportación, rendimiento por
distribución, exención de la ISA, tipo marginal de la tributación
agregada y semilla aleatoria.

Usa las funciones de ch05_try.py (solo biblioteca estándar).
Uso: python -I ch05_sens.py
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ch05_try as m

KEYS = ("pre", "A", "B", "C", "D")


def row(label, res):
    md = {k: m.med(res[k]) for k in KEYS}
    print(
        f"{label:<24}"
        + "".join(f"{md[k]:7.2f}" for k in KEYS)
        + f"   D-B {md['D'] - md['B']:+.2f}  C-B {md['C'] - md['B']:+.2f}"
    )


HEAD = "Cambio                    Antes    A      B      C      D"

print(
    "[Sensibilidad 1] Aportación mensual (comisión 0.10%, distr. 1.8%)"
)
print(HEAD)
for C in (300_000, 500_000, 750_000, 1_000_000, 1_500_000):
    row(f"KRW {C:,} al mes", m.all_windows(C))
print()

print(
    "[Sensibilidad 2] Distribución anual (KRW 500,000 al mes)"
)
print(HEAD)
for dy in (0.0, 0.018, 0.035):
    row(f"Distribución {dy:.1%}", m.all_windows(500_000, div=dy))
print()

print(
    "[Sensibilidad 3] Exención ISA de KRW 4 millones (500,000 al mes)"
)
print(HEAD)
m.TAX["isa"]["tax_free_krw"] = [4_000_000, 4_000_000]
row("ISA exenta KRW 4 mill.", m.all_windows(500_000))
m.TAX["isa"]["tax_free_krw"] = [2_000_000, 4_000_000]
print()

print(
    "[Sensibilidad 4] Tipo marginal sobre la ganancia que pasa de KRW\n"
    "20 millones al vender todo junto (afecta a B)"
)
print(HEAD)
for mr in (0.264, 0.385, 0.495):
    m.TAX["kr_general"]["comprehensive"][
        "sensitivity_marginal_rate"
    ] = mr
    row(
        f"Tipo marginal {mr:.1%}",
        m.all_windows(500_000, one_shot=True),
    )
m.TAX["kr_general"]["comprehensive"][
    "sensitivity_marginal_rate"
] = 0.385
print()

print(
    "[Sensibilidad 5] Semilla de los datos sintéticos (500,000 al mes)"
)
print(HEAD)
for sd in (1, 2, 3, 5):
    row(f"Semilla {sd}", m.all_windows(500_000, seed=sd))
