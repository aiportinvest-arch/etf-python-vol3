"""12장 직접 해 볼 것: 위험회피도(γ)로 고르는 다섯 단의 표준배분.

표준 라이브러리만 쓴다. 가상 원화 월 수익(네 칸, 난수 씨앗 20260923)을 만들고
원래 책 ch12_gamma_models.py 의 LADDER·targets_for·run_path·ce·block_idx 와
γ마다 1위·2위 판정, 사이트용 기간별 범위(정상 부트스트랩), 낙폭으로 범위 고르기를 다시 적는다.
인자: python ch12_try.py [T(달)] [부트스트랩 횟수] [블록 길이]  (기본 300 500 12)
"""
import math
import random
import statistics
import sys

T = int(sys.argv[1]) if len(sys.argv) > 1 else 300
NB = int(sys.argv[2]) if len(sys.argv) > 2 else 500
BLOCK = int(sys.argv[3]) if len(sys.argv) > 3 else 12
SEED = 20260923
SLEEVES = ["US_EQ", "KR_EQ", "KR_BOND", "CASH"]
GAMMAS = [0.5, 1, 2, 2.35, 3, 5, 8, 10]
FEE = [0.001, 0.001, 0.001, 0.0]
COST = 0.001
LADDER = {"M1": ("안정형", [0.15, 0.05, 0.60, 0.20]), "M2": ("안정추구형", [0.25, 0.10, 0.55, 0.10]),
          "M3": ("균형형", [0.35, 0.15, 0.50, 0.0]), "M4": ("성장형", [0.50, 0.20, 0.30, 0.0]),
          "M5": ("주식형", [0.70, 0.30, 0.0, 0.0])}


# ---- 1. 가상 원화 월 수익(네 칸) -------------------------------------------
def make_blocks(T=T, seed=SEED):
    rng = random.Random(seed)
    X = []
    for _ in range(T):
        z = rng.gauss(0, 1)
        us = 0.0075 + 0.040 * z                          # 미국 주식(달러)
        kr = 0.0075 + 0.030 * z + 0.032 * rng.gauss(0, 1)  # 한국 주식(배당 포함)
        fx = 0.0005 - 0.010 * z + 0.020 * rng.gauss(0, 1)  # 원/달러: 주식이 빠지면 원화 약세
        bd = 0.0035 - 0.004 * z + 0.010 * rng.gauss(0, 1)  # 국고채 10년
        if rng.random() < 0.015:                          # 큰 하락 달
            us, kr, fx, bd = us - 0.10, kr - 0.11, fx + 0.04, bd + 0.01
        cash = 0.0022
        X.append([(1 + us) * (1 + fx) - 1, kr, bd, cash])
    return X


# ---- 2. 목표 비중, 추세 신호, 한 역사 굴리기 ------------------------------
def targets_for(base, sig_on):
    w = list(base)
    if sig_on is not None:
        for j in (0, 1):                                  # 주식 칸이 10개월선 아래면 예금으로
            if not sig_on[j]:
                w[3] += w[j]
                w[j] = 0.0
    return w


def signals(X):
    """칸마다 지수 수준이 10개월 평균 이상인가. on[t] 는 t 달 말에 알 수 있는 값."""
    lv, on = [[1.0], [1.0]], []
    for t in range(len(X)):
        for j in (0, 1):
            lv[j].append(lv[j][-1] * (1 + X[t][j]))
        row = []
        for j in (0, 1):
            p = lv[j][1:]
            row.append(True if len(p) < 10 else p[-1] >= statistics.mean(p[-10:]))
        on.append(tuple(row))
    return on


def run_path(X, base, trend=False):
    on = signals(X) if trend else None
    s0 = (True, True) if trend else None
    w = targets_for(base, s0)
    rets, turn, off = [], 0.0, 0
    for t in range(len(X)):
        g = [x - f / 12 for x, f in zip(X[t], FEE)]
        rp = sum(a * b for a, b in zip(w, g))
        w = [a * (1 + b) / (1 + rp) for a, b in zip(w, g)]
        s_new = on[t] if trend else None                  # t 달 말 신호 → t+1 달부터
        dec = t % 12 == 11                                # 12월
        changed = trend and s_new != s0
        cost = 0.0
        if dec or changed:
            tgt = targets_for(base, s_new)
            to = sum(abs(a - b) for a, b in zip(tgt, w))
            turn += to
            cost = COST * to
            w = tgt
        if trend:
            s0 = s_new
            off += int(not all(s_new))
        rets.append((1 + rp) * (1 - cost) - 1)
    return rets, turn / (len(X) / 12), off


# ---- 3. 확실성등가, 성적표 ------------------------------------------------
def ce_log(L, g):
    """L = log(1+r) 목록. 원래 ce 와 같은 식을 로그로 계산한다."""
    if g == 1:
        m = math.exp(statistics.fmean(L))
    else:
        m = statistics.fmean(math.exp((1 - g) * x) for x in L) ** (1 / (1 - g))
    return m ** 12 - 1


def ce(r, g):
    if any(1 + x <= 0 for x in r):
        return -1.0
    return ce_log([math.log1p(x) for x in r], g)


def pct(xs, q):
    xs = sorted(xs)
    k = (len(xs) - 1) * q / 100
    f = math.floor(k)
    c = min(f + 1, len(xs) - 1)
    return xs[f] + (xs[c] - xs[f]) * (k - f)


def stats(r):
    w, peak, mdd, run, under = 1.0, 1.0, 0.0, 0, 0
    path = []
    for x in r:
        w *= 1 + x
        path.append(w)
        peak = max(peak, w)
        mdd = min(mdd, w / peak - 1)
        run = run + 1 if w < peak else 0
        under = max(under, run)
    r12 = [math.prod(1 + x for x in r[t:t + 12]) - 1 for t in range(len(r) - 11)]
    return {"cagr": w ** (12 / len(r)) - 1, "mdd": mdd, "under": under, "worst12": min(r12), "p10_12": pct(r12, 10)}


# ---- 4. 블록 부트스트랩과 1위·2위 판정 ------------------------------------
def block_idx(T, n, block, rng):
    """원형 이동 블록: 시작점을 무작위로 뽑아 block 달씩 이어 붙이고 T 에서 자른다."""
    out = []
    for _ in range(n):
        idx = []
        while len(idx) < T:
            s = rng.randrange(T)
            idx.extend((s + k) % T for k in range(block))
        out.append(idx[:T])
    return out


def gamma_table(series, nb=NB, block=BLOCK, gammas=GAMMAS, sets=("plain", "trend")):
    rng = random.Random(SEED)
    keys = list(series)
    Ts = len(series[keys[0]])
    L = {k: [math.log1p(x) for x in series[k]] for k in keys}
    B = block_idx(Ts, nb, block, rng)
    rows = []
    for g in gammas:
        pt = {k: ce_log(L[k], g) for k in keys}
        for sset in sets:
            cand = [f"M{i}:{sset}" for i in range(1, 6)]
            order = sorted(cand, key=lambda k: -pt[k])
            b, ru = order[0], order[1]
            gaps = [ce_log([L[b][i] for i in idx], g) - ce_log([L[ru][i] for i in idx], g) for idx in B]
            lo, hi = pct(gaps, 2.5), pct(gaps, 97.5)
            rows.append((g, sset, b.split(":")[0], ru.split(":")[0], pt[b] - pt[ru], lo, hi, lo > 0))
    return rows


# ---- 5. 사이트용 기간별 범위(정상 부트스트랩) -----------------------------
def stationary_paths(Ts, n_paths, L, rng, mean_block=12):
    """평균 mean_block 달 길이의 무작위 블록으로 L 달짜리 표본 경로의 번호를 만든다."""
    paths = []
    for _ in range(n_paths):
        i = rng.randrange(Ts)
        idx = [i]
        for _ in range(L - 1):
            i = rng.randrange(Ts) if rng.random() < 1 / mean_block else (i + 1) % Ts
            idx.append(i)
        paths.append(idx)
    return paths


def horizon_range(r, paths, contrib=0.0):
    """처음 1, 매달 contrib 를 넣었을 때 끝 금액의 10/50/90%."""
    ends = []
    for idx in paths:
        v = 1.0
        for i in idx:
            v = (v + contrib) * (1 + r[i])
        ends.append(v)
    return pct(ends, 10), pct(ends, 50), pct(ends, 90)


def pick_range(tol, deepest):
    """견딜 낙폭 tol 보다 얕은 모델 가운데 가장 높은 단과 한 단 아래."""
    ok = [m for m in sorted(deepest) if deepest[m] >= tol]
    if not ok:
        return []
    top = ok[-1]
    i = int(top[1])
    return [f"M{i - 1}", top] if i > 1 else [top]


def main():
    X = make_blocks()
    print(f"설정: {T}달, 부트스트랩 {NB}번, 블록 {BLOCK}달, 씨앗 {SEED}")
    for j, s in enumerate(SLEEVES):
        st = stats([x[j] for x in X])
        print(f"  {s}: 연 {st['cagr']:.1%}, 최대 낙폭 {st['mdd']:.1%}")
    print()
    series, info = {}, {}
    print("모델 | 연 수익 | 최대 낙폭 | 물속 최장 | 최악 12개월 | 12개월 하위 10% | 연 회전 | 추세: 연 수익·낙폭·예금으로 비킨 달")
    for m, (name, base) in LADDER.items():
        r, turn, _ = run_path(X, base)
        rt, turn_t, off = run_path(X, base, trend=True)
        series[f"{m}:plain"], series[f"{m}:trend"] = r, rt
        s, st = stats(r), stats(rt)
        info[m] = s
        print(f"{m} {name} | {s['cagr']:.1%} | {s['mdd']:.1%} | {s['under']}개월 | {s['worst12']:.1%} | {s['p10_12']:.1%} | "
              f"{turn:.2f} | {st['cagr']:.1%} {st['mdd']:.1%} {off}달")
    print()
    print("γ | 묶음 | 1등 | 2등 | CE 차이(연) | 95% 구간 | 가려지나")
    rows = gamma_table(series)
    for g, sset, b, ru, gap, lo, hi, dist in rows:
        print(f"{g} | {sset} | {b} {LADDER[b][0]} | {ru} {LADDER[ru][0]} | {gap * 100:+.2f}%p | "
              f"{lo * 100:+.2f} ~ {hi * 100:+.2f}%p | {'예' if dist else '아니오'}")
    print(f"가려진 판정: {sum(x[7] for x in rows)}/{len(rows)}")
    print()
    rng = random.Random(SEED + 1)
    P10 = stationary_paths(T, 1000, 120, rng)
    print("10년 범위(정상 부트스트랩 1,000개) | 연평균 10/50/90% | 1억 + 매월 1% 적립 끝 금액 10/50/90%(억 원)")
    for m in LADDER:
        a = horizon_range(series[f"{m}:plain"], P10)
        b = horizon_range(series[f"{m}:plain"], P10, contrib=0.01)
        print(f"{m} | " + " / ".join(f"{v ** (1 / 10) - 1:.1%}" for v in a) + " | " + " / ".join(f"{v:.2f}" for v in b))
    P40 = stationary_paths(T, 400, 480, random.Random(SEED + 2))
    print("기간별 가운데(50%) 배수, 적립 없음 | 5년 | 10년 | 20년 | 30년 | 40년")
    for m in LADDER:
        r = series[f"{m}:plain"]
        mids = []
        for H in (60, 120, 240, 360, 480):
            ends = [math.prod(1 + r[i] for i in idx[:H]) for idx in P40]
            mids.append(pct(ends, 50))
        print(f"{m} | " + " | ".join(f"{v:.2f}배" for v in mids))
    print()
    tol = -0.35
    mine = {m: info[m]["mdd"] for m in LADDER}
    print(f"견딜 낙폭 {tol:.0%}: 가상 표본 낙폭으로 고른 범위 = {'~'.join(pick_range(tol, mine))}")
    shown = {"M1": -0.094, "M2": -0.111, "M3": -0.254, "M4": -0.358, "M5": -0.358}
    print(f"견딜 낙폭 {tol:.0%}: 사이트·원래 책 값(M3 −25.4%, M4 −35.8%, M5 는 M4 이하로 둠)으로 고른 범위 = "
          f"{'~'.join(pick_range(tol, shown))}")


if __name__ == "__main__":
    main()
