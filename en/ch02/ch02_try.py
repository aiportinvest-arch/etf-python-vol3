"""Chapter 2, try it: synthetic covered call, an inflated VIX, fitting
k and testing it out of sample, and retirement withdrawals.

Standard library only. It makes a synthetic index (seed 2, 440 months)
and sets a "true volatility" for every month.
"Actual" covered call = selling calls priced with the true volatility
(the role of the Cboe index).
"Synthetic VIX" = true volatility x (1.25 + AMP*sin(t/70) + noise).
The first design uses this VIX as it is.
Argument: python ch02_try.py [AMP]   (default 0.10; 0 means the
inflation does not vary over time)
"""

import math
import random
import sys

AMP = float(sys.argv[1]) if len(sys.argv) > 1 else 0.10
T, CAL = 440, 143  # months; fit span (143 = 1990-02..2001-12)
FEE_CC, FEE_IDX, OPT_COST = 0.0035, 0.001, 0.02
RF, Q = 0.03, 0.018  # short rate, dividend yield (annual, fixed)
CAP, PASS = (
    0.01,
    0.015,
)  # monthly payout cap, pass mark (return gap)
GRID_K = [round(0.50 + 0.05 * i, 2) for i in range(11)]


# ---- 1. Black-Scholes call ----------------------------------------
def ncdf(x):
    return 0.5 * (1 + math.erf(x / math.sqrt(2)))


def bs_call(S, K, T, r, q, s):
    d1 = (math.log(S / K) + (r - q + 0.5 * s * s) * T) / (
        s * math.sqrt(T)
    )
    d2 = d1 - s * math.sqrt(T)
    return S * math.exp(-q * T) * ncdf(d1) - K * math.exp(
        -r * T
    ) * ncdf(d2)


# ---- 2. synthetic market: index, true vol, inflated VIX -----------
def make_market(amp=AMP, seed=2):
    rng = random.Random(seed)
    S, vol, vix = [100.0], [], []
    v = 0.16
    for t in range(T):
        v = min(
            max(
                0.16 + 0.75 * (v - 0.16) + rng.gauss(0, 0.035), 0.08
            ),
            0.70,
        )
        infl = 1.25 + amp * math.sin(t / 70) + rng.gauss(0, 0.04)
        vol.append(v)
        vix.append(v * infl)
        # expected price return about 7.5% a year, dividends apart
        mu = 0.075 / 12 - 0.5 * v * v / 12
        S.append(
            S[-1]
            * math.exp(mu + v / math.sqrt(12) * rng.gauss(0, 1))
        )
    return S, vol, vix


# ---- 3. one month of covered call (same formula as simulate) ------
def simulate(S, iv, m, c, fee=FEE_CC, cost=OPT_COST, skew=1.0):
    out = []
    for t in range(1, len(S)):
        S0, S1 = S[t - 1], S[t]
        K = S0 * (1 + m)
        C = bs_call(
            S0, K, 1 / 12, math.log1p(RF), Q, iv[t - 1] * skew
        )
        prem = c * C * (1 - cost)
        div = S0 * Q / 12
        r_cc = (
            S1
            - S0
            + div
            + prem * (1 + RF / 12)
            - c * max(S1 - K, 0)
        ) / S0 - fee / 12
        dist = (div + prem) / S0
        r_idx = (S1 - S0 + div) / S0 - FEE_IDX / 12
        out.append(
            {
                "r_cc": r_cc,
                "dist": dist,
                "r_price": r_cc - dist,
                "r_idx": r_idx,
            }
        )
    return out


def with_policy(rows, policy, cap=CAP):
    if policy != "capped":
        return rows
    return [
        {
            **o,
            "dist": min(o["dist"], cap),
            "r_price": o["r_cc"] - min(o["dist"], cap),
        }
        for o in rows
    ]


def cagr(rs):
    g = 1.0
    for x in rs:
        g *= 1 + x
    return g ** (12 / len(rs)) - 1


def capture(rows):
    up = [o for o in rows if o["r_idx"] > 0]
    dn = [o for o in rows if o["r_idx"] <= 0]
    m = lambda xs, k: sum(o[k] for o in xs) / len(xs)
    return (
        m(up, "r_cc") / m(up, "r_idx"),
        m(dn, "r_cc") / m(dn, "r_idx"),
    )


# ---- 4. fit k and test it out of sample ---------------------------
def diff(S, vix, vol, m, k, a, b):
    syn = [
        o["r_cc"] for o in simulate(S, vix, m, 1.0, 0.0, 0.0, k)
    ][a:b]
    act = [
        o["r_cc"] for o in simulate(S, vol, m, 1.0, 0.0, 0.0, 1.0)
    ][a:b]
    return cagr(syn) - cagr(act)


def calibrate(S, vol, vix):
    cal = {k: diff(S, vix, vol, 0.02, k, 0, CAL) for k in GRID_K}
    oos = {k: diff(S, vix, vol, 0.02, k, CAL, T) for k in GRID_K}
    k_star = min(GRID_K, key=lambda k: abs(cal[k]))
    return cal, oos, k_star


# ---- 5. three retirees: A spends payouts, B sells the index for ---
# ----    the same money, C takes 4% of the starting sum ----------
def retirement(rows, start, n=240, infl=0.025):
    a = b = c = 1.0
    for t in range(start, start + n):
        o = rows[t]
        pay = a * o["dist"]
        a = a * (1 + o["r_price"])
        b = max(b * (1 + o["r_idx"]) - pay, 0.0)
        c = max(c * (1 + o["r_idx"]) - 0.04 / 12, 0.0)
    real = (1 + infl) ** (-n / 12)
    return a * real, b * real, c * real


def median(xs):
    xs = sorted(xs)
    k = len(xs) // 2
    return xs[k] if len(xs) % 2 else (xs[k - 1] + xs[k]) / 2


def main():
    S, vol, vix = make_market()
    print(
        f"Setup: months {T}, fit span first {CAL} months, "
        f"inflation swing AMP={AMP}, pass mark ±{PASS:.1%}"
    )
    print(
        f"Synthetic data: mean true volatility {sum(vol) / T:.1%}, "
        f"mean synthetic VIX {sum(vix) / T:.1%}, "
        f"mean VIX/true, fit span "
        f"{sum(vix[t] / vol[t] for t in range(CAL)) / CAL:.3f}, "
        f"test span "
        f"{sum(vix[t] / vol[t] for t in range(CAL, T)) / (T - CAL):.3f}"
    )
    print(
        f"First design (k=1.00), 2% OTM synthetic - actual = "
        f"{diff(S, vix, vol, 0.02, 1.0, 0, T):+.2%}/yr (whole span)"
    )
    print()
    cal, oos, k_star = calibrate(S, vol, vix)
    print("k | Gap, fit span | Gap, test span | Verdict")
    for k in GRID_K:
        print(
            f"{k:.2f} | {cal[k]:+.2%} | {oos[k]:+.2%} "
            f"| {'pass' if abs(oos[k]) <= PASS else 'fail'}"
        )
    print(f"k* chosen on the fit span = {k_star:.2f}")
    atm = diff(S, vix, vol, 0.0, k_star, 0, T)
    print(
        f"k* tested at the money (ATM), whole span: gap {atm:+.2%} "
        f"-> {'pass' if abs(atm) <= PASS else 'fail'}"
    )
    print()
    rows = with_policy(
        simulate(S, vix, 0.0, 1.0, skew=k_star), "capped"
    )
    raw = simulate(S, vix, 0.0, 1.0, skew=k_star)
    up, dn = capture(rows)
    print(
        "Item | Value (k*, ATM, 100% cover, fee 0.35%, "
        "option cost 2%)"
    )
    print(
        f"Index total return (annual) | "
        f"{cagr([o['r_idx'] for o in rows]):.1%}"
    )
    print(
        f"Covered call total return (annual) | "
        f"{cagr([o['r_cc'] for o in rows]):.1%}"
    )
    print(
        f"Payout rate (all paid out, annual) | "
        f"{sum(o['dist'] for o in raw) / len(raw) * 12:.1%}"
    )
    print(
        f"Payout rate (cap 1%/month, annual) | "
        f"{sum(o['dist'] for o in rows) / len(rows) * 12:.1%}"
    )
    print(
        f"Principal change after payout (capped, annual) | "
        f"{cagr([o['r_price'] for o in rows]):.1%}"
    )
    print(f"Up capture | {up:.0%}")
    print(f"Down capture | {dn:.0%}")
    print()
    starts = list(range(0, T - 240 + 1, 12))
    res = [retirement(rows, s) for s in starts]
    print(
        f"20 years of retirement ({len(starts)} starts, 12 months "
        f"apart, real at 2.5% inflation, starting sum 1)"
    )
    print(
        f"A spends covered call payouts: real principal left, median "
        f"{median([x[0] for x in res]):.2f}, "
        f"min {min(x[0] for x in res):.2f}"
    )
    print(
        f"B sells the index for the same money: median "
        f"{median([x[1] for x in res]):.2f}, "
        f"min {min(x[1] for x in res):.2f}"
    )
    print(
        f"C takes 4% of the starting sum from the index: median "
        f"{median([x[2] for x in res]):.2f}, "
        f"min {min(x[2] for x in res):.2f}"
    )
    print(
        f"Share of windows where B has more left than A = "
        f"{sum(x[1] > x[0] for x in res) / len(res):.0%}"
    )


if __name__ == "__main__":
    main()
