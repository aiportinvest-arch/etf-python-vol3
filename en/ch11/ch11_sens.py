"""Chapter 11 sensitivity: true excess return and months to promotion,
moving-average window, cost, and other histories of the index.

Uses ch11_try.py. Recomputing the confidence sequence from scratch
every month is slow, so lo_path computes the prefix standard deviations
once; the first seed checks it against the original version.
"""

import math
import os
import statistics
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ch11_try as c  # noqa: E402


def lo_path(d, alpha=c.ALPHA):
    """Lower bound that status would use at each m = 1..n."""
    n = len(d)
    s1, s2, sig, out = 0.0, 0.0, [], []
    abs_sum = 0.0
    for k in range(1, n + 1):
        x = d[k - 1]
        s1 += x
        s2 += x * x
        abs_sum += abs(x)
        sig.append(
            math.sqrt(max((s2 - s1 * s1 / k) / (k - 1), 0.0))
            if k > 1
            else None
        )
        sg = [max(abs_sum / k, 1e-6)] + [
            max(v, 1e-6) for v in sig[1:]
        ]
        rho = statistics.median(sg) ** 2 * 12
        v = k * sg[-1] ** 2
        rad = math.sqrt(
            2
            * (v + rho)
            / k**2
            * math.log(math.sqrt((v + rho) / rho) / alpha)
        )
        out.append(s1 / k - rad)
    return out


def promote_month(edge, seed, n=240):
    strat, spy = c.forward_path(edge, seed, n)
    lo = lo_path([a - b for a, b in zip(strat, spy)])
    for m in range(c.PROMOTE_MONTHS, n + 1):
        if lo[m - 1] > 0:
            return m
    return None


def main():
    strat, spy = c.forward_path(0.004, 8660)
    fast = lo_path([a - b for a, b in zip(strat, spy)])
    slow = [
        c.status(strat[:m], spy[:m])[2] for m in (6, 60, 168, 240)
    ]
    print(
        "Check (seed 8660, months 6/60/168/240): original "
        + ", ".join(f"{x:+.5f}" for x in slow)
        + "\n  fast "
        + ", ".join(
            f"{fast[m - 1]:+.5f}" for m in (6, 60, 168, 240)
        )
    )
    print(
        f"first promotion: original {c.first_promotion(strat, spy)} / fast {promote_month(0.004, 8660)}"
    )
    print()
    print(
        "[1] True monthly excess and months to promotion:\n200 synthetic strategies, seeds 8660-8859, up to 240 months"
    )
    print(
        "excess | promoted by 24 | by 60 | by 120 | by 240\n| median month of those promoted"
    )
    for e in (0.0, 0.004, 0.01, 0.02):
        ms = [promote_month(e, sd) for sd in range(8660, 8860)]
        got = sorted(m for m in ms if m)
        share = lambda lim: sum(1 for m in got if m <= lim) / len(
            ms
        )
        med = statistics.median(got) if got else None
        print(
            f"{e:+.3f} | {share(24):.0%} | {share(60):.0%} | {share(120):.0%} | {share(240):.0%} | {med if med else '-'}"
        )
    print()

    daily, rf = c.make_daily()
    m = c.monthly(daily, rf)
    print(
        "[2] Moving-average window (months), seed 11 index, sma rule"
    )
    print(
        "window | return - hold | max drawdown | switches/yr | cut hit rate"
    )
    for n in (6, 8, 10, 12, 20):
        bt = c.backtest(m, n_sma=n)
        s = bt["sma10"]
        print(
            f"{n} | {(s['cagr'] - bt['buy_hold']['cagr']) * 100:+.1f}pp | {s['mdd']:.1%} | {s['switch']:.1f} | {s['hit_cut']:.0%}"
        )
    print()
    print("[3] Cost, seed 11 index, annual return - hold")
    print("cost | sma10 | tsmom12 | voltarget | ensemble")
    for cost in (0.0, 0.001, 0.003, 0.01):
        bt = c.backtest(m, cost=cost)
        print(
            f"{cost:.1%} | "
            + " | ".join(
                f"{(bt[k]['cagr'] - bt['buy_hold']['cagr']) * 100:+.2f}pp"
                for k in c.RULES
            )
        )
    print()
    print("[4] 20 other histories of the index (seeds 11-30)")
    acc = {k: [] for k in c.RULES}
    hold = []
    for sd in range(11, 31):
        d, r_ = c.make_daily(sd)
        bt = c.backtest(c.monthly(d, r_))
        hold.append(bt["buy_hold"])
        for k in c.RULES:
            acc[k].append(bt[k])
    print(
        f"hold | mean return {statistics.mean(h['cagr'] for h in hold):.1%} | mean max drawdown {statistics.mean(h['mdd'] for h in hold):.1%}"
    )
    print(
        "rule | histories beating hold | mean return gap\n| mean max drawdown | shallower drawdown | mean cut hit rate"
    )
    for k in c.RULES:
        a = acc[k]
        win = sum(x["cagr"] > h["cagr"] for x, h in zip(a, hold))
        shal = sum(x["mdd"] > h["mdd"] for x, h in zip(a, hold))
        print(
            f"{k} | {win}/20 | {statistics.mean(x['cagr'] - h['cagr'] for x, h in zip(a, hold)) * 100:+.2f}pp | "
            f"{statistics.mean(x['mdd'] for x in a):.1%} | {shal}/20 | {statistics.mean(x['hit_cut'] for x in a):.0%}"
        )


if __name__ == "__main__":
    main()
