"""Figuras del capítulo 3: mismos datos sintéticos, con ch03_try."""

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

# Figura 3-1: camino de 40 años y volatilidad anual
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
ax.plot(x, P1, color=BLUE, lw=1.3, label="índice 1x")
ax.plot(x, PL, color=RED, lw=1.3, label="3x diario")
ax.set_yscale("log")
ax.set_title("Valor a 40 años, escala log (sintético)")
ax.set_xlabel("Año (rojo: volatilidad 40%, ocre: 26%)")
ax.set_ylabel("Valor de 1")
ax.legend(fontsize=8.5, loc="upper left")
save(fig, "ch03_1.png")

# Figura 3-2: tenencia de 10 años, índice vs 3x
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
    label="ventanas de 10 años (360)",
)
xx = np.linspace(c1.min() - 1, c1.max() + 1, 10)
ax.plot(
    xx,
    3 * xx,
    color=GRAY,
    ls="--",
    lw=1.2,
    label="3 veces el índice",
)
ax.plot(xx, xx, color=BLUE, lw=1.4, label="índice 1x")
ax.axhline(0, color="black", lw=0.5)
ax.set_title("Tenencia de 10 años: índice vs 3x (sintético)")
ax.set_xlabel("Rendimiento anual del índice 1x (%)")
ax.set_ylabel("Rendimiento anual del fondo 3x (%)")
ax.legend(fontsize=8.5, loc="upper left")
save(fig, "ch03_2.png")

# Figura 3-3: volatilidad y arrastre por año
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
    label="teoría: −3σ² − 2(tasa+margen) − dif. comisión",
)
ax.scatter(
    vol,
    real,
    color=RED,
    s=22,
    zorder=3,
    label="real, cada año (40)",
)
ax.set_title("Volatilidad y brecha contra 3x (sintético)")
ax.set_xlabel("Volatilidad realizada en el año (%)")
ax.set_ylabel("Brecha (log, puntos)")
ax.legend(fontsize=8.5, loc="lower left")
save(fig, "ch03_3.png")

# Figura 3-4: 3x sobre 3 veces el índice (índice > 2%/año)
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
    label="igual a 3 veces el índice (1.0)",
)
ax.set_xticks([1, 2, 3])
ax.set_xticklabels(
    [
        f"1 año ({len(data[0])})",
        f"5 años ({len(data[1])})",
        f"10 años ({len(data[2])})",
    ]
)
ax.set_title("Rend. 3x ÷ (3 × rend. índice) (sintético)")
ax.set_xlabel("Plazo (índice sobre 2%/año; bigotes 10–90%)")
ax.set_ylabel("Razón")
ax.legend(fontsize=8.5, loc="lower left")
save(fig, "ch03_4.png")

# Figura 3-5: tasa corta y rendimiento a 40 años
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
        label=f"diario {L:g}x",
    )
ax.axhline(
    (P1[-1] ** (1 / m.YEARS) - 1) * 100,
    color=BLUE,
    lw=1.4,
    label="índice 1x",
)
ax.axhline(0, color="black", lw=0.5)
ax.set_title("Tasa corta y rendimiento a 40 años (sintético)")
ax.set_xlabel("Tasa corta (% anual)")
ax.set_ylabel("Rendimiento anual a 40 años (%)")
ax.legend(fontsize=8.5, loc="lower left")
save(fig, "ch03_5.png")
print("ok", d)
