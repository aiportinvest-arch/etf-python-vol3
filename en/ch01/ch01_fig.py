"""Chapter 1 figures: same synthetic data, via ch01_try."""

import os
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ch01_try as m

plt.rcParams.update(
    {
        "font.family": "DejaVu Sans",
        "font.size": 11,
        "axes.titlesize": 13.5,
        "axes.titleweight": "bold",
        "axes.unicode_minus": False,
        "figure.dpi": 100,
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


r = m.make_returns()

# Figure 1-1: 20-year multiple by start month
rows = m.dca_fast(r, 20)
s = np.array([row[0] for row in rows])
mult = np.array([row[1] for row in rows])
fig, ax = plt.subplots(figsize=(6.4, 3.6))
ax.plot(s, mult, color=BLUE, lw=1.2, label="20-year multiple")
ax.axhline(1.0, color=RED, lw=1, ls="--", label="paid in (1.0)")
for k in range(5):
    ax.axvspan(k * 240, k * 240 + 1, color=OCHRE, alpha=0.9)
ax.scatter(
    [k * 240 for k in range(5)],
    mult[[k * 240 for k in range(5)]],
    color=OCHRE,
    zorder=3,
    s=22,
    label="starts of the 5 non-overlapping windows",
)
ax.set_yscale("log")
ax.set_yticks([1, 1.5, 2, 3, 4])
ax.set_yticklabels(["1", "1.5", "2", "3", "4"])
ax.set_title("20-year multiple by start month (synthetic)")
ax.set_xlabel("Start month number")
ax.set_ylabel("End value ÷ paid in (log)")
ax.legend(fontsize=8.5, loc="lower right")
save(fig, "ch01_1.png")

# Figure 1-2: the path (value ÷ paid in)
srt = sorted(rows, key=lambda row: row[1])
w, ws, lg, ls = m.inside_stats(r, 20)
fig, ax = plt.subplots(figsize=(6.4, 3.6))
for start, col, lab in (
    (srt[0][0], RED, f"Worst ending (start {srt[0][0]})"),
    (ws, OCHRE, f"Deepest path (start {ws})"),
    (
        srt[len(srt) // 2][0],
        BLUE,
        f"Median window (start {srt[len(srt) // 2][0]})",
    ),
):
    ax.plot(
        np.arange(1, 241),
        m.path(r, 20, start),
        color=col,
        lw=1.4,
        label=lab,
    )
ax.axhline(1.0, color=GRAY, lw=1, ls="--")
ax.set_title("The path of 20 years of saving (synthetic)")
ax.set_xlabel("Months of saving")
ax.set_ylabel("Value ÷ paid in so far")
ax.legend(fontsize=8.5, loc="upper left")
save(fig, "ch01_2.png")

# Figure 1-3: multiples by term
fig, ax = plt.subplots(figsize=(6.4, 3.4))
data = [[row[1] for row in m.dca_fast(r, y)] for y in (10, 20, 30)]
bp = ax.boxplot(
    data,
    whis=(5, 95),
    showfliers=False,
    patch_artist=True,
    widths=0.5,
)
for b, c in zip(bp["boxes"], (GRAY, BLUE, GREEN)):
    b.set_facecolor(c)
    b.set_alpha(0.55)
for med in bp["medians"]:
    med.set_color("black")
ax.axhline(1.0, color=RED, lw=1, ls="--")
ax.set_xticks([1, 2, 3])
ax.set_xticklabels(["10 yr (1,081)", "20 yr (961)", "30 yr (841)"])
ax.set_title("Final multiple by saving term (synthetic)")
ax.set_xlabel("Saving term (windows); whiskers 5%–95%")
ax.set_ylabel("End value ÷ paid in")
save(fig, "ch01_3.png")

# Figure 1-5: share below paid-in as the mean changes
mus = np.arange(0.003, 0.0101, 0.0005)
below, mins = [], []
for mu in mus:
    rr = m.make_returns(mu=float(mu))
    below.append(
        m.dist(m.dca_fast(rr, 20), 20, len(rr))["below"] * 100
    )
    mins.append(m.inside_stats(rr, 20)[0])
fig, ax = plt.subplots(figsize=(6.4, 3.5))
ax.plot(
    mus * 1200,
    below,
    color=BLUE,
    marker="o",
    ms=4,
    label="share ending below paid-in (left)",
)
ax.set_xlabel("Expected annual return (monthly mean × 12, %)")
ax.set_ylabel("Windows below paid-in (%)")
ax2 = ax.twinx()
ax2.plot(
    mus * 1200,
    mins,
    color=OCHRE,
    marker="s",
    ms=4,
    label="path low (right)",
)
ax2.set_ylabel("Path low (value ÷ paid in)")
ax.set_title("Expected return and failed savers (synthetic)")
h1, l1 = ax.get_legend_handles_labels()
h2, l2 = ax2.get_legend_handles_labels()
ax.legend(
    h1 + h2,
    l1 + l2,
    fontsize=8.5,
    loc="upper center",
    bbox_to_anchor=(0.5, -0.17),
    ncol=2,
    frameon=False,
)
save(fig, "ch01_5.png")

# Figure 1-4: overlapping and separate windows
fig, ax = plt.subplots(figsize=(6.4, 2.9))
for i, st in enumerate(range(0, 961, 60)):
    ax.plot([st, st + 240], [i, i], color=GRAY, lw=2.2, alpha=0.7)
for k in range(5):
    ax.plot(
        [k * 240 + 4, k * 240 + 236],
        [-2, -2],
        color=(OCHRE if k % 2 == 0 else BLUE),
        lw=5,
    )
ax.text(
    0,
    -4.6,
    "Non-overlapping 20-year windows: 1,200 ÷ 240 = 5",
    fontsize=9,
    color=OCHRE,
)
ax.text(
    0,
    17.6,
    "17 of 961 overlapping windows, 60 months apart",
    fontsize=9,
    color=GRAY,
)
ax.set_ylim(-5.5, 19.5)
ax.set_yticks([])
ax.set_xlabel("Month number")
ax.set_ylabel("Window")
ax.set_title("Windows counted vs independent samples (synthetic)")
save(fig, "ch01_4.png")
print("ok")
