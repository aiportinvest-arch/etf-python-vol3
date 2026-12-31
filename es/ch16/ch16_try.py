"""Capítulo 16, pruébelo: rehacer los cálculos del plan de retiros, la
decisión entre dos, el estado de cuenta, la rejilla 3D y las pantallas
por idioma.

Solo biblioteca estándar. Los datos sintéticos y el bootstrap vienen de
ch15_try.py (capítulo 15).
  1) Cómo encajan el estado de cuenta y la tabla de retiros
  2) Retiros a 30 años: probabilidad de agotarse, 10/50% (sintético)
  3) Rango común de dos personas: el menor en ambos extremos
  4) Interpolación 3D: rectas entre las celdas de 5, 10, 20, 30, 40 años
  5) Cifras de la pantalla en wones y de la edición de EE. UU.
Argumentos: python ch16_try.py [años antes de retirar] [plazo]
            [trayectorias]  (por defecto 10 30 1000)
"""
import math
import os
import random
import sys

sys.stdout.reconfigure(encoding="utf-8")
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "ch15")]
import ch15_try as c  # noqa: E402  (datos, bootstrap, won y pct del cap. 15)

START = int(sys.argv[1]) if len(sys.argv) > 1 else 10
HORIZON = int(sys.argv[2]) if len(sys.argv) > 2 else 30
NP = int(sys.argv[3]) if len(sys.argv) > 3 else 1000
CONTRIB = 0.01

# ---- Valores del sitio [versión en wones, leídos el 2026-12-18] -----------
SITE_DRAW_M2 = {0.03: (0.0, 67100, 94880), 0.04: (0.0, 54050, 79360),
                0.05: (0.0, 41010, 63750)}  # agotado %, 10%, 50% (10,000 KRW)
SITE_DRAW_4 = {"M1": (0.0, 38200, 53840), "M2": (0.0, 54050, 79360), "M3": (0.0, 69700, 112880),
               "M4": (0.0, 81630, 157900), "M5": (0.1, 90390, 248270)}
SITE_3D = {  # plazo: (10%, 50%, 90%) 10,000 KRW sobre 100M, aporte 1%, sin retiros
    "M1": {5: (18360, 20250, 22010), 10: (29660, 33720, 37750), 20: (63340, 75190, 88580), 30: (119970, 147850, 180840), 40: (214980, 275430, 348910)},
    "M2": {5: (18910, 21180, 23570), 10: (31680, 36790, 42470), 20: (72740, 89490, 109490), 30: (149380, 192740, 247290), 40: (292860, 395060, 533470)},
    "M3": {5: (19160, 22120, 25600), 10: (32930, 39970, 48700), 20: (80440, 105840, 139990), 30: (177370, 248490, 352880), 40: (375350, 560770, 849730)},
    "M4": {5: (18930, 23130, 28400), 10: (33340, 43400, 57630), 20: (85840, 124840, 186210), 30: (199790, 319690, 529610), 40: (453250, 798270, 1456150)},
    "M5": {5: (18130, 24690, 33740), 10: (32750, 48980, 75430), 20: (89220, 158900, 296220), 30: (219930, 462950, 1013620), 40: (547520, 1322660, 3346180)}}
SITE_CAGR50 = {"M1": 6.2, "M2": 7.0, "M3": 7.8, "M4": 8.8, "M5": 10.0}
SITE_WORST12 = {"M1": -7.8, "M2": -10.0, "M3": -12.4, "M4": -17.1, "M5": -32.0}
SITE_STMT = (10000, 8998, -1002)            # estado de cuenta: inicio, final, pérdida
SITE_EN = {"M2": (298800, 361900, 436000), "6040": 404900}   # edición de EE. UU., $, inicio $100,000
SITE_EN_CRISIS = {"Puntocom 2000–02": 660, "Crisis 2008": -10561, "COVID 2020": -2087, "Tasas 2022": -14171}
VALLEY_TOP = {-10: 1, -20: 2, -35: 3, -50: 4}   # reason() del cap. 15: caída -> tope


def site_checks():
    print("[1] Estado de cuenta y tabla de retiros (solo valores del sitio)")
    s, e, l = SITE_STMT
    print(f"  estado de cuenta: 100M x (1 {SITE_WORST12['M2']:+.1f}%) = KRW {c.won(s * (1 + SITE_WORST12['M2'] / 100))}")
    print(f"             en pantalla {e / 100:,.2f}M, pérdida {l / 100:,.2f}M → tasa {l / s * 100:.2f}%")
    print("  el mismo estado de cuenta por modelo (peores 12 meses x 100M):")
    print("   " + ", ".join(f"{m} {c.won(10000 * (1 + v / 100))}" for m, v in SITE_WORST12.items()))
    print("  retiros a mano: el saldo mediano a 10 años crece 20 años a r anual")
    print("  (50% de la tabla de modelos) retirando lo mismo cada año")
    print("   mod. tasa    saldo 10a   por año    30a a mano   mediana sitio  razón")
    for m in ("M1", "M2", "M3", "M4", "M5"):
        b10 = SITE_3D[m][10][1] / 10000
        r = SITE_CAGR50[m] / 100
        for rate in ((0.03, 0.04, 0.05) if m == "M2" else (0.04,)):
            a = b10 * rate
            b30 = b10 * (1 + r) ** 20 - a * ((1 + r) ** 20 - 1) / r
            site = (SITE_DRAW_M2 if m == "M2" else SITE_DRAW_4)[rate if m == "M2" else m][2]
            print(f"   {m} {rate*100:.0f}%  {c.won(b10*10000):>11} {c.won(a*10000):>9}"
                  f" {c.won(b30*10000):>12} {c.won(site):>13}  {b30*10000/site:.2f}")


# ---- 2. Simulación de retiros ----------------------------------------------
def draw_path(X, idx, w0, rate, start=START, horizon=HORIZON, contrib=CONTRIB, infl=0.0):
    """Rendimiento mensual → ajuste cada 12 meses → aportar (antes) o
    retirar (después). Retiro = saldo al inicio x tasa, 1/12 al mes.
    infl>0 lo sube cada año."""
    h = list(w0)
    a = 0.0
    for m in range(horizon * 12):
        row = X[idx[m]]
        for j in range(4):
            h[j] *= 1 + row[j] - c.FEE[j] / 12
        if m % 12 == 11:
            tot = sum(h)
            to = sum(abs(h[j] / tot - w0[j]) for j in range(4))
            tot *= 1 - c.COST * to
            h = [tot * w0[j] for j in range(4)]
        if m < start * 12:
            for j in range(4):
                h[j] += contrib * w0[j]
            continue
        if m == start * 12:
            a = sum(h) * rate / 12
        elif infl and (m - start * 12) % 12 == 0:
            a *= 1 + infl
        tot = sum(h)
        if tot <= a:
            return 0.0, True
        h = [v * (1 - a / tot) for v in h]
    return sum(h), False


def draw_table(X, keys, rates, start=START, horizon=HORIZON, n=NP, seed=c.SEED + 7, infl=0.0):
    rng = random.Random(seed)
    idx = c.boot_index(n, horizon * 12, 12, rng)
    out = {}
    for k in keys:
        for r in rates:
            res = [draw_path(X, p, c.MODELS[k][1], r, start, horizon, infl=infl) for p in idx]
            fin = [v for v, _ in res]
            ruin = sum(b for _, b in res) / n * 100
            out[(k, r)] = (ruin, c.pct(fin, 10) * 10000, c.pct(fin, 50) * 10000)
    return out


# ---- 3. Rango común de dos personas ----------------------------------------
def rng_of(valley):
    top = VALLEY_TOP[valley]
    return (max(1, top - 1), top)


def common(r1, r2):
    """Como dice la pantalla: el menor de los dos en ambos extremos."""
    return (min(r1[0], r2[0]), min(r1[1], r2[1]))


def overlap(r1, r2):
    """Alternativa para comparar: solo donde los rangos se cruzan."""
    lo, hi = max(r1[0], r2[0]), min(r1[1], r2[1])
    return (lo, hi) if lo <= hi else None


# ---- 4. Interpolación de la rejilla 3D ---------------------------------------
KNOTS = [0, 5, 10, 20, 30, 40]


def grid_mult(m, q):
    """Múltiplo del monto inicial. El año 0 es 1."""
    return [1.0] + [SITE_3D[m][y][q] / 10000 for y in KNOTS[1:]]


def interp(m, q, year, log=False):
    g = grid_mult(m, q)
    for i in range(len(KNOTS) - 1):
        a, b = KNOTS[i], KNOTS[i + 1]
        if a <= year <= b:
            u = (year - a) / (b - a)
            if log:
                return math.exp(math.log(g[i]) * (1 - u) + math.log(g[i + 1]) * u)
            return g[i] * (1 - u) + g[i + 1] * u
    raise ValueError(year)


def main():
    site_checks()
    X = c.make_history()

    print()
    print(f"[2] Simulación de retiros (datos sintéticos, {NP} trayectorias)")
    print(f"    aportar 1% durante {START} años → retirar monto fijo → año {HORIZON}")
    t = draw_table(X, ["M2"], (0.03, 0.04, 0.05))
    print("  modelo 2     agotado     10% más bajo       mediana 50%  (KRW)")
    for r in (0.03, 0.04, 0.05):
        ru, p10, p50 = t[("M2", r)]
        s = SITE_DRAW_M2[r]
        print(f"   {r*100:.0f}% anual   {ru:6.1f}%   {c.won(p10):>14}   {c.won(p50):>12}")
        print(f"   └ sitio     {s[0]:6.1f}%   {c.won(s[1]):>14}   {c.won(s[2]):>12}")
    t4 = draw_table(X, c.KEYS5, (0.04,))
    print("  4% anual     agotado     10% más bajo       mediana 50%")
    for k in c.KEYS5:
        ru, p10, p50 = t4[(k, 0.04)]
        s = SITE_DRAW_4[k]
        print(f"   {k}          {ru:6.1f}%   {c.won(p10):>14}   {c.won(p50):>12}")
        print(f"   └ sitio     {s[0]:6.1f}%   {c.won(s[1]):>14}   {c.won(s[2]):>12}")

    print()
    print("[3] Rango común de dos personas (pregunta de la caída, 4×4)")
    vs = [-10, -20, -35, -50]
    print("  (izq.: regla de pantalla 'el menor en ambos extremos' | der.: solo cruce)")
    print("  yo \\ otro       " + " ".join(f"{v:>4}%" for v in vs) + "  | " + " ".join(f"{v:>4}%" for v in vs))
    for v1 in vs:
        cells = []
        alt = []
        for v2 in vs:
            lo, hi = common(rng_of(v1), rng_of(v2))
            cells.append(f"{lo}~{hi}" if lo != hi else f"  {lo}  ")
            o = overlap(rng_of(v1), rng_of(v2))
            alt.append("nada" if o is None else (f"{o[0]}~{o[1]}" if o[0] != o[1] else f"{o[0]}"))
        print(f"  {v1:>4}% ({rng_of(v1)[0]}~{rng_of(v1)[1]})    " + " ".join(f"{s.strip():>5}" for s in cells)
              + "  | " + " ".join(f"{a:>5}" for a in alt))
    print("  pantalla: mis celdas 2~3 llenas; la otra persona sigue vacía")

    print()
    print("[4] Interpolación 3D (múltiplos de la tabla 3D del sitio, 100M = 1x)")
    print("  celdas medianas (50%) del modelo 2:")
    print("   " + ", ".join(f"{y}a {v:.3f}" for y, v in zip(KNOTS, grid_mult("M2", 1))))
    print("  plazo    lineal (como la pantalla)  log-lineal    brecha")
    for y in (3, 7, 15, 25, 35):
        a = interp("M2", 1, y)
        b = interp("M2", 1, y, log=True)
        print(f"   {y:>2} a  {a:7.3f}x {c.won(a*10000):>10}   {b:7.3f}x {c.won(b*10000):>10}   {(a/b-1)*100:+5.1f}%")
    print("  crecimiento anual entre celdas (mediana, con aportes, %):")
    print("        5→10a    10→20a   20→30a   30→40a")
    for m in c.KEYS5:
        g = grid_mult(m, 1)
        rates = [((g[i + 1] / g[i]) ** (1 / (KNOTS[i + 1] - KNOTS[i])) - 1) * 100 for i in range(1, len(KNOTS) - 1)]
        print(f"   {m}  " + "  ".join(f"{r:7.1f}" for r in rates))
    print("  90% / 10% en la celda de 40 años:")
    print("   " + ", ".join(f"{m} {SITE_3D[m][40][2]/SITE_3D[m][40][0]:.2f}x" for m in c.KEYS5))

    print()
    print("[5] Pantalla en wones y edición de EE. UU. (modelo 2, 10 años, 1%)")
    ko = [v / 10000 for v in SITE_3D["M2"][10]]
    en = [v / 100000 for v in SITE_EN["M2"]]
    for lab, a, b in zip(("10%", "50%", "90%"), ko, en):
        print(f"   {lab}: won {a:.3f}x   EE. UU. {b:.3f}x   brecha {(b/a-1)*100:+.1f}%")
    print(f"   60/40 mediana: won {41790/10000:.3f}x   EE. UU. {SITE_EN['6040']/100000:.3f}x")
    print("   Edición de EE. UU., crisis (sobre $100,000):")
    print("   " + ", ".join(f"{k} {v:+,}" for k, v in SITE_EN_CRISIS.items()))
    print("   → la edición de EE. UU. tiene su muestra (1990-07~) y sus activos")
    print("     (acciones de EE. UU. e internacionales, Tesoro 10 años, Letras)")


if __name__ == "__main__":
    main()
