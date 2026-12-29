"""Chapter 2 sensitivity: inflation swing, strike and cover ratio,
option cost, payout cap and random seed."""

import os
import sys

# lets "python -I" find ch02_try
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ch02_try as m

S, vol, vix = m.make_market()
_, _, K0 = m.calibrate(S, vol, vix)

print(
    "[A] Change AMP, the time swing of the VIX inflation (seed 2)"
)
print(
    "AMP | VIX/true (fit) | VIX/true (test) | k* | Gap, fit "
    "| Gap, test | Verdict"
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
        f"| {'pass' if abs(oos[k]) <= m.PASS else 'fail'}"
    )
print()

print(
    f"[B] Nine mixes of strike and cover (k*={K0:.2f}, fee 0.35%, "
    f"option cost 2%, all paid out)"
)
print(
    "Strike | Cover | Total return | Payout rate | Principal "
    "after payout | Up capture | Down capture"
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
print(f"(index total return over the same span {idx:.1%})")
print()

print("[C] Share lost when selling the option (ATM, 100% cover)")
print("Option cost | Covered call total return | Gap to index")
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
    "[D] Monthly payout cap (ATM, 100% cover): real principal of "
    "retiree A after 20 years, median"
)
print(
    "Cap (monthly) | Payout rate | Principal after payout "
    "| A median | B median"
)
raw = m.simulate(S, vix, 0.0, 1.0, skew=K0)
for cap in (0.006, 0.008, 0.010, 0.012, 1.0):
    rows = m.with_policy(raw, "capped", cap)
    res = [
        m.retirement(rows, s) for s in range(0, m.T - 240 + 1, 12)
    ]
    lab = "none" if cap >= 1 else f"{cap:.1%}"
    print(
        f"{lab} | "
        f"{sum(o['dist'] for o in rows) / len(rows) * 12:.1%} | "
        f"{m.cagr([o['r_price'] for o in rows]):+.1%} | "
        f"{m.median([x[0] for x in res]):.2f} "
        f"| {m.median([x[1] for x in res]):.2f}"
    )
print()

print("[E] Same setting (AMP 0.10), only the seed changes")
print("Seed | k* | Gap, fit | Gap, test | Verdict")
for seed in (2, 3, 4, 5, 6):
    s_, v_, x_ = m.make_market(seed=seed)
    cal, oos, k = m.calibrate(s_, v_, x_)
    print(
        f"{seed} | {k:.2f} | {cal[k]:+.2%} | {oos[k]:+.2%} "
        f"| {'pass' if abs(oos[k]) <= m.PASS else 'fail'}"
    )
