"""Chapter 8 sensitivity: curve shape, speed of a rise, yield level and
random seed.

Uses the functions of ch08_try.py (standard library only).
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ch08_try as c  # noqa: E402


def r12(start, shift, M):
    """12-month cumulative return of maturity M as the yield moves by
    shift in a straight line from start."""
    return c.cum(c.par(c.linear(start, start + shift, 12), M)[1:])


def breakeven(y3, y10):
    """Parallel shift at which 10y and 3y 12-month returns are equal
    (bisection)."""
    lo, hi = -0.04, 0.04
    for _ in range(60):
        mid = (lo + hi) / 2
        f = r12(y10, mid, 10) - r12(
            y3, mid, 3
        )  # f falls as mid (yield rise) grows
        if f > 0:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def main():
    sys.stdout.reconfigure(
        encoding="utf-8"
    )  # write output as UTF-8
    print(
        "[Sensitivity 1] 12 months after the first cut, end yields 0.5%p apart (flat curve, start 4.5%) | "
        "end yield | 3y | 10y | 10y-3y"
    )
    for k in range(30, 51, 5):
        end = k / 10
        a, b = r12(0.045, end / 100 - 0.045, 3), r12(
            0.045, end / 100 - 0.045, 10
        )
        print(
            f"  {end:.1f}% | {a:+.2%} | {b:+.2%} | {(b - a) * 100:+.2f}%p"
        )
    print()

    print(
        "[Sensitivity 2] Curve shape: how much must yields fall in 12 months for 10y to beat 3y (parallel shift)"
    )
    print("  3y yield | 10y yield | 10y-3y gap | break-even shift")
    for y3, y10 in (
        (0.050, 0.043),
        (0.048, 0.045),
        (0.045, 0.045),
        (0.042, 0.047),
        (0.040, 0.050),
    ):
        be = breakeven(y3, y10)
        print(
            f"  {y3:.1%} | {y10:.1%} | {(y10 - y3) * 100:+.1f}%p | {be * 100:+.2f}%p"
        )
    print()

    print(
        "[Sensitivity 3] Speed of the 0.7% to 4.5% rise | rise period | 10y max DD | 10y recovery | "
        "30y max DD | 30y recovery (within 96 months)"
    )
    for months in (6, 12, 24, 48):
        y = (
            [0.007] * 12
            + c.linear(0.007, 0.045, months)[1:]
            + [0.045] * (96 - months)
        )
        row = []
        for M in (10, 30):
            mdd, below, back = c.path_stats(
                c.par(y, M)[1:], horizon=96
            )
            row += [f"{mdd:.1%}", f"month {back}" if back else "no"]
        print(f"  {months} months | " + " | ".join(row))
    print()

    print(
        "[Sensitivity 4] Yield level and convexity (30y, +/-1%p in a month) | start | +1%p | -1%p | gain/loss"
    )
    for y0 in (0.02, 0.03, 0.05, 0.08):
        up = c.par([y0, y0 + 0.01], 30)[1]
        dn = c.par([y0, y0 - 0.01], 30)[1]
        print(
            f"  {y0:.0%} | {up:+.1%} | {dn:+.1%} | {abs(dn / up):.2f}x"
        )
    print()

    print(
        "[Sensitivity 5] Seed (synthetic stock-bond data) | seed | share positive rolling corr | "
        "both negative (high infl.) | both negative (other)"
    )
    for seed in (8, 9, 10, 11, 12):
        eq, bd, hi, _ = c.make_stock_bond(seed=seed)
        s = c.stock_bond(eq, bd, hi)
        print(
            f"  {seed} | {s['share_pos']:.1%} | {s['share_hi']:.1%} | {s['share_lo']:.1%}"
        )


if __name__ == "__main__":
    main()
