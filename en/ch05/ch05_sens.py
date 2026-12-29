"""Chapter 5 sensitivity: contribution size, distribution yield, ISA
tax-free amount, aggregate-tax marginal rate and random seed.

Uses the functions of ch05_try.py (standard library only).
Usage: python -I ch05_sens.py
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


HEAD = "Change                   Pre-tax   A      B      C      D"

print(
    "[Sensitivity 1] Monthly contribution (fee 0.10%, distribution 1.8%)"
)
print(HEAD)
for C in (300_000, 500_000, 750_000, 1_000_000, 1_500_000):
    row(f"KRW {C:,} a month", m.all_windows(C))
print()

print(
    "[Sensitivity 2] Annual distribution yield (KRW 500,000 a month)"
)
print(HEAD)
for dy in (0.0, 0.018, 0.035):
    row(f"Yield {dy:.1%}", m.all_windows(500_000, div=dy))
print()

print(
    "[Sensitivity 3] ISA tax-free KRW 4 million (KRW 500,000 a month)"
)
print(HEAD)
m.TAX["isa"]["tax_free_krw"] = [4_000_000, 4_000_000]
row("ISA tax-free KRW 4M", m.all_windows(500_000))
m.TAX["isa"]["tax_free_krw"] = [2_000_000, 4_000_000]
print()

print(
    "[Sensitivity 4] Marginal rate on gains over KRW 20 million when all\n"
    "is sold at once (matters for B)"
)
print(HEAD)
for mr in (0.264, 0.385, 0.495):
    m.TAX["kr_general"]["comprehensive"][
        "sensitivity_marginal_rate"
    ] = mr
    row(
        f"Marginal rate {mr:.1%}",
        m.all_windows(500_000, one_shot=True),
    )
m.TAX["kr_general"]["comprehensive"][
    "sensitivity_marginal_rate"
] = 0.385
print()

print(
    "[Sensitivity 5] Seed of the synthetic returns (KRW 500,000 a month)"
)
print(HEAD)
for sd in (1, 2, 3, 5):
    row(f"Seed {sd}", m.all_windows(500_000, seed=sd))
