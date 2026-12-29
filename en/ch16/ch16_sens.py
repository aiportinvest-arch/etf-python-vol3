"""Chapter 16 sensitivity: withdrawal rate, start year, inflating the withdrawal and horizon.

Uses draw_table of ch16_try.py (same synthetic history). Paths are cut to 600.
Run: python ch16_sens.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ch16_try as d  # noqa: E402

c = d.c
X = c.make_history()
N = 600

RATES = (0.03, 0.04, 0.05, 0.06, 0.08)
print("[A] Withdrawal rate and start year (after 30 years, no inflation adjustment)")
print("    upper line = chance of running out, lower line = bottom 10% left (KRW 100M)")
print("                  " + "".join(f"{r*100:>7.0f}%" for r in RATES))
for start in (5, 10, 20):
    t = d.draw_table(X, ["M2", "M5"], RATES, start=start, horizon=30, n=N)
    for k in ("M2", "M5"):
        print(f"  start {start:>2}y {k} " + "".join(f"{t[(k, r)][0]:>7.1f}%" for r in RATES))
        print("                  " + "".join(f"{t[(k, r)][1] / 10000:>8.2f}" for r in RATES))

print()
print("[B] Withdrawal raised 2.5% a year (start after 10 years)")
print("    horizon, raise, model, rate  run out  bottom 10%  median (KRW 100M)")
for hz in (30, 40):
    for infl in (0.0, 0.025):
        t = d.draw_table(X, ["M2", "M5"], (0.04, 0.05), start=10, horizon=hz, n=N, infl=infl)
        for k in ("M2", "M5"):
            for r in (0.04, 0.05):
                ru, p10, p50 = t[(k, r)]
                print(f"  {hz}y raise {infl*100:3.1f}% {k} {r*100:.0f}%   {ru:6.1f}%  {p10 / 10000:8.2f}  {p50 / 10000:8.2f}")
