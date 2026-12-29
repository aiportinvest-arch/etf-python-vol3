"""Chapter 4, try it: following a hot theme (recent winner industries).

On synthetic 49 industries over 100 years (1,200 months from 1926-07,
seed 4) it rewrites, with the standard library only, the flow of
monthly_strategy, event_study, extreme_runs and nw_t in the original
ch04_theme_chasing.py. No network, no files read.

Usage:  python -I ch04_try.py [reversion] [trend]
        defaults 0.025, 0.0045 (arguments rerun with those values)
"""

import math
import random
import statistics
import sys

# ---- 1. assumptions (same values as original lines 26-28) ---------
FEE, TC = 0.005, 0.001  # theme ETF fee 0.5%/yr, 0.1% per switch
HOLD, FORM, TOPN = [1, 12, 36, 60], [12, 36], [1, 3]
N_IND, T = 49, 1200  # 49 industries, 100 years
EXTREME = 0.60  # extreme run mark (+60 points, fits this data)

# strength of the pull back
REVERT = float(sys.argv[1]) if len(sys.argv) > 1 else 0.025
# size of the trend shock
TREND = float(sys.argv[2]) if len(sys.argv) > 2 else 0.0045


# ---- 2. synthetic data --------------------------------------------
def make_data(seed=4, revert=REVERT, trend=TREND):
    """Monthly returns (decimals): 1 market and 49 industry series.

    industry = beta x market + trend part + own shock
               - reversion x relative level
    - trend part mu is AR(1) (0.92), so it lasts a few months
      -> short momentum
    - relative level rel is the cumulative log excess over the market;
      an industry far ahead is pulled back -> long reversal
    """
    rng = random.Random(seed)
    mkt = [0.008 + 0.045 * rng.gauss(0, 1) for _ in range(T)]
    beta = [0.7 + 0.6 * rng.random() for _ in range(N_IND)]
    ind = [[0.0] * N_IND for _ in range(T)]
    mu = [0.0] * N_IND
    rel = [0.0] * N_IND
    for t in range(T):
        for i in range(N_IND):
            mu[i] = 0.92 * mu[i] + trend * rng.gauss(0, 1)
            r = (
                beta[i] * (mkt[t] - 0.008)
                + 0.008
                + mu[i]
                + 0.050 * rng.gauss(0, 1)
                - revert * rel[i]
            )
            r = max(r, -0.95)
            ind[t][i] = r
            rel[i] += math.log1p(r) - math.log1p(mkt[t])
    return mkt, ind


def month_label(t):
    """t=0 -> 1926-07"""
    y, m = divmod(6 + t, 12)
    return 1926 + y, m + 1


# ---- 3. formation return and statistics tools ---------------------
def prefix_logs(ind):
    """Cumulative log(1+r) by industry, for O(1) span returns."""
    cs = [[0.0] * N_IND]
    for row in ind:
        last = cs[-1]
        cs.append(
            [last[i] + math.log1p(row[i]) for i in range(N_IND)]
        )
    return cs


def formation(cs, t, F):
    """F-month return to the end of month t; None if too short."""
    if t + 1 < F:
        return None
    return [
        math.expm1(cs[t + 1][i] - cs[t + 1 - F][i])
        for i in range(N_IND)
    ]


def nw_t(x, lag):
    """Newey-West t. Same formula as original lines 56-63
    (Bartlett weight 1 - l/(lag+1))."""
    n = len(x)
    m = sum(x) / n
    e = [v - m for v in x]
    s = sum(v * v for v in e) / n
    for l in range(1, lag + 1):
        s += (
            2
            * (1 - l / (lag + 1))
            * sum(e[k] * e[k - l] for k in range(l, n))
            / n
        )
    return m / math.sqrt(s / n) if s > 0 else float("nan")


def plain_t(x):
    """Ordinary t (assumes no correlation), to compare."""
    return statistics.mean(x) / (
        statistics.stdev(x) / math.sqrt(len(x))
    )


def top_bottom(f, N):
    order = sorted(range(N_IND), key=lambda i: f[i])
    return order[-N:], order[:N]


# ---- 4. switch to the winners monthly (original lines 72-89) ------
def monthly_strategy(mkt, ind, cs, F, N):
    """Per month: (excess over market, winners, losers, market)."""
    out, prev = [], set()
    for t in range(T - 1):
        f = formation(cs, t, F)
        if f is None:
            continue
        top, bot = top_bottom(f, N)
        # share switched
        to = len(set(top) ^ prev) / N if prev else 1.0
        prev = set(top)
        nxt = ind[t + 1]
        r_top = sum(nxt[i] for i in top) / N - FEE / 12 - TC * to
        r_bot = sum(nxt[i] for i in bot) / N - FEE / 12
        out.append(
            (r_top - mkt[t + 1], r_top, r_bot, mkt[t + 1], to)
        )
    return out


# ---- 5. buy in December, hold H months (original lines 92-111) ----
def event_study(mkt, ind, cs, F, N, H):
    """Per event: cumulative excess over the market after costs."""
    out = []
    for t in range(T):
        if month_label(t)[1] != 12 or t + H >= T:
            continue
        f = formation(cs, t, F)
        if f is None:
            continue
        top, _ = top_bottom(f, N)
        cum = (
            sum(
                math.exp(cs[t + 1 + H][i] - cs[t + 1][i])
                for i in top
            )
            / N
        )
        m = 1.0
        for k in range(t + 1, t + 1 + H):
            m *= 1 + mkt[k]
        cost = FEE * H / 12 + 2 * TC
        out.append(cum - cost - m)
    return out


# ---- 6. extreme run events (original lines 131-153) ---------------
def extreme_runs(mkt, ind, cs, thr=EXTREME):
    mcs = [0.0]
    for v in mkt:
        mcs.append(mcs[-1] + math.log1p(v))
    last, ev = {}, []
    for t in range(35, T):
        f = formation(cs, t, 36)
        m36 = math.expm1(mcs[t + 1] - mcs[t - 35])
        top = max(range(N_IND), key=lambda i: f[i])
        if f[top] - m36 >= thr:
            prev = last.get(top)
            if prev is None or t - prev > 12:
                row = {
                    "t": t,
                    "ind": top,
                    "run36": f[top],
                    "mkt36": m36,
                }
                for H in (36, 60):
                    if t + H < T:
                        g = math.exp(
                            cs[t + 1 + H][top] - cs[t + 1][top]
                        )
                        mm = math.exp(mcs[t + 1 + H] - mcs[t + 1])
                        row[f"x{H}"] = (
                            g - FEE * H / 12 - 2 * TC - mm
                        )
                ev.append(row)
            last[top] = t
    return ev


def summarise(x, periods_per_year, lag):
    """Annualized mean and median, share won, NW t."""
    return {
        "n": len(x),
        "mean": statistics.mean(x) * periods_per_year,
        "median": statistics.median(x) * periods_per_year,
        "win": sum(v > 0 for v in x) / len(x),
        "t": nw_t(x, lag),
    }


def run_all(revert=REVERT, trend=TREND, seed=4, verbose=True):
    mkt, ind = make_data(seed, revert, trend)
    cs = prefix_logs(ind)
    rows = []
    for F in FORM:
        for H in HOLD:
            if H == 1:
                x = [
                    r[0]
                    for r in monthly_strategy(mkt, ind, cs, F, 3)
                ]
                s = summarise(x, 12, 12)
            else:
                ev = event_study(mkt, ind, cs, F, 3, H)
                # cumulative excess / years held = per year
                x = [v / (H / 12) for v in ev]
                s = summarise(x, 1, max(1, H // 12))
            rows.append((F, H, s))
    ext = extreme_runs(mkt, ind, cs)
    return mkt, ind, cs, rows, ext


def main():
    mkt, ind, cs, rows, ext = run_all()
    print(
        f"Synthetic 49 industries, {T} months, seed 4, reversion "
        f"{REVERT}, trend {TREND}"
    )
    print(
        f"Market annual return (arithmetic) "
        f"{statistics.mean(mkt) * 12:+.1%}, volatility "
        f"{statistics.stdev(mkt) * math.sqrt(12):.1%}"
    )
    print()
    print(
        "[Table 1] 3 winners, excess over market "
        "(per year, after costs)"
    )
    print("Form  Hold  Events     Mean   Median    Won   NW t")
    for F, H, s in rows:
        print(
            f"{F:>3}m {H:>3}m {s['n']:>7} {s['mean']:+8.1%} "
            f"{s['median']:+9.1%} {s['win']:>8.0%} {s['t']:6.1f}"
        )
    print()
    m1 = monthly_strategy(mkt, ind, cs, 12, 3)
    x = [r[0] for r in m1]
    print(
        "[Table 2] 12-month formation, monthly switching in detail"
    )
    print(
        f"  Ordinary t {plain_t(x):.2f}  /  "
        f"Newey-West t (lag 12) {nw_t(x, 12):.2f}"
    )
    print(
        f"  Mean share switched "
        f"{statistics.mean(r[4] for r in m1):.0%}  (monthly cost "
        f"{TC * statistics.mean(r[4] for r in m1) * 1e4:.1f}bp)"
    )
    spread = [r[1] - r[2] for r in m1]
    print(
        f"  Winners - losers per year "
        f"{statistics.mean(spread) * 12:+.1%}"
    )
    m1n = monthly_strategy(mkt, ind, cs, 12, 1)
    print(
        f"  Buying 1 winner only: per year "
        f"{statistics.mean(r[0] for r in m1n) * 12:+.1%}, "
        f"NW t {nw_t([r[0] for r in m1n], 12):.1f}"
    )
    ev60 = event_study(mkt, ind, cs, 12, 3, 60)
    print(
        f"  12m formation, 60m holding, {len(ev60)} events, 5-year "
        f"cumulative excess (points): mean {statistics.mean(ev60):+.1%}, "
        f"median {statistics.median(ev60):+.1%}, "
        f"best {max(ev60):+.1%}, worst {min(ev60):+.1%}"
    )
    print()
    x60 = [e["x60"] for e in ext if "x60" in e]
    x36 = [e["x36"] for e in ext if "x36" in e]
    print(
        f"[Table 3] Extreme runs (+{EXTREME:.0%} or more over the "
        f"market in 3 years): {len(ext)} events"
    )
    print(
        f"  Next 3 years, {len(x36)} events with data: beat the "
        f"market {sum(v > 0 for v in x36) / len(x36):.1%}, "
        f"median {statistics.median(x36):+.1%}"
    )
    print(
        f"  Next 5 years, {len(x60)} events with data: beat the "
        f"market {sum(v > 0 for v in x60) / len(x60):.1%}, "
        f"median {statistics.median(x60):+.1%}, "
        f"mean {statistics.mean(x60):+.1%}"
    )
    dec = {}
    for e in ext:
        y = month_label(e["t"])[0] // 10 * 10
        dec[y] = dec.get(y, 0) + 1
    print(
        "  Events by decade: "
        + ", ".join(f"{k}s {v}" for k, v in sorted(dec.items()))
    )


if __name__ == "__main__":
    main()
