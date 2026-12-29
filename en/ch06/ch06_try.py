"""Chapter 6: hedged (H) or unhedged, the choice of a won investor.

Rewrites, with the standard library only, the flow of build (the two
series), stats (performance and certainty equivalent) and period
(FX correlation, crisis months, 60-month windows) in ch06_fx_hedge.py.

Synthetic data (seed 6, 1998-01 to 2026-08, 344 months):
- monthly USD returns of stocks and of 10-year Treasuries
- FX change (KRW per USD, + means a weaker won): negatively tied to
  stocks; in months when stocks fall more than 5% the won weakens more
- Korea minus US short-rate gap (carry): four segments set by hand,
  imitating the main book's segment averages

Usage: python -I ch06_try.py [carry of the first segment]  default 0.027
"""

import math
import random
import statistics
import sys

FEE, FRICTION = 0.001, 0.002  # same as line 21 of the original
N = 344  # 1998-01 to 2026-08
CARRY_FIRST = float(sys.argv[1]) if len(sys.argv) > 1 else 0.027
SEGMENTS = [
    (120, None),
    (144, 0.010),
    (36, 0.005),
    (44, -0.015),
]  # (months, annual carry). None = first value


def label(t):
    y, m = divmod(t, 12)
    return f"{1998 + y}-{m + 1:02d}"


def carry_path(first=CARRY_FIRST):
    out = []
    for n, v in SEGMENTS:
        out += [first if v is None else v] * n
    return out


# ---- 1. Synthetic USD returns and exchange rate ---------------------
def make_data(seed=6, fx_beta=0.35, crisis_fx=0.03):
    rng = random.Random(seed)
    eq = [0.0075 + 0.044 * rng.gauss(0, 1) for _ in range(N)]
    bd = [0.0035 + 0.021 * rng.gauss(0, 1) for _ in range(N)]
    fx = []
    for t in range(N):
        f = -fx_beta * (eq[t] - 0.0075) + 0.022 * rng.gauss(0, 1)
        if eq[t] <= -0.05:
            f += crisis_fx  # extra won weakness in crisis months
        fx.append(f)
    mlog = statistics.mean(math.log1p(f) for f in fx)
    fx = [
        math.expm1(math.log1p(f) - mlog) for f in fx
    ]  # end rate = start rate
    return eq, bd, fx


# ---- 2. The two series (lines 184-186 of the original build) --------
def build(
    eq, bd, fx, carry, friction=FRICTION, fee=FEE, hedge_ratio=1.0
):
    """Unhedged uh = (1+r)(1+fx)-1-fee, hedged h = r + carry/12
    - friction/12 - fee/12. hedge_ratio below 1 blends the two."""
    s = {}
    for name, r in (("eq", eq), ("bd", bd)):
        uh = [
            (1 + r[t]) * (1 + fx[t]) - 1 - fee / 12
            for t in range(N)
        ]
        h = [
            r[t] + carry[t] / 12 - friction / 12 - fee / 12
            for t in range(N)
        ]
        s[f"{name}_uh"] = uh
        s[f"{name}_h"] = [
            hedge_ratio * h[t] + (1 - hedge_ratio) * uh[t]
            for t in range(N)
        ]
    return s


# ---- 3. Performance and certainty equivalent (original stats) -------
def stats(r):
    w, peak, mdd, cur, longest = 1.0, 1.0, 0.0, 0, 0
    for x in r:
        w *= 1 + x
        peak = max(peak, w)
        dd = w / peak - 1
        mdd = min(mdd, dd)
        cur = cur + 1 if dd < 0 else 0
        longest = max(longest, cur)

    def ce(g):
        """Monthly CE from the mean of (1+r)^(1-g), then annualized."""
        m = statistics.mean((1 + x) ** (1 - g) for x in r)
        return (m ** (1 / (1 - g))) ** 12 - 1

    return {
        "cagr": w ** (12 / len(r)) - 1,
        "vol": statistics.stdev(r) * math.sqrt(12),
        "mdd": mdd,
        "under": longest,
        "ce3": ce(3),
        "ce5": ce(5),
    }


def corr(a, b):
    ma, mb = statistics.mean(a), statistics.mean(b)
    sa = math.sqrt(sum((x - ma) ** 2 for x in a))
    sb = math.sqrt(sum((y - mb) ** 2 for y in b))
    return sum((x - ma) * (y - mb) for x, y in zip(a, b)) / (
        sa * sb
    )


def roll_diff(h, uh, n=60):
    """(hedged minus unhedged annual return) for every n-month window."""
    out = []
    for s in range(len(h) - n + 1):
        ph = math.prod(1 + x for x in h[s : s + n]) ** (12 / n)
        pu = math.prod(1 + x for x in uh[s : s + n]) ** (12 / n)
        out.append(ph - pu)
    return out


def quant(x, q):
    xs = sorted(x)
    k = (len(xs) - 1) * q
    lo = int(k)
    return xs[lo] + (xs[min(lo + 1, len(xs) - 1)] - xs[lo]) * (
        k - lo
    )


def ann(r):
    return math.prod(1 + x for x in r) ** (12 / len(r)) - 1


def main():
    eq, bd, fx = make_data()
    carry = carry_path()
    s = build(eq, bd, fx, carry)
    print(
        f"Synthetic {N} months ({label(0)} to {label(N - 1)}), seed 6, first carry {CARRY_FIRST:.1%}, "
        f"friction {FRICTION:.2%}, fee {FEE:.2%}"
    )
    print(
        f"In USD: stocks {ann(eq):.1%}/yr, bonds {ann(bd):.1%}/yr, "
        f"KRW/USD cumulative change {math.prod(1 + x for x in fx) - 1:+.1%}"
    )
    print()
    print("[Table 1] Performance and certainty equivalent")
    print(
        "Asset  Type      Return    Vol  Max DD  Underwater  CE(g=3)  CE(g=5)"
    )
    for a, an in (("eq", "Stock"), ("bd", "Bond ")):
        for v, vn in (("uh", "unhedged"), ("h", "hedged  ")):
            st = stats(s[f"{a}_{v}"])
            print(
                f"{an}  {vn} {st['cagr']:6.1%} {st['vol']:6.1%} {st['mdd']:7.1%} {st['under']:11d} {st['ce3']:8.1%} {st['ce5']:8.1%}"
            )
    print()
    crash = [t for t in range(N) if eq[t] <= -0.05]
    print("[Table 2] How much they move with the exchange rate")
    print(
        f"  Correlation with FX: stocks {corr(eq, fx):+.2f}, bonds {corr(bd, fx):+.2f}"
    )
    print(
        f"  {len(crash)} months with stocks down more than 5%: mean FX change {statistics.mean(fx[t] for t in crash):+.1%}"
        f", mean stock (USD) {statistics.mean(eq[t] for t in crash):+.1%}"
    )
    w12 = min(
        range(N - 11),
        key=lambda k: math.prod(1 + x for x in eq[k : k + 12]),
    )
    seg = slice(w12, w12 + 12)
    print(
        f"  Worst 12 months for stocks ({label(w12)} to {label(w12 + 11)}): USD {math.prod(1 + x for x in eq[seg]) - 1:+.1%}, "
        f"unhedged {math.prod(1 + x for x in s['eq_uh'][seg]) - 1:+.1%}, hedged {math.prod(1 + x for x in s['eq_h'][seg]) - 1:+.1%}"
    )
    print()
    print(
        "[Table 3] 60-month windows, hedged minus unhedged annual return"
    )
    for a, an in (("eq", "Stocks"), ("bd", "Bonds")):
        d = roll_diff(s[f"{a}_h"], s[f"{a}_uh"])
        print(
            f"  {an}: {len(d)} windows, p10 {quant(d, 0.1):+.1%}p, median {quant(d, 0.5):+.1%}p, "
            f"p90 {quant(d, 0.9):+.1%}p, hedged better {sum(v > 0 for v in d) / len(d):.0%}"
        )
    print()
    print(
        "[Table 4] Carry by segment and stock (hedged - unhedged), annual"
    )
    start = 0
    for n, v in SEGMENTS:
        sl = slice(start, start + n)
        c = statistics.mean(carry[sl])
        dh = ann(s["eq_h"][sl]) - ann(s["eq_uh"][sl])
        print(
            f"  {label(start)} to {label(start + n - 1)}  carry {c:+.1%}p  H-UH {dh:+.1%}p  "
            f"FX cumulative {math.prod(1 + x for x in fx[sl]) - 1:+.1%}"
        )
        start += n
    print()
    # extra cost implied by the main book's validation figures
    act, mod, months = -0.138, -0.108, 45
    gap = (math.log1p(act) - math.log1p(mod)) / (months / 12)
    print(
        "[Table 5] Extra cost implied by the main book's validation (arithmetic)"
    )
    print(
        f"  45-month cumulative: actual {act:+.1%}, model {mod:+.1%} -> actual lags by {gap:+.2%}p a year"
    )
    print(
        f"  Adding this to the model friction {FRICTION:.2%} gives {FRICTION - gap:.2%} a year"
    )


if __name__ == "__main__":
    main()
