"""Chapter 16, try it yourself: rebuild the calculations behind the withdrawal design,
    deciding together, the statement, the 3D grid and the language screens.

Standard library only. Synthetic data and bootstrap come from chapter 15's ch15_try.py.
  1) How statement and withdrawal-table numbers fit together (site values only)
  2) 30-year withdrawal simulation: chance of running out, 10/50% left (synthetic data)
  3) Common range of two people: the lower of the two at both ends
  4) 3D grid interpolation: straight lines between the 5, 10, 20, 30, 40-year cells
  5) Won screen numbers vs U.S. Edition numbers
Arguments: python ch16_try.py [years before withdrawing] [horizon] [paths]  (default 10 30 1000)
"""
import math
import os
import random
import sys

sys.stdout.reconfigure(encoding="utf-8")
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "ch15")]
import ch15_try as c  # noqa: E402  (chapter 15 synthetic data, bootstrap, won, pct)

START = int(sys.argv[1]) if len(sys.argv) > 1 else 10
HORIZON = int(sys.argv[2]) if len(sys.argv) > 2 else 30
NP = int(sys.argv[3]) if len(sys.argv) > 3 else 1000
CONTRIB = 0.01

# ---- Site values [won version, read 2026-12-18] ----------------------------------
SITE_DRAW_M2 = {0.03: (0.0, 67100, 94880), 0.04: (0.0, 54050, 79360),
                0.05: (0.0, 41010, 63750)}  # run out %, low 10, median 50 (KRW 10k)
SITE_DRAW_4 = {"M1": (0.0, 38200, 53840), "M2": (0.0, 54050, 79360), "M3": (0.0, 69700, 112880),
               "M4": (0.0, 81630, 157900), "M5": (0.1, 90390, 248270)}
SITE_3D = {  # horizon: (10%, 50%, 90%) KRW 10k on 100M, addition 1%, no withdrawals
    "M1": {5: (18360, 20250, 22010), 10: (29660, 33720, 37750), 20: (63340, 75190, 88580), 30: (119970, 147850, 180840), 40: (214980, 275430, 348910)},
    "M2": {5: (18910, 21180, 23570), 10: (31680, 36790, 42470), 20: (72740, 89490, 109490), 30: (149380, 192740, 247290), 40: (292860, 395060, 533470)},
    "M3": {5: (19160, 22120, 25600), 10: (32930, 39970, 48700), 20: (80440, 105840, 139990), 30: (177370, 248490, 352880), 40: (375350, 560770, 849730)},
    "M4": {5: (18930, 23130, 28400), 10: (33340, 43400, 57630), 20: (85840, 124840, 186210), 30: (199790, 319690, 529610), 40: (453250, 798270, 1456150)},
    "M5": {5: (18130, 24690, 33740), 10: (32750, 48980, 75430), 20: (89220, 158900, 296220), 30: (219930, 462950, 1013620), 40: (547520, 1322660, 3346180)}}
SITE_CAGR50 = {"M1": 6.2, "M2": 7.0, "M3": 7.8, "M4": 8.8, "M5": 10.0}
SITE_WORST12 = {"M1": -7.8, "M2": -10.0, "M3": -12.4, "M4": -17.1, "M5": -32.0}
SITE_STMT = (10000, 8998, -1002)            # statement: start, end, loss (KRW 10k)
SITE_EN = {"M2": (298800, 361900, 436000), "6040": 404900}   # U.S. Edition, $, start $100,000
SITE_EN_CRISIS = {"Dot-com 2000–02": 660, "2008 crisis": -10561, "COVID 2020": -2087, "Rates 2022": -14171}
VALLEY_TOP = {-10: 1, -20: 2, -35: 3, -50: 4}   # ch. 15 reason(): dip -> top of the range


def site_checks():
    print("[1] Statement and withdrawal-table numbers (site values only)")
    s, e, l = SITE_STMT
    print(f"  statement: 100M x (1 {SITE_WORST12['M2']:+.1f}%) = KRW {c.won(s * (1 + SITE_WORST12['M2'] / 100))}")
    print(f"             screen end {e / 100:,.2f}M, loss {l / 100:,.2f}M → loss rate {l / s * 100:.2f}%")
    print("  same statement by model (worst 12 months x 100M):")
    print("   " + ", ".join(f"{m} {c.won(10000 * (1 + v / 100))}" for m, v in SITE_WORST12.items()))
    print("  withdrawal table by hand: run the 10-year median balance 20 years at r a year")
    print("  (model table 50%), taking the same amount each year (median path grows evenly)")
    print("   model rate   10y balance  per year  30y by hand   site median  ratio")
    for m in ("M1", "M2", "M3", "M4", "M5"):
        b10 = SITE_3D[m][10][1] / 10000
        r = SITE_CAGR50[m] / 100
        for rate in ((0.03, 0.04, 0.05) if m == "M2" else (0.04,)):
            a = b10 * rate
            b30 = b10 * (1 + r) ** 20 - a * ((1 + r) ** 20 - 1) / r
            site = (SITE_DRAW_M2 if m == "M2" else SITE_DRAW_4)[rate if m == "M2" else m][2]
            print(f"   {m} {rate*100:.0f}%  {c.won(b10*10000):>11} {c.won(a*10000):>9}"
                  f" {c.won(b30*10000):>12} {c.won(site):>13}  {b30*10000/site:.2f}")


# ---- 2. Withdrawal simulation ----------------------------------------------
def draw_path(X, idx, w0, rate, start=START, horizon=HORIZON, contrib=CONTRIB, infl=0.0):
    """Month-end return → reset every 12 months → add (before start) or withdraw (after).
    Withdrawal = balance at start x rate, 1/12 a month. infl>0 raises it every year."""
    h = list(w0)
    a = 0.0
    for m in range(horizon * 12):
        row = X[idx[m]]
        for j in range(4):
            h[j] *= 1 + row[j] - c.FEE[j] / 12
        if m % 12 == 11:
            tot = sum(h)
            to = sum(abs(h[j] / tot - w0[j]) for j in range(4))
            tot *= 1 - c.COST * to
            h = [tot * w0[j] for j in range(4)]
        if m < start * 12:
            for j in range(4):
                h[j] += contrib * w0[j]
            continue
        if m == start * 12:
            a = sum(h) * rate / 12
        elif infl and (m - start * 12) % 12 == 0:
            a *= 1 + infl
        tot = sum(h)
        if tot <= a:
            return 0.0, True
        h = [v * (1 - a / tot) for v in h]
    return sum(h), False


def draw_table(X, keys, rates, start=START, horizon=HORIZON, n=NP, seed=c.SEED + 7, infl=0.0):
    rng = random.Random(seed)
    idx = c.boot_index(n, horizon * 12, 12, rng)
    out = {}
    for k in keys:
        for r in rates:
            res = [draw_path(X, p, c.MODELS[k][1], r, start, horizon, infl=infl) for p in idx]
            fin = [v for v, _ in res]
            ruin = sum(b for _, b in res) / n * 100
            out[(k, r)] = (ruin, c.pct(fin, 10) * 10000, c.pct(fin, 50) * 10000)
    return out


# ---- 3. Common range of two people -----------------------------------------------
def rng_of(valley):
    top = VALLEY_TOP[valley]
    return (max(1, top - 1), top)


def common(r1, r2):
    """As the screen sentence says: the lower of the two at both the top and bottom ends."""
    return (min(r1[0], r2[0]), min(r1[1], r2[1]))


def overlap(r1, r2):
    """Alternative for comparison: only the cells where the ranges overlap (else none)."""
    lo, hi = max(r1[0], r2[0]), min(r1[1], r2[1])
    return (lo, hi) if lo <= hi else None


# ---- 4. 3D grid interpolation ----------------------------------------------------
KNOTS = [0, 5, 10, 20, 30, 40]


def grid_mult(m, q):
    """Multiple of the starting amount. Year 0 is 1."""
    return [1.0] + [SITE_3D[m][y][q] / 10000 for y in KNOTS[1:]]


def interp(m, q, year, log=False):
    g = grid_mult(m, q)
    for i in range(len(KNOTS) - 1):
        a, b = KNOTS[i], KNOTS[i + 1]
        if a <= year <= b:
            u = (year - a) / (b - a)
            if log:
                return math.exp(math.log(g[i]) * (1 - u) + math.log(g[i + 1]) * u)
            return g[i] * (1 - u) + g[i + 1] * u
    raise ValueError(year)


def main():
    site_checks()
    X = c.make_history()

    print()
    print(f"[2] Withdrawal simulation (synthetic data, {NP} paths)")
    print(f"    add 1% for {START} years → then withdraw a fixed amount yearly → at year {HORIZON}")
    t = draw_table(X, ["M2"], (0.03, 0.04, 0.05))
    print("  model 2      run out     bottom 10% left    median 50%   (KRW)")
    for r in (0.03, 0.04, 0.05):
        ru, p10, p50 = t[("M2", r)]
        s = SITE_DRAW_M2[r]
        print(f"   {r*100:.0f}% a year   {ru:6.1f}%   {c.won(p10):>14}   {c.won(p50):>12}")
        print(f"   └ site      {s[0]:6.1f}%   {c.won(s[1]):>14}   {c.won(s[2]):>12}")
    t4 = draw_table(X, c.KEYS5, (0.04,))
    print("  4% a year    run out     bottom 10% left    median 50%")
    for k in c.KEYS5:
        ru, p10, p50 = t4[(k, 0.04)]
        s = SITE_DRAW_4[k]
        print(f"   {k}          {ru:6.1f}%   {c.won(p10):>14}   {c.won(p50):>12}")
        print(f"   └ site      {s[0]:6.1f}%   {c.won(s[1]):>14}   {c.won(s[2]):>12}")

    print()
    print("[3] Common range of two people (dip question, 4×4)")
    vs = [-10, -20, -35, -50]
    print("  (left: screen rule 'lower of the two at both ends' | right: overlap only)")
    print("  me \\ other      " + " ".join(f"{v:>4}%" for v in vs) + "  | " + " ".join(f"{v:>4}%" for v in vs))
    for v1 in vs:
        cells = []
        alt = []
        for v2 in vs:
            lo, hi = common(rng_of(v1), rng_of(v2))
            cells.append(f"{lo}~{hi}" if lo != hi else f"  {lo}  ")
            o = overlap(rng_of(v1), rng_of(v2))
            alt.append("none" if o is None else (f"{o[0]}~{o[1]}" if o[0] != o[1] else f"{o[0]}"))
        print(f"  {v1:>4}% ({rng_of(v1)[0]}~{rng_of(v1)[1]})    " + " ".join(f"{s.strip():>5}" for s in cells)
              + "  | " + " ".join(f"{a:>5}" for a in alt))
    print("  captured screen: my cells 2~3 are filled, the other person is still empty")

    print()
    print("[4] 3D grid interpolation (site 3D table multiples, 100M = 1x)")
    print("  model 2 median (50%) cells:")
    print("   " + ", ".join(f"{y}y {v:.3f}" for y, v in zip(KNOTS, grid_mult("M2", 1))))
    print("  horizon  linear (screen method)  log-linear       gap")
    for y in (3, 7, 15, 25, 35):
        a = interp("M2", 1, y)
        b = interp("M2", 1, y, log=True)
        print(f"   {y:>2}y   {a:7.3f}x {c.won(a*10000):>10}   {b:7.3f}x {c.won(b*10000):>10}   {(a/b-1)*100:+5.1f}%")
    print("  yearly growth between cells (median, amounts incl. additions, %):")
    print("        5→10y    10→20y   20→30y   30→40y")
    for m in c.KEYS5:
        g = grid_mult(m, 1)
        rates = [((g[i + 1] / g[i]) ** (1 / (KNOTS[i + 1] - KNOTS[i])) - 1) * 100 for i in range(1, len(KNOTS) - 1)]
        print(f"   {m}  " + "  ".join(f"{r:7.1f}" for r in rates))
    print("  90% / 10% in the 40-year cell:")
    print("   " + ", ".join(f"{m} {SITE_3D[m][40][2]/SITE_3D[m][40][0]:.2f}x" for m in c.KEYS5))

    print()
    print("[5] Won screen vs U.S. Edition (model 2, 10 years, addition 1%)")
    ko = [v / 10000 for v in SITE_3D["M2"][10]]
    en = [v / 100000 for v in SITE_EN["M2"]]
    for lab, a, b in zip(("10%", "50%", "90%"), ko, en):
        print(f"   {lab}: won {a:.3f}x   U.S. {b:.3f}x   gap {(b/a-1)*100:+.1f}%")
    print(f"   60/40 median: won {41790/10000:.3f}x   U.S. {SITE_EN['6040']/100000:.3f}x")
    print("   U.S. Edition crisis gain/loss (on $100,000):")
    print("   " + ", ".join(f"{k} {v:+,}" for k, v in SITE_EN_CRISIS.items()))
    print("   → the U.S. Edition has its own sample (1990-07~) and assets (US stocks, developed")
    print("     ex-US stocks, 10-yr Treasury, T-bills): not the won screen at an exchange rate")


if __name__ == "__main__":
    main()
