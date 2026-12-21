"""15장 직접 해 볼 것: '쉬운 시작' 결과 화면의 계산을 다시 세운다.

표준 라이브러리만 쓴다. 네트워크도 파일 읽기도 없다.
  1) 화면 숫자끼리의 맞물림: 사이트에 적힌 값만으로 하는 산수 검사
  2) 가상 원화 월 수익(2001-01~2026-08, 308달)과 위기 3개 구간의 손익
  3) 정상 블록 부트스트랩(평균 12개월 블록)으로 적립을 넣은 10년 뒤 10/50/90%
  4) 10개월선 신호를 따랐을 때 겹쳐 보기(위기 손익, 확실성등가 차이)
  5) '왜 이 범위인가' 문장 만들기와 캡처 문장 대조
인자: python ch15_try.py [매월 적립 비율] [평균 블록 길이] [경로 수]  (기본 0.01 12 2000)
"""
import math
import random
import sys

sys.stdout.reconfigure(encoding="utf-8")

CONTRIB = float(sys.argv[1]) if len(sys.argv) > 1 else 0.01   # 매월 적립(처음 금액 대비)
BLOCK = float(sys.argv[2]) if len(sys.argv) > 2 else 12.0     # 정상 부트스트랩의 평균 블록 길이(달)
NP = int(sys.argv[3]) if len(sys.argv) > 3 else 2000          # 부트스트랩 경로 수
SEED = 20260923                 # 12장 원래 코드의 SEED
T = 308                         # 2001-01 ~ 2026-08
YEARS = 10
FEE = [0.001, 0.001, 0.001, 0.0]   # 칸마다 연 보수(12장 FEE)
COST = 0.001                       # 움직인 비중 1당 거래비용(12장 COST)
MODELS = {"M1": ("안정형", [0.15, 0.05, 0.60, 0.20]), "M2": ("안정추구형", [0.25, 0.10, 0.55, 0.10]),
          "M3": ("균형형", [0.35, 0.15, 0.50, 0.0]), "M4": ("성장형", [0.50, 0.20, 0.30, 0.0]),
          "M5": ("주식형", [0.70, 0.30, 0.0, 0.0]), "B60": ("60/40 기준", [0.42, 0.18, 0.40, 0.0])}
KEYS5 = ["M1", "M2", "M3", "M4", "M5"]

# ---- 1. 사이트에 적힌 값 [사이트 표시값, 2026-12-18 캡처] ------------------------
SITE_CRISIS_WON = {"M1": (209, -241, -766), "M2": (-351, -516, -1002), "M3": (-898, -790, -1238),
                   "M4": (-1593, -1178, -1392), "M5": (-2703, -1753, -1648)}           # 만 원, 1억 기준
SITE_CRISIS_PCT = {"M1": (2.1, -2.4, -7.7), "M2": (-3.5, -5.2, -10.0), "M3": (-9.0, -7.9, -12.4),
                   "M4": (-15.9, -11.8, -13.9), "M5": (-27.0, -17.5, -16.5)}           # 숫자 표의 구간 손익 %
SITE_RANGE = {"M1": (29660, 33720, 37750), "M2": (31680, 36790, 42470), "M3": (32930, 39970, 48700),
              "M4": (33340, 43400, 57630), "M5": (32750, 48980, 75430)}               # 결과 화면 10/50/90, 만 원
SITE_3D10 = {"M1": (29660, 33720, 37750), "M2": (31680, 36790, 42470), "M3": (32930, 39970, 48700),
             "M4": (33340, 43400, 57630), "M5": (32750, 48980, 75430)}                # 3D 표의 10년 칸, 만 원
SITE_CAGR10 = {"M1": (4.2, 6.2, 6.9), "M2": (5.8, 7.0, 7.7), "M3": (7.1, 7.8, 8.8),
               "M4": (7.6, 8.8, 10.4), "M5": (7.5, 10.0, 13.3)}                       # 공개 모델 표 10년 연평균
SITE_BELOW = {"M1": 0, "M2": 0, "M3": 0, "M4": 0, "M5": 1}                            # 넣은 돈보다 적게 끝난 경우 %
SITE_6040_MID = 41790
SITE_MDD = {"M1": (-9.4, -14.1), "M2": (-11.1, -17.5), "M3": (-12.9, -25.4), "M4": (-19.5, -35.8), "M5": (-33.5, -51.0)}
SITE_REASON = {
    -10: "골짜기 → 모델 1까지 — 장기 달러 계산(1934~) 최대낙폭 −17.5%가 선택한 −10%보다 깊어 모델 2 이상 제외 (두 값 중 더 깊은 쪽으로 판정)",
    -35: "골짜기 → 모델 3까지 — 장기 달러 계산(1934~) 최대낙폭 −35.8%가 선택한 −35%보다 깊어 모델 4 이상 제외 (두 값 중 더 깊은 쪽으로 판정)",
    -50: "골짜기 → 모델 4까지 — 장기 달러 계산(1934~) 최대낙폭 −51.0%가 선택한 −50%보다 깊어 모델 5 이상 제외 (두 값 중 더 깊은 쪽으로 판정)"}
SITE_HEAD = {-10: "응답과 가까운 공개 모델: 모델 1", -35: "응답과 가까운 범위: 모델 2~3", -50: "응답과 가까운 범위: 모델 3~4"}


def won(man):
    """만 원 단위 숫자를 화면처럼 '3억 6,790만'으로 적는다(10만 원 단위 반올림)."""
    man = int(round(man / 10.0)) * 10
    if man == 0:
        return "0"
    eok, rest = divmod(abs(man), 10000)
    s = (f"{eok}억 " if eok else "") + (f"{rest:,}만" if rest else "")
    return ("−" if man < 0 else "") + s.strip()


def fv_const(r, c=0.01, months=120):
    """연 r로 꾸준히 불어날 때 처음 1 + 매달 c 적립의 끝 금액(적립은 월말)."""
    i = (1 + r) ** (1 / 12) - 1
    g = (1 + i) ** months
    return g + c * (g - 1) / i


def implied_rate(target, c=0.01, months=120):
    lo, hi = -0.05, 0.30
    for _ in range(80):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if fv_const(mid, c, months) < target else (lo, mid)
    return (lo + hi) / 2


def site_checks():
    print("[1] 화면 숫자끼리의 맞물림 (사이트 표시값만 사용)")
    ok = 0
    print("  위기 손익(1억 기준) ÷ 1억  vs  숫자 표 '구간 손익'")
    for m in KEYS5:
        row = []
        for won_v, pct in zip(SITE_CRISIS_WON[m], SITE_CRISIS_PCT[m]):
            calc = won_v / 10000 * 100
            same = round(calc, 1) == pct
            ok += same
            row.append(f"{calc:+6.2f}→{pct:+5.1f} {'같음' if same else '다름'}")
        print(f"   {m} " + " |".join(row))
    print(f"  15칸 가운데 {ok}칸이 반올림까지 같다")
    same3d = sum(SITE_RANGE[m] == SITE_3D10[m] for m in KEYS5)
    print(f"  결과 화면 10/50/90 과 3D 표 10년 칸: 5개 모델 가운데 {same3d}개 같음")
    paid = 10000 + CONTRIB * 10000 * 120
    print(f"  넣은 돈 = 1억 + {CONTRIB*100:.1f}% × 120달 = {won(paid)}"
          f" (목표 화면 2억 2,000만 원과 {'같음' if abs(paid-22000) < 1 else '다름'})")
    print("  화면 금액을 '연 r로 꾸준히 불었다면'으로 거꾸로 푼 r (괄호: 공개 모델 표 10년 연평균)")
    print("   모델    10%          50%          90%       50%÷넣은 돈")
    for m in KEYS5:
        r = [implied_rate(v / 10000) * 100 for v in SITE_RANGE[m]]
        print(f"   {m}  " + "  ".join(f"{a:4.1f}({b:4.1f})" for a, b in zip(r, SITE_CAGR10[m]))
              + f"    {SITE_RANGE[m][1]/paid:.2f}배")
    print(f"   60/40 50% {won(SITE_6040_MID)} → 연 {implied_rate(SITE_6040_MID/10000)*100:.1f}% (공개 모델 표 60/40: 8.4%)")


# ---- 2. 가상 원화 월 수익과 위기 구간 ------------------------------------------
def ym(t):
    return f"{2001 + t // 12}-{t % 12 + 1:02d}"


def t_of(y, m):
    return (y - 2001) * 12 + (m - 1)


CRISES = [("2008 금융위기", t_of(2007, 11), t_of(2009, 2)), ("2020 코로나", t_of(2020, 1), t_of(2020, 3)),
          ("2022 금리 인상", t_of(2022, 1), t_of(2022, 12))]


def make_history(seed=SEED):
    """네 칸(미국 주식 원화, 한국 주식, 국고채 10년, 예금)의 가상 월 수익. 위기 구간에는 정해 둔 충격을 넣는다."""
    rng = random.Random(seed)
    X = []
    for t in range(T):
        z1, z2, z3 = rng.gauss(0, 1), rng.gauss(0, 1), rng.gauss(0, 1)
        us = 0.0128 + 0.040 * z1
        kr = 0.0132 + 0.055 * (0.6 * z1 + 0.8 * z2)
        bd = 0.0044 + 0.014 * (-0.15 * z1 + 0.99 * z3)
        cash = 0.0034 - 0.0022 * t / T
        y, m = 2001 + t // 12, t % 12 + 1
        s = 0.3                                           # 위기 달에는 잡음을 줄이고 충격을 얹는다
        if t_of(2002, 4) <= t <= t_of(2002, 9):
            us, kr, bd = -0.025 + s * 0.04 * z1, -0.035 + s * 0.05 * z2, 0.006 + s * 0.01 * z3
        if CRISES[0][1] <= t <= CRISES[0][2]:             # 2008: 원화 약세로 미국 주식(원화) 손실이 얕다
            us, kr, bd = -0.012 + s * 0.04 * z1, -0.036 + s * 0.05 * z2, 0.0085 + s * 0.01 * z3
        if (y, m) == (2020, 2):
            us, kr, bd = -0.055, -0.065, 0.004
        if (y, m) == (2020, 3):
            us, kr, bd = -0.105, -0.140, -0.002
        if (y, m) in ((2020, 4), (2020, 5)):
            us, kr, bd = 0.07, 0.08, 0.003
        if CRISES[2][1] <= t <= CRISES[2][2]:             # 2022: 주식과 채권이 함께 내린다
            us, kr, bd = -0.011 + s * 0.04 * z1, -0.019 + s * 0.05 * z2, -0.0085 + s * 0.01 * z3
        X.append([max(us, -0.9), max(kr, -0.9), max(bd, -0.9), cash])
    return X


def signals(X):
    """주식 두 칸의 지수 수준이 10개월 평균 이상이면 켜짐. t달의 비중은 t-1달 말까지의 값으로 정한다."""
    lvl = [[1.0], [1.0]]
    for row in X:
        for j in (0, 1):
            lvl[j].append(lvl[j][-1] * (1 + row[j]))
    on = []
    for t in range(len(X)):                               # lvl[j][t] = t-1달 말 수준
        s = []
        for j in (0, 1):
            if t < 10:
                s.append(True)
            else:
                s.append(lvl[j][t] >= sum(lvl[j][t - 9:t + 1]) / 10)
        on.append(tuple(s))
    return on


def target(w, sig):
    w = list(w)
    if sig is not None:
        for j in (0, 1):
            if not sig[j]:
                w[3] += w[j]
                w[j] = 0.0
    return w


def run_path(X, w0, trend=False):
    """12장 run_path 를 다시 쓴 것: 12월과 신호가 바뀐 달에 목표로 되돌리고 움직인 만큼 비용을 뗀다."""
    sig = signals(X) if trend else None
    s0 = sig[0] if trend else None
    w = target(w0, s0)
    rets = []
    for t, row in enumerate(X):
        g = [row[j] - FEE[j] / 12 for j in range(4)]
        rp = sum(w[j] * g[j] for j in range(4))
        w = [w[j] * (1 + g[j]) / (1 + rp) for j in range(4)]
        s_new = sig[t + 1] if trend and t + 1 < len(X) else s0
        cost = 0.0
        if t % 12 == 11 or (trend and s_new != s0):
            tgt = target(w0, s_new)
            cost = COST * sum(abs(a - b) for a, b in zip(tgt, w))
            w = tgt
        s0 = s_new
        rets.append((1 + rp) * (1 - cost) - 1)
    return rets


def crisis_stats(r, a, b):
    """구간 손익, 구간 안 최대낙폭, 바닥에서 앞선 고점을 되찾는 데 걸린 달 수."""
    v, peak, mdd, trough_t, peak_at_trough = 1.0, 1.0, 0.0, a - 1, 1.0
    path = {}
    for t in range(a, b + 1):
        v *= 1 + r[t]
        path[t] = v
        peak = max(peak, v)
        dd = v / peak - 1
        if dd < mdd:
            mdd, trough_t, peak_at_trough = dd, t, peak
    rec = 0
    if mdd < 0:
        w = path[trough_t]
        rec = None
        for t in range(trough_t + 1, len(r)):
            w *= 1 + r[t]
            if w >= peak_at_trough - 1e-12:
                rec = t - trough_t
                break
    return v - 1, mdd, rec


def ce(r, g):
    x = [1 + v for v in r]
    if min(x) <= 0:
        return -1.0
    if g == 1:
        m = math.exp(sum(math.log(v) for v in x) / len(x))
    else:
        m = (sum(v ** (1 - g) for v in x) / len(x)) ** (1 / (1 - g))
    return m ** 12 - 1


# ---- 3. 정상 블록 부트스트랩으로 10년 뒤 범위 --------------------------------
def boot_index(n, L, block, rng):
    out = []
    for _ in range(n):
        i = rng.randrange(T)
        row = [i]
        for _ in range(L - 1):
            i = rng.randrange(T) if rng.random() < 1 / block else (i + 1) % T
            row.append(i)
        out.append(row)
    return out


def grow(X, idx, w0, contrib, years=YEARS, trend=False, warm=10):
    """경로 하나: 월말에 수익 반영 → (12달마다) 목표로 되돌림 → 적립. 신호를 쓰면 앞 warm 달로 예열한다."""
    h = list(w0)
    lv = [1.0, 1.0]
    hist = [[], []]
    sig = (True, True)
    if trend:
        for k in idx[:warm]:
            for j in (0, 1):
                lv[j] *= 1 + X[k][j]
                hist[j].append(lv[j])
        sig = tuple(hist[j][-1] >= sum(hist[j][-10:]) / 10 for j in (0, 1))
        idx = idx[warm:]
        h = target(w0, sig)
    for m in range(years * 12):
        row = X[idx[m]]
        for j in range(4):
            h[j] *= 1 + row[j] - FEE[j] / 12
        new = sig
        if trend:
            for j in (0, 1):
                lv[j] *= 1 + row[j]
                hist[j].append(lv[j])
            new = tuple(hist[j][-1] >= sum(hist[j][-10:]) / 10 for j in (0, 1))
        if m % 12 == 11 or new != sig:
            tot = sum(h)
            tgt = target(w0, new)
            to = sum(abs(h[j] / tot - tgt[j]) for j in range(4))
            tot *= 1 - COST * to
            h = [tot * tgt[j] for j in range(4)]
        sig = new
        tgt = target(w0, sig)
        for j in range(4):
            h[j] += contrib * tgt[j]
    return sum(h)


def pct(xs, q):
    s = sorted(xs)
    k = (len(s) - 1) * q / 100
    f = math.floor(k)
    c = min(f + 1, len(s) - 1)
    return s[f] + (s[c] - s[f]) * (k - f)


def range10(X, contrib=CONTRIB, block=BLOCK, n=NP, seed=SEED, years=YEARS, keys=None):
    rng = random.Random(seed + 1)
    trend_on = keys is None
    idx = boot_index(n, years * 12 + 10, block, rng)
    out = {}
    for k in (keys or list(MODELS)):
        fin = [grow(X, p[10:], MODELS[k][1], contrib, years) for p in idx]
        out[k] = fin
    if trend_on:
        out["M5:trend"] = [grow(X, p, MODELS["M5"][1], contrib, years, trend=True) for p in idx]
    return out


# ---- 5. '왜 이 범위인가' 문장 --------------------------------------------------
def fmt(x, digits=1):
    return f"{x:.{digits}f}".replace("-", "−")     # 화면은 빼기 기호로 '−'(U+2212)를 쓴다


def reason(valley):
    deep = {i + 1: min(SITE_MDD[m]) for i, m in enumerate(KEYS5)}   # 원화·달러 가운데 더 깊은 쪽
    allowed = [i for i in range(1, 6) if deep[i] >= valley]
    top = max(allowed) if allowed else 1            # 모델 1은 늘 남긴다
    lo = max(1, top - 1)                             # 한 단계 아래까지 함께
    head = f"응답과 가까운 공개 모델: 모델 {top}" if lo == top else f"응답과 가까운 범위: 모델 {lo}~{top}"
    nxt = top + 1
    if nxt > 5:
        return head, "골짜기 → 모델 5까지", (lo, top)
    krw, usd = SITE_MDD[KEYS5[nxt - 1]]
    which = "장기 달러 계산(1934~)" if usd <= krw else "원화 표본(2001~)"
    text = (f"골짜기 → 모델 {top}까지 — {which} 최대낙폭 {fmt(deep[nxt])}%가 선택한 {fmt(valley, 0)}%보다 깊어 "
            f"모델 {nxt} 이상 제외 (두 값 중 더 깊은 쪽으로 판정)")
    return head, text, (lo, top)


def main():
    site_checks()
    X = make_history()
    print()
    print(f"[2] 가상 원화 월 수익 {ym(0)}~{ym(T-1)} ({T}달, 씨앗 {SEED})")
    names = ["미국 주식(원화)", "한국 주식", "국고채 10년", "예금"]
    for j, nm in enumerate(names):
        col = [row[j] for row in X]
        ann = math.prod(1 + v for v in col) ** (12 / T) - 1
        sd = (sum((v - sum(col) / T) ** 2 for v in col) / (T - 1)) ** 0.5 * math.sqrt(12)
        print(f"  {nm:<12} 연 {ann*100:5.1f}%  연 변동성 {sd*100:5.1f}%")
    plain = {k: run_path(X, MODELS[k][1]) for k in MODELS}
    trend = {k: run_path(X, MODELS[k][1], trend=True) for k in MODELS}
    print("  위기 3개 구간: " + ", ".join(f"{n} {ym(a)}~{ym(b)}" for n, a, b in CRISES))
    print("  1억 원으로 겪었다면 — 이 판의 실행(가상). 칸마다 손익(만 원) 최대낙폭% 회복달")
    print("        2008 금융위기       2020 코로나        2022 금리 인상     | 사이트(만 원)")
    for k in list(MODELS):
        cells = []
        for n, a, b in CRISES:
            tot, mdd, rec = crisis_stats(plain[k], a, b)
            cells.append(f"{tot*10000:+6.0f} {mdd*100:5.1f} {('-' if rec is None else rec):>3}")
        site = "/".join(f"{v:+d}" for v in SITE_CRISIS_WON[k]) if k in SITE_CRISIS_WON else ""
        print(f"   {k:<3} " + " | ".join(cells) + f" | {site}")

    print()
    print(f"[3] 10년 뒤 범위: 정상 부트스트랩 평균 블록 {BLOCK:g}달, 경로 {NP}개, 매월 적립 {CONTRIB*100:g}%")
    res = range10(X)
    paid = 1 + CONTRIB * 120
    print(f"  넣은 돈 {won(paid*10000)}")
    print("  모델          10%          50%          90%      넣은 돈보다 적게")
    for k in list(MODELS) + ["M5:trend"]:
        f = res[k]
        q = [pct(f, p) * 10000 for p in (10, 50, 90)]
        below = sum(v < paid for v in f) / len(f) * 100
        print(f"   {k:<9} {won(q[0]):>11} {won(q[1]):>11} {won(q[2]):>11}   {below:5.1f}%")
        if k in SITE_RANGE:
            print(f"   └ 사이트  {won(SITE_RANGE[k][0]):>11} {won(SITE_RANGE[k][1]):>11} {won(SITE_RANGE[k][2]):>11}"
                  f"   {SITE_BELOW[k]:5.1f}%")
    print(f"  사이트 60/40(50%): {won(SITE_6040_MID)}")

    print()
    print("[4] 신호를 따랐을 때 겹쳐 보기 (이 판의 실행, 가상 역사 한 줄)")
    print("        2008 (만 원)    2020 (만 원)    2022 (만 원)  | CE(γ=2.35) 차이")
    for k in KEYS5:
        cells = []
        for n, a, b in CRISES:
            p_ = crisis_stats(plain[k], a, b)[0] * 10000
            t_ = crisis_stats(trend[k], a, b)[0] * 10000
            cells.append(f"{p_:+6.0f}→{t_:+6.0f}")
        d = ce(trend[k], 2.35) - ce(plain[k], 2.35)
        print(f"   {k}  " + " |".join(cells) + f" | {d*100:+.2f}%p")
    print("  사이트 표시값 M5: 2008 −2,703→−552만, 2020 −1,753→−643만,")
    print("                    2022 −1,648→−1,365만, CE 차이 −0.16%")
    print("  확실성등가 1·2위(고정 비중, 가상 역사):")
    for g in (0.66, 2.35, 8):
        order = sorted(KEYS5, key=lambda k: -ce(plain[k], g))
        print(f"   γ {g:<4}  1위 {order[0]}  2위 {order[1]}  차이 {(ce(plain[order[0]], g) - ce(plain[order[1]], g))*100:.2f}%p")
    print("  사이트 '참고' 줄: γ 0.66 → 모델 5·4, γ 2.35 → 모델 5·4, γ 8 → 모델 3·2")

    print()
    print("[5] '왜 이 범위인가' 문장")
    print("    (사이트 최대낙폭 표시값으로 규칙을 세워 캡처와 글자 대조; 긴 문장은 접어 찍음)")
    for v in (-10, -20, -35, -50):
        head, text, rg = reason(v)
        if v in SITE_REASON:
            tag = "글자까지 같음" if (text == SITE_REASON[v] and head == SITE_HEAD[v]) else "다름"
        else:
            tag = "캡처 없음(확인하지 못함)"
        print(f"  골짜기 {fmt(v, 0)}% → 범위 {rg[0]}~{rg[1]} | {head} | {tag}")
        for part in text.replace(" — ", " —\n").replace("제외 (", "제외\n(").split("\n"):
            print(f"    {part}")


if __name__ == "__main__":
    main()
