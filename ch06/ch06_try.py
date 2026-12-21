"""6장 직접 해 볼 것: 환헤지(H)와 환노출, 원화 투자자의 선택.

원래 코드 ch06_fx_hedge.py 의 build(두 계열 만들기), stats(성적과 확실성등가),
period(환율 상관·위기 달·60개월 창) 흐름을 표준 라이브러리만으로 다시 쓴다.

가상 자료(난수 씨앗 6, 1998-01 ~ 2026-08, 344개월):
- 주식(달러) 월 수익, 10년 국채(달러) 월 수익
- 환율 변화(원/달러, +면 원화 약세): 주식과 음의 상관, 주식이 -5% 넘게 빠진 달엔 원화가 더 약해진다
- 한미 단기금리차(carry): 원래 책의 구간 평균을 흉내 낸 네 구간(손으로 정함)

사용: python -I ch06_try.py [첫 구간 금리차]      기본 0.027
"""
import math
import random
import statistics
import sys

FEE, FRICTION = 0.001, 0.002          # 원래 코드 21줄과 같은 값
N = 344                               # 1998-01 ~ 2026-08
CARRY_FIRST = float(sys.argv[1]) if len(sys.argv) > 1 else 0.027
SEGMENTS = [(120, None), (144, 0.010), (36, 0.005), (44, -0.015)]   # (개월 수, 연 금리차). None = 첫 구간 값


def label(t):
    y, m = divmod(t, 12)
    return f"{1998 + y}-{m + 1:02d}"


def carry_path(first=CARRY_FIRST):
    out = []
    for n, v in SEGMENTS:
        out += [first if v is None else v] * n
    return out


# ---- 1. 가상 달러 수익률과 환율 ----------------------------------------
def make_data(seed=6, fx_beta=0.35, crisis_fx=0.03):
    rng = random.Random(seed)
    eq = [0.0075 + 0.044 * rng.gauss(0, 1) for _ in range(N)]
    bd = [0.0035 + 0.021 * rng.gauss(0, 1) for _ in range(N)]
    fx = []
    for t in range(N):
        f = -fx_beta * (eq[t] - 0.0075) + 0.022 * rng.gauss(0, 1)
        if eq[t] <= -0.05:
            f += crisis_fx                       # 위기 달의 원화 추가 약세
        fx.append(f)
    mlog = statistics.mean(math.log1p(f) for f in fx)
    fx = [math.expm1(math.log1p(f) - mlog) for f in fx]   # 로그 평균을 빼서 끝 환율 = 처음 환율
    return eq, bd, fx


# ---- 2. 두 계열 만들기(원래 build 의 184-186줄) ------------------------
def build(eq, bd, fx, carry, friction=FRICTION, fee=FEE, hedge_ratio=1.0):
    """환노출 uh = (1+r)(1+fx)-1-보수, 환헤지 h = r + 금리차/12 - 마찰/12 - 보수.
    hedge_ratio 가 1보다 작으면 두 계열을 그 비율로 섞는다(부분 헤지)."""
    s = {}
    for name, r in (("eq", eq), ("bd", bd)):
        uh = [(1 + r[t]) * (1 + fx[t]) - 1 - fee / 12 for t in range(N)]
        h = [r[t] + carry[t] / 12 - friction / 12 - fee / 12 for t in range(N)]
        s[f"{name}_uh"] = uh
        s[f"{name}_h"] = [hedge_ratio * h[t] + (1 - hedge_ratio) * uh[t] for t in range(N)]
    return s


# ---- 3. 성적과 확실성등가(원래 stats) ----------------------------------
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
        """확실성등가: 월 (1+r)^(1-γ) 의 평균을 1/(1-γ) 제곱해 월 CE, 다시 12제곱해 연 CE."""
        m = statistics.mean((1 + x) ** (1 - g) for x in r)
        return (m ** (1 / (1 - g))) ** 12 - 1

    return {"cagr": w ** (12 / len(r)) - 1, "vol": statistics.stdev(r) * math.sqrt(12),
            "mdd": mdd, "under": longest, "ce3": ce(3), "ce5": ce(5)}


def corr(a, b):
    ma, mb = statistics.mean(a), statistics.mean(b)
    sa = math.sqrt(sum((x - ma) ** 2 for x in a))
    sb = math.sqrt(sum((y - mb) ** 2 for y in b))
    return sum((x - ma) * (y - mb) for x, y in zip(a, b)) / (sa * sb)


def roll_diff(h, uh, n=60):
    """n개월 창마다 (헤지 연수익 - 노출 연수익)."""
    out = []
    for s in range(len(h) - n + 1):
        ph = math.prod(1 + x for x in h[s:s + n]) ** (12 / n)
        pu = math.prod(1 + x for x in uh[s:s + n]) ** (12 / n)
        out.append(ph - pu)
    return out


def quant(x, q):
    xs = sorted(x)
    k = (len(xs) - 1) * q
    lo = int(k)
    return xs[lo] + (xs[min(lo + 1, len(xs) - 1)] - xs[lo]) * (k - lo)


def ann(r):
    return math.prod(1 + x for x in r) ** (12 / len(r)) - 1


def main():
    eq, bd, fx = make_data()
    carry = carry_path()
    s = build(eq, bd, fx, carry)
    print(f"가상 {N}개월({label(0)}~{label(N - 1)}), 씨앗 6, 첫 구간 금리차 {CARRY_FIRST:.1%}, 마찰 {FRICTION:.2%}, 보수 {FEE:.2%}")
    print(f"달러 기준: 주식 연 {ann(eq):.1%}, 채권 연 {ann(bd):.1%}, 원/달러 변화 누적 {math.prod(1 + x for x in fx) - 1:+.1%}")
    print()
    print("[표 1] 성적과 확실성등가")
    print("자산  방식    연수익   변동성   최대낙폭  물속(개월)  CE(γ=3)  CE(γ=5)")
    for a, an in (("eq", "주식"), ("bd", "채권")):
        for v, vn in (("uh", "환노출"), ("h", "환헤지")):
            st = stats(s[f"{a}_{v}"])
            print(f"{an}  {vn}  {st['cagr']:7.1%} {st['vol']:8.1%} {st['mdd']:9.1%} {st['under']:9d} {st['ce3']:9.1%} {st['ce5']:8.1%}")
    print()
    crash = [t for t in range(N) if eq[t] <= -0.05]
    print("[표 2] 환율과 함께 움직이는 정도")
    print(f"  환율 상관: 주식 {corr(eq, fx):+.2f}, 채권 {corr(bd, fx):+.2f}")
    print(f"  주식이 -5% 넘게 빠진 달 {len(crash)}개: 그 달 환율 변화 평균 {statistics.mean(fx[t] for t in crash):+.1%}"
          f", 주식(달러) 평균 {statistics.mean(eq[t] for t in crash):+.1%}")
    w12 = min(range(N - 11), key=lambda k: math.prod(1 + x for x in eq[k:k + 12]))
    seg = slice(w12, w12 + 12)
    print(f"  주식이 가장 나빴던 12개월({label(w12)}~{label(w12 + 11)}): 달러 {math.prod(1 + x for x in eq[seg]) - 1:+.1%}, "
          f"환노출 {math.prod(1 + x for x in s['eq_uh'][seg]) - 1:+.1%}, 환헤지 {math.prod(1 + x for x in s['eq_h'][seg]) - 1:+.1%}")
    print()
    print("[표 3] 60개월 창, 헤지 연수익 - 노출 연수익")
    for a, an in (("eq", "주식"), ("bd", "채권")):
        d = roll_diff(s[f"{a}_h"], s[f"{a}_uh"])
        print(f"  {an}: 창 {len(d)}개, 10% {quant(d, 0.1):+.1%}p, 중앙 {quant(d, 0.5):+.1%}p, 90% {quant(d, 0.9):+.1%}p, "
              f"헤지가 나은 창 {sum(v > 0 for v in d) / len(d):.0%}")
    print()
    print("[표 4] 구간별 금리차와 주식 (헤지 - 노출) 연 차이")
    start = 0
    for n, v in SEGMENTS:
        sl = slice(start, start + n)
        c = statistics.mean(carry[sl])
        dh = ann(s["eq_h"][sl]) - ann(s["eq_uh"][sl])
        print(f"  {label(start)}~{label(start + n - 1)}  금리차 {c:+.1%}p  헤지-노출 {dh:+.1%}p  같은 구간 환율 누적 {math.prod(1 + x for x in fx[sl]) - 1:+.1%}")
        start += n
    print()
    # 원래 책 숫자로 거꾸로 계산: 실제 H 상품이 모형보다 얼마나 더 비쌌나 [원래 책 값 숫자 사용]
    act, mod, months = -0.138, -0.108, 45
    gap = (math.log1p(act) - math.log1p(mod)) / (months / 12)
    print("[표 5] 원래 책의 검증 숫자로 거꾸로 잰 추가 비용(산수만)")
    print(f"  45개월 누적 실제 {act:+.1%}, 모형 {mod:+.1%} -> 연 {gap:+.2%}p 만큼 실제가 더 뒤졌다")
    print(f"  모형의 마찰 {FRICTION:.2%} 에 이것을 더하면 연 {FRICTION - gap:.2%} 수준이 실제와 맞는다")


if __name__ == "__main__":
    main()
