"""Capítulo 5: el mismo índice en cuatro envases (A cotizado en EE. UU.
en cuenta gravada, B cotizado en Corea en cuenta gravada, C ISA,
D ahorro para pensión).

Reescribe, solo con la biblioteca estándar, el flujo de run_window (los
tres envases coreanos en un solo bucle), run_window_A (cotizado en
EE. UU.) y fee_grid de ch05_fees_tax_wrapper.py.
Los tipos impositivos y los topes siguen la tabla de la sección 5.1 del
libro original ([valor del libro original]). Solo el tipo marginal de
la tributación agregada es un supuesto de este código.

Datos sintéticos: semilla 5, 540 meses desde 1981-05 de rendimientos
mensuales de precio en wones, más una distribución del 1.8% anual. Se
corren ventanas de 20 años (240 meses) para 301 meses de inicio
(1981-05 a 2006-05) y se informan medianas.

Uso:  python -I ch05_try.py [aportación mensual, KRW]
"""

import random
import statistics
import sys

# ---- 1. Tipos y topes: tabla 5.1 [valor del libro original] ------
TAX = {
    "us_listed_general": {
        "dividend_withholding": 0.15,
        "capital_gains_rate": 0.22,
        "annual_exemption_krw": 2_500_000,
    },
    "kr_general": {
        "distribution_rate": 0.154,
        "gain_rate": 0.154,
        "comprehensive": {
            "threshold_krw": 20_000_000,
            "sensitivity_marginal_rate": 0.385,
        },
    },  # supuesto de este código
    "isa": {
        "foreign_withholding_inside": 0.15,
        "excess_rate": 0.099,
        "tax_free_krw": [2_000_000, 4_000_000],
        "total_cap_krw": 100_000_000,
    },
    "pension": {
        "annual_cap_krw": 9_000_000,
        "credit_rate": 0.132,
        "annuity_rate": 0.055,
        "foreign_withholding_inside": 0.15,
    },
}
FEE = 0.001  # comisión anual 0.10%
DIV_YIELD = 0.018  # distribución anual 1.8%
N_MONTHS, WIN = 540, 240
C_DEFAULT = int(sys.argv[1]) if len(sys.argv) > 1 else 500_000


# ---- 2. Rendimientos sintéticos en wones ----------------------------
def make_returns(seed=5, n=N_MONTHS):
    """Rendimientos mensuales de precio en wones y (año, mes)."""
    rng = random.Random(seed)
    pr = [0.0062 + 0.046 * rng.gauss(0, 1) for _ in range(n)]
    cal = [
        (1981 + (4 + k) // 12, (4 + k) % 12 + 1) for k in range(n)
    ]  # k=0 -> 1981-05
    return pr, cal


# ---- 3. Tres envases coreanos en un bucle (run_window) --------------
def run_window(
    pr,
    dv,
    cal,
    C,
    fee=FEE,
    one_shot=False,
    credit_rate=None,
    prem=None,
):
    """Corre a la vez B gravado, C ISA (+excedente Cof), D pensión
    (+excedente Dof) y antes de impuestos (pre).

    acc[k] = {"V": valor, "B": coste de adquisición fiscal}
    prem: prima sobre el valor liquidativo por mes (al comprar se paga
    esa prima de más; al final se vende con la última). None es 0.
    """
    t_kr, isa, pen = TAX["kr_general"], TAX["isa"], TAX["pension"]
    cr_rate = (
        pen["credit_rate"] if credit_rate is None else credit_rate
    )
    acc = {
        k: {"V": 0.0, "B": 0.0}
        for k in ("B", "Cisa", "Cof", "Dpen", "Dof", "pre")
    }
    isa_paid, pen_year, credited = 0.0, {}, set()
    refunds = 0.0
    for t in range(len(pr)):
        y, mth = cal[t]
        p = 0.0 if prem is None else prem[t]
        c_eff = C / (1 + p)  # con prima se compra menos (solo B)
        # 3-1 repartir la aportación
        acc["B"]["V"] += c_eff
        acc["B"]["B"] += C
        acc["pre"]["V"] += C
        to_isa = min(C, isa["total_cap_krw"] - isa_paid)
        isa_paid += to_isa
        acc["Cisa"]["V"] += to_isa
        acc["Cisa"]["B"] += to_isa
        acc["Cof"]["V"] += C - to_isa
        acc["Cof"]["B"] += C - to_isa
        used = pen_year.get(y, 0.0)
        to_pen = min(C, pen["annual_cap_krw"] - used)
        pen_year[y] = used + to_pen
        acc["Dpen"]["V"] += to_pen
        acc["Dpen"]["B"] += to_pen
        acc["Dof"]["V"] += C - to_pen
        acc["Dof"]["B"] += C - to_pen
        # 3-2 devolución de abril: 13.2% de lo elegible, al excedente
        if (
            mth == 4
            and (y - 1) in pen_year
            and (y - 1) not in credited
        ):
            cr = cr_rate * pen_year[y - 1]
            credited.add(y - 1)
            refunds += cr
            acc["Dof"]["V"] += cr
            acc["Dof"]["B"] += cr
        # 3-3 correr un mes
        for k in ("B", "Cof", "Dof"):
            v0 = acc[k]["V"]
            acc[k]["V"] = v0 * (1 + pr[t] - fee / 12)
            net = v0 * dv[t] * (1 - t_kr["distribution_rate"])
            acc[k]["V"] += net
            acc[k]["B"] += net  # lo ya gravado entra en el coste
        for k, wh in (
            ("Cisa", isa["foreign_withholding_inside"]),
            ("Dpen", pen["foreign_withholding_inside"]),
        ):
            v0 = acc[k]["V"]
            acc[k]["V"] = v0 * (1 + pr[t] - fee / 12) + v0 * dv[
                t
            ] * (1 - wh)
        v0 = acc["pre"]["V"]
        acc["pre"]["V"] = v0 * (1 + pr[t] - fee / 12 + dv[t])
    # devoluciones pendientes al cierre (último año): se suman en efectivo
    late = sum(
        cr_rate * v
        for yy, v in pen_year.items()
        if yy not in credited
    )
    refunds += late
    if prem is not None:
        acc["B"]["V"] *= 1 + prem[-1]  # prima en la venta final

    # 3-4 impuestos al final
    def kr_general_tax(a):
        g = max(a["V"] - a["B"], 0.0)
        thr = t_kr["comprehensive"]["threshold_krw"]
        if one_shot and g > thr:
            return (
                thr * t_kr["gain_rate"]
                + (g - thr)
                * t_kr["comprehensive"]["sensitivity_marginal_rate"]
            )
        return g * t_kr["gain_rate"]

    out, tax = {}, {}
    tax["B"] = kr_general_tax(acc["B"])
    out["B"] = acc["B"]["V"] - tax["B"]
    isa_gain = acc["Cisa"]["V"] - acc["Cisa"]["B"]
    tax["C"] = isa["excess_rate"] * max(
        isa_gain - isa["tax_free_krw"][0], 0.0
    ) + kr_general_tax(acc["Cof"])
    out["C"] = acc["Cisa"]["V"] + acc["Cof"]["V"] - tax["C"]
    tax["D"] = acc["Dpen"]["V"] * pen[
        "annuity_rate"
    ] + kr_general_tax(acc["Dof"])
    out["D"] = acc["Dpen"]["V"] + acc["Dof"]["V"] + late - tax["D"]
    out["pre"] = acc["pre"]["V"]
    return out, tax, refunds, acc


# ---- 4. Cotizado en EE. UU., cuenta gravada (run_window_A) ----------
def run_window_A(pr, dv, C, fee=FEE):
    t = TAX["us_listed_general"]
    V = B = 0.0
    for k in range(len(pr)):
        V += C
        B += C
        v0 = V
        V = v0 * (1 + pr[k] - fee / 12)
        net = v0 * dv[k] * (1 - t["dividend_withholding"])
        V += net
        B += net
    tax = t["capital_gains_rate"] * max(
        V - B - t["annual_exemption_krw"], 0.0
    )
    return V - tax, tax


# ---- 5. Todos los meses de inicio y la mediana ----------------------
def all_windows(
    C=C_DEFAULT,
    fee=FEE,
    one_shot=False,
    credit_rate=None,
    seed=5,
    div=DIV_YIELD,
    prem=None,
):
    pr, cal = make_returns(seed)
    dv = [div / 12] * len(pr)
    res = {k: [] for k in ("pre", "A", "B", "C", "D")}
    paid = C * WIN
    for s in range(N_MONTHS - WIN + 1):
        sl = slice(s, s + WIN)
        o, _, _, _ = run_window(
            pr[sl],
            dv[sl],
            cal[sl],
            C,
            fee,
            one_shot,
            credit_rate,
            None if prem is None else prem[sl],
        )
        a, _ = run_window_A(pr[sl], dv[sl], C, fee)
        for k in ("pre", "B", "C", "D"):
            res[k].append(o[k] / paid)
        res["A"].append(a / paid)
    return res


def med(x):
    return statistics.median(x)


def make_premium(seed=55, n=N_MONTHS, sd=0.0045, phi=0.3):
    """Prima sintética (precio/VL - 1): media 0, autocorrelación débil."""
    rng = random.Random(seed)
    p, out = 0.0, []
    for _ in range(n):
        p = phi * p + sd * rng.gauss(0, 1)
        out.append(p)
    return out


def main():
    C = C_DEFAULT
    pr, cal = make_returns()
    print(
        f"Rendimientos sintéticos en wones, {N_MONTHS} meses (semilla 5): "
        f"media {statistics.mean(pr):.2%}/mes,\n"
        f"volatilidad {statistics.stdev(pr) * 12 ** 0.5:.1%}/año"
    )
    print(
        f"KRW {C:,} al mes, total en 20 años KRW {C * WIN:,}, "
        f"{N_MONTHS - WIN + 1} meses de inicio"
    )
    print()
    base = all_windows(C)
    b = med(base["B"])
    names = [
        ("pre", "Antes de imp."),
        ("A", "A EE. UU."),
        ("B", "B Corea"),
        ("C", "C ISA"),
        ("D", "D Pensión"),
    ]
    print(
        "[Tabla 1] Múltiplo a 20 años (valor/aportado), 301 inicios"
    )
    print("Envase         Mediana  vs B  10% inf 10% sup  Gana a B")
    for k, nm in names:
        x = sorted(base[k])
        better = sum(
            base[k][i] > base["B"][i] for i in range(len(x))
        ) / len(x)
        bs = "base" if k == "B" else f"{better:.0%}"
        print(
            f"{nm:<15} {med(x):6.2f} {med(x) - b:+6.2f} {x[len(x) // 10]:6.2f} {x[len(x) * 9 // 10]:7.2f} {bs:>8}"
        )
    print()
    print("[Tabla 2] Un cambio cada vez (B Corea, mediana)")
    for fee in (0.0005, 0.002, 0.003, 0.005):
        r = med(all_windows(C, fee=fee)["B"])
        print(
            f"  Comisión {fee:.2%}                   {r:.2f}  {r - b:+.2f}"
        )
    r = med(all_windows(C, one_shot=True)["B"])
    print(
        f"  Vender todo junto (agregada)     {r:.2f}  {r - b:+.2f}"
    )
    r = med(all_windows(C, prem=make_premium())["B"])
    pm = make_premium()
    print(
        f"  Con prima (media abs. {statistics.mean(abs(v) for v in pm):.2%})     {r:.2f}  {r - b:+.2f}"
    )
    r = med(all_windows(C, prem=[0.005] * N_MONTHS)["B"])
    print(
        f"  Comprar y vender a +0.5% prima   {r:.2f}  {r - b:+.2f}"
    )
    print()
    d16 = med(all_windows(C, credit_rate=0.165)["D"])
    print(
        f"[Tabla 3] D con crédito de pensión del 16.5%: {d16:.2f} (base {med(base['D']):.2f})"
    )
    print()
    # detalle fiscal de una ventana (la primera, desde 1981-05)
    dv = [DIV_YIELD / 12] * N_MONTHS
    o, tax, refunds, acc = run_window(
        pr[:WIN], dv[:WIN], cal[:WIN], C
    )
    a, ta = run_window_A(pr[:WIN], dv[:WIN], C)
    print(
        "[Tabla 4] Primera ventana (1981-05): impuestos finales y\n"
        "devoluciones, millones de KRW"
    )
    print(f"  Valor antes de impuestos {o['pre'] / 1e6:,.2f}")
    print(
        f"  A imp. al vender {ta / 1e6:,.2f}  -> neto {a / 1e6:,.2f}"
    )
    print(
        f"  B imp. al vender {tax['B'] / 1e6:,.2f}  -> neto {o['B'] / 1e6:,.2f}"
    )
    print(
        f"  C ISA 9.9% + excedente {tax['C'] / 1e6:,.2f}  -> neto {o['C'] / 1e6:,.2f}\n"
        f"    (en ISA {acc['Cisa']['V'] / 1e6:,.2f}, excedente {acc['Cof']['V'] / 1e6:,.2f})"
    )
    print(
        f"  D pensión 5.5% + excedente {tax['D'] / 1e6:,.2f},\n"
        f"    devuelto {refunds / 1e6:,.2f}  -> neto {o['D'] / 1e6:,.2f}"
    )


if __name__ == "__main__":
    main()
