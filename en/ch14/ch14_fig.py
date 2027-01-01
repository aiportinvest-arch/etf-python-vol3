"""Chapter 14 figures: coin-question bounds, the dip range rule and CE curves (ch14_try.py)."""
import math
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import logging
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ch14_try as c  # noqa: E402

logging.getLogger("matplotlib.font_manager").setLevel(logging.ERROR)


plt.rcParams.update({"font.family": ["Segoe UI", "DejaVu Sans"], "font.size": 11, "axes.titlesize": 13.5, "axes.titleweight": "bold",
                     "axes.unicode_minus": False, "figure.dpi": 100})
BLUE, GRAY, RED, GREEN, OCHRE = "#1f4e9c", "#6b7280", "#c0392b", "#2e8b57", "#b8860b"
COLS = [GREEN, OCHRE, GRAY, BLUE, RED]
OUT = os.path.join(HERE, "..", "figs")


def save(fig, n):
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, f"ch14_{n}.png"), dpi=300)
    plt.close(fig)


# Figure 14-1 certainty equivalent of the gamble vs gamma
g = np.linspace(0.2, 10, 400)
fig, ax = plt.subplots(figsize=(6.4, 3.8))
for (name, L), col in zip(c.COIN[1:], (GREEN, OCHRE, BLUE, RED)):
    y = [c.ce_gamble(x, L) for x in g]
    ax.plot(g, [v / 100 for v in y], color=col, lw=1.6, label=f"heads +30M / tails {name}")
    gs = c.indiff_gamma(L)
    ax.plot(gs, 0, "o", color=col, ms=6)
    ax.annotate(f"{gs:.2f}", (gs, 0), xytext=(0, 8), textcoords="offset points", ha="center", fontsize=9, color=col)
ax.axhline(0, color="black", lw=0.8)
ax.set_title("Certainty equivalent of the coin gamble and γ")
ax.set_xlabel("Risk aversion γ")
ax.set_ylabel("Certainty equivalent - now (KRW million)", fontsize=10)
ax.legend(frameon=False, fontsize=8.5)
ax.grid(alpha=0.3)
save(fig, 1)

# Figure 14-2 the five choices on the gamma line
ivals, b = c.coin_intervals()
fig, ax = plt.subplots(figsize=(6.4, 2.9))
names = [n for n, _ in c.COIN][::-1]
for i, n in enumerate(names):
    lo, hi = ivals[n]
    lo_, hi_ = max(lo, 0.3), min(hi, 15)
    ax.barh(i, hi_ - lo_, left=lo_, color=COLS[i], alpha=0.8, height=0.6)
    ax.text(15.5, i, n, va="center", fontsize=9.5)
for x in c.GRID:
    ax.axvline(x, color=GRAY, lw=0.5, alpha=0.6)
for v in b:
    ax.axvline(v, color="black", lw=1.1, ls="--")
ax.set_xscale("log")
ax.set_xlim(0.3, 15)
ax.set_yticks([])
ax.set_xticks([0.5, 0.66, 1, 1.67, 3.3, 6.33, 10], ["0.5", "0.66", "1", "1.67", "3.3", "6.33", "10"])
ax.set_title("γ intervals of the five choices (grey = ch. 12 grid)", fontsize=12.5)
ax.set_xlabel("Risk aversion γ (log scale)")
save(fig, 2)

# Figure 14-3 dip -> range
vs = np.arange(-5, -61, -0.5)
lo = [c.valley_range(v)[0] for v in vs]
top = [c.valley_range(v)[1] for v in vs]
fig, ax = plt.subplots(figsize=(6.4, 3.7))
ax.fill_between(-vs, np.array(lo) - 0.3, np.array(top) + 0.3, step="mid", color=BLUE, alpha=0.25, label="Range shown")
ax.step(-vs, top, where="mid", color=BLUE, lw=1.6, label="Highest model you can bear")
for m in range(1, 6):
    d = -c.deeper(m)
    ax.axvline(d, color=GRAY, lw=0.7, ls=":")
    ax.text(d, 5.55, f"M{m} {c.deeper(m)}", rotation=90, fontsize=7.5, va="bottom", ha="right", color=GRAY)
for v, s in c.SITE_RANGE.items():
    lo_, top_ = c.valley_range(v)
    ax.plot(-v, top_, "s" if s else "x", color=RED if s else OCHRE, ms=7)
ax.set_xlim(5, 60)
ax.set_ylim(0.5, 6.6)
ax.set_yticks(range(1, 6), [f"Model {m}" for m in range(1, 6)])
ax.set_title("From the dip answer to the model range")
ax.set_xlabel("Chosen dip depth (%)   ■ matches the site screen · × not checked on screen", fontsize=10)
ax.set_ylabel("Model")
ax.legend(frameon=False, fontsize=8.5, loc="lower right")
save(fig, 3)

# Figure 14-4 bounds by wealth multiple
Ws = np.linspace(1, 6, 26)
fig, ax = plt.subplots(figsize=(6.4, 3.6))
for (name, L), col in zip(c.COIN[1:], (GREEN, OCHRE, BLUE, RED)):
    ax.plot(Ws, [c.indiff_gamma(L, 0.30, w) for w in Ws], color=col, lw=1.6, label=f"tails {name}")
ax.set_title("Bound γ when the KRW 100M stake is 1/W of wealth", fontsize=12.5)
ax.set_xlabel("Wealth multiple W")
ax.set_ylabel("Indifference γ")
ax.legend(frameon=False, fontsize=8.5)
ax.grid(alpha=0.3)
save(fig, 4)

# Figure 14-5 CE curves on synthetic data
X = c.make_krw()
R = {m: c.run(X, c.WEIGHTS[m]) for m in range(1, 6)}
gg = np.linspace(0.3, 10, 60)
fig, ax = plt.subplots(figsize=(6.4, 3.8))
for m, col in zip(range(1, 6), COLS):
    ax.plot(gg, [100 * c.ce(R[m], x) for x in gg], color=col, lw=1.5, label=f"Model {m}")
for x in (0.66, 2.35, 8):
    ax.axvline(x, color="black", lw=0.8, ls="--")
    ax.text(x + 0.12, -1.1, f"γ {x}", fontsize=8.5, ha="left")
ax.set_title("Certainty equivalent by γ (synthetic won data)")
ax.set_xlabel("Risk aversion γ")
ax.set_ylabel("Certainty-equivalent return (% a year)", fontsize=10)
ax.legend(frameon=False, fontsize=8.5, ncol=2, loc="lower left", bbox_to_anchor=(0.02, 0.12))
ax.grid(alpha=0.3)
save(fig, 5)
print("saved 5 figures")
