"""Ch. 14 sensitivity: how the coin bounds move with wealth and the heads
gain, which variants of the range rule match the screen, and how often the CE
top two change with the data (seed).

Imports the functions of ch14_try.py. Standard library only.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ch14_try as c  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8")

print("Sens. 1. Four bounds by wealth multiple W (the KRW 100M stake is 1/W "
      "of wealth), heads +30M")
print("W | -10M | -15M | -20M | -25M")
for w in (1, 1.5, 2, 3, 5, 10):
    b = [c.indiff_gamma(L, 0.30, w) for _, L in c.COIN[1:]]
    print(f"{w:g} | " + " | ".join(f"{g:.2f}" for g in b))

print("\nSens. 2. Four bounds by the size of the heads gain (W=1)")
print("heads | -10M | -15M | -20M | -25M")
for gain in (0.20, 0.25, 0.30, 0.40, 0.50):
    b = [c.indiff_gamma(L, gain, 1.0) for _, L in c.COIN[1:]]
    print(f"+{gain * 100:,.0f}M | " + " | ".join(
        "never taken (all γ>0)" if g < 0.02 else f"{g:.2f}" for g in b))

print("\nSens. 3. Eight variants of the range rule: matches with the three "
      "captures (-10, -35, -50%)")
print("drawdown | neighbor | bound | -10% | -20% | -35% | -50% | matches")
for use in ("deeper", "krw", "usd"):
    for nb in (True, False):
        for strict in (False, True):
            if use != "deeper" and strict:
                continue
            labs = {v: c.label(*c.valley_range(v, neighbor=nb, use=use, strict=strict)) for v in c.VALLEYS}
            hit = sum(labs[v] == c.SITE_RANGE[v] for v in (-10, -35, -50))
            name = {"deeper": "deeper", "krw": "won only",
                    "usd": "dollar only"}[use]
            print(f"{name} | {'one step down' if nb else 'top only'} | "
                  f"{'<' if strict else '<='} | "
                  + " | ".join(labs[v] for v in c.VALLEYS) + f" | {hit}/3")

print("\nSens. 4. How the CE top two move with the synthetic data (seeds 1-20)")
targets = {0.66: (5, 4), 2.35: (5, 4), 8: (3, 2)}
cnt = {g: {} for g in targets}
same = {g: 0 for g in targets}
for sd in range(1, 21):
    X = c.make_krw(seed=sd)
    R = {m: c.run(X, c.WEIGHTS[m]) for m in range(1, 6)}
    for g, site in targets.items():
        ces = sorted(((c.ce(R[m], g), m) for m in range(1, 6)), reverse=True)
        top = (ces[0][1], ces[1][1])
        cnt[g][top] = cnt[g].get(top, 0) + 1
        same[g] += top == site
for g in targets:
    dist = ", ".join(f"({a},{b}) x{n}" for (a, b), n in
                     sorted(cnt[g].items(), key=lambda kv: -kv[1]))
    print(f"γ {g}: same top two as screen {same[g]}/20 | counts: {dist}")
