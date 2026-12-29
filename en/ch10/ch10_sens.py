"""Chapter 10 sensitivity: conviction weight, evidence step, look-back,
benchmark and a satellite with a real edge.

Calls the functions of ch10_try.py; averages 20 histories
(seeds 10 to 29).
"""

import os
import statistics
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ch10_try as c  # noqa: E402

HS = {sd: c.make_history(sd) for sd in c.SEEDS}


def core_m(H):
    return [
        0.7 * a + 0.3 * b
        for a, b in zip(
            H["core_eq"][c.WARM :], H["core_bd"][c.WARM :]
        )
    ]


def avg(rule, hist=HS, **kw):
    rows, base = [], []
    for sd, H in hist.items():
        r, satw, _ = c.simulate(H, rule, **kw)
        s = c.stats(r, core_m(H))
        s["satw"] = statistics.mean(satw)
        rows.append(s)
        base.append(c.stats(c.simulate(H, "core")[0], core_m(H)))
    m = lambda k: statistics.mean(x[k] for x in rows)
    win = sum(x["ce8"] > b["ce8"] for x, b in zip(rows, base))
    return f"{m('cagr'):.1%} | {m('mdd'):.1%} | {m('ce8'):.1%} | {m('satw'):.1%} | {m('te'):.1%} | {win}/20"


print(
    "Columns: return | max drawdown | CE(γ=8) | mean satellite\n| tracking error | histories with CE8 above core"
)
print("Core only | " + avg("core"))
print()
print("[1] Size of the conviction bet")
for w in (0.30, 0.20, 0.10, 0.05):
    print(f"conviction {w:.2f} | " + avg("conviction", conv_w=w))
print()
print("[2] Evidence step")
for e in (0.05, 0.10, 0.20):
    print(f"evidence {e:.2f} | " + avg("evidence", ev_step=e))
print()
print("[3] Conviction look-back (months)")
for lk in (120, 60, 36):
    print(f"conviction {lk} mo | " + avg("conviction", look=lk))
print()
print(
    "[4] Benchmark: 70/30 monthly (original) vs yearly (as simulate)"
)
for name, rule in (
    ("Core only", "core"),
    ("Evidence", "evidence"),
    ("Conviction", "conviction"),
):
    te_m, te_a = [], []
    for H in HS.values():
        r = c.simulate(H, rule)[0]
        te_m.append(c.stats(r, core_m(H))["te"])
        te_a.append(c.stats(r, c.core_annual(H))["te"])
    print(
        f"{name} | TE vs monthly {statistics.mean(te_m):.2%} | TE vs yearly {statistics.mean(te_a):.2%}"
    )
print()
print("[5] Adding a real edge (+a a month) to the theme satellite")
for a in (0.0, 0.002, 0.004, 0.008):
    H2 = {}
    for sd, H in HS.items():
        G = dict(H)
        G["theme"] = [x + a for x in H["theme"]]
        H2[sd] = G
    print(
        f"a={a:.3f} | evidence | "
        + avg("evidence", hist=H2)
        + "\n        || conviction | "
        + avg("conviction", hist=H2)
    )
