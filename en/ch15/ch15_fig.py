"""Chapter 15 figures: the synthetic data of ch15_try.py next to the values shown on the site."""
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
import ch15_try as c  # noqa: E402

logging.getLogger("matplotlib.font_manager").setLevel(logging.ERROR)


plt.rcParams.update({"font.family": ["Segoe UI", "DejaVu Sans"], "font.size": 11, "axes.titlesize": 13.5, "axes.titleweight": "bold",
                     "axes.unicode_minus": False, "figure.dpi": 100})
BLUE, GRAY, RED, GREEN, OCHRE = "#1f4e9c", "#6b7280", "#c0392b", "#2e8b57", "#b8860b"
OUT = os.path.join(HERE, "..", "figs")


def save(fig, n):
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, f"ch15_{n}.png"), dpi=300)
    plt.close(fig)


X = c.make_history()

# Figure 15-1 10/50/90% by year (synthetic) and the site's 10-year values
rng = random.Random(c.SEED + 1)
idx = c.boot_index(1000, 130, 12, rng)
fig, ax = plt.subplots(figsize=(6.4, 4.0))
for k, col in (("M2", BLUE), ("M5", RED)):
    qs = [[1.0, 1.0, 1.0]]
    for y in range(1, 11):
        fin = [c.grow(X, p[10:], c.MODELS[k][1], 0.01, years=y) for p in idx]
        qs.append([c.pct(fin, q) for q in (10, 50, 90)])
    qs = np.array(qs)
    yrs = np.arange(11)
    ax.fill_between(yrs, qs[:, 0], qs[:, 2], color=col, alpha=0.15)
    ax.plot(yrs, qs[:, 1], color=col, lw=2, label=f"{k} median (synthetic)")
    ax.plot(yrs, qs[:, 0], color=col, lw=0.8, ls="--")
    ax.plot(yrs, qs[:, 2], color=col, lw=0.8, ls="--")
    s = c.SITE_RANGE[k]
    ax.scatter([10.25] * 3, [v / 10000 for v in s], color=col, marker="D", s=22, zorder=5)
paid = [1 + 0.01 * 12 * y for y in range(11)]
ax.plot(range(11), paid, color=GRAY, lw=1.2, ls=":", label="Money put in")
ax.set_title("Range after 10 years: 10/50/90% with 1% additions", fontsize=12.5)
ax.set_xlabel("Years (◆ = site value in the 10-year cell)")
ax.set_ylabel("Amount (KRW 100M; start = 1)")
ax.legend(frameon=False, loc="upper left")
ax.grid(alpha=0.3)
save(fig, 1)

# Figure 15-2 crisis gain/loss: site values (bars) and synthetic rebuild (dots)
plain = {k: c.run_path(X, c.MODELS[k][1]) for k in c.KEYS5}
fig, ax = plt.subplots(figsize=(6.4, 3.9))
cols = [OCHRE, BLUE, RED]
xs = np.arange(5)
for j, (nm, a, b) in enumerate(c.CRISES):
    site = [c.SITE_CRISIS_WON[k][j] for k in c.KEYS5]
    ax.bar(xs + (j - 1) * 0.27, [v / 100 for v in site], width=0.26, color=cols[j], label=f"{nm} (site)")
    virt = [c.crisis_stats(plain[k], a, b)[0] * 10000 for k in c.KEYS5]
    ax.scatter(xs + (j - 1) * 0.27, [v / 100 for v in virt], color="white", edgecolor="black", s=18, zorder=5)
ax.scatter([], [], color="white", edgecolor="black", s=18, label="Synthetic rebuild (our run)")
ax.axhline(0, color=GRAY, lw=0.8)
ax.set_xticks(xs, [f"Model {i}" for i in range(1, 6)])
ax.set_title("Past crises on KRW 100 million")
ax.set_xlabel("Published model")
ax.set_ylabel("Window gain/loss (KRW million)")
ax.legend(frameon=False, fontsize=8.5, loc="lower left")
ax.grid(axis="y", alpha=0.3)
save(fig, 2)

# Figure 15-3 distribution of 10-year end amounts (synthetic) and money put in
res = c.range10(X, n=2000, keys=["M2", "M5"])
fig, ax = plt.subplots(figsize=(6.4, 3.8))
bins = np.linspace(1.5, 10, 60)
ax.hist(res["M2"], bins=bins, color=BLUE, alpha=0.6, label="Model 2 (synthetic)")
ax.hist(res["M5"], bins=bins, color=RED, alpha=0.45, label="Model 5 (synthetic)")
ax.axvline(2.2, color="black", lw=1.2, ls="--")
ax.text(2.25, ax.get_ylim()[1] * 0.9, "money put in: KRW 220M", fontsize=9)
ax.set_title("Amounts after 10 years (2,000 paths)")
ax.set_xlabel("Amount after 10 years (KRW 100M)")
ax.set_ylabel("Paths")
ax.legend(frameon=False)
ax.grid(alpha=0.3)
save(fig, 3)

# Figure 15-4 block length and width of the range (synthetic)
bls = [1, 2, 3, 6, 12, 24, 36]
fig, ax = plt.subplots(figsize=(6.4, 3.6))
for k, col in (("M2", BLUE), ("M5", RED)):
    ratio = []
    for bl in bls:
        r = c.range10(X, n=1000, block=bl, keys=[k])[k]
        ratio.append(c.pct(r, 90) / c.pct(r, 10))
    ax.plot(bls, ratio, marker="o", color=col, label=f"{k} synthetic")
    s = c.SITE_RANGE[k]
    ax.axhline(s[2] / s[0], color=col, ls=":", lw=1)
ax.set_xscale("log")
ax.set_xticks(bls, [str(b) for b in bls])
ax.set_title("Mean block length and the 90% / 10% ratio")
ax.set_xlabel("Mean block length (months, log) - dotted = site value")
ax.set_ylabel("90% amount / 10% amount")
ax.legend(frameon=False)
ax.grid(alpha=0.3)
save(fig, 4)

# Figure 15-5 site values only: rate solved from amounts vs public model table
fig, ax = plt.subplots(figsize=(6.4, 3.6))
for q, (col, lab) in enumerate(((GRAY, "10%"), (BLUE, "50%"), (RED, "90%"))):
    imp = [c.implied_rate(c.SITE_RANGE[k][q] / 10000) * 100 for k in c.KEYS5]
    tab = [c.SITE_CAGR10[k][q] for k in c.KEYS5]
    ax.plot(range(1, 6), imp, marker="o", color=col, label=f"{lab}: solved from result amounts")
    ax.plot(range(1, 6), tab, marker="s", color=col, ls="--", lw=1, label=f"{lab}: public model table")
ax.set_xticks(range(1, 6), [f"Model {i}" for i in range(1, 6)])
ax.set_title("Are the 10-year rates on the two screens the same?", fontsize=12.5)
ax.set_xlabel("Published model (computed from site values)")
ax.set_ylabel("% a year")
ax.legend(frameon=False, fontsize=7.8, ncol=2)
ax.grid(alpha=0.3)
save(fig, 5)

# Figure 15-6 following the signal (synthetic history, model 5)
trend = c.run_path(X, c.MODELS["M5"][1], trend=True)
vp = np.cumprod(1 + np.array(plain["M5"]))
vt = np.cumprod(1 + np.array(trend))
t = 2001 + np.arange(len(vp)) / 12
fig, ax = plt.subplots(figsize=(6.4, 3.7))
for nm, a, b in c.CRISES:
    ax.axvspan(2001 + a / 12, 2001 + (b + 1) / 12, color=OCHRE, alpha=0.18)
ax.plot(t, vp, color=BLUE, lw=1.6, label="Base (fixed weights)")
ax.plot(t, vt, color=OCHRE, lw=1.4, ls="--", label="Following the signal")
ax.set_yscale("log")
ax.set_title("Model 5, synthetic history: fixed weights vs 10-month line", fontsize=12)
ax.set_xlabel("Year (ochre bands = three crisis windows)")
ax.set_ylabel("Value of 1 won (log)")
ax.legend(frameon=False)
ax.grid(alpha=0.3)
save(fig, 6)
print("saved 6 figures")
