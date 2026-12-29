"""Chapter 12 sensitivity: data length, block length, number of draws
and tolerable drawdown.

Calls ch12_try.py. Same seed, so the first 300 months of T=1200 are the
T=300 history.
"""

import os
import statistics
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ch12_try as c  # noqa: E402


def build(T):
    X = c.make_blocks(T)
    return {
        f"{m}:plain": c.run_path(X, base)[0]
        for m, (_, base) in c.LADDER.items()
    }


def summary(rows):
    width = statistics.mean(
        (hi - lo) * 100 for *_, lo, hi, _d in rows
    )
    n = sum(r[7] for r in rows)
    firsts = " ".join(f"{r[0]}:{r[2]}" for r in rows)
    return width, n, firsts


print("[1] Data length T (fixed weights, 300 draws, block 12)")
print("T | mean 95% width | separable γ | first place by γ")
for T in (300, 600, 1200):
    rows = c.gamma_table(build(T), nb=300, sets=("plain",))
    w, n, f = summary(rows)
    print(
        f"{T} mo ({T // 12} yr) | {w:.2f}pp | {n}/{len(rows)} | {f}"
    )
print()
print("Verdicts by γ at T=1200")
for g, sset, b, ru, gap, lo, hi, d in c.gamma_table(
    build(1200), nb=300, sets=("plain",)
):
    print(
        f"γ={g} | {b} vs {ru} | {gap * 100:+.2f}pp | {lo * 100:+.2f} ~ {hi * 100:+.2f}pp | {'yes' if d else 'no'}"
    )
print()
S300 = build(300)
print("[2] Block length (T=300, 500 draws)")
print("block | mean 95% width | separable γ")
for bl in (1, 3, 6, 12, 24):
    rows = c.gamma_table(S300, nb=500, block=bl, sets=("plain",))
    w, n, _ = summary(rows)
    print(f"{bl} mo | {w:.2f}pp | {n}/{len(rows)}")
print()
print("[3] Number of draws (T=300, block 12): 95% interval at γ=2")
for nb in (200, 500, 2000):
    rows = c.gamma_table(S300, nb=nb, gammas=[2], sets=("plain",))
    g, s, b, ru, gap, lo, hi, d = rows[0]
    print(
        f"{nb} draws | {b} vs {ru} | {lo * 100:+.2f} ~ {hi * 100:+.2f}pp"
    )
print()
print("[4] Range by tolerable drawdown (synthetic sample, T=300)")
deep = {m: c.stats(S300[f"{m}:plain"])["mdd"] for m in c.LADDER}
print(
    "max drawdown by model: "
    + ", ".join(f"{m} {v:.1%}" for m, v in deep.items())
)
for tol in (-0.05, -0.10, -0.15, -0.20, -0.25, -0.35):
    print(
        f"tolerable {tol:.0%} → {'~'.join(c.pick_range(tol, deep)) or 'none (cash)'}"
    )
