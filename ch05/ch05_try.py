"""5장 직접 해 볼 것: 같은 지수를 네 그릇(A 미국상장 일반, B 국내상장 일반, C ISA, D 연금저축)에 담기.

원래 코드 ch05_fees_tax_wrapper.py 의 run_window(국내상장 세 그릇을 한 반복문에서),
run_window_A(미국상장), fee_grid(보수 격자) 흐름을 표준 라이브러리만으로 다시 쓴다.
세율·한도는 원래 책 5.1절 표 그대로다([원래 책 값]). 종합과세 한계세율만 이 판의 가정이다.

가상 자료: 난수 씨앗 5, 1981-05부터 540개월의 원화 월 가격 수익률 + 연 1.8% 분배.
20년(240개월) 창을 시작 달 301개(1981-05 ~ 2006-05)로 굴려 중앙값을 낸다.

사용:  python -I ch05_try.py [매달 납입액(원)]     기본 500000
"""
import random
import statistics
import sys

# ---- 1. 세율과 한도: 원래 책 5.1절 표 [원래 책 값] -------------------------
TAX = {
    "us_listed_general": {"dividend_withholding": 0.15, "capital_gains_rate": 0.22,
                          "annual_exemption_krw": 2_500_000},
    "kr_general": {"distribution_rate": 0.154, "gain_rate": 0.154,
                   "comprehensive": {"threshold_krw": 20_000_000,
                                     "sensitivity_marginal_rate": 0.385}},   # 한계세율은 이 판의 가정
    "isa": {"foreign_withholding_inside": 0.15, "excess_rate": 0.099,
            "tax_free_krw": [2_000_000, 4_000_000], "total_cap_krw": 100_000_000},
    "pension": {"annual_cap_krw": 9_000_000, "credit_rate": 0.132, "annuity_rate": 0.055,
                "foreign_withholding_inside": 0.15},
}
FEE = 0.001                      # 연 보수 0.10%
DIV_YIELD = 0.018                # 연 분배 수익 1.8%
N_MONTHS, WIN = 540, 240
C_DEFAULT = int(sys.argv[1]) if len(sys.argv) > 1 else 500_000


# ---- 2. 가상 원화 수익률 ------------------------------------------------
def make_returns(seed=5, n=N_MONTHS):
    """원화 월 가격 수익률(분배 제외)과 달력(연, 월)."""
    rng = random.Random(seed)
    pr = [0.0062 + 0.046 * rng.gauss(0, 1) for _ in range(n)]
    cal = [(1981 + (4 + k) // 12, (4 + k) % 12 + 1) for k in range(n)]   # k=0 -> 1981-05
    return pr, cal


# ---- 3. 국내상장 세 그릇을 한 반복문에서(원래 run_window) ---------------
def run_window(pr, dv, cal, C, fee=FEE, one_shot=False, credit_rate=None, prem=None):
    """B 국내상장 일반, C ISA(+넘침 Cof), D 연금(+넘침 Dof), 세전(pre)을 함께 굴린다.

    acc[k] = {"V": 평가액, "B": 세금 계산용 원가}
    prem: 달마다 괴리율 목록(살 때 그만큼 비싸게 산다, 끝에 팔 때 마지막 값). None 이면 0.
    """
    t_kr, isa, pen = TAX["kr_general"], TAX["isa"], TAX["pension"]
    cr_rate = pen["credit_rate"] if credit_rate is None else credit_rate
    acc = {k: {"V": 0.0, "B": 0.0} for k in ("B", "Cisa", "Cof", "Dpen", "Dof", "pre")}
    isa_paid, pen_year, credited = 0.0, {}, set()
    refunds = 0.0
    for t in range(len(pr)):
        y, mth = cal[t]
        p = 0.0 if prem is None else prem[t]
        c_eff = C / (1 + p)                      # 웃돈을 주고 사면 그만큼 덜 산다(B 그릇만)
        # 3-1 납입 나누기
        acc["B"]["V"] += c_eff; acc["B"]["B"] += C
        acc["pre"]["V"] += C
        to_isa = min(C, isa["total_cap_krw"] - isa_paid)
        isa_paid += to_isa
        acc["Cisa"]["V"] += to_isa; acc["Cisa"]["B"] += to_isa
        acc["Cof"]["V"] += C - to_isa; acc["Cof"]["B"] += C - to_isa
        used = pen_year.get(y, 0.0)
        to_pen = min(C, pen["annual_cap_krw"] - used)
        pen_year[y] = used + to_pen
        acc["Dpen"]["V"] += to_pen; acc["Dpen"]["B"] += to_pen
        acc["Dof"]["V"] += C - to_pen; acc["Dof"]["B"] += C - to_pen
        # 3-2 4월 환급: 지난해 공제 대상 납입의 13.2% 를 넘침 계좌에 다시 넣는다
        if mth == 4 and (y - 1) in pen_year and (y - 1) not in credited:
            cr = cr_rate * pen_year[y - 1]
            credited.add(y - 1)
            refunds += cr
            acc["Dof"]["V"] += cr; acc["Dof"]["B"] += cr
        # 3-3 한 달 굴리기
        for k in ("B", "Cof", "Dof"):
            v0 = acc[k]["V"]
            acc[k]["V"] = v0 * (1 + pr[t] - fee / 12)
            net = v0 * dv[t] * (1 - t_kr["distribution_rate"])
            acc[k]["V"] += net; acc[k]["B"] += net          # 세금 낸 분배금은 원가에 더한다
        for k, wh in (("Cisa", isa["foreign_withholding_inside"]), ("Dpen", pen["foreign_withholding_inside"])):
            v0 = acc[k]["V"]
            acc[k]["V"] = v0 * (1 + pr[t] - fee / 12) + v0 * dv[t] * (1 - wh)
        v0 = acc["pre"]["V"]
        acc["pre"]["V"] = v0 * (1 + pr[t] - fee / 12 + dv[t])
    # 창이 끝난 뒤 아직 못 받은 환급(마지막 해 몫)은 끝에 현금으로 더한다(이 판의 처리)
    late = sum(cr_rate * v for yy, v in pen_year.items() if yy not in credited)
    refunds += late
    if prem is not None:
        acc["B"]["V"] *= 1 + prem[-1]             # 끝에 팔 때의 괴리

    # 3-4 끝에서 매기는 세금
    def kr_general_tax(a):
        g = max(a["V"] - a["B"], 0.0)
        thr = t_kr["comprehensive"]["threshold_krw"]
        if one_shot and g > thr:
            return thr * t_kr["gain_rate"] + (g - thr) * t_kr["comprehensive"]["sensitivity_marginal_rate"]
        return g * t_kr["gain_rate"]

    out, tax = {}, {}
    tax["B"] = kr_general_tax(acc["B"])
    out["B"] = acc["B"]["V"] - tax["B"]
    isa_gain = acc["Cisa"]["V"] - acc["Cisa"]["B"]
    tax["C"] = isa["excess_rate"] * max(isa_gain - isa["tax_free_krw"][0], 0.0) + kr_general_tax(acc["Cof"])
    out["C"] = acc["Cisa"]["V"] + acc["Cof"]["V"] - tax["C"]
    tax["D"] = acc["Dpen"]["V"] * pen["annuity_rate"] + kr_general_tax(acc["Dof"])
    out["D"] = acc["Dpen"]["V"] + acc["Dof"]["V"] + late - tax["D"]
    out["pre"] = acc["pre"]["V"]
    return out, tax, refunds, acc


# ---- 4. 미국상장 일반계좌(원래 run_window_A) ---------------------------
def run_window_A(pr, dv, C, fee=FEE):
    t = TAX["us_listed_general"]
    V = B = 0.0
    for k in range(len(pr)):
        V += C; B += C
        v0 = V
        V = v0 * (1 + pr[k] - fee / 12)
        net = v0 * dv[k] * (1 - t["dividend_withholding"])
        V += net; B += net
    tax = t["capital_gains_rate"] * max(V - B - t["annual_exemption_krw"], 0.0)
    return V - tax, tax


# ---- 5. 시작 달마다 굴려 중앙값 내기 ------------------------------------
def all_windows(C=C_DEFAULT, fee=FEE, one_shot=False, credit_rate=None, seed=5, div=DIV_YIELD, prem=None):
    pr, cal = make_returns(seed)
    dv = [div / 12] * len(pr)
    res = {k: [] for k in ("pre", "A", "B", "C", "D")}
    paid = C * WIN
    for s in range(N_MONTHS - WIN + 1):
        sl = slice(s, s + WIN)
        o, _, _, _ = run_window(pr[sl], dv[sl], cal[sl], C, fee, one_shot, credit_rate,
                                None if prem is None else prem[sl])
        a, _ = run_window_A(pr[sl], dv[sl], C, fee)
        for k in ("pre", "B", "C", "D"):
            res[k].append(o[k] / paid)
        res["A"].append(a / paid)
    return res


def med(x):
    return statistics.median(x)


def make_premium(seed=55, n=N_MONTHS, sd=0.0045, phi=0.3):
    """괴리율(시장가/NAV - 1) 가상 계열. 평균 0, 약한 자기상관."""
    rng = random.Random(seed)
    p, out = 0.0, []
    for _ in range(n):
        p = phi * p + sd * rng.gauss(0, 1)
        out.append(p)
    return out


def main():
    C = C_DEFAULT
    pr, cal = make_returns()
    print(f"가상 원화 월 수익 {N_MONTHS}개월(씨앗 5): 월 평균 {statistics.mean(pr):.2%}, 연 변동성 {statistics.stdev(pr) * 12 ** 0.5:.1%}")
    print(f"매달 {C:,}원, 20년 납입 합계 {C * WIN:,}원, 시작 달 {N_MONTHS - WIN + 1}개")
    print()
    base = all_windows(C)
    b = med(base["B"])
    names = [("pre", "세전"), ("A", "A 미국상장 일반"), ("B", "B 국내상장 일반"), ("C", "C ISA"), ("D", "D 연금저축")]
    print("[표 1] 20년 세후 배수(평가액/납입액), 시작 달 301개")
    print("그릇              중앙값  B 대비   하위10%  상위10%  B보다 나은 창")
    for k, nm in names:
        x = sorted(base[k])
        better = sum(base[k][i] > base["B"][i] for i in range(len(x))) / len(x)
        bs = "기준" if k == "B" else f"{better:.0%}"
        print(f"{nm:<14} {med(x):7.2f} {med(x) - b:+7.2f} {x[len(x) // 10]:8.2f} {x[len(x) * 9 // 10]:8.2f} {bs:>9}")
    print()
    print("[표 2] 바꾼 것 하나씩 (B 국내상장 일반, 중앙값)")
    for fee in (0.0005, 0.002, 0.003, 0.005):
        r = med(all_windows(C, fee=fee)["B"])
        print(f"  보수 {fee:.2%}                  {r:.2f}  {r - b:+.2f}")
    r = med(all_windows(C, one_shot=True)["B"])
    print(f"  한 번에 전부 매도(종합과세)    {r:.2f}  {r - b:+.2f}")
    r = med(all_windows(C, prem=make_premium())["B"])
    pm = make_premium()
    print(f"  괴리 반영(절댓값 평균 {statistics.mean(abs(v) for v in pm):.2%})   {r:.2f}  {r - b:+.2f}")
    r = med(all_windows(C, prem=[0.005] * N_MONTHS)["B"])
    print(f"  매번 +0.5% 웃돈에 사고 팔기   {r:.2f}  {r - b:+.2f}")
    print()
    d16 = med(all_windows(C, credit_rate=0.165)["D"])
    print(f"[표 3] 연금저축 공제율 16.5% 일 때 D: {d16:.2f} (기본 {med(base['D']):.2f})")
    print()
    # 창 하나(첫 창 1981-05 시작)의 세금 내역
    dv = [DIV_YIELD / 12] * N_MONTHS
    o, tax, refunds, acc = run_window(pr[:WIN], dv[:WIN], cal[:WIN], C)
    a, ta = run_window_A(pr[:WIN], dv[:WIN], C)
    print("[표 4] 첫 창(1981-05 시작) 끝에서 낸 세금과 받은 환급(만 원)")
    print(f"  세전 평가액 {o['pre'] / 1e4:,.0f}")
    print(f"  A 매도세 {ta / 1e4:,.0f}  -> 세후 {a / 1e4:,.0f}")
    print(f"  B 매도세 {tax['B'] / 1e4:,.0f}  -> 세후 {o['B'] / 1e4:,.0f}")
    print(f"  C ISA 9.9% + 넘침 계좌 세금 {tax['C'] / 1e4:,.0f}  -> 세후 {o['C'] / 1e4:,.0f}"
          f"  (ISA 안 {acc['Cisa']['V'] / 1e4:,.0f}, 넘침 {acc['Cof']['V'] / 1e4:,.0f})")
    print(f"  D 연금소득세 5.5% + 넘침 세금 {tax['D'] / 1e4:,.0f}, 받은 환급 합계 {refunds / 1e4:,.0f}  -> 세후 {o['D'] / 1e4:,.0f}")


if __name__ == "__main__":
    main()
