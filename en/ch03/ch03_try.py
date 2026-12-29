"""Chapter 3, try it: results by holding period of a product that
tracks L times the daily move, and volatility drag.

Standard library only. It makes 40 years of synthetic daily returns
(seed 3, 252 trading days a year) and draws each year's annual
volatility from VOLS. It rewrites the main book's lever, windows, drag.
Arguments: python ch03_try.py [RF] [L]   (defaults 0.03 3)
"""

import math
import random
import statistics
import sys

# short rate (annual, fixed)
RF = float(sys.argv[1]) if len(sys.argv) > 1 else 0.03
# leverage multiple
L = float(sys.argv[2]) if len(sys.argv) > 2 else 3.0
FEE_L, FEE_1, SPREAD = 0.009, 0.001, 0.004  # same as original code
YEARS, D = 40, 252
VOLS = [0.10, 0.12, 0.14, 0.18, 0.26, 0.40]
MU = 0.08  # expected annual index return (arithmetic, with dividends)


# ---- 1. synthetic daily returns -----------------------------------
def make_days(seed=3, vols=VOLS, years=YEARS):
    rng = random.Random(seed)
    r, yvol = [], []
    for _ in range(years):
        v = rng.choice(vols)
        yvol.append(v)
        for _ in range(D):
            r.append(rng.gauss(MU / D, v / math.sqrt(D)))
    return r, yvol


# ---- 2. daily L times and wipe-out (same formula as lever) --------
def lever(r, L=L, fee=FEE_L, spread=SPREAD, rf=RF):
    path, p, dead = [1.0], 1.0, False
    for x in r:
        g = 1 + L * x - (L - 1) * (rf + spread) / D - fee / D
        if g <= 0:
            dead = True
        p = 0.0 if dead else p * g
        path.append(p)
    return path


def one_x(r, fee=FEE_1):
    path, p = [1.0], 1.0
    for x in r:
        p *= 1 + x - fee / D
        path.append(p)
    return path


# ---- 3. comparison by holding period (ratios of windows) ----------
def windows(P1, PL, years, step=21, L=L):
    H = years * D
    rows = []
    for s in range(0, len(P1) - 1 - H, step):
        e = s + H
        c1 = (P1[e] / P1[s]) ** (1 / years) - 1
        endval = PL[e] / PL[s] if PL[s] > 0 else 0.0
        cL = endval ** (1 / years) - 1
        peak, mdd = PL[s], 0.0
        for t in range(s, e + 1):
            peak = max(peak, PL[t])
            if peak > 0:
                mdd = min(mdd, PL[t] / peak - 1)
        rows.append((c1, cL, endval, mdd))
    n = len(rows)
    pos = [(c1, cL) for c1, cL, _, _ in rows if c1 > 0.02]
    ratio = sorted(cL / (L * c1) for c1, cL in pos)
    return {
        "n": n,
        "above_Ltimes": sum(cL > L * c1 for c1, cL, _, _ in rows)
        / n,
        "below_1x": sum(cL < c1 for c1, cL, _, _ in rows) / n,
        "mdd90": sum(m <= -0.9 for *_, m in rows) / n,
        "end10": sum(ev <= 0.1 for _, _, ev, _ in rows) / n,
        "ratio_med": (
            ratio[len(ratio) // 2] if ratio else float("nan")
        ),
        "pos_n": len(ratio),
        "above_when_pos": (
            sum(x > 1 for x in ratio) / len(ratio)
            if ratio
            else float("nan")
        ),
        "c1_med": statistics.median(c1 for c1, *_ in rows),
        "cL_med": statistics.median(cL for _, cL, _, _ in rows),
    }


# ---- 4. volatility drag: actual vs theory by year (drag) ----------
def drag(r, L=L, rf=RF):
    rows = []
    for y in range(len(r) // D):
        g = r[y * D : (y + 1) * D]
        r1 = [x - FEE_1 / D for x in g]
        rL = [
            L * x - (L - 1) * (rf + SPREAD) / D - FEE_L / D
            for x in g
        ]
        if min(1 + x for x in rL) <= 0:
            continue
        realised = sum(math.log1p(x) for x in rL) - L * sum(
            math.log1p(x) for x in r1
        )
        var = statistics.variance(g) * len(g)
        pred = (
            -L * (L - 1) / 2 * var
            - (L - 1) * (rf + SPREAD)
            - (FEE_L - L * FEE_1)
        )
        rows.append((y, realised, pred, math.sqrt(var)))
    xs = [p for _, _, p, _ in rows]
    ys = [q for _, q, _, _ in rows]
    slope, intercept = statistics.linear_regression(xs, ys)
    r2 = statistics.correlation(xs, ys) ** 2
    return {
        "years": len(rows),
        "slope": slope,
        "intercept": intercept,
        "r2": r2,
    }, rows


def main():
    r, yvol = make_days()
    P1, PL = one_x(r), lever(r)
    print(
        f"Setup: {YEARS} years x {D} days, L={L:g}, short rate "
        f"{RF:.1%}, spread {SPREAD:.1%}, fee {FEE_L:.1%} (Lx), "
        f"{FEE_1:.1%} (1x)"
    )
    print(
        "Years drawn at each volatility: "
        + ", ".join(f"{v:.0%}: {yvol.count(v)}" for v in VOLS)
    )
    print(
        f"40-year annual return: index 1x "
        f"{P1[-1] ** (1 / YEARS) - 1:.1%}, {L:g}x "
        f"{PL[-1] ** (1 / YEARS) - 1:.1%}, "
        f"end value 1x {P1[-1]:.1f}, {L:g}x {PL[-1]:.1f}"
    )
    print()
    print(
        f"Holding | Windows | {L:g}x beat {L:g} times index "
        f"| Behind 1x | -90% drawdown inside | End value <=0.1 "
        f"| Windows 1x>2% | of which ratio>1 | Median ratio "
        f"| Median annual return 1x, {L:g}x"
    )
    for y in (1, 5, 10):
        w = windows(P1, PL, y)
        print(
            f"{y} yr | {w['n']} | {w['above_Ltimes']:.1%} "
            f"| {w['below_1x']:.1%} | {w['mdd90']:.1%} "
            f"| {w['end10']:.1%} | "
            f"{w['pos_n']} | {w['above_when_pos']:.1%} "
            f"| {w['ratio_med']:.2f} "
            f"| {w['c1_med']:.1%}, {w['cL_med']:.1%}"
        )
    print()
    d, rows = drag(r)
    print(
        f"Drag regression: slope {d['slope']:.3f}, intercept "
        f"{d['intercept']:+.4f}, R-squared {d['r2']:.3f} "
        f"(years: {d['years']})"
    )
    print(
        "Volatility drawn | Years | Actual drag (log, mean) "
        "| Predicted (mean) | Realized volatility (mean)"
    )
    for v in VOLS:
        sel = [row for row in rows if yvol[row[0]] == v]
        if sel:
            print(
                f"{v:.0%} | {len(sel)} | "
                f"{statistics.mean(q for _, q, _, _ in sel):+.1%} | "
                f"{statistics.mean(p for _, _, p, _ in sel):+.1%} | "
                f"{statistics.mean(s for *_, s in sel):.1%}"
            )
    worst = min(rows, key=lambda row: row[1])
    print(
        f"Year with the largest drag: year {worst[0]}, actual "
        f"{worst[1]:+.1%}, predicted {worst[2]:+.1%}, realized "
        f"volatility {worst[3]:.1%}"
    )


if __name__ == "__main__":
    main()
