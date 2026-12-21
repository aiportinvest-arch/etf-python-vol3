"""14장 직접 해 볼 것: '쉬운 시작' 질문 여섯 개 가운데 계산이 들어가는 문항을 코드로 다시 세운다.

표준 라이브러리만 쓴다. 사이트 소스는 보지 못했으므로 화면 글자·숫자에서 거꾸로 세운 재현이다.
  1) 동전 문항(질문 3): CRRA 효용에서 '그 도박은 받고 한 단계 더 나쁜 도박은 거절하는 γ' 경계를 푼다.
  2) 골짜기 문항(질문 4): 두 최대낙폭 가운데 깊은 쪽으로 견딜 수 있는 모델을 고르고 한 단계 아래까지 묶는다.
  3) 동전 γ 의 '참고' 줄: 가상 월 수익으로 확실성등가(CE) 1위·2위를 낸다(범위에는 쓰지 않음).
  4) 행동 문항(질문 5·6): 화면의 위기 숫자로 주식 칸 손실을 어림하고, 골짜기 답과 어긋나는지 점검한다(이 판의 가설).
인자: python ch14_try.py [앞면 이익(억 원 대비, 기본 0.30)] [총자산 배수 W(기본 1)]
"""
import math
import random
import sys

sys.stdout.reconfigure(encoding="utf-8")
GAIN = float(sys.argv[1]) if len(sys.argv) > 1 else 0.30
WEALTH = float(sys.argv[2]) if len(sys.argv) > 2 else 1.0

# ---- 화면에서 옮긴 값 [사이트 표시값] ------------------------------------------
COIN = [("안 함", None), ("-1,000만", 0.10), ("-1,500만", 0.15), ("-2,000만", 0.20), ("-2,500만", 0.25)]
SITE_BOUNDS = {"안 함": "γ > 6.33", "-1,000만": "γ 3.30 ~ 6.33", "-1,500만": "γ 1.67 ~ 3.30",
               "-2,000만": "γ 0.66 ~ 1.67", "-2,500만": "γ ≤ 0.66"}
GRID = [0.5, 0.66, 1, 1.05, 1.5, 1.67, 2, 2.35, 3, 3.3, 4, 4.57, 5, 6.33, 6.5, 8, 10]   # 12장 γ 격자
MDD = {  # 모델: (원화 2001~, 달러 1934~) 최대낙폭 %
    1: (-9.4, -14.1), 2: (-11.1, -17.5), 3: (-12.9, -25.4), 4: (-19.5, -35.8), 5: (-33.5, -51.0)}
VALLEYS = [-10, -20, -35, -50]
SITE_RANGE = {-10: "모델 1", -20: None, -35: "모델 2~3", -50: "모델 3~4"}       # None = 캡처 없음
SITE_REF = {8: (3, 2), 2.35: (5, 4), 0.66: (5, 4)}                                  # γ: (CE 1위, 2위)
WEIGHTS = {1: [0.15, 0.05, 0.60, 0.20], 2: [0.25, 0.10, 0.55, 0.10], 3: [0.35, 0.15, 0.50, 0.0],
           4: [0.50, 0.20, 0.30, 0.0], 5: [0.70, 0.30, 0.0, 0.0]}
CRISIS_LOW = {"2020 코로나": (-15.2, -19.8), "2022 금리 급등": (-9.3, -23.1)}           # 질문 5 그림: 월말 최저
SITE_CRISIS = {"2020 코로나": [-2.4, -5.2, -7.9, -11.8, -17.5], "2022 금리 급등": [-7.7, -10.0, -12.4, -13.9, -16.5]}


# ---- 1. 동전 문항: CRRA 효용과 무차별 γ ----------------------------------------------
def u(x, g):
    """CRRA 효용. γ=1 이면 로그."""
    return math.log(x) if abs(g - 1) < 1e-12 else (x ** (1 - g) - 1) / (1 - g)


def gamble_gain(g, loss, gain=GAIN, w=WEALTH):
    """반반 도박의 기대효용 - 안 할 때의 효용. 양수면 받는다. 1억 원을 1로 둔 단위.
    CRRA 는 금액 배율에 무관하므로 총자산 w 로 나눠(지금 = 1) 계산한다. 큰 γ 에서 숫자가 뭉개지지 않게 하려는 것."""
    return 0.5 * u(1 + gain / w, g) + 0.5 * u(1 - loss / w, g) - u(1.0, g)


def indiff_gamma(loss, gain=GAIN, w=WEALTH, lo=0.01, hi=200.0):
    """기대효용 차가 0이 되는 γ 를 이분법으로 찾는다. γ 가 커질수록 차는 줄어든다(단조)."""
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
    """보기마다 (아래 경계, 위 경계): 그 도박은 받고(γ < 자기 경계), 한 단계 나쁜 도박은 거절(γ > 다음 경계)."""
    b = [indiff_gamma(L, gain, w) for _, L in COIN[1:]]          # 손실 10, 15, 20, 25% 의 경계
    out = {"안 함": (b[0], math.inf)}
    for i, (name, _) in enumerate(COIN[1:]):
        out[name] = (b[i + 1] if i + 1 < len(b) else 0.0, b[i])
    return out, b


def ce_gamble(g, loss, gain=GAIN, w=WEALTH):
    """도박의 확실성등가(만 원): 같은 효용을 주는 확실한 금액 - 지금 금액."""
    eu = 0.5 * u(w + gain, g) + 0.5 * u(w - loss, g)
    x = math.exp(eu) if abs(g - 1) < 1e-12 else (eu * (1 - g) + 1) ** (1 / (1 - g))
    return (x - w) * 10000


# ---- 2. 골짜기 문항: 범위 규칙 ---------------------------------------------------------
def deeper(m):
    return min(MDD[m])


def valley_range(v, neighbor=True, use="deeper", strict=False):
    """골짜기 v(%)를 견딜 수 있는 가장 위 모델 top 을 찾고, 한 단계 아래까지 묶는다. 모델 1은 늘 남는다."""
    pick = {"deeper": deeper, "krw": lambda m: MDD[m][0], "usd": lambda m: MDD[m][1]}[use]
    ok = [m for m in range(1, 6) if (pick(m) > v if strict else pick(m) >= v)]
    top = max(ok) if ok else 1
    lo = max(1, top - 1) if neighbor else top
    return lo, top


def reason(v):
    lo, top = valley_range(v)
    nxt = top + 1
    if nxt > 5:
        return f"골짜기 -> 모델 5까지 (제외 없음)"
    krw, usd = MDD[nxt]
    src = "장기 달러 계산(1934~)" if usd < krw else "원화 표본(2001~)"
    return f"골짜기 -> 모델 {top}까지 — {src} 최대낙폭 {deeper(nxt)}%가 선택한 {v}%보다 깊어 모델 {nxt} 이상 제외"


def label(lo, top):
    return f"모델 {top}" if lo == top else f"모델 {lo}~{top}"


# ---- 3. 참고 줄: 가상 월 수익으로 CE 순위 ------------------------------------------------
def make_krw(seed=20260923, T=308):
    """13장 ch13_try.make_krw 와 같은 가상 자료(파일을 import 하지 않도록 같은 식을 다시 적음)."""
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
    """12장 ce 와 같은 식: 월 (1+r)의 멱평균을 연율화."""
    if any(1 + x <= 0 for x in r):
        return -1.0
    if g == 1:
        m = math.exp(sum(math.log(1 + x) for x in r) / len(r))
    else:
        m = (sum((1 + x) ** (1 - g) for x in r) / len(r)) ** (1 / (1 - g))
    return m ** 12 - 1


# ---- 실행 ---------------------------------------------------------------------------------
def main():
    print(f"설정: 앞면 +{GAIN * 10000:,.0f}만 원, 투자금 1억 원, 총자산 = 투자금 x {WEALTH:g}, 반반 확률, CRRA 효용")

    print("\n표 1. 무차별 γ (그 도박을 받는 것과 안 하는 것이 같은 γ)")
    ivals, b = coin_intervals()
    for (name, L), g in zip(COIN[1:], b):
        print(f"뒷면 {name}: γ* = {g:.4f} (반올림 {g:.2f}, 버림 {math.floor(g * 100) / 100:.2f})")

    print("\n표 2. 보기별 γ 구간: 이 판의 풀이 vs 화면")
    for name, _ in COIN:
        lo, hi = ivals[name]
        mine = (f"γ > {lo:.2f}" if hi == math.inf else f"γ ≤ {hi:.2f}" if lo == 0 else f"γ {lo:.2f} ~ {hi:.2f}")
        print(f"{name:>9} | 이 판: {mine:<16} | 화면: {SITE_BOUNDS[name]}")

    print("\n표 3. 보기마다 대표 γ (가운데 보기는 두 경계의 기하평균) 와 12장 γ 격자")
    reps = {}
    for name, _ in COIN:
        lo, hi = ivals[name]
        if hi == math.inf:
            rep, how = 8, "화면 참고 줄 값(위 경계 없음)"
        elif lo == 0:
            rep, how = 0.66, "화면 참고 줄 값(아래 경계 없음)"
        else:
            rep, how = math.sqrt(lo * hi), "sqrt(아래 x 위)"
        reps[name] = rep
        near = min(GRID, key=lambda x: abs(x - rep))
        print(f"{name:>9} | 대표 γ {rep:.3f} ({how}) | 가장 가까운 격자점 {near} | 차 {rep - near:+.3f}")

    print("\n표 4. 대표 γ 에서 다섯 도박의 확실성등가(만 원): 자기 보기까지는 +, 다음 보기는 - 여야 한다")
    print("보기 \\ 도박 | " + " | ".join(n for n, _ in COIN[1:]))
    for name, _ in COIN:
        g = reps[name]
        cells = [f"{ce_gamble(g, L):+,.0f}" for _, L in COIN[1:]]
        print(f"{name:>9} (γ {g:.2f}) | " + " | ".join(cells))

    print("\n표 5. 골짜기 -> 범위: 이 판의 규칙 vs 화면")
    print("판정용 최대낙폭(깊은 쪽): " + ", ".join(f"모델 {m} {deeper(m)}%" for m in range(1, 6)))
    for v in VALLEYS:
        lo, top = valley_range(v)
        site = SITE_RANGE[v]
        verdict = "캡처 없음(확인하지 못함)" if site is None else ("같음" if site == label(lo, top) else "다름")
        print(f"골짜기 {v}% (1억 -> {10000 * (100 + v) / 100:,.0f}만 원) | 이 판: {label(lo, top)} | 화면: {site or '-'} | {verdict}")
        print(f"    이유 줄: {reason(v)}")

    print("\n표 6. 골짜기를 1%p 씩 바꿔 보면 범위가 바뀌는 자리")
    prev = None
    for v in range(-5, -61, -1):
        cur = valley_range(v)
        if cur != prev:
            print(f"골짜기 {v}% 부터: {label(*cur)}")
            prev = cur

    print("\n표 7. 참고 줄: 가상 원화 월 수익(13장과 같은 자료)의 확실성등가 1위·2위 (이 판의 실행)")
    X = make_krw()
    R = {m: run(X, WEIGHTS[m]) for m in range(1, 6)}
    for g in (0.5, 0.66, 1.05, 2.35, 4.57, 8, 10):
        ces = sorted(((ce(R[m], g), m) for m in range(1, 6)), reverse=True)
        (c1, m1), (c2, m2) = ces[0], ces[1]
        site = SITE_REF.get(g)
        stxt = f" | 화면: 1위 모델 {site[0]}, 2위 모델 {site[1]}" if site else ""
        print(f"γ {g:<5} | 1위 모델 {m1} ({100 * c1:.2f}%) 2위 모델 {m2} ({100 * c2:.2f}%) 차 {100 * (c1 - c2):.2f}%p{stxt}")

    print("\n표 8. 질문 5 그림의 위기 최저점으로 어림한 '주식 칸만의' 손실 vs 화면 위기 구간 손익(숫자 표)")
    for k, (us, kr) in CRISIS_LOW.items():
        est = [WEIGHTS[m][0] * us + WEIGHTS[m][1] * kr for m in range(1, 6)]
        print(f"{k} | 어림: " + " ".join(f"M{m} {e:.1f}%" for m, e in zip(range(1, 6), est)))
        print(f"{'':>12} | 화면: " + " ".join(f"M{m} {s}%" for m, s in zip(range(1, 6), SITE_CRISIS[k])))

    print("\n표 9. 질문 6(1년 -20%)과 골짜기 답의 어긋남 점검 (이 판의 가설 규칙, 사이트 규칙 아님)")
    acts = ["전부 판다", "일부 판다", "그대로 둔다", "더 산다"]
    print("골짜기 \\ 질문 6 | " + " | ".join(acts))
    for v in VALLEYS:
        cells = []
        for a in acts:
            sells = a in ("전부 판다", "일부 판다")
            if v <= -20 and a == "전부 판다":
                cells.append("어긋남")
            elif v <= -35 and sells:
                cells.append("어긋남")
            else:
                cells.append("-")
        print(f"{v}% | " + " | ".join(cells))


if __name__ == "__main__":
    main()
