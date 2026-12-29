"""Figuras del capítulo 2: mismos datos sintéticos, con ch02_try."""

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

# Figura 2-1: pago al vencimiento
s1 = np.linspace(85, 115, 200)
fig, ax = plt.subplots(figsize=(6.4, 3.6))
ax.plot(
    s1 - 100,
    s1 - 100,
    color=GRAY,
    lw=1.4,
    ls="--",
    label="solo índice",
)
for mm, col in ((0.0, BLUE), (0.02, OCHRE)):
    K = 100 * (1 + mm)
    prem = m.bs_call(100, K, 1 / 12, math.log1p(m.RF), m.Q, 0.16)
    ax.plot(
        s1 - 100,
        s1 - 100 + prem - np.maximum(s1 - K, 0),
        color=col,
        lw=1.8,
        label=f"call cubierta {mm:.0%} OTM (prima {prem:.2f})",
    )
ax.axhline(0, color="black", lw=0.6)
ax.axvline(0, color="black", lw=0.6)
ax.set_title("Pago a un mes (ejemplo, volatilidad 16%)")
ax.set_xlabel("Cambio del índice al cabo de un mes (inicio = 100)")
ax.set_ylabel("Ganancia o pérdida (sin dividendos)")
ax.legend(fontsize=8.5, loc="upper left")
save(fig, "ch02_1.png")

# Figura 2-2: inflación del VIX en el tiempo
ratio = np.array(vix) / np.array(vol)
fig, ax = plt.subplots(figsize=(6.4, 3.3))
ax.plot(
    ratio,
    color=GRAY,
    lw=0.8,
    label="VIX sintético ÷ volatilidad real",
)
ax.plot(
    [1.25 + m.AMP * math.sin(t / 70) for t in range(m.T)],
    color=BLUE,
    lw=2,
    label="parte lenta de la inflación",
)
ax.axvline(m.CAL, color=RED, ls="--", lw=1.2)
ax.text(
    m.CAL + 5,
    ratio.max() * 0.99,
    "ajuste | prueba",
    color=RED,
    fontsize=9,
    va="top",
)
ax.set_title("La inflación del VIX cambia en el tiempo (sintético)")
ax.set_xlabel("Número de mes")
ax.set_ylabel("Múltiplo de inflación")
ax.legend(fontsize=8.5, loc="lower left")
save(fig, "ch02_2.png")

# Figura 2-3: brechas en la rejilla de k
ks = m.GRID_K
fig, ax = plt.subplots(figsize=(6.4, 3.5))
ax.axhspan(
    -1.5,
    1.5,
    color=GREEN,
    alpha=0.12,
    label="banda ±1.5 puntos",
)
ax.plot(
    ks,
    [cal[k] * 100 for k in ks],
    color=BLUE,
    marker="o",
    label="ajuste (primeros 143 meses)",
)
ax.plot(
    ks,
    [oos[k] * 100 for k in ks],
    color=RED,
    marker="s",
    label="prueba (otros 297 meses)",
)
ax.axvline(k_star, color=OCHRE, ls="--", lw=1.2)
ax.text(
    k_star + 0.005, 6, f"k* = {k_star:.2f}", color=OCHRE, fontsize=9
)
ax.axhline(0, color="black", lw=0.6)
ax.set_title("k ajustado en un tramo falla en otro (sintético)")
ax.set_xlabel("Multiplicador de volatilidad k")
ax.set_ylabel("Sintético − real (puntos al año)")
ax.legend(fontsize=8.5, loc="lower right")
save(fig, "ch02_3.png")

# Figura 2-4: rendimientos mensuales
rows = m.simulate(S, vix, 0.0, 1.0, skew=k_star)
x = np.array([o["r_idx"] for o in rows]) * 100
y = np.array([o["r_cc"] for o in rows]) * 100
fig, ax = plt.subplots(figsize=(6.4, 4.0))
ax.scatter(
    x, y, s=7, color=BLUE, alpha=0.55, label="cada mes (440)"
)
lim = [x.min() - 1, x.max() + 1]
ax.plot(
    lim,
    lim,
    color=GRAY,
    ls="--",
    lw=1,
    label="diagonal (igual al índice)",
)
ax.axhline(0, color="black", lw=0.5)
ax.axvline(0, color="black", lw=0.5)
ax.set_title("Índice vs call cubierta ATM, mensual (sintético)")
ax.set_xlabel("Rendimiento total mensual del índice (%)")
ax.set_ylabel("Rend. total mensual call cubierta (%)")
ax.legend(fontsize=8.5, loc="upper left")
save(fig, "ch02_4.png")

# Figura 2-5: tasa de reparto y rendimiento total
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
    label=f"rend. total del índice {idx:.1f}%",
)
ax.set_title("Más reparto, menos rendimiento total (sintético)")
ax.set_xlabel("Tasa de reparto (% anual, todo repartido)")
ax.set_ylabel("Rendimiento total (% anual)")
ax.legend(fontsize=8.5, loc="upper right")
ax.text(
    0.02,
    0.04,
    "Etiquetas: fuera del dinero / cobertura",
    transform=ax.transAxes,
    fontsize=8.5,
    color=GRAY,
)
save(fig, "ch02_5.png")

# Figura 2-6: capital real, ventana mediana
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
    pa, color=RED, lw=1.6, label="A gasta los repartos"
)
ax.plot(
    pb, color=BLUE, lw=1.6, label="B vende índice por el mismo dinero"
)
ax.plot(pc, color=GREEN, lw=1.6, label="C saca 4% de la suma inicial")
ax.set_title(f"Capital real, 20 años (sintético, inicio {s0})")
ax.set_xlabel("Meses de retiro")
ax.set_ylabel("Capital real (inicio = 1)")
ax.legend(fontsize=8.5, loc="lower left")
save(fig, "ch02_6.png")
print("ok", s0)
