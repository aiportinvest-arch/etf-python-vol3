"""Chapter 2 figures: same synthetic data, via ch02_try."""

import math
import os
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ch02_try as m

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


S, vol, vix = m.make_market()
cal, oos, k_star = m.calibrate(S, vol, vix)

# Figure 2-1: payoff at expiry
s1 = np.linspace(85, 115, 200)
fig, ax = plt.subplots(figsize=(6.4, 3.6))
ax.plot(
    s1 - 100,
    s1 - 100,
    color=GRAY,
    lw=1.4,
    ls="--",
    label="index only",
)
for mm, col in ((0.0, BLUE), (0.02, OCHRE)):
    K = 100 * (1 + mm)
    prem = m.bs_call(100, K, 1 / 12, math.log1p(m.RF), m.Q, 0.16)
    ax.plot(
        s1 - 100,
        s1 - 100 + prem - np.maximum(s1 - K, 0),
        color=col,
        lw=1.8,
        label=f"covered call {mm:.0%} OTM (premium {prem:.2f})",
    )
ax.axhline(0, color="black", lw=0.6)
ax.axvline(0, color="black", lw=0.6)
ax.set_title("One-month payoff (example, volatility 16%)")
ax.set_xlabel("Index change after one month (start = 100)")
ax.set_ylabel("Gain or loss (no dividends)")
ax.legend(fontsize=8.5, loc="upper left")
save(fig, "ch02_1.png")

# Figure 2-2: VIX inflation over time
ratio = np.array(vix) / np.array(vol)
fig, ax = plt.subplots(figsize=(6.4, 3.3))
ax.plot(
    ratio,
    color=GRAY,
    lw=0.8,
    label="synthetic VIX ÷ true volatility",
)
ax.plot(
    [1.25 + m.AMP * math.sin(t / 70) for t in range(m.T)],
    color=BLUE,
    lw=2,
    label="slow part of the inflation",
)
ax.axvline(m.CAL, color=RED, ls="--", lw=1.2)
ax.text(
    m.CAL + 5,
    ratio.max() * 0.99,
    "fit | test",
    color=RED,
    fontsize=9,
    va="top",
)
ax.set_title("VIX inflation changes over time (synthetic)")
ax.set_xlabel("Month number")
ax.set_ylabel("Inflation multiple")
ax.legend(fontsize=8.5, loc="lower left")
save(fig, "ch02_2.png")

# Figure 2-3: gaps across the k grid
ks = m.GRID_K
fig, ax = plt.subplots(figsize=(6.4, 3.5))
ax.axhspan(
    -1.5,
    1.5,
    color=GREEN,
    alpha=0.12,
    label="pass band ±1.5 points",
)
ax.plot(
    ks,
    [cal[k] * 100 for k in ks],
    color=BLUE,
    marker="o",
    label="fit span (first 143 months)",
)
ax.plot(
    ks,
    [oos[k] * 100 for k in ks],
    color=RED,
    marker="s",
    label="test span (other 297 months)",
)
ax.axvline(k_star, color=OCHRE, ls="--", lw=1.2)
ax.text(
    k_star + 0.005, 6, f"k* = {k_star:.2f}", color=OCHRE, fontsize=9
)
ax.axhline(0, color="black", lw=0.6)
ax.set_title("k fitted in one span misses in the other (synthetic)")
ax.set_xlabel("Volatility multiplier k")
ax.set_ylabel("Synthetic − actual (points per year)")
ax.legend(fontsize=8.5, loc="lower right")
save(fig, "ch02_3.png")

# Figure 2-4: monthly returns
rows = m.simulate(S, vix, 0.0, 1.0, skew=k_star)
x = np.array([o["r_idx"] for o in rows]) * 100
y = np.array([o["r_cc"] for o in rows]) * 100
fig, ax = plt.subplots(figsize=(6.4, 4.0))
ax.scatter(
    x, y, s=7, color=BLUE, alpha=0.55, label="each month (440)"
)
lim = [x.min() - 1, x.max() + 1]
ax.plot(
    lim,
    lim,
    color=GRAY,
    ls="--",
    lw=1,
    label="diagonal (same as index)",
)
ax.axhline(0, color="black", lw=0.5)
ax.axvline(0, color="black", lw=0.5)
ax.set_title("Index vs ATM covered call, monthly (synthetic)")
ax.set_xlabel("Index monthly total return (%)")
ax.set_ylabel("Covered call monthly total return (%)")
ax.legend(fontsize=8.5, loc="upper left")
save(fig, "ch02_4.png")

# Figure 2-5: payout rate and total return
fig, ax = plt.subplots(figsize=(6.4, 3.8))
idx = m.cagr([o["r_idx"] for o in rows]) * 100
for mm, col in ((0.0, BLUE), (0.02, OCHRE), (0.05, GREEN)):
    for c, mk in ((1.0, "o"), (0.5, "s"), (0.3, "^")):
        rr = m.simulate(S, vix, mm, c, skew=k_star)
        d = sum(o["dist"] for o in rr) / len(rr) * 1200
        g = m.cagr([o["r_cc"] for o in rr]) * 100
        ax.scatter(d, g, color=col, marker=mk, s=45)
        lab = f"{mm:.0%}/{c:.0%}"
        off = (
            (5, -13)
            if lab in ("2%/50%", "5%/50%")
            else ((-52, -14) if lab == "5%/100%" else (5, 3))
        )
        if lab == "0%/100%":
            off = (-40, 9)
        ax.annotate(
            lab,
            (d, g),
            textcoords="offset points",
            xytext=off,
            fontsize=8,
        )
ax.axhline(
    idx,
    color=RED,
    ls="--",
    lw=1.2,
    label=f"index total return {idx:.1f}%",
)
ax.set_title("Higher payout, lower total return (synthetic)")
ax.set_xlabel("Payout rate (% a year, all paid out)")
ax.set_ylabel("Total return (% a year)")
ax.legend(fontsize=8.5, loc="upper right")
ax.text(
    0.02,
    0.04,
    "Point labels: out-of-the-money / cover",
    transform=ax.transAxes,
    fontsize=8.5,
    color=GRAY,
)
save(fig, "ch02_5.png")

# Figure 2-6: real principal, median start window
capped = m.with_policy(rows, "capped")
starts = list(range(0, m.T - 240 + 1, 12))
res = sorted((m.retirement(capped, s)[0], s) for s in starts)
s0 = res[len(res) // 2][1]
a = b = c = 1.0
pa, pb, pc = [1.0], [1.0], [1.0]
for i, t in enumerate(range(s0, s0 + 240)):
    o = capped[t]
    pay = a * o["dist"]
    a *= 1 + o["r_price"]
    b = max(b * (1 + o["r_idx"]) - pay, 0.0)
    c = max(c * (1 + o["r_idx"]) - 0.04 / 12, 0.0)
    real = 1.025 ** (-(i + 1) / 12)
    pa.append(a * real)
    pb.append(b * real)
    pc.append(c * real)
fig, ax = plt.subplots(figsize=(6.4, 3.6))
ax.plot(
    pa, color=RED, lw=1.6, label="A spends covered call payouts"
)
ax.plot(
    pb, color=BLUE, lw=1.6, label="B sells index for the same money"
)
ax.plot(pc, color=GREEN, lw=1.6, label="C takes 4% of starting sum")
ax.set_title(f"Real principal, 20 years (synthetic, start {s0})")
ax.set_xlabel("Months of withdrawal")
ax.set_ylabel("Real principal (start = 1)")
ax.legend(fontsize=8.5, loc="lower left")
save(fig, "ch02_6.png")
print("ok", s0)
