"""3장 직접 해 볼 것: 매일 L배를 따라가는 상품의 보유 기간별 결과와 변동성 끌림.

표준 라이브러리만 쓴다. 가상 일간 수익률 40년(난수 씨앗 3, 해마다 252거래일)을 만들고,
해마다 연 변동성을 VOLS 에서 하나 뽑는다. 원래 책의 lever·windows·drag 를 다시 적는다.
인자: python ch03_try.py [RF] [L]   (기본 0.03 3)
"""
import math
import random
import statistics
import sys

RF = float(sys.argv[1]) if len(sys.argv) > 1 else 0.03     # 단기금리(연, 고정)
L = float(sys.argv[2]) if len(sys.argv) > 2 else 3.0       # 레버리지 배수
FEE_L, FEE_1, SPREAD = 0.009, 0.001, 0.004                  # 원래 코드와 같은 상수
YEARS, D = 40, 252
VOLS = [0.10, 0.12, 0.14, 0.18, 0.26, 0.40]
MU = 0.08                                                   # 지수의 연 기대수익(산술, 배당 포함 가정)


# ---- 1. 가상 일간 수익률 -------------------------------------------------
def make_days(seed=3, vols=VOLS, years=YEARS):
    rng = random.Random(seed)
    r, yvol = [], []
    for _ in range(years):
        v = rng.choice(vols)
        yvol.append(v)
        for _ in range(D):
            r.append(rng.gauss(MU / D, v / math.sqrt(D)))
    return r, yvol


# ---- 2. 하루의 L배와 청산 (원래 lever 와 같은 식) -------------------------
def lever(r, L=L, fee=FEE_L, spread=SPREAD, rf=RF):
    path, p, dead = [1.0], 1.0, False
    for x in r:
        g = 1 + L * x - (L - 1) * (rf + spread) / D - fee / D
        if g <= 0:
            dead = True
        p = 0.0 if dead else p * g
        path.append(p)
    return path


def one_x(r, fee=FEE_1):
    path, p = [1.0], 1.0
    for x in r:
        p *= 1 + x - fee / D
        path.append(p)
    return path


# ---- 3. 보유 기간별 비교 (원래 windows 의 비율들) --------------------------
def windows(P1, PL, years, step=21, L=L):
    H = years * D
    rows = []
    for s in range(0, len(P1) - 1 - H, step):
        e = s + H
        c1 = (P1[e] / P1[s]) ** (1 / years) - 1
        endval = PL[e] / PL[s] if PL[s] > 0 else 0.0
        cL = endval ** (1 / years) - 1
        peak, mdd = PL[s], 0.0
        for t in range(s, e + 1):
            peak = max(peak, PL[t])
            if peak > 0:
                mdd = min(mdd, PL[t] / peak - 1)
        rows.append((c1, cL, endval, mdd))
    n = len(rows)
    pos = [(c1, cL) for c1, cL, _, _ in rows if c1 > 0.02]
    ratio = sorted(cL / (L * c1) for c1, cL in pos)
    return {"n": n,
            "above_Ltimes": sum(cL > L * c1 for c1, cL, _, _ in rows) / n,
            "below_1x": sum(cL < c1 for c1, cL, _, _ in rows) / n,
            "mdd90": sum(m <= -0.9 for *_, m in rows) / n,
            "end10": sum(ev <= 0.1 for _, _, ev, _ in rows) / n,
            "ratio_med": ratio[len(ratio) // 2] if ratio else float("nan"),
            "pos_n": len(ratio), "above_when_pos": sum(x > 1 for x in ratio) / len(ratio) if ratio else float("nan"),
            "c1_med": statistics.median(c1 for c1, *_ in rows),
            "cL_med": statistics.median(cL for _, cL, _, _ in rows)}


# ---- 4. 변동성 끌림: 해마다 실제와 이론 (원래 drag) ------------------------
def drag(r, L=L, rf=RF):
    rows = []
    for y in range(len(r) // D):
        g = r[y * D:(y + 1) * D]
        r1 = [x - FEE_1 / D for x in g]
        rL = [L * x - (L - 1) * (rf + SPREAD) / D - FEE_L / D for x in g]
        if min(1 + x for x in rL) <= 0:
            continue
        realised = sum(math.log1p(x) for x in rL) - L * sum(math.log1p(x) for x in r1)
        var = statistics.variance(g) * len(g)
        pred = -L * (L - 1) / 2 * var - (L - 1) * (rf + SPREAD) - (FEE_L - L * FEE_1)
        rows.append((y, realised, pred, math.sqrt(var)))
    xs, ys = [p for _, _, p, _ in rows], [q for _, q, _, _ in rows]
    slope, intercept = statistics.linear_regression(xs, ys)
    r2 = statistics.correlation(xs, ys) ** 2
    return {"years": len(rows), "slope": slope, "intercept": intercept, "r2": r2}, rows


def main():
    r, yvol = make_days()
    P1, PL = one_x(r), lever(r)
    print(f"설정: {YEARS}년 x {D}일, L={L:g}, 단기금리 {RF:.1%}, 가산금리 {SPREAD:.1%}, 보수 {FEE_L:.1%}(L배)·{FEE_1:.1%}(1배)")
    print("해마다 뽑힌 변동성 개수: " + ", ".join(f"{v:.0%} {yvol.count(v)}년" for v in VOLS))
    print(f"40년 연 수익률: 지수 1배 {P1[-1] ** (1 / YEARS) - 1:.1%}, {L:g}배 {PL[-1] ** (1 / YEARS) - 1:.1%}, "
          f"끝 값 1배 {P1[-1]:.1f}, {L:g}배 {PL[-1]:.1f}")
    print()
    print(f"보유 기간 | 창 수 | {L:g}배가 지수의 {L:g}배를 넘은 비율 | 1배에 못 미친 비율 | 창 안 -90% 낙폭 | 끝 값 0.1 이하 | 1배>2% 창 수 | 그중 비율>1 | 비율 중앙값 | 1배·{L:g}배 연수익 중앙값")
    for y in (1, 5, 10):
        w = windows(P1, PL, y)
        print(f"{y}년 | {w['n']} | {w['above_Ltimes']:.1%} | {w['below_1x']:.1%} | {w['mdd90']:.1%} | {w['end10']:.1%} | "
              f"{w['pos_n']} | {w['above_when_pos']:.1%} | {w['ratio_med']:.2f} | {w['c1_med']:.1%}·{w['cL_med']:.1%}")
    print()
    d, rows = drag(r)
    print(f"끌림 회귀: 기울기 {d['slope']:.3f}, 절편 {d['intercept']:+.4f}, 결정계수 {d['r2']:.3f} (연도 {d['years']}개)")
    print("그해 변동성(뽑은 값) | 연도 수 | 실제 끌림(로그, 평균) | 예측(평균) | 실현 변동성(평균)")
    for v in VOLS:
        sel = [row for row in rows if yvol[row[0]] == v]
        if sel:
            print(f"{v:.0%} | {len(sel)} | {statistics.mean(q for _, q, _, _ in sel):+.1%} | "
                  f"{statistics.mean(p for _, _, p, _ in sel):+.1%} | {statistics.mean(s for *_, s in sel):.1%}")
    worst = min(rows, key=lambda row: row[1])
    print(f"끌림이 가장 큰 해: {worst[0]}년째, 실제 {worst[1]:+.1%}, 예측 {worst[2]:+.1%}, 실현 변동성 {worst[3]:.1%}")


if __name__ == "__main__":
    main()
