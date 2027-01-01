"""Figuras del capítulo 10, con los datos de ch10_try.py."""

import os
import sys
import statistics

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ch10_try as c  # noqa: E402

plt.rcParams.update(
    {
        "font.size": 11,
        "axes.titlesize": 13.5,
        "axes.titleweight": "bold",
        "axes.unicode_minus": False,
        "figure.dpi": 100,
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
    fig.savefig(os.path.join(OUT, f"ch10_{n}.png"), dpi=300)
    plt.close(fig)


H = c.make_history(10)
runs = {
    k: c.simulate(H, k) for k in ("core", "conviction", "evidence")
}

# Figure 10-1
fig, ax = plt.subplots(figsize=(6.4, 3.8))
for k, col, lab in (
    ("core", GRAY, "Solo núcleo"),
    ("conviction", RED, "Por convicción"),
    ("evidence", BLUE, "Por evidencia"),
):
    v = np.cumprod(1 + np.array(runs[k][0]))
    ax.plot(
        np.arange(1, len(v) + 1) / 12,
        v,
        color=col,
        lw=1.6,
        label=lab, ls=(0, (3, 2)) if k == "core" else "-", zorder=3 if k == "core" else 2,
    )
ax.set_yscale("log")
ax.set_title("Valor de $1 (datos sintéticos, semilla 10)")
ax.set_xlabel("Años desde el inicio de la prueba")
ax.set_ylabel("Valor ($, escala log.)")
ax.legend(frameon=False)
ax.grid(alpha=0.3)
save(fig, 1)

# Figure 10-2
cols = [OCHRE, RED, GREEN, BLUE]
names = ["Call cubierta", "3x", "Tema", "Momentum"]
fig, axs = plt.subplots(1, 2, figsize=(6.4, 3.4), sharey=True)
for ax, k, ttl in (
    (axs[0], "conviction", "Por convicción"),
    (axs[1], "evidence", "Por evidencia"),
):
    P = np.array(runs[k][2]) * 100
    x = np.arange(len(P))
    bottom = np.zeros(len(P))
    for j in range(4):
        ax.bar(
            x,
            P[:, j],
            bottom=bottom,
            color=cols[j],
            width=0.85,
            label=names[j],
        )
        bottom += P[:, j]
    ax.set_title(ttl)
    ax.set_xlabel("Año de prueba")
    ax.grid(axis="y", alpha=0.3)
axs[0].set_ylabel("Peso en satélites (%)")
axs[1].legend(frameon=False, fontsize=9, loc="upper right")
fig.suptitle(
    "Peso de satélites por año (sintético, semilla 10)",
    fontsize=13.5,
    fontweight="bold",
)
save(fig, 2)

# Figure 10-3
d_conv, d_ev = [], []
for sd in c.SEEDS:
    Hs = c.make_history(sd)
    cm = [
        0.7 * a + 0.3 * b
        for a, b in zip(
            Hs["core_eq"][c.WARM :], Hs["core_bd"][c.WARM :]
        )
    ]
    base = c.stats(c.simulate(Hs, "core")[0], cm)["ce8"]
    d_conv.append(
        (c.stats(c.simulate(Hs, "conviction")[0], cm)["ce8"] - base)
        * 100
    )
    d_ev.append(
        (c.stats(c.simulate(Hs, "evidence")[0], cm)["ce8"] - base)
        * 100
    )
fig, ax = plt.subplots(figsize=(6.4, 3.4))
seeds = list(c.SEEDS)
ax.scatter(
    seeds, d_conv, color=RED, label="Convicción − núcleo", zorder=3
)
ax.scatter(
    seeds, d_ev, color=BLUE, label="Evidencia − núcleo", zorder=3
)
ax.axhline(0, color=GRAY, lw=1)
ax.set_title("Brecha de CE(γ=8) vs núcleo, 20 historias")
ax.set_xlabel("Semilla aleatoria (historia)")
ax.set_ylabel("Brecha (pp al año)")
ax.legend(
    frameon=False, ncol=2, loc="upper center", bbox_to_anchor=(0.5, -0.2)
)
ax.grid(alpha=0.3)
save(fig, 3)

# Figure 10-4
ws = [0.30, 0.20, 0.10, 0.05, 0.0]
mdd, ce8 = [], []
for w in ws:
    m1, m2 = [], []
    for sd in c.SEEDS:
        Hs = c.make_history(sd)
        cm = [
            0.7 * a + 0.3 * b
            for a, b in zip(
                Hs["core_eq"][c.WARM :], Hs["core_bd"][c.WARM :]
            )
        ]
        s = c.stats(c.simulate(Hs, "conviction", conv_w=w)[0], cm)
        m1.append(s["mdd"])
        m2.append(s["ce8"])
    mdd.append(statistics.mean(m1) * 100)
    ce8.append(statistics.mean(m2) * 100)
fig, ax = plt.subplots(figsize=(6.4, 3.4))
xs = [w * 100 for w in ws]
ax.plot(xs, mdd, "o-", color=RED, label="Caída máxima media")
ax.plot(xs, ce8, "s-", color=BLUE, label="CE(γ=8) medio")
ax.axhline(0, color=GRAY, lw=0.8)
ax.set_title("Reducir la apuesta por convicción (20 historias)")
ax.set_xlabel("Peso del satélite ganador (%)")
ax.set_ylabel("% al año / caída %")
ax.legend(frameon=False)
ax.grid(alpha=0.3)
save(fig, 4)

# Figure 10-5
ts = []
for sd in c.SEEDS:
    Hs = c.make_history(sd)
    cm = [
        0.7 * a + 0.3 * b
        for a, b in zip(Hs["core_eq"], Hs["core_bd"])
    ]
    for t in range(c.WARM, len(cm), 12):
        for s in c.SATS:
            ts.append(
                c.tstat(
                    [Hs[s][k] - cm[k] for k in range(t - 60, t)]
                )
            )
fig, ax = plt.subplots(figsize=(6.4, 3.4))
ax.hist(ts, bins=np.arange(-4, 4.01, 0.25), color=GRAY, alpha=0.8)
for th, lab in ((1, "1/3"), (2, "2/3"), (3, "completo")):
    ax.axvline(th, color=RED, ls="--", lw=1)
    ax.text(
        th + 0.05,
        ax.get_ylim()[1] * 0.9,
        lab,
        color=RED,
        fontsize=9,
    )
share = sum(t >= 1 for t in ts) / len(ts)
ax.set_title(
    f"t de 60 meses en cada decisión ({share:.0%} son 1 o más)"
)
ax.set_xlabel("t de satélite menos núcleo")
ax.set_ylabel("Número de decisiones")
ax.grid(alpha=0.3)
save(fig, 5)
print(
    "share t>=1",
    round(share, 3),
    "t>=2",
    round(sum(t >= 2 for t in ts) / len(ts), 3),
    "t>=3",
    round(sum(t >= 3 for t in ts) / len(ts), 4),
    "n",
    len(ts),
)
print("d_conv", [round(x, 2) for x in d_conv])
print("d_ev", [round(x, 2) for x in d_ev])
print(
    "w",
    ws,
    "mdd",
    [round(x, 1) for x in mdd],
    "ce8",
    [round(x, 2) for x in ce8],
)
