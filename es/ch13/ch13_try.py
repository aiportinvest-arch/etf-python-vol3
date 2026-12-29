"""Cap. 13: rehacer la tabla de los 5 modelos publicados a partir de
rendimientos mensuales.

Solo biblioteca estándar. No hay datos originales, así que el script
crea rendimientos mensuales sintéticos en wones para cuatro tramos
(acciones de EE. UU. en wones, acciones coreanas, bono del gobierno a
10 años, depósito) para 2001-01..2026-08 (308 meses) y rendimientos
sintéticos en dólares para 1934-02..2026-08 (1,111 meses). Una función
por columna de la tabla del sitio (caída máxima, tiempo de
recuperación, peores 12 meses, 10% más bajo de los rendimientos a 12
meses, anualizado a 10 años 10/50/90%) y luego comprobaciones
aritméticas entre los valores impresos en el sitio ([valor del sitio]).
Argumentos: python ch13_try.py [rebalanceo annual|monthly|none]
            [trayectorias bootstrap]   (por defecto: annual 2000)
"""
import math
import random
import sys

sys.stdout.reconfigure(encoding="utf-8")

REBAL = sys.argv[1] if len(sys.argv) > 1 else "annual"
NPATH = int(sys.argv[2]) if len(sys.argv) > 2 else 2000
SEED = 20260923
FEE = [0.001, 0.001, 0.001, 0.0]            # comisión anual por tramo (FEE, cap. 12)
COST = 0.001                                # costo de operar por unidad movida
MODELS = {          # 5 modelos + 2 filas (EE. UU., Corea, bono, depósito)
    "M1": ("Conservador", [0.15, 0.05, 0.60, 0.20]),
    "M2": ("Moderadamente conservador", [0.25, 0.10, 0.55, 0.10]),
    "M3": ("Equilibrado", [0.35, 0.15, 0.50, 0.00]),
    "M4": ("Crecimiento", [0.50, 0.20, 0.30, 0.00]),
    "M5": ("Todo acciones", [0.70, 0.30, 0.00, 0.00]),
    "B60": ("Referencia 60/40", [0.42, 0.18, 0.40, 0.00]),
    "R0": ("Depósito", [0.00, 0.00, 0.00, 1.00]),
}
# pantalla de modelos publicados, versión en wones (2026-12-18)
SITE = {  # caída won, caída dólar, recup. (meses), peor 12, 10% bajo, 10 años
    "M1": (-9.4, -14.1, 23, -7.8, 1.4, (4.2, 6.2, 6.9)),
    "M2": (-11.1, -17.5, 23, -10.0, 1.7, (5.8, 7.0, 7.7)),
    "M3": (-12.9, -25.4, 23, -12.4, 0.6, (7.1, 7.8, 8.8)),
    "M4": (-19.5, -35.8, 23, -17.1, -2.1, (7.6, 8.8, 10.4)),
    "M5": (-33.5, -51.0, 41, -32.0, -4.8, (7.5, 10.0, 13.3)),
}


# ---- 1. rendimientos mensuales sintéticos --------------------------------
def month_index(y, m, y0=2001, m0=1):
    return (y - y0) * 12 + (m - m0)


# meses de crisis, muestra en wones: (año, mes, EE. UU., Corea, bono)
KRW_SHOCKS = [(2002, 6, -0.06, -0.10, 0.004), (2002, 9, -0.07, -0.09, 0.006),
              (2008, 9, -0.04, -0.09, 0.008), (2008, 10, -0.06, -0.20, 0.012), (2008, 11, -0.03, -0.05, 0.010),
              (2020, 2, -0.05, -0.07, 0.004), (2020, 3, -0.09, -0.12, 0.002),
              (2022, 2, -0.02, -0.03, -0.012), (2022, 4, -0.04, -0.04, -0.015), (2022, 6, -0.05, -0.12, -0.014),
              (2022, 9, -0.05, -0.12, -0.020)]


def make_krw(seed=SEED, T=308):
    """Cuatro tramos en wones: acciones de EE. UU. (en wones), acciones
    coreanas, bono a 10 años y depósito. Los meses de crisis reciben
    los choques fijos."""
    rng = random.Random(seed)
    shock = {month_index(y, m): (a, b, c) for y, m, a, b, c in KRW_SHOCKS}
    X = []
    for t in range(T):
        z = rng.gauss(0, 1)
        us = 0.0105 + 0.036 * z    # en wones: el cambio compensa parte
        kr = 0.0112 + 0.055 * (0.6 * z + 0.8 * rng.gauss(0, 1))
        bd = 0.0040 + 0.011 * rng.gauss(0, 1) - 0.04 * 0.036 * z
        cash = 0.0024 + 0.0004 * math.sin(2 * math.pi * t / 120)
        if t in shock:
            a, b, c = shock[t]
            us, kr, bd = us + a, kr + b, bd + c
        X.append([us, kr, bd, cash])
    return X


def make_usd(seed=SEED + 1, T=1111):
    """Muestra larga en dólares (desde 1934-02): las acciones de EE. UU.
    llenan también el tramo coreano (el mismo sustituto de la línea 91
    del cap. 12)."""
    rng = random.Random(seed)
    X = []
    for t in range(T):
        z = rng.gauss(0, 1)
        eq = 0.0080 + 0.045 * z
        if rng.random() < 0.012:                 # raro mes de gran caída
            eq += rng.gauss(-0.11, 0.04)
        bd = 0.0035 + 0.018 * rng.gauss(0, 1) - 0.05 * 0.045 * z
        cash = 0.0028
        X.append([eq, eq, bd, cash])
    return X


# ---- 2. aplicar ponderaciones fijas --------------------------------------
def run(X, w0, rebal=REBAL, start_month=1):
    """Vuelve al objetivo cada diciembre (o cada mes, o nunca). Comisiones
    por tramo y mes; costo de operar sobre el peso movido."""
    w = list(w0)
    out = []
    for t, x in enumerate(X):
        g = [x[j] - FEE[j] / 12 for j in range(4)]
        rp = sum(w[j] * g[j] for j in range(4))
        w = [w[j] * (1 + g[j]) / (1 + rp) for j in range(4)]
        month = (start_month - 1 + t) % 12 + 1
        cost = 0.0
        if (rebal == "annual" and month == 12) or rebal == "monthly":
            to = sum(abs(w0[j] - w[j]) for j in range(4))
            cost = COST * to
            w = list(w0)
        out.append((1 + rp) * (1 - cost) - 1)
    return out


# ---- 3. la tabla, columna por columna ------------------------------------
def level(r):
    v, out = 1.0, []
    for x in r:
        v *= 1 + x
        out.append(v)
    return out


def max_drawdown(r):
    """Mayor caída desde el máximo previo; también los meses del máximo y
    del mínimo."""
    peak, peak_t, mdd, at = 1.0, -1, 0.0, (-1, -1)
    for t, v in enumerate(level(r)):
        if v > peak:
            peak, peak_t = v, t
        dd = v / peak - 1
        if dd < mdd:
            mdd, at = dd, (peak_t, t)
    return mdd, at


def recovery(r):
    """Tres definiciones de tiempo de recuperación: (a) del máximo de la
    mayor caída a la recuperación, (b) del mínimo a la recuperación,
    (c) el periodo más largo bajo el agua. Si aún no se ha recuperado,
    cuenta hasta el fin de la muestra y lo marca con '+'."""
    lv = [1.0] + level(r)
    mdd, (p, q) = max_drawdown(r)
    p, q = p + 1, q + 1             # lv empieza en 1.0: correr uno
    rec = next((t for t in range(q, len(lv)) if lv[t] >= lv[p]), None)
    a = (rec - p, True) if rec is not None else (len(lv) - 1 - p, False)
    b = (rec - q, True) if rec is not None else (len(lv) - 1 - q, False)
    longest, cur, peak = 0, 0, lv[0]
    for v in lv[1:]:
        if v >= peak:
            peak, cur = v, 0
        else:
            cur += 1
            longest = max(longest, cur)
    return a, b, longest


def rolling(r, n):
    """Rendimiento acumulado de cada ventana superpuesta de n meses."""
    lv = [1.0] + level(r)
    return [lv[t + n] / lv[t] - 1 for t in range(len(lv) - n)]


def pct(xs, q):
    """Cuantil por interpolación lineal (el predeterminado de numpy)."""
    s = sorted(xs)
    k = (len(s) - 1) * q / 100
    f = math.floor(k)
    c = min(f + 1, len(s) - 1)
    return s[f] + (s[c] - s[f]) * (k - f)


def ten_year_overlap(r):
    """Anualiza cada ventana superpuesta de 120 meses; luego 10/50/90%."""
    ann = [(1 + x) ** (1 / 10) - 1 for x in rolling(r, 120)]
    return [pct(ann, q) for q in (10, 50, 90)], len(ann)


def boot_paths(T, n, L=120, mean_block=12, seed=SEED):
    """Bootstrap estacionario (bloque medio de 12 meses), como la rejilla
    del sitio del cap. 12: cada mes salta a un nuevo inicio con
    probabilidad 1/12."""
    rng = random.Random(seed)
    paths = []
    for _ in range(n):
        i = rng.randrange(T)
        idx = [i]
        for _ in range(L - 1):
            i = rng.randrange(T) if rng.random() < 1 / mean_block else (i + 1) % T
            idx.append(i)
        paths.append(idx)
    return paths


def ten_year_boot(r, paths):
    ann = []
    for idx in paths:
        v = 1.0
        for i in idx:
            v *= 1 + r[i]
        ann.append(v ** (1 / 10) - 1)
    return [pct(ann, q) for q in (10, 50, 90)]


def ann_return(r):
    return level(r)[-1] ** (12 / len(r)) - 1


# ---- 4. ejecutar ----------------------------------------------------------
def table(X, paths, start_month):
    rows = {}
    for k, (name, w) in MODELS.items():
        r = run(X, w, start_month=start_month)
        mdd, _ = max_drawdown(r)
        rec = recovery(r)
        r12 = rolling(r, 12)
        ov, nwin = ten_year_overlap(r)
        bt = ten_year_boot(r, paths) if paths else None
        rows[k] = dict(name=name, ann=ann_return(r), mdd=mdd, rec=rec, worst12=min(r12), p10_12=pct(r12, 10),
                       ov=ov, nwin=nwin, bt=bt, r=r)
    return rows


def f(x, d=1):
    return f"{100 * x:.{d}f}%"


def main():
    XK, XU = make_krw(), make_usd()
    paths = boot_paths(len(XK), NPATH)
    K = table(XK, paths, start_month=1)
    U = table(XU, None, start_month=2)
    print(f"Ajustes: rebalanceo {REBAL}, comisión anual por tramo {FEE}, "
          f"costo {COST}, wones {len(XK)} meses (2001-01~2026-08), dólares "
          f"{len(XU)} meses (1934-02~2026-08), bootstrap {NPATH} "
          f"trayectorias x 120 meses, semilla {SEED}")
    print("\n[sintético] rendimiento anual por tramo: " + ", ".join(
        f"{n} {f(ann_return([x[j] for x in XK]))}"
        for j, n in enumerate(["acc. EE. UU. (won)", "acc. coreanas",
                               "bono 10 años", "depósito"])))

    print("\nTabla 1. Tabla de modelos con datos sintéticos en wones "
          "(nuestra corrida)")
    print("modelo | rend. | caída(won) | caída(dólar) | usada (más profunda)"
          " | recup.(a) | recup.(b) | máx. bajo el agua | peor 12m | "
          "10% bajo 12m")
    for k in MODELS:
        a, u = K[k], U[k]
        deeper = min(a["mdd"], u["mdd"])
        (ra, oka), (rb, okb), lg = a["rec"]
        print(f"{k} {a['name']} | {f(a['ann'])} | {f(a['mdd'])} | "
              f"{f(u['mdd'])} | {f(deeper)} | "
              f"{ra}{'' if oka else '+'} m | {rb}{'' if okb else '+'} m | "
              f"{lg} m | {f(a['worst12'])} | {f(a['p10_12'])}")

    print("\nTabla 2. Anualizado a 10 años 10/50/90%, dos métodos "
          "(nuestra corrida)")
    print("modelo | ventanas superpuestas de 120 meses (número) | bootstrap "
          "estacionario | ancho 90%-10% (ventanas / boot)")
    for k in MODELS:
        a = K[k]
        ov, bt = a["ov"], a["bt"]
        print(f"{k} | {f(ov[0])} / {f(ov[1])} / {f(ov[2])} ({a['nwin']}) | "
              f"{f(bt[0])} / {f(bt[1])} / {f(bt[2])} | "
              f"{100 * (ov[2] - ov[0]):.1f}pp / "
              f"{100 * (bt[2] - bt[0]):.1f}pp")

    print("\nTabla 3. Orden: ¿crece el riesgo con la parte en acciones?")
    seq = ["M1", "M2", "M3", "M4", "M5"]
    for lab, key in (("caída (won)", lambda k: K[k]["mdd"]),
                     ("caída (dólar)", lambda k: U[k]["mdd"]),
                     ("peor 12m", lambda k: K[k]["worst12"]),
                     ("10% bajo 12m", lambda k: K[k]["p10_12"]),
                     ("10 años 10% (vent.)", lambda k: K[k]["ov"][0]),
                     ("10 años 50% (vent.)", lambda k: K[k]["ov"][1])):
        v = [key(k) for k in seq]
        down = all(v[i] >= v[i + 1] for i in range(4))
        up = all(v[i] <= v[i + 1] for i in range(4))
        print(f"{lab}: " + " ".join(f(x) for x in v) + "  -> "
              + ("baja siempre" if down else
                 "sube siempre" if up else "orden roto"))

    print("\nTabla 4. Aritmética entre valores del sitio "
          "([valor del sitio])")

    for k in seq:
        krw, usd, rec, w12, p10, ty = SITE[k]
    for k in seq:
        krw, usd, rec, w12, p10, ty = SITE[k]
        deeper = min(krw, usd)
        src = "largo plazo dólar" if usd < krw else "muestra won"
        print(f"{k}: won {krw}% · dólar {usd}% -> usada {deeper}% ({src}), "
              f"dólar/won {usd / krw:.2f}, "
              f"ancho 10 años {ty[2] - ty[0]:.1f}pp, peor12 {w12}% vs caída "
              f"won {krw}% (brecha {w12 - krw:+.1f}pp)")
    print("Valores 10% a 10 años: "
          + " ".join(str(SITE[k][5][0]) for k in seq)
          + " (M5 7.5 < M4 7.6: en el extremo bajo, todo acciones queda "
          "debajo de crecimiento)")
    print("10% más bajo a 12 meses: " + " ".join(str(SITE[k][4]) for k in seq)
          + " (M2 1.7 > M1 1.4: los dos primeros están en orden inverso)")
    base, add, years = 10000, 100, 10
    total = base + add * 12 * years
    print(f"Pantalla de metas: KRW {base / 100:,.0f}M iniciales + KRW "
          f"{add / 100:,.0f}M al mes x {12 * years} meses = KRW "
          f"{total / 100:,.0f}M (pantalla: KRW 220M)")
    w = MODELS["M2"][1]
    print(f"Estado de cuenta: KRW 100M x peores 12 meses -10.0% = "
          f"{10000 * (1 - 0.100) / 100:,.0f}M / final en pantalla 89.98M "
          f"(pérdida -10.02M = {-1002 / 10000:.2%})")
    print(f"M2 suma de pesos {sum(w):.2f}, acciones {w[0] + w[1]:.2f} · "
          f"M5 acciones {sum(MODELS['M5'][1][:2]):.2f}")


if __name__ == "__main__":
    main()
