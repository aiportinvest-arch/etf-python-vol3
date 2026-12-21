"""4장 직접 해 볼 것: 뜨는 테마(직전 승자 산업)를 따라 사면.

가상 49개 산업 100년(1926-07부터 1,200개월, 난수 씨앗 4)으로 원래 코드
ch04_theme_chasing.py 의 monthly_strategy, event_study, extreme_runs, nw_t
흐름을 표준 라이브러리만으로 다시 쓴다. 네트워크·파일 읽기 없음.

사용:  python -I ch04_try.py [되돌림강도] [추세강도]
       기본값 0.025, 0.0045 (인자를 주면 그 값으로 다시 돈다)
"""
import math
import random
import statistics
import sys

# ---- 1. 가정(원래 코드 26-28줄과 같은 값) ------------------------------
FEE, TC = 0.005, 0.001            # 테마 ETF 보수 연 0.5%, 갈아탈 때 0.1%
HOLD, FORM, TOPN = [1, 12, 36, 60], [12, 36], [1, 3]
N_IND, T = 49, 1200               # 49개 산업, 100년
EXTREME = 0.60                    # 극단 상승 기준(가상 자료 크기에 맞춰 +60%p)

REVERT = float(sys.argv[1]) if len(sys.argv) > 1 else 0.025    # 되돌림 강도
TREND = float(sys.argv[2]) if len(sys.argv) > 2 else 0.0045   # 추세 충격 크기


# ---- 2. 가상 자료 만들기 -----------------------------------------------
def make_data(seed=4, revert=REVERT, trend=TREND):
    """시장 1줄과 산업 49줄의 월 수익률(소수)을 만든다.

    산업 수익 = 베타 x 시장 + 추세 성분 + 고유 충격 - 되돌림 x 상대 수준
    - 추세 성분 mu 는 AR(1)(계수 0.92)이라 몇 달 이어진다 -> 짧은 모멘텀
    - 상대 수준 rel 은 시장 대비 누적 로그 초과. 멀리 간 산업은 끌려온다 -> 긴 반전
    """
    rng = random.Random(seed)
    mkt = [0.008 + 0.045 * rng.gauss(0, 1) for _ in range(T)]
    beta = [0.7 + 0.6 * rng.random() for _ in range(N_IND)]
    ind = [[0.0] * N_IND for _ in range(T)]
    mu = [0.0] * N_IND
    rel = [0.0] * N_IND
    for t in range(T):
        for i in range(N_IND):
            mu[i] = 0.92 * mu[i] + trend * rng.gauss(0, 1)
            r = (beta[i] * (mkt[t] - 0.008) + 0.008 + mu[i]
                 + 0.050 * rng.gauss(0, 1) - revert * rel[i])
            r = max(r, -0.95)
            ind[t][i] = r
            rel[i] += math.log1p(r) - math.log1p(mkt[t])
    return mkt, ind


def month_label(t):
    """t=0 -> 1926-07"""
    y, m = divmod(6 + t, 12)
    return 1926 + y, m + 1


# ---- 3. 직전 수익(formation)과 통계 도구 ------------------------------
def prefix_logs(ind):
    """산업별 log(1+r) 누적합. 구간 수익을 O(1)로 꺼내려고 만든다."""
    cs = [[0.0] * N_IND]
    for row in ind:
        last = cs[-1]
        cs.append([last[i] + math.log1p(row[i]) for i in range(N_IND)])
    return cs


def formation(cs, t, F):
    """t달 말까지 F개월 수익. 자료가 모자라면 None."""
    if t + 1 < F:
        return None
    return [math.expm1(cs[t + 1][i] - cs[t + 1 - F][i]) for i in range(N_IND)]


def nw_t(x, lag):
    """뉴이-웨스트 t. 원래 코드 56-63줄과 같은 식(바틀렛 무게 1 - l/(lag+1))."""
    n = len(x)
    m = sum(x) / n
    e = [v - m for v in x]
    s = sum(v * v for v in e) / n
    for l in range(1, lag + 1):
        s += 2 * (1 - l / (lag + 1)) * sum(e[k] * e[k - l] for k in range(l, n)) / n
    return m / math.sqrt(s / n) if s > 0 else float("nan")


def plain_t(x):
    """보통 t(상관이 없다고 볼 때). 뉴이-웨스트와 견주려고 둔다."""
    return statistics.mean(x) / (statistics.stdev(x) / math.sqrt(len(x)))


def top_bottom(f, N):
    order = sorted(range(N_IND), key=lambda i: f[i])
    return order[-N:], order[:N]


# ---- 4. 매달 승자로 갈아타기(원래 72-89줄) ------------------------------
def monthly_strategy(mkt, ind, cs, F, N):
    """반환: 달마다 (시장 대비 초과, 승자, 패자, 시장) 목록."""
    out, prev = [], set()
    for t in range(T - 1):
        f = formation(cs, t, F)
        if f is None:
            continue
        top, bot = top_bottom(f, N)
        to = len(set(top) ^ prev) / N if prev else 1.0   # 갈아탄 비율
        prev = set(top)
        nxt = ind[t + 1]
        r_top = sum(nxt[i] for i in top) / N - FEE / 12 - TC * to
        r_bot = sum(nxt[i] for i in bot) / N - FEE / 12
        out.append((r_top - mkt[t + 1], r_top, r_bot, mkt[t + 1], to))
    return out


# ---- 5. 12월에 사서 H개월 들고 가기(원래 92-111줄) ----------------------
def event_study(mkt, ind, cs, F, N, H):
    """반환: 사건마다 시장 대비 누적 초과(비용 뒤)."""
    out = []
    for t in range(T):
        if month_label(t)[1] != 12 or t + H >= T:
            continue
        f = formation(cs, t, F)
        if f is None:
            continue
        top, _ = top_bottom(f, N)
        cum = sum(math.exp(cs[t + 1 + H][i] - cs[t + 1][i]) for i in top) / N
        m = 1.0
        for k in range(t + 1, t + 1 + H):
            m *= 1 + mkt[k]
        cost = FEE * H / 12 + 2 * TC
        out.append(cum - cost - m)
    return out


# ---- 6. 극단 상승 사건(원래 131-153줄) ---------------------------------
def extreme_runs(mkt, ind, cs, thr=EXTREME):
    mcs = [0.0]
    for v in mkt:
        mcs.append(mcs[-1] + math.log1p(v))
    last, ev = {}, []
    for t in range(35, T):
        f = formation(cs, t, 36)
        m36 = math.expm1(mcs[t + 1] - mcs[t - 35])
        top = max(range(N_IND), key=lambda i: f[i])
        if f[top] - m36 >= thr:
            prev = last.get(top)
            if prev is None or t - prev > 12:
                row = {"t": t, "ind": top, "run36": f[top], "mkt36": m36}
                for H in (36, 60):
                    if t + H < T:
                        g = math.exp(cs[t + 1 + H][top] - cs[t + 1][top])
                        mm = math.exp(mcs[t + 1 + H] - mcs[t + 1])
                        row[f"x{H}"] = g - FEE * H / 12 - 2 * TC - mm
                ev.append(row)
            last[top] = t
    return ev


def summarise(x, periods_per_year, lag):
    """연 단위 평균·중앙값, 이긴 비율, NW t."""
    return {"n": len(x), "mean": statistics.mean(x) * periods_per_year,
            "median": statistics.median(x) * periods_per_year,
            "win": sum(v > 0 for v in x) / len(x), "t": nw_t(x, lag)}


def run_all(revert=REVERT, trend=TREND, seed=4, verbose=True):
    mkt, ind = make_data(seed, revert, trend)
    cs = prefix_logs(ind)
    rows = []
    for F in FORM:
        for H in HOLD:
            if H == 1:
                x = [r[0] for r in monthly_strategy(mkt, ind, cs, F, 3)]
                s = summarise(x, 12, 12)
            else:
                ev = event_study(mkt, ind, cs, F, 3, H)
                x = [v / (H / 12) for v in ev]          # 누적 초과를 보유 연수로 나눠 연 단위로
                s = summarise(x, 1, max(1, H // 12))
            rows.append((F, H, s))
    ext = extreme_runs(mkt, ind, cs)
    return mkt, ind, cs, rows, ext


def main():
    mkt, ind, cs, rows, ext = run_all()
    print(f"가상 49개 산업 {T}개월, 씨앗 4, 되돌림 {REVERT}, 추세 {TREND}")
    print(f"시장 연 수익(산술) {statistics.mean(mkt) * 12:+.1%}, 변동성 {statistics.stdev(mkt) * math.sqrt(12):.1%}")
    print()
    print("[표 1] 승자 3개, 시장 대비 초과(연, 비용 뒤)")
    print("판단  보유   사건수   평균      중앙값    이긴비율  NW t")
    for F, H, s in rows:
        print(f"{F:>3}m {H:>3}m {s['n']:>7} {s['mean']:+8.1%} {s['median']:+9.1%} {s['win']:>8.0%} {s['t']:6.1f}")
    print()
    m1 = monthly_strategy(mkt, ind, cs, 12, 3)
    x = [r[0] for r in m1]
    print("[표 2] 12개월 판단, 매달 갈아타기 세부")
    print(f"  보통 t {plain_t(x):.2f}  /  뉴이-웨스트 t(지연 12) {nw_t(x, 12):.2f}")
    print(f"  평균 갈아탄 비율 {statistics.mean(r[4] for r in m1):.0%}  (달마다 비용 {TC * statistics.mean(r[4] for r in m1) * 1e4:.1f}bp)")
    spread = [r[1] - r[2] for r in m1]
    print(f"  승자 - 패자 연 {statistics.mean(spread) * 12:+.1%}")
    m1n = monthly_strategy(mkt, ind, cs, 12, 1)
    print(f"  승자 1개만 사면 연 {statistics.mean(r[0] for r in m1n) * 12:+.1%}, NW t {nw_t([r[0] for r in m1n], 12):.1f}")
    ev60 = event_study(mkt, ind, cs, 12, 3, 60)
    print(f"  12개월 판단 · 60개월 보유 사건 {len(ev60)}건의 5년 누적 초과: 평균 {statistics.mean(ev60):+.1%}p, "
          f"중앙값 {statistics.median(ev60):+.1%}p, 최고 {max(ev60):+.1%}p, 최저 {min(ev60):+.1%}p")
    print()
    x60 = [e["x60"] for e in ext if "x60" in e]
    x36 = [e["x36"] for e in ext if "x36" in e]
    print(f"[표 3] 극단 상승(3년에 시장보다 +{EXTREME:.0%}p 이상) 사건 {len(ext)}건")
    print(f"  그 뒤 3년 자료 {len(x36)}건: 시장을 이긴 비율 {sum(v > 0 for v in x36) / len(x36):.1%}, 중앙값 {statistics.median(x36):+.1%}p")
    print(f"  그 뒤 5년 자료 {len(x60)}건: 시장을 이긴 비율 {sum(v > 0 for v in x60) / len(x60):.1%}, 중앙값 {statistics.median(x60):+.1%}p, 평균 {statistics.mean(x60):+.1%}p")
    dec = {}
    for e in ext:
        y = month_label(e["t"])[0] // 10 * 10
        dec[y] = dec.get(y, 0) + 1
    print("  10년대별 사건 수: " + ", ".join(f"{k}s {v}" for k, v in sorted(dec.items())))


if __name__ == "__main__":
    main()
