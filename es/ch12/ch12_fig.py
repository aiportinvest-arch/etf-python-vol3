"""Figuras del capítulo 12, de ch12_try.py. Los valores del sitio en
la figura 12-5 son los de la pantalla Cinco modelos publicados."""

import math
import os
import random
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ch12_try as c  # noqa: E402

plt.rcParams.update(
    {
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
COL = {"M1": GRAY, "M2": GREEN, "M3": BLUE, "M4": OCHRE, "M5": RED}
OUT = os.path.join(HERE, "..", "figs")


def save(fig, n):
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, f"ch12_{n}.png"), dpi=300)
    plt.close(fig)


X = c.make_blocks()
S = {}
for m, (name, base) in c.LADDER.items():
    S[m] = c.run_path(X, base)[0]
    S[m + "t"] = c.run_path(X, base, trend=True)[0]

# Figure 12-1
gs = np.linspace(0.5, 10, 39)
fig, ax = plt.subplots(figsize=(6.4, 3.8))
for m in c.LADDER:
    ax.plot(
        gs,
        [c.ce(S[m], g) * 100 for g in gs],
        color=COL[m],
        lw=1.8,
        label=f"{m} {c.LADDER[m][0]}",
    )
    ax.plot(
        gs,
        [c.ce(S[m + "t"], g) * 100 for g in gs],
        color=COL[m],
        lw=1.2,
        ls="--",
    )
ax.set_title(
    "Equivalente cierto por γ (continua: fijo)"
)
ax.set_xlabel("Aversión al riesgo γ")
ax.set_ylabel("Equivalente cierto (% al año)")
ax.legend(frameon=False, fontsize=9, ncol=2)
ax.grid(alpha=0.3)
save(fig, 1)

# Figure 12-2
fig, ax = plt.subplots(figsize=(6.4, 3.6))
for m in c.LADDER:
    v = np.cumprod(1 + np.array(S[m]))
    ax.plot(
        np.arange(1, len(v) + 1) / 12,
        (v / np.maximum.accumulate(v) - 1) * 100,
        color=COL[m],
        lw=1.2,
        label=m,
    )
ax.set_title("Caídas con pesos fijos (datos sintéticos, KRW)")
ax.set_ylim(-29, 1)
ax.set_xlabel("Años")
ax.set_ylabel("Bajo el máximo anterior (%)")
ax.legend(frameon=False, ncol=5, fontsize=9, loc="lower left")
ax.grid(alpha=0.3)
save(fig, 2)

# Figure 12-3
g = 2.35
pt = {m: c.ce(S[m], g) for m in c.LADDER}
order = sorted(pt, key=lambda k: -pt[k])
b, ru = order[0], order[1]
L = {m: [math.log1p(x) for x in S[m]] for m in (b, ru)}
B = c.block_idx(len(X), 2000, 12, random.Random(c.SEED))
gaps = [
    (
        c.ce_log([L[b][i] for i in idx], g)
        - c.ce_log([L[ru][i] for i in idx], g)
    )
    * 100
    for idx in B
]
lo, hi = c.pct(gaps, 2.5), c.pct(gaps, 97.5)
fig, ax = plt.subplots(figsize=(6.4, 3.4))
ax.hist(gaps, bins=50, color=BLUE, alpha=0.75)
for v in (lo, hi):
    ax.axvline(v, color=OCHRE, ls="--", lw=1.2)
ax.axvline(0, color=RED, lw=1.4)
ax.set_title(f"γ=2.35, {b} − {ru} (2,000 sorteos por bloques)")
ax.set_xlabel("Brecha de equivalente cierto (pp al año)")
ax.set_ylabel("Frecuencia")
ax.grid(alpha=0.3)
save(fig, 3)
print(
    "fig3",
    b,
    ru,
    round(lo, 2),
    round(hi, 2),
    "share>0",
    round(sum(x > 0 for x in gaps) / len(gaps), 3),
)

# Figure 12-4
site = {
    "M1": (3.1, 5.2, 7.9),
    "M2": (4.5, 6.2, 8.5),
    "M3": (5.3, 7.2, 9.2),
    "M4": (5.3, 8.0, 10.1),
    "M5": (4.0, 8.7, 12.5),
}
P10 = c.stationary_paths(
    len(X), 1000, 120, random.Random(c.SEED + 1)
)
mine = {
    m: [(v**0.1 - 1) * 100 for v in c.horizon_range(S[m], P10)]
    for m in c.LADDER
}
fig, ax = plt.subplots(figsize=(6.4, 3.6))
x = np.arange(5)
for off, src, col, lab in (
    (-0.15, mine, BLUE, "Nuestros datos sintéticos"),
    (0.15, site, OCHRE, "Valores del sitio"),
):
    for i, m in enumerate(c.LADDER):
        p10, p50, p90 = src[m]
        ax.plot(
            [i + off, i + off],
            [p10, p90],
            color=col,
            lw=3,
            solid_capstyle="butt",
            label=lab if i == 0 else None,
        )
        ax.plot(i + off, p50, "o", color="white", mec=col, mew=1.6)
ax.set_xticks(
    x,
    [
        f"{m}\n" + {"M1": "Conserv.", "M2": "Mod.\nconserv.", "M3": "Equilib.", "M4": "Crecim.", "M5": "Todo\nacciones"}[m]
        for m in c.LADDER
    ],
)
ax.set_title("Anualizado a 10 años: 10-90% y centro (○)")
ax.set_xlabel("Modelo")
ax.set_ylabel("Anualizado a 10 años (%)")
ax.legend(frameon=False, fontsize=9, loc="upper left")
ax.grid(axis="y", alpha=0.3)
save(fig, 4)

# Figure 12-5
P40 = c.stationary_paths(
    len(X), 400, 480, random.Random(c.SEED + 2)
)
Hs = [12 * k for k in range(1, 41)]
fig, ax = plt.subplots(figsize=(6.4, 3.6))
for m in c.LADDER:
    r = S[m]
    mids = []
    for H in Hs:
        mids.append(
            c.pct(
                [
                    math.prod(1 + r[i] for i in idx[:H])
                    for idx in P40
                ],
                50,
            )
        )
    ax.plot(
        [h / 12 for h in Hs],
        mids,
        color=COL[m],
        lw=1.6,
        label=f"{m} {c.LADDER[m][0]}",
    )
ax.set_yscale("log")
ax.yaxis.set_major_formatter(
    matplotlib.ticker.FuncFormatter(lambda v, p: f"{v:g}x")
)
ax.yaxis.set_minor_formatter(matplotlib.ticker.NullFormatter())
ax.set_yticks([1, 2, 5, 10])
ax.set_title("Múltiplo central (50%) por horizonte")
ax.set_xlabel("Horizonte (años)")
ax.set_ylabel("Múltiplo del inicio (escala log.)")
ax.legend(frameon=False, fontsize=9)
ax.grid(alpha=0.3)
save(fig, 5)

# Figure 12-6
Ts = [300, 600, 900, 1200]
widths, dist = [], []
for T in Ts:
    Xt = c.make_blocks(T)
    ser = {
        f"{m}:plain": c.run_path(Xt, base)[0]
        for m, (_, base) in c.LADDER.items()
    }
    rows = c.gamma_table(ser, nb=300, sets=("plain",))
    widths.append(np.mean([(r[6] - r[5]) * 100 for r in rows]))
    dist.append(sum(r[7] for r in rows))
fig, ax = plt.subplots(figsize=(6.4, 3.4))
ax.plot(
    [t / 12 for t in Ts],
    widths,
    "o-",
    color=BLUE,
    label="Ancho medio del intervalo 95%",
)
yy = np.array(widths[0]) * np.sqrt(300 / np.array(Ts))
ax.plot(
    [t / 12 for t in Ts],
    yy,
    ":",
    color=GRAY,
    label="Reducción como 1/√T",
)
for t, w_, d in zip(Ts, widths, dist):
    ax.text(
        t / 12,
        w_ + 0.06,
        f"separables {d}/8",
        ha="center",
        fontsize=9,
        color=RED,
    )
ax.set_xlim(14, 112)
ax.set_title("¿Más datos estrechan la brecha 1.º-2.º?")
ax.set_xlabel("Años de datos")
ax.set_ylabel("Ancho del intervalo (pp al año)")
ax.set_ylim(0, max(widths) + 0.5)
ax.legend(frameon=False, fontsize=9)
ax.grid(alpha=0.3)
save(fig, 6)
print("fig6", [round(w_, 2) for w_ in widths], dist)
