"""Chapter 5 figures: five charts from ch05_try.py and synthetic data."""

import os
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ch05_try as m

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
KEYS = ["pre", "A", "B", "C", "D"]
NAMES = [
    "Pre-tax",
    "A US-listed",
    "B Korea-listed",
    "C ISA",
    "D Pension",
]
COLS = [GRAY, OCHRE, BLUE, GREEN, RED]


def save(fig, n):
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, f"ch05_{n}.png"))
    plt.close(fig)


# Figure 5-1: after-tax multiples by container, KRW 500,000 and 1 million
fig, axes = plt.subplots(1, 2, figsize=(6.4, 3.9), sharey=True)
for ax, C in zip(axes, (500_000, 1_000_000)):
    res = m.all_windows(C)
    bp = ax.boxplot(
        [res[k] for k in KEYS],
        widths=0.6,
        patch_artist=True,
        showfliers=False,
    )
    for patch, c in zip(bp["boxes"], COLS):
        patch.set_facecolor(c)
        patch.set_alpha(0.75)
    for med_line in bp["medians"]:
        med_line.set_color("black")
    ax.set_xticks(range(1, 6), ["Pre-tax", "A", "B", "C", "D"])
    ax.set_title(f"KRW {C:,} a month", fontsize=12)
    ax.set_xlabel("Container")
axes[0].set_ylabel("20-year after-tax multiple")
fig.suptitle(
    "Same index, different container: 301 start months",
    fontweight="bold",
    fontsize=13,
)
save(fig, 1)

# Figure 5-2: difference from B (fee 0.10%), containers and fees together
base = m.all_windows(500_000)
b = m.med(base["B"])
items = [
    ("D Pension", m.med(base["D"]) - b, RED),
    ("C ISA", m.med(base["C"]) - b, GREEN),
    ("A US-listed", m.med(base["A"]) - b, OCHRE),
]
for fee in (0.0005, 0.003, 0.005):
    items.append(
        (
            f"B fee {fee:.2%}",
            m.med(m.all_windows(500_000, fee=fee)["B"]) - b,
            BLUE,
        )
    )
items.append(
    (
        "B sell all at once",
        m.med(m.all_windows(500_000, one_shot=True)["B"]) - b,
        GRAY,
    )
)
fig, ax = plt.subplots(figsize=(6.4, 3.8))
ys = np.arange(len(items))[::-1]
ax.barh(
    ys, [v for _, v, _ in items], color=[c for _, _, c in items]
)
for y, (_, v, _) in zip(ys, items):
    ax.text(
        v + (0.008 if v >= 0 else -0.008),
        y,
        f"{v:+.2f}",
        va="center",
        ha="left" if v >= 0 else "right",
        fontsize=9,
    )
ax.set_yticks(ys, [n for n, _, _ in items])
ax.axvline(0, color="black", lw=0.8)
ax.set_xlim(-0.3, 0.4)
ax.set_xlabel("Median after-tax multiple minus B (fee 0.10%)")
ax.set_title("The account matters more than the fee")
save(fig, 2)

# Figure 5-3: first window, after-tax value and end tax (KRW million)
pr, cal = m.make_returns()
dv = [m.DIV_YIELD / 12] * m.N_MONTHS
o, tax, refunds, acc = m.run_window(
    pr[: m.WIN], dv[: m.WIN], cal[: m.WIN], 500_000
)
a, ta = m.run_window_A(pr[: m.WIN], dv[: m.WIN], 500_000)
after = [o["pre"], a, o["B"], o["C"], o["D"]]
taxes = [0, ta, tax["B"], tax["C"], tax["D"]]
fig, ax = plt.subplots(figsize=(6.4, 3.8))
x = np.arange(5)
ax.bar(
    x,
    np.array(after) / 1e6,
    color=COLS,
    alpha=0.85,
    label="After-tax value",
)
ax.bar(
    x,
    np.array(taxes) / 1e6,
    bottom=np.array(after) / 1e6,
    color="white",
    edgecolor=RED,
    hatch="///",
    label="Tax paid at the end",
)
ax.axhline(o["pre"] / 1e6, color=GRAY, ls="--", lw=1)
ax.axhline(500_000 * m.WIN / 1e6, color="black", lw=0.8)
ax.text(
    4.45,
    500_000 * m.WIN / 1e6 + 2,
    "Paid in: KRW 120 million",
    ha="right",
    fontsize=9,
    bbox={"fc": "white", "ec": "none", "pad": 1.5},
)
ax.set_xticks(x, NAMES, fontsize=9.5)
ax.set_ylim(100, 225)
ax.set_ylabel("KRW million")
ax.set_title("First window (starts 1981-05): value and end tax")
ax.legend(frameon=False, fontsize=9, loc="upper left")
save(fig, 3)

# Figure 5-4: with larger contributions the pension cap fills first
Cs = [300_000, 500_000, 750_000, 1_000_000, 1_250_000, 1_500_000]
dd, cc, aa = [], [], []
for C in Cs:
    r = m.all_windows(C)
    bb = m.med(r["B"])
    dd.append(m.med(r["D"]) - bb)
    cc.append(m.med(r["C"]) - bb)
    aa.append(m.med(r["A"]) - bb)
fig, ax = plt.subplots(figsize=(6.4, 3.6))
xs = [c / 10_000 for c in Cs]
ax.plot(xs, dd, "o-", color=RED, label="D Pension - B")
ax.plot(xs, cc, "s-", color=GREEN, label="C ISA - B")
ax.plot(xs, aa, "^-", color=OCHRE, label="A US-listed - B")
ax.axvline(75, color=GRAY, ls=":", lw=1)
ax.text(
    76, 0.2, "KRW 9 million\na year cap", fontsize=9, color=GRAY
)
ax.axhline(0, color="black", lw=0.8)
ax.set_xlabel("Monthly contribution (KRW 10,000)")
ax.set_ylabel("Difference in median multiple")
ax.set_title("Container gap by contribution size (vs B)")
ax.legend(frameon=False, fontsize=9, loc="center left")
save(fig, 4)

# Figure 5-5: synthetic premium series
pm = np.array(m.make_premium()) * 100
fig, ax = plt.subplots(figsize=(6.4, 3.3))
ax.plot(range(len(pm)), pm, color=BLUE, lw=0.7)
ax.axhline(0, color="black", lw=0.8)
ma = np.abs(pm).mean()
ax.axhline(
    ma,
    color=RED,
    ls="--",
    lw=1,
    label=f"Mean absolute value {ma:.2f}%",
)
ax.axhline(-ma, color=RED, ls="--", lw=1)
ax.set_xlabel("Months (synthetic)")
ax.set_ylabel("Premium to NAV (%)")
ax.set_title("Market price versus NAV, synthetic series")
ax.legend(frameon=False, fontsize=9, loc="upper right")
save(fig, 5)
print("5 figures saved")
