"""Chapter 9 figures, drawn from the data of ch09_try.py."""

import os
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ch09_try as c  # noqa: E402

plt.rcParams.update(
    {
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


def save(fig, name):
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, name), dpi=300)
    plt.close(fig)


mkt, ls, lo = c.make_factors()
fs = list(c.SPEC)
labels = [c.NAMES[f] for f in fs]

# Figure 9-1
fig, ax = plt.subplots(figsize=(6.4, 3.9))
x = np.arange(len(fs))
lsm = [np.mean(ls[f]) * 1200 for f in fs]
lom = [
    np.mean([v - c.cost_month(f) for v in lo[f]]) * 1200 for f in fs
]
ax.bar(
    x - 0.2,
    lsm,
    0.4,
    color=GRAY,
    label="Paper long-short (no cost)",
)
ax.bar(
    x + 0.2,
    lom,
    0.4,
    color=BLUE,
    label="Long-only minus market (after costs)",
)
ax.axhline(0, color="black", lw=0.6)
ax.set_xticks(x, labels)
ax.set_title("Annual premium: long-short vs long-only")
ax.set_xlabel("Factor")
ax.set_ylabel("Annual mean (%)")
ax.legend(frameon=False, fontsize=9.5)
save(fig, "ch09_1.png")

# Figure 9-2
X, F, panel = c.make_etf_panel()
fig, ax = plt.subplots(figsize=(6.4, 4.0))
names = list(panel)
for i, name in enumerate(names):
    y, yp, f = panel[name]
    b, se = c.ols_nw(y, X)
    a, h = b[0] * 1200, 1.96 * se[0] * 1200
    ax.errorbar(
        a, i, xerr=h, fmt="o", color=BLUE, capsize=4, lw=1.5
    )
    ax.plot(
        c.ETFS[name][0] * 100, i, marker="x", color=RED, ms=9, mew=2
    )
ax.plot(
    [],
    [],
    marker="x",
    color=RED,
    ls="none",
    label="True alpha (built into the data)",
)
ax.errorbar(
    [],
    [],
    xerr=[],
    fmt="o",
    color=BLUE,
    label="Estimated alpha, 95% interval",
)
ax.axvline(0, color="black", lw=0.6)
ax.set_yticks(range(len(names)), names)
ax.set_ylim(-0.7, len(names) - 0.3)
ax.set_title("Six-factor alpha, synthetic ETFs (176 months)")
ax.set_xlabel("Annual alpha (%)")
ax.set_ylabel("Synthetic ETF")
ax.legend(
    frameon=False,
    fontsize=9,
    loc="upper center",
    bbox_to_anchor=(0.5, -0.22),
    ncol=2,
)
save(fig, "ch09_2.png")

# Figure 9-3
fig, ax = plt.subplots(figsize=(6.4, 3.8))
yrs = np.arange(3, 101)
ax.plot(
    yrs,
    [c.ci_halfwidth(int(v)) * 100 for v in yrs],
    color=BLUE,
    lw=1.6,
    label="Formula: 1.96 × residual vol ÷ √years",
)
pts = (5, 13, 30, 60)
ax.plot(
    pts,
    [c.ci_sim(v) * 100 for v in pts],
    "o",
    color=RED,
    label="400 simulations",
)
ax.axhline(
    0.3,
    color=OCHRE,
    ls="--",
    lw=1.0,
    label="Fee gap of 0.3 pp a year",
)
ax.set_title("How far more data narrows alpha")
ax.set_xlabel("Years of data")
ax.set_ylabel("95% half-width of alpha (±pp)")
ax.set_ylim(0, 6)
ax.legend(frameon=False, fontsize=9.5)
save(fig, "ch09_3.png")

# Figure 9-4
fig, ax = plt.subplots(figsize=(6.4, 3.9))
cols = {
    "value": BLUE,
    "size": GREEN,
    "profitability": OCHRE,
    "momentum": RED,
    "lowvol": GRAY,
}
for f in fs:
    net = [v - c.cost_month(f) for v in lo[f]]
    ts = [
        c.nw_t(net[s - 120 : s], 12)
        for s in range(120, len(net) + 1, 3)
    ]
    ax.plot(
        np.arange(120, len(net) + 1, 3) / 12,
        ts,
        color=cols[f],
        lw=1.1,
        label=c.NAMES[f],
    )
ax.axhline(2, color="black", lw=0.7, ls="--")
ax.axhline(-2, color="black", lw=0.7, ls="--")
ax.set_title("t of the long-only premium, 10-year windows")
ax.set_xlabel("End of window (years elapsed)")
ax.set_ylabel("Newey-West t (10-year window)")
ax.legend(
    frameon=False,
    fontsize=9,
    ncol=5,
    loc="upper center",
    bbox_to_anchor=(0.5, -0.2),
)
save(fig, "ch09_4.png")

# Figure 9-5
fig, ax = plt.subplots(figsize=(6.4, 3.8))
lsm_mom = np.mean(ls["momentum"]) * 12
tv = np.linspace(0.25, 4.0, 16)
for tc, col in ((0.001, BLUE), (0.005, OCHRE), (0.010, RED)):
    keep = [
        np.mean(
            [
                v
                - c.cost_month(
                    "momentum", tc=tc, turn=dict(c.TURN, momentum=t)
                )
                for v in lo["momentum"]
            ]
        )
        * 12
        / lsm_mom
        * 100
        for t in tv
    ]
    ax.plot(
        tv, keep, color=col, lw=1.6, label=f"Trading cost {tc:.1%}"
    )
ax.axvline(1.5, color=GRAY, ls=":", lw=1.0)
ax.set_title("Momentum: turnover assumption and share retained")
ax.set_xlabel("Annual turnover (times)")
ax.set_ylabel("Retained (%)")
ax.legend(frameon=False, fontsize=9.5)
save(fig, "ch09_5.png")
print("ok")
