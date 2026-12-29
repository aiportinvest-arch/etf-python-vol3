"""Cap. 14: rehacer en código las preguntas de Inicio fácil con números.

Solo biblioteca estándar. No se vio el código del sitio: se reconstruye
a partir del texto y los números de la pantalla (versión en wones).
  1) Pregunta de la moneda (P3): resolver, con utilidad CRRA, la gamma
     con la que se acepta esa apuesta y se rechaza la siguiente peor.
  2) Pregunta de la caída (P4): usar la más profunda de dos caídas
     máximas, hallar los modelos que aguanta y sumar un nivel abajo.
  3) Línea 'Como referencia': ordenar equivalentes ciertos (CE) con
     rendimientos sintéticos (no se usa para el rango).
  4) Preguntas de conducta (P5, P6): estimar la pérdida de los tramos
     de acciones y marcar choques con la caída (hipótesis nuestra).
Argumentos: python ch14_try.py [ganancia de cara (parte, 0.30)]
            [múltiplo de patrimonio W (por defecto 1)]
"""
import math
import random
import sys

sys.stdout.reconfigure(encoding="utf-8")
GAIN = float(sys.argv[1]) if len(sys.argv) > 1 else 0.30
WEALTH = float(sys.argv[2]) if len(sys.argv) > 2 else 1.0

# ---- valores copiados de la pantalla [valor del sitio] ----------------------
COIN = [("Ninguna", None), ("-10M", 0.10), ("-15M", 0.15), ("-20M", 0.20),
        ("-25M", 0.25)]
SITE_BOUNDS = {"Ninguna": "γ > 6.33", "-10M": "γ 3.30 ~ 6.33",
               "-15M": "γ 1.67 ~ 3.30", "-20M": "γ 0.66 ~ 1.67",
               "-25M": "γ ≤ 0.66"}
GRID = [0.5, 0.66, 1, 1.05, 1.5, 1.67, 2, 2.35, 3, 3.3, 4, 4.57, 5, 6.33,
        6.5, 8, 10]                                     # rejilla de gamma del cap. 12
MDD = {  # modelo: caída máxima % (won 2001~, dólar 1934~)
    1: (-9.4, -14.1), 2: (-11.1, -17.5), 3: (-12.9, -25.4), 4: (-19.5, -35.8), 5: (-33.5, -51.0)}
VALLEYS = [-10, -20, -35, -50]
SITE_RANGE = {-10: "Modelo 1", -20: None, -35: "Modelos 2–3",
              -50: "Modelos 3–4"}                      # None = sin captura
SITE_REF = {8: (3, 2), 2.35: (5, 4), 0.66: (5, 4)}      # gamma: CE 1.º, 2.º
WEIGHTS = {1: [0.15, 0.05, 0.60, 0.20], 2: [0.25, 0.10, 0.55, 0.10], 3: [0.35, 0.15, 0.50, 0.0],
           4: [0.50, 0.20, 0.30, 0.0], 5: [0.70, 0.30, 0.0, 0.0]}
CRISIS_LOW = {"2020 COVID": (-15.2, -19.8),
              "2022 tasas": (-9.3, -23.1)}   # gráfico P5: mínimo mensual
SITE_CRISIS = {"2020 COVID": [-2.4, -5.2, -7.9, -11.8, -17.5],
               "2022 tasas": [-7.7, -10.0, -12.4, -13.9, -16.5]}


# ---- 1. moneda: utilidad CRRA y gamma de indiferencia ------------------------
def u(x, g):
    """Utilidad CRRA. Logarítmica cuando gamma = 1."""
    return math.log(x) if abs(g - 1) < 1e-12 else (x ** (1 - g) - 1) / (1 - g)


def gamble_gain(g, loss, gain=GAIN, w=WEALTH):
    """Utilidad esperada de la apuesta 50/50 menos la de no jugar. Positiva:
    se acepta. La unidad es la apuesta (KRW 100M). CRRA no depende de la
    escala; dividir por el patrimonio w (hoy = 1) evita errores numéricos
    con gamma grande."""
    return 0.5 * u(1 + gain / w, g) + 0.5 * u(1 - loss / w, g) - u(1.0, g)


def indiff_gamma(loss, gain=GAIN, w=WEALTH, lo=0.01, hi=200.0):
    """Bisección: gamma donde la diferencia es cero (es monótona)."""
    if gamble_gain(hi, loss, gain, w) > 0:
        return math.inf
    for _ in range(200):
        m = (lo + hi) / 2
        if gamble_gain(m, loss, gain, w) > 0:
            lo = m
        else:
            hi = m
    return (lo + hi) / 2


def coin_intervals(gain=GAIN, w=WEALTH):
    """Límites (inferior, superior) de cada opción: aceptar esa apuesta
    (gamma < su límite) y rechazar la siguiente peor (gamma > el otro)."""
    b = [indiff_gamma(L, gain, w) for _, L in COIN[1:]]   # pérdida 10,15,20,25%
    out = {"Ninguna": (b[0], math.inf)}
    for i, (name, _) in enumerate(COIN[1:]):
        out[name] = (b[i + 1] if i + 1 < len(b) else 0.0, b[i])
    return out, b


def ce_gamble(g, loss, gain=GAIN, w=WEALTH):
    """Equivalente cierto de la apuesta en unidades de KRW 10,000: el monto
    seguro con la misma utilidad menos el monto que se tiene hoy."""
    eu = 0.5 * u(w + gain, g) + 0.5 * u(w - loss, g)
    x = math.exp(eu) if abs(g - 1) < 1e-12 else (eu * (1 - g) + 1) ** (1 / (1 - g))
    return (x - w) * 10000


# ---- 2. caída: la regla del rango -------------------------------------------
def deeper(m):
    return min(MDD[m])


def valley_range(v, neighbor=True, use="deeper", strict=False):
    """Modelo más alto que aguanta con la caída v (%), más un nivel abajo.
    El modelo 1 siempre queda."""
    pick = {"deeper": deeper, "krw": lambda m: MDD[m][0], "usd": lambda m: MDD[m][1]}[use]
    ok = [m for m in range(1, 6) if (pick(m) > v if strict else pick(m) >= v)]
    top = max(ok) if ok else 1
    lo = max(1, top - 1) if neighbor else top
    return lo, top


def reason(v):
    lo, top = valley_range(v)
    nxt = top + 1
    if nxt > 5:
        return "Caída -> hasta el modelo 5 (ninguno queda fuera)"
    krw, usd = MDD[nxt]
    src = "largo plazo EE. UU. (1934-)" if usd < krw else "muestra won (2001-)"
    return (f"Caída -> hasta el modelo {top}: {src}, caída máxima "
            f"{deeper(nxt)}%, más profunda que su {v}%; fuera desde el {nxt}")


def label(lo, top):
    return f"Modelo {top}" if lo == top else f"Modelos {lo}–{top}"


# ---- 3. línea de referencia: orden de CE con datos sintéticos ----------------
def make_krw(seed=20260923, T=308):
    shocks = [(2002, 6, -0.06, -0.10, 0.004), (2002, 9, -0.07, -0.09, 0.006), (2008, 9, -0.04, -0.09, 0.008),
              (2008, 10, -0.06, -0.20, 0.012), (2008, 11, -0.03, -0.05, 0.010), (2020, 2, -0.05, -0.07, 0.004),
              (2020, 3, -0.09, -0.12, 0.002), (2022, 2, -0.02, -0.03, -0.012), (2022, 4, -0.04, -0.04, -0.015),
              (2022, 6, -0.05, -0.12, -0.014), (2022, 9, -0.05, -0.12, -0.020)]
    sh = {(y - 2001) * 12 + (m - 1): (a, b, c) for y, m, a, b, c in shocks}
    rng = random.Random(seed)
    X = []
    for t in range(T):
        z = rng.gauss(0, 1)
        us = 0.0105 + 0.036 * z
        kr = 0.0112 + 0.055 * (0.6 * z + 0.8 * rng.gauss(0, 1))
        bd = 0.0040 + 0.011 * rng.gauss(0, 1) - 0.04 * 0.036 * z
        cash = 0.0024 + 0.0004 * math.sin(2 * math.pi * t / 120)
        if t in sh:
            a, b, c = sh[t]
            us, kr, bd = us + a, kr + b, bd + c
        X.append([us, kr, bd, cash])
    return X


def run(X, w0, fee=(0.001, 0.001, 0.001, 0.0), cost=0.001):
    w, out = list(w0), []
    for t, x in enumerate(X):
        g = [x[j] - fee[j] / 12 for j in range(4)]
        rp = sum(w[j] * g[j] for j in range(4))
        w = [w[j] * (1 + g[j]) / (1 + rp) for j in range(4)]
        c = 0.0
        if t % 12 == 11:
            c = cost * sum(abs(w0[j] - w[j]) for j in range(4))
            w = list(w0)
        out.append((1 + rp) * (1 - c) - 1)
    return out


def ce(r, g):
    """Misma fórmula que ce del cap. 12: media de potencia anualizada de
    (1+r) mensual."""
    if any(1 + x <= 0 for x in r):
        return -1.0
    if g == 1:
        m = math.exp(sum(math.log(1 + x) for x in r) / len(r))
    else:
        m = (sum((1 + x) ** (1 - g) for x in r) / len(r)) ** (1 / (1 - g))
    return m ** 12 - 1


# ---- ejecutar ----------------------------------------------------------------
def main():
    print(f"Ajustes: cara +KRW {GAIN * 100:,.0f}M, apuesta KRW 100M, "
          f"patrimonio = apuesta x {WEALTH:g}, 50/50, utilidad CRRA")

    print("\nTabla 1. Gamma de indiferencia (aceptar la apuesta = no jugar)")
    ivals, b = coin_intervals()
    for (name, L), g in zip(COIN[1:], b):
        print(f"cruz {name}: γ* = {g:.4f} (redondeada {g:.2f}, "
              f"truncada {math.floor(g * 100) / 100:.2f})")

    print("\nTabla 2. Intervalo de gamma por opción: nuestro y en pantalla")
    for name, _ in COIN:
        lo, hi = ivals[name]
        mine = (f"γ > {lo:.2f}" if hi == math.inf else f"γ ≤ {hi:.2f}" if lo == 0 else f"γ {lo:.2f} ~ {hi:.2f}")
        print(f"{name:>7} | nuestro: {mine:<14} | pantalla: {SITE_BOUNDS[name]}")

    print("\nTabla 3. Gamma representativa por opción (intermedias: media "
          "geométrica de los límites) y la rejilla del cap. 12")
    reps = {}
    for name, _ in COIN:
        lo, hi = ivals[name]
        if hi == math.inf:
            rep, how = 8, "valor en pantalla (sin límite superior)"
        elif lo == 0:
            rep, how = 0.66, "valor en pantalla (sin límite inferior)"
        else:
            rep, how = math.sqrt(lo * hi), "raíz(inferior x superior)"
        reps[name] = rep
        near = min(GRID, key=lambda x: abs(x - rep))
        print(f"{name:>7} | gamma {rep:.3f} ({how}) | punto más cercano "
              f"{near} | brecha {rep - near:+.3f}")

    print("\nTabla 4. CE de las cinco apuestas (millones de KRW) con cada "
          "gamma representativa: + hasta la opción propia, - después")
    print("opción \\ apuesta | " + " | ".join(n for n, _ in COIN[1:]))
    for name, _ in COIN:
        g = reps[name]
        cells = [f"{ce_gamble(g, L) / 100:+,.2f}" for _, L in COIN[1:]]
        print(f"{name:>7} (γ {g:.2f}) | " + " | ".join(cells))

    print("\nTabla 5. Caída -> rango: nuestra regla y la pantalla")
    print("Caída máxima usada (la más profunda): " + ", ".join(
        f"modelo {m} {deeper(m)}%" for m in range(1, 6)))
    for v in VALLEYS:
        lo, top = valley_range(v)
        site = SITE_RANGE[v]
        verdict = ("sin captura (no verificado)" if site is None else
                   ("igual" if site == label(lo, top) else "difiere"))
        print(f"Caída {v}% (100M -> {(100 + v):,.0f}M) | nuestro: "
              f"{label(lo, top)} | pantalla: {site or '-'} | {verdict}")
        print(f"    {reason(v)}")

    print("\nTabla 6. Dónde cambia el rango al ahondar la caída 1pp a la vez")
    prev = None
    for v in range(-5, -61, -1):
        cur = valley_range(v)
        if cur != prev:
            print(f"desde la caída {v}%: {label(*cur)}")
            prev = cur

    print("\nTabla 7. Línea de referencia: dos mayores equivalentes ciertos "
          "con los datos sintéticos en wones del cap. 13 (nuestra corrida)")
    X = make_krw()
    R = {m: run(X, WEIGHTS[m]) for m in range(1, 6)}
    for g in (0.5, 0.66, 1.05, 2.35, 4.57, 8, 10):
        ces = sorted(((ce(R[m], g), m) for m in range(1, 6)), reverse=True)
        (c1, m1), (c2, m2) = ces[0], ces[1]
        site = SITE_REF.get(g)
        stxt = (f" | pantalla: 1.º modelo {site[0]}, 2.º modelo {site[1]}"
                if site else "")
        print(f"γ {g:<5} | 1.º modelo {m1} ({100 * c1:.2f}%) 2.º modelo {m2} "
              f"({100 * c2:.2f}%) brecha {100 * (c1 - c2):.2f}pp{stxt}")

    print("\nTabla 8. Pérdida solo de acciones estimada con los mínimos del "
          "gráfico P5 y los periodos de crisis de la pantalla")
    for k, (us, kr) in CRISIS_LOW.items():
        est = [WEIGHTS[m][0] * us + WEIGHTS[m][1] * kr for m in range(1, 6)]
        print(f"{k} | estimación: " + " ".join(
            f"M{m} {e:.1f}%" for m, e in zip(range(1, 6), est)))
        print(f"{'':>12} | pantalla: " + " ".join(
            f"M{m} {s}%" for m, s in zip(range(1, 6), SITE_CRISIS[k])))

    print("\nTabla 9. Choques entre P6 (-20% en un año) y la caída elegida "
          "(hipótesis nuestra, no es regla del sitio)")
    acts = ["Vender todo", "Vender parte", "Mantener", "Comprar más"]
    print("Caída \\ P6 | " + " | ".join(acts))
    for v in VALLEYS:
        cells = []
        for a in acts:
            sells = a in ("Vender todo", "Vender parte")
            if v <= -20 and a == "Vender todo":
                cells.append("choque")
            elif v <= -35 and sells:
                cells.append("choque")
            else:
                cells.append("-")
        print(f"{v}% | " + " | ".join(cells))


if __name__ == "__main__":
    main()
