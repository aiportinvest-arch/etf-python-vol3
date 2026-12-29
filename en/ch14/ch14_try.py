"""Ch. 14: rebuild in code the questions of Easy Start that involve numbers.

Standard library only. The site source was not seen: this is a rebuild from
the text and numbers on the screen (won version).
  1) Coin question (Q3): solve, under CRRA utility, the gamma at which you
     take this gamble but refuse the next worse one.
  2) Dip question (Q4): use the deeper of two max drawdowns, find the models
     you can stand and add one step down.
  3) 'For reference' line: rank certainty equivalents (CE) on synthetic
     returns (not used for the range).
  4) Behavior questions (Q5, Q6): estimate the stock-sleeve loss and flag
     conflicts with the dip answer (our own hypothesis).
Arguments: python ch14_try.py [heads gain (share of the stake, 0.30)]
           [wealth multiple W (default 1)]
"""
import math
import random
import sys

sys.stdout.reconfigure(encoding="utf-8")
GAIN = float(sys.argv[1]) if len(sys.argv) > 1 else 0.30
WEALTH = float(sys.argv[2]) if len(sys.argv) > 2 else 1.0

# ---- values copied from the screen [site value] -----------------------------
COIN = [("None", None), ("-10M", 0.10), ("-15M", 0.15), ("-20M", 0.20),
        ("-25M", 0.25)]
SITE_BOUNDS = {"None": "γ > 6.33", "-10M": "γ 3.30 ~ 6.33",
               "-15M": "γ 1.67 ~ 3.30", "-20M": "γ 0.66 ~ 1.67",
               "-25M": "γ ≤ 0.66"}
GRID = [0.5, 0.66, 1, 1.05, 1.5, 1.67, 2, 2.35, 3, 3.3, 4, 4.57, 5, 6.33,
        6.5, 8, 10]                                     # ch. 12 gamma grid
MDD = {  # model: max drawdown % (won 2001~, dollar 1934~)
    1: (-9.4, -14.1), 2: (-11.1, -17.5), 3: (-12.9, -25.4), 4: (-19.5, -35.8), 5: (-33.5, -51.0)}
VALLEYS = [-10, -20, -35, -50]
SITE_RANGE = {-10: "Model 1", -20: None, -35: "Models 2–3",
              -50: "Models 3–4"}                        # None = no capture
SITE_REF = {8: (3, 2), 2.35: (5, 4), 0.66: (5, 4)}      # gamma: CE 1st, 2nd
WEIGHTS = {1: [0.15, 0.05, 0.60, 0.20], 2: [0.25, 0.10, 0.55, 0.10], 3: [0.35, 0.15, 0.50, 0.0],
           4: [0.50, 0.20, 0.30, 0.0], 5: [0.70, 0.30, 0.0, 0.0]}
CRISIS_LOW = {"2020 COVID": (-15.2, -19.8),
              "2022 rate shock": (-9.3, -23.1)}   # Q5 chart: month-end low
SITE_CRISIS = {"2020 COVID": [-2.4, -5.2, -7.9, -11.8, -17.5],
               "2022 rate shock": [-7.7, -10.0, -12.4, -13.9, -16.5]}


# ---- 1. coin question: CRRA utility and the indifference gamma --------------
def u(x, g):
    """CRRA utility. Log when gamma = 1."""
    return math.log(x) if abs(g - 1) < 1e-12 else (x ** (1 - g) - 1) / (1 - g)


def gamble_gain(g, loss, gain=GAIN, w=WEALTH):
    """Expected utility of the 50/50 gamble minus not playing. Positive means
    take it. The stake (KRW 100M) is the unit. CRRA ignores scale, so divide
    by wealth w (now = 1) to keep large gamma numerically clean."""
    return 0.5 * u(1 + gain / w, g) + 0.5 * u(1 - loss / w, g) - u(1.0, g)


def indiff_gamma(loss, gain=GAIN, w=WEALTH, lo=0.01, hi=200.0):
    """Bisect for the gamma where the difference is zero (it is monotone)."""
    if gamble_gain(hi, loss, gain, w) > 0:
        return math.inf
    for _ in range(200):
        m = (lo + hi) / 2
        if gamble_gain(m, loss, gain, w) > 0:
            lo = m
        else:
            hi = m
    return (lo + hi) / 2


def coin_intervals(gain=GAIN, w=WEALTH):
    """(lower, upper) bound of each choice: take that gamble (gamma < own
    bound) and refuse the next worse one (gamma > next bound)."""
    b = [indiff_gamma(L, gain, w) for _, L in COIN[1:]]   # 10,15,20,25% loss
    out = {"None": (b[0], math.inf)}
    for i, (name, _) in enumerate(COIN[1:]):
        out[name] = (b[i + 1] if i + 1 < len(b) else 0.0, b[i])
    return out, b


def ce_gamble(g, loss, gain=GAIN, w=WEALTH):
    """Certainty equivalent of the gamble in units of KRW 10,000: the sure
    amount with the same utility, minus the amount held now."""
    eu = 0.5 * u(w + gain, g) + 0.5 * u(w - loss, g)
    x = math.exp(eu) if abs(g - 1) < 1e-12 else (eu * (1 - g) + 1) ** (1 / (1 - g))
    return (x - w) * 10000


# ---- 2. dip question: the range rule ----------------------------------------
def deeper(m):
    return min(MDD[m])


def valley_range(v, neighbor=True, use="deeper", strict=False):
    """Highest model you can stand for a dip v (%), plus one step down.
    Model 1 always stays."""
    pick = {"deeper": deeper, "krw": lambda m: MDD[m][0], "usd": lambda m: MDD[m][1]}[use]
    ok = [m for m in range(1, 6) if (pick(m) > v if strict else pick(m) >= v)]
    top = max(ok) if ok else 1
    lo = max(1, top - 1) if neighbor else top
    return lo, top


def reason(v):
    lo, top = valley_range(v)
    nxt = top + 1
    if nxt > 5:
        return "Dip -> up to model 5 (none left out)"
    krw, usd = MDD[nxt]
    src = "US long run (1934-)" if usd < krw else "won sample (2001-)"
    return (f"Dip -> up to model {top}: {src} max drop {deeper(nxt)}% is "
            f"deeper than your {v}%, so model {nxt}+ is out")


def label(lo, top):
    return f"Model {top}" if lo == top else f"Models {lo}–{top}"


# ---- 3. reference line: CE ranking on synthetic returns ---------------------
def make_krw(seed=20260923, T=308):
    shocks = [(2002, 6, -0.06, -0.10, 0.004), (2002, 9, -0.07, -0.09, 0.006), (2008, 9, -0.04, -0.09, 0.008),
              (2008, 10, -0.06, -0.20, 0.012), (2008, 11, -0.03, -0.05, 0.010), (2020, 2, -0.05, -0.07, 0.004),
              (2020, 3, -0.09, -0.12, 0.002), (2022, 2, -0.02, -0.03, -0.012), (2022, 4, -0.04, -0.04, -0.015),
              (2022, 6, -0.05, -0.12, -0.014), (2022, 9, -0.05, -0.12, -0.020)]
    sh = {(y - 2001) * 12 + (m - 1): (a, b, c) for y, m, a, b, c in shocks}
    rng = random.Random(seed)
    X = []
    for t in range(T):
        z = rng.gauss(0, 1)
        us = 0.0105 + 0.036 * z
        kr = 0.0112 + 0.055 * (0.6 * z + 0.8 * rng.gauss(0, 1))
        bd = 0.0040 + 0.011 * rng.gauss(0, 1) - 0.04 * 0.036 * z
        cash = 0.0024 + 0.0004 * math.sin(2 * math.pi * t / 120)
        if t in sh:
            a, b, c = sh[t]
            us, kr, bd = us + a, kr + b, bd + c
        X.append([us, kr, bd, cash])
    return X


def run(X, w0, fee=(0.001, 0.001, 0.001, 0.0), cost=0.001):
    w, out = list(w0), []
    for t, x in enumerate(X):
        g = [x[j] - fee[j] / 12 for j in range(4)]
        rp = sum(w[j] * g[j] for j in range(4))
        w = [w[j] * (1 + g[j]) / (1 + rp) for j in range(4)]
        c = 0.0
        if t % 12 == 11:
            c = cost * sum(abs(w0[j] - w[j]) for j in range(4))
            w = list(w0)
        out.append((1 + rp) * (1 - c) - 1)
    return out


def ce(r, g):
    """Same formula as ch. 12 ce: annualized power mean of monthly (1+r)."""
    if any(1 + x <= 0 for x in r):
        return -1.0
    if g == 1:
        m = math.exp(sum(math.log(1 + x) for x in r) / len(r))
    else:
        m = (sum((1 + x) ** (1 - g) for x in r) / len(r)) ** (1 / (1 - g))
    return m ** 12 - 1


# ---- run --------------------------------------------------------------------
def main():
    print(f"Setup: heads +KRW {GAIN * 100:,.0f}M, stake KRW 100M, wealth = "
          f"stake x {WEALTH:g}, 50/50, CRRA utility")

    print("\nTable 1. Indifference gamma (taking the gamble = not playing)")
    ivals, b = coin_intervals()
    for (name, L), g in zip(COIN[1:], b):
        print(f"tails {name}: γ* = {g:.4f} (rounded {g:.2f}, "
              f"truncated {math.floor(g * 100) / 100:.2f})")

    print("\nTable 2. Gamma interval by choice: our solution vs screen")
    for name, _ in COIN:
        lo, hi = ivals[name]
        mine = (f"γ > {lo:.2f}" if hi == math.inf else f"γ ≤ {hi:.2f}" if lo == 0 else f"γ {lo:.2f} ~ {hi:.2f}")
        print(f"{name:>5} | ours: {mine:<16} | screen: {SITE_BOUNDS[name]}")

    print("\nTable 3. Representative gamma per choice (middle ones: geometric "
          "mean of the bounds) and the ch. 12 grid")
    reps = {}
    for name, _ in COIN:
        lo, hi = ivals[name]
        if hi == math.inf:
            rep, how = 8, "value on screen (no upper bound)"
        elif lo == 0:
            rep, how = 0.66, "value on screen (no lower bound)"
        else:
            rep, how = math.sqrt(lo * hi), "sqrt(low x high)"
        reps[name] = rep
        near = min(GRID, key=lambda x: abs(x - rep))
        print(f"{name:>5} | gamma {rep:.3f} ({how}) | nearest grid point "
              f"{near} | gap {rep - near:+.3f}")

    print("\nTable 4. CE of the five gambles (KRW million) at each "
          "representative gamma: + up to own choice, - after")
    print("choice \\ gamble | " + " | ".join(n for n, _ in COIN[1:]))
    for name, _ in COIN:
        g = reps[name]
        cells = [f"{ce_gamble(g, L) / 100:+,.2f}" for _, L in COIN[1:]]
        print(f"{name:>5} (γ {g:.2f}) | " + " | ".join(cells))

    print("\nTable 5. Dip -> range: our rule vs screen")
    print("Max drop used (deeper one): " + ", ".join(
        f"model {m} {deeper(m)}%" for m in range(1, 6)))
    for v in VALLEYS:
        lo, top = valley_range(v)
        site = SITE_RANGE[v]
        verdict = ("no capture (not verified)" if site is None else
                   ("same" if site == label(lo, top) else "differs"))
        print(f"Dip {v}% (100M -> {(100 + v):,.0f}M) | ours: "
              f"{label(lo, top)} | screen: {site or '-'} | {verdict}")
        print(f"    {reason(v)}")

    print("\nTable 6. Where the range changes as the dip deepens by 1pp")
    prev = None
    for v in range(-5, -61, -1):
        cur = valley_range(v)
        if cur != prev:
            print(f"from dip {v}%: {label(*cur)}")
            prev = cur

    print("\nTable 7. Reference line: top two certainty equivalents on the "
          "synthetic won returns of ch. 13 (our run)")
    X = make_krw()
    R = {m: run(X, WEIGHTS[m]) for m in range(1, 6)}
    for g in (0.5, 0.66, 1.05, 2.35, 4.57, 8, 10):
        ces = sorted(((ce(R[m], g), m) for m in range(1, 6)), reverse=True)
        (c1, m1), (c2, m2) = ces[0], ces[1]
        site = SITE_REF.get(g)
        stxt = (f" | screen: 1st model {site[0]}, 2nd model {site[1]}"
                if site else "")
        print(f"γ {g:<5} | 1st model {m1} ({100 * c1:.2f}%) 2nd model {m2} "
              f"({100 * c2:.2f}%) gap {100 * (c1 - c2):.2f}pp{stxt}")

    print("\nTable 8. Stock-sleeve-only loss estimated from the Q5 chart lows "
          "vs the screen's crisis-window results (number table)")
    for k, (us, kr) in CRISIS_LOW.items():
        est = [WEIGHTS[m][0] * us + WEIGHTS[m][1] * kr for m in range(1, 6)]
        print(f"{k} | estimate: " + " ".join(
            f"M{m} {e:.1f}%" for m, e in zip(range(1, 6), est)))
        print(f"{'':>12} | screen: " + " ".join(
            f"M{m} {s}%" for m, s in zip(range(1, 6), SITE_CRISIS[k])))

    print("\nTable 9. Conflicts between Q6 (-20% in a year) and the dip "
          "answer (our hypothesis, not a site rule)")
    acts = ["Sell all", "Sell some", "Hold", "Buy more"]
    print("Dip \\ Q6 | " + " | ".join(acts))
    for v in VALLEYS:
        cells = []
        for a in acts:
            sells = a in ("Sell all", "Sell some")
            if v <= -20 and a == "Sell all":
                cells.append("conflict")
            elif v <= -35 and sells:
                cells.append("conflict")
            else:
                cells.append("-")
        print(f"{v}% | " + " | ".join(cells))


if __name__ == "__main__":
    main()
