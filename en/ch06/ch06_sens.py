"""Chapter 6 sensitivity: first-segment carry, hedge friction, the link
between FX and stocks, hedge ratio and random seed.

Uses the functions of ch06_try.py (standard library only).
Usage: python -I ch06_sens.py
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ch06_try as m


def four(s):
    return {
        k: m.stats(s[k]) for k in ("eq_uh", "eq_h", "bd_uh", "bd_h")
    }


def show(label, st):
    e1, e2, b1, b2 = (
        st["eq_uh"],
        st["eq_h"],
        st["bd_uh"],
        st["bd_h"],
    )
    print(
        f"{label:<19} {e1['cagr']:6.1%} {e2['cagr']:6.1%} {e1['mdd']:7.1%} {e2['mdd']:7.1%} {e1['ce5']:6.1%} {e2['ce5']:6.1%}"
        f" | {b1['ce5']:6.1%} {b2['ce5']:6.1%}"
    )


HEAD = (
    "Change              (UH = unhedged, H = hedged)\n"
    "                    StkRetUH    H  MaxDD UH      H CE5 UH      H | BondCE5 UH  H"
)

eq, bd, fx = m.make_data()
print("[Sensitivity 1] Carry of the first segment (1998-2007)")
print(HEAD)
for c in (0.0, 0.027, 0.05):
    show(
        f"First carry {c:.1%}",
        four(m.build(eq, bd, fx, m.carry_path(c))),
    )
print()

print("[Sensitivity 2] Hedge friction (annual)")
print(HEAD)
for f in (0.002, 0.005, 0.011):
    show(
        f"Friction {f:.2%}",
        four(m.build(eq, bd, fx, m.carry_path(), friction=f)),
    )
print()

print("[Sensitivity 3] How closely FX moves with stocks")
print(
    "Setting                    Corr   Vol UH      H   CE5 UH      H"
)
for beta, cr in (
    (0.0, 0.0),
    (0.0, 0.03),
    (0.175, 0.03),
    (0.35, 0.03),
    (0.5, 0.03),
):
    e, b, f = m.make_data(fx_beta=beta, crisis_fx=cr)
    st = four(m.build(e, b, f, m.carry_path()))
    print(
        f"beta {beta:<5} crisis add {cr:.0%}   {m.corr(e, f):+6.2f}   {st['eq_uh']['vol']:6.1%} {st['eq_h']['vol']:6.1%}"
        f"   {st['eq_uh']['ce5']:6.1%} {st['eq_h']['ce5']:6.1%}"
    )
print()

print(
    "[Sensitivity 4] Hedge ratio (0 = unhedged, 1 = fully hedged)"
)
print(
    "Ratio   Stock vol  Max DD    CE5  |   Bond vol  Max DD    CE5"
)
for hr in (0.0, 0.25, 0.5, 0.75, 1.0):
    st = four(m.build(eq, bd, fx, m.carry_path(), hedge_ratio=hr))
    e, b = st["eq_h"], st["bd_h"]
    print(
        f"{hr:4.2f}    {e['vol']:8.1%} {e['mdd']:9.1%} {e['ce5']:6.1%}  | {b['vol']:9.1%} {b['mdd']:9.1%} {b['ce5']:6.1%}"
    )
print()

print("[Sensitivity 5] Random seed")
print(HEAD)
for sd in (1, 2, 3, 4, 5, 6):
    e, b, f = m.make_data(seed=sd)
    show(f"Seed {sd}", four(m.build(e, b, f, m.carry_path())))
