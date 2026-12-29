"""Chapter 8: one-month return of a par bond built from one yield
(par) and three yield paths.

Standard library only. Sections 1-5 use hand-set yield paths, no random
numbers. All maturities share one yield (flat curve), so only the
maturity effect remains. Section 6 follows the event rule of the
original cycles_us, section 7 the three measures of stock_bond on
synthetic data (seed 8).
Arguments: python ch08_try.py [end yields of the cut scenarios, comma
separated]  (default 3.5,4.5,5.0)
"""

import calendar
import datetime as dt
import math
import random
import sys

FEE = 0.001
ENDS = (
    [float(x) for x in sys.argv[1].split(",")]
    if len(sys.argv) > 1
    else [3.5, 4.5, 5.0]
)


# ---- 1. original par: buy a new bond with last month's yield as coupon, sell a month later
def par(y, M, fee=FEE):
    """y: list of month-end yields (decimal). Item t of the result is the
    return of buying at t-1 and selling at t (first item None)."""
    out = [None]
    n = 2 * (M - 1 / 12)  # half-years left after one month
    for t in range(1, len(y)):
        c, yt = y[t - 1], y[t]
        p = c / yt * (1 - (1 + yt / 2) ** (-n)) + (1 + yt / 2) ** (
            -n
        )
        out.append(p - 1 + c / 12 - fee / 12)
    return out


def cash(y):
    """Cash: this month's interest set by last month's yield (shift(1))."""
    return [None] + [
        (1 + y[t - 1]) ** (1 / 12) - 1 for t in range(1, len(y))
    ]


def mod_duration(y, M):
    """Modified duration (years) of a par bond (coupon = yield)."""
    return (1 - (1 + y / 2) ** (-2 * M)) / y


def cum(rs):
    v = 1.0
    for r in rs:
        v *= 1 + r
    return v - 1


def path_stats(rs, horizon=80):
    """Max drawdown of the path and month it regains the start value (1)."""
    v, peak, mdd, below, back = 1.0, 1.0, 0.0, False, None
    for t, r in enumerate(rs[:horizon], start=1):
        v *= 1 + r
        peak = max(peak, v)
        mdd = min(mdd, v / peak - 1)
        if v < 1:
            below = True
        elif below and back is None:
            back = t
    return mdd, below, back


# ---- 6. rule of the original cycles_us: first month 0.5p below the 12-month high, over 730 days apart
def month_end(year, month):
    return dt.date(year, month, calendar.monthrange(year, month)[1])


def add_months(year, month, k):
    m = year * 12 + (month - 1) + k
    return m // 12, m % 12 + 1


def cycles(ff, dates, gap_days=730, step=0.5):
    ev = {"cut": [], "hike": []}
    for t in range(12, len(ff)):
        win = ff[t - 12 : t]
        d = dates[t]
        if ff[t] <= max(win) - step and all(
            (d - x).days > gap_days for x in ev["cut"]
        ):
            ev["cut"].append(d)
        if ff[t] >= min(win) + step and all(
            (d - x).days > gap_days for x in ev["hike"]
        ):
            ev["hike"].append(d)
    return ev


# ---- 7. three measures of the original stock_bond on synthetic data ----
def corr(a, b):
    ma, mb = sum(a) / len(a), sum(b) / len(b)
    sab = sum((x - ma) * (y - mb) for x, y in zip(a, b))
    sa = math.sqrt(sum((x - ma) ** 2 for x in a))
    sb = math.sqrt(sum((y - mb) ** 2 for y in b))
    return sab / (sa * sb)


def make_stock_bond(seed=8, years=60, hi_years=range(15, 35)):
    """High-inflation years (hi_years): rising yields drag stocks down.
    Otherwise the reverse (flight to safety)."""
    rng = random.Random(seed)
    y, eq, hi_flag = [0.04], [], []
    for t in range(years * 12):
        hi = (t // 12) in hi_years
        z1, z2 = rng.gauss(0, 1), rng.gauss(0, 1)
        rho = (
            -0.5 if hi else 0.35
        )  # correlation of stock shock and yield change
        sd_y = 0.0035 if hi else 0.0018
        dy = sd_y * z1
        zs = rho * z1 + math.sqrt(1 - rho**2) * z2
        y.append(
            min(
                max(
                    y[-1] + dy + (0.0004 if hi else -0.0001), 0.005
                ),
                0.15,
            )
        )
        eq.append(0.0075 + 0.042 * zs)
        hi_flag.append(hi)
    bd = par(y, 10)[1:]
    return eq, bd, hi_flag, y


def stock_bond(eq, bd, hi_flag):
    n = len(eq)
    roll = [
        corr(eq[t - 36 : t], bd[t - 36 : t])
        for t in range(36, n + 1)
    ]
    cut = sorted(eq)[int(0.1 * n)]
    worst = [i for i in range(n) if eq[i] <= cut]
    yrs = n // 12
    both, both_hi, both_lo, n_hi = [], 0, 0, 0
    for k in range(yrs):
        e = cum(eq[k * 12 : (k + 1) * 12])
        b = cum(bd[k * 12 : (k + 1) * 12])
        flag = e < 0 and b < 0
        both.append(flag)
        if hi_flag[k * 12]:
            n_hi += 1
            both_hi += flag
        else:
            both_lo += flag
    return {
        "corr_full": corr(eq, bd),
        "roll": roll,
        "share_pos": sum(r > 0 for r in roll) / len(roll),
        "bd_in_worst": sum(bd[i] for i in worst) / len(worst),
        "eq_in_worst": sum(eq[i] for i in worst) / len(worst),
        "years": yrs,
        "both_years": [k for k in range(yrs) if both[k]],
        "n_hi": n_hi,
        "share_hi": both_hi / n_hi,
        "share_lo": both_lo / (yrs - n_hi),
    }


def linear(a, b, n):
    return [a + (b - a) * i / n for i in range(n + 1)]


def main():
    sys.stdout.reconfigure(
        encoding="utf-8"
    )  # write output as UTF-8
    print(
        f"Settings: fee {FEE:.1%}/yr, flat curve (one yield for all maturities), cut-scenario end yields {ENDS}"
    )
    print()

    print(
        "[Table 1] Yield moves 1%p in a month | maturity | 2%->3% | 3%->2% | gain when falling / loss when rising"
    )
    for M in (3, 10, 30):
        up = par([0.02, 0.03], M)[1]
        dn = par([0.03, 0.02], M)[1]
        print(
            f"  {M}y | {up:+.1%} | {dn:+.1%} | {abs(dn / up):.2f}x"
        )
    print()

    print(
        "[Table 2] Duration approximation vs formula (30y, start 3%, no fee) | yield change | formula | "
        "approx(-D x dy + c/12) | approx error"
    )
    D = mod_duration(0.03, 30)
    print(
        f"  Modified duration D = {D:.2f} years (at 3%), 3y {mod_duration(0.03, 3):.2f}, 10y {mod_duration(0.03, 10):.2f}"
    )
    for dy in (-0.02, -0.01, -0.0025, 0.0025, 0.01, 0.02):
        exact = par([0.03, 0.03 + dy], 30, fee=0)[1]
        approx = -D * dy + 0.03 / 12
        print(
            f"  {dy * 100:+.2f}%p | {exact:+.2%} | {approx:+.2%} | {(exact - approx) * 100:+.2f}%p"
        )
    print()

    # path imitating 2020-2023: 12 months at 0.7%, to 4.5% over 24 months, then 4.5%
    y = [0.007] * 12 + linear(0.007, 0.045, 24)[1:] + [0.045] * 60
    print(
        f"[Table 3] Yield goes from 0.7% to 4.5% over 2 years ({len(y) - 1} months) | maturity | "
        "cumulative after 4 yrs | max drawdown meanwhile | start value regained (within 80 months)"
    )
    for M in (3, 10, 30, "Cash"):
        rs = (cash(y) if M == "Cash" else par(y, M))[1:]
        mdd, below, back = path_stats(rs)
        rec = (
            "never below"
            if not below
            else (f"month {back}" if back else "no")
        )
        lab = M if M == "Cash" else f"{M}y"
        print(f"  {lab} | {cum(rs[:48]):+.1%} | {mdd:.1%} | {rec}")
    print()

    print(
        "[Table 4] 12 months after the first cut (start 4.5%, straight path) | end yield | 3y | 10y | 30y | 10y-3y | cash"
    )
    for end in ENDS:
        yy = linear(0.045, end / 100, 12)
        r3, r10, r30 = (cum(par(yy, M)[1:]) for M in (3, 10, 30))
        cs = cum(cash(yy)[1:])
        print(
            f"  4.5% -> {end:.1f}% | {r3:+.1%} | {r10:+.1%} | {r30:+.1%} | {(r10 - r3) * 100:+.1f}%p | {cs:+.1%}"
        )
    print()

    print(
        "[Table 5] Event rule (original cycles_us), hand path | event | dates"
    )
    ff, dates = [], []
    yr, mo = 2017, 1
    plan = (
        [1.0] * 12
        + linear(1.0, 2.5, 12)[1:]
        + [2.5] * 6
        + linear(2.5, 1.5, 6)[1:]
        + [1.5] * 12
        + linear(1.5, 0.25, 3)[1:]
        + [0.25] * 18
        + linear(0.25, 5.25, 16)[1:]
        + [5.25] * 14
        + linear(5.25, 4.25, 8)[1:]
        + [4.25] * 8
    )
    for k, v in enumerate(plan):
        yy_, mm_ = add_months(yr, mo, k)
        dates.append(month_end(yy_, mm_))
        ff.append(v)
    ev = cycles(ff, dates)
    print(
        f"  Hand path {dates[0]:%Y-%m} to {dates[-1]:%Y-%m}, {len(ff)} months"
    )
    print("  Cuts:  " + ", ".join(f"{d:%Y-%m}" for d in ev["cut"]))
    print("  Hikes: " + ", ".join(f"{d:%Y-%m}" for d in ev["hike"]))
    a, b, c_ = (
        month_end(2019, 1),
        month_end(2021, 1),
        month_end(2023, 1),
    )
    print(
        f"  Days in 24 months: {a} to {b} = {(b - a).days} days, {b} to {c_} = {(c_ - b).days} days "
        "(rule: more than 730)"
    )
    print()

    eq, bd, hi_flag, yv = make_stock_bond()
    s = stock_bond(eq, bd, hi_flag)
    print(
        "[Table 6] Stocks and 10y bond (synthetic, seed 8, years 15-34 of 60 are high inflation) | value"
    )
    print(
        f"  Full-period monthly correlation | {s['corr_full']:+.2f}"
    )
    print(
        f"  Share with positive 36-month rolling correlation | {s['share_pos']:.1%}"
    )
    hi_roll = [
        r for t, r in enumerate(s["roll"]) if hi_flag[t + 35]
    ]
    lo_roll = [
        r for t, r in enumerate(s["roll"]) if not hi_flag[t + 35]
    ]
    print(
        f"  of which high / low inflation periods | {sum(r > 0 for r in hi_roll) / len(hi_roll):.1%} / {sum(r > 0 for r in lo_roll) / len(lo_roll):.1%}"
    )
    print(
        f"  Worst 10% stock months: stock mean | {s['eq_in_worst']:+.2%}, bond mean {s['bd_in_worst']:+.2%}"
    )
    print(
        f"  Years with both negative | {len(s['both_years'])}/{s['years']} (year no. {', '.join(str(k) for k in s['both_years'])})"
    )
    print(
        f"  Share of {s['n_hi']} high-inflation years / other {s['years'] - s['n_hi']} years | {s['share_hi']:.1%} / {s['share_lo']:.1%}"
    )


if __name__ == "__main__":
    main()
