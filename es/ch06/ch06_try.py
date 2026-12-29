"""Capítulo 6: con cobertura (H) o sin ella, la elección de un
inversionista en wones.

Reescribe, solo con la biblioteca estándar, el flujo de build (las dos
series), stats (desempeño y equivalente cierto) y period (correlación
cambiaria, meses de crisis, ventanas de 60 meses) de ch06_fx_hedge.py.

Datos sintéticos (semilla 6, 1998-01 a 2026-08, 344 meses):
- rendimientos mensuales en USD de acciones y bonos del Tesoro a 10 años
- cambio del tipo (wones por dólar, + es un won más débil): ligado en
  negativo a las acciones; en meses con caídas de más de 5% el won se
  debilita más
- diferencia de tipos cortos Corea menos EE. UU. (carry): cuatro tramos
  fijados a mano, imitando las medias por tramo del libro original

Uso: python -I ch06_try.py [carry del primer tramo]  por omisión 0.027
"""

import math
import random
import statistics
import sys

FEE, FRICTION = 0.001, 0.002  # igual que la línea 21 original
N = 344  # 1998-01 a 2026-08
CARRY_FIRST = float(sys.argv[1]) if len(sys.argv) > 1 else 0.027
SEGMENTS = [
    (120, None),
    (144, 0.010),
    (36, 0.005),
    (44, -0.015),
]  # (meses, carry anual). None = el primero


def label(t):
    y, m = divmod(t, 12)
    return f"{1998 + y}-{m + 1:02d}"


def carry_path(first=CARRY_FIRST):
    out = []
    for n, v in SEGMENTS:
        out += [first if v is None else v] * n
    return out


# ---- 1. Rendimientos sintéticos en USD y tipo de cambio -------------
def make_data(seed=6, fx_beta=0.35, crisis_fx=0.03):
    rng = random.Random(seed)
    eq = [0.0075 + 0.044 * rng.gauss(0, 1) for _ in range(N)]
    bd = [0.0035 + 0.021 * rng.gauss(0, 1) for _ in range(N)]
    fx = []
    for t in range(N):
        f = -fx_beta * (eq[t] - 0.0075) + 0.022 * rng.gauss(0, 1)
        if eq[t] <= -0.05:
            f += crisis_fx  # won más débil en crisis
        fx.append(f)
    mlog = statistics.mean(math.log1p(f) for f in fx)
    fx = [
        math.expm1(math.log1p(f) - mlog) for f in fx
    ]  # tipo final = tipo inicial
    return eq, bd, fx


# ---- 2. Las dos series (líneas 184-186 del build original) ----------
def build(
    eq, bd, fx, carry, friction=FRICTION, fee=FEE, hedge_ratio=1.0
):
    """Sin cobertura uh = (1+r)(1+fx)-1-comisión; con cobertura h =
    r + carry/12 - fricción/12 - comisión/12. Con hedge_ratio menor
    que 1 se mezclan las dos."""
    s = {}
    for name, r in (("eq", eq), ("bd", bd)):
        uh = [
            (1 + r[t]) * (1 + fx[t]) - 1 - fee / 12
            for t in range(N)
        ]
        h = [
            r[t] + carry[t] / 12 - friction / 12 - fee / 12
            for t in range(N)
        ]
        s[f"{name}_uh"] = uh
        s[f"{name}_h"] = [
            hedge_ratio * h[t] + (1 - hedge_ratio) * uh[t]
            for t in range(N)
        ]
    return s


# ---- 3. Desempeño y equivalente cierto (stats original) -------------
def stats(r):
    w, peak, mdd, cur, longest = 1.0, 1.0, 0.0, 0, 0
    for x in r:
        w *= 1 + x
        peak = max(peak, w)
        dd = w / peak - 1
        mdd = min(mdd, dd)
        cur = cur + 1 if dd < 0 else 0
        longest = max(longest, cur)

    def ce(g):
        """CE mensual con la media de (1+r)^(1-g), luego anualizado."""
        m = statistics.mean((1 + x) ** (1 - g) for x in r)
        return (m ** (1 / (1 - g))) ** 12 - 1

    return {
        "cagr": w ** (12 / len(r)) - 1,
        "vol": statistics.stdev(r) * math.sqrt(12),
        "mdd": mdd,
        "under": longest,
        "ce3": ce(3),
        "ce5": ce(5),
    }


def corr(a, b):
    ma, mb = statistics.mean(a), statistics.mean(b)
    sa = math.sqrt(sum((x - ma) ** 2 for x in a))
    sb = math.sqrt(sum((y - mb) ** 2 for y in b))
    return sum((x - ma) * (y - mb) for x, y in zip(a, b)) / (
        sa * sb
    )


def roll_diff(h, uh, n=60):
    """(con menos sin cobertura, anual) en cada ventana de n meses."""
    out = []
    for s in range(len(h) - n + 1):
        ph = math.prod(1 + x for x in h[s : s + n]) ** (12 / n)
        pu = math.prod(1 + x for x in uh[s : s + n]) ** (12 / n)
        out.append(ph - pu)
    return out


def quant(x, q):
    xs = sorted(x)
    k = (len(xs) - 1) * q
    lo = int(k)
    return xs[lo] + (xs[min(lo + 1, len(xs) - 1)] - xs[lo]) * (
        k - lo
    )


def ann(r):
    return math.prod(1 + x for x in r) ** (12 / len(r)) - 1


def main():
    eq, bd, fx = make_data()
    carry = carry_path()
    s = build(eq, bd, fx, carry)
    print(
        f"{N} meses sintéticos ({label(0)} a {label(N - 1)}), semilla 6, "
        f"primer carry {CARRY_FIRST:.1%},\n"
        f"fricción {FRICTION:.2%}, comisión {FEE:.2%}"
    )
    print(
        f"En USD: acciones {ann(eq):.1%}/año, bonos {ann(bd):.1%}/año,\n"
        f"cambio acumulado KRW/USD {math.prod(1 + x for x in fx) - 1:+.1%}"
    )
    print()
    print("[Tabla 1] Desempeño y equivalente cierto")
    print(
        "Activo Tipo      Rend.     Vol  Caída  Bajo agua  CE(g=3)  CE(g=5)"
    )
    for a, an in (("eq", "Acc. "), ("bd", "Bonos")):
        for v, vn in (("uh", "sin cob."), ("h", "con cob.")):
            st = stats(s[f"{a}_{v}"])
            print(
                f"{an}  {vn} {st['cagr']:6.1%} {st['vol']:6.1%} {st['mdd']:7.1%} {st['under']:9d} {st['ce3']:8.1%} {st['ce5']:8.1%}"
            )
    print()
    crash = [t for t in range(N) if eq[t] <= -0.05]
    print("[Tabla 2] Cuánto se mueven con el tipo de cambio")
    print(
        f"  Correlación cambiaria: acciones {corr(eq, fx):+.2f}, bonos {corr(bd, fx):+.2f}"
    )
    print(
        f"  {len(crash)} meses con acciones abajo de 5% o más:\n"
        f"    cambio medio del tipo {statistics.mean(fx[t] for t in crash):+.1%}"
        f", acciones (USD) {statistics.mean(eq[t] for t in crash):+.1%}"
    )
    w12 = min(
        range(N - 11),
        key=lambda k: math.prod(1 + x for x in eq[k : k + 12]),
    )
    seg = slice(w12, w12 + 12)
    print(
        f"  Peores 12 meses de acciones ({label(w12)} a {label(w12 + 11)}):\n"
        f"    USD {math.prod(1 + x for x in eq[seg]) - 1:+.1%}, "
        f"sin cob. {math.prod(1 + x for x in s['eq_uh'][seg]) - 1:+.1%}, con cob. {math.prod(1 + x for x in s['eq_h'][seg]) - 1:+.1%}"
    )
    print()
    print(
        "[Tabla 3] Ventanas de 60 meses, con menos sin cobertura (anual)"
    )
    for a, an in (("eq", "Acciones"), ("bd", "Bonos")):
        d = roll_diff(s[f"{a}_h"], s[f"{a}_uh"])
        print(
            f"  {an}: {len(d)} ventanas, p10 {(quant(d, 0.1)) * 100:+.1f} pp, mediana {(quant(d, 0.5)) * 100:+.1f} pp,\n"
            f"    p90 {(quant(d, 0.9)) * 100:+.1f} pp, mejor con cobertura {sum(v > 0 for v in d) / len(d):.0%}"
        )
    print()
    print(
        "[Tabla 4] Carry por tramo y acciones (con - sin cobertura), anual"
    )
    start = 0
    for n, v in SEGMENTS:
        sl = slice(start, start + n)
        c = statistics.mean(carry[sl])
        dh = ann(s["eq_h"][sl]) - ann(s["eq_uh"][sl])
        print(
            f"  {label(start)} a {label(start + n - 1)}  carry {(c) * 100:+.1f} pp  C-S {(dh) * 100:+.1f} pp  "
            f"tipo {math.prod(1 + x for x in fx[sl]) - 1:+.1%}"
        )
        start += n
    print()
    # costo extra implícito en la validación del libro original
    act, mod, months = -0.138, -0.108, 45
    gap = (math.log1p(act) - math.log1p(mod)) / (months / 12)
    print(
        "[Tabla 5] Costo extra implícito en la validación del libro original"
    )
    print(
        f"  Acumulado de 45 meses: real {act:+.1%}, modelo {mod:+.1%}\n"
        f"  -> el real se rezaga {(gap) * 100:+.2f} pp al año"
    )
    print(
        f"  Sumado a la fricción del modelo {FRICTION:.2%}: {FRICTION - gap:.2%} al año"
    )


if __name__ == "__main__":
    main()
