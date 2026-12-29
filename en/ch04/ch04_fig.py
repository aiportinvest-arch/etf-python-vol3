"""Chapter 4: five figures from the data and functions of ch04_try."""

import math
import os
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.ticker import FuncFormatter, NullFormatter

PLAIN = FuncFormatter(lambda v, _: f"{v:g}")

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ch04_try as m

plt.rcParams.update(
    {
        "font.family": "DejaVu Sans",
        "font.size": 11,
        "axes.titlesize": 13.5,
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


def save(fig, n):
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, f"ch04_{n}.png"))
    plt.close(fig)


mkt, ind, cs, rows, ext = m.run_all()

# Figure 4-1: excess by formation and holding period
fig, ax = plt.subplots(figsize=(6.4, 3.8))
labels = ["1 mo", "12 mo", "36 mo", "60 mo"]
x = np.arange(4)
for k, (F, col) in enumerate(((12, BLUE), (36, OCHRE))):
    vals = [s["mean"] * 100 for FF, H, s in rows if FF == F]
    meds = [s["median"] * 100 for FF, H, s in rows if FF == F]
    ax.bar(
        x + (k - 0.5) * 0.38,
        vals,
        0.38,
        color=col,
        label=f"past {F}-month winners (mean)",
    )
    ax.scatter(
        x + (k - 0.5) * 0.38,
        meds,
        color="black",
        marker="_",
        s=160,
        zorder=3,
        label="median" if k == 0 else None,
    )
ax.axhline(0, color=GRAY, lw=0.8)
ax.set_xticks(x, labels)
ax.set_xlabel("Holding period")
ax.set_ylabel("Excess over market (points per year)")
ax.set_title("Top 3 past winners, excess by holding period")
ax.legend(fontsize=9, frameon=False)
save(fig, 1)

# Figure 4-2: 12m formation, 60m holding events
ev = m.event_study(mkt, ind, cs, 12, 3, 60)
xs = np.array(ev) * 100
fig, ax = plt.subplots(figsize=(6.4, 3.6))
ax.hist(xs, bins=24, color=BLUE, alpha=0.85, edgecolor="white")
ax.axvline(
    xs.mean(),
    color=RED,
    lw=2,
    label=f"mean {xs.mean():+.1f} points",
)
ax.axvline(
    np.median(xs),
    color=OCHRE,
    lw=2,
    ls="--",
    label=f"median {np.median(xs):+.1f} points",
)
ax.axvline(0, color=GRAY, lw=0.8)
ax.set_xlabel("5-year cumulative excess (points, after costs)")
ax.set_ylabel("Events")
ax.set_title("Buy past-year winners in December, hold 5 years")
ax.legend(frameon=False, fontsize=9)
save(fig, 2)

# Figure 4-3: relative value after extreme runs
fig, ax = plt.subplots(figsize=(6.4, 3.8))
paths = []
mcs = [0.0]
for v in mkt:
    mcs.append(mcs[-1] + math.log1p(v))
for e in ext:
    t, i = e["t"], e["ind"]
    if t + 60 >= m.T:
        continue
    p = [
        math.exp(
            (cs[t + 1 + h][i] - cs[t + 1][i])
            - (mcs[t + 1 + h] - mcs[t + 1])
        )
        for h in range(61)
    ]
    paths.append(p)
    ax.plot(range(61), p, color=GRAY, lw=0.5, alpha=0.35)
P = np.array(paths)
ax.plot(
    range(61),
    np.median(P, axis=0),
    color=RED,
    lw=2.2,
    label="median path",
)
ax.plot(
    range(61),
    np.percentile(P, 75, axis=0),
    color=BLUE,
    lw=1.4,
    ls="--",
    label="upper 25%",
)
ax.plot(
    range(61),
    np.percentile(P, 25, axis=0),
    color=BLUE,
    lw=1.4,
    ls=":",
    label="lower 25%",
)
ax.axhline(1, color="black", lw=0.8)
ax.set_ylim(0.2, 2.2)
ax.set_xlabel("Months after the event")
ax.set_ylabel("Value relative to market (start = 1)")
ax.set_title(f"After a +60-point 3-year run ({len(paths)} events)")
ax.legend(frameon=False, fontsize=9, loc="upper left")
save(fig, 3)

# Figure 4-4: excess by reversion strength
rvs = [0.0, 0.0075, 0.0125, 0.0175, 0.025, 0.0325, 0.04]
a1, a60 = [], []
for rv in rvs:
    _, _, _, rr, _ = m.run_all(rv, 0.0045)
    d = {(F, H): s for F, H, s in rr}
    a1.append(d[(12, 1)]["mean"] * 100)
    a60.append(d[(12, 60)]["mean"] * 100)
fig, ax = plt.subplots(figsize=(6.4, 3.6))
ax.plot(
    rvs, a1, "o-", color=BLUE, label="12m formation, 1m holding"
)
ax.plot(
    rvs, a60, "s-", color=RED, label="12m formation, 60m holding"
)
ax.axhline(0, color=GRAY, lw=0.8)
ax.axvline(0.025, color=OCHRE, lw=1, ls="--")
ax.text(
    0.0255, max(a1) * 0.9, "base setting", color=OCHRE, fontsize=9
)
ax.set_xlabel("Reversion strength (times relative level, monthly)")
ax.set_ylabel("Excess over market (points per year)")
ax.set_title("Stronger reversion hurts long holding first")
ax.legend(frameon=False, fontsize=9)
save(fig, 4)

# Figure 4-5: 100 years of monthly switching
ms = m.monthly_strategy(mkt, ind, cs, 12, 3)
cum = np.cumsum([math.log1p(r[1]) - math.log1p(r[3]) for r in ms])
yrs = [1926.5 + (11 + k) / 12 for k in range(len(cum))]
fig, ax = plt.subplots(figsize=(6.4, 3.4))
ax.plot(yrs, np.exp(cum), color=BLUE, lw=1.4)
ax.set_yscale("log")
ax.yaxis.set_major_formatter(PLAIN)
ax.yaxis.set_minor_formatter(NullFormatter())
ax.set_xlabel("Year (synthetic)")
ax.set_ylabel("Cumulative value relative to market (log)")
ax.set_title("Switching monthly to the top 3, vs market")
save(fig, 5)
print("5 figures saved")
