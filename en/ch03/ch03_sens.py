"""Chapter 3 sensitivity: short rate, dropping the rough years (40%),
multiple L, holding one third in the 3x fund, random seed."""

import os
import sys

# lets "python -I" find ch03_try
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
    "Setting | 1y: Lx beat L x index | 1y: <1x | 1y: -90% "
    "| 10y: Lx beat L x index | 10y: <1x | 10y: -90% "
    "| Drag slope | R-squared | 40y return (Lx)"
)
r, yvol = m.make_days()

print("[A] Change the short rate (L=3, seed 3)")
print(HEAD)
for rf in (0.0, 0.03, 0.05):
    row(f"rate {rf:.0%}", r, rf=rf)
print()

print("[B] Remove 40% from the volatility list (same seed)")
print(HEAD)
row("with 40%", r)
r2, yv2 = m.make_days(vols=m.VOLS[:-1])
print(
    f"(years drawn from the list without 40%: "
    + ", ".join(f"{v:.0%}: {yv2.count(v)}" for v in m.VOLS[:-1])
    + ")"
)
row("without 40%", r2)
print()

print(
    "[C] Change the multiple L (rate 3%). For L=-3 the comparison "
    "with -3 times the index means something else, so read only "
    "drag and drawdown"
)
print(HEAD)
for L in (2.0, 3.0, -3.0):
    row(f"L={L:g}", r, L=L)
print()

print(
    "[D] One third in the 3x fund, the rest at the short rate "
    "(reset monthly) vs index 1x"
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
    "Holding | 1x median return | Mix median return "
    "| Mix behind 1x | Mix -90% drawdown | 3x -90% drawdown"
)
for y in (1, 5, 10):
    w1 = m.windows(P1, mix, y, L=1.0)
    w3 = m.windows(P1, PL3, y)
    print(
        f"{y} yr | {w1['c1_med']:.1%} | {w1['cL_med']:.1%} "
        f"| {w1['below_1x']:.1%} | {w1['mdd90']:.1%} "
        f"| {w3['mdd90']:.1%}"
    )
print(
    f"40-year annual return: 1x {P1[-1] ** (1 / m.YEARS) - 1:.1%}, "
    f"mix {mix[-1] ** (1 / m.YEARS) - 1:.1%}, "
    f"3x {PL3[-1] ** (1 / m.YEARS) - 1:.1%}"
)
print()

print("[E] Same setting, only the seed changes (L=3, rate 3%)")
print(HEAD)
for seed in (3, 4, 5, 6, 7):
    rs, ys = m.make_days(seed=seed)
    row(f"seed {seed} (years at 40%: {ys.count(0.40)})", rs)
