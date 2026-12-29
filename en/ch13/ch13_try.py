"""Ch. 13: rebuild the table of the 5 published models from monthly returns.

Standard library only. The raw data is not available, so the script builds
synthetic won monthly returns in four sleeves (US stocks in won, Korean stocks,
10-year government bond, deposit) for 2001-01..2026-08 (308 months) and
synthetic dollar returns for 1934-02..2026-08 (1,111 months). One function per
column of the site table (max drawdown, recovery time, worst 12 months, bottom
10% of 12-month returns, 10-year annualized 10/50/90%), then arithmetic checks
among the values printed on the site ([site value]).
Arguments: python ch13_try.py [rebalancing annual|monthly|none]
           [bootstrap paths]   (default: annual 2000)
"""
import math
import random
import sys

sys.stdout.reconfigure(encoding="utf-8")

REBAL = sys.argv[1] if len(sys.argv) > 1 else "annual"
NPATH = int(sys.argv[2]) if len(sys.argv) > 2 else 2000
SEED = 20260923
FEE = [0.001, 0.001, 0.001, 0.0]            # annual fee per sleeve (ch. 12 FEE)
COST = 0.001                                # trading cost per unit moved
MODELS = {          # 5 published models + 2 rows (US, Korea, bond, deposit)
    "M1": ("Conservative", [0.15, 0.05, 0.60, 0.20]),
    "M2": ("Moderately conservative", [0.25, 0.10, 0.55, 0.10]),
    "M3": ("Balanced", [0.35, 0.15, 0.50, 0.00]),
    "M4": ("Growth", [0.50, 0.20, 0.30, 0.00]),
    "M5": ("All-equity", [0.70, 0.30, 0.00, 0.00]),
    "B60": ("60/40 benchmark", [0.42, 0.18, 0.40, 0.00]),
    "R0": ("Deposit", [0.00, 0.00, 0.00, 1.00]),
}
# values on the site's published-model screen, won version (2026-12-18)
SITE = {  # won MDD, dollar MDD, recovery (mo), worst 12, bottom 10%, 10-yr
    "M1": (-9.4, -14.1, 23, -7.8, 1.4, (4.2, 6.2, 6.9)),
    "M2": (-11.1, -17.5, 23, -10.0, 1.7, (5.8, 7.0, 7.7)),
    "M3": (-12.9, -25.4, 23, -12.4, 0.6, (7.1, 7.8, 8.8)),
    "M4": (-19.5, -35.8, 23, -17.1, -2.1, (7.6, 8.8, 10.4)),
    "M5": (-33.5, -51.0, 41, -32.0, -4.8, (7.5, 10.0, 13.3)),
}


# ---- 1. synthetic monthly returns ---------------------------------------
def month_index(y, m, y0=2001, m0=1):
    return (y - y0) * 12 + (m - m0)


# named crisis months of the won sample: (year, month, US in won, KR, bond)
KRW_SHOCKS = [(2002, 6, -0.06, -0.10, 0.004), (2002, 9, -0.07, -0.09, 0.006),
              (2008, 9, -0.04, -0.09, 0.008), (2008, 10, -0.06, -0.20, 0.012), (2008, 11, -0.03, -0.05, 0.010),
              (2020, 2, -0.05, -0.07, 0.004), (2020, 3, -0.09, -0.12, 0.002),
              (2022, 2, -0.02, -0.03, -0.012), (2022, 4, -0.04, -0.04, -0.015), (2022, 6, -0.05, -0.12, -0.014),
              (2022, 9, -0.05, -0.12, -0.020)]


def make_krw(seed=SEED, T=308):
    """Four won sleeves: US stocks (in won), Korean stocks, 10-year bond,
    deposit. Crisis months get the fixed shocks."""
    rng = random.Random(seed)
    shock = {month_index(y, m): (a, b, c) for y, m, a, b, c in KRW_SHOCKS}
    X = []
    for t in range(T):
        z = rng.gauss(0, 1)
        us = 0.0105 + 0.036 * z    # in won: FX offsets part of the swing
        kr = 0.0112 + 0.055 * (0.6 * z + 0.8 * rng.gauss(0, 1))
        bd = 0.0040 + 0.011 * rng.gauss(0, 1) - 0.04 * 0.036 * z
        cash = 0.0024 + 0.0004 * math.sin(2 * math.pi * t / 120)
        if t in shock:
            a, b, c = shock[t]
            us, kr, bd = us + a, kr + b, bd + c
        X.append([us, kr, bd, cash])
    return X


def make_usd(seed=SEED + 1, T=1111):
    """Long dollar sample (from 1934-02): US stocks also fill the Korean
    stock sleeve (the same proxy as line 91 of ch. 12)."""
    rng = random.Random(seed)
    X = []
    for t in range(T):
        z = rng.gauss(0, 1)
        eq = 0.0080 + 0.045 * z
        if rng.random() < 0.012:                 # rare large down month
            eq += rng.gauss(-0.11, 0.04)
        bd = 0.0035 + 0.018 * rng.gauss(0, 1) - 0.05 * 0.045 * z
        cash = 0.0028
        X.append([eq, eq, bd, cash])
    return X


# ---- 2. run fixed weights -----------------------------------------------
def run(X, w0, rebal=REBAL, start_month=1):
    """Back to target every December (or monthly, or never). Fees per sleeve
    per month; trading cost on the weight moved."""
    w = list(w0)
    out = []
    for t, x in enumerate(X):
        g = [x[j] - FEE[j] / 12 for j in range(4)]
        rp = sum(w[j] * g[j] for j in range(4))
        w = [w[j] * (1 + g[j]) / (1 + rp) for j in range(4)]
        month = (start_month - 1 + t) % 12 + 1
        cost = 0.0
        if (rebal == "annual" and month == 12) or rebal == "monthly":
            to = sum(abs(w0[j] - w[j]) for j in range(4))
            cost = COST * to
            w = list(w0)
        out.append((1 + rp) * (1 - cost) - 1)
    return out


# ---- 3. the table, column by column -------------------------------------
def level(r):
    v, out = 1.0, []
    for x in r:
        v *= 1 + x
        out.append(v)
    return out


def max_drawdown(r):
    """Deepest fall from the running peak; also the peak and trough months."""
    peak, peak_t, mdd, at = 1.0, -1, 0.0, (-1, -1)
    for t, v in enumerate(level(r)):
        if v > peak:
            peak, peak_t = v, t
        dd = v / peak - 1
        if dd < mdd:
            mdd, at = dd, (peak_t, t)
    return mdd, at


def recovery(r):
    """Three definitions of recovery time: (a) peak of the max drawdown to
    recovery, (b) its trough to recovery, (c) longest spell under water.
    If not recovered yet, count to the sample end and flag it with '+'."""
    lv = [1.0] + level(r)
    mdd, (p, q) = max_drawdown(r)
    p, q = p + 1, q + 1             # lv has a leading 1.0: shift by one
    rec = next((t for t in range(q, len(lv)) if lv[t] >= lv[p]), None)
    a = (rec - p, True) if rec is not None else (len(lv) - 1 - p, False)
    b = (rec - q, True) if rec is not None else (len(lv) - 1 - q, False)
    longest, cur, peak = 0, 0, lv[0]
    for v in lv[1:]:
        if v >= peak:
            peak, cur = v, 0
        else:
            cur += 1
            longest = max(longest, cur)
    return a, b, longest


def rolling(r, n):
    """Cumulative return of every overlapping n-month window."""
    lv = [1.0] + level(r)
    return [lv[t + n] / lv[t] - 1 for t in range(len(lv) - n)]


def pct(xs, q):
    """Quantile by linear interpolation (the numpy default)."""
    s = sorted(xs)
    k = (len(s) - 1) * q / 100
    f = math.floor(k)
    c = min(f + 1, len(s) - 1)
    return s[f] + (s[c] - s[f]) * (k - f)


def ten_year_overlap(r):
    """Annualize every overlapping 120-month window, then 10/50/90%."""
    ann = [(1 + x) ** (1 / 10) - 1 for x in rolling(r, 120)]
    return [pct(ann, q) for q in (10, 50, 90)], len(ann)


def boot_paths(T, n, L=120, mean_block=12, seed=SEED):
    """Stationary bootstrap (mean block 12 months), as in the site grid of
    ch. 12: each month, jump to a new start with probability 1/12."""
    rng = random.Random(seed)
    paths = []
    for _ in range(n):
        i = rng.randrange(T)
        idx = [i]
        for _ in range(L - 1):
            i = rng.randrange(T) if rng.random() < 1 / mean_block else (i + 1) % T
            idx.append(i)
        paths.append(idx)
    return paths


def ten_year_boot(r, paths):
    ann = []
    for idx in paths:
        v = 1.0
        for i in idx:
            v *= 1 + r[i]
        ann.append(v ** (1 / 10) - 1)
    return [pct(ann, q) for q in (10, 50, 90)]


def ann_return(r):
    return level(r)[-1] ** (12 / len(r)) - 1


# ---- 4. run ---------------------------------------------------------------
def table(X, paths, start_month):
    rows = {}
    for k, (name, w) in MODELS.items():
        r = run(X, w, start_month=start_month)
        mdd, _ = max_drawdown(r)
        rec = recovery(r)
        r12 = rolling(r, 12)
        ov, nwin = ten_year_overlap(r)
        bt = ten_year_boot(r, paths) if paths else None
        rows[k] = dict(name=name, ann=ann_return(r), mdd=mdd, rec=rec, worst12=min(r12), p10_12=pct(r12, 10),
                       ov=ov, nwin=nwin, bt=bt, r=r)
    return rows


def f(x, d=1):
    return f"{100 * x:.{d}f}%"


def main():
    XK, XU = make_krw(), make_usd()
    paths = boot_paths(len(XK), NPATH)
    K = table(XK, paths, start_month=1)
    U = table(XU, None, start_month=2)
    print(f"Setup: rebalancing {REBAL}, annual fee by sleeve {FEE}, trading "
          f"cost {COST}, won {len(XK)} months (2001-01~2026-08), dollar "
          f"{len(XU)} months (1934-02~2026-08), bootstrap {NPATH} paths x "
          f"120 months, seed {SEED}")
    print("\n[synthetic] annual return by sleeve: " + ", ".join(
        f"{n} {f(ann_return([x[j] for x in XK]))}"
        for j, n in enumerate(["US stocks (won)", "Korean stocks",
                               "10-yr bond", "deposit"])))

    print("\nTable 1. Model table rebuilt on synthetic won data (our run)")
    print("model | return | MDD(won) | MDD(dollar) | used (deeper) | "
          "recovery(a) | recovery(b) | longest under water | worst 12m | "
          "12m bottom 10%")
    for k in MODELS:
        a, u = K[k], U[k]
        deeper = min(a["mdd"], u["mdd"])
        (ra, oka), (rb, okb), lg = a["rec"]
        print(f"{k} {a['name']} | {f(a['ann'])} | {f(a['mdd'])} | "
              f"{f(u['mdd'])} | {f(deeper)} | "
              f"{ra}{'' if oka else '+'} mo | {rb}{'' if okb else '+'} mo | "
              f"{lg} mo | {f(a['worst12'])} | {f(a['p10_12'])}")

    print("\nTable 2. 10-year annualized 10/50/90%, two methods (our run)")
    print("model | overlapping 120-month windows (count) | stationary "
          "bootstrap | 90%-10% width (windows / boot)")
    for k in MODELS:
        a = K[k]
        ov, bt = a["ov"], a["bt"]
        print(f"{k} | {f(ov[0])} / {f(ov[1])} / {f(ov[2])} ({a['nwin']}) | "
              f"{f(bt[0])} / {f(bt[1])} / {f(bt[2])} | "
              f"{100 * (ov[2] - ov[0]):.1f}pp / "
              f"{100 * (bt[2] - bt[0]):.1f}pp")

    print("\nTable 3. Order check: does risk deepen with the stock share?")
    seq = ["M1", "M2", "M3", "M4", "M5"]
    for lab, key in (("MDD (won)", lambda k: K[k]["mdd"]),
                     ("MDD (dollar)", lambda k: U[k]["mdd"]),
                     ("worst 12m", lambda k: K[k]["worst12"]),
                     ("12m bottom 10%", lambda k: K[k]["p10_12"]),
                     ("10-yr 10% (win)", lambda k: K[k]["ov"][0]),
                     ("10-yr 50% (win)", lambda k: K[k]["ov"][1])):
        v = [key(k) for k in seq]
        down = all(v[i] >= v[i + 1] for i in range(4))
        up = all(v[i] <= v[i + 1] for i in range(4))
        print(f"{lab}: " + " ".join(f(x) for x in v) + "  -> "
              + ("monotone down" if down else
                 "monotone up" if up else "order broken"))

    print("\nTable 4. Arithmetic among site values ([site value] as input)")

    for k in seq:
        krw, usd, rec, w12, p10, ty = SITE[k]
    for k in seq:
        krw, usd, rec, w12, p10, ty = SITE[k]
        deeper = min(krw, usd)
        src = "dollar long run" if usd < krw else "won sample"
        print(f"{k}: won {krw}% · dollar {usd}% -> used {deeper}% ({src}), "
              f"dollar/won {usd / krw:.2f}, "
              f"10-yr width {ty[2] - ty[0]:.1f}pp, worst12 {w12}% vs won MDD "
              f"{krw}% (gap {w12 - krw:+.1f}pp)")
    print("10-year 10% values: "
          + " ".join(str(SITE[k][5][0]) for k in seq)
          + " (M5 7.5 < M4 7.6: at the low end all-equity is below growth)")
    print("12-month bottom 10%: " + " ".join(str(SITE[k][4]) for k in seq)
          + " (M2 1.7 > M1 1.4: the first two are in reverse order)")
    base, add, years = 10000, 100, 10
    total = base + add * 12 * years
    print(f"Goal screen: start KRW {base / 100:,.0f}M + KRW {add / 100:,.0f}M"
          f" a month x {12 * years} months = KRW {total / 100:,.0f}M "
          f"(screen: KRW 220M)")
    w = MODELS["M2"][1]
    print(f"Statement: KRW 100M x worst 12 months -10.0% = "
          f"{10000 * (1 - 0.100) / 100:,.0f}M / screen end 89.98M "
          f"(loss -10.02M = {-1002 / 10000:.2%})")
    print(f"M2 weights sum {sum(w):.2f}, stocks {w[0] + w[1]:.2f} · "
          f"M5 stocks {sum(MODELS['M5'][1][:2]):.2f}")


if __name__ == "__main__":
    main()
