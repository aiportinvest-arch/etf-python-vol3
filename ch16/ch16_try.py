"""16장 직접 해 볼 것: 인출 설계, 함께 정하기, 명세서, 3D 격자, 언어별 화면의 계산을 다시 세운다.

표준 라이브러리만 쓴다. 가상 자료와 부트스트랩은 15장 ch15_try.py 의 함수를 그대로 불러 쓴다.
  1) 명세서·인출 표의 숫자 맞물림 (사이트 표시값만 사용)
  2) 인출 30년 시뮬레이션: 바닥날 확률, 남은 돈 10/50% (가상 자료)
  3) 두 사람 공통 범위: 위 끝과 아래 끝 모두 낮은 쪽
  4) 3D 격자 보간: 5·10·20·30·40년 칸 사이를 직선으로 잇기
  5) 한국어와 영어 화면의 숫자 비교
인자: python ch16_try.py [인출 시작 햇수] [평가 햇수] [경로 수]  (기본 10 30 1000)
"""
import math
import os
import random
import sys

sys.stdout.reconfigure(encoding="utf-8")
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "ch15")]
import ch15_try as c  # noqa: E402  (15장의 가상 자료·부트스트랩·won·pct)

START = int(sys.argv[1]) if len(sys.argv) > 1 else 10
HORIZON = int(sys.argv[2]) if len(sys.argv) > 2 else 30
NP = int(sys.argv[3]) if len(sys.argv) > 3 else 1000
CONTRIB = 0.01

# ---- 사이트 표시값 [2026-12-18 캡처] ---------------------------------------
SITE_DRAW_M2 = {0.03: (0.0, 67100, 94880), 0.04: (0.0, 54050, 79360), 0.05: (0.0, 41010, 63750)}  # 바닥날 %, 하위10, 가운데50 (만 원)
SITE_DRAW_4 = {"M1": (0.0, 38200, 53840), "M2": (0.0, 54050, 79360), "M3": (0.0, 69700, 112880),
               "M4": (0.0, 81630, 157900), "M5": (0.1, 90390, 248270)}
SITE_3D = {  # 기간: (10%, 50%, 90%) 만 원, 1억 기준, 적립 1%, 인출 없음
    "M1": {5: (18360, 20250, 22010), 10: (29660, 33720, 37750), 20: (63340, 75190, 88580), 30: (119970, 147850, 180840), 40: (214980, 275430, 348910)},
    "M2": {5: (18910, 21180, 23570), 10: (31680, 36790, 42470), 20: (72740, 89490, 109490), 30: (149380, 192740, 247290), 40: (292860, 395060, 533470)},
    "M3": {5: (19160, 22120, 25600), 10: (32930, 39970, 48700), 20: (80440, 105840, 139990), 30: (177370, 248490, 352880), 40: (375350, 560770, 849730)},
    "M4": {5: (18930, 23130, 28400), 10: (33340, 43400, 57630), 20: (85840, 124840, 186210), 30: (199790, 319690, 529610), 40: (453250, 798270, 1456150)},
    "M5": {5: (18130, 24690, 33740), 10: (32750, 48980, 75430), 20: (89220, 158900, 296220), 30: (219930, 462950, 1013620), 40: (547520, 1322660, 3346180)}}
SITE_CAGR50 = {"M1": 6.2, "M2": 7.0, "M3": 7.8, "M4": 8.8, "M5": 10.0}
SITE_WORST12 = {"M1": -7.8, "M2": -10.0, "M3": -12.4, "M4": -17.1, "M5": -32.0}
SITE_STMT = (10000, 8998, -1002)            # 명세서: 시작, 끝, 손실 (만 원)
SITE_EN = {"M2": (298800, 361900, 436000), "6040": 404900}   # 영어 화면, 달러, 처음 $100,000
SITE_EN_CRISIS = {"Dot-com 2000–02": 660, "2008 crisis": -10561, "COVID 2020": -2087, "Rates 2022": -14171}
VALLEY_TOP = {-10: 1, -20: 2, -35: 3, -50: 4}   # 15장 reason() 의 결과: 골짜기 → 범위 위 끝


def site_checks():
    print("[1] 명세서·인출 표의 숫자 맞물림 (사이트 표시값만 사용)")
    s, e, l = SITE_STMT
    print(f"  명세서: 1억 × (1 {SITE_WORST12['M2']:+.1f}%) = {s * (1 + SITE_WORST12['M2'] / 100):,.0f}만")
    print(f"          화면 끝 {e:,}만, 손실 {l:,}만 → 손실률 {l / s * 100:.2f}%")
    print("  모델별 같은 명세서(최악 12개월 × 1억):")
    print("   " + ", ".join(f"{m} {10000 * (1 + v / 100):,.0f}만" for m, v in SITE_WORST12.items()))
    print("  인출 표 손계산: 10년 가운데 잔고를 연 r(공개 모델 표 50%)로 20년 굴리며")
    print("  해마다 같은 금액을 꺼낸다면 (가운데 경로가 늘 같은 속도로 컸다는 가정)")
    print("   모델·비율  10년 잔고     해마다      30년 손계산    사이트 가운데  배")
    for m in ("M1", "M2", "M3", "M4", "M5"):
        b10 = SITE_3D[m][10][1] / 10000
        r = SITE_CAGR50[m] / 100
        for rate in ((0.03, 0.04, 0.05) if m == "M2" else (0.04,)):
            a = b10 * rate
            b30 = b10 * (1 + r) ** 20 - a * ((1 + r) ** 20 - 1) / r
            site = (SITE_DRAW_M2 if m == "M2" else SITE_DRAW_4)[rate if m == "M2" else m][2]
            print(f"   {m} {rate*100:.0f}%  {c.won(b10*10000):>11} {c.won(a*10000):>9}"
                  f" {c.won(b30*10000):>12} {c.won(site):>13}  {b30*10000/site:.2f}")


# ---- 2. 인출 시뮬레이션 ----------------------------------------------------
def draw_path(X, idx, w0, rate, start=START, horizon=HORIZON, contrib=CONTRIB, infl=0.0):
    """월말 수익 반영 → 12달마다 목표로 되돌림 → 적립(start 전) 또는 인출(start 뒤).
    인출액 = 꺼내기 시작할 때 잔고 × rate, 달마다 1/12. infl>0 이면 해마다 그만큼 올린다."""
    h = list(w0)
    a = 0.0
    for m in range(horizon * 12):
        row = X[idx[m]]
        for j in range(4):
            h[j] *= 1 + row[j] - c.FEE[j] / 12
        if m % 12 == 11:
            tot = sum(h)
            to = sum(abs(h[j] / tot - w0[j]) for j in range(4))
            tot *= 1 - c.COST * to
            h = [tot * w0[j] for j in range(4)]
        if m < start * 12:
            for j in range(4):
                h[j] += contrib * w0[j]
            continue
        if m == start * 12:
            a = sum(h) * rate / 12
        elif infl and (m - start * 12) % 12 == 0:
            a *= 1 + infl
        tot = sum(h)
        if tot <= a:
            return 0.0, True
        h = [v * (1 - a / tot) for v in h]
    return sum(h), False


def draw_table(X, keys, rates, start=START, horizon=HORIZON, n=NP, seed=c.SEED + 7, infl=0.0):
    rng = random.Random(seed)
    idx = c.boot_index(n, horizon * 12, 12, rng)
    out = {}
    for k in keys:
        for r in rates:
            res = [draw_path(X, p, c.MODELS[k][1], r, start, horizon, infl=infl) for p in idx]
            fin = [v for v, _ in res]
            ruin = sum(b for _, b in res) / n * 100
            out[(k, r)] = (ruin, c.pct(fin, 10) * 10000, c.pct(fin, 50) * 10000)
    return out


# ---- 3. 두 사람 공통 범위 --------------------------------------------------
def rng_of(valley):
    top = VALLEY_TOP[valley]
    return (max(1, top - 1), top)


def common(r1, r2):
    """사이트 문장 그대로: 위 끝과 아래 끝 모두 두 분 중 낮은 쪽."""
    return (min(r1[0], r2[0]), min(r1[1], r2[1]))


def overlap(r1, r2):
    """비교용 다른 규칙: 두 범위가 겹치는 칸만(겹치지 않으면 없음)."""
    lo, hi = max(r1[0], r2[0]), min(r1[1], r2[1])
    return (lo, hi) if lo <= hi else None


# ---- 4. 3D 격자 보간 -------------------------------------------------------
KNOTS = [0, 5, 10, 20, 30, 40]


def grid_mult(m, q):
    """처음 금액 대비 배수. 0년은 1배."""
    return [1.0] + [SITE_3D[m][y][q] / 10000 for y in KNOTS[1:]]


def interp(m, q, year, log=False):
    g = grid_mult(m, q)
    for i in range(len(KNOTS) - 1):
        a, b = KNOTS[i], KNOTS[i + 1]
        if a <= year <= b:
            u = (year - a) / (b - a)
            if log:
                return math.exp(math.log(g[i]) * (1 - u) + math.log(g[i + 1]) * u)
            return g[i] * (1 - u) + g[i + 1] * u
    raise ValueError(year)


def main():
    site_checks()
    X = c.make_history()

    print()
    print(f"[2] 인출 시뮬레이션 (가상 자료, 경로 {NP}개)")
    print(f"    적립 1%로 {START}년 → 그 뒤 해마다 같은 금액을 꺼냄 → {HORIZON}년 뒤")
    t = draw_table(X, ["M2"], (0.03, 0.04, 0.05))
    print("  모델 2      바닥날 확률   남은 돈 하위 10%    가운데 50%")
    for r in (0.03, 0.04, 0.05):
        ru, p10, p50 = t[("M2", r)]
        s = SITE_DRAW_M2[r]
        print(f"   연 {r*100:.0f}%      {ru:6.1f}%   {c.won(p10):>14}   {c.won(p50):>12}")
        print(f"   └ 사이트   {s[0]:6.1f}%   {c.won(s[1]):>14}   {c.won(s[2]):>12}")
    t4 = draw_table(X, c.KEYS5, (0.04,))
    print("  연 4%       바닥날 확률   남은 돈 하위 10%    가운데 50%")
    for k in c.KEYS5:
        ru, p10, p50 = t4[(k, 0.04)]
        s = SITE_DRAW_4[k]
        print(f"   {k}         {ru:6.1f}%   {c.won(p10):>14}   {c.won(p50):>12}")
        print(f"   └ 사이트   {s[0]:6.1f}%   {c.won(s[1]):>14}   {c.won(s[2]):>12}")

    print()
    print("[3] 두 사람 공통 범위 (골짜기 문항 4×4)")
    vs = [-10, -20, -35, -50]
    print("  (왼쪽: 화면 규칙 '위·아래 끝 모두 낮은 쪽' | 오른쪽: 겹치는 칸만 쓰는 규칙)")
    print("  본인\\함께       " + " ".join(f"{v:>4}%" for v in vs) + "  | " + " ".join(f"{v:>4}%" for v in vs))
    for v1 in vs:
        cells = []
        alt = []
        for v2 in vs:
            lo, hi = common(rng_of(v1), rng_of(v2))
            cells.append(f"{lo}~{hi}" if lo != hi else f"  {lo}  ")
            o = overlap(rng_of(v1), rng_of(v2))
            alt.append("없음" if o is None else (f"{o[0]}~{o[1]}" if o[0] != o[1] else f"{o[0]}"))
        print(f"  {v1:>4}% ({rng_of(v1)[0]}~{rng_of(v1)[1]})    " + " ".join(f"{s.strip():>5}" for s in cells)
              + "  | " + " ".join(f"{a:>5}" for a in alt))
    print("  캡처 화면: 본인 2~3 칸이 칠해지고, 함께 답한 분은 아직 비어 있음(세 문항 남음)")

    print()
    print("[4] 3D 격자 보간 (사이트 3D 표의 배수, 1억 = 1배)")
    print("  모델 2 가운데(50%) 칸:")
    print("   " + ", ".join(f"{y}년 {v:.3f}" for y, v in zip(KNOTS, grid_mult("M2", 1))))
    print("  기간    직선 보간(화면 방식)   로그 직선 보간    차이")
    for y in (3, 7, 15, 25, 35):
        a = interp("M2", 1, y)
        b = interp("M2", 1, y, log=True)
        print(f"   {y:>2}년   {a:7.3f}배 {c.won(a*10000):>10}   {b:7.3f}배 {c.won(b*10000):>10}   {(a/b-1)*100:+5.1f}%")
    print("  칸 사이 연 성장률(가운데, 적립 포함 금액 기준, %):")
    print("        5→10년  10→20년  20→30년  30→40년")
    for m in c.KEYS5:
        g = grid_mult(m, 1)
        rates = [((g[i + 1] / g[i]) ** (1 / (KNOTS[i + 1] - KNOTS[i])) - 1) * 100 for i in range(1, len(KNOTS) - 1)]
        print(f"   {m}  " + "  ".join(f"{r:7.1f}" for r in rates))
    print("  40년 칸의 90% ÷ 10%:")
    print("   " + ", ".join(f"{m} {SITE_3D[m][40][2]/SITE_3D[m][40][0]:.2f}배" for m in c.KEYS5))

    print()
    print("[5] 한국어와 영어 화면 (모델 2, 10년, 적립 1%)")
    ko = [v / 10000 for v in SITE_3D["M2"][10]]
    en = [v / 100000 for v in SITE_EN["M2"]]
    for lab, a, b in zip(("10%", "50%", "90%"), ko, en):
        print(f"   {lab}: 한국어 {a:.3f}배   영어 {b:.3f}배   차이 {(b/a-1)*100:+.1f}%")
    print(f"   60/40 가운데: 한국어 {41790/10000:.3f}배   영어 {SITE_EN['6040']/100000:.3f}배")
    print("   영어 화면 위기 손익($100,000 기준):")
    print("   " + ", ".join(f"{k} {v:+,}" for k, v in SITE_EN_CRISIS.items()))
    print("   → 영어 화면은 표본(1990-07~)과 자산(미국 주식·선진국 주식·미국채·T-bill)이")
    print("     달라, 한국어 화면을 환율로 바꾼 값이 아니다")


if __name__ == "__main__":
    main()
