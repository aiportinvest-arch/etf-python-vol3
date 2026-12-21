"""8장 그림: ch08_try.py 의 함수로 같은 가상 자료를 그린다."""
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib import font_manager as fm  # noqa: E402
import numpy as np  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ch08_try as c  # noqa: E402
import ch08_sens as cs  # noqa: E402

FONT = "fonts/NotoSansKR-{}.ttf"
for wgt in (400, 700):
    fm.fontManager.addfont(FONT.format(wgt))
plt.rcParams.update({"font.family": "Noto Sans KR", "font.size": 11, "axes.titlesize": 13.5,
                     "axes.titleweight": "bold", "axes.unicode_minus": False, "savefig.dpi": 300})
BLUE, GRAY, RED, GREEN, OCHRE = "#1f4e9c", "#6b7280", "#c0392b", "#2e8b57", "#b8860b"
OUT = os.path.join(HERE, "..", "figs")
COL = {3: GREEN, 10: BLUE, 30: RED}


def save(fig, name):
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, name), dpi=300)
    plt.close(fig)


# 그림 8-2: 한 달 금리 변화와 수익(공식 실선, 듀레이션 근사 점선)
fig, ax = plt.subplots(figsize=(6.4, 4.0))
dys = np.linspace(-0.025, 0.025, 51)
for M in (3, 10, 30):
    ex = [c.par([0.03, 0.03 + d], M, fee=0)[1] * 100 for d in dys]
    D = c.mod_duration(0.03, M)
    ap = [(-D * d + 0.03 / 12) * 100 for d in dys]
    ax.plot(dys * 100, ex, color=COL[M], lw=1.8, label=f"{M}년 공식")
    ax.plot(dys * 100, ap, color=COL[M], lw=1.0, ls="--", label=f"{M}년 듀레이션 근사")
ax.axhline(0, color="black", lw=0.6)
ax.axvline(0, color="black", lw=0.6)
ax.set_title("금리가 한 달에 움직일 때 액면채의 수익")
ax.set_xlabel("한 달 금리 변화 (%p, 시작 3%)")
ax.set_ylabel("한 달 수익 (%)")
ax.legend(frameon=False, fontsize=8.5, ncol=2)
save(fig, "ch08_2.png")

# 그림 8-3: 0.7%→4.5% 경로의 누적
y = [0.007] * 12 + c.linear(0.007, 0.045, 24)[1:] + [0.045] * 60
fig, ax = plt.subplots(figsize=(6.4, 4.0))
for M in (3, 10, 30):
    v = np.cumprod([1] + [1 + r for r in c.par(y, M)[1:]])
    ax.plot(np.arange(len(v)), v, color=COL[M], lw=1.6, label=f"{M}년")
v = np.cumprod([1] + [1 + r for r in c.cash(y)[1:]])
ax.plot(np.arange(len(v)), v, color=GRAY, lw=1.6, label="현금")
ax.axhline(1, color="black", lw=0.6)
ax2 = ax.twinx()
ax2.plot(np.arange(len(y)), np.array(y) * 100, color=OCHRE, lw=1.0, ls=":", label="금리")
ax2.set_ylabel("금리 (%, 점선)", color=OCHRE)
ax.set_title("금리가 0.7%에서 4.5%로 오른 뒤의 누적 경로")
ax.set_xlabel("경과 개월")
ax.set_ylabel("처음을 1로 놓은 값")
ax.legend(frameon=False, fontsize=9.5, loc="lower left")
save(fig, "ch08_3.png")

# 그림 8-5: 첫 인하 뒤 12개월, 10년-3년과 곡선 모양
fig, ax = plt.subplots(figsize=(6.4, 3.9))
shifts = np.linspace(-0.015, 0.01, 51)
for (y3, y10), col in (((0.050, 0.043), RED), ((0.045, 0.045), BLUE), ((0.040, 0.050), GREEN)):
    d = [(cs.r12(y10, s, 10) - cs.r12(y3, s, 3)) * 100 for s in shifts]
    ax.plot(shifts * 100, d, color=col, lw=1.6, label=f"3년 {y3:.1%}, 10년 {y10:.1%}")
ax.axhline(0, color="black", lw=0.6)
ax.axvline(0, color="black", lw=0.6)
ax.set_title("12개월 동안 금리가 움직인 폭과 10년물의 초과 수익")
ax.set_xlabel("12개월 동안의 평행 이동 (%p)")
ax.set_ylabel("10년 − 3년, 12개월 수익 (%p)")
ax.legend(frameon=False, fontsize=9.5)
save(fig, "ch08_5.png")

# 그림 8-1: 주식과 채권의 36개월 이동 상관(가상)
eq, bd, hi, _ = c.make_stock_bond()
s = c.stock_bond(eq, bd, hi)
fig, ax = plt.subplots(figsize=(6.4, 3.8))
x = (np.arange(len(s["roll"])) + 36) / 12
ax.plot(x, s["roll"], color=BLUE, lw=1.3)
ax.axvspan(15, 35, color=OCHRE, alpha=0.15, label="고물가 시기")
ax.axhline(0, color="black", lw=0.6)
ax.set_title("주식과 10년 채권의 36개월 이동 상관")
ax.set_xlabel("경과 연수")
ax.set_ylabel("상관계수")
ax.legend(frameon=False, fontsize=9.5, loc="lower left")
save(fig, "ch08_1.png")

# 그림 8-4: 사건 규칙이 잡은 날짜
import datetime as dt  # noqa: E402
plan_dates, plan = [], [1.0] * 12 + c.linear(1.0, 2.5, 12)[1:] + [2.5] * 6 + c.linear(2.5, 1.5, 6)[1:] + [1.5] * 12 \
    + c.linear(1.5, 0.25, 3)[1:] + [0.25] * 18 + c.linear(0.25, 5.25, 16)[1:] + [5.25] * 14 + c.linear(5.25, 4.25, 8)[1:] + [4.25] * 8
for k in range(len(plan)):
    yy, mm = c.add_months(2017, 1, k)
    plan_dates.append(c.month_end(yy, mm))
ev = c.cycles(plan, plan_dates)
fig, ax = plt.subplots(figsize=(6.4, 3.8))
xs = [d.year + (d.month - 0.5) / 12 for d in plan_dates]
ax.step(xs, plan, where="mid", color=GRAY, lw=1.5)
for kind, col, mk in (("cut", BLUE, "v"), ("hike", RED, "^")):
    for d in ev[kind]:
        i = plan_dates.index(d)
        ax.plot(xs[i], plan[i], marker=mk, color=col, ms=10, ls="none")
ax.plot([], [], marker="v", color=BLUE, ls="none", label="인하 사건")
ax.plot([], [], marker="^", color=RED, ls="none", label="인상 사건")
ax.set_title("사건 규칙이 잡은 첫 인하·첫 인상(손으로 만든 경로)")
ax.set_xlabel("연도")
ax.set_ylabel("기준금리 (%)")
ax.legend(frameon=False, fontsize=9.5, loc="upper left")
save(fig, "ch08_4.png")
print("ok")
