"""Chapter 1, try it: monthly investing (DCA), final multiple and
the worst point along the way.

Standard library only. It makes synthetic monthly returns (seed 1,
1,200 months) and rewrites the main book's dca (cumulative sums),
irr (bisection), inside_stats (double loop) and dist.
Arguments: python ch01_try.py [mean] [crash prob] [fee]
(defaults 0.0095 0.01 0.001)
"""

import math
import random
import statistics
import sys

# mean monthly return
MU = float(sys.argv[1]) if len(sys.argv) > 1 else 0.0095
# chance of a crash being mixed in, each month
P_CRASH = float(sys.argv[2]) if len(sys.argv) > 2 else 0.01
# annual fee
FEE = float(sys.argv[3]) if len(sys.argv) > 3 else 0.001
SIGMA, CRASH, T = 0.042, -0.15, 1200


# ---- 1. synthetic monthly returns ---------------------------------
def make_returns(mu=MU, p_crash=P_CRASH, seed=1, T=T):
    rng = random.Random(seed)
    r = []
    for _ in range(T):
        x = rng.gauss(mu, SIGMA)
        if rng.random() < p_crash:
            x += CRASH
        r.append(max(x, -0.95))
    return r


# ---- 2. cumulative sums (same formula as the main book's dca) -----
def dca_fast(r, years, fee=FEE):
    x = [v - fee / 12 for v in r]
    n, T = years * 12, len(x)
    L = [0.0]
    for v in x:
        L.append(
            L[-1] + math.log1p(v)
        )  # L[t] = log growth before t
    G = [math.exp(v) for v in L]
    C = [0.0]
    for t in range(T):
        C.append(C[-1] + 1 / G[t])  # C[t] = sum_{k<t} 1/G[k]
    out = []
    for s in range(T - n + 1):
        e = s + n
        value = G[e] * (C[e] - C[s])
        lump = math.exp((L[e] - L[s]) * 12 / n) - 1
        out.append((s, value / n, value, lump))
    return out


# ---- 3. plain loop (for checking) ---------------------------------
def dca_loop(r, years, s, fee=FEE):
    v = 0.0
    for i in range(years * 12):
        v = (v + 1) * (1 + r[s + i] - fee / 12)
    return v


# ---- 4. return on the payments: 70 bisection steps ----------------
def irr(value, n):
    lo, hi = -0.2, 0.2
    for _ in range(70):
        x = (lo + hi) / 2
        f = sum((1 + x) ** k for k in range(1, n + 1)) - value
        if f > 0:
            hi = x
        else:
            lo = x
    return (1 + (lo + hi) / 2) ** 12 - 1


# ---- 5. the worst point along the way -----------------------------
def path(r, years, s, fee=FEE):
    v, q = 0.0, []
    for i in range(years * 12):
        v = (v + 1) * (1 + r[s + i] - fee / 12)
        q.append(v / (i + 1))  # value / paid in so far
    return q


def inside_stats(r, years, fee=FEE):
    n = years * 12
    worst, worst_s, longest, longest_s = math.inf, None, 0, None
    for s in range(len(r) - n + 1):
        mn, run, below = math.inf, 0, 0
        for q in path(r, years, s, fee):
            mn = min(mn, q)
            run = run + 1 if q < 1 else 0
            below = max(below, run)
        if mn < worst:
            worst, worst_s = mn, s
        if below > longest:
            longest, longest_s = below, s
    return worst, worst_s, longest, longest_s


def pct(xs, q):
    xs = sorted(xs)
    k = (len(xs) - 1) * q / 100
    f = math.floor(k)
    c = min(f + 1, len(xs) - 1)
    return xs[f] + (xs[c] - xs[f]) * (k - f)


def dist(rows, years, T):
    m = [row[1] for row in rows]
    return {
        "n": len(rows),
        "n_nonoverlap": T // (12 * years),
        "p5": pct(m, 5),
        "p50": pct(m, 50),
        "p95": pct(m, 95),
        "below": sum(v < 1 for v in m) / len(m),
    }


def main():
    r = make_returns()
    print(
        f"Setup: monthly mean {MU:.4f}, monthly sd {SIGMA}, "
        f"crash prob {P_CRASH}, crash {CRASH}, fee {FEE:.3%}, "
        f"months {T}"
    )
    print(
        f"Synthetic data: annual mean {statistics.mean(r) * 12:.1%}, "
        f"annual volatility {statistics.pstdev(r) * math.sqrt(12):.1%}, "
        f"months below -10%: {sum(v < -0.10 for v in r)}"
    )

    rows20 = dca_fast(r, 20)
    d0 = abs(rows20[0][2] - dca_loop(r, 20, 0))
    d1 = abs(rows20[-1][2] - dca_loop(r, 20, rows20[-1][0]))
    print(
        f"Check: cumulative sums vs loop, difference "
        f"(first window, last window) = {d0:.2e}, {d1:.2e}"
    )
    print()
    print(
        "Term | Overlapping | Non-overlapping | Multiple 5% | Median "
        "| 95% | Below paid-in | Path low (start) "
        "| Longest below (start)"
    )
    for y in (10, 20, 30):
        rows = dca_fast(r, y)
        d = dist(rows, y, len(r))
        w, ws, lg, ls = inside_stats(r, y)
        print(
            f"{y} yr | {d['n']} | {d['n_nonoverlap']} | {d['p5']:.2f} "
            f"| {d['p50']:.2f} | {d['p95']:.2f} | "
            f"{d['below']:.1%} | {w:.2f}({ws}) | {lg} mo({ls})"
        )
    print()
    srt = sorted(rows20, key=lambda row: row[1])
    print(
        "20-yr window | Start month (no.) | Multiple "
        "| DCA IRR (annual) | Lump sum, same period (annual)"
    )
    for name, row in (
        ("Worst", srt[0]),
        ("Median", srt[len(srt) // 2]),
        ("Best", srt[-1]),
    ):
        print(
            f"{name} | {row[0]} | {row[1]:.2f} "
            f"| {irr(row[2], 240):.1%} | {row[3]:.1%}"
        )
    lump_win = sum(
        row[3] > irr(row[2], 240) for row in rows20[::12]
    ) / len(rows20[::12])
    print(
        f"20-yr windows ({len(rows20[::12])} of them, 12 months apart): "
        f"lump sum return above DCA IRR in {lump_win:.0%}"
    )
    worst = srt[0][0]
    print(
        f"Worst window, months below -10% in the last 5 years = "
        f"{sum(v < -0.10 for v in r[worst + 180: worst + 240])}, "
        f"first 5 years = "
        f"{sum(v < -0.10 for v in r[worst: worst + 60])}"
    )


if __name__ == "__main__":
    main()
