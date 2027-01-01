"""Figuras del capítulo 13: los datos sintéticos de ch13_try.py más los
valores que muestra el sitio.
"""
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import logging
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ch13_try as c  # noqa: E402

logging.getLogger("matplotlib.font_manager").setLevel(logging.ERROR)


plt.rcParams.update({"font.family": ["Segoe UI", "DejaVu Sans"], "font.size": 11, "axes.titlesize": 13.5, "axes.titleweight": "bold",
                     "axes.unicode_minus": False, "figure.dpi": 100})
BLUE, GRAY, RED, GREEN, OCHRE = "#1f4e9c", "#6b7280", "#c0392b", "#2e8b57", "#b8860b"
COLS = [GREEN, OCHRE, GRAY, BLUE, RED]
SEQ = ["M1", "M2", "M3", "M4", "M5"]
OUT = os.path.join(HERE, "..", "figs")


def save(fig, n):
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, f"ch13_{n}.png"), dpi=300)
    plt.close(fig)


XK = c.make_krw()
R = {k: c.run(XK, c.MODELS[k][1]) for k in SEQ}
yrs = 2001 + np.arange(1, len(XK) + 1) / 12

# Figura 13-1: trayectorias de valor
fig, ax = plt.subplots(figsize=(6.4, 3.9))
for k, col in zip(SEQ, COLS):
    ax.plot(yrs, c.level(R[k]), color=col, lw=1.5, label=f"{k} {c.MODELS[k][0]}")
for y0, y1 in ((2002.4, 2002.9), (2008.6, 2009.0), (2020.0, 2020.3), (2022.0, 2022.8)):
    ax.axvspan(y0, y1, color=GRAY, alpha=0.15, lw=0)
ax.set_yscale("log")
ax.set_title("Valor de 1 won en los cinco modelos (datos sintéticos)")
ax.set_xlabel("Año")
ax.set_ylabel("Valor (múltiplo, escala log.)")
ax.legend(frameon=False, fontsize=8.5, ncol=2)
ax.grid(alpha=0.3)
save(fig, 1)

# Figura 13-2: caídas
fig, ax = plt.subplots(figsize=(6.4, 3.6))
for k, col in zip(("M1", "M3", "M5"), (GREEN, GRAY, RED)):
    lv = np.array(c.level(R[k]))
    dd = lv / np.maximum.accumulate(lv) - 1
    ax.plot(yrs, 100 * dd, color=col, lw=1.3, label=f"{k} {c.MODELS[k][0]}")
    i = int(np.argmin(dd))
    ax.plot(yrs[i], 100 * dd[i], "o", color=col, ms=5)
    ax.annotate(f"{100 * dd[i]:.1f}%", (yrs[i], 100 * dd[i]), xytext=(6, -4), textcoords="offset points",
                fontsize=9, color=col)
ax.set_title("Caída desde el máximo y tiempo bajo el agua (sintético)", fontsize=12.5)
ax.set_xlabel("Año")
ax.set_ylabel("Desde el máximo (%)")
ax.legend(frameon=False, fontsize=9, loc="lower center", bbox_to_anchor=(0.55, 0.0))
ax.grid(alpha=0.3)
save(fig, 2)

# Figura 13-3: caída máxima del sitio, won y dólar
fig, ax = plt.subplots(figsize=(6.4, 3.8))
x = np.arange(5)
krw = [c.SITE[k][0] for k in SEQ]
usd = [c.SITE[k][1] for k in SEQ]
ax.bar(x - 0.2, krw, 0.38, color=GRAY, label="Muestra en wones 2001-")
ax.bar(x + 0.2, usd, 0.38, color=BLUE, label="Dólar, largo plazo 1934- (más profunda, fija el rango)")
for i in range(5):
    ax.text(x[i] + 0.2, usd[i] - 1.5, f"{usd[i]}", ha="center", va="top", fontsize=8.5, color=BLUE)
    ax.text(x[i] - 0.2, krw[i] - 1.5, f"{krw[i]}", ha="center", va="top", fontsize=8.5, color=GRAY)
for v in (-10, -20, -35, -50):
    ax.axhline(v, color=RED, lw=0.8, ls="--")
    ax.text(5.35, v + 0.6, f"caída {v}%", color=RED, fontsize=8, ha="right")
ax.set_xticks(x, [f"Modelo {i + 1}" for i in range(5)])
ax.set_ylim(-60, 0)
ax.set_xlim(-0.6, 5.4)
ax.set_title("Dos caídas máximas (valores del sitio)")
ax.set_xlabel("Modelo publicado")
ax.set_ylabel("Caída máxima (%)")
ax.legend(frameon=False, fontsize=8.5, loc="lower left")
save(fig, 3)

# Figura 13-4: rango a 10 años, sitio y dos métodos sintéticos
fig, ax = plt.subplots(figsize=(6.4, 3.9))
paths = c.boot_paths(len(XK), 2000)
for i, k in enumerate(SEQ):
    s = c.SITE[k][5]
    ov = [100 * v for v in c.ten_year_overlap(R[k])[0]]
    bt = [100 * v for v in c.ten_year_boot(R[k], paths)]
    for j, (vals, col, lab) in enumerate(((s, BLUE, "Valores del sitio"), (ov, OCHRE, "Sintético: ventanas superpuestas de 120 meses"),
                                          (bt, RED, "Sintético: bootstrap estacionario"))):
        xx = i + (j - 1) * 0.22
        ax.plot([xx, xx], [vals[0], vals[2]], color=col, lw=3, solid_capstyle="butt", label=lab if i == 0 else None)
        ax.plot(xx, vals[1], "o", color="white", mec=col, ms=5)
ax.set_xticks(range(5), [f"Modelo {i + 1}" for i in range(5)])
ax.set_title("Anualizado a 10 años: rango 10-90% y mediana")
ax.set_xlabel("Modelo publicado (barra = 10% a 90%, punto = 50%)")
ax.set_ylabel("Rendimiento anualizado (%)")
ax.legend(frameon=False, fontsize=8.5, loc="upper left")
ax.grid(axis="y", alpha=0.3)
save(fig, 4)

# Figura 13-5: distribución de rendimientos a 12 meses
fig, axs = plt.subplots(1, 3, figsize=(6.4, 3.2), sharey=True)
for ax, k, col in zip(axs, ("M1", "M3", "M5"), (GREEN, GRAY, RED)):
    r12 = 100 * np.array(c.rolling(R[k], 12))
    ax.hist(r12, bins=24, color=col, alpha=0.75)
    p10, wst = np.percentile(r12, 10), r12.min()
    ax.axvline(p10, color=BLUE, lw=1.2, ls="--")
    ax.axvline(wst, color="black", lw=1.0)
    ax.set_title(k, fontsize=11)
    ax.set_xlabel("Rend. a 12 meses (%)", fontsize=9.5)
    ax.text(0.03, 0.95, f"peor {wst:.1f}\n10% bajo {p10:.1f}", transform=ax.transAxes, va="top", fontsize=8, zorder=6, bbox=dict(fc="white", ec="none", alpha=0.92, pad=1.5))
axs[0].set_ylabel("Ventanas")
fig.suptitle("297 ventanas de 12 meses superpuestas (sintético)", fontsize=13, fontweight="bold")
save(fig, 5)
print("5 figuras guardadas")
