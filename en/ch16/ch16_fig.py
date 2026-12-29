"""Chapter 16 figures: the synthetic data of ch16_try.py next to the values shown on the site."""
import os
import sys
import random

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import logging
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ch16_try as d  # noqa: E402

c = d.c
logging.getLogger("matplotlib.font_manager").setLevel(logging.ERROR)


plt.rcParams.update({"font.family": ["Segoe UI", "DejaVu Sans"], "font.size": 11, "axes.titlesize": 13.5, "axes.titleweight": "bold",
                     "axes.unicode_minus": False, "figure.dpi": 100})
BLUE, GRAY, RED, GREEN, OCHRE = "#1f4e9c", "#6b7280", "#c0392b", "#2e8b57", "#b8860b"
OUT = os.path.join(HERE, "..", "figs")
MCOL = [GREEN, BLUE, OCHRE, RED, "#6a3d9a"]


def save(fig, n):
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, f"ch16_{n}.png"), dpi=300)
    plt.close(fig)


X = c.make_history()

# Figure 16-1 model 2, 4% withdrawals after 10 years of additions: 10/50/90% (synthetic)
rng = random.Random(c.SEED + 7)
idx = c.boot_index(400, 360, 12, rng)
qs = [[1.0, 1.0, 1.0]]
for y in range(1, 31):
    fin = [d.draw_path(X, p, c.MODELS["M2"][1], 0.04, start=10, horizon=y)[0] for p in idx]
    qs.append([c.pct(fin, q) for q in (10, 50, 90)])
qs = np.array(qs)
yrs = np.arange(31)
fig, ax = plt.subplots(figsize=(6.4, 3.9))
ax.fill_between(yrs, qs[:, 0], qs[:, 2], color=BLUE, alpha=0.15, label="10-90% (synthetic)")
ax.plot(yrs, qs[:, 1], color=BLUE, lw=2, label="Median (synthetic)")
ax.axvline(10, color=GRAY, ls=":", lw=1)
ax.text(10.3, qs[:, 2].max() * 0.95, "withdrawals start", fontsize=9, color=GRAY)
s = d.SITE_DRAW_M2[0.04]
ax.scatter([30.4, 30.4], [s[1] / 10000, s[2] / 10000], marker="D", color=RED, zorder=5, label="Site, 30 years: 10% and 50%")
ax.set_title("Model 2: 10 years of additions, then 4% a year", fontsize=12.5)
ax.set_xlabel("Years")
ax.set_ylabel("Balance (KRW 100M; start = 1)")
ax.legend(frameon=False, loc="upper left", fontsize=9)
ax.grid(alpha=0.3)
save(fig, 1)

# Figure 16-2 chance of running out: rate x start year (synthetic)
rates = [0.03, 0.04, 0.05, 0.06, 0.07, 0.08]
fig, axs = plt.subplots(1, 2, figsize=(6.4, 3.4), sharey=True)
for ax, k in zip(axs, ("M2", "M5")):
    for start, col in ((5, RED), (10, BLUE), (20, GREEN)):
        t = d.draw_table(X, [k], rates, start=start, horizon=30, n=400)
        ax.plot([r * 100 for r in rates], [t[(k, r)][0] for r in rates], marker="o", color=col, label=f"start after {start}y")
    ax.set_title(f"Model {k[1]}")
    ax.set_xlabel("Yearly withdrawal (%)")
    ax.grid(alpha=0.3)
axs[0].set_ylabel("Chance of running out within 30 years (%)", fontsize=9.5)
axs[0].legend(frameon=False, fontsize=9)
fig.suptitle("Withdrawal rate and start year (synthetic data)", fontsize=13.5, fontweight="bold")
save(fig, 2)

# Figure 16-3 common range of two people, 4x4
vs = [-10, -20, -35, -50]
fig, ax = plt.subplots(figsize=(6.4, 4.4))
M = np.zeros((4, 4))
for i, v1 in enumerate(vs):
    for j, v2 in enumerate(vs):
        lo, hi = d.common(d.rng_of(v1), d.rng_of(v2))
        M[i, j] = hi
        ax.text(j, i, f"Model {lo}" if lo == hi else f"Models {lo}~{hi}", ha="center", va="center", fontsize=10,
                color="white" if hi >= 3 else "black")
ax.imshow(M, cmap="Blues", vmin=0, vmax=4.6)
ax.set_xticks(range(4), [f"{v}%" for v in vs])
ax.set_yticks(range(4), [f"{v}% ({d.rng_of(v)[0]}~{d.rng_of(v)[1]})" for v in vs])
ax.set_xlabel("Other person's dip answer")
ax.set_ylabel("Your dip answer (your range)")
ax.set_title("Common range: the lower of the two at both ends", fontsize=12.5)
save(fig, 3)

# Figure 16-4 the 3D grid from the side: median multiples and interpolation
fig, ax = plt.subplots(figsize=(6.4, 4.0))
fine = np.linspace(0, 40, 161)
for m, col in zip(c.KEYS5, MCOL):
    g = d.grid_mult(m, 1)
    ax.plot(fine, [d.interp(m, 1, y) for y in fine], color=col, lw=1.6, label=f"Model {m[1]}")
    ax.scatter(d.KNOTS, g, color=col, s=16, zorder=5)
ax.plot(fine, [d.interp("M2", 1, y, log=True) for y in fine], color=BLUE, lw=1, ls=":", label="Model 2, log interpolation")
ax.set_yscale("log")
ax.set_title("Median (50%) row of the surface: cells and straight lines", fontsize=12.5)
ax.set_xlabel("Horizon (years; dots = cells of the site's 3D table)")
ax.set_ylabel("Multiple of starting amount (log)")
ax.legend(frameon=False, fontsize=8.5, ncol=2)
ax.grid(alpha=0.3, which="both")
save(fig, 4)

# Figure 16-5 won screen vs U.S. Edition: model 2 10-year multiples
ko = [v / 10000 for v in d.SITE_3D["M2"][10]]
en = [v / 100000 for v in d.SITE_EN["M2"]]
fig, ax = plt.subplots(figsize=(6.4, 3.4))
x = np.arange(3)
ax.bar(x - 0.18, ko, width=0.34, color=BLUE, label="Won screen (2001-)")
ax.bar(x + 0.18, en, width=0.34, color=OCHRE, label="U.S. Edition (dollar, 1990-)")
for i in range(3):
    ax.text(i - 0.18, ko[i] + 0.05, f"{ko[i]:.2f}", ha="center", fontsize=9)
    ax.text(i + 0.18, en[i] + 0.05, f"{en[i]:.2f}", ha="center", fontsize=9)
ax.set_xticks(x, ["10%", "50%", "90%"])
ax.set_ylim(0, 5.2)
ax.set_title("Same model 2, different data: multiple after 10 years", fontsize=12.5)
ax.set_xlabel("Range (site values)")
ax.set_ylabel("Multiple of starting amount")
ax.legend(frameon=False, fontsize=9, loc="upper left")
ax.grid(axis="y", alpha=0.3)
save(fig, 5)

# Figure 16-6 30 years of 4% withdrawals by model: site and synthetic
t4 = d.draw_table(X, c.KEYS5, (0.04,), n=1000)
fig, ax = plt.subplots(figsize=(6.4, 3.6))
x = np.arange(5)
ax.bar(x - 0.2, [d.SITE_DRAW_4[k][2] / 10000 for k in c.KEYS5], width=0.38, color=BLUE, label="Site median")
ax.bar(x + 0.2, [t4[(k, 0.04)][2] / 10000 for k in c.KEYS5], width=0.38, color=GRAY, label="Synthetic median")
ax.scatter(x - 0.2, [d.SITE_DRAW_4[k][1] / 10000 for k in c.KEYS5], color=RED, marker="_", s=300, lw=2, label="Bottom 10% (site)", zorder=5)
ax.scatter(x + 0.2, [t4[(k, 0.04)][1] / 10000 for k in c.KEYS5], color="black", marker="_", s=300, lw=2, label="Bottom 10% (synthetic)", zorder=5)
ax.set_xticks(x, [f"Model {i}" for i in range(1, 6)])
ax.set_title("Money left after 30 years at 4% a year")
ax.set_xlabel("Published model")
ax.set_ylabel("KRW 100M (start = 1)")
ax.legend(frameon=False, fontsize=8.5)
ax.grid(axis="y", alpha=0.3)
save(fig, 6)
print("saved 6 figures")
