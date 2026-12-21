"""6장 그림: ch06_try.py 의 가상 자료와 함수로 그림 5개를 그린다."""
import math
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
import numpy as np
from matplotlib.ticker import FuncFormatter, NullFormatter
PLAIN = FuncFormatter(lambda v, _: f"{v:g}")

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ch06_try as m

FONT = "fonts/"
for w in ("400", "700"):
    font_manager.fontManager.addfont(FONT + f"NotoSansKR-{w}.ttf")
plt.rcParams.update({"font.family": "Noto Sans KR", "font.size": 11, "axes.titlesize": 13.5,
                     "axes.titleweight": "bold", "axes.unicode_minus": False, "savefig.dpi": 300})
BLUE, GRAY, RED, GREEN, OCHRE = "#1f4e9c", "#6b7280", "#c0392b", "#2e8b57", "#b8860b"
OUT = os.path.join(HERE, "..", "figs")


def save(fig, n):
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, f"ch06_{n}.png"))
    plt.close(fig)


eq, bd, fx = m.make_data()
carry = m.carry_path()
s = m.build(eq, bd, fx, carry)
yrs = np.array([1998 + t / 12 for t in range(m.N)])

# 그림 6-1: 누적 가치, 주식과 채권
fig, axes = plt.subplots(1, 2, figsize=(6.4, 3.6), sharey=False)
for ax, a, nm in zip(axes, ("eq", "bd"), ("미국 주식", "미국 10년 국채")):
    for v, col, lab in (("uh", OCHRE, "환노출"), ("h", BLUE, "환헤지")):
        ax.plot(yrs, np.cumprod([1 + x for x in s[f"{a}_{v}"]]), color=col, lw=1.4, label=lab)
    ax.set_yscale("log"); ax.yaxis.set_major_formatter(PLAIN); ax.yaxis.set_minor_formatter(NullFormatter())
    ax.set_title(nm, fontsize=12)
    ax.set_xlabel("연도(가상)")
    ax.legend(frameon=False, fontsize=9)
axes[0].set_ylabel("원화 누적 가치(시작=1, 로그)")
axes[1].set_yticks([1, 1.5, 2, 2.5, 3])
fig.suptitle("원화 투자자의 환노출과 환헤지", fontweight="bold", fontsize=13.5)
save(fig, 1)

# 그림 6-2: 주식 수익과 환율 변화
fig, ax = plt.subplots(figsize=(6.4, 3.8))
eqa, fxa = np.array(eq) * 100, np.array(fx) * 100
crash = eqa <= -5
ax.scatter(eqa[~crash], fxa[~crash], s=9, color=GRAY, alpha=0.6, label="보통 달")
ax.scatter(eqa[crash], fxa[crash], s=16, color=RED, label="주식 -5% 넘게 빠진 달")
k, b = np.polyfit(eqa, fxa, 1)
xx = np.linspace(eqa.min(), eqa.max(), 10)
ax.plot(xx, k * xx + b, color=BLUE, lw=1.4, label=f"기울기 {k:.2f}")
ax.axhline(0, color="black", lw=0.6); ax.axvline(0, color="black", lw=0.6)
ax.set_xlabel("주식 월 수익, 달러(%)")
ax.set_ylabel("원/달러 변화(%, +는 원화 약세)")
ax.set_title("주식이 빠지는 달에 원화가 약해진다")
ax.legend(frameon=False, fontsize=9)
save(fig, 2)

# 그림 6-3: 금리차(헤지의 보너스와 비용)
fig, ax = plt.subplots(figsize=(6.4, 3.2))
c = np.array(carry) * 100
ax.fill_between(yrs, c, 0, where=c >= 0, color=GREEN, alpha=0.5, step="post", label="보너스(헤지가 받음)")
ax.fill_between(yrs, c, 0, where=c < 0, color=RED, alpha=0.5, step="post", label="비용(헤지가 냄)")
ax.step(yrs, c, where="post", color="black", lw=1)
ax.axhline(0, color="black", lw=0.6)
ax.set_xlabel("연도(가상 구간)")
ax.set_ylabel("한국 - 미국 단기금리(%p)")
ax.set_title("환헤지의 값은 금리차가 정한다")
ax.legend(frameon=False, fontsize=9)
save(fig, 3)

# 그림 6-4: 60개월 창의 헤지 - 노출
fig, ax = plt.subplots(figsize=(6.4, 3.4))
for a, col, nm in (("eq", BLUE, "주식"), ("bd", OCHRE, "채권")):
    d = np.array(m.roll_diff(s[f"{a}_h"], s[f"{a}_uh"])) * 100
    ax.plot(yrs[59:], d, color=col, lw=1.3, label=nm)
ax.axhline(0, color="black", lw=0.8)
ax.set_xlabel("창이 끝나는 해(가상)")
ax.set_ylabel("헤지 - 노출, 연(%p)")
ax.set_title("5년씩 보면 승자가 자주 바뀐다")
ax.legend(frameon=False, fontsize=9)
save(fig, 4)

# 그림 6-5: 헤지 비율별 변동성
hrs = np.linspace(0, 1, 11)
ev, bv = [], []
for hr in hrs:
    ss = m.build(eq, bd, fx, carry, hedge_ratio=hr)
    ev.append(m.stats(ss["eq_h"])["vol"] * 100)
    bv.append(m.stats(ss["bd_h"])["vol"] * 100)
fig, ax = plt.subplots(figsize=(6.4, 3.4))
ax.plot(hrs, ev, "o-", color=BLUE, label="주식")
ax.plot(hrs, bv, "s-", color=OCHRE, label="채권")
ax.set_xlabel("헤지 비율(0 = 전부 노출, 1 = 전부 헤지)")
ax.set_ylabel("연 변동성(%)")
ax.set_title("헤지 비율과 변동성: 주식과 채권은 방향이 반대")
ax.legend(frameon=False, fontsize=9)
save(fig, 5)
print("그림 5개 저장")
