"""Figuras del capítulo 5: cinco gráficos de ch05_try.py con datos sintéticos.
"""

import os
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ch05_try as m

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
KEYS = ["pre", "A", "B", "C", "D"]
NAMES = [
    "Antes de imp.",
    "A EE. UU.",
    "B Corea",
    "C ISA",
    "D Pensión",
]
COLS = [GRAY, OCHRE, BLUE, GREEN, RED]


def save(fig, n):
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, f"ch05_{n}.png"))
    plt.close(fig)


# Figura 5-1: múltiplo por envase, 500,000 y 1 millón de wones
fig, axes = plt.subplots(1, 2, figsize=(6.4, 3.9), sharey=True)
for ax, C in zip(axes, (500_000, 1_000_000)):
    res = m.all_windows(C)
    bp = ax.boxplot(
        [res[k] for k in KEYS],
        widths=0.6,
        patch_artist=True,
        showfliers=False,
    )
    for patch, c in zip(bp["boxes"], COLS):
        patch.set_facecolor(c)
        patch.set_alpha(0.75)
    for med_line in bp["medians"]:
        med_line.set_color("black")
    ax.set_xticks(range(1, 6), ["Antes", "A", "B", "C", "D"])
    ax.set_title(f"KRW {C:,} al mes", fontsize=12)
    ax.set_xlabel("Envase")
axes[0].set_ylabel("Múltiplo neto a 20 años")
fig.suptitle(
    "Mismo índice, distinto envase: 301 inicios",
    fontweight="bold",
    fontsize=13,
)
save(fig, 1)

# Figura 5-2: diferencia con B (comisión 0.10%), envases y comisiones
base = m.all_windows(500_000)
b = m.med(base["B"])
items = [
    ("D Pensión", m.med(base["D"]) - b, RED),
    ("C ISA", m.med(base["C"]) - b, GREEN),
    ("A EE. UU.", m.med(base["A"]) - b, OCHRE),
]
for fee in (0.0005, 0.003, 0.005):
    items.append(
        (
            f"B comisión {fee:.2%}",
            m.med(m.all_windows(500_000, fee=fee)["B"]) - b,
            BLUE,
        )
    )
items.append(
    (
        "B vender todo junto",
        m.med(m.all_windows(500_000, one_shot=True)["B"]) - b,
        GRAY,
    )
)
fig, ax = plt.subplots(figsize=(6.4, 3.8))
ys = np.arange(len(items))[::-1]
ax.barh(
    ys, [v for _, v, _ in items], color=[c for _, _, c in items]
)
for y, (_, v, _) in zip(ys, items):
    ax.text(
        v + (0.008 if v >= 0 else -0.008),
        y,
        f"{v:+.2f}",
        va="center",
        ha="left" if v >= 0 else "right",
        fontsize=9,
    )
ax.set_yticks(ys, [n for n, _, _ in items])
ax.axvline(0, color="black", lw=0.8)
ax.set_xlim(-0.3, 0.4)
ax.set_xlabel("Múltiplo mediano menos el de B (comisión 0.10%)")
ax.set_title("La cuenta pesa más que la comisión")
save(fig, 2)

# Figura 5-3: primera ventana, valor neto e impuesto (millones de KRW)
pr, cal = m.make_returns()
dv = [m.DIV_YIELD / 12] * m.N_MONTHS
o, tax, refunds, acc = m.run_window(
    pr[: m.WIN], dv[: m.WIN], cal[: m.WIN], 500_000
)
a, ta = m.run_window_A(pr[: m.WIN], dv[: m.WIN], 500_000)
after = [o["pre"], a, o["B"], o["C"], o["D"]]
taxes = [0, ta, tax["B"], tax["C"], tax["D"]]
fig, ax = plt.subplots(figsize=(6.4, 3.8))
x = np.arange(5)
ax.bar(
    x,
    np.array(after) / 1e6,
    color=COLS,
    alpha=0.85,
    label="Valor neto",
)
ax.bar(
    x,
    np.array(taxes) / 1e6,
    bottom=np.array(after) / 1e6,
    color="white",
    edgecolor=RED,
    hatch="///",
    label="Impuesto pagado al final",
)
ax.axhline(o["pre"] / 1e6, color=GRAY, ls="--", lw=1)
ax.axhline(500_000 * m.WIN / 1e6, color="black", lw=0.8)
ax.text(
    4.45,
    500_000 * m.WIN / 1e6 + 2,
    "Aportado: KRW 120 millones",
    ha="right",
    fontsize=9,
    bbox={"fc": "white", "ec": "none", "pad": 1.5},
)
ax.set_xticks(x, NAMES, fontsize=9.5)
ax.set_ylim(100, 225)
ax.set_ylabel("Millones de KRW")
ax.set_title("Primera ventana (1981-05): valor e impuesto")
ax.legend(frameon=False, fontsize=9, loc="upper left")
save(fig, 3)

# Figura 5-4: con más aportación se llena antes el tope de pensión
Cs = [300_000, 500_000, 750_000, 1_000_000, 1_250_000, 1_500_000]
dd, cc, aa = [], [], []
for C in Cs:
    r = m.all_windows(C)
    bb = m.med(r["B"])
    dd.append(m.med(r["D"]) - bb)
    cc.append(m.med(r["C"]) - bb)
    aa.append(m.med(r["A"]) - bb)
fig, ax = plt.subplots(figsize=(6.4, 3.6))
xs = [c / 10_000 for c in Cs]
ax.plot(xs, dd, "o-", color=RED, label="D Pensión - B")
ax.plot(xs, cc, "s-", color=GREEN, label="C ISA - B")
ax.plot(xs, aa, "^-", color=OCHRE, label="A EE. UU. - B")
ax.axvline(75, color=GRAY, ls=":", lw=1)
ax.text(
    76, 0.2, "Tope anual:\nKRW 9 millones", fontsize=9, color=GRAY
)
ax.axhline(0, color="black", lw=0.8)
ax.set_xlabel("Aportación mensual (decenas de miles de KRW)")
ax.set_ylabel("Diferencia de múltiplo mediano")
ax.set_title("Brecha entre envases según la aportación (vs B)")
ax.legend(frameon=False, fontsize=9, loc="center left")
save(fig, 4)

# Figura 5-5: serie sintética de primas
pm = np.array(m.make_premium()) * 100
fig, ax = plt.subplots(figsize=(6.4, 3.3))
ax.plot(range(len(pm)), pm, color=BLUE, lw=0.7)
ax.axhline(0, color="black", lw=0.8)
ma = np.abs(pm).mean()
ax.axhline(
    ma,
    color=RED,
    ls="--",
    lw=1,
    label=f"Media del valor absoluto {ma:.2f}%",
)
ax.axhline(-ma, color=RED, ls="--", lw=1)
ax.set_ylim(-1.6, 1.8)
ax.set_xlabel("Meses (sintéticos)")
ax.set_ylabel("Prima sobre el VL (%)")
ax.set_title("Precio de mercado frente al VL (serie sintética)")
ax.legend(frameon=False, fontsize=9, loc="upper right")
save(fig, 5)
print("5 figuras guardadas")
