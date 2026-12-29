"""Chapter 15, try it yourself: rebuild the calculations on the Easy Start result screen.

Standard library only. No network and no file reading.
  1) How the screen numbers fit together: arithmetic checks on values shown on the site
  2) Synthetic monthly won returns (2001-01~2026-08, 308 months) and three crisis windows
  3) Stationary block bootstrap (mean block 12 months): 10/50/90% after 10 years with additions
  4) Overlay of the 10-month signal (crisis gain/loss, certainty-equivalent difference)
  5) Build the "Why this range" sentence and compare it with the screen sentence
Arguments: python ch15_try.py [monthly addition] [mean block] [paths]  (default 0.01 12 2000)
"""
import math
import random
import sys
import textwrap

sys.stdout.reconfigure(encoding="utf-8")

CONTRIB = float(sys.argv[1]) if len(sys.argv) > 1 else 0.01   # monthly addition (of start)
BLOCK = float(sys.argv[2]) if len(sys.argv) > 2 else 12.0     # mean block length (months)
NP = int(sys.argv[3]) if len(sys.argv) > 3 else 2000          # bootstrap paths
SEED = 20260923                 # SEED of the original chapter 12 code
T = 308                         # 2001-01 ~ 2026-08
YEARS = 10
FEE = [0.001, 0.001, 0.001, 0.0]   # annual fee by sleeve (chapter 12 FEE)
COST = 0.001                       # trading cost per unit moved (chapter 12 COST)
MODELS = {"M1": ("Conservative", [0.15, 0.05, 0.60, 0.20]),
          "M2": ("Moderately conservative", [0.25, 0.10, 0.55, 0.10]),
          "M3": ("Balanced", [0.35, 0.15, 0.50, 0.0]), "M4": ("Growth", [0.50, 0.20, 0.30, 0.0]),
          "M5": ("All-equity", [0.70, 0.30, 0.0, 0.0]),
          "B60": ("60/40 benchmark", [0.42, 0.18, 0.40, 0.0])}
KEYS5 = ["M1", "M2", "M3", "M4", "M5"]

# ---- 1. Values on the site [site values, won version, read 2026-12-18] -----------
SITE_CRISIS_WON = {"M1": (209, -241, -766), "M2": (-351, -516, -1002), "M3": (-898, -790, -1238),
                   "M4": (-1593, -1178, -1392), "M5": (-2703, -1753, -1648)}  # KRW 10k, on 100M
SITE_CRISIS_PCT = {"M1": (2.1, -2.4, -7.7), "M2": (-3.5, -5.2, -10.0), "M3": (-9.0, -7.9, -12.4),
                   "M4": (-15.9, -11.8, -13.9), "M5": (-27.0, -17.5, -16.5)}  # number table %
SITE_RANGE = {"M1": (29660, 33720, 37750), "M2": (31680, 36790, 42470), "M3": (32930, 39970, 48700),
              "M4": (33340, 43400, 57630), "M5": (32750, 48980, 75430)}  # result 10/50/90, KRW 10k
SITE_3D10 = {"M1": (29660, 33720, 37750), "M2": (31680, 36790, 42470), "M3": (32930, 39970, 48700),
             "M4": (33340, 43400, 57630), "M5": (32750, 48980, 75430)}  # 3D table, 10-year row
SITE_CAGR10 = {"M1": (4.2, 6.2, 6.9), "M2": (5.8, 7.0, 7.7), "M3": (7.1, 7.8, 8.8),
               "M4": (7.6, 8.8, 10.4), "M5": (7.5, 10.0, 13.3)}  # public model table, 10-yr ann.
SITE_BELOW = {"M1": 0, "M2": 0, "M3": 0, "M4": 0, "M5": 1}  # ended below money put in, %
SITE_6040_MID = 41790
SITE_MDD = {"M1": (-9.4, -14.1), "M2": (-11.1, -17.5), "M3": (-12.9, -25.4), "M4": (-19.5, -35.8), "M5": (-33.5, -51.0)}
SITE_REASON = {
    -10: ("Dip question → up to model 1 — the US long-run calculation (1934–) shows a max "
          "drop of −17.5%, deeper than the −10% you chose, so model 2 and above are left "
          "out (the deeper of the two is used)"),
    -35: ("Dip question → up to model 3 — the US long-run calculation (1934–) shows a max "
          "drop of −35.8%, deeper than the −35% you chose, so model 4 and above are left "
          "out (the deeper of the two is used)"),
    -50: ("Dip question → up to model 4 — the US long-run calculation (1934–) shows a max "
          "drop of −51.0%, deeper than the −50% you chose, so model 5 and above are left "
          "out (the deeper of the two is used)")}
SITE_HEAD = {-10: "Published model closest to your answers: Model 1",
             -35: "Range closest to your answers: Models 2–3",
             -50: "Range closest to your answers: Models 3–4"}


def won(man):
    """Write a KRW 10,000 figure as KRW millions, e.g. 296.6M (rounded to KRW 100,000)."""
    man = int(round(man / 10.0)) * 10
    if man == 0:
        return "0"
    eok, rest = divmod(abs(man), 10000)
    s = f"{abs(man) / 100:,.1f}M"
    return ("−" if man < 0 else "") + s.strip()


def fv_const(r, c=0.01, months=120):
    """End value of 1 at start plus c a month, growing at r a year (additions at month end)."""
    i = (1 + r) ** (1 / 12) - 1
    g = (1 + i) ** months
    return g + c * (g - 1) / i


def implied_rate(target, c=0.01, months=120):
    lo, hi = -0.05, 0.30
    for _ in range(80):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if fv_const(mid, c, months) < target else (lo, mid)
    return (lo + hi) / 2


def site_checks():
    print("[1] How the screen numbers fit together (site values only)")
    ok = 0
    print("  crisis gain/loss (on KRW 100M) / 100M  vs  number table 'Period gain/loss'")
    for m in KEYS5:
        row = []
        for won_v, pct in zip(SITE_CRISIS_WON[m], SITE_CRISIS_PCT[m]):
            calc = won_v / 10000 * 100
            same = round(calc, 1) == pct
            ok += same
            row.append(f"{calc:+6.2f}→{pct:+5.1f} {'same' if same else 'diff'}")
        print(f"   {m} " + " |".join(row))
    print(f"  {ok} of 15 cells agree after rounding")
    same3d = sum(SITE_RANGE[m] == SITE_3D10[m] for m in KEYS5)
    print(f"  result 10/50/90 vs 3D table 10-year row: {same3d} of 5 models identical")
    paid = 10000 + CONTRIB * 10000 * 120
    print(f"  money put in = 100M + {CONTRIB*100:.1f}% x 120 months = KRW {won(paid)}"
          f" ({'same as' if abs(paid-22000) < 1 else 'differs from'} the goal screen, KRW 220M)")
    print("  r solved back from screen amounts, 'growth at r a year' (brackets: model table)")
    print("   model   10%          50%          90%       50% / put in")
    for m in KEYS5:
        r = [implied_rate(v / 10000) * 100 for v in SITE_RANGE[m]]
        print(f"   {m}  " + "  ".join(f"{a:4.1f}({b:4.1f})" for a, b in zip(r, SITE_CAGR10[m]))
              + f"    {SITE_RANGE[m][1]/paid:.2f}x")
    print(f"   60/40 50% KRW {won(SITE_6040_MID)} -> {implied_rate(SITE_6040_MID/10000)*100:.1f}% a year"
          " (model table 60/40: 8.4%)")


# ---- 2. Synthetic monthly won returns and crisis windows ------------------------
def ym(t):
    return f"{2001 + t // 12}-{t % 12 + 1:02d}"


def t_of(y, m):
    return (y - 2001) * 12 + (m - 1)


CRISES = [("2008 crisis", t_of(2007, 11), t_of(2009, 2)), ("2020 COVID", t_of(2020, 1), t_of(2020, 3)),
          ("2022 rate rise", t_of(2022, 1), t_of(2022, 12))]


def make_history(seed=SEED):
    """Synthetic monthly returns of four sleeves (US stocks in won, Korean stocks, 10-yr govt
    bond, deposit). Fixed shocks are put into the crisis windows."""
    rng = random.Random(seed)
    X = []
    for t in range(T):
        z1, z2, z3 = rng.gauss(0, 1), rng.gauss(0, 1), rng.gauss(0, 1)
        us = 0.0128 + 0.040 * z1
        kr = 0.0132 + 0.055 * (0.6 * z1 + 0.8 * z2)
        bd = 0.0044 + 0.014 * (-0.15 * z1 + 0.99 * z3)
        cash = 0.0034 - 0.0022 * t / T
        y, m = 2001 + t // 12, t % 12 + 1
        s = 0.3                                           # less noise plus a shock in crises
        if t_of(2002, 4) <= t <= t_of(2002, 9):
            us, kr, bd = -0.025 + s * 0.04 * z1, -0.035 + s * 0.05 * z2, 0.006 + s * 0.01 * z3
        if CRISES[0][1] <= t <= CRISES[0][2]:             # 2008: weak won cushions US stocks
            us, kr, bd = -0.012 + s * 0.04 * z1, -0.036 + s * 0.05 * z2, 0.0085 + s * 0.01 * z3
        if (y, m) == (2020, 2):
            us, kr, bd = -0.055, -0.065, 0.004
        if (y, m) == (2020, 3):
            us, kr, bd = -0.105, -0.140, -0.002
        if (y, m) in ((2020, 4), (2020, 5)):
            us, kr, bd = 0.07, 0.08, 0.003
        if CRISES[2][1] <= t <= CRISES[2][2]:             # 2022: stocks and bonds fall together
            us, kr, bd = -0.011 + s * 0.04 * z1, -0.019 + s * 0.05 * z2, -0.0085 + s * 0.01 * z3
        X.append([max(us, -0.9), max(kr, -0.9), max(bd, -0.9), cash])
    return X


def signals(X):
    """A stock sleeve is on when its index is at or above its 10-month average.
    Month t weights use values up to the end of month t-1."""
    lvl = [[1.0], [1.0]]
    for row in X:
        for j in (0, 1):
            lvl[j].append(lvl[j][-1] * (1 + row[j]))
    on = []
    for t in range(len(X)):                               # lvl[j][t] = level at end of t-1
        s = []
        for j in (0, 1):
            if t < 10:
                s.append(True)
            else:
                s.append(lvl[j][t] >= sum(lvl[j][t - 9:t + 1]) / 10)
        on.append(tuple(s))
    return on


def target(w, sig):
    w = list(w)
    if sig is not None:
        for j in (0, 1):
            if not sig[j]:
                w[3] += w[j]
                w[j] = 0.0
    return w


def run_path(X, w0, trend=False):
    """Chapter 12 run_path rewritten: reset to target in December and when the signal flips,
    and charge cost on the weight moved."""
    sig = signals(X) if trend else None
    s0 = sig[0] if trend else None
    w = target(w0, s0)
    rets = []
    for t, row in enumerate(X):
        g = [row[j] - FEE[j] / 12 for j in range(4)]
        rp = sum(w[j] * g[j] for j in range(4))
        w = [w[j] * (1 + g[j]) / (1 + rp) for j in range(4)]
        s_new = sig[t + 1] if trend and t + 1 < len(X) else s0
        cost = 0.0
        if t % 12 == 11 or (trend and s_new != s0):
            tgt = target(w0, s_new)
            cost = COST * sum(abs(a - b) for a, b in zip(tgt, w))
            w = tgt
        s0 = s_new
        rets.append((1 + rp) * (1 - cost) - 1)
    return rets


def crisis_stats(r, a, b):
    """Window gain/loss, max drop inside it, months from the low back to the earlier peak."""
    v, peak, mdd, trough_t, peak_at_trough = 1.0, 1.0, 0.0, a - 1, 1.0
    path = {}
    for t in range(a, b + 1):
        v *= 1 + r[t]
        path[t] = v
        peak = max(peak, v)
        dd = v / peak - 1
        if dd < mdd:
            mdd, trough_t, peak_at_trough = dd, t, peak
    rec = 0
    if mdd < 0:
        w = path[trough_t]
        rec = None
        for t in range(trough_t + 1, len(r)):
            w *= 1 + r[t]
            if w >= peak_at_trough - 1e-12:
                rec = t - trough_t
                break
    return v - 1, mdd, rec


def ce(r, g):
    x = [1 + v for v in r]
    if min(x) <= 0:
        return -1.0
    if g == 1:
        m = math.exp(sum(math.log(v) for v in x) / len(x))
    else:
        m = (sum(v ** (1 - g) for v in x) / len(x)) ** (1 / (1 - g))
    return m ** 12 - 1


# ---- 3. Stationary block bootstrap: range after 10 years -------------------------
def boot_index(n, L, block, rng):
    out = []
    for _ in range(n):
        i = rng.randrange(T)
        row = [i]
        for _ in range(L - 1):
            i = rng.randrange(T) if rng.random() < 1 / block else (i + 1) % T
            row.append(i)
        out.append(row)
    return out


def grow(X, idx, w0, contrib, years=YEARS, trend=False, warm=10):
    """One path: apply returns at month end, reset every 12 months, then add money.
    With the signal, warm up on the first `warm` months."""
    h = list(w0)
    lv = [1.0, 1.0]
    hist = [[], []]
    sig = (True, True)
    if trend:
        for k in idx[:warm]:
            for j in (0, 1):
                lv[j] *= 1 + X[k][j]
                hist[j].append(lv[j])
        sig = tuple(hist[j][-1] >= sum(hist[j][-10:]) / 10 for j in (0, 1))
        idx = idx[warm:]
        h = target(w0, sig)
    for m in range(years * 12):
        row = X[idx[m]]
        for j in range(4):
            h[j] *= 1 + row[j] - FEE[j] / 12
        new = sig
        if trend:
            for j in (0, 1):
                lv[j] *= 1 + row[j]
                hist[j].append(lv[j])
            new = tuple(hist[j][-1] >= sum(hist[j][-10:]) / 10 for j in (0, 1))
        if m % 12 == 11 or new != sig:
            tot = sum(h)
            tgt = target(w0, new)
            to = sum(abs(h[j] / tot - tgt[j]) for j in range(4))
            tot *= 1 - COST * to
            h = [tot * tgt[j] for j in range(4)]
        sig = new
        tgt = target(w0, sig)
        for j in range(4):
            h[j] += contrib * tgt[j]
    return sum(h)


def pct(xs, q):
    s = sorted(xs)
    k = (len(s) - 1) * q / 100
    f = math.floor(k)
    c = min(f + 1, len(s) - 1)
    return s[f] + (s[c] - s[f]) * (k - f)


def range10(X, contrib=CONTRIB, block=BLOCK, n=NP, seed=SEED, years=YEARS, keys=None):
    rng = random.Random(seed + 1)
    trend_on = keys is None
    idx = boot_index(n, years * 12 + 10, block, rng)
    out = {}
    for k in (keys or list(MODELS)):
        fin = [grow(X, p[10:], MODELS[k][1], contrib, years) for p in idx]
        out[k] = fin
    if trend_on:
        out["M5:trend"] = [grow(X, p, MODELS["M5"][1], contrib, years, trend=True) for p in idx]
    return out


# ---- 5. The "Why this range" sentence --------------------------------------------
def fmt(x, digits=1):
    return f"{x:.{digits}f}".replace("-", "−")     # the screen uses the minus sign U+2212


def reason(valley):
    deep = {i + 1: min(SITE_MDD[m]) for i, m in enumerate(KEYS5)}   # deeper of won and dollar
    allowed = [i for i in range(1, 6) if deep[i] >= valley]
    top = max(allowed) if allowed else 1            # model 1 always stays
    lo = max(1, top - 1)                             # one step below is shown too
    head = (f"Published model closest to your answers: Model {top}" if lo == top
            else f"Range closest to your answers: Models {lo}–{top}")
    nxt = top + 1
    if nxt > 5:
        return head, "Dip question → up to model 5", (lo, top)
    krw, usd = SITE_MDD[KEYS5[nxt - 1]]
    which = "US long-run calculation (1934–)" if usd <= krw else "won sample (2001–)"
    text = (f"Dip question → up to model {top} — the {which} shows a max drop of "
            f"{fmt(deep[nxt])}%, deeper than the {fmt(valley, 0)}% you chose, so model {nxt} "
            "and above are left out (the deeper of the two is used)")
    return head, text, (lo, top)


def main():
    site_checks()
    X = make_history()
    print()
    print(f"[2] Synthetic monthly won returns {ym(0)}~{ym(T-1)} ({T} months, seed {SEED})")
    names = ["US stocks (won)", "Korean stocks", "10-yr govt bond", "Deposit"]
    for j, nm in enumerate(names):
        col = [row[j] for row in X]
        ann = math.prod(1 + v for v in col) ** (12 / T) - 1
        sd = (sum((v - sum(col) / T) ** 2 for v in col) / (T - 1)) ** 0.5 * math.sqrt(12)
        print(f"  {nm:<16} annual {ann*100:5.1f}%  volatility {sd*100:5.1f}%")
    plain = {k: run_path(X, MODELS[k][1]) for k in MODELS}
    trend = {k: run_path(X, MODELS[k][1], trend=True) for k in MODELS}
    print("  crisis windows: " + ", ".join(f"{n} {ym(a)}~{ym(b)}" for n, a, b in CRISES))
    print("  On KRW 100M, our run (synthetic). Cell: gain/loss (KRW 10k), max drop %, recovery mo")
    print("        2008 crisis         2020 COVID         2022 rate rise     | site (KRW 10k)")
    for k in list(MODELS):
        cells = []
        for n, a, b in CRISES:
            tot, mdd, rec = crisis_stats(plain[k], a, b)
            cells.append(f"{tot*10000:+6.0f} {mdd*100:5.1f} {('-' if rec is None else rec):>3}")
        site = "/".join(f"{v:+d}" for v in SITE_CRISIS_WON[k]) if k in SITE_CRISIS_WON else ""
        print(f"   {k:<3} " + " | ".join(cells) + f" | {site}")

    print()
    print(f"[3] Range after 10 yr: stationary bootstrap, mean block {BLOCK:g} mo, {NP} paths,"
          f" addition {CONTRIB*100:g}% a month")
    res = range10(X)
    paid = 1 + CONTRIB * 120
    print(f"  money put in KRW {won(paid*10000)}")
    print("  model (KRW)         10%         50%         90%   below put in")
    for k in list(MODELS) + ["M5:trend"]:
        f = res[k]
        q = [pct(f, p) * 10000 for p in (10, 50, 90)]
        below = sum(v < paid for v in f) / len(f) * 100
        print(f"   {k:<9} {won(q[0]):>11} {won(q[1]):>11} {won(q[2]):>11}   {below:5.1f}%")
        if k in SITE_RANGE:
            print(f"   └ site    {won(SITE_RANGE[k][0]):>11} {won(SITE_RANGE[k][1]):>11} {won(SITE_RANGE[k][2]):>11}"
                  f"   {SITE_BELOW[k]:5.1f}%")
    print(f"  site 60/40(50%): KRW {won(SITE_6040_MID)}")

    print()
    print("[4] Overlay: following the signal (our run, one synthetic history)")
    print("        2008 (KRW 10k)  2020 (KRW 10k)  2022 (KRW 10k) | CE(γ=2.35) gap")
    for k in KEYS5:
        cells = []
        for n, a, b in CRISES:
            p_ = crisis_stats(plain[k], a, b)[0] * 10000
            t_ = crisis_stats(trend[k], a, b)[0] * 10000
            cells.append(f"{p_:+6.0f}→{t_:+6.0f}")
        d = ce(trend[k], 2.35) - ce(plain[k], 2.35)
        print(f"   {k}  " + " |".join(cells) + f" | {d*100:+.2f}%p")
    print("  site values M5: 2008 −2,703→−552, 2020 −1,753→−643,")
    print("                  2022 −1,648→−1,365 (KRW 10k), CE gap −0.16%")
    print("  Top two by certainty equivalent (fixed weights, synthetic history):")
    for g in (0.66, 2.35, 8):
        order = sorted(KEYS5, key=lambda k: -ce(plain[k], g))
        print(f"   γ {g:<4}  1st {order[0]}  2nd {order[1]}  gap {(ce(plain[order[0]], g) - ce(plain[order[1]], g))*100:.2f}pp")
    print("  site reference line: γ 0.66 → models 5·4, γ 2.35 → models 5·4, γ 8 → models 3·2")

    print()
    print("[5] The 'Why this range' sentence")
    print("    (rule built from the site max drops, checked word for word against the screen)")
    for v in (-10, -20, -35, -50):
        head, text, rg = reason(v)
        if v in SITE_REASON:
            tag = "same wording" if (text == SITE_REASON[v] and head == SITE_HEAD[v]) else "differs"
        else:
            tag = "no capture (not verified)"
        print(f"  dip {fmt(v, 0)}% → range {rg[0]}~{rg[1]} | {tag}\n    {head}")
        for part in textwrap.wrap(text, 80):
            print(f"    {part}")


if __name__ == "__main__":
    main()
