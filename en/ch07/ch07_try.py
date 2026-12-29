"""Chapter 7: rebalancing rules and lump sum versus staged entry.

Standard library only. Synthetic monthly returns (seed 7, 720 months)
for four sleeves [US stocks, Korea stocks, bonds, cash], rewriting the
main book's target, run, stats and entry in the same order with the
same costs (fee and trading cost 0.1% a year each).
Arguments: python ch07_try.py [band width] [trade cost]  (0.05 0.001)
"""

import math
import random
import sys

BAND = (
    float(sys.argv[1]) if len(sys.argv) > 1 else 0.05
)  # band width (on total stock weight)
COST = (
    float(sys.argv[2]) if len(sys.argv) > 2 else 0.001
)  # trade cost per unit of turnover
FEE = 0.001  # annual fee (not on cash)
METHODS = ["never", "monthly", "quarterly", "annual", "band"]
NAMES = {
    "never": "Never",
    "monthly": "Monthly",
    "quarterly": "Quarterly",
    "annual": "Annual",
    "band": "Band",
    "band_each": "Band each",
}
GAMMAS = [2, 3, 5, 8]
T = 720


# ---- 1. Synthetic monthly returns: four sleeves ----------------------
def make_data(seed=7, T=T):
    rng = random.Random(seed)
    X, months = [], []
    for t in range(T):
        z1, z2, z3 = (
            rng.gauss(0, 1),
            rng.gauss(0, 1),
            rng.gauss(0, 1),
        )
        us = 0.0085 + 0.042 * z1
        if rng.random() < 0.01:  # rare crash
            us += -0.12
        kr = 0.0075 + 0.060 * (
            0.55 * z1 + math.sqrt(1 - 0.55**2) * z2
        )
        bond = 0.0035 + 0.016 * (
            0.10 * z1 + math.sqrt(1 - 0.10**2) * z3
        )
        cash = max(0.0, 0.0028 + 0.0006 * rng.gauss(0, 1))
        X.append([us, kr, bond, cash])
        months.append(
            t % 12 + 1
        )  # month number, starting in January
    return X, months


# ---- 2. Target weights -----------------------------------------------
def target(e, mkt="us"):
    return (
        [e, 0.0, 1 - e, 0.0]
        if mkt == "us"
        else [0.7 * e, 0.3 * e, 1 - e, 0.0]
    )


# ---- 3. Run month by month under a rule (original run) ---------------
def run(X, months, w_t, method, band=BAND, cost_rate=COST, fee=FEE):
    feev = [fee / 12, fee / 12, fee / 12, 0.0]
    w = list(w_t)
    out, turn, n_reb, eq_path = [], 0.0, 0, []
    for t in range(len(X)):
        g = [X[t][i] - feev[i] for i in range(4)]
        rp = sum(w[i] * g[i] for i in range(4))
        w = [w[i] * (1 + g[i]) / (1 + rp) for i in range(4)]
        m = months[t]
        eq_now, eq_tgt = w[0] + w[1], w_t[0] + w_t[1]
        reb = {
            "never": False,
            "monthly": True,
            "quarterly": m in (3, 6, 9, 12),
            "annual": m == 12,
            "band": abs(eq_now - eq_tgt) > band,
            "band_each": any(
                abs(w[i] - w_t[i]) > band for i in range(4)
            ),
        }[method]
        cost = 0.0
        if reb:
            to = sum(abs(w_t[i] - w[i]) for i in range(4))
            turn += to
            n_reb += 1
            cost = cost_rate * to
            w = list(w_t)
        out.append((1 + rp) * (1 - cost) - 1)
        eq_path.append(w[0] + w[1])
    return out, turn / (len(X) / 12), w[0] + w[1], n_reb, eq_path, w


# ---- 4. Performance (original stats) ---------------------------------
def stats(r):
    w, peak, mdd, longest, cur = 1.0, 1.0, 0.0, 0, 0
    for x in r:
        w *= 1 + x
        peak = max(peak, w)
        dd = w / peak - 1
        mdd = min(mdd, dd)
        cur = cur + 1 if dd < 0 else 0
        longest = max(longest, cur)
    n = len(r)
    mean = sum(r) / n
    sd = math.sqrt(sum((x - mean) ** 2 for x in r) / (n - 1))
    ce = {
        g: (
            (sum((1 + x) ** (1 - g) for x in r) / n)
            ** (1 / (1 - g))
        )
        ** 12
        - 1
        for g in GAMMAS
    }
    return {
        "cagr": w ** (12 / n) - 1,
        "vol": sd * math.sqrt(12),
        "mdd": mdd,
        "under": longest,
        "ce": ce,
    }


# ---- 5. Lump sum versus staged entry (original entry) ----------------
def staged_value(seg, mseg, wt, k, cost_rate=COST, fee=FEE):
    feev = [fee / 12, fee / 12, fee / 12, 0.0]
    inv, cash = 0.0, 1.0
    w = list(wt)
    for t in range(len(seg)):
        if (
            t < k
        ):  # move 1/k from cash in each of the first k months
            inv += 1.0 / k
            cash -= 1.0 / k
        g = [seg[t][i] - feev[i] for i in range(4)]
        rp = sum(w[i] * g[i] for i in range(4))
        w = [w[i] * (1 + g[i]) / (1 + rp) for i in range(4)]
        inv *= 1 + rp
        cash *= 1 + seg[t][3]
        if mseg[t] == 12:
            to = sum(abs(wt[i] - w[i]) for i in range(4))
            inv *= 1 - cost_rate * to
            w = list(wt)
    return inv + cash


def lump_values(X, months, wt, horizon=120):
    vals = []
    for s in range(len(X) - horizon + 1):
        seg, mseg = X[s : s + horizon], months[s : s + horizon]
        r = run(seg, mseg, wt, "annual")[0]
        v = 1.0
        for x in r:
            v *= 1 + x
        vals.append(v)
    return vals


def entry(X, months, e, k, horizon=120, mkt="us", lumps=None):
    wt = target(e, mkt)
    lumps = lumps or lump_values(X, months, wt, horizon)
    diffs = []
    for s in range(len(X) - horizon + 1):
        staged = staged_value(
            X[s : s + horizon], months[s : s + horizon], wt, k
        )
        diffs.append((s, lumps[s] / staged - 1))
    return diffs


def median(xs):
    xs = sorted(xs)
    n = len(xs)
    return (
        xs[n // 2] if n % 2 else (xs[n // 2 - 1] + xs[n // 2]) / 2
    )


def summarize(diffs):
    d = [x for _, x in diffs]
    worst = min(diffs, key=lambda p: p[1])
    return {
        "n": len(d),
        "win": sum(x > 0 for x in d) / len(d),
        "med": median(d),
        "worst": worst[1],
        "worst_s": worst[0],
        "best": max(d),
    }


def main():
    sys.stdout.reconfigure(
        encoding="utf-8"
    )  # write output as UTF-8
    X, months = make_data()
    col = list(zip(*X))
    print(
        f"Settings: band {BAND:.0%}p, trade cost {COST:.2%}/turnover 1, fee {FEE:.1%}/yr, {T} months, seed 7"
    )
    for name, c in zip(
        ("US stocks", "Korea stocks", "Bonds", "Cash"), col
    ):
        m = sum(c) / len(c)
        sd = math.sqrt(sum((x - m) ** 2 for x in c) / (len(c) - 1))
        print(
            f"  {name}: mean {m * 12:.1%}/yr (arith.), volatility {sd * math.sqrt(12):.1%}/yr"
        )
    print()

    print(
        "[Table 1] 60% stock target (US account) | return | vol | max DD | longest under water | "
        "turnover/yr | rebalances | final stock weight | CE(g=3)"
    )
    w60 = target(0.6)
    for m in METHODS:
        r, turn, eq_end, n_reb, _, _ = run(X, months, w60, m)
        s = stats(r)
        print(
            f"  {NAMES[m]} | {s['cagr']:.2%} | {s['vol']:.1%} | {s['mdd']:.1%} | {s['under']} mo | "
            f"{turn:.1%} | {n_reb} | {eq_end:.1%} | {s['ce'][3]:.2%}"
        )
    print()

    print(
        "[Table 2] By stock weight, never vs annual | return | vol | max DD | final stock weight | CE(g=2,3,5,8)"
    )
    for e in (1.0, 0.8, 0.6, 0.4):
        for m in ("never", "annual"):
            r, turn, eq_end, n_reb, _, _ = run(
                X, months, target(e), m
            )
            s = stats(r)
            ce = ", ".join(f"{s['ce'][g]:.2%}" for g in GAMMAS)
            print(
                f"  Stocks {e:.0%} {NAMES[m]} | {s['cagr']:.2%} | {s['vol']:.1%} | {s['mdd']:.1%} | {eq_end:.1%} | {ce}"
            )
    print()

    print(
        "[Table 3] Does the band trigger? | target | rule | rebalances | turnover/yr | final weights (US,KR,bond,cash)"
    )
    for mkt, e, m in (
        ("us", 1.0, "band"),
        ("kr", 1.0, "band"),
        ("kr", 1.0, "band_each"),
        ("kr", 0.6, "band"),
        ("kr", 0.6, "band_each"),
    ):
        r, turn, eq_end, n_reb, _, w = run(
            X, months, target(e, mkt), m
        )
        lab = "KRW (US70:KR30)" if mkt == "kr" else "USD"
        print(
            f"  {lab} stocks {e:.0%} | {NAMES[m]} | {n_reb} | {turn:.1%} | "
            + ", ".join(f"{x:.1%}" for x in w)
        )
    print()

    print(
        "[Table 4] Lump vs staged (10-year windows, US account) | stocks | staging | windows | lump wins | "
        "median gap | worst regret (start month no.) | best gain"
    )
    for e in (1.0, 0.6):
        lumps = lump_values(X, months, target(e))
        for k in (6, 12, 24):
            d = summarize(entry(X, months, e, k, lumps=lumps))
            print(
                f"  {e:.0%} | {k} mo | {d['n']} | {d['win']:.1%} | {d['med']:+.1%} | {d['worst']:+.1%}({d['worst_s']}) | {d['best']:+.1%}"
            )


if __name__ == "__main__":
    main()
