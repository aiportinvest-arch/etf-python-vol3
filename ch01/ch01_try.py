"""1장 직접 해 볼 것: 매달 적립(DCA)의 끝 배수와 가는 길의 최악.

표준 라이브러리만 쓴다. 가상 월 수익률(난수 씨앗 1, 1,200달)을 만들고
원래 책의 dca(누적합 방식)·irr(이분법)·inside_stats(이중 반복문)·dist 를 다시 적는다.
인자: python ch01_try.py [월평균] [급락확률] [보수]  (기본 0.0095 0.01 0.001)
"""
import math
import random
import statistics
import sys

MU = float(sys.argv[1]) if len(sys.argv) > 1 else 0.0095   # 월 평균 수익률
P_CRASH = float(sys.argv[2]) if len(sys.argv) > 2 else 0.01  # 급락이 섞일 확률(달마다)
FEE = float(sys.argv[3]) if len(sys.argv) > 3 else 0.001    # 연 보수
SIGMA, CRASH, T = 0.042, -0.15, 1200


# ---- 1. 가상 월 수익률 ----------------------------------------------------
def make_returns(mu=MU, p_crash=P_CRASH, seed=1, T=T):
    rng = random.Random(seed)
    r = []
    for _ in range(T):
        x = rng.gauss(mu, SIGMA)
        if rng.random() < p_crash:
            x += CRASH
        r.append(max(x, -0.95))
    return r


# ---- 2. 누적합 방식(원래 책 dca 와 같은 식) ------------------------------
def dca_fast(r, years, fee=FEE):
    x = [v - fee / 12 for v in r]
    n, T = years * 12, len(x)
    L = [0.0]
    for v in x:
        L.append(L[-1] + math.log1p(v))            # L[t] = 달 t 직전까지의 로그 성장
    G = [math.exp(v) for v in L]
    C = [0.0]
    for t in range(T):
        C.append(C[-1] + 1 / G[t])                 # C[t] = sum_{k<t} 1/G[k]
    out = []
    for s in range(T - n + 1):
        e = s + n
        value = G[e] * (C[e] - C[s])
        lump = math.exp((L[e] - L[s]) * 12 / n) - 1
        out.append((s, value / n, value, lump))
    return out


# ---- 3. 반복문 방식(검산용) ---------------------------------------------
def dca_loop(r, years, s, fee=FEE):
    v = 0.0
    for i in range(years * 12):
        v = (v + 1) * (1 + r[s + i] - fee / 12)
    return v


# ---- 4. 적립 수익률: 이분법 70번 ------------------------------------------
def irr(value, n):
    lo, hi = -0.2, 0.2
    for _ in range(70):
        x = (lo + hi) / 2
        f = sum((1 + x) ** k for k in range(1, n + 1)) - value
        if f > 0:
            hi = x
        else:
            lo = x
    return (1 + (lo + hi) / 2) ** 12 - 1


# ---- 5. 가는 길의 최악 ---------------------------------------------------
def path(r, years, s, fee=FEE):
    v, q = 0.0, []
    for i in range(years * 12):
        v = (v + 1) * (1 + r[s + i] - fee / 12)
        q.append(v / (i + 1))                      # 평가액 / 그때까지 납입액
    return q


def inside_stats(r, years, fee=FEE):
    n = years * 12
    worst, worst_s, longest, longest_s = math.inf, None, 0, None
    for s in range(len(r) - n + 1):
        mn, run, below = math.inf, 0, 0
        for q in path(r, years, s, fee):
            mn = min(mn, q)
            run = run + 1 if q < 1 else 0
            below = max(below, run)
        if mn < worst:
            worst, worst_s = mn, s
        if below > longest:
            longest, longest_s = below, s
    return worst, worst_s, longest, longest_s


def pct(xs, q):
    xs = sorted(xs)
    k = (len(xs) - 1) * q / 100
    f = math.floor(k)
    c = min(f + 1, len(xs) - 1)
    return xs[f] + (xs[c] - xs[f]) * (k - f)


def dist(rows, years, T):
    m = [row[1] for row in rows]
    return {"n": len(rows), "n_nonoverlap": T // (12 * years),
            "p5": pct(m, 5), "p50": pct(m, 50), "p95": pct(m, 95),
            "below": sum(v < 1 for v in m) / len(m)}


def main():
    r = make_returns()
    print(f"설정: 월평균 {MU:.4f}, 월 표준편차 {SIGMA}, 급락 확률 {P_CRASH}, 급락 {CRASH}, 보수 {FEE:.3%}, 달 수 {T}")
    print(f"가상 자료 요약: 연 산술평균 {statistics.mean(r) * 12:.1%}, 연 변동성 {statistics.pstdev(r) * math.sqrt(12):.1%}, "
          f"-10% 아래 달 {sum(v < -0.10 for v in r)}개")

    rows20 = dca_fast(r, 20)
    d0 = abs(rows20[0][2] - dca_loop(r, 20, 0))
    d1 = abs(rows20[-1][2] - dca_loop(r, 20, rows20[-1][0]))
    print(f"검산: 누적합 방식과 반복문 방식의 차이(첫 창, 마지막 창) = {d0:.2e}, {d1:.2e}")
    print()
    print("적립 기간 | 겹치는 창 | 겹치지 않는 창 | 배수 5% | 중앙값 | 95% | 원금 아래 창 | 경로 안 최저(시작) | 원금 아래 최장(시작)")
    for y in (10, 20, 30):
        rows = dca_fast(r, y)
        d = dist(rows, y, len(r))
        w, ws, lg, ls = inside_stats(r, y)
        print(f"{y}년 | {d['n']} | {d['n_nonoverlap']} | {d['p5']:.2f} | {d['p50']:.2f} | {d['p95']:.2f} | "
              f"{d['below']:.1%} | {w:.2f}({ws}) | {lg}개월({ls})")
    print()
    srt = sorted(rows20, key=lambda row: row[1])
    print("20년 창 | 시작 달(번호) | 배수 | 적립 IRR(연) | 같은 기간 거치식(연)")
    for name, row in (("최악", srt[0]), ("중앙", srt[len(srt) // 2]), ("최고", srt[-1])):
        print(f"{name} | {row[0]} | {row[1]:.2f} | {irr(row[2], 240):.1%} | {row[3]:.1%}")
    lump_win = sum(row[3] > irr(row[2], 240) for row in rows20[::12]) / len(rows20[::12])
    print(f"20년 창(12달 간격 {len(rows20[::12])}개)에서 거치식 연수익이 적립 IRR보다 높은 비율 = {lump_win:.0%}")
    worst = srt[0][0]
    print(f"최악 창의 끝 5년 동안 -10% 아래 달 수 = {sum(v < -0.10 for v in r[worst + 180: worst + 240])}, "
          f"처음 5년 = {sum(v < -0.10 for v in r[worst: worst + 60])}")


if __name__ == "__main__":
    main()
