"""10장 직접 해 볼 것: 코어(주식 70, 채권 30)에 위성을 붙이는 두 규칙.

표준 라이브러리만 쓴다. 가상 코어와 위성 넷의 월 수익을 만들고
원래 책 simulate 의 두 규칙(확신 배분, 증거 배분)과 stats 를 다시 적는다.
난수 씨앗 10~29 로 20개 역사를 만들어 평균을 낸다.
인자: python ch10_try.py [확신 비중] [증거 한 칸]  (기본 0.30 0.05)
"""
import math
import random
import statistics
import sys

CONV_W = float(sys.argv[1]) if len(sys.argv) > 1 else 0.30   # 확신 배분: 1등 위성 하나에 주는 비중
EV_STEP = float(sys.argv[2]) if len(sys.argv) > 2 else 0.05  # 증거 배분: 위성 하나의 최대 비중
COST = 0.001                    # 움직인 비중 1당 거래비용
SATS = ["covered_call", "lever3x", "theme", "momentum"]
GAMMAS = [2, 3, 5, 8]
WARM, EVAL = 120, 438           # 앞 10년은 이력만, 뒤 36.5년(438달)을 평가
SEEDS = range(10, 30)


# ---- 1. 가상 코어와 위성 넷 ------------------------------------------------
def make_history(seed, T=WARM + EVAL):
    rng = random.Random(seed)
    ph1, ph2 = rng.uniform(0, 2 * math.pi), rng.uniform(0, 2 * math.pi)
    H = {k: [] for k in ["core_eq", "core_bd"] + SATS}
    for t in range(T):
        eq = rng.gauss(0.0075, 0.042)
        if rng.random() < 0.012:                       # 드문 큰 하락 달
            eq += rng.gauss(-0.10, 0.04)
        bd = 0.0040 + rng.gauss(0, 0.012) - 0.05 * (eq - 0.0075)
        cc = 0.0065 + (0.5 * eq if eq > 0 else 1.05 * eq)  # 오름은 절반, 내림은 조금 더, 대신 프리미엄
        lev = 3 * eq - 2 * 0.003 - 0.0008                # 3배: 빌린 2배의 이자와 보수
        theme = 1.1 * eq + 0.006 * math.sin(2 * math.pi * t / 96 + ph1) + rng.gauss(0, 0.030) - 0.0010
        mom = eq + 0.005 * math.sin(2 * math.pi * t / 120 + ph2) + rng.gauss(0, 0.025) - 0.0008
        if rng.random() < 0.006:                       # 모멘텀의 드문 급락
            mom -= 0.15
        for k, v in zip(H, (eq, bd, cc, lev, theme, mom)):
            H[k].append(max(v, -0.95))
    return H


# ---- 2. 두 규칙으로 해마다 비중을 정해 굴리기 ------------------------------
def tstat(x):
    s = statistics.stdev(x)
    return statistics.mean(x) / s * math.sqrt(len(x)) if s > 0 else 0.0


def decide(H, core_r, t, rule, conv_w=CONV_W, ev_step=EV_STEP, look=120):
    """t 직전 달까지의 자료만 보고 위성 비중을 정한다."""
    sw = {s: 0.0 for s in SATS}
    if rule == "conviction":
        best, bv = None, -math.inf
        for s in SATS:
            if t >= look:
                v = math.prod(1 + x for x in H[s][t - look:t]) / math.prod(1 + x for x in core_r[t - look:t])
                if v > bv:
                    best, bv = s, v
        if best:
            sw[best] = conv_w
    elif rule == "evidence":
        for s in SATS:
            if t >= 60:
                d = [H[s][k] - core_r[k] for k in range(t - 60, t)]
                tt = tstat(d)
                stage = 0 if tt < 1 else (1 / 3 if tt < 2 else (2 / 3 if tt < 3 else 1))
                sw[s] = ev_step * stage
    return sw


def simulate(H, rule, conv_w=CONV_W, ev_step=EV_STEP, look=120, bench="monthly"):
    T = len(H["core_eq"])
    core_m = [0.7 * a + 0.3 * b for a, b in zip(H["core_eq"], H["core_bd"])]   # 원래 코드의 core_r(매달 70:30)
    keys = ["core_eq", "core_bd"] + SATS
    w, rets, satw, picks = None, [], [], []
    for t in range(WARM, T):
        if (t - WARM) % 12 == 0:                       # 해마다 1월에 다시 정한다
            sw = decide(H, core_m, t, rule, conv_w, ev_step, look) if rule != "core" else {s: 0.0 for s in SATS}
            tot = sum(sw.values())
            tgt = [0.7 * (1 - tot), 0.3 * (1 - tot)] + [sw[s] for s in SATS]
            cost = COST * (sum(abs(a - b) for a, b in zip(tgt, w)) if w is not None else 0.0)
            w = tgt
            satw.append(tot)
            picks.append(tuple(sw[s] for s in SATS))
        else:
            cost = 0.0
        g = [H[k][t] for k in keys]
        rp = sum(a * b for a, b in zip(w, g))
        w = [a * (1 + b) / (1 + rp) for a, b in zip(w, g)]   # 한 달 동안 비중이 흘러간다
        rets.append((1 + rp) * (1 - cost) - 1)
    return rets, satw, picks


def core_annual(H):
    """해마다 한 번 70:30 으로 되돌리는 코어(simulate 의 '코어만'과 같은 규칙)."""
    return simulate(H, "core")[0]


# ---- 3. 성적표 ------------------------------------------------------------
def ce(r, g):
    """월 확실성등가를 연으로: (평균 (1+r)^(1-γ))^(1/(1-γ)) 를 12제곱."""
    m = statistics.mean((1 + x) ** (1 - g) for x in r) ** (1 / (1 - g))
    return m ** 12 - 1


def stats(r, core):
    w, peak, mdd = 1.0, 1.0, 0.0
    for x in r:
        w *= 1 + x
        peak = max(peak, w)
        mdd = min(mdd, w / peak - 1)
    d = [a - b for a, b in zip(r, core)]
    return {"cagr": w ** (12 / len(r)) - 1, "mdd": mdd, **{f"ce{g}": ce(r, g) for g in GAMMAS},
            "te": statistics.stdev(d) * math.sqrt(12)}


def main():
    print(f"설정: 확신 비중 {CONV_W:.2f}, 증거 한 칸 {EV_STEP:.2f}, 거래비용 {COST:.1%}, 이력 {WARM}달 + 평가 {EVAL}달, 역사 {len(SEEDS)}개")
    H0 = make_history(10)
    print("가상 자료(씨앗 10, 평가 구간) 연 수익: " + ", ".join(
        f"{k} {stats(H0[k][WARM:], H0[k][WARM:])['cagr']:.1%}" for k in ["core_eq", "core_bd"] + SATS))
    print()
    rules = [("core", "코어만"), ("conviction", "확신"), ("evidence", "증거")]
    acc = {k: [] for k, _ in rules}
    pick_count = {s: 0 for s in SATS}
    ev_by_sat = {s: [] for s in SATS}
    ev_max = 0.0
    print("씨앗 | 코어만 연수익·낙폭·CE8 | 확신 연수익·낙폭·CE8 | 증거 연수익·낙폭·CE8·평균위성")
    for sd in SEEDS:
        H = make_history(sd)
        core_m = [0.7 * a + 0.3 * b for a, b in zip(H["core_eq"][WARM:], H["core_bd"][WARM:])]
        line = [str(sd)]
        for k, _ in rules:
            r, satw, picks = simulate(H, k)
            s = stats(r, core_m)
            s["satw"] = statistics.mean(satw)
            acc[k].append(s)
            line.append(f"{s['cagr']:.1%} {s['mdd']:.1%} {s['ce8']:.1%}" + (f" {s['satw']:.1%}" if k == "evidence" else ""))
            if k == "conviction":
                for p in picks:
                    for s_, v in zip(SATS, p):
                        pick_count[s_] += v > 0
            if k == "evidence":
                ev_max = max(ev_max, max(satw))
                for p in picks:
                    for s_, v in zip(SATS, p):
                        ev_by_sat[s_].append(v)
        print(" | ".join(line))
    print()
    print("규칙 | 연 수익 | 최대 낙폭 | CE(γ=2) | CE(γ=5) | CE(γ=8) | 평균 위성 비중 | 코어 대비 추적오차   (20개 역사 평균)")
    for k, name in rules:
        a = acc[k]
        m = lambda key: statistics.mean(x[key] for x in a)
        print(f"{name} | {m('cagr'):.1%} | {m('mdd'):.1%} | {m('ce2'):.1%} | {m('ce5'):.1%} | {m('ce8'):.1%} | {m('satw'):.1%} | {m('te'):.1%}")
    print()
    for k, name in rules[1:]:
        hi_c = sum(x["cagr"] > c["cagr"] for x, c in zip(acc[k], acc["core"]))
        hi_ce = sum(x["ce8"] > c["ce8"] for x, c in zip(acc[k], acc["core"]))
        print(f"{name}: 20개 역사 중 연 수익이 코어보다 높은 경우 {hi_c}개, CE(γ=8)가 높은 경우 {hi_ce}개")
    n_dec = len(SEEDS) * math.ceil(EVAL / 12)
    print("확신 배분이 1등으로 고른 횟수(전체 " + str(n_dec) + "번 결정): " + ", ".join(f"{s} {pick_count[s]}" for s in SATS))
    print("증거 배분의 위성별 평균 비중: " + ", ".join(f"{s} {statistics.mean(ev_by_sat[s]):.2%}" for s in SATS)
          + f" / 한 해 최대 합계 {ev_max:.1%}")


if __name__ == "__main__":
    main()
