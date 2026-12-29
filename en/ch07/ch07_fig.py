"""Chapter 7 figures: the same synthetic data, drawn with ch07_try.py."""

import os
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

import numpy as np  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ch07_try as c  # noqa: E402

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


def save(fig, name):
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, name), dpi=300)
    plt.close(fig)


X, months = c.make_data()

# Figure 7-2: lump / staged - 1 by start month
fig, ax = plt.subplots(figsize=(6.4, 3.9))
lumps = c.lump_values(X, months, c.target(1.0))
for k, col in ((6, GRAY), (12, BLUE), (24, RED)):
    d = c.entry(X, months, 1.0, k, lumps=lumps)
    ax.plot(
        [s / 12 for s, _ in d],
        [v * 100 for _, v in d],
        color=col,
        lw=1.1,
        label=f"{k}-month staging",
    )
ax.axhline(0, color="black", lw=0.8)
ax.set_title("How much more the lump sum earned (10 years)")
ax.set_xlabel("Start (years into the synthetic data)")
ax.set_ylabel("Lump / staged - 1 (%)")
ax.legend(frameon=False, fontsize=9.5)
save(fig, "ch07_2.png")

# Figure 7-3: return and volatility by rebalancing rule
fig, ax = plt.subplots(figsize=(6.4, 4.2))
marks = {
    "never": ("o", RED),
    "monthly": ("s", BLUE),
    "quarterly": ("^", GREEN),
    "annual": ("D", OCHRE),
    "band": ("v", GRAY),
}
for m, (mk, col) in marks.items():
    xs, ys = [], []
    for e in (0.4, 0.6, 0.8, 1.0):
        s = c.stats(c.run(X, months, c.target(e), m)[0])
        xs.append(s["vol"] * 100)
        ys.append(s["cagr"] * 100)
    ax.plot(
        xs,
        ys,
        marker=mk,
        color=col,
        lw=0.8,
        ms=6,
        label=c.NAMES[m],
        alpha=0.9,
    )
ax.set_title("Return and volatility by rebalancing rule")
ax.set_xlabel("Annual volatility (%)")
ax.set_ylabel("Annual return (%)")
ax.legend(frameon=False, fontsize=9.5, ncol=3, loc="lower right")
save(fig, "ch07_3.png")

# Figure 7-4: stock weight path of the 60% account
fig, ax = plt.subplots(figsize=(6.4, 3.8))
for m, col in (("never", RED), ("annual", BLUE), ("band", GREEN)):
    eq = c.run(X, months, c.target(0.6), m)[4]
    ax.plot(
        np.arange(len(eq)) / 12,
        np.array(eq) * 100,
        color=col,
        lw=1.0,
        label=c.NAMES[m],
    )
ax.axhline(60, color=GRAY, lw=0.8, ls="--")
ax.set_title("Stock weight of an account started at 60%")
ax.set_xlabel("Years elapsed")
ax.set_ylabel("Stock weight (%)")
ax.legend(frameon=False, fontsize=9.5)
save(fig, "ch07_4.png")

# Figure 7-1: KRW 100% stock account, total band and per-sleeve band
fig, ax = plt.subplots(figsize=(6.4, 3.8))
for m, col in (("band", RED), ("band_each", BLUE)):
    w_t = c.target(1.0, "kr")
    w = list(w_t)
    us_share = []
    for t in range(len(X)):
        g = [
            X[t][i] - (c.FEE / 12 if i < 3 else 0) for i in range(4)
        ]
        rp = sum(w[i] * g[i] for i in range(4))
        w = [w[i] * (1 + g[i]) / (1 + rp) for i in range(4)]
        if m == "band" and abs(w[0] + w[1] - 1.0) > c.BAND:
            w = list(w_t)
        if m == "band_each" and any(
            abs(w[i] - w_t[i]) > c.BAND for i in range(4)
        ):
            w = list(w_t)
        us_share.append(w[0] * 100)
    ax.plot(
        np.arange(len(X)) / 12,
        us_share,
        color=col,
        lw=1.0,
        label=f"{c.NAMES[m]}: US stock weight",
    )
ax.axhline(70, color=GRAY, lw=0.8, ls="--")
ax.axhspan(65, 75, color=GRAY, alpha=0.12)
ax.set_title("KRW 100% stocks: a total-only band never moves")
ax.set_xlabel("Years elapsed")
ax.set_ylabel("US stock weight (%)")
ax.legend(frameon=False, fontsize=9.5)
save(fig, "ch07_1.png")

# Figure 7-5: band width against turnover and max drawdown
fig, ax1 = plt.subplots(figsize=(6.4, 3.8))
bands = [0.01, 0.02, 0.03, 0.05, 0.075, 0.10, 0.15, 0.20, 0.30]
turns, mdds = [], []
for b in bands:
    r, turn, *_ = c.run(X, months, c.target(0.6), "band", band=b)
    turns.append(turn * 100)
    mdds.append(c.stats(r)["mdd"] * 100)
bx = [b * 100 for b in bands]
ax1.plot(
    bx, turns, marker="o", color=BLUE, label="Turnover per year"
)
ax1.set_xlabel("Band width (+/- %p)")
ax1.set_ylabel("Turnover per year (%)", color=BLUE)
ax2 = ax1.twinx()
ax2.plot(bx, mdds, marker="s", color=RED, label="Max drawdown")
ax2.set_ylabel("Max drawdown (%)", color=RED)
ax1.set_title("Wider bands: less turnover, deeper drawdown")
save(fig, "ch07_5.png")

# Figure 7-6: lump-sum win rate as the stock return falls
fig, ax = plt.subplots(figsize=(6.4, 3.6))
ds = [0.0, 0.0015, 0.003, 0.0045, 0.006, 0.0075, 0.009]
wins, ann = [], []
for d in ds:
    Xs = [[row[0] - d, row[1], row[2], row[3]] for row in X]
    s = c.summarize(c.entry(Xs, months, 1.0, 12))
    wins.append(s["win"] * 100)
    ann.append(
        (
            sum(row[0] for row in Xs) / len(Xs)
            - sum(row[3] for row in Xs) / len(Xs)
        )
        * 1200
    )
ax.plot(ann, wins, marker="o", color=BLUE)
ax.axhline(50, color=GRAY, lw=0.8, ls="--")
ax.set_title("Stock-over-cash margin and the lump-sum win rate")
ax.set_xlabel("Stocks - cash, annual arithmetic mean (%p)")
ax.set_ylabel("Lump sum wins (%)")
save(fig, "ch07_6.png")
print("ok")
