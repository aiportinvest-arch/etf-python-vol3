"""11장 직접 해 볼 것: 언제 줄이나(규칙 넷), 라이브 기록 정리, 전진 기록의 단계 판정.

표준 라이브러리만 쓴다. 세 부분으로 되어 있다.
  A. 가상 일간 지수(난수 씨앗 11)로 원래 책 weights·backtest 를 다시 적는다.
  B. 가상 라이브 기록 7개로 live_8660 의 구간 수익·비교 대상·설정 변경 뽑기를 다시 적는다.
  C. forward.py 의 confidence_sequence·status 를 옮겨, 참 초과수익 월 EDGE 인 가상 전략의 단계를 본다.
인자: python ch11_try.py [EDGE] [SMA 창] [비용]  (기본 0.004 10 0.001)
"""
import math
import random
import statistics
import sys

EDGE = float(sys.argv[1]) if len(sys.argv) > 1 else 0.004   # C: 가상 전략의 참 초과수익(월)
SMA_N = int(sys.argv[2]) if len(sys.argv) > 2 else 10       # A: 이동평균 창(달)
COST = float(sys.argv[3]) if len(sys.argv) > 3 else 0.001   # A: 움직인 비중 1당 비용
RULES = ["sma10", "tsmom12", "voltarget", "ensemble"]
MONTHS, DAYS = 600, 21
PROMOTE_MONTHS, WATCH_MONTHS = 6, 3
ALPHA = 0.05


# ==== A. 규칙 넷 ==========================================================
def make_daily(seed=11, months=MONTHS):
    """변동성이 몰려다니고 드물게 긴 하락장이 오는 가상 일간 수익률과 월 무위험 수익."""
    rng = random.Random(seed)
    var, bear, out, rf = 0.01 ** 2, False, [], []
    for m in range(months):
        rf.append(0.0028 + 0.0018 * math.sin(2 * math.pi * m / 180))   # 월 예금 수익(느리게 오르내림)
        for _ in range(DAYS):
            if bear:
                bear = rng.random() > 1 / (21 * 10)          # 하락장은 평균 10달
            else:
                bear = rng.random() < 1 / (21 * 96)          # 평균 8년에 한 번
            mu = -0.0009 if bear else 0.00050
            r = mu + math.sqrt(var) * rng.gauss(0, 1)
            var = 0.0000015 + 0.07 * r * r + 0.90 * var + (0.000003 if bear else 0.0)
            out.append(max(r, -0.25))
    return out, rf


def monthly(daily, rf):
    tri, lvl, r, rv = [], 1.0, [], []
    for m in range(len(rf)):
        d = daily[m * DAYS:(m + 1) * DAYS]
        g = math.prod(1 + x for x in d) - 1
        lvl *= 1 + g
        tri.append(lvl)
        r.append(g)
        rv.append(statistics.stdev(d) * math.sqrt(252))   # 최근 21거래일 변동성(연)
    return {"tri": tri, "r": r, "rf": rf, "rv21": rv}


def weights(m, n_sma=SMA_N):
    T = len(m["r"])
    W = {k: [None] * T for k in RULES}
    for t in range(T):
        if t >= n_sma - 1:
            sma = statistics.mean(m["tri"][t - n_sma + 1:t + 1])
            W["sma10"][t] = 1.0 if m["tri"][t] > sma else 0.0
        if t >= 12:
            dep12 = math.prod(1 + x for x in m["rf"][t - 11:t + 1]) - 1
            mom12 = m["tri"][t] / m["tri"][t - 12] - 1
            W["tsmom12"][t] = 1.0 if mom12 > dep12 else 0.0
        if t >= 35:                                        # expanding(min_periods=36)
            tgt = statistics.median(m["rv21"][:t + 1])
            W["voltarget"][t] = min(tgt / m["rv21"][t], 1.0)
        parts = [W[k][t] for k in RULES[:3]]
        W["ensemble"][t] = statistics.mean(parts) if None not in parts else None
    return W


def stats(r):
    w, peak, mdd, run, longest = 1.0, 1.0, 0.0, 0, 0
    for x in r:
        w *= 1 + x
        peak = max(peak, w)
        mdd = min(mdd, w / peak - 1)
        run = run + 1 if w < peak else 0
        longest = max(longest, run)
    return {"cagr": w ** (12 / len(r)) - 1, "mdd": mdd, "under": longest}


def backtest(m, n_sma=SMA_N, cost=COST):
    W = weights(m, n_sma)
    W = {k: [None] + v[:-1] for k, v in W.items()}       # shift(1): t 말에 정한 비중을 t+1 에 적용
    start = next(t for t in range(len(m["r"])) if all(W[k][t] is not None for k in RULES))
    r, rf = m["r"][start:], m["rf"][start:]
    T = len(r)
    out = {"months": T, "buy_hold": stats(r), "start": start}
    f3 = [None] * T                                        # t 부터 3달 동안 지수 − 예금
    for t in range(T - 2):
        f3[t] = math.prod(1 + x for x in r[t:t + 3]) - math.prod(1 + x for x in rf[t:t + 3])
    for k in RULES:
        w = W[k][start:]
        dw = [0.0] + [w[t] - w[t - 1] for t in range(1, T)]
        rr = [w[t] * r[t] + (1 - w[t]) * rf[t] - abs(dw[t]) * cost for t in range(T)]
        cut = [t for t in range(T) if dw[t] < -1e-9]
        rai = [t for t in range(T) if dw[t] > 1e-9]
        hit_cut = sum(f3[t] is not None and f3[t] < 0 for t in cut) / len(cut) if cut else None
        hit_rai = sum(f3[t] is not None and f3[t] > 0 for t in rai) / len(rai) if rai else None
        d = [a - b for a, b in zip(rr, r)]
        md, sd = statistics.mean(d), statistics.stdev(d)
        n2 = (2 * sd / md) ** 2 if md != 0 else math.inf     # 월평균 차이가 t=2 가 되는 데 필요한 달 수
        out[k] = {**stats(rr), "switch": len(cut + rai) / (T / 12), "hit_cut": hit_cut, "hit_raise": hit_rai,
                  "mdiff": md, "n2": n2, "avg_w": statistics.mean(w), "ret": rr}
    out["hold_ret"] = r
    return out


# ==== B. 라이브 기록 정리 ==================================================
LIVE = [  # 가상 기록 7개: 결정 시점의 가격, 주식 비중, 현금, 판단 기준(basis) 해시
    {"date": "D1", "prices": {"SPY": 500.0, "QQQ": 430.0, "KOSPI": 2600, "USD": 1.0, "KRW": 1.0},
     "weights": {"SPY": 0.03, "QQQ": 0.01, "KOSPI": 0.01}, "cash": {"USD": 0.60, "KRW": 0.35}, "equity": 0.050, "basis": "a1"},
    {"date": "D2", "prices": {"SPY": 503.0, "QQQ": 434.0, "KOSPI": 2611, "USD": 1.0, "KRW": 1.0},
     "weights": {"SPY": 0.03, "QQQ": 0.01, "KOSPI": 0.01}, "cash": {"USD": 0.60, "KRW": 0.35}, "equity": 0.050, "basis": "b2"},
    {"date": "D3", "prices": {"SPY": 507.5, "QQQ": 441.0, "KOSPI": 2598, "USD": 1.0, "KRW": 1.0},
     "weights": {"SPY": 0.51, "QQQ": 0.17, "KOSPI": 0.174}, "cash": {"USD": 0.10, "KRW": 0.046}, "equity": 0.854, "basis": "c3"},
    {"date": "D4", "prices": {"SPY": 505.0, "QQQ": 436.5, "KOSPI": 2630, "USD": 1.0, "KRW": 1.0},
     "weights": {"SPY": 0.51, "QQQ": 0.17, "KOSPI": 0.174}, "cash": {"USD": 0.10, "KRW": 0.046}, "equity": 0.854, "basis": "c4"},
    {"date": "D5", "prices": {"SPY": 499.0, "QQQ": 428.0, "KOSPI": 2615, "USD": 1.0, "KRW": 1.0},
     "weights": {"SPY": 0.45, "QQQ": 0.15, "KOSPI": 0.15}, "cash": {"USD": 0.15, "KRW": 0.10}, "equity": 0.750, "basis": "d4"},
    {"date": "D6", "prices": {"SPY": 504.0, "QQQ": 437.0, "KOSPI": 2640, "USD": 1.0, "KRW": 1.0},
     "weights": {"SPY": 0.45, "QQQ": 0.15, "KOSPI": 0.15}, "cash": {"USD": 0.15, "KRW": 0.10}, "equity": 0.750, "basis": "e5"},
    {"date": "D7", "prices": {"SPY": 509.0, "QQQ": 445.0, "KOSPI": 2652, "USD": 1.0, "KRW": 1.0},
     "weights": {"SPY": 0.45, "QQQ": 0.15, "KOSPI": 0.15}, "cash": {"USD": 0.15, "KRW": 0.10}, "equity": 0.750, "basis": "f6"},
]


def live(rows):
    recs, changes = [], []
    for a, b in zip(rows[:-1], rows[1:]):
        g = {k: b["prices"][k] / a["prices"][k] - 1 for k in ("SPY", "QQQ", "KOSPI", "USD", "KRW")}
        w = {**a["weights"], "USD": a["cash"].get("USD", 0), "KRW": a["cash"].get("KRW", 0)}
        rp = sum(w.get(k, 0) * g[k] for k in g)
        rb = 0.6 * g["SPY"] + 0.2 * g["QQQ"] + 0.2 * g["KOSPI"]
        recs.append((a["date"], b["date"], rp, rb, a["equity"]))
        if a["basis"] != b["basis"]:
            changes.append((a["date"], b["date"], a["basis"], b["basis"]))
    return recs, changes


# ==== C. 전진 기록의 단계 ==================================================
def confidence_sequence(d, alpha=ALPHA):
    """정규 혼합 신뢰수열(forward.py 172~181줄과 같은 식). 마지막 시점의 (평균, 하한, 상한)."""
    t = len(d)
    sig, rows = [], []
    for k in range(1, t + 1):
        x = d[:k]
        sig.append(max(statistics.stdev(x) if k > 1 else statistics.mean(abs(v) for v in d), 1e-6))
    rho = statistics.median(sig) ** 2 * 12
    for k in range(1, t + 1):
        mean = statistics.mean(d[:k])
        v = k * sig[k - 1] ** 2
        rad = math.sqrt(2 * (v + rho) / k ** 2 * math.log(math.sqrt((v + rho) / rho) / alpha))
        rows.append((mean, mean - rad, mean + rad))
    return rows


def status(strategy, spy):
    months = len(strategy)
    cum = math.prod(1 + x for x in strategy) / math.prod(1 + x for x in spy) - 1 if months else 0.0
    active = [a - b for a, b in zip(strategy, spy)]
    lo = confidence_sequence(active)[-1][1] if months else None
    stage = "승격" if months >= PROMOTE_MONTHS and lo is not None and lo > 0 else (
        "관찰" if months >= WATCH_MONTHS and cum > 0 else "대기")
    return months, cum, lo, stage


def forward_path(edge=EDGE, seed=8660, n=240):
    rng = random.Random(seed)
    spy = [rng.gauss(0.008, 0.045) for _ in range(n)]
    strat = [s + rng.gauss(edge, 0.02) for s in spy]          # 초과수익의 흔들림 월 2%
    return strat, spy


def first_promotion(strat, spy):
    for m in range(PROMOTE_MONTHS, len(strat) + 1):
        if status(strat[:m], spy[:m])[3] == "승격":
            return m
    return None


def main():
    daily, rf = make_daily()
    m = monthly(daily, rf)
    bt = backtest(m)
    h = bt["buy_hold"]
    print(f"[A] 가상 지수: {MONTHS}달, 이동평균 창 {SMA_N}달, 비용 {COST:.1%}")
    print(f"평가 {bt['months']}개월(앞 {bt['start']}달은 규칙 준비). 보유: 연 {h['cagr']:.1%}, 최대 낙폭 {h['mdd']:.1%}, 물속 최장 {h['under']}개월")
    print("규칙 | 연 수익 - 보유 | 최대 낙폭 | 물속 최장 | 평균 주식 비중 | 연 전환 횟수 | 줄인 신호 적중 | 늘린 신호 적중 | t=2에 필요한 기간")
    for k in RULES:
        s = bt[k]
        yrs = s["n2"] / 12
        need = "1000년 넘게" if yrs > 1000 else f"{yrs:.0f}년"
        print(f"{k} | {s['cagr'] - h['cagr']:+.1%}p | {s['mdd']:.1%} | {s['under']}개월 | {s['avg_w']:.0%} | {s['switch']:.1f} | "
              f"{s['hit_cut']:.0%} | {s['hit_raise']:.0%} | {need} (월평균 차이 {s['mdiff'] * 100:+.3f}%p)")
    print()
    recs, changes = live(LIVE)
    print("[B] 가상 라이브 기록 7개: 구간 | 포트폴리오 | 비교 대상(60/20/20) | 차이 | 주식 비중")
    for a, b, rp, rb, eq in recs:
        print(f"{a}→{b} | {rp:+.2%} | {rb:+.2%} | {rp - rb:+.2%}p | {eq:.1%}")
    cp = math.prod(1 + x[2] for x in recs) - 1
    cb = math.prod(1 + x[3] for x in recs) - 1
    print(f"누적: 포트폴리오 {cp:+.2%}, 비교 대상 {cb:+.2%}, 차이 {cp - cb:+.2%}p / 설정 변경 {len(changes)}건: "
          + ", ".join(f"{a}→{b}({x}→{y})" for a, b, x, y in changes))
    print()
    strat, spy = forward_path()
    print(f"[C] 참 초과수익 월 {EDGE:+.1%} 인 가상 전략(씨앗 8660), 승격 {PROMOTE_MONTHS}달·관찰 {WATCH_MONTHS}달, α={ALPHA}")
    print("셈한 개월 | 누적 초과 | 신뢰수열 하한(월) | 판정")
    for n in (0, 2, 4, 6, 12, 24, 60, 120, 240):
        mo, cum, lo, st = status(strat[:n], spy[:n])
        print(f"{mo} | {cum:+.1%} | {'없음' if lo is None else f'{lo:+.2%}'} | {st}")
    fp = first_promotion(strat, spy)
    print(f"처음 승격한 달: {fp if fp else '240달 안에 없음'}")


if __name__ == "__main__":
    main()
