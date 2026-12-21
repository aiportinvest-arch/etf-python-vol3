"""13장 직접 해 볼 것: 공개 모델 5개의 표를 월 수익 열에서 다시 계산한다.

표준 라이브러리만 쓴다. 원자료가 없으므로 2001-01~2026-08(308달) 원화 가상 월 수익 네 칸
(미국 주식 원화, 한국 주식, 국고채 10년, 예금)과 1934-02~2026-08(1111달) 달러 가상 월 수익을 만든다.
사이트 표의 열(최대낙폭, 손실회복기간, 최악 12개월, 12개월 수익 하위 10%, 10년 연평균 10/50/90%)을
각각 함수로 계산하고, 마지막에 사이트에 적힌 값([사이트 표시값])끼리의 산수 점검을 한다.
인자: python ch13_try.py [재조정 방식 annual|monthly|none] [부트스트랩 경로 수]  (기본 annual 2000)
"""
import math
import random
import sys

sys.stdout.reconfigure(encoding="utf-8")

REBAL = sys.argv[1] if len(sys.argv) > 1 else "annual"
NPATH = int(sys.argv[2]) if len(sys.argv) > 2 else 2000
SEED = 20260923
FEE = [0.001, 0.001, 0.001, 0.0]            # 칸별 연 보수 (12장 FEE 와 같은 값)
COST = 0.001                                # 움직인 비중 1당 거래비용
MODELS = {                                   # 사이트 공개 모델 5개 + 비교 행 둘 (미국, 한국, 국고채, 예금)
    "M1": ("안정형", [0.15, 0.05, 0.60, 0.20]),
    "M2": ("안정추구형", [0.25, 0.10, 0.55, 0.10]),
    "M3": ("균형형", [0.35, 0.15, 0.50, 0.00]),
    "M4": ("성장형", [0.50, 0.20, 0.30, 0.00]),
    "M5": ("주식형", [0.70, 0.30, 0.00, 0.00]),
    "B60": ("60/40 기준", [0.42, 0.18, 0.40, 0.00]),
    "R0": ("예금", [0.00, 0.00, 0.00, 1.00]),
}
# 사이트 공개 모델 화면에 적힌 값 [사이트 표시값] (2026-12-18 캡처)
SITE = {  # 원화 MDD, 달러 MDD, 회복(개월), 최악12, 하위10%, 10년 10/50/90
    "M1": (-9.4, -14.1, 23, -7.8, 1.4, (4.2, 6.2, 6.9)),
    "M2": (-11.1, -17.5, 23, -10.0, 1.7, (5.8, 7.0, 7.7)),
    "M3": (-12.9, -25.4, 23, -12.4, 0.6, (7.1, 7.8, 8.8)),
    "M4": (-19.5, -35.8, 23, -17.1, -2.1, (7.6, 8.8, 10.4)),
    "M5": (-33.5, -51.0, 41, -32.0, -4.8, (7.5, 10.0, 13.3)),
}


# ---- 1. 가상 월 수익 만들기 ---------------------------------------------------
def month_index(y, m, y0=2001, m0=1):
    return (y - y0) * 12 + (m - m0)


# 원화 표본의 이름 붙은 위기 달: (연, 월, 미국주식원화, 한국주식, 국고채) 충격
KRW_SHOCKS = [(2002, 6, -0.06, -0.10, 0.004), (2002, 9, -0.07, -0.09, 0.006),
              (2008, 9, -0.04, -0.09, 0.008), (2008, 10, -0.06, -0.20, 0.012), (2008, 11, -0.03, -0.05, 0.010),
              (2020, 2, -0.05, -0.07, 0.004), (2020, 3, -0.09, -0.12, 0.002),
              (2022, 2, -0.02, -0.03, -0.012), (2022, 4, -0.04, -0.04, -0.015), (2022, 6, -0.05, -0.12, -0.014),
              (2022, 9, -0.05, -0.12, -0.020)]


def make_krw(seed=SEED, T=308):
    """원화 네 칸: 미국 주식(원화 환산), 한국 주식, 국고채 10년, 예금. 위기 달은 정해진 충격을 더한다."""
    rng = random.Random(seed)
    shock = {month_index(y, m): (a, b, c) for y, m, a, b, c in KRW_SHOCKS}
    X = []
    for t in range(T):
        z = rng.gauss(0, 1)
        us = 0.0105 + 0.036 * z                       # 원화 환산: 환율이 일부를 메워 달러보다 덜 출렁임
        kr = 0.0112 + 0.055 * (0.6 * z + 0.8 * rng.gauss(0, 1))
        bd = 0.0040 + 0.011 * rng.gauss(0, 1) - 0.04 * 0.036 * z
        cash = 0.0024 + 0.0004 * math.sin(2 * math.pi * t / 120)
        if t in shock:
            a, b, c = shock[t]
            us, kr, bd = us + a, kr + b, bd + c
        X.append([us, kr, bd, cash])
    return X


def make_usd(seed=SEED + 1, T=1111):
    """달러 장기(1934-02~): 한국 주식 칸에 미국 주식을 그대로 넣는다(12장 91줄과 같은 대신 쓰기)."""
    rng = random.Random(seed)
    X = []
    for t in range(T):
        z = rng.gauss(0, 1)
        eq = 0.0080 + 0.045 * z
        if rng.random() < 0.012:                      # 드문 큰 하락 달
            eq += rng.gauss(-0.11, 0.04)
        bd = 0.0035 + 0.018 * rng.gauss(0, 1) - 0.05 * 0.045 * z
        cash = 0.0028
        X.append([eq, eq, bd, cash])
    return X


# ---- 2. 비중을 정해 굴리기 -----------------------------------------------------
def run(X, w0, rebal=REBAL, start_month=1):
    """해마다 12월(또는 매달, 또는 안 함)에 목표로 되돌린다. 보수는 칸마다 월 단위로, 거래비용은 움직인 비중만큼."""
    w = list(w0)
    out = []
    for t, x in enumerate(X):
        g = [x[j] - FEE[j] / 12 for j in range(4)]
        rp = sum(w[j] * g[j] for j in range(4))
        w = [w[j] * (1 + g[j]) / (1 + rp) for j in range(4)]
        month = (start_month - 1 + t) % 12 + 1
        cost = 0.0
        if (rebal == "annual" and month == 12) or rebal == "monthly":
            to = sum(abs(w0[j] - w[j]) for j in range(4))
            cost = COST * to
            w = list(w0)
        out.append((1 + rp) * (1 - cost) - 1)
    return out


# ---- 3. 표의 열 하나하나 -------------------------------------------------------
def level(r):
    v, out = 1.0, []
    for x in r:
        v *= 1 + x
        out.append(v)
    return out


def max_drawdown(r):
    """최대낙폭: 지금까지의 최고점 대비 가장 깊이 내려간 비율. 고점·저점 위치도 돌려준다."""
    peak, peak_t, mdd, at = 1.0, -1, 0.0, (-1, -1)
    for t, v in enumerate(level(r)):
        if v > peak:
            peak, peak_t = v, t
        dd = v / peak - 1
        if dd < mdd:
            mdd, at = dd, (peak_t, t)
    return mdd, at


def recovery(r):
    """손실회복기간 세 가지 정의: (가) 최대낙폭 고점->회복, (나) 최대낙폭 저점->회복, (다) 가장 긴 물속 기간.
    아직 회복 못 했으면 표본 끝까지 센 값에 '+' 표시용 플래그를 붙인다."""
    lv = [1.0] + level(r)
    mdd, (p, q) = max_drawdown(r)
    p, q = p + 1, q + 1                       # lv 는 앞에 1.0 을 하나 붙였으므로 한 칸 민다
    rec = next((t for t in range(q, len(lv)) if lv[t] >= lv[p]), None)
    a = (rec - p, True) if rec is not None else (len(lv) - 1 - p, False)
    b = (rec - q, True) if rec is not None else (len(lv) - 1 - q, False)
    longest, cur, peak = 0, 0, lv[0]
    for v in lv[1:]:
        if v >= peak:
            peak, cur = v, 0
        else:
            cur += 1
            longest = max(longest, cur)
    return a, b, longest


def rolling(r, n):
    """겹치는 n개월 창의 누적 수익 목록."""
    lv = [1.0] + level(r)
    return [lv[t + n] / lv[t] - 1 for t in range(len(lv) - n)]


def pct(xs, q):
    """선형 보간 분위수(numpy 기본값과 같은 방식)."""
    s = sorted(xs)
    k = (len(s) - 1) * q / 100
    f = math.floor(k)
    c = min(f + 1, len(s) - 1)
    return s[f] + (s[c] - s[f]) * (k - f)


def ten_year_overlap(r):
    """10년 연평균: 겹치는 120개월 창마다 연율화한 뒤 10/50/90% 분위수."""
    ann = [(1 + x) ** (1 / 10) - 1 for x in rolling(r, 120)]
    return [pct(ann, q) for q in (10, 50, 90)], len(ann)


def boot_paths(T, n, L=120, mean_block=12, seed=SEED):
    """정상 부트스트랩(평균 블록 12개월) 색인. 12장 사이트 격자와 같은 방식: 달마다 1/12 확률로 새 출발."""
    rng = random.Random(seed)
    paths = []
    for _ in range(n):
        i = rng.randrange(T)
        idx = [i]
        for _ in range(L - 1):
            i = rng.randrange(T) if rng.random() < 1 / mean_block else (i + 1) % T
            idx.append(i)
        paths.append(idx)
    return paths


def ten_year_boot(r, paths):
    ann = []
    for idx in paths:
        v = 1.0
        for i in idx:
            v *= 1 + r[i]
        ann.append(v ** (1 / 10) - 1)
    return [pct(ann, q) for q in (10, 50, 90)]


def ann_return(r):
    return level(r)[-1] ** (12 / len(r)) - 1


# ---- 4. 실행 ---------------------------------------------------------------------
def table(X, paths, start_month):
    rows = {}
    for k, (name, w) in MODELS.items():
        r = run(X, w, start_month=start_month)
        mdd, _ = max_drawdown(r)
        rec = recovery(r)
        r12 = rolling(r, 12)
        ov, nwin = ten_year_overlap(r)
        bt = ten_year_boot(r, paths) if paths else None
        rows[k] = dict(name=name, ann=ann_return(r), mdd=mdd, rec=rec, worst12=min(r12), p10_12=pct(r12, 10),
                       ov=ov, nwin=nwin, bt=bt, r=r)
    return rows


def f(x, d=1):
    return f"{100 * x:.{d}f}%"


def main():
    XK, XU = make_krw(), make_usd()
    paths = boot_paths(len(XK), NPATH)
    K = table(XK, paths, start_month=1)
    U = table(XU, None, start_month=2)
    print(f"설정: 재조정 {REBAL}, 보수 칸별 연 {FEE}, 거래비용 {COST}, 원화 {len(XK)}달(2001-01~2026-08), "
          f"달러 {len(XU)}달(1934-02~2026-08), 부트스트랩 {NPATH}경로 x 120달, 씨앗 {SEED}")
    print("\n[가상 자료] 칸별 연 수익: " + ", ".join(f"{n} {f(ann_return([x[j] for x in XK]))}"
                                             for j, n in enumerate(["미국주식(원화)", "한국주식", "국고채10년", "예금"])))

    print("\n표 1. 공개 모델 표의 열을 가상 원화 자료로 다시 계산 (이 판의 실행)")
    print("모델 | 연수익 | 최대낙폭(원화) | 최대낙폭(달러) | 판정용(깊은 쪽) | 회복(가 고점->회복) | 회복(나 저점->회복) | 가장 긴 물속 | 최악12개월 | 12개월 하위10%")
    for k in MODELS:
        a, u = K[k], U[k]
        deeper = min(a["mdd"], u["mdd"])
        (ra, oka), (rb, okb), lg = a["rec"]
        print(f"{k} {a['name']} | {f(a['ann'])} | {f(a['mdd'])} | {f(u['mdd'])} | {f(deeper)} | "
              f"{ra}{'' if oka else '+'}개월 | {rb}{'' if okb else '+'}개월 | {lg}개월 | {f(a['worst12'])} | {f(a['p10_12'])}")

    print("\n표 2. 10년 연평균 10/50/90% — 두 계산법 (이 판의 실행)")
    print("모델 | 겹치는 120개월 창(창 수) | 정상 부트스트랩 | 90%-10% 폭(창 / 부트)")
    for k in MODELS:
        a = K[k]
        ov, bt = a["ov"], a["bt"]
        print(f"{k} | {f(ov[0])} / {f(ov[1])} / {f(ov[2])} ({a['nwin']}) | {f(bt[0])} / {f(bt[1])} / {f(bt[2])} | "
              f"{100 * (ov[2] - ov[0]):.1f}%p / {100 * (bt[2] - bt[0]):.1f}%p")

    print("\n표 3. 순서 점검: 주식 비중이 커질수록 낙폭이 깊어지는가")
    seq = ["M1", "M2", "M3", "M4", "M5"]
    for lab, key in (("원화 최대낙폭", lambda k: K[k]["mdd"]), ("달러 최대낙폭", lambda k: U[k]["mdd"]),
                     ("최악 12개월", lambda k: K[k]["worst12"]), ("12개월 하위10%", lambda k: K[k]["p10_12"]),
                     ("10년 10%(창)", lambda k: K[k]["ov"][0]), ("10년 50%(창)", lambda k: K[k]["ov"][1])):
        v = [key(k) for k in seq]
        down = all(v[i] >= v[i + 1] for i in range(4))
        up = all(v[i] <= v[i + 1] for i in range(4))
        print(f"{lab}: " + " ".join(f(x) for x in v) + f"  -> {'단조 감소' if down else '단조 증가' if up else '순서 어긋남'}")

    print("\n표 4. 사이트 표시값끼리의 산수 점검 ([사이트 표시값]을 입력으로 쓴 계산)")
    for k in seq:
        krw, usd, rec, w12, p10, ty = SITE[k]
        deeper = min(krw, usd)
        src = "달러 장기" if usd < krw else "원화 표본"
        print(f"{k}: 원화 {krw}% · 달러 {usd}% -> 판정용 {deeper}% ({src}), 달러/원화 배율 {usd / krw:.2f}, "
              f"10년 폭 {ty[2] - ty[0]:.1f}%p, 최악12 {w12}% vs 원화 MDD {krw}% (차 {w12 - krw:+.1f}%p)")
    print("10년 10% 값 순서: " + " ".join(str(SITE[k][5][0]) for k in seq) + " (M5 7.5 < M4 7.6: 하위 끝에서는 주식형이 성장형보다 낮다)")
    print("12개월 하위10% 순서: " + " ".join(str(SITE[k][4]) for k in seq) + " (M2 1.7 > M1 1.4: 맨 앞 두 칸은 순서가 뒤집힌다)")
    base, add, years = 10000, 100, 10
    print(f"목표 화면: 처음 {base:,}만 + 매월 {add}만 x {12 * years}달 = {base + add * 12 * years:,}만 원 (화면 2억 2,000만 원)")
    w = MODELS["M2"][1]
    print(f"명세서 화면: 1억 x 최악 12개월 -10.0% = {10000 * (1 - 0.100):,.0f}만 / 화면 끝 8,998만(손실 -1,002만 = {-1002 / 10000:.2%})")
    print(f"M2 비중 합 {sum(w):.2f}, 주식 {w[0] + w[1]:.2f} · M5 주식 {sum(MODELS['M5'][1][:2]):.2f}")


if __name__ == "__main__":
    main()
