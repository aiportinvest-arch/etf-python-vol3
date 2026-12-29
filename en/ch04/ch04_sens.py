"""Chapter 4 sensitivity: change the reversion strength and trend (as
the main book suggests), costs and the random seed, and rerun.

Calls the functions of ch04_try.py (standard library only).
Usage: python -I ch04_sens.py
"""

import os
import statistics
import sys

# -I leaves the script folder off the path, so add it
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
    "Changed                 12m/1m(NW t)  12m/60m mean  median "
    " 36m/60m  runs 5y won 5y median"
)

print("[Test 1] Reversion and trend strength (seed 4, base costs)")
print(HEAD)
for rv in (0.0, 0.0125, 0.025, 0.04):
    for tr in (0.0, 0.0045):
        line(f"rev {rv:<6} trend {tr}", key_numbers(rv, tr))
print()

print(
    "[Test 2] Only the seed changes (reversion 0.025, "
    "trend 0.0045)"
)
print(HEAD)
for sd in (1, 2, 3, 4, 5, 6):
    line(f"seed {sd}", key_numbers(0.025, 0.0045, sd))
print()

print("[Test 3] Costs (seed 4, base model)")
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
        f"fee {fee:.1%} trade {tc:.1%}", key_numbers(0.025, 0.0045)
    )
m.FEE, m.TC = 0.005, 0.001
