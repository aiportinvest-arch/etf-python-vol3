"""7장 직접 해 볼 것: 리밸런싱 규칙과 '한 번에 넣기 대 나눠 넣기'.

표준 라이브러리만 쓴다. 가상 월 수익률(난수 씨앗 7, 720달)을 네 칸
[미국 주식, 한국 주식, 채권, 현금]으로 만들고, 원래 책의 target·run·stats·entry 를
같은 순서와 같은 비용(보수·거래비용 각 연 0.1%)으로 다시 적는다.
인자: python ch07_try.py [밴드 폭] [거래비용]  (기본 0.05 0.001)
"""
import math
import random
import sys

BAND = float(sys.argv[1]) if len(sys.argv) > 1 else 0.05  # 밴드 규칙의 허용 폭(주식 칸 합 기준)
COST = float(sys.argv[2]) if len(sys.argv) > 2 else 0.001  # 회전율 1당 거래비용
FEE = 0.001  # 연 보수(현금 칸 제외)
METHODS = ["never", "monthly", "quarterly", "annual", "band"]
NAMES = {"never": "안 함", "monthly": "매월", "quarterly": "분기", "annual": "매년",
         "band": "밴드", "band_each": "칸별 밴드"}
GAMMAS = [2, 3, 5, 8]
T = 720


# ---- 1. 가상 월 수익률: 네 칸 ------------------------------------------------
def make_data(seed=7, T=T):
    rng = random.Random(seed)
    X, months = [], []
    for t in range(T):
        z1, z2, z3 = rng.gauss(0, 1), rng.gauss(0, 1), rng.gauss(0, 1)
        us = 0.0085 + 0.042 * z1
        if rng.random() < 0.01:  # 드문 급락
            us += -0.12
        kr = 0.0075 + 0.060 * (0.55 * z1 + math.sqrt(1 - 0.55 ** 2) * z2)
        bond = 0.0035 + 0.016 * (0.10 * z1 + math.sqrt(1 - 0.10 ** 2) * z3)
        cash = max(0.0, 0.0028 + 0.0006 * rng.gauss(0, 1))
        X.append([us, kr, bond, cash])
        months.append(t % 12 + 1)  # 1월부터 시작하는 달 번호
    return X, months


# ---- 2. 목표 비중 --------------------------------------------------------
def target(e, mkt="us"):
    return [e, 0.0, 1 - e, 0.0] if mkt == "us" else [0.7 * e, 0.3 * e, 1 - e, 0.0]


# ---- 3. 규칙대로 한 달씩 굴리기(원래 run) ---------------------------------
def run(X, months, w_t, method, band=BAND, cost_rate=COST, fee=FEE):
    feev = [fee / 12, fee / 12, fee / 12, 0.0]
    w = list(w_t)
    out, turn, n_reb, eq_path = [], 0.0, 0, []
    for t in range(len(X)):
        g = [X[t][i] - feev[i] for i in range(4)]
        rp = sum(w[i] * g[i] for i in range(4))
        w = [w[i] * (1 + g[i]) / (1 + rp) for i in range(4)]
        m = months[t]
        eq_now, eq_tgt = w[0] + w[1], w_t[0] + w_t[1]
        reb = {"never": False, "monthly": True, "quarterly": m in (3, 6, 9, 12), "annual": m == 12,
               "band": abs(eq_now - eq_tgt) > band,
               "band_each": any(abs(w[i] - w_t[i]) > band for i in range(4))}[method]
        cost = 0.0
        if reb:
            to = sum(abs(w_t[i] - w[i]) for i in range(4))
            turn += to
            n_reb += 1
            cost = cost_rate * to
            w = list(w_t)
        out.append((1 + rp) * (1 - cost) - 1)
        eq_path.append(w[0] + w[1])
    return out, turn / (len(X) / 12), w[0] + w[1], n_reb, eq_path, w


# ---- 4. 성적표(원래 stats) -------------------------------------------------
def stats(r):
    w, peak, mdd, longest, cur = 1.0, 1.0, 0.0, 0, 0
    for x in r:
        w *= 1 + x
        peak = max(peak, w)
        dd = w / peak - 1
        mdd = min(mdd, dd)
        cur = cur + 1 if dd < 0 else 0
        longest = max(longest, cur)
    n = len(r)
    mean = sum(r) / n
    sd = math.sqrt(sum((x - mean) ** 2 for x in r) / (n - 1))
    ce = {g: ((sum((1 + x) ** (1 - g) for x in r) / n) ** (1 / (1 - g))) ** 12 - 1 for g in GAMMAS}
    return {"cagr": w ** (12 / n) - 1, "vol": sd * math.sqrt(12), "mdd": mdd, "under": longest, "ce": ce}


# ---- 5. 한 번에 넣기 대 나눠 넣기(원래 entry) ------------------------------
def staged_value(seg, mseg, wt, k, cost_rate=COST, fee=FEE):
    feev = [fee / 12, fee / 12, fee / 12, 0.0]
    inv, cash = 0.0, 1.0
    w = list(wt)
    for t in range(len(seg)):
        if t < k:  # 처음 k달 동안 1/k 씩 현금에서 옮긴다
            inv += 1.0 / k
            cash -= 1.0 / k
        g = [seg[t][i] - feev[i] for i in range(4)]
        rp = sum(w[i] * g[i] for i in range(4))
        w = [w[i] * (1 + g[i]) / (1 + rp) for i in range(4)]
        inv *= 1 + rp
        cash *= 1 + seg[t][3]
        if mseg[t] == 12:
            to = sum(abs(wt[i] - w[i]) for i in range(4))
            inv *= 1 - cost_rate * to
            w = list(wt)
    return inv + cash


def lump_values(X, months, wt, horizon=120):
    vals = []
    for s in range(len(X) - horizon + 1):
        seg, mseg = X[s:s + horizon], months[s:s + horizon]
        r = run(seg, mseg, wt, "annual")[0]
        v = 1.0
        for x in r:
            v *= 1 + x
        vals.append(v)
    return vals


def entry(X, months, e, k, horizon=120, mkt="us", lumps=None):
    wt = target(e, mkt)
    lumps = lumps or lump_values(X, months, wt, horizon)
    diffs = []
    for s in range(len(X) - horizon + 1):
        staged = staged_value(X[s:s + horizon], months[s:s + horizon], wt, k)
        diffs.append((s, lumps[s] / staged - 1))
    return diffs


def median(xs):
    xs = sorted(xs)
    n = len(xs)
    return xs[n // 2] if n % 2 else (xs[n // 2 - 1] + xs[n // 2]) / 2


def summarize(diffs):
    d = [x for _, x in diffs]
    worst = min(diffs, key=lambda p: p[1])
    return {"n": len(d), "win": sum(x > 0 for x in d) / len(d), "med": median(d),
            "worst": worst[1], "worst_s": worst[0], "best": max(d)}


def main():
    sys.stdout.reconfigure(encoding="utf-8")  # 출력 파일을 UTF-8로
    X, months = make_data()
    col = list(zip(*X))
    print(f"설정: 밴드 폭 {BAND:.0%}p, 거래비용 {COST:.2%}/회전율1, 보수 연 {FEE:.1%}, 달 수 {T}, 씨앗 7")
    for name, c in zip(("미국 주식", "한국 주식", "채권", "현금"), col):
        m = sum(c) / len(c)
        sd = math.sqrt(sum((x - m) ** 2 for x in c) / (len(c) - 1))
        print(f"  {name}: 연 산술평균 {m * 12:.1%}, 연 변동성 {sd * math.sqrt(12):.1%}")
    print()

    print("[표 1] 주식 60% 목표(미국 계좌) | 연 수익 | 변동성 | 최대 낙폭 | 물속 최장 | 연 회전율 | 리밸런싱 횟수 | 마지막 주식 비중 | CE(γ=3)")
    w60 = target(0.6)
    for m in METHODS:
        r, turn, eq_end, n_reb, _, _ = run(X, months, w60, m)
        s = stats(r)
        print(f"  {NAMES[m]} | {s['cagr']:.2%} | {s['vol']:.1%} | {s['mdd']:.1%} | {s['under']}개월 | "
              f"{turn:.1%} | {n_reb} | {eq_end:.1%} | {s['ce'][3]:.2%}")
    print()

    print("[표 2] 주식 비중별, 안 함 대 매년 | 연 수익 | 변동성 | 최대 낙폭 | 마지막 주식 비중 | CE(γ=2,3,5,8)")
    for e in (1.0, 0.8, 0.6, 0.4):
        for m in ("never", "annual"):
            r, turn, eq_end, n_reb, _, _ = run(X, months, target(e), m)
            s = stats(r)
            ce = ", ".join(f"{s['ce'][g]:.2%}" for g in GAMMAS)
            print(f"  주식 {e:.0%} {NAMES[m]} | {s['cagr']:.2%} | {s['vol']:.1%} | {s['mdd']:.1%} | {eq_end:.1%} | {ce}")
    print()

    print("[표 3] 밴드가 걸리는가 | 목표 | 규칙 | 리밸런싱 횟수 | 연 회전율 | 마지막 비중(미국,한국,채권,현금)")
    for mkt, e, m in (("us", 1.0, "band"), ("kr", 1.0, "band"), ("kr", 1.0, "band_each"), ("kr", 0.6, "band"),
                      ("kr", 0.6, "band_each")):
        r, turn, eq_end, n_reb, _, w = run(X, months, target(e, mkt), m)
        lab = "원화(미70:한30)" if mkt == "kr" else "달러"
        print(f"  {lab} 주식 {e:.0%} | {NAMES[m]} | {n_reb} | {turn:.1%} | " + ", ".join(f"{x:.1%}" for x in w))
    print()

    print("[표 4] 한 번에 대 나눠 넣기(10년 창, 미국 계좌) | 주식 | 나눠 넣는 기간 | 창 수 | 한 번에가 이긴 비율 | 차이 중앙값 | 가장 큰 후회(시작 달 번호) | 가장 큰 이득")
    for e in (1.0, 0.6):
        lumps = lump_values(X, months, target(e))
        for k in (6, 12, 24):
            d = summarize(entry(X, months, e, k, lumps=lumps))
            print(f"  {e:.0%} | {k}개월 | {d['n']} | {d['win']:.1%} | {d['med']:+.1%} | {d['worst']:+.1%}({d['worst_s']}) | {d['best']:+.1%}")


if __name__ == "__main__":
    main()
