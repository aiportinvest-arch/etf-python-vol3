"""Chapter 15 sensitivity: how the 10/50/90% range moves with the addition rate, block
    length, path count and horizon.

Uses the functions of ch15_try.py (same synthetic history, same seed).
Run: python ch15_sens.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ch15_try as c  # noqa: E402

X = c.make_history()


def row(fin, paid):
    q = [c.pct(fin, p) * 10000 for p in (10, 50, 90)]
    below = sum(v < paid for v in fin) / len(fin) * 100
    return q, below


print("[A] Monthly addition (10 years, block 12, 2000 paths), KRW")
print("  add   model        10%         50%         90%    put in   below")
for cb in (0.0, 0.005, 0.01, 0.02):
    res = c.range10(X, contrib=cb, keys=["M2", "M5"])
    paid = 1 + cb * 120
    for k in ("M2", "M5"):
        q, b = row(res[k], paid)
        print(f"  {cb*100:3.1f}%  {k}   {c.won(q[0]):>11} {c.won(q[1]):>11} {c.won(q[2]):>11}  {c.won(paid*10000):>9}  {b:5.1f}%")

print()
print("[B] Mean block length (10 years, addition 1%, 2000 paths); 1 month = independent draws")
print("  block model        10%         50%         90%   90%/10%   below")
for bl in (1, 3, 12, 36):
    res = c.range10(X, block=bl, keys=["M2", "M5"])
    for k in ("M2", "M5"):
        q, b = row(res[k], 2.2)
        print(f"  {bl:>3}mo  {k}   {c.won(q[0]):>11} {c.won(q[1]):>11} {c.won(q[2]):>11}   {q[2]/q[0]:.2f}x   {b:5.1f}%")

print()
print("[C] Paths and seed (M5, 10 years, addition 1%): how much the numbers move")
print("  paths  seed+       10%         50%         90%")
for n in (500, 2000, 8000):
    for sd in (0, 1, 2):
        res = c.range10(X, n=n, seed=c.SEED + 100 * sd, keys=["M5"])
        q, _ = row(res["M5"], 2.2)
        print(f"  {n:>5}  {sd:>3}   {c.won(q[0]):>11} {c.won(q[1]):>11} {c.won(q[2]):>11}")

print()
print("[D] Horizon (addition 1%, block 12, 1000 paths): multiple of start, site 3D cell in brackets")
SITE3D = {"M2": {5: (1.891, 2.118, 2.357), 10: (3.168, 3.679, 4.247), 20: (7.274, 8.949, 10.949)},
          "M5": {5: (1.813, 2.469, 3.374), 10: (3.275, 4.898, 7.543), 20: (8.922, 15.890, 29.622)}}
for yrs in (5, 10, 20):
    res = c.range10(X, n=1000, years=yrs, keys=["M2", "M5"])
    for k in ("M2", "M5"):
        q = [c.pct(res[k], p) for p in (10, 50, 90)]
        s = SITE3D[k][yrs]
        print(f"  {yrs:>2}y {k}  " + "  ".join(f"{a:6.2f}x({b:.2f})" for a, b in zip(q, s)))

print()
print("[E] If only the won-sample max drop set the range")
print("    ('deeper of the two' in reason() replaced by the won value)")
deep_both = dict(c.SITE_MDD)
c.SITE_MDD = {m: (v[0], v[0]) for m, v in deep_both.items()}
for v in (-10, -20, -35, -50):
    head, _, rg = c.reason(v)
    print(f"  dip {c.fmt(v, 0)}%  won only: range {rg[0]}~{rg[1]}\n      ({head})")
c.SITE_MDD = deep_both
for v in (-10, -20, -35, -50):
    head, _, rg = c.reason(v)
    print(f"  dip {c.fmt(v, 0)}%  deeper of the two: range {rg[0]}~{rg[1]}")
