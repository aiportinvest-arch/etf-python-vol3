"""8장 직접 해 볼 것: 금리 하나로 만든 액면채의 한 달 수익(par)과 세 가지 금리 경로.

표준 라이브러리만 쓴다. 1~5절은 난수를 쓰지 않고 손으로 정한 금리 경로를 넣는다.
세 만기가 같은 금리를 쓰므로(평평한 곡선) 만기의 효과만 남는다.
6절은 원래 cycles_us 의 사건 규칙을, 7절은 stock_bond 의 세 측정을 가상 자료(씨앗 8)로 따라 한다.
인자: python ch08_try.py [인하 시나리오 끝 금리들(쉼표)]  (기본 3.5,4.5,5.0)
"""
import calendar
import datetime as dt
import math
import random
import sys

FEE = 0.001
ENDS = [float(x) for x in sys.argv[1].split(",")] if len(sys.argv) > 1 else [3.5, 4.5, 5.0]


# ---- 1. 원래 par: 지난달 금리를 쿠폰으로 받는 새 채권을 사서 한 달 뒤 판다 ----
def par(y, M, fee=FEE):
    """y: 월말 금리 목록(소수). 돌려주는 목록의 t 번째 값은 t-1 월말에 사서 t 월말에 판 수익(첫 값 None)."""
    out = [None]
    n = 2 * (M - 1 / 12)  # 한 달 지나 남은 반기 수
    for t in range(1, len(y)):
        c, yt = y[t - 1], y[t]
        p = c / yt * (1 - (1 + yt / 2) ** (-n)) + (1 + yt / 2) ** (-n)
        out.append(p - 1 + c / 12 - fee / 12)
    return out


def cash(y):
    """현금: 지난달 금리로 정해진 이번 달 이자(원래 코드의 shift(1))."""
    return [None] + [(1 + y[t - 1]) ** (1 / 12) - 1 for t in range(1, len(y))]


def mod_duration(y, M):
    """액면채(쿠폰=금리)의 수정 듀레이션(년)."""
    return (1 - (1 + y / 2) ** (-2 * M)) / y


def cum(rs):
    v = 1.0
    for r in rs:
        v *= 1 + r
    return v - 1


def path_stats(rs, horizon=80):
    """누적 경로의 최대 낙폭과 처음 값(1)을 회복한 달."""
    v, peak, mdd, below, back = 1.0, 1.0, 0.0, False, None
    for t, r in enumerate(rs[:horizon], start=1):
        v *= 1 + r
        peak = max(peak, v)
        mdd = min(mdd, v / peak - 1)
        if v < 1:
            below = True
        elif below and back is None:
            back = t
    return mdd, below, back


# ---- 6. 원래 cycles_us 의 규칙: 12개월 최고보다 0.5%p 낮아진 첫 달, 앞 사건과 730일 초과 ----
def month_end(year, month):
    return dt.date(year, month, calendar.monthrange(year, month)[1])


def add_months(year, month, k):
    m = year * 12 + (month - 1) + k
    return m // 12, m % 12 + 1


def cycles(ff, dates, gap_days=730, step=0.5):
    ev = {"cut": [], "hike": []}
    for t in range(12, len(ff)):
        win = ff[t - 12:t]
        d = dates[t]
        if ff[t] <= max(win) - step and all((d - x).days > gap_days for x in ev["cut"]):
            ev["cut"].append(d)
        if ff[t] >= min(win) + step and all((d - x).days > gap_days for x in ev["hike"]):
            ev["hike"].append(d)
    return ev


# ---- 7. 원래 stock_bond 의 세 측정을 가상 자료로 --------------------------------
def corr(a, b):
    ma, mb = sum(a) / len(a), sum(b) / len(b)
    sab = sum((x - ma) * (y - mb) for x, y in zip(a, b))
    sa = math.sqrt(sum((x - ma) ** 2 for x in a))
    sb = math.sqrt(sum((y - mb) ** 2 for y in b))
    return sab / (sa * sb)


def make_stock_bond(seed=8, years=60, hi_years=range(15, 35)):
    """물가가 높은 시기(hi_years)에는 금리 상승이 주식을 끌어내린다. 낮은 시기에는 반대(도피 수요)."""
    rng = random.Random(seed)
    y, eq, hi_flag = [0.04], [], []
    for t in range(years * 12):
        hi = (t // 12) in hi_years
        z1, z2 = rng.gauss(0, 1), rng.gauss(0, 1)
        rho = -0.5 if hi else 0.35          # 주식 충격과 금리 변화의 상관
        sd_y = 0.0035 if hi else 0.0018
        dy = sd_y * z1
        zs = rho * z1 + math.sqrt(1 - rho ** 2) * z2
        y.append(min(max(y[-1] + dy + (0.0004 if hi else -0.0001), 0.005), 0.15))
        eq.append(0.0075 + 0.042 * zs)
        hi_flag.append(hi)
    bd = par(y, 10)[1:]
    return eq, bd, hi_flag, y


def stock_bond(eq, bd, hi_flag):
    n = len(eq)
    roll = [corr(eq[t - 36:t], bd[t - 36:t]) for t in range(36, n + 1)]
    cut = sorted(eq)[int(0.1 * n)]
    worst = [i for i in range(n) if eq[i] <= cut]
    yrs = n // 12
    both, both_hi, both_lo, n_hi = [], 0, 0, 0
    for k in range(yrs):
        e = cum(eq[k * 12:(k + 1) * 12])
        b = cum(bd[k * 12:(k + 1) * 12])
        flag = e < 0 and b < 0
        both.append(flag)
        if hi_flag[k * 12]:
            n_hi += 1
            both_hi += flag
        else:
            both_lo += flag
    return {"corr_full": corr(eq, bd), "roll": roll, "share_pos": sum(r > 0 for r in roll) / len(roll),
            "bd_in_worst": sum(bd[i] for i in worst) / len(worst), "eq_in_worst": sum(eq[i] for i in worst) / len(worst),
            "years": yrs, "both_years": [k for k in range(yrs) if both[k]], "n_hi": n_hi,
            "share_hi": both_hi / n_hi, "share_lo": both_lo / (yrs - n_hi)}


def linear(a, b, n):
    return [a + (b - a) * i / n for i in range(n + 1)]


def main():
    sys.stdout.reconfigure(encoding="utf-8")  # 출력 파일을 UTF-8로
    print(f"설정: 보수 연 {FEE:.1%}, 평평한 곡선(세 만기 같은 금리), 인하 시나리오 끝 금리 {ENDS}")
    print()

    print("[표 1] 한 달에 금리가 1%p 움직일 때 | 만기 | 2%→3% | 3%→2% | 오를 때 손실 대비 내릴 때 이익")
    for M in (3, 10, 30):
        up = par([0.02, 0.03], M)[1]
        dn = par([0.03, 0.02], M)[1]
        print(f"  {M}년 | {up:+.1%} | {dn:+.1%} | {abs(dn / up):.2f}배")
    print()

    print("[표 2] 듀레이션 근사와 공식(30년, 시작 금리 3%, 보수 0) | 금리 변화 | 공식 | 근사(-D×Δy+c/12) | 근사 오차")
    D = mod_duration(0.03, 30)
    print(f"  수정 듀레이션 D = {D:.2f}년(3%), 3년물 {mod_duration(0.03, 3):.2f}년, 10년물 {mod_duration(0.03, 10):.2f}년")
    for dy in (-0.02, -0.01, -0.0025, 0.0025, 0.01, 0.02):
        exact = par([0.03, 0.03 + dy], 30, fee=0)[1]
        approx = -D * dy + 0.03 / 12
        print(f"  {dy * 100:+.2f}%p | {exact:+.2%} | {approx:+.2%} | {(exact - approx) * 100:+.2f}%p")
    print()

    # 2020~2023 을 흉내 낸 경로: 12달 0.7% → 24달 동안 4.5%까지 → 그 뒤 4.5%
    y = [0.007] * 12 + linear(0.007, 0.045, 24)[1:] + [0.045] * 60
    print(f"[표 3] 0.7%에서 2년 동안 4.5%로 오르는 경로(달 수 {len(y) - 1}) | 만기 | 4년 뒤 누적 | 그동안 최대 낙폭 | 처음 값 회복(80개월 안)")
    for M in (3, 10, 30, "현금"):
        rs = (cash(y) if M == "현금" else par(y, M))[1:]
        mdd, below, back = path_stats(rs)
        rec = "내려간 적 없음" if not below else (f"{back}개월째" if back else "못 함")
        lab = M if M == "현금" else f"{M}년"
        print(f"  {lab} | {cum(rs[:48]):+.1%} | {mdd:.1%} | {rec}")
    print()

    print("[표 4] 첫 인하 뒤 12개월(시작 4.5%, 직선 경로) | 끝 금리 | 3년 | 10년 | 30년 | 10년-3년 | 현금")
    for end in ENDS:
        yy = linear(0.045, end / 100, 12)
        r3, r10, r30 = (cum(par(yy, M)[1:]) for M in (3, 10, 30))
        cs = cum(cash(yy)[1:])
        print(f"  4.5% → {end:.1f}% | {r3:+.1%} | {r10:+.1%} | {r30:+.1%} | {(r10 - r3) * 100:+.1f}%p | {cs:+.1%}")
    print()

    print("[표 5] 사건 규칙(원래 cycles_us) 손 경로 | 사건 | 날짜")
    ff, dates = [], []
    yr, mo = 2017, 1
    plan = [1.0] * 12 + linear(1.0, 2.5, 12)[1:] + [2.5] * 6 + linear(2.5, 1.5, 6)[1:] + [1.5] * 12 \
        + linear(1.5, 0.25, 3)[1:] + [0.25] * 18 + linear(0.25, 5.25, 16)[1:] + [5.25] * 14 + linear(5.25, 4.25, 8)[1:] + [4.25] * 8
    for k, v in enumerate(plan):
        yy_, mm_ = add_months(yr, mo, k)
        dates.append(month_end(yy_, mm_))
        ff.append(v)
    ev = cycles(ff, dates)
    print(f"  손 경로 {dates[0]:%Y-%m}..{dates[-1]:%Y-%m}, {len(ff)}달")
    print("  인하: " + ", ".join(f"{d:%Y-%m}" for d in ev["cut"]))
    print("  인상: " + ", ".join(f"{d:%Y-%m}" for d in ev["hike"]))
    a, b, c_ = month_end(2019, 1), month_end(2021, 1), month_end(2023, 1)
    print(f"  24개월 간격의 일수: {a}→{b} = {(b - a).days}일, {b}→{c_} = {(c_ - b).days}일 (규칙은 730일 '초과')")
    print()

    eq, bd, hi_flag, yv = make_stock_bond()
    s = stock_bond(eq, bd, hi_flag)
    print("[표 6] 주식과 10년 채권(가상, 씨앗 8, 60년 중 15~34년째가 고물가) | 값")
    print(f"  전체 월 상관 | {s['corr_full']:+.2f}")
    print(f"  36개월 이동 상관이 양수인 기간 | {s['share_pos']:.1%}")
    hi_roll = [r for t, r in enumerate(s['roll']) if hi_flag[t + 35]]
    lo_roll = [r for t, r in enumerate(s['roll']) if not hi_flag[t + 35]]
    print(f"  그 가운데 고물가 시기 / 저물가 시기 | {sum(r > 0 for r in hi_roll) / len(hi_roll):.1%} / {sum(r > 0 for r in lo_roll) / len(lo_roll):.1%}")
    print(f"  주식이 가장 나빴던 10%의 달: 주식 평균 | {s['eq_in_worst']:+.2%}, 채권 평균 {s['bd_in_worst']:+.2%}")
    print(f"  둘 다 마이너스인 해 | {len(s['both_years'])}/{s['years']}년 ({', '.join(str(k) for k in s['both_years'])}년째)")
    print(f"  고물가 해 {s['n_hi']}개 중 비율 / 나머지 {s['years'] - s['n_hi']}개 중 비율 | {s['share_hi']:.1%} / {s['share_lo']:.1%}")


if __name__ == "__main__":
    main()
