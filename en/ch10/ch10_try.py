"""Chapter 10, try it yourself: two rules for adding satellites to a
70/30 stock-bond core.

Standard library only. Builds synthetic monthly returns for the core
and four satellites and rewrites the two rules of the original
simulate (conviction sizing, evidence sizing) and its stats.
Averages 20 histories, random seeds 10 to 29.
Usage: python ch10_try.py [conviction weight] [evidence step]
       (default 0.30 0.05)
"""

import math
import random
import statistics
import sys

CONV_W = (
    float(sys.argv[1]) if len(sys.argv) > 1 else 0.30
)  # conviction: weight of the winner
EV_STEP = (
    float(sys.argv[2]) if len(sys.argv) > 2 else 0.05
)  # evidence: cap per satellite
COST = 0.001  # cost per unit of weight traded
SATS = ["covered_call", "lever3x", "theme", "momentum"]
GAMMAS = [2, 3, 5, 8]
WARM, EVAL = 120, 438  # 10 yr history, 438 months tested
SEEDS = range(10, 30)


# ---- 1. synthetic core and satellites ------------------------------------------------
def make_history(seed, T=WARM + EVAL):
    rng = random.Random(seed)
    ph1, ph2 = rng.uniform(0, 2 * math.pi), rng.uniform(
        0, 2 * math.pi
    )
    H = {k: [] for k in ["core_eq", "core_bd"] + SATS}
    for t in range(T):
        eq = rng.gauss(0.0075, 0.042)
        if rng.random() < 0.012:  # rare crash month
            eq += rng.gauss(-0.10, 0.04)
        bd = 0.0040 + rng.gauss(0, 0.012) - 0.05 * (eq - 0.0075)
        cc = 0.0065 + (
            0.5 * eq if eq > 0 else 1.05 * eq
        )  # half the up, a bit more down
        lev = (
            3 * eq - 2 * 0.003 - 0.0008
        )  # 3x: interest on 2x and fee
        theme = (
            1.1 * eq
            + 0.006 * math.sin(2 * math.pi * t / 96 + ph1)
            + rng.gauss(0, 0.030)
            - 0.0010
        )
        mom = (
            eq
            + 0.005 * math.sin(2 * math.pi * t / 120 + ph2)
            + rng.gauss(0, 0.025)
            - 0.0008
        )
        if rng.random() < 0.006:  # rare momentum crash
            mom -= 0.15
        for k, v in zip(H, (eq, bd, cc, lev, theme, mom)):
            H[k].append(max(v, -0.95))
    return H


# ---- 2. set weights once a year, two rules ------------------------------
def tstat(x):
    s = statistics.stdev(x)
    return (
        statistics.mean(x) / s * math.sqrt(len(x)) if s > 0 else 0.0
    )


def decide(
    H, core_r, t, rule, conv_w=CONV_W, ev_step=EV_STEP, look=120
):
    """Satellite weights from data up to the month before t."""
    sw = {s: 0.0 for s in SATS}
    if rule == "conviction":
        best, bv = None, -math.inf
        for s in SATS:
            if t >= look:
                v = math.prod(
                    1 + x for x in H[s][t - look : t]
                ) / math.prod(1 + x for x in core_r[t - look : t])
                if v > bv:
                    best, bv = s, v
        if best:
            sw[best] = conv_w
    elif rule == "evidence":
        for s in SATS:
            if t >= 60:
                d = [H[s][k] - core_r[k] for k in range(t - 60, t)]
                tt = tstat(d)
                stage = (
                    0
                    if tt < 1
                    else (
                        1 / 3
                        if tt < 2
                        else (2 / 3 if tt < 3 else 1)
                    )
                )
                sw[s] = ev_step * stage
    return sw


def simulate(
    H,
    rule,
    conv_w=CONV_W,
    ev_step=EV_STEP,
    look=120,
    bench="monthly",
):
    T = len(H["core_eq"])
    core_m = [
        0.7 * a + 0.3 * b
        for a, b in zip(H["core_eq"], H["core_bd"])
    ]  # core_r: 70/30 monthly
    keys = ["core_eq", "core_bd"] + SATS
    w, rets, satw, picks = None, [], [], []
    for t in range(WARM, T):
        if (t - WARM) % 12 == 0:  # reset every January
            sw = (
                decide(H, core_m, t, rule, conv_w, ev_step, look)
                if rule != "core"
                else {s: 0.0 for s in SATS}
            )
            tot = sum(sw.values())
            tgt = [0.7 * (1 - tot), 0.3 * (1 - tot)] + [
                sw[s] for s in SATS
            ]
            cost = COST * (
                sum(abs(a - b) for a, b in zip(tgt, w))
                if w is not None
                else 0.0
            )
            w = tgt
            satw.append(tot)
            picks.append(tuple(sw[s] for s in SATS))
        else:
            cost = 0.0
        g = [H[k][t] for k in keys]
        rp = sum(a * b for a, b in zip(w, g))
        w = [
            a * (1 + b) / (1 + rp) for a, b in zip(w, g)
        ]  # weights drift
        rets.append((1 + rp) * (1 - cost) - 1)
    return rets, satw, picks


def core_annual(H):
    """Core reset to 70/30 once a year (as simulate does)."""
    return simulate(H, "core")[0]


# ---- 3. statistics ------------------------------------------------------------
def ce(r, g):
    """Monthly CE, (mean (1+r)^(1-γ))^(1/(1-γ)), annualized."""
    m = statistics.mean((1 + x) ** (1 - g) for x in r) ** (
        1 / (1 - g)
    )
    return m**12 - 1


def stats(r, core):
    w, peak, mdd = 1.0, 1.0, 0.0
    for x in r:
        w *= 1 + x
        peak = max(peak, w)
        mdd = min(mdd, w / peak - 1)
    d = [a - b for a, b in zip(r, core)]
    return {
        "cagr": w ** (12 / len(r)) - 1,
        "mdd": mdd,
        **{f"ce{g}": ce(r, g) for g in GAMMAS},
        "te": statistics.stdev(d) * math.sqrt(12),
    }


def main():
    print(
        f"Settings: conviction weight {CONV_W:.2f}, evidence step {EV_STEP:.2f},\ncost {COST:.1%}, {WARM} months history + {EVAL} tested, {len(SEEDS)} histories"
    )
    H0 = make_history(10)
    print(
        "Synthetic data (seed 10, test period), annual return:\n"
        + ", ".join(
            f"{k} {stats(H0[k][WARM:], H0[k][WARM:])['cagr']:.1%}"
            for k in ["core_eq", "core_bd"] + SATS
        )
    )
    print()
    rules = [
        ("core", "Core only"),
        ("conviction", "Conviction"),
        ("evidence", "Evidence"),
    ]
    acc = {k: [] for k, _ in rules}
    pick_count = {s: 0 for s in SATS}
    ev_by_sat = {s: [] for s in SATS}
    ev_max = 0.0
    print(
        "seed | core return, drawdown, CE8 | conviction return, drawdown, CE8\n     | evidence return, drawdown, CE8, mean satellite"
    )
    for sd in SEEDS:
        H = make_history(sd)
        core_m = [
            0.7 * a + 0.3 * b
            for a, b in zip(
                H["core_eq"][WARM:], H["core_bd"][WARM:]
            )
        ]
        line = [str(sd)]
        for k, _ in rules:
            r, satw, picks = simulate(H, k)
            s = stats(r, core_m)
            s["satw"] = statistics.mean(satw)
            acc[k].append(s)
            line.append(
                f"{s['cagr']:.1%} {s['mdd']:.1%} {s['ce8']:.1%}"
                + (f" {s['satw']:.1%}" if k == "evidence" else "")
            )
            if k == "conviction":
                for p in picks:
                    for s_, v in zip(SATS, p):
                        pick_count[s_] += v > 0
            if k == "evidence":
                ev_max = max(ev_max, max(satw))
                for p in picks:
                    for s_, v in zip(SATS, p):
                        ev_by_sat[s_].append(v)
        print(" | ".join(line))
    print()
    print(
        "rule | return | max drawdown | CE(γ=2) | CE(γ=5) | CE(γ=8)\n| mean satellite | tracking error vs core   (average of 20 histories)"
    )
    for k, name in rules:
        a = acc[k]
        m = lambda key: statistics.mean(x[key] for x in a)
        print(
            f"{name} | {m('cagr'):.1%} | {m('mdd'):.1%} | {m('ce2'):.1%} | {m('ce5'):.1%} | {m('ce8'):.1%} | {m('satw'):.1%} | {m('te'):.1%}"
        )
    print()
    for k, name in rules[1:]:
        hi_c = sum(
            x["cagr"] > c["cagr"]
            for x, c in zip(acc[k], acc["core"])
        )
        hi_ce = sum(
            x["ce8"] > c["ce8"] for x, c in zip(acc[k], acc["core"])
        )
        print(
            f"{name}: of 20 histories, return above core in {hi_c},\n  CE(γ=8) above core in {hi_ce}"
        )
    n_dec = len(SEEDS) * math.ceil(EVAL / 12)
    print(
        "Times conviction picked each winner ("
        + str(n_dec)
        + " decisions): "
        + ", ".join(f"{s} {pick_count[s]}" for s in SATS)
    )
    print(
        "Evidence sizing, mean weight by satellite: "
        + ", ".join(
            f"{s} {statistics.mean(ev_by_sat[s]):.2%}" for s in SATS
        )
        + f" \n  largest total in any year {ev_max:.1%}"
    )


if __name__ == "__main__":
    main()
