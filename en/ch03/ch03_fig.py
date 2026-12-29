"""Chapter 3 figures: same synthetic data, via ch03_try."""

import math
import os
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ch03_try as m

plt.rcParams.update(
    {
        "font.family": "DejaVu Sans",
        "font.size": 11,
        "axes.titlesize": 13.5,
        "axes.titleweight": "bold",
        "axes.unicode_minus": False,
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


def save(fig, name):
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, name), dpi=300)
    plt.close(fig)


r, yvol = m.make_days()
P1, PL = np.array(m.one_x(r)), np.array(m.lever(r))
D = m.D

# Figure 3-1: 40-year path and yearly volatility
fig, ax = plt.subplots(figsize=(6.4, 3.7))
x = np.arange(len(P1)) / D
for y, v in enumerate(yvol):
    if v >= 0.26:
        ax.axvspan(
            y,
            y + 1,
            color=RED if v == 0.40 else OCHRE,
            alpha=0.15,
            lw=0,
        )
ax.plot(x, P1, color=BLUE, lw=1.3, label="index 1x")
ax.plot(x, PL, color=RED, lw=1.3, label="daily 3x")
ax.set_yscale("log")
ax.set_title("40-year value, log scale (synthetic)")
ax.set_xlabel("Year (red: 40% volatility, ochre: 26%)")
ax.set_ylabel("Value of 1")
ax.legend(fontsize=8.5, loc="upper left")
save(fig, "ch03_1.png")

# Figure 3-2: 10-year holding, index vs 3x
H = 10 * D
c1, cL = [], []
for s in range(0, len(P1) - 1 - H, 21):
    c1.append((P1[s + H] / P1[s]) ** 0.1 - 1)
    cL.append((PL[s + H] / PL[s]) ** 0.1 - 1)
c1, cL = np.array(c1) * 100, np.array(cL) * 100
fig, ax = plt.subplots(figsize=(6.4, 4.0))
ax.scatter(
    c1,
    cL,
    s=10,
    color=RED,
    alpha=0.6,
    label="10-year windows (360)",
)
xx = np.linspace(c1.min() - 1, c1.max() + 1, 10)
ax.plot(
    xx,
    3 * xx,
    color=GRAY,
    ls="--",
    lw=1.2,
    label="3 times the index",
)
ax.plot(xx, xx, color=BLUE, lw=1.4, label="index 1x")
ax.axhline(0, color="black", lw=0.5)
ax.set_title("10-year holding: index vs 3x (synthetic)")
ax.set_xlabel("Index 1x annual return (%)")
ax.set_ylabel("3x fund annual return (%)")
ax.legend(fontsize=8.5, loc="upper left")
save(fig, "ch03_2.png")

# Figure 3-3: volatility and drag by year
d, rows = m.drag(r)
vol = np.array([row[3] for row in rows]) * 100
real = np.array([row[1] for row in rows]) * 100
vv = np.linspace(5, 45, 100) / 100
theory = (
    -3 * 2 / 2 * vv**2
    - 2 * (m.RF + m.SPREAD)
    - (m.FEE_L - 3 * m.FEE_1)
) * 100
fig, ax = plt.subplots(figsize=(6.4, 3.7))
ax.plot(
    vv * 100,
    theory,
    color=GRAY,
    lw=1.4,
    ls="--",
    label="theory: −3σ² − 2(rate+spread) − fee gap",
)
ax.scatter(
    vol,
    real,
    color=RED,
    s=22,
    zorder=3,
    label="actual, each year (40)",
)
ax.set_title("Volatility and the gap to 3x (synthetic)")
ax.set_xlabel("Realized volatility in the year (%)")
ax.set_ylabel("Gap (log, points)")
ax.legend(fontsize=8.5, loc="lower left")
save(fig, "ch03_3.png")

# Figure 3-4: 3x over 3 times index (index above 2%/yr)
fig, ax = plt.subplots(figsize=(6.4, 3.5))
data = []
for y in (1, 5, 10):
    Hh = y * D
    rr = []
    for s in range(0, len(P1) - 1 - Hh, 21):
        a = (P1[s + Hh] / P1[s]) ** (1 / y) - 1
        b = (PL[s + Hh] / PL[s]) ** (1 / y) - 1
        if a > 0.02:
            rr.append(b / (3 * a))
    data.append(rr)
bp = ax.boxplot(
    data,
    whis=(10, 90),
    showfliers=False,
    patch_artist=True,
    widths=0.5,
)
for b_, c in zip(bp["boxes"], (GRAY, OCHRE, RED)):
    b_.set_facecolor(c)
    b_.set_alpha(0.5)
for med in bp["medians"]:
    med.set_color("black")
ax.axhline(
    1.0,
    color=BLUE,
    ls="--",
    lw=1.2,
    label="equal to 3 times the index (1.0)",
)
ax.set_xticks([1, 2, 3])
ax.set_xticklabels(
    [
        f"1 yr ({len(data[0])})",
        f"5 yr ({len(data[1])})",
        f"10 yr ({len(data[2])})",
    ]
)
ax.set_title("3x return ÷ (3 × index return) (synthetic)")
ax.set_xlabel("Holding period (index above 2%/yr; whiskers 10–90%)")
ax.set_ylabel("Ratio")
ax.legend(fontsize=8.5, loc="lower left")
save(fig, "ch03_4.png")

# Figure 3-5: short rate and 40-year return
rfs = np.arange(0.0, 0.0801, 0.01)
fig, ax = plt.subplots(figsize=(6.4, 3.5))
for L, col in ((2.0, OCHRE), (3.0, RED)):
    ys = [
        (m.lever(r, L=L, rf=float(rf))[-1] ** (1 / m.YEARS) - 1)
        * 100
        for rf in rfs
    ]
    ax.plot(
        rfs * 100,
        ys,
        color=col,
        marker="o",
        ms=4,
        label=f"daily {L:g}x",
    )
ax.axhline(
    (P1[-1] ** (1 / m.YEARS) - 1) * 100,
    color=BLUE,
    lw=1.4,
    label="index 1x",
)
ax.axhline(0, color="black", lw=0.5)
ax.set_title("Short rate and 40-year return (synthetic)")
ax.set_xlabel("Short rate (% a year)")
ax.set_ylabel("40-year annual return (%)")
ax.legend(fontsize=8.5, loc="lower left")
save(fig, "ch03_5.png")
print("ok", d)
