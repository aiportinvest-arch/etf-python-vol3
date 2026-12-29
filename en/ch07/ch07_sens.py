"""Chapter 7 sensitivity: band width, trade cost, expected stock
return, comparison horizon and random seed.

Uses the functions of ch07_try.py (standard library only).
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ch07_try as c  # noqa: E402


def shifted(X, d):
    """Data with d subtracted from the US stock sleeve (others same)."""
    return [[row[0] - d, row[1], row[2], row[3]] for row in X]


def main():
    sys.stdout.reconfigure(
        encoding="utf-8"
    )  # write output as UTF-8
    X, months = c.make_data()
    w60 = c.target(0.6)

    print(
        "[Sensitivity 1] Band width (60% stocks, US account) | return | vol | max DD | "
        "turnover/yr | rebalances | CE(g=3)"
    )
    for b in (0.02, 0.05, 0.10, 0.20):
        r, turn, eq_end, n_reb, _, _ = c.run(
            X, months, w60, "band", band=b
        )
        s = c.stats(r)
        print(
            f"  ±{b:.0%}p | {s['cagr']:.2%} | {s['vol']:.1%} | {s['mdd']:.1%} | {turn:.1%} | {n_reb} | {s['ce'][3]:.2%}"
        )
    print()

    print(
        "[Sensitivity 2] Trade cost per turnover | monthly return | quarterly | annual | "
        "band 5%p | monthly minus annual"
    )
    for cr in (0.001, 0.005, 0.010, 0.020):
        res = {}
        for m in ("monthly", "quarterly", "annual", "band"):
            res[m] = c.stats(
                c.run(X, months, w60, m, cost_rate=cr)[0]
            )["cagr"]
        print(
            f"  {cr:.1%} | {res['monthly']:.2%} | {res['quarterly']:.2%} | {res['annual']:.2%} | {res['band']:.2%} | "
            f"{(res['monthly'] - res['annual']) * 100:+.2f}%p"
        )
    print()

    print(
        "[Sensitivity 3] Lower US stock return (100% stocks, 12-month staging, 10-year windows) | "
        "arithmetic mean/yr | lump wins | median | worst regret"
    )
    for d in (0.0, 0.003, 0.006, 0.009):
        Xs = shifted(X, d)
        mean = sum(row[0] for row in Xs) / len(Xs) * 12
        s = c.summarize(c.entry(Xs, months, 1.0, 12))
        print(
            f"  -{d:.3f}/mo | {mean:.1%} | {s['win']:.1%} | {s['med']:+.1%} | {s['worst']:+.1%}"
        )
    print()

    print(
        "[Sensitivity 4] Horizon (100% stocks, 12-month staging) | windows | lump wins | median | worst regret"
    )
    for h in (36, 60, 120, 180):
        s = c.summarize(c.entry(X, months, 1.0, 12, horizon=h))
        print(
            f"  {h // 12} yr | {s['n']} | {s['win']:.1%} | {s['med']:+.1%} | {s['worst']:+.1%}"
        )
    print()

    print(
        "[Sensitivity 5] Seed (100% stocks, 12-month staging, 10-year windows) | lump wins | median | "
        "worst regret | monthly minus annual return (60%)"
    )
    for seed in (7, 8, 9, 10, 11):
        Xs, ms = c.make_data(seed=seed)
        s = c.summarize(c.entry(Xs, ms, 1.0, 12))
        gm = c.stats(c.run(Xs, ms, w60, "monthly")[0])["cagr"]
        ga = c.stats(c.run(Xs, ms, w60, "annual")[0])["cagr"]
        print(
            f"  {seed} | {s['win']:.1%} | {s['med']:+.1%} | {s['worst']:+.1%} | {(gm - ga) * 100:+.2f}%p"
        )


if __name__ == "__main__":
    main()
