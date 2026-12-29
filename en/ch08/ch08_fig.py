"""Chapter 8 figures: the same synthetic data, drawn with ch08_try.py."""

import os
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

import numpy as np  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ch08_try as c  # noqa: E402
import ch08_sens as cs  # noqa: E402

plt.rcParams.update(
    {
        "font.family": ["Segoe UI", "DejaVu Sans"],
        "font.size": 11,
        "axes.titlesize": 13,
        "axes.titleweight": "bold",
        "axes.unicode_minus": False,
        "savefig.dpi": 300,
    }
)
BLUE, GRAY, RED, GREEN, OCHRE = (
    "#1f4e9c",
    "#6b7280",
    "#c0392b",
    "#2e8b57",
    "#b8860b",
)
OUT = os.path.join(HERE, "..", "figs")
COL = {3: GREEN, 10: BLUE, 30: RED}


def save(fig, name):
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, name), dpi=300)
    plt.close(fig)


# Figure 8-2: one-month yield change and return (formula solid, duration dashed)
fig, ax = plt.subplots(figsize=(6.4, 4.0))
dys = np.linspace(-0.025, 0.025, 51)
for M in (3, 10, 30):
    ex = [c.par([0.03, 0.03 + d], M, fee=0)[1] * 100 for d in dys]
    D = c.mod_duration(0.03, M)
    ap = [(-D * d + 0.03 / 12) * 100 for d in dys]
    ax.plot(
        dys * 100, ex, color=COL[M], lw=1.8, label=f"{M}y formula"
    )
    ax.plot(
        dys * 100,
        ap,
        color=COL[M],
        lw=1.0,
        ls="--",
        label=f"{M}y duration approx.",
    )
ax.axhline(0, color="black", lw=0.6)
ax.axvline(0, color="black", lw=0.6)
ax.set_title("Par-bond return as yields move in one month")
ax.set_xlabel("Yield change in a month (%p, start 3%)")
ax.set_ylabel("One-month return (%)")
ax.legend(frameon=False, fontsize=8.5, ncol=2)
save(fig, "ch08_2.png")

# Figure 8-3: cumulative path for 0.7% to 4.5%
y = [0.007] * 12 + c.linear(0.007, 0.045, 24)[1:] + [0.045] * 60
fig, ax = plt.subplots(figsize=(6.4, 4.0))
for M in (3, 10, 30):
    v = np.cumprod([1] + [1 + r for r in c.par(y, M)[1:]])
    ax.plot(
        np.arange(len(v)), v, color=COL[M], lw=1.6, label=f"{M}y"
    )
v = np.cumprod([1] + [1 + r for r in c.cash(y)[1:]])
ax.plot(np.arange(len(v)), v, color=GRAY, lw=1.6, label="Cash")
ax.axhline(1, color="black", lw=0.6)
ax2 = ax.twinx()
ax2.plot(
    np.arange(len(y)),
    np.array(y) * 100,
    color=OCHRE,
    lw=1.0,
    ls=":",
    label="Yield",
)
ax2.set_ylabel("Yield (%, dotted)", color=OCHRE)
ax.set_title("Cumulative paths after yields rise 0.7% to 4.5%")
ax.set_xlabel("Months elapsed")
ax.set_ylabel("Value (start = 1)")
ax.legend(frameon=False, fontsize=9.5, loc="lower left")
save(fig, "ch08_3.png")

# Figure 8-5: 12 months after the first cut, 10y-3y and curve shape
fig, ax = plt.subplots(figsize=(6.4, 3.9))
shifts = np.linspace(-0.015, 0.01, 51)
for (y3, y10), col in (
    ((0.050, 0.043), RED),
    ((0.045, 0.045), BLUE),
    ((0.040, 0.050), GREEN),
):
    d = [
        (cs.r12(y10, s, 10) - cs.r12(y3, s, 3)) * 100
        for s in shifts
    ]
    ax.plot(
        shifts * 100,
        d,
        color=col,
        lw=1.6,
        label=f"3y {y3:.1%}, 10y {y10:.1%}",
    )
ax.axhline(0, color="black", lw=0.6)
ax.axvline(0, color="black", lw=0.6)
ax.set_title("Yield move over 12 months and 10y excess return")
ax.set_xlabel("Parallel shift over 12 months (%p)")
ax.set_ylabel("10y - 3y, 12-month return (%p)")
ax.legend(frameon=False, fontsize=9.5)
save(fig, "ch08_5.png")

# Figure 8-1: 36-month rolling stock-bond correlation (synthetic)
eq, bd, hi, _ = c.make_stock_bond()
s = c.stock_bond(eq, bd, hi)
fig, ax = plt.subplots(figsize=(6.4, 3.8))
x = (np.arange(len(s["roll"])) + 36) / 12
ax.plot(x, s["roll"], color=BLUE, lw=1.3)
ax.axvspan(
    15, 35, color=OCHRE, alpha=0.15, label="High-inflation period"
)
ax.axhline(0, color="black", lw=0.6)
ax.set_title("36-month rolling correlation, stocks and 10y bond")
ax.set_xlabel("Years elapsed")
ax.set_ylabel("Correlation")
ax.legend(frameon=False, fontsize=9.5, loc="lower left")
save(fig, "ch08_1.png")

# Figure 8-4: months picked by the event rule
import datetime as dt  # noqa: E402

plan_dates, plan = (
    [],
    [1.0] * 12
    + c.linear(1.0, 2.5, 12)[1:]
    + [2.5] * 6
    + c.linear(2.5, 1.5, 6)[1:]
    + [1.5] * 12
    + c.linear(1.5, 0.25, 3)[1:]
    + [0.25] * 18
    + c.linear(0.25, 5.25, 16)[1:]
    + [5.25] * 14
    + c.linear(5.25, 4.25, 8)[1:]
    + [4.25] * 8,
)
for k in range(len(plan)):
    yy, mm = c.add_months(2017, 1, k)
    plan_dates.append(c.month_end(yy, mm))
ev = c.cycles(plan, plan_dates)
fig, ax = plt.subplots(figsize=(6.4, 3.8))
xs = [d.year + (d.month - 0.5) / 12 for d in plan_dates]
ax.step(xs, plan, where="mid", color=GRAY, lw=1.5)
for kind, col, mk in (("cut", BLUE, "v"), ("hike", RED, "^")):
    for d in ev[kind]:
        i = plan_dates.index(d)
        ax.plot(
            xs[i], plan[i], marker=mk, color=col, ms=10, ls="none"
        )
ax.plot(
    [], [], marker="v", color=BLUE, ls="none", label="Cut event"
)
ax.plot(
    [], [], marker="^", color=RED, ls="none", label="Hike event"
)
ax.set_title(
    "First cuts and hikes picked by the rule (hand-made path)"
)
ax.set_xlabel("Year")
ax.set_ylabel("Policy rate (%)")
ax.legend(frameon=False, fontsize=9.5, loc="upper left")
save(fig, "ch08_4.png")
print("ok")
