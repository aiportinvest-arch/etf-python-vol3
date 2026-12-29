"""Capítulo 8: rendimiento de un mes de un bono a la par construido con un
solo rendimiento de mercado (par) y tres recorridos de rendimiento.

Solo biblioteca estándar. Las secciones 1-5 usan recorridos fijados a
mano, sin números aleatorios. Todos los plazos comparten un rendimiento
(curva plana), así que queda solo el efecto del plazo. La sección 6
sigue la regla de eventos del cycles_us original y la 7 las tres
medidas de stock_bond con datos sintéticos (semilla 8).
Argumentos: python ch08_try.py [rendimientos finales de los escenarios
de recorte, separados por comas]  (por omisión 3.5,4.5,5.0)
"""

import calendar
import datetime as dt
import math
import random
import sys

FEE = 0.001
ENDS = (
    [float(x) for x in sys.argv[1].split(",")]
    if len(sys.argv) > 1
    else [3.5, 4.5, 5.0]
)


# ---- 1. par original: comprar un bono con el cupón del mes anterior
def par(y, M, fee=FEE):
    """y: rendimientos de fin de mes (decimal). El elemento t es el
    rendimiento de comprar en t-1 y vender en t (el primero es None)."""
    out = [None]
    n = 2 * (M - 1 / 12)  # semestres tras un mes
    for t in range(1, len(y)):
        c, yt = y[t - 1], y[t]
        p = c / yt * (1 - (1 + yt / 2) ** (-n)) + (1 + yt / 2) ** (
            -n
        )
        out.append(p - 1 + c / 12 - fee / 12)
    return out


def cash(y):
    """Efectivo: interés del mes fijado el mes anterior (shift(1))."""
    return [None] + [
        (1 + y[t - 1]) ** (1 / 12) - 1 for t in range(1, len(y))
    ]


def mod_duration(y, M):
    """Duración modificada (años) de un bono a la par."""
    return (1 - (1 + y / 2) ** (-2 * M)) / y


def cum(rs):
    v = 1.0
    for r in rs:
        v *= 1 + r
    return v - 1


def path_stats(rs, horizon=80):
    """Caída máxima y mes en que se recupera el valor inicial (1)."""
    v, peak, mdd, below, back = 1.0, 1.0, 0.0, False, None
    for t, r in enumerate(rs[:horizon], start=1):
        v *= 1 + r
        peak = max(peak, v)
        mdd = min(mdd, v / peak - 1)
        if v < 1:
            below = True
        elif below and back is None:
            back = t
    return mdd, below, back


# ---- 6. regla de cycles_us: 0.5 pp bajo el máximo de 12 meses, >730 días
def month_end(year, month):
    return dt.date(year, month, calendar.monthrange(year, month)[1])


def add_months(year, month, k):
    m = year * 12 + (month - 1) + k
    return m // 12, m % 12 + 1


def cycles(ff, dates, gap_days=730, step=0.5):
    ev = {"cut": [], "hike": []}
    for t in range(12, len(ff)):
        win = ff[t - 12 : t]
        d = dates[t]
        if ff[t] <= max(win) - step and all(
            (d - x).days > gap_days for x in ev["cut"]
        ):
            ev["cut"].append(d)
        if ff[t] >= min(win) + step and all(
            (d - x).days > gap_days for x in ev["hike"]
        ):
            ev["hike"].append(d)
    return ev


# ---- 7. tres medidas de stock_bond con datos sintéticos --------------
def corr(a, b):
    ma, mb = sum(a) / len(a), sum(b) / len(b)
    sab = sum((x - ma) * (y - mb) for x, y in zip(a, b))
    sa = math.sqrt(sum((x - ma) ** 2 for x in a))
    sb = math.sqrt(sum((y - mb) ** 2 for y in b))
    return sab / (sa * sb)


def make_stock_bond(seed=8, years=60, hi_years=range(15, 35)):
    """Años de inflación alta (hi_years): el alza del rendimiento baja
    las acciones. Si no, al revés (refugio)."""
    rng = random.Random(seed)
    y, eq, hi_flag = [0.04], [], []
    for t in range(years * 12):
        hi = (t // 12) in hi_years
        z1, z2 = rng.gauss(0, 1), rng.gauss(0, 1)
        rho = (
            -0.5 if hi else 0.35
        )  # correlación choque-cambio de rendimiento
        sd_y = 0.0035 if hi else 0.0018
        dy = sd_y * z1
        zs = rho * z1 + math.sqrt(1 - rho**2) * z2
        y.append(
            min(
                max(
                    y[-1] + dy + (0.0004 if hi else -0.0001), 0.005
                ),
                0.15,
            )
        )
        eq.append(0.0075 + 0.042 * zs)
        hi_flag.append(hi)
    bd = par(y, 10)[1:]
    return eq, bd, hi_flag, y


def stock_bond(eq, bd, hi_flag):
    n = len(eq)
    roll = [
        corr(eq[t - 36 : t], bd[t - 36 : t])
        for t in range(36, n + 1)
    ]
    cut = sorted(eq)[int(0.1 * n)]
    worst = [i for i in range(n) if eq[i] <= cut]
    yrs = n // 12
    both, both_hi, both_lo, n_hi = [], 0, 0, 0
    for k in range(yrs):
        e = cum(eq[k * 12 : (k + 1) * 12])
        b = cum(bd[k * 12 : (k + 1) * 12])
        flag = e < 0 and b < 0
        both.append(flag)
        if hi_flag[k * 12]:
            n_hi += 1
            both_hi += flag
        else:
            both_lo += flag
    return {
        "corr_full": corr(eq, bd),
        "roll": roll,
        "share_pos": sum(r > 0 for r in roll) / len(roll),
        "bd_in_worst": sum(bd[i] for i in worst) / len(worst),
        "eq_in_worst": sum(eq[i] for i in worst) / len(worst),
        "years": yrs,
        "both_years": [k for k in range(yrs) if both[k]],
        "n_hi": n_hi,
        "share_hi": both_hi / n_hi,
        "share_lo": both_lo / (yrs - n_hi),
    }


def linear(a, b, n):
    return [a + (b - a) * i / n for i in range(n + 1)]


def main():
    sys.stdout.reconfigure(
        encoding="utf-8"
    )  # salida en UTF-8
    print(
        f"Ajustes: comisión {FEE:.1%}/año, curva plana,\n"
        f"rendimientos finales de los escenarios de recorte {ENDS}"
    )
    print()

    print(
        "[Tabla 1] El rendimiento se mueve 1 pp en un mes | plazo |\n"
        "2%->3% | 3%->2% | ganancia al bajar / pérdida al subir"
    )
    for M in (3, 10, 30):
        up = par([0.02, 0.03], M)[1]
        dn = par([0.03, 0.02], M)[1]
        print(
            f"  {M} años | {up:+.1%} | {dn:+.1%} | {abs(dn / up):.2f}x"
        )
    print()

    print(
        "[Tabla 2] Aproximación por duración vs fórmula (30 años, 3%,\n"
        "sin comisión) | cambio | fórmula | aprox.(-D x dy + c/12) |\n"
        "error de la aproximación"
    )
    D = mod_duration(0.03, 30)
    print(
        f"  Duración modificada D = {D:.2f} años (al 3%),\n"
        f"  3 años {mod_duration(0.03, 3):.2f}, 10 años {mod_duration(0.03, 10):.2f}"
    )
    for dy in (-0.02, -0.01, -0.0025, 0.0025, 0.01, 0.02):
        exact = par([0.03, 0.03 + dy], 30, fee=0)[1]
        approx = -D * dy + 0.03 / 12
        print(
            f"  {dy * 100:+.2f} pp | {exact:+.2%} | {approx:+.2%} | {(exact - approx) * 100:+.2f} pp"
        )
    print()

    # imita 2020-2023: 12 meses en 0.7%, sube a 4.5% en 24, luego 4.5%
    y = [0.007] * 12 + linear(0.007, 0.045, 24)[1:] + [0.045] * 60
    print(
        f"[Tabla 3] Rendimiento de 0.7% a 4.5% en 2 años ({len(y) - 1} meses) |\n"
        "plazo | acumulado a 4 años | caída máx. mientras tanto |\n"
        "recupera el valor inicial (dentro de 80 meses)"
    )
    for M in (3, 10, 30, "Efectivo"):
        rs = (cash(y) if M == "Efectivo" else par(y, M))[1:]
        mdd, below, back = path_stats(rs)
        rec = (
            "nunca cae"
            if not below
            else (f"mes {back}" if back else "no")
        )
        lab = M if M == "Efectivo" else f"{M} años"
        print(f"  {lab} | {cum(rs[:48]):+.1%} | {mdd:.1%} | {rec}")
    print()

    print(
        "[Tabla 4] 12 meses tras el primer recorte (desde 4.5%, recta) |\n"
        "rend. final | 3 años | 10 años | 30 años | 10-3 | efectivo"
    )
    for end in ENDS:
        yy = linear(0.045, end / 100, 12)
        r3, r10, r30 = (cum(par(yy, M)[1:]) for M in (3, 10, 30))
        cs = cum(cash(yy)[1:])
        print(
            f"  4.5% -> {end:.1f}% | {r3:+.1%} | {r10:+.1%} | {r30:+.1%} | {(r10 - r3) * 100:+.1f} pp | {cs:+.1%}"
        )
    print()

    print(
        "[Tabla 5] Regla de eventos (cycles_us), recorrido a mano | fechas"
    )
    ff, dates = [], []
    yr, mo = 2017, 1
    plan = (
        [1.0] * 12
        + linear(1.0, 2.5, 12)[1:]
        + [2.5] * 6
        + linear(2.5, 1.5, 6)[1:]
        + [1.5] * 12
        + linear(1.5, 0.25, 3)[1:]
        + [0.25] * 18
        + linear(0.25, 5.25, 16)[1:]
        + [5.25] * 14
        + linear(5.25, 4.25, 8)[1:]
        + [4.25] * 8
    )
    for k, v in enumerate(plan):
        yy_, mm_ = add_months(yr, mo, k)
        dates.append(month_end(yy_, mm_))
        ff.append(v)
    ev = cycles(ff, dates)
    print(
        f"  Recorrido {dates[0]:%Y-%m} a {dates[-1]:%Y-%m}, {len(ff)} meses"
    )
    print("  Recortes: " + ", ".join(f"{d:%Y-%m}" for d in ev["cut"]))
    print("  Alzas:    " + ", ".join(f"{d:%Y-%m}" for d in ev["hike"]))
    a, b, c_ = (
        month_end(2019, 1),
        month_end(2021, 1),
        month_end(2023, 1),
    )
    print(
        f"  Días en 24 meses: {a} a {b} = {(b - a).days} días,\n"
        f"  {b} a {c_} = {(c_ - b).days} días (regla: más de 730)"
    )
    print()

    eq, bd, hi_flag, yv = make_stock_bond()
    s = stock_bond(eq, bd, hi_flag)
    print(
        "[Tabla 6] Acciones y bono a 10 años (sintético, semilla 8, años\n"
        "15-34 de 60 con inflación alta) | valor"
    )
    print(
        f"  Correlación mensual de todo el periodo | {s['corr_full']:+.2f}"
    )
    print(
        f"  Correlación móvil de 36 meses positiva | {s['share_pos']:.1%}"
    )
    hi_roll = [
        r for t, r in enumerate(s["roll"]) if hi_flag[t + 35]
    ]
    lo_roll = [
        r for t, r in enumerate(s["roll"]) if not hi_flag[t + 35]
    ]
    print(
        f"  de ello, inflación alta / baja | {sum(r > 0 for r in hi_roll) / len(hi_roll):.1%} / {sum(r > 0 for r in lo_roll) / len(lo_roll):.1%}"
    )
    print(
        f"  Peor 10% de meses de acciones: acciones | {s['eq_in_worst']:+.2%},\n"
        f"    bonos {s['bd_in_worst']:+.2%}"
    )
    print(
        f"  Años con los dos en negativo | {len(s['both_years'])}/{s['years']}\n"
        f"    (año n.º {', '.join(str(k) for k in s['both_years'])})"
    )
    print(
        f"  Proporción en {s['n_hi']} años de inflación alta / {s['years'] - s['n_hi']} otros |\n"
        f"    {s['share_hi']:.1%} / {s['share_lo']:.1%}"
    )


if __name__ == "__main__":
    main()
