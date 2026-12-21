"""9장 직접 해 볼 것: 논문의 롱숏 프리미엄이 롱온리 상품에 얼마나 남나, 그리고 그것을 확인하는 데 몇 년이 드나.

표준 라이브러리만 쓴다. 가상 자료(난수 씨앗 9)로
 1) 팩터마다 롱숏과 롱온리(-시장)를 만들고 원래 코드의 보수·회전율 비용을 뺀 뒤 summ(평균, t, t=2에 필요한 개월)을 잰다.
 2) 잔차 변동성 연 5%인 상품의 알파를 몇 년 자료로 얼마나 좁힐 수 있는지 식과 모의실험으로 잰다.
 3) 원래 ols_nw(뉴이-웨스트 회귀)를 그대로 옮겨 가상 팩터 ETF 넷을 6팩터 회귀에 넣는다.
인자: python ch09_try.py [모멘텀 회전율] [거래비용]  (기본 1.50 0.001)
"""
import math
import random
import sys

FEE = 0.0015
TC = float(sys.argv[2]) if len(sys.argv) > 2 else 0.001
TURN = {"value": 0.30, "size": 0.20, "profitability": 0.30, "momentum": 1.50, "lowvol": 0.50}
if len(sys.argv) > 1:
    TURN["momentum"] = float(sys.argv[1])
NAMES = {"value": "가치", "size": "소형", "profitability": "수익성", "momentum": "모멘텀", "lowvol": "저변동성"}
# 롱숏 연 평균, 롱숏 연 변동성, 롱숏 가운데 롱온리로 옮겨지는 몫, 롱온리의 시장 베타
SPEC = {"value": (0.040, 0.11, 0.75, 1.05), "size": (0.020, 0.10, 0.80, 1.10),
        "profitability": (0.035, 0.08, 0.45, 0.95), "momentum": (0.090, 0.15, 0.50, 1.05),
        "lowvol": (0.020, 0.12, 0.30, 0.75)}
MKT_MU, MKT_SD, RF = 0.06, 0.15, 0.003   # 시장 초과수익(연), 시장 변동성(연), 무위험 월 수익
T = 757                                    # 1963-07..2026-07 과 같은 달 수


# ---- 1. 가상 자료 -----------------------------------------------------------
def make_factors(seed=9, T=T, phi=0.10):
    rng = random.Random(seed)
    mkt = [MKT_MU / 12 + MKT_SD / math.sqrt(12) * rng.gauss(0, 1) for _ in range(T)]
    ls, lo = {}, {}
    for f, (mu, sd, share, beta) in SPEC.items():
        x, prev = [], 0.0
        for t in range(T):
            prev = phi * prev + math.sqrt(1 - phi ** 2) * rng.gauss(0, 1)   # 약한 자기상관(AR1)
            x.append(mu / 12 + sd / math.sqrt(12) * prev)
        ls[f] = x
        # 롱온리 - 시장 = 롱숏의 일부 + (베타-1) × 시장 초과수익 + 고유 잡음(연 2%)
        lo[f] = [share * x[t] + (beta - 1) * mkt[t] + 0.02 / math.sqrt(12) * rng.gauss(0, 1) for t in range(T)]
    return mkt, ls, lo


# ---- 2. 원래 summ 과 nw_t ----------------------------------------------------
def mean_sd(x):
    m = sum(x) / len(x)
    return m, math.sqrt(sum((v - m) ** 2 for v in x) / (len(x) - 1))


def nw_t(x, lag=12):
    n = len(x)
    m = sum(x) / n
    d = [v - m for v in x]
    s = sum(v * v for v in d) / n
    for k in range(1, lag + 1):
        w = 1 - k / (lag + 1)                                    # 바틀렛 가중치
        s += 2 * w * sum(d[t] * d[t - k] for t in range(k, n)) / n
    return m / math.sqrt(s / n)


def summ(x, lag=12):
    m, sd = mean_sd(x)
    return {"ann_mean": m * 12, "t": m / (sd / math.sqrt(len(x))), "t_nw": nw_t(x, lag), "n": len(x),
            "months_for_t2": (2 * sd / m) ** 2 if m > 0 else None}


def cost_month(f, fee=FEE, tc=TC, turn=None):
    turn = TURN if turn is None else turn
    return (fee + tc * turn[f]) / 12


# ---- 3. 원래 ols_nw: 행렬 계산을 리스트로 --------------------------------------
def inv(A):
    n = len(A)
    M = [row[:] + [1.0 if i == j else 0.0 for j in range(n)] for i, row in enumerate(A)]
    for c in range(n):
        p = max(range(c, n), key=lambda r: abs(M[r][c]))
        M[c], M[p] = M[p], M[c]
        piv = M[c][c]
        M[c] = [v / piv for v in M[c]]
        for r in range(n):
            if r != c and M[r][c] != 0:
                k = M[r][c]
                M[r] = [a - k * b for a, b in zip(M[r], M[c])]
    return [row[n:] for row in M]


def matmul(A, B):
    return [[sum(A[i][k] * B[k][j] for k in range(len(B))) for j in range(len(B[0]))] for i in range(len(A))]


def ols_nw(y, X, lag=12):
    X = [[1.0] + list(row) for row in X]
    n, k = len(y), len(X[0])
    XtX = [[sum(X[t][i] * X[t][j] for t in range(n)) for j in range(k)] for i in range(k)]
    Xty = [sum(X[t][i] * y[t] for t in range(n)) for i in range(k)]
    XtX_inv = inv(XtX)
    b = [sum(XtX_inv[i][j] * Xty[j] for j in range(k)) for i in range(k)]
    e = [y[t] - sum(X[t][i] * b[i] for i in range(k)) for t in range(n)]
    u = [[X[t][i] * e[t] for i in range(k)] for t in range(n)]
    S = [[sum(u[t][i] * u[t][j] for t in range(n)) / n for j in range(k)] for i in range(k)]
    for l in range(1, lag + 1):
        w = 1 - l / (lag + 1)
        G = [[sum(u[t][i] * u[t - l][j] for t in range(l, n)) / n for j in range(k)] for i in range(k)]
        S = [[S[i][j] + w * (G[i][j] + G[j][i]) for j in range(k)] for i in range(k)]
    V = matmul(matmul(XtX_inv, S), XtX_inv)
    return b, [math.sqrt(n * V[i][i]) for i in range(k)]


# ---- 4. 알파 구간의 폭: 식과 모의실험 -------------------------------------------
def ci_halfwidth(years, resid_ann=0.05):
    n = years * 12
    return 1.96 * resid_ann / math.sqrt(12) / math.sqrt(n) * 12


def ci_sim(years, reps=400, resid_ann=0.05, seed=91):
    """시장 한 팩터 회귀(참 알파 0)를 reps 번 돌려 연 알파 추정치의 2.5~97.5% 폭의 절반."""
    rng = random.Random(seed)
    n = years * 12
    est = []
    for _ in range(reps):
        x = [MKT_MU / 12 + MKT_SD / math.sqrt(12) * rng.gauss(0, 1) for _ in range(n)]
        y = [0.9 * v + resid_ann / math.sqrt(12) * rng.gauss(0, 1) for v in x]
        mx, my = sum(x) / n, sum(y) / n
        beta = sum((a - mx) * (c - my) for a, c in zip(x, y)) / sum((a - mx) ** 2 for a in x)
        est.append((my - beta * mx) * 12)
    est.sort()
    return (est[int(0.975 * reps) - 1] - est[int(0.025 * reps)]) / 2


# ---- 5. 가상 팩터 ETF 넷: 6팩터 회귀 ------------------------------------------
FAC = ["Mkt-RF", "SMB", "HML", "RMW", "CMA", "Mom"]
FAC_MS = {"Mkt-RF": (0.06, 0.15), "SMB": (0.01, 0.10), "HML": (0.02, 0.10), "RMW": (0.03, 0.07),
          "CMA": (0.02, 0.07), "Mom": (0.05, 0.15)}
# 가상 ETF: 참 연 알파, 6팩터 노출(시장, 규모, 가치, 수익성, 투자, 모멘텀), 대응 팩터
ETFS = {"VLUE형": (-0.004, [1.00, 0.10, 0.45, 0.05, 0.10, -0.15], "value"),
        "MTUM형": (-0.005, [1.00, -0.05, -0.10, 0.10, 0.00, 0.40], "momentum"),
        "QUAL형": (-0.003, [0.98, -0.10, -0.05, 0.35, 0.05, 0.05], "profitability"),
        "USMV형": (-0.006, [0.73, -0.10, 0.15, 0.20, 0.25, 0.05], "lowvol")}


def make_etf_panel(seed=19, n=176, resid_ann=0.05):
    rng = random.Random(seed)
    F = {k: [m / 12 + s / math.sqrt(12) * rng.gauss(0, 1) for _ in range(n)] for k, (m, s) in FAC_MS.items()}
    X = [[F[k][t] for k in FAC] for t in range(n)]
    out = {}
    for name, (alpha, beta, f) in ETFS.items():
        prev, y, yp = 0.0, [], []
        for t in range(n):
            prev = 0.2 * prev + math.sqrt(1 - 0.04) * rng.gauss(0, 1)      # 잔차에 자기상관
            sys_part = sum(b * X[t][i] for i, b in enumerate(beta))
            y.append(alpha / 12 + sys_part + resid_ann / math.sqrt(12) * prev)
            yp.append(sys_part + resid_ann / math.sqrt(12) * rng.gauss(0, 1))  # 같은 노출의 논문 롱온리(참 알파 0, 비용 전)
        out[name] = (y, yp, f)
    return X, F, out


def main():
    sys.stdout.reconfigure(encoding="utf-8")  # 출력 파일을 UTF-8로
    print(f"설정: 보수 연 {FEE:.2%}, 거래비용 회전율1당 {TC:.2%}, 회전율 {TURN}, 달 수 {T}, 씨앗 9")
    mkt, ls, lo = make_factors()
    print()
    print("[표 1] 팩터 | 롱숏(연) | 롱온리-시장, 비용 뒤(연) | 보존율 | 비용(연) | t(단순) | t(뉴이-웨스트) | t=2에 필요한 기간(롱온리) | 최근 10년 t")
    for f in SPEC:
        net = [v - cost_month(f) for v in lo[f]]
        a, b = summ(ls[f]), summ(net)
        last = summ(net[-120:])
        keep = f"{b['ann_mean'] / a['ann_mean']:.0%}" if a["ann_mean"] > 0 else "롱숏이 음수"
        need = f"{b['months_for_t2'] / 12:.0f}년" if b["months_for_t2"] else "부호가 음수라 계산 안 함"
        print(f"  {NAMES[f]} | {a['ann_mean']:+.1%} | {b['ann_mean']:+.1%} | {keep} | {cost_month(f) * 12:.2%} | "
              f"{b['t']:.2f} | {b['t_nw']:.2f} | {need} | {last['t_nw']:.2f}")
    print()
    print("[표 1-2] 롱온리-시장(비용 뒤)을 시장 초과수익에 회귀 | 팩터 | 기울기(베타-1) | 절편(연, 베타 보정 뒤) | 보존율(베타 보정 뒤)")
    for f in SPEC:
        net = [v - cost_month(f) for v in lo[f]]
        b, se = ols_nw(net, [[m] for m in mkt])
        lm = sum(ls[f]) / len(ls[f]) * 12
        print(f"  {NAMES[f]} | {b[1]:+.2f} | {b[0] * 12:+.1%} | {b[0] * 12 / lm:.0%}")
    print()

    print("[표 2] 자료 길이 | 연 알파 95% 구간 폭(±), 식 | 모의실험(400번)")
    for y in (5, 13, 30, 60):
        print(f"  {y}년 | ±{ci_halfwidth(y) * 100:.1f}%p | ±{ci_sim(y) * 100:.1f}%p")
    need = (1.96 * 0.05 / 0.003) ** 2  # 폭 = 1.96 × 잔차 변동성 ÷ √연수 를 연수에 대해 푼 값
    print(f"  구간 폭이 ±0.3%p 가 되려면: {need:,.0f}년")
    print()

    X, F, panel = make_etf_panel()
    print("[표 3] 가상 팩터 ETF 넷(176개월), 6팩터 뉴이-웨스트 회귀 | ETF | 참 알파 | 추정 알파(연) | 95% 구간 | 시장 베타 | "
          "시장 대비 연 차이 | 같은 회귀의 논문 롱온리 알파")
    mk = F["Mkt-RF"]
    for name, (y, yp, f) in panel.items():
        b, se = ols_nw(y, X)
        pb, pse = ols_nw(yp, X)
        lo_ci, hi_ci = (b[0] - 1.96 * se[0]) * 12, (b[0] + 1.96 * se[0]) * 12
        diff = (sum(y) - sum(mk)) / len(y) * 12
        print(f"  {name} | {ETFS[name][0]:+.1%} | {b[0] * 12:+.2%} | [{lo_ci:+.1%}, {hi_ci:+.1%}] | {b[1]:.2f} | "
              f"{diff:+.1%} | {pb[0] * 12:+.2%} (±{1.96 * pse[0] * 12:.1%})")


if __name__ == "__main__":
    main()
