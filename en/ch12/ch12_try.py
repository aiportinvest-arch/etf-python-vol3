"""Chapter 12, try it yourself: five rungs of standard allocations
chosen by risk aversion (γ).

Standard library only. Builds synthetic monthly returns in Korean won
(four sleeves, seed 20260923) and rewrites LADDER, targets_for,
run_path, ce and block_idx of the original ch12_gamma_models.py, the
first-vs-second verdict at each γ, the horizon ranges used by the site
(stationary bootstrap) and picking a range by drawdown.
Usage: python ch12_try.py [months] [bootstrap draws] [block length]
       (default 300 500 12)
"""

import math
import random
import statistics
import sys

T = int(sys.argv[1]) if len(sys.argv) > 1 else 300
NB = int(sys.argv[2]) if len(sys.argv) > 2 else 500
BLOCK = int(sys.argv[3]) if len(sys.argv) > 3 else 12
SEED = 20260923
SLEEVES = ["US_EQ", "KR_EQ", "KR_BOND", "CASH"]
GAMMAS = [0.5, 1, 2, 2.35, 3, 5, 8, 10]
FEE = [0.001, 0.001, 0.001, 0.0]
COST = 0.001
LADDER = {
    "M1": ("Conservative", [0.15, 0.05, 0.60, 0.20]),
    "M2": ("Moderately conservative", [0.25, 0.10, 0.55, 0.10]),
    "M3": ("Balanced", [0.35, 0.15, 0.50, 0.0]),
    "M4": ("Growth", [0.50, 0.20, 0.30, 0.0]),
    "M5": ("All-equity", [0.70, 0.30, 0.0, 0.0]),
}


# ---- 1. synthetic monthly returns, KRW -------------------------------------------
def make_blocks(T=T, seed=SEED):
    rng = random.Random(seed)
    X = []
    for _ in range(T):
        z = rng.gauss(0, 1)
        us = 0.0075 + 0.040 * z  # US stocks, USD
        kr = (
            0.0075 + 0.030 * z + 0.032 * rng.gauss(0, 1)
        )  # Korea stocks
        fx = (
            0.0005 - 0.010 * z + 0.020 * rng.gauss(0, 1)
        )  # KRW per USD
        bd = (
            0.0035 - 0.004 * z + 0.010 * rng.gauss(0, 1)
        )  # Korea 10-yr bond
        if rng.random() < 0.015:  # crash month
            us, kr, fx, bd = (
                us - 0.10,
                kr - 0.11,
                fx + 0.04,
                bd + 0.01,
            )
        cash = 0.0022
        X.append([(1 + us) * (1 + fx) - 1, kr, bd, cash])
    return X


# ---- 2. targets, trend signal, one path ------------------------------
def targets_for(base, sig_on):
    w = list(base)
    if sig_on is not None:
        for j in (0, 1):  # below 10-mo average: cash
            if not sig_on[j]:
                w[3] += w[j]
                w[j] = 0.0
    return w


def signals(X):
    """Is each index at or above its 10-month average?\n    on[t] is known at the end of month t."""
    lv, on = [[1.0], [1.0]], []
    for t in range(len(X)):
        for j in (0, 1):
            lv[j].append(lv[j][-1] * (1 + X[t][j]))
        row = []
        for j in (0, 1):
            p = lv[j][1:]
            row.append(
                True
                if len(p) < 10
                else p[-1] >= statistics.mean(p[-10:])
            )
        on.append(tuple(row))
    return on


def run_path(X, base, trend=False):
    on = signals(X) if trend else None
    s0 = (True, True) if trend else None
    w = targets_for(base, s0)
    rets, turn, off = [], 0.0, 0
    for t in range(len(X)):
        g = [x - f / 12 for x, f in zip(X[t], FEE)]
        rp = sum(a * b for a, b in zip(w, g))
        w = [a * (1 + b) / (1 + rp) for a, b in zip(w, g)]
        s_new = on[t] if trend else None  # t-end signal, used t+1
        dec = t % 12 == 11  # December
        changed = trend and s_new != s0
        cost = 0.0
        if dec or changed:
            tgt = targets_for(base, s_new)
            to = sum(abs(a - b) for a, b in zip(tgt, w))
            turn += to
            cost = COST * to
            w = tgt
        if trend:
            s0 = s_new
            off += int(not all(s_new))
        rets.append((1 + rp) * (1 - cost) - 1)
    return rets, turn / (len(X) / 12), off


# ---- 3. certainty equivalent, stats ------------------------------------------------
def ce_log(L, g):
    """L = list of log(1+r). Same formula as ce, in logs."""
    if g == 1:
        m = math.exp(statistics.fmean(L))
    else:
        m = statistics.fmean(math.exp((1 - g) * x) for x in L) ** (
            1 / (1 - g)
        )
    return m**12 - 1


def ce(r, g):
    if any(1 + x <= 0 for x in r):
        return -1.0
    return ce_log([math.log1p(x) for x in r], g)


def pct(xs, q):
    xs = sorted(xs)
    k = (len(xs) - 1) * q / 100
    f = math.floor(k)
    c = min(f + 1, len(xs) - 1)
    return xs[f] + (xs[c] - xs[f]) * (k - f)


def stats(r):
    w, peak, mdd, run, under = 1.0, 1.0, 0.0, 0, 0
    path = []
    for x in r:
        w *= 1 + x
        path.append(w)
        peak = max(peak, w)
        mdd = min(mdd, w / peak - 1)
        run = run + 1 if w < peak else 0
        under = max(under, run)
    r12 = [
        math.prod(1 + x for x in r[t : t + 12]) - 1
        for t in range(len(r) - 11)
    ]
    return {
        "cagr": w ** (12 / len(r)) - 1,
        "mdd": mdd,
        "under": under,
        "worst12": min(r12),
        "p10_12": pct(r12, 10),
    }


# ---- 4. block bootstrap, 1st vs 2nd ------------------------------------
def block_idx(T, n, block, rng):
    """Circular moving blocks: random starts, blocks of the\n    given length joined and cut at T."""
    out = []
    for _ in range(n):
        idx = []
        while len(idx) < T:
            s = rng.randrange(T)
            idx.extend((s + k) % T for k in range(block))
        out.append(idx[:T])
    return out


def gamma_table(
    series,
    nb=NB,
    block=BLOCK,
    gammas=GAMMAS,
    sets=("plain", "trend"),
):
    rng = random.Random(SEED)
    keys = list(series)
    Ts = len(series[keys[0]])
    L = {k: [math.log1p(x) for x in series[k]] for k in keys}
    B = block_idx(Ts, nb, block, rng)
    rows = []
    for g in gammas:
        pt = {k: ce_log(L[k], g) for k in keys}
        for sset in sets:
            cand = [f"M{i}:{sset}" for i in range(1, 6)]
            order = sorted(cand, key=lambda k: -pt[k])
            b, ru = order[0], order[1]
            gaps = [
                ce_log([L[b][i] for i in idx], g)
                - ce_log([L[ru][i] for i in idx], g)
                for idx in B
            ]
            lo, hi = pct(gaps, 2.5), pct(gaps, 97.5)
            rows.append(
                (
                    g,
                    sset,
                    b.split(":")[0],
                    ru.split(":")[0],
                    pt[b] - pt[ru],
                    lo,
                    hi,
                    lo > 0,
                )
            )
    return rows


# ---- 5. horizon ranges (stationary) -----------------------------
def stationary_paths(Ts, n_paths, L, rng, mean_block=12):
    """Index paths of L months from random blocks whose mean\n    length is mean_block."""
    paths = []
    for _ in range(n_paths):
        i = rng.randrange(Ts)
        idx = [i]
        for _ in range(L - 1):
            i = (
                rng.randrange(Ts)
                if rng.random() < 1 / mean_block
                else (i + 1) % Ts
            )
            idx.append(i)
        paths.append(idx)
    return paths


def horizon_range(r, paths, contrib=0.0):
    """10/50/90% of the end value: start 1, add contrib monthly."""
    ends = []
    for idx in paths:
        v = 1.0
        for i in idx:
            v = (v + contrib) * (1 + r[i])
        ends.append(v)
    return pct(ends, 10), pct(ends, 50), pct(ends, 90)


def pick_range(tol, deepest):
    """Highest rung no deeper than tol, and the rung below."""
    ok = [m for m in sorted(deepest) if deepest[m] >= tol]
    if not ok:
        return []
    top = ok[-1]
    i = int(top[1])
    return [f"M{i - 1}", top] if i > 1 else [top]


def main():
    X = make_blocks()
    print(
        f"Settings: {T} months, {NB} bootstrap draws, block {BLOCK}, seed {SEED}"
    )
    for j, s in enumerate(SLEEVES):
        st = stats([x[j] for x in X])
        print(
            f"  {s}: {st['cagr']:.1%} a year, max drawdown {st['mdd']:.1%}"
        )
    print()
    series, info = {}, {}
    print(
        "model | return | max drawdown | under water | worst 12 mo\n| 12-mo bottom 10% | turnover/yr | trend: return, drawdown, months in cash"
    )
    for m, (name, base) in LADDER.items():
        r, turn, _ = run_path(X, base)
        rt, turn_t, off = run_path(X, base, trend=True)
        series[f"{m}:plain"], series[f"{m}:trend"] = r, rt
        s, st = stats(r), stats(rt)
        info[m] = s
        print(
            f"{m} {name} | {s['cagr']:.1%} | {s['mdd']:.1%} | {s['under']} mo | {s['worst12']:.1%} | {s['p10_12']:.1%} | "
            f"{turn:.2f} | {st['cagr']:.1%} {st['mdd']:.1%} {off} mo"
        )
    print()
    print(
        "γ | set | 1st | 2nd | CE gap (a year) | 95% interval | separable?"
    )
    rows = gamma_table(series)
    for g, sset, b, ru, gap, lo, hi, dist in rows:
        print(
            f"{g} | {sset} | {b} {LADDER[b][0]} | {ru} {LADDER[ru][0]} | {gap * 100:+.2f}pp | "
            f"{lo * 100:+.2f} ~ {hi * 100:+.2f}pp | {'yes' if dist else 'no'}"
        )
    print(
        f"separable verdicts: {sum(x[7] for x in rows)}/{len(rows)}"
    )
    print()
    rng = random.Random(SEED + 1)
    P10 = stationary_paths(T, 1000, 120, rng)
    print(
        "10-yr range (1,000 stationary paths) | annualized 10/50/90%\n| end value, 1% added monthly, as multiple of start"
    )
    for m in LADDER:
        a = horizon_range(series[f"{m}:plain"], P10)
        b = horizon_range(series[f"{m}:plain"], P10, contrib=0.01)
        print(
            f"{m} | "
            + " / ".join(f"{v ** (1 / 10) - 1:.1%}" for v in a)
            + " | "
            + " / ".join(f"{v:.2f}" for v in b)
        )
    P40 = stationary_paths(T, 400, 480, random.Random(SEED + 2))
    print(
        "middle (50%) multiple, no additions | 5 | 10 | 20 | 30 | 40 years"
    )
    for m in LADDER:
        r = series[f"{m}:plain"]
        mids = []
        for H in (60, 120, 240, 360, 480):
            ends = [
                math.prod(1 + r[i] for i in idx[:H]) for idx in P40
            ]
            mids.append(pct(ends, 50))
        print(f"{m} | " + " | ".join(f"{v:.2f}x" for v in mids))
    print()
    tol = -0.35
    mine = {m: info[m]["mdd"] for m in LADDER}
    print(
        f"tolerable drawdown {tol:.0%}: range from synthetic drawdowns =  {'~'.join(pick_range(tol, mine))}"
    )
    shown = {
        "M1": -0.094,
        "M2": -0.111,
        "M3": -0.254,
        "M4": -0.358,
        "M5": -0.358,
    }
    print(
        f"tolerable drawdown {tol:.0%}: range from site and main-book values\n(M3 −25.4%, M4 −35.8%, M5 set equal to M4) =  "
        f"{'~'.join(pick_range(tol, shown))}"
    )


if __name__ == "__main__":
    main()
