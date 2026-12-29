"""Figuras del capítulo 6: cinco gráficos de ch06_try.py con datos sintéticos.
"""

import math
import os
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

import numpy as np
from matplotlib.ticker import FuncFormatter, NullFormatter

PLAIN = FuncFormatter(lambda v, _: f"{v:g}")

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ch06_try as m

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


def save(fig, n):
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, f"ch06_{n}.png"))
    plt.close(fig)


eq, bd, fx = m.make_data()
carry = m.carry_path()
s = m.build(eq, bd, fx, carry)
yrs = np.array([1998 + t / 12 for t in range(m.N)])

# Figura 6-1: valor acumulado, acciones y bonos
fig, axes = plt.subplots(1, 2, figsize=(6.4, 3.6), sharey=False)
for ax, a, nm in zip(
    axes, ("eq", "bd"), ("Acciones de EE. UU.", "Tesoro a 10 años")
):
    for v, col, lab in (
        ("uh", OCHRE, "Sin cobertura"),
        ("h", BLUE, "Con cobertura"),
    ):
        ax.plot(
            yrs,
            np.cumprod([1 + x for x in s[f"{a}_{v}"]]),
            color=col,
            lw=1.4,
            label=lab,
        )
    ax.set_yscale("log")
    ax.yaxis.set_major_formatter(PLAIN)
    ax.yaxis.set_minor_formatter(NullFormatter())
    ax.set_title(nm, fontsize=12)
    ax.set_xlabel("Año (sintético)")
    ax.legend(frameon=False, fontsize=9)
axes[0].set_ylabel("Valor en KRW (inicio = 1, log)")
axes[1].set_yticks([1, 1.5, 2, 2.5, 3])
fig.suptitle(
    "Sin y con cobertura para un inversionista en wones",
    fontweight="bold",
    fontsize=13,
)
save(fig, 1)

# Figura 6-2: acciones y cambio del tipo
fig, ax = plt.subplots(figsize=(6.4, 3.8))
eqa, fxa = np.array(eq) * 100, np.array(fx) * 100
crash = eqa <= -5
ax.scatter(
    eqa[~crash],
    fxa[~crash],
    s=9,
    color=GRAY,
    alpha=0.6,
    label="Mes normal",
)
ax.scatter(
    eqa[crash],
    fxa[crash],
    s=16,
    color=RED,
    label="Acciones abajo 5% o más",
)
k, b = np.polyfit(eqa, fxa, 1)
xx = np.linspace(eqa.min(), eqa.max(), 10)
ax.plot(xx, k * xx + b, color=BLUE, lw=1.4, label=f"Pendiente {k:.2f}")
ax.axhline(0, color="black", lw=0.6)
ax.axvline(0, color="black", lw=0.6)
ax.set_xlabel("Rendimiento mensual de acciones, USD (%)")
ax.set_ylabel("Cambio KRW/USD (%, + = won débil)")
ax.set_title("El won se debilita cuando las acciones caen")
ax.legend(frameon=False, fontsize=9)
save(fig, 2)

# Figura 6-3: carry (bono y costo de la cobertura)
fig, ax = plt.subplots(figsize=(6.4, 3.2))
c = np.array(carry) * 100
ax.fill_between(
    yrs,
    c,
    0,
    where=c >= 0,
    color=GREEN,
    alpha=0.5,
    step="post",
    label="Premio (la cobertura cobra)",
)
ax.fill_between(
    yrs,
    c,
    0,
    where=c < 0,
    color=RED,
    alpha=0.5,
    step="post",
    label="Costo (la cobertura paga)",
)
ax.step(yrs, c, where="post", color="black", lw=1)
ax.axhline(0, color="black", lw=0.6)
ax.set_xlabel("Año (tramos sintéticos)")
ax.set_ylabel("Tipo corto Corea - EE. UU. (pp)")
ax.set_title("La diferencia de tipos fija el valor de cubrir")
ax.legend(frameon=False, fontsize=9)
save(fig, 3)

# Figura 6-4: con menos sin cobertura en 60 meses
fig, ax = plt.subplots(figsize=(6.4, 3.4))
for a, col, nm in (("eq", BLUE, "Acciones"), ("bd", OCHRE, "Bonos")):
    d = np.array(m.roll_diff(s[f"{a}_h"], s[f"{a}_uh"])) * 100
    ax.plot(yrs[59:], d, color=col, lw=1.3, label=nm)
ax.axhline(0, color="black", lw=0.8)
ax.set_xlabel("Año en que termina la ventana (sintético)")
ax.set_ylabel("Con - sin cobertura, anual (pp)")
ax.set_title("En ventanas de 5 años el ganador cambia")
ax.legend(frameon=False, fontsize=9)
save(fig, 4)

# Figura 6-5: volatilidad según el ratio de cobertura
hrs = np.linspace(0, 1, 11)
ev, bv = [], []
for hr in hrs:
    ss = m.build(eq, bd, fx, carry, hedge_ratio=hr)
    ev.append(m.stats(ss["eq_h"])["vol"] * 100)
    bv.append(m.stats(ss["bd_h"])["vol"] * 100)
fig, ax = plt.subplots(figsize=(6.4, 3.4))
ax.plot(hrs, ev, "o-", color=BLUE, label="Acciones")
ax.plot(hrs, bv, "s-", color=OCHRE, label="Bonos")
ax.set_xlabel("Ratio de cobertura (0 = sin, 1 = completa)")
ax.set_ylabel("Volatilidad anual (%)")
ax.set_title("Cobertura y volatilidad: acciones vs bonos")
ax.legend(frameon=False, fontsize=9)
save(fig, 5)
print("5 figuras guardadas")
