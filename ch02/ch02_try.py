"""2장 직접 해 볼 것: 합성 커버드콜, 부풀린 VIX, k 보정과 표본 밖 검증, 은퇴 인출.

표준 라이브러리만 쓴다. 가상 지수(난수 씨앗 2, 440달)를 만들고 달마다 '진짜 변동성'을 정한다.
'실제' 커버드콜 = 진짜 변동성으로 매긴 콜을 판 결과(Cboe 지수 역할).
'가상 VIX' = 진짜 변동성 x (1.25 + AMP*sin(t/70) + 잡음). 첫 설계는 이 VIX 를 그대로 쓴다.
인자: python ch02_try.py [AMP]   (기본 0.10, 0 이면 부풀림이 시기와 상관없이 일정)
"""
import math
import random
import sys

AMP = float(sys.argv[1]) if len(sys.argv) > 1 else 0.10
T, CAL = 440, 143                      # 전체 달 수, 보정 구간(앞 143달 = 1990-02..2001-12 에 해당)
FEE_CC, FEE_IDX, OPT_COST = 0.0035, 0.001, 0.02
RF, Q = 0.03, 0.018                    # 단기금리, 배당수익률(연, 고정)
CAP, PASS = 0.01, 0.015                # 분배 상한(월), 통과 기준(연 수익률 차이)
GRID_K = [round(0.50 + 0.05 * i, 2) for i in range(11)]


# ---- 1. 블랙-숄즈 콜 -----------------------------------------------------
def ncdf(x):
    return 0.5 * (1 + math.erf(x / math.sqrt(2)))


def bs_call(S, K, T, r, q, s):
    d1 = (math.log(S / K) + (r - q + 0.5 * s * s) * T) / (s * math.sqrt(T))
    d2 = d1 - s * math.sqrt(T)
    return S * math.exp(-q * T) * ncdf(d1) - K * math.exp(-r * T) * ncdf(d2)


# ---- 2. 가상 시장: 지수, 진짜 변동성, 부풀린 VIX ---------------------------
def make_market(amp=AMP, seed=2):
    rng = random.Random(seed)
    S, vol, vix = [100.0], [], []
    v = 0.16
    for t in range(T):
        v = min(max(0.16 + 0.75 * (v - 0.16) + rng.gauss(0, 0.035), 0.08), 0.70)
        infl = 1.25 + amp * math.sin(t / 70) + rng.gauss(0, 0.04)
        vol.append(v)
        vix.append(v * infl)
        mu = 0.075 / 12 - 0.5 * v * v / 12                 # 가격 기대수익(배당 별도) 연 7.5% 언저리
        S.append(S[-1] * math.exp(mu + v / math.sqrt(12) * rng.gauss(0, 1)))
    return S, vol, vix


# ---- 3. 한 달의 커버드콜 (원래 simulate 와 같은 식) -----------------------
def simulate(S, iv, m, c, fee=FEE_CC, cost=OPT_COST, skew=1.0):
    out = []
    for t in range(1, len(S)):
        S0, S1 = S[t - 1], S[t]
        K = S0 * (1 + m)
        C = bs_call(S0, K, 1 / 12, math.log1p(RF), Q, iv[t - 1] * skew)
        prem = c * C * (1 - cost)
        div = S0 * Q / 12
        r_cc = (S1 - S0 + div + prem * (1 + RF / 12) - c * max(S1 - K, 0)) / S0 - fee / 12
        dist = (div + prem) / S0
        r_idx = (S1 - S0 + div) / S0 - FEE_IDX / 12
        out.append({"r_cc": r_cc, "dist": dist, "r_price": r_cc - dist, "r_idx": r_idx})
    return out


def with_policy(rows, policy, cap=CAP):
    if policy != "capped":
        return rows
    return [{**o, "dist": min(o["dist"], cap), "r_price": o["r_cc"] - min(o["dist"], cap)} for o in rows]


def cagr(rs):
    g = 1.0
    for x in rs:
        g *= 1 + x
    return g ** (12 / len(rs)) - 1


def capture(rows):
    up = [o for o in rows if o["r_idx"] > 0]
    dn = [o for o in rows if o["r_idx"] <= 0]
    m = lambda xs, k: sum(o[k] for o in xs) / len(xs)
    return m(up, "r_cc") / m(up, "r_idx"), m(dn, "r_cc") / m(dn, "r_idx")


# ---- 4. k 보정과 표본 밖 검증 --------------------------------------------
def diff(S, vix, vol, m, k, a, b):
    syn = [o["r_cc"] for o in simulate(S, vix, m, 1.0, 0.0, 0.0, k)][a:b]
    act = [o["r_cc"] for o in simulate(S, vol, m, 1.0, 0.0, 0.0, 1.0)][a:b]
    return cagr(syn) - cagr(act)


def calibrate(S, vol, vix):
    cal = {k: diff(S, vix, vol, 0.02, k, 0, CAL) for k in GRID_K}
    oos = {k: diff(S, vix, vol, 0.02, k, CAL, T) for k in GRID_K}
    k_star = min(GRID_K, key=lambda k: abs(cal[k]))
    return cal, oos, k_star


# ---- 5. 은퇴 세 사람: A 분배금, B 지수를 팔아 같은 돈, C 처음 원금의 4% ---
def retirement(rows, start, n=240, infl=0.025):
    a = b = c = 1.0
    for t in range(start, start + n):
        o = rows[t]
        pay = a * o["dist"]
        a = a * (1 + o["r_price"])
        b = max(b * (1 + o["r_idx"]) - pay, 0.0)
        c = max(c * (1 + o["r_idx"]) - 0.04 / 12, 0.0)
    real = (1 + infl) ** (-n / 12)
    return a * real, b * real, c * real


def median(xs):
    xs = sorted(xs)
    k = len(xs) // 2
    return xs[k] if len(xs) % 2 else (xs[k - 1] + xs[k]) / 2


def main():
    S, vol, vix = make_market()
    print(f"설정: 달 수 {T}, 보정 구간 앞 {CAL}달, 부풀림 진폭 AMP={AMP}, 통과 기준 ±{PASS:.1%}")
    print(f"가상 자료: 진짜 변동성 평균 {sum(vol) / T:.1%}, 가상 VIX 평균 {sum(vix) / T:.1%}, "
          f"VIX/진짜 평균 보정 구간 {sum(vix[t] / vol[t] for t in range(CAL)) / CAL:.3f}, "
          f"검증 구간 {sum(vix[t] / vol[t] for t in range(CAL, T)) / (T - CAL):.3f}")
    print(f"첫 설계(k=1.00) 2% 외가격 합성 - 실제 = {diff(S, vix, vol, 0.02, 1.0, 0, T):+.2%}/년 (전체 구간)")
    print()
    cal, oos, k_star = calibrate(S, vol, vix)
    print("k | 보정 구간 차이 | 검증 구간 차이 | 판정")
    for k in GRID_K:
        print(f"{k:.2f} | {cal[k]:+.2%} | {oos[k]:+.2%} | {'통과' if abs(oos[k]) <= PASS else '실패'}")
    print(f"보정 구간에서 고른 k* = {k_star:.2f}")
    atm = diff(S, vix, vol, 0.0, k_star, 0, T)
    print(f"k* 로 등가격(ATM) 전체 구간 검증: 차이 {atm:+.2%} -> {'통과' if abs(atm) <= PASS else '실패'}")
    print()
    rows = with_policy(simulate(S, vix, 0.0, 1.0, skew=k_star), "capped")
    raw = simulate(S, vix, 0.0, 1.0, skew=k_star)
    up, dn = capture(rows)
    print("항목 | 값 (k*, 등가격, 덮는 비율 100%, 보수 0.35%, 옵션 비용 2%)")
    print(f"지수 총수익(연) | {cagr([o['r_idx'] for o in rows]):.1%}")
    print(f"커버드콜 총수익(연) | {cagr([o['r_cc'] for o in rows]):.1%}")
    print(f"분배율(전부 내줌, 연) | {sum(o['dist'] for o in raw) / len(raw) * 12:.1%}")
    print(f"분배율(상한 1%/월, 연) | {sum(o['dist'] for o in rows) / len(rows) * 12:.1%}")
    print(f"분배 뒤 원금 변화(상한, 연) | {cagr([o['r_price'] for o in rows]):.1%}")
    print(f"상승 포착률 | {up:.0%}")
    print(f"하락 포착률 | {dn:.0%}")
    print()
    starts = list(range(0, T - 240 + 1, 12))
    res = [retirement(rows, s) for s in starts]
    print(f"은퇴 20년(시작 {len(starts)}개, 12달 간격, 물가 연 2.5%로 실질화, 처음 원금 1)")
    print(f"A 커버드콜 분배금 사용: 남은 실질 원금 중앙값 {median([x[0] for x in res]):.2f}, 최소 {min(x[0] for x in res):.2f}")
    print(f"B 지수를 팔아 A와 같은 돈: 중앙값 {median([x[1] for x in res]):.2f}, 최소 {min(x[1] for x in res):.2f}")
    print(f"C 지수에서 처음 원금의 4%: 중앙값 {median([x[2] for x in res]):.2f}, 최소 {min(x[2] for x in res):.2f}")
    print(f"B가 A보다 많이 남은 창의 비율 = {sum(x[1] > x[0] for x in res) / len(res):.0%}")


if __name__ == "__main__":
    main()
