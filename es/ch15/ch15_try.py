"""Capítulo 15, pruébelo: rehacer los cálculos de la pantalla de resultado
de Inicio fácil.

Solo biblioteca estándar. Sin red ni lectura de archivos.
  1) Cómo encajan los números de la pantalla: comprobaciones aritméticas
  2) Rendimientos mensuales sintéticos en wones (2001-01~2026-08, 308
     meses) y tres periodos de crisis
  3) Bootstrap estacionario por bloques (bloque medio 12 meses):
     10/50/90% a 10 años con aportaciones
  4) Señal de 10 meses superpuesta (crisis, diferencia de CE)
  5) Construir la frase "Por qué este rango" y compararla con la pantalla
Argumentos: python ch15_try.py [aportación] [bloque] [trayectorias]
            (por defecto 0.01 12 2000)
"""
import math
import random
import sys
import textwrap

sys.stdout.reconfigure(encoding="utf-8")

CONTRIB = float(sys.argv[1]) if len(sys.argv) > 1 else 0.01   # aportación mensual (del inicio)
BLOCK = float(sys.argv[2]) if len(sys.argv) > 2 else 12.0     # bloque medio (meses)
NP = int(sys.argv[3]) if len(sys.argv) > 3 else 2000          # trayectorias
SEED = 20260923                 # SEED del código original del cap. 12
T = 308                         # 2001-01 ~ 2026-08
YEARS = 10
FEE = [0.001, 0.001, 0.001, 0.0]   # comisión anual por tramo (cap. 12)
COST = 0.001                       # costo por unidad movida (cap. 12)
MODELS = {"M1": ("Conservador", [0.15, 0.05, 0.60, 0.20]),
          "M2": ("Moderadamente conservador", [0.25, 0.10, 0.55, 0.10]),
          "M3": ("Equilibrado", [0.35, 0.15, 0.50, 0.0]), "M4": ("Crecimiento", [0.50, 0.20, 0.30, 0.0]),
          "M5": ("Todo acciones", [0.70, 0.30, 0.0, 0.0]),
          "B60": ("Referencia 60/40", [0.42, 0.18, 0.40, 0.0])}
KEYS5 = ["M1", "M2", "M3", "M4", "M5"]

# ---- 1. Valores del sitio [versión en wones, leídos el 2026-12-18] --------
SITE_CRISIS_WON = {"M1": (209, -241, -766), "M2": (-351, -516, -1002), "M3": (-898, -790, -1238),
                   "M4": (-1593, -1178, -1392), "M5": (-2703, -1753, -1648)}  # 10,000 KRW, sobre 100M
SITE_CRISIS_PCT = {"M1": (2.1, -2.4, -7.7), "M2": (-3.5, -5.2, -10.0), "M3": (-9.0, -7.9, -12.4),
                   "M4": (-15.9, -11.8, -13.9), "M5": (-27.0, -17.5, -16.5)}  # tabla de números %
SITE_RANGE = {"M1": (29660, 33720, 37750), "M2": (31680, 36790, 42470), "M3": (32930, 39970, 48700),
              "M4": (33340, 43400, 57630), "M5": (32750, 48980, 75430)}  # resultado 10/50/90, 10,000 KRW
SITE_3D10 = {"M1": (29660, 33720, 37750), "M2": (31680, 36790, 42470), "M3": (32930, 39970, 48700),
             "M4": (33340, 43400, 57630), "M5": (32750, 48980, 75430)}  # tabla 3D, fila de 10 años
SITE_CAGR10 = {"M1": (4.2, 6.2, 6.9), "M2": (5.8, 7.0, 7.7), "M3": (7.1, 7.8, 8.8),
               "M4": (7.6, 8.8, 10.4), "M5": (7.5, 10.0, 13.3)}  # tabla de modelos, anual 10 años
SITE_BELOW = {"M1": 0, "M2": 0, "M3": 0, "M4": 0, "M5": 1}  # terminó bajo lo aportado, %
SITE_6040_MID = 41790
SITE_MDD = {"M1": (-9.4, -14.1), "M2": (-11.1, -17.5), "M3": (-12.9, -25.4), "M4": (-19.5, -35.8), "M5": (-33.5, -51.0)}
SITE_REASON = {
    -10: ("Pregunta de la caída → hasta el modelo 1 — el cálculo de largo plazo "
          "de EE. UU. (1934–) muestra una caída máxima de −17.5%, más profunda que "
          "el −10% que eligió, por eso se excluyen el modelo 2 y los superiores "
          "(se usa la más profunda de las dos)"),
    -35: ("Pregunta de la caída → hasta el modelo 3 — el cálculo de largo plazo "
          "de EE. UU. (1934–) muestra una caída máxima de −35.8%, más profunda que "
          "el −35% que eligió, por eso se excluyen el modelo 4 y los superiores "
          "(se usa la más profunda de las dos)"),
    -50: ("Pregunta de la caída → hasta el modelo 4 — el cálculo de largo plazo "
          "de EE. UU. (1934–) muestra una caída máxima de −51.0%, más profunda que "
          "el −50% que eligió, por eso se excluyen el modelo 5 y los superiores "
          "(se usa la más profunda de las dos)")}
SITE_HEAD = {-10: "Modelo publicado más cercano a sus respuestas: Modelo 1",
             -35: "Rango más cercano a sus respuestas: Modelos 2–3",
             -50: "Rango más cercano a sus respuestas: Modelos 3–4"}


def won(man):
    """Cifra en 10,000 KRW escrita en millones, p. ej. 296.6M (redondeada
    a KRW 100,000)."""
    man = int(round(man / 10.0)) * 10
    if man == 0:
        return "0"
    eok, rest = divmod(abs(man), 10000)
    s = f"{abs(man) / 100:,.1f}M"
    return ("−" if man < 0 else "") + s.strip()


def fv_const(r, c=0.01, months=120):
    """Valor final de 1 inicial más c al mes creciendo r al año
    (aportaciones a fin de mes)."""
    i = (1 + r) ** (1 / 12) - 1
    g = (1 + i) ** months
    return g + c * (g - 1) / i


def implied_rate(target, c=0.01, months=120):
    lo, hi = -0.05, 0.30
    for _ in range(80):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if fv_const(mid, c, months) < target else (lo, mid)
    return (lo + hi) / 2


def site_checks():
    print("[1] Cómo encajan los números de la pantalla (solo valores del sitio)")
    ok = 0
    print("  ganancia/pérdida en crisis / 100M  vs  'Resultado del periodo'")
    for m in KEYS5:
        row = []
        for won_v, pct in zip(SITE_CRISIS_WON[m], SITE_CRISIS_PCT[m]):
            calc = won_v / 10000 * 100
            same = round(calc, 1) == pct
            ok += same
            row.append(f"{calc:+6.2f}→{pct:+5.1f} {'igual' if same else 'distinto'}")
        print(f"   {m} " + " |".join(row))
    print(f"  {ok} de 15 celdas coinciden tras redondear")
    same3d = sum(SITE_RANGE[m] == SITE_3D10[m] for m in KEYS5)
    print(f"  resultado 10/50/90 vs fila de 10 años 3D: {same3d} de 5 modelos iguales")
    paid = 10000 + CONTRIB * 10000 * 120
    print(f"  aportado = 100M + {CONTRIB*100:.1f}% x 120 meses = KRW {won(paid)}"
          f" ({'igual que' if abs(paid-22000) < 1 else 'difiere de'} la pantalla de metas, KRW 220M)")
    print("  r despejada de los montos, 'crecer r al año' (paréntesis: tabla de modelos)")
    print("   modelo  10%          50%          90%       50% / aportado")
    for m in KEYS5:
        r = [implied_rate(v / 10000) * 100 for v in SITE_RANGE[m]]
        print(f"   {m}  " + "  ".join(f"{a:4.1f}({b:4.1f})" for a, b in zip(r, SITE_CAGR10[m]))
              + f"    {SITE_RANGE[m][1]/paid:.2f}x")
    print(f"   60/40 50% KRW {won(SITE_6040_MID)} -> {implied_rate(SITE_6040_MID/10000)*100:.1f}% al año"
          " (tabla de modelos 60/40: 8.4%)")


# ---- 2. Rendimientos sintéticos en wones y periodos de crisis ---------------
def ym(t):
    return f"{2001 + t // 12}-{t % 12 + 1:02d}"


def t_of(y, m):
    return (y - 2001) * 12 + (m - 1)


CRISES = [("Crisis 2008", t_of(2007, 11), t_of(2009, 2)), ("2020 COVID", t_of(2020, 1), t_of(2020, 3)),
          ("Alza tasas 2022", t_of(2022, 1), t_of(2022, 12))]


def make_history(seed=SEED):
    """Rendimientos mensuales sintéticos de cuatro tramos (acciones de
    EE. UU. en wones, coreanas, bono a 10 años, depósito), con choques
    fijos en los periodos de crisis."""
    rng = random.Random(seed)
    X = []
    for t in range(T):
        z1, z2, z3 = rng.gauss(0, 1), rng.gauss(0, 1), rng.gauss(0, 1)
        us = 0.0128 + 0.040 * z1
        kr = 0.0132 + 0.055 * (0.6 * z1 + 0.8 * z2)
        bd = 0.0044 + 0.014 * (-0.15 * z1 + 0.99 * z3)
        cash = 0.0034 - 0.0022 * t / T
        y, m = 2001 + t // 12, t % 12 + 1
        s = 0.3                                           # en crisis: menos ruido y un choque
        if t_of(2002, 4) <= t <= t_of(2002, 9):
            us, kr, bd = -0.025 + s * 0.04 * z1, -0.035 + s * 0.05 * z2, 0.006 + s * 0.01 * z3
        if CRISES[0][1] <= t <= CRISES[0][2]:             # 2008: el won débil amortigua
            us, kr, bd = -0.012 + s * 0.04 * z1, -0.036 + s * 0.05 * z2, 0.0085 + s * 0.01 * z3
        if (y, m) == (2020, 2):
            us, kr, bd = -0.055, -0.065, 0.004
        if (y, m) == (2020, 3):
            us, kr, bd = -0.105, -0.140, -0.002
        if (y, m) in ((2020, 4), (2020, 5)):
            us, kr, bd = 0.07, 0.08, 0.003
        if CRISES[2][1] <= t <= CRISES[2][2]:             # 2022: acciones y bonos caen juntos
            us, kr, bd = -0.011 + s * 0.04 * z1, -0.019 + s * 0.05 * z2, -0.0085 + s * 0.01 * z3
        X.append([max(us, -0.9), max(kr, -0.9), max(bd, -0.9), cash])
    return X


def signals(X):
    """Un tramo de acciones está activo si su índice iguala o supera su
    promedio de 10 meses. El peso del mes t usa datos hasta t-1."""
    lvl = [[1.0], [1.0]]
    for row in X:
        for j in (0, 1):
            lvl[j].append(lvl[j][-1] * (1 + row[j]))
    on = []
    for t in range(len(X)):                               # lvl[j][t] = nivel al fin de t-1
        s = []
        for j in (0, 1):
            if t < 10:
                s.append(True)
            else:
                s.append(lvl[j][t] >= sum(lvl[j][t - 9:t + 1]) / 10)
        on.append(tuple(s))
    return on


def target(w, sig):
    w = list(w)
    if sig is not None:
        for j in (0, 1):
            if not sig[j]:
                w[3] += w[j]
                w[j] = 0.0
    return w


def run_path(X, w0, trend=False):
    """run_path del cap. 12 reescrito: vuelve al objetivo en diciembre y
    cuando cambia la señal, con costo sobre el peso movido."""
    sig = signals(X) if trend else None
    s0 = sig[0] if trend else None
    w = target(w0, s0)
    rets = []
    for t, row in enumerate(X):
        g = [row[j] - FEE[j] / 12 for j in range(4)]
        rp = sum(w[j] * g[j] for j in range(4))
        w = [w[j] * (1 + g[j]) / (1 + rp) for j in range(4)]
        s_new = sig[t + 1] if trend and t + 1 < len(X) else s0
        cost = 0.0
        if t % 12 == 11 or (trend and s_new != s0):
            tgt = target(w0, s_new)
            cost = COST * sum(abs(a - b) for a, b in zip(tgt, w))
            w = tgt
        s0 = s_new
        rets.append((1 + rp) * (1 - cost) - 1)
    return rets


def crisis_stats(r, a, b):
    """Ganancia/pérdida del periodo, caída máxima dentro y meses desde el
    mínimo hasta recuperar el máximo anterior."""
    v, peak, mdd, trough_t, peak_at_trough = 1.0, 1.0, 0.0, a - 1, 1.0
    path = {}
    for t in range(a, b + 1):
        v *= 1 + r[t]
        path[t] = v
        peak = max(peak, v)
        dd = v / peak - 1
        if dd < mdd:
            mdd, trough_t, peak_at_trough = dd, t, peak
    rec = 0
    if mdd < 0:
        w = path[trough_t]
        rec = None
        for t in range(trough_t + 1, len(r)):
            w *= 1 + r[t]
            if w >= peak_at_trough - 1e-12:
                rec = t - trough_t
                break
    return v - 1, mdd, rec


def ce(r, g):
    x = [1 + v for v in r]
    if min(x) <= 0:
        return -1.0
    if g == 1:
        m = math.exp(sum(math.log(v) for v in x) / len(x))
    else:
        m = (sum(v ** (1 - g) for v in x) / len(x)) ** (1 / (1 - g))
    return m ** 12 - 1


# ---- 3. Bootstrap estacionario: rango a 10 años ------------------------------
def boot_index(n, L, block, rng):
    out = []
    for _ in range(n):
        i = rng.randrange(T)
        row = [i]
        for _ in range(L - 1):
            i = rng.randrange(T) if rng.random() < 1 / block else (i + 1) % T
            row.append(i)
        out.append(row)
    return out


def grow(X, idx, w0, contrib, years=YEARS, trend=False, warm=10):
    """Una trayectoria: rendimiento a fin de mes, ajuste cada 12 meses y
    aportación. Con señal, calienta con los primeros `warm` meses."""
    h = list(w0)
    lv = [1.0, 1.0]
    hist = [[], []]
    sig = (True, True)
    if trend:
        for k in idx[:warm]:
            for j in (0, 1):
                lv[j] *= 1 + X[k][j]
                hist[j].append(lv[j])
        sig = tuple(hist[j][-1] >= sum(hist[j][-10:]) / 10 for j in (0, 1))
        idx = idx[warm:]
        h = target(w0, sig)
    for m in range(years * 12):
        row = X[idx[m]]
        for j in range(4):
            h[j] *= 1 + row[j] - FEE[j] / 12
        new = sig
        if trend:
            for j in (0, 1):
                lv[j] *= 1 + row[j]
                hist[j].append(lv[j])
            new = tuple(hist[j][-1] >= sum(hist[j][-10:]) / 10 for j in (0, 1))
        if m % 12 == 11 or new != sig:
            tot = sum(h)
            tgt = target(w0, new)
            to = sum(abs(h[j] / tot - tgt[j]) for j in range(4))
            tot *= 1 - COST * to
            h = [tot * tgt[j] for j in range(4)]
        sig = new
        tgt = target(w0, sig)
        for j in range(4):
            h[j] += contrib * tgt[j]
    return sum(h)


def pct(xs, q):
    s = sorted(xs)
    k = (len(s) - 1) * q / 100
    f = math.floor(k)
    c = min(f + 1, len(s) - 1)
    return s[f] + (s[c] - s[f]) * (k - f)


def range10(X, contrib=CONTRIB, block=BLOCK, n=NP, seed=SEED, years=YEARS, keys=None):
    rng = random.Random(seed + 1)
    trend_on = keys is None
    idx = boot_index(n, years * 12 + 10, block, rng)
    out = {}
    for k in (keys or list(MODELS)):
        fin = [grow(X, p[10:], MODELS[k][1], contrib, years) for p in idx]
        out[k] = fin
    if trend_on:
        out["M5:trend"] = [grow(X, p, MODELS["M5"][1], contrib, years, trend=True) for p in idx]
    return out


# ---- 5. La frase "Por qué este rango" ---------------------------------------
def fmt(x, digits=1):
    return f"{x:.{digits}f}".replace("-", "−")     # la pantalla usa el signo menos U+2212


def reason(valley):
    deep = {i + 1: min(SITE_MDD[m]) for i, m in enumerate(KEYS5)}   # la más profunda de won y dólar
    allowed = [i for i in range(1, 6) if deep[i] >= valley]
    top = max(allowed) if allowed else 1            # el modelo 1 siempre queda
    lo = max(1, top - 1)                             # se muestra un nivel abajo
    head = (f"Modelo publicado más cercano a sus respuestas: Modelo {top}" if lo == top
            else f"Rango más cercano a sus respuestas: Modelos {lo}–{top}")
    nxt = top + 1
    if nxt > 5:
        return head, "Pregunta de la caída → hasta el modelo 5", (lo, top)
    krw, usd = SITE_MDD[KEYS5[nxt - 1]]
    which = "el cálculo de largo plazo de EE. UU. (1934–)" if usd <= krw else "la muestra en wones (2001–)"
    text = (f"Pregunta de la caída → hasta el modelo {top} — {which} muestra una caída máxima de "
            f"{fmt(deep[nxt])}%, más profunda que el {fmt(valley, 0)}% que eligió, por eso se excluyen "
            f"el modelo {nxt} y los superiores (se usa la más profunda de las dos)")
    return head, text, (lo, top)


def main():
    site_checks()
    X = make_history()
    print()
    print(f"[2] Rendimientos sintéticos en wones {ym(0)}~{ym(T-1)} ({T} meses, semilla {SEED})")
    names = ["Acc. EE. UU. (won)", "Acciones coreanas", "Bono a 10 años", "Depósito"]
    for j, nm in enumerate(names):
        col = [row[j] for row in X]
        ann = math.prod(1 + v for v in col) ** (12 / T) - 1
        sd = (sum((v - sum(col) / T) ** 2 for v in col) / (T - 1)) ** 0.5 * math.sqrt(12)
        print(f"  {nm:<18} anual {ann*100:5.1f}%  volatilidad {sd*100:5.1f}%")
    plain = {k: run_path(X, MODELS[k][1]) for k in MODELS}
    trend = {k: run_path(X, MODELS[k][1], trend=True) for k in MODELS}
    print("  periodos de crisis: " + ", ".join(f"{n} {ym(a)}~{ym(b)}" for n, a, b in CRISES))
    print("  Sobre KRW 100M (sintético). Celda: resultado (10,000 KRW), caída %, recup. meses")
    print("        Crisis 2008         2020 COVID         Alza tasas 2022    | sitio (10,000 KRW)")
    for k in list(MODELS):
        cells = []
        for n, a, b in CRISES:
            tot, mdd, rec = crisis_stats(plain[k], a, b)
            cells.append(f"{tot*10000:+6.0f} {mdd*100:5.1f} {('-' if rec is None else rec):>3}")
        site = "/".join(f"{v:+d}" for v in SITE_CRISIS_WON[k]) if k in SITE_CRISIS_WON else ""
        print(f"   {k:<3} " + " | ".join(cells) + f" | {site}")

    print()
    print(f"[3] Rango a 10 años: bootstrap estacionario, bloque medio {BLOCK:g} m, {NP} tray.,"
          f" aporte {CONTRIB*100:g}% al mes")
    res = range10(X)
    paid = 1 + CONTRIB * 120
    print(f"  aportado KRW {won(paid*10000)}")
    print("  modelo (KRW)        10%         50%         90%   bajo aporte")
    for k in list(MODELS) + ["M5:trend"]:
        f = res[k]
        q = [pct(f, p) * 10000 for p in (10, 50, 90)]
        below = sum(v < paid for v in f) / len(f) * 100
        print(f"   {k:<9} {won(q[0]):>11} {won(q[1]):>11} {won(q[2]):>11}   {below:5.1f}%")
        if k in SITE_RANGE:
            print(f"   └ sitio   {won(SITE_RANGE[k][0]):>11} {won(SITE_RANGE[k][1]):>11} {won(SITE_RANGE[k][2]):>11}"
                  f"   {SITE_BELOW[k]:5.1f}%")
    print(f"  sitio 60/40(50%): KRW {won(SITE_6040_MID)}")

    print()
    print("[4] Superponer: siguiendo la señal (una historia sintética)")
    print("        2008 (10k KRW)  2020 (10k KRW)  2022 (10k KRW) | dif. CE(γ=2.35)")
    for k in KEYS5:
        cells = []
        for n, a, b in CRISES:
            p_ = crisis_stats(plain[k], a, b)[0] * 10000
            t_ = crisis_stats(trend[k], a, b)[0] * 10000
            cells.append(f"{p_:+6.0f}→{t_:+6.0f}")
        d = ce(trend[k], 2.35) - ce(plain[k], 2.35)
        print(f"   {k}  " + " |".join(cells) + f" | {d*100:+.2f}%p")
    print("  valores del sitio M5: 2008 −2,703→−552, 2020 −1,753→−643,")
    print("                  2022 −1,648→−1,365 (10,000 KRW), dif. CE −0.16%")
    print("  Dos mayores equivalentes ciertos (pesos fijos, sintético):")
    for g in (0.66, 2.35, 8):
        order = sorted(KEYS5, key=lambda k: -ce(plain[k], g))
        print(f"   γ {g:<4}  1.º {order[0]}  2.º {order[1]}  brecha {(ce(plain[order[0]], g) - ce(plain[order[1]], g))*100:.2f}pp")
    print("  referencia del sitio: γ 0.66 → modelos 5·4, γ 2.35 → 5·4, γ 8 → 3·2")

    print()
    print("[5] La frase 'Por qué este rango'")
    print("    (regla con las caídas del sitio, cotejada palabra por palabra)")
    for v in (-10, -20, -35, -50):
        head, text, rg = reason(v)
        if v in SITE_REASON:
            tag = "mismo texto" if (text == SITE_REASON[v] and head == SITE_HEAD[v]) else "difiere"
        else:
            tag = "sin captura (no verificado)"
        print(f"  caída {fmt(v, 0)}% → rango {rg[0]}~{rg[1]} | {tag}\n    {head}")
        for part in textwrap.wrap(text, 80):
            print(f"    {part}")


if __name__ == "__main__":
    main()
