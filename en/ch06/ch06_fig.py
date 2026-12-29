"""Chapter 6 figures: five charts from ch06_try.py and synthetic data."""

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
import ch06_try as m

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


def save(fig, n):
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, f"ch06_{n}.png"))
    plt.close(fig)


eq, bd, fx = m.make_data()
carry = m.carry_path()
s = m.build(eq, bd, fx, carry)
yrs = np.array([1998 + t / 12 for t in range(m.N)])

# Figure 6-1: cumulative value, stocks and bonds
fig, axes = plt.subplots(1, 2, figsize=(6.4, 3.6), sharey=False)
for ax, a, nm in zip(
    axes, ("eq", "bd"), ("US stocks", "US 10-year Treasury")
):
    for v, col, lab in (
        ("uh", OCHRE, "Unhedged"),
        ("h", BLUE, "Hedged"),
    ):
        ax.plot(
            yrs,
            np.cumprod([1 + x for x in s[f"{a}_{v}"]]),
            color=col,
            lw=1.4,
            label=lab,
        )
    ax.set_yscale("log")
    ax.yaxis.set_major_formatter(PLAIN)
    ax.yaxis.set_minor_formatter(NullFormatter())
    ax.set_title(nm, fontsize=12)
    ax.set_xlabel("Year (synthetic)")
    ax.legend(frameon=False, fontsize=9)
axes[0].set_ylabel("KRW value (start = 1, log)")
axes[1].set_yticks([1, 1.5, 2, 2.5, 3])
fig.suptitle(
    "Unhedged and hedged for a won investor",
    fontweight="bold",
    fontsize=13,
)
save(fig, 1)

# Figure 6-2: stock returns and FX change
fig, ax = plt.subplots(figsize=(6.4, 3.8))
eqa, fxa = np.array(eq) * 100, np.array(fx) * 100
crash = eqa <= -5
ax.scatter(
    eqa[~crash],
    fxa[~crash],
    s=9,
    color=GRAY,
    alpha=0.6,
    label="Ordinary month",
)
ax.scatter(
    eqa[crash],
    fxa[crash],
    s=16,
    color=RED,
    label="Stocks down more than 5%",
)
k, b = np.polyfit(eqa, fxa, 1)
xx = np.linspace(eqa.min(), eqa.max(), 10)
ax.plot(xx, k * xx + b, color=BLUE, lw=1.4, label=f"Slope {k:.2f}")
ax.axhline(0, color="black", lw=0.6)
ax.axvline(0, color="black", lw=0.6)
ax.set_xlabel("Monthly stock return, USD (%)")
ax.set_ylabel("KRW/USD change (%, + = weaker won)")
ax.set_title("The won weakens in months when stocks fall")
ax.legend(frameon=False, fontsize=9)
save(fig, 2)

# Figure 6-3: carry (bonus and cost of the hedge)
fig, ax = plt.subplots(figsize=(6.4, 3.2))
c = np.array(carry) * 100
ax.fill_between(
    yrs,
    c,
    0,
    where=c >= 0,
    color=GREEN,
    alpha=0.5,
    step="post",
    label="Bonus (hedge receives)",
)
ax.fill_between(
    yrs,
    c,
    0,
    where=c < 0,
    color=RED,
    alpha=0.5,
    step="post",
    label="Cost (hedge pays)",
)
ax.step(yrs, c, where="post", color="black", lw=1)
ax.axhline(0, color="black", lw=0.6)
ax.set_xlabel("Year (synthetic segments)")
ax.set_ylabel("Korea - US short rate (%p)")
ax.set_title("The rate gap sets the value of the hedge")
ax.legend(frameon=False, fontsize=9)
save(fig, 3)

# Figure 6-4: hedged minus unhedged over 60-month windows
fig, ax = plt.subplots(figsize=(6.4, 3.4))
for a, col, nm in (("eq", BLUE, "Stocks"), ("bd", OCHRE, "Bonds")):
    d = np.array(m.roll_diff(s[f"{a}_h"], s[f"{a}_uh"])) * 100
    ax.plot(yrs[59:], d, color=col, lw=1.3, label=nm)
ax.axhline(0, color="black", lw=0.8)
ax.set_xlabel("Year the window ends (synthetic)")
ax.set_ylabel("Hedged - unhedged, annual (%p)")
ax.set_title("Over 5-year windows the winner keeps changing")
ax.legend(frameon=False, fontsize=9)
save(fig, 4)

# Figure 6-5: volatility by hedge ratio
hrs = np.linspace(0, 1, 11)
ev, bv = [], []
for hr in hrs:
    ss = m.build(eq, bd, fx, carry, hedge_ratio=hr)
    ev.append(m.stats(ss["eq_h"])["vol"] * 100)
    bv.append(m.stats(ss["bd_h"])["vol"] * 100)
fig, ax = plt.subplots(figsize=(6.4, 3.4))
ax.plot(hrs, ev, "o-", color=BLUE, label="Stocks")
ax.plot(hrs, bv, "s-", color=OCHRE, label="Bonds")
ax.set_xlabel("Hedge ratio (0 = unhedged, 1 = fully hedged)")
ax.set_ylabel("Annual volatility (%)")
ax.set_title("Hedge ratio and volatility: stocks and bonds differ")
ax.legend(frameon=False, fontsize=9)
save(fig, 5)
print("5 figures saved")
