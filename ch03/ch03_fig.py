"""3장 그림: ch03_try 의 함수를 불러 같은 가상 자료로 그린다."""
import math
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ch03_try as m

FONT = "fonts"
for w in (400, 700):
    font_manager.fontManager.addfont(f"{FONT}/NotoSansKR-{w}.ttf")
plt.rcParams.update({"font.family": "Noto Sans KR", "font.size": 11, "axes.titlesize": 13.5,
                     "axes.titleweight": "bold", "axes.unicode_minus": False})
BLUE, GRAY, RED, GREEN, OCHRE = "#1f4e9c", "#6b7280", "#c0392b", "#2e8b57", "#b8860b"
OUT = os.path.join(HERE, "..", "figs")


def save(fig, name):
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, name), dpi=300)
    plt.close(fig)


r, yvol = m.make_days()
P1, PL = np.array(m.one_x(r)), np.array(m.lever(r))
D = m.D

# 그림 3-1: 40년 누적 경로와 해마다의 변동성
fig, ax = plt.subplots(figsize=(6.4, 3.7))
x = np.arange(len(P1)) / D
for y, v in enumerate(yvol):
    if v >= 0.26:
        ax.axvspan(y, y + 1, color=RED if v == 0.40 else OCHRE, alpha=0.15, lw=0)
ax.plot(x, P1, color=BLUE, lw=1.3, label="지수 1배")
ax.plot(x, PL, color=RED, lw=1.3, label="매일 3배")
ax.set_yscale("log")
ax.set_title("40년 누적 가치, 로그 축 (가상 자료)")
ax.set_xlabel("년 (빨간 띠: 변동성 40%인 해, 황토 띠: 26%인 해)"); ax.set_ylabel("처음 1의 가치")
ax.legend(fontsize=8.5, loc="upper left")
save(fig, "ch03_1.png")

# 그림 3-2: 10년 보유, 지수 연수익 vs 3배 연수익
H = 10 * D
c1, cL = [], []
for s in range(0, len(P1) - 1 - H, 21):
    c1.append((P1[s + H] / P1[s]) ** 0.1 - 1)
    cL.append((PL[s + H] / PL[s]) ** 0.1 - 1)
c1, cL = np.array(c1) * 100, np.array(cL) * 100
fig, ax = plt.subplots(figsize=(6.4, 4.0))
ax.scatter(c1, cL, s=10, color=RED, alpha=0.6, label="10년 창 (360개)")
xx = np.linspace(c1.min() - 1, c1.max() + 1, 10)
ax.plot(xx, 3 * xx, color=GRAY, ls="--", lw=1.2, label="지수의 3배")
ax.plot(xx, xx, color=BLUE, lw=1.4, label="지수 1배")
ax.axhline(0, color="black", lw=0.5)
ax.set_title("10년 보유: 지수와 3배 상품의 연 수익률 (가상 자료)")
ax.set_xlabel("지수 1배 연 수익률 (%)"); ax.set_ylabel("3배 상품 연 수익률 (%)")
ax.legend(fontsize=8.5, loc="upper left")
save(fig, "ch03_2.png")

# 그림 3-3: 연도별 변동성과 끌림 (실제 vs 이론)
d, rows = m.drag(r)
vol = np.array([row[3] for row in rows]) * 100
real = np.array([row[1] for row in rows]) * 100
vv = np.linspace(5, 45, 100) / 100
theory = (-3 * 2 / 2 * vv ** 2 - 2 * (m.RF + m.SPREAD) - (m.FEE_L - 3 * m.FEE_1)) * 100
fig, ax = plt.subplots(figsize=(6.4, 3.7))
ax.plot(vv * 100, theory, color=GRAY, lw=1.4, ls="--", label="이론: −3σ² − 2(금리+가산) − 보수 차")
ax.scatter(vol, real, color=RED, s=22, zorder=3, label="해마다 실제 (40개)")
ax.set_title("그해 변동성과 '3배 − 지수의 3배' 격차 (가상 자료)")
ax.set_xlabel("그해 실현 변동성 (%)"); ax.set_ylabel("격차 (로그, %p)")
ax.legend(fontsize=8.5, loc="lower left")
save(fig, "ch03_3.png")

# 그림 3-4: 보유 기간별 '3배 ÷ 지수의 3배' (지수 연 2% 넘는 창)
fig, ax = plt.subplots(figsize=(6.4, 3.5))
data = []
for y in (1, 5, 10):
    Hh = y * D
    rr = []
    for s in range(0, len(P1) - 1 - Hh, 21):
        a = (P1[s + Hh] / P1[s]) ** (1 / y) - 1
        b = (PL[s + Hh] / PL[s]) ** (1 / y) - 1
        if a > 0.02:
            rr.append(b / (3 * a))
    data.append(rr)
bp = ax.boxplot(data, whis=(10, 90), showfliers=False, patch_artist=True, widths=0.5)
for b_, c in zip(bp["boxes"], (GRAY, OCHRE, RED)):
    b_.set_facecolor(c); b_.set_alpha(0.5)
for med in bp["medians"]:
    med.set_color("black")
ax.axhline(1.0, color=BLUE, ls="--", lw=1.2, label="지수의 3배와 같음(1.0)")
ax.set_xticks([1, 2, 3]); ax.set_xticklabels([f"1년 ({len(data[0])}창)", f"5년 ({len(data[1])}창)", f"10년 ({len(data[2])}창)"])
ax.set_title("3배 연수익 ÷ (3 × 지수 연수익) (가상 자료)")
ax.set_xlabel("보유 기간 (지수 연수익 2% 넘는 창, 수염: 10%~90%)"); ax.set_ylabel("비율")
ax.legend(fontsize=8.5, loc="lower left")
save(fig, "ch03_4.png")

# 그림 3-5: 단기금리와 40년 연수익
rfs = np.arange(0.0, 0.0801, 0.01)
fig, ax = plt.subplots(figsize=(6.4, 3.5))
for L, col in ((2.0, OCHRE), (3.0, RED)):
    ys = [(m.lever(r, L=L, rf=float(rf))[-1] ** (1 / m.YEARS) - 1) * 100 for rf in rfs]
    ax.plot(rfs * 100, ys, color=col, marker="o", ms=4, label=f"매일 {L:g}배")
ax.axhline((P1[-1] ** (1 / m.YEARS) - 1) * 100, color=BLUE, lw=1.4, label="지수 1배")
ax.axhline(0, color="black", lw=0.5)
ax.set_title("단기금리와 40년 연 수익률 (가상 자료, 같은 경로)")
ax.set_xlabel("단기금리 (연, %)"); ax.set_ylabel("40년 연 수익률 (%)")
ax.legend(fontsize=8.5, loc="lower left")
save(fig, "ch03_5.png")
print("ok", d)
