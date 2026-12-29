"""Chapter 5: the same index in four containers (A US-listed taxable,
B Korea-listed taxable, C ISA, D pension savings).

Rewrites, with the standard library only, the flow of run_window (the
three Korea-listed containers in one loop), run_window_A (US-listed)
and fee_grid in ch05_fees_tax_wrapper.py.
Tax rates and caps follow the table in Section 5.1 of the main book
([main-book value]). Only the top marginal rate for the aggregate tax
is an assumption of this code.

Synthetic data: seed 5, 540 months from 1981-05 of monthly KRW price
returns, plus a 1.8% a year distribution. 20-year (240-month) windows
are run for 301 start months (1981-05 to 2006-05); medians reported.

Usage:  python -I ch05_try.py [monthly contribution, KRW]
"""

import random
import statistics
import sys

# ---- 1. Tax rates and caps: Section 5.1 table [main-book value] ----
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
    },  # this code's assumption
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
FEE = 0.001  # annual fee 0.10%
DIV_YIELD = 0.018  # annual distribution yield 1.8%
N_MONTHS, WIN = 540, 240
C_DEFAULT = int(sys.argv[1]) if len(sys.argv) > 1 else 500_000


# ---- 2. Synthetic KRW returns ---------------------------------------
def make_returns(seed=5, n=N_MONTHS):
    """Monthly KRW price returns (ex distribution) and (year, month)."""
    rng = random.Random(seed)
    pr = [0.0062 + 0.046 * rng.gauss(0, 1) for _ in range(n)]
    cal = [
        (1981 + (4 + k) // 12, (4 + k) % 12 + 1) for k in range(n)
    ]  # k=0 -> 1981-05
    return pr, cal


# ---- 3. Three Korea-listed containers in one loop (run_window) ------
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
    """Run B taxable, C ISA (+overflow Cof), D pension (+overflow Dof)
    and pre-tax (pre) together.

    acc[k] = {"V": value, "B": cost basis for tax}
    prem: premium to NAV by month (you pay that much more when buying,
    and sell at the last value). None means 0.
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
        c_eff = C / (1 + p)  # paying a premium buys less (B only)
        # 3-1 split the contribution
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
        # 3-2 April refund: 13.2% of last year's eligible pension money, into overflow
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
        # 3-3 run one month
        for k in ("B", "Cof", "Dof"):
            v0 = acc[k]["V"]
            acc[k]["V"] = v0 * (1 + pr[t] - fee / 12)
            net = v0 * dv[t] * (1 - t_kr["distribution_rate"])
            acc[k]["V"] += net
            acc[k]["B"] += net  # taxed distributions join the basis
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
    # refunds not yet paid when the window ends (last year) are added as cash
    late = sum(
        cr_rate * v
        for yy, v in pen_year.items()
        if yy not in credited
    )
    refunds += late
    if prem is not None:
        acc["B"]["V"] *= 1 + prem[-1]  # premium at the final sale

    # 3-4 taxes at the end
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


# ---- 4. US-listed taxable account (run_window_A) --------------------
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


# ---- 5. Run every start month and take the median -------------------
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
    """Synthetic premium (price/NAV - 1): mean 0, weak autocorrelation."""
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
        f"Synthetic KRW returns, {N_MONTHS} months (seed 5): "
        f"mean {statistics.mean(pr):.2%}/month, vol {statistics.stdev(pr) * 12 ** 0.5:.1%}/year"
    )
    print(
        f"KRW {C:,} a month, 20-year total KRW {C * WIN:,}, "
        f"{N_MONTHS - WIN + 1} start months"
    )
    print()
    base = all_windows(C)
    b = med(base["B"])
    names = [
        ("pre", "Pre-tax"),
        ("A", "A US-listed"),
        ("B", "B Korea-listed"),
        ("C", "C ISA"),
        ("D", "D Pension"),
    ]
    print(
        "[Table 1] 20-year after-tax multiple (value/paid in), 301 starts"
    )
    print("Container       Median  vs B  Low10%  Top10%  Beats B")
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
    print("[Table 2] One change at a time (B Korea-listed, median)")
    for fee in (0.0005, 0.002, 0.003, 0.005):
        r = med(all_windows(C, fee=fee)["B"])
        print(
            f"  Fee {fee:.2%}                       {r:.2f}  {r - b:+.2f}"
        )
    r = med(all_windows(C, one_shot=True)["B"])
    print(
        f"  Sell all at once (aggregate tax) {r:.2f}  {r - b:+.2f}"
    )
    r = med(all_windows(C, prem=make_premium())["B"])
    pm = make_premium()
    print(
        f"  Premium added (mean abs {statistics.mean(abs(v) for v in pm):.2%})   {r:.2f}  {r - b:+.2f}"
    )
    r = med(all_windows(C, prem=[0.005] * N_MONTHS)["B"])
    print(
        f"  Buy and sell at +0.5% premium    {r:.2f}  {r - b:+.2f}"
    )
    print()
    d16 = med(all_windows(C, credit_rate=0.165)["D"])
    print(
        f"[Table 3] D with a 16.5% pension credit: {d16:.2f} (base {med(base['D']):.2f})"
    )
    print()
    # tax detail of one window (the first, starting 1981-05)
    dv = [DIV_YIELD / 12] * N_MONTHS
    o, tax, refunds, acc = run_window(
        pr[:WIN], dv[:WIN], cal[:WIN], C
    )
    a, ta = run_window_A(pr[:WIN], dv[:WIN], C)
    print(
        "[Table 4] First window (1981-05): end taxes and refunds, KRW million"
    )
    print(f"  Pre-tax value {o['pre'] / 1e6:,.2f}")
    print(
        f"  A tax on sale {ta / 1e6:,.2f}  -> after tax {a / 1e6:,.2f}"
    )
    print(
        f"  B tax on sale {tax['B'] / 1e6:,.2f}  -> after tax {o['B'] / 1e6:,.2f}"
    )
    print(
        f"  C ISA 9.9% + overflow tax {tax['C'] / 1e6:,.2f}  -> after tax {o['C'] / 1e6:,.2f}"
        f"  (in ISA {acc['Cisa']['V'] / 1e6:,.2f}, overflow {acc['Cof']['V'] / 1e6:,.2f})"
    )
    print(
        f"  D pension tax 5.5% + overflow tax {tax['D'] / 1e6:,.2f}, "
        f"refunds {refunds / 1e6:,.2f}  -> after tax {o['D'] / 1e6:,.2f}"
    )


if __name__ == "__main__":
    main()
