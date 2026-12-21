"""11장 민감도: 참 초과수익과 승격까지의 달, 이동평균 창, 비용, 가상 지수의 다른 역사.

ch11_try.py 의 함수를 불러 쓴다. 승격 판정은 달마다 신뢰수열을 처음부터 다시 계산하면 느리므로,
접두 표준편차를 한 번만 구해 두는 빠른 판(lo_path)을 쓰고 첫 씨앗에서 원래 판과 같은지 검산한다.
"""
import math
import os
import statistics
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ch11_try as c  # noqa: E402


def lo_path(d, alpha=c.ALPHA):
    """m=1..n 각각에서 status 가 쓰는 신뢰수열 하한(마지막 시점)."""
    n = len(d)
    s1, s2, sig, out = 0.0, 0.0, [], []
    abs_sum = 0.0
    for k in range(1, n + 1):
        x = d[k - 1]
        s1 += x
        s2 += x * x
        abs_sum += abs(x)
        sig.append(math.sqrt(max((s2 - s1 * s1 / k) / (k - 1), 0.0)) if k > 1 else None)
        sg = [max(abs_sum / k, 1e-6)] + [max(v, 1e-6) for v in sig[1:]]
        rho = statistics.median(sg) ** 2 * 12
        v = k * sg[-1] ** 2
        rad = math.sqrt(2 * (v + rho) / k ** 2 * math.log(math.sqrt((v + rho) / rho) / alpha))
        out.append(s1 / k - rad)
    return out


def promote_month(edge, seed, n=240):
    strat, spy = c.forward_path(edge, seed, n)
    lo = lo_path([a - b for a, b in zip(strat, spy)])
    for m in range(c.PROMOTE_MONTHS, n + 1):
        if lo[m - 1] > 0:
            return m
    return None


def main():
    strat, spy = c.forward_path(0.004, 8660)
    fast = lo_path([a - b for a, b in zip(strat, spy)])
    slow = [c.status(strat[:m], spy[:m])[2] for m in (6, 60, 168, 240)]
    print("검산(씨앗 8660, 6·60·168·240달 하한): 원래 판 " + ", ".join(f"{x:+.5f}" for x in slow)
          + " / 빠른 판 " + ", ".join(f"{fast[m - 1]:+.5f}" for m in (6, 60, 168, 240)))
    print(f"첫 승격: 원래 판 {c.first_promotion(strat, spy)}달 / 빠른 판 {promote_month(0.004, 8660)}달")
    print()
    print("[1] 참 초과수익(월)과 승격까지의 달 — 씨앗 8660~8859 의 200개 가상 전략, 240달까지")
    print("참 초과수익 | 24달 안 승격 | 60달 안 | 120달 안 | 240달 안 | 승격한 것의 중앙값(달)")
    for e in (0.0, 0.004, 0.01, 0.02):
        ms = [promote_month(e, sd) for sd in range(8660, 8860)]
        got = sorted(m for m in ms if m)
        share = lambda lim: sum(1 for m in got if m <= lim) / len(ms)
        med = statistics.median(got) if got else None
        print(f"{e:+.3f} | {share(24):.0%} | {share(60):.0%} | {share(120):.0%} | {share(240):.0%} | {med if med else '-'}")
    print()

    daily, rf = c.make_daily()
    m = c.monthly(daily, rf)
    print("[2] 이동평균 창(달) — 씨앗 11 지수, sma 규칙만")
    print("창 | 연 수익 - 보유 | 최대 낙폭 | 연 전환 | 줄인 신호 적중")
    for n in (6, 8, 10, 12, 20):
        bt = c.backtest(m, n_sma=n)
        s = bt["sma10"]
        print(f"{n} | {s['cagr'] - bt['buy_hold']['cagr']:+.1%}p | {s['mdd']:.1%} | {s['switch']:.1f} | {s['hit_cut']:.0%}")
    print()
    print("[3] 비용 — 씨앗 11 지수, 연 수익 - 보유")
    print("비용 | sma10 | tsmom12 | voltarget | ensemble")
    for cost in (0.0, 0.001, 0.003, 0.01):
        bt = c.backtest(m, cost=cost)
        print(f"{cost:.1%} | " + " | ".join(f"{bt[k]['cagr'] - bt['buy_hold']['cagr']:+.2%}p" for k in c.RULES))
    print()
    print("[4] 가상 지수의 다른 역사 20개(씨앗 11~30)")
    acc = {k: [] for k in c.RULES}
    hold = []
    for sd in range(11, 31):
        d, r_ = c.make_daily(sd)
        bt = c.backtest(c.monthly(d, r_))
        hold.append(bt["buy_hold"])
        for k in c.RULES:
            acc[k].append(bt[k])
    print(f"보유 | 연 수익 평균 {statistics.mean(h['cagr'] for h in hold):.1%} | 최대 낙폭 평균 {statistics.mean(h['mdd'] for h in hold):.1%}")
    print("규칙 | 보유보다 연 수익 높은 역사 | 연 수익 차이 평균 | 최대 낙폭 평균 | 낙폭이 얕아진 역사 | 줄인 신호 적중 평균")
    for k in c.RULES:
        a = acc[k]
        win = sum(x["cagr"] > h["cagr"] for x, h in zip(a, hold))
        shal = sum(x["mdd"] > h["mdd"] for x, h in zip(a, hold))
        print(f"{k} | {win}/20 | {statistics.mean(x['cagr'] - h['cagr'] for x, h in zip(a, hold)):+.2%}p | "
              f"{statistics.mean(x['mdd'] for x in a):.1%} | {shal}/20 | {statistics.mean(x['hit_cut'] for x in a):.0%}")


if __name__ == "__main__":
    main()
