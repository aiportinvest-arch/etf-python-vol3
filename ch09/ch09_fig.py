"""9장 그림: ch09_try.py 의 함수로 같은 가상 자료를 그린다."""
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib import font_manager as fm  # noqa: E402
import numpy as np  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ch09_try as c  # noqa: E402

FONT = "fonts/NotoSansKR-{}.ttf"
for wgt in (400, 700):
    fm.fontManager.addfont(FONT.format(wgt))
plt.rcParams.update({"font.family": "Noto Sans KR", "font.size": 11, "axes.titlesize": 13.5,
                     "axes.titleweight": "bold", "axes.unicode_minus": False, "savefig.dpi": 300})
BLUE, GRAY, RED, GREEN, OCHRE = "#1f4e9c", "#6b7280", "#c0392b", "#2e8b57", "#b8860b"
OUT = os.path.join(HERE, "..", "figs")


def save(fig, name):
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, name), dpi=300)
    plt.close(fig)


mkt, ls, lo = c.make_factors()
fs = list(c.SPEC)
labels = [c.NAMES[f] for f in fs]

# 그림 9-1: 팩터별 롱숏과 롱온리-시장(비용 뒤)
fig, ax = plt.subplots(figsize=(6.4, 3.9))
x = np.arange(len(fs))
lsm = [np.mean(ls[f]) * 1200 for f in fs]
lom = [np.mean([v - c.cost_month(f) for v in lo[f]]) * 1200 for f in fs]
ax.bar(x - 0.2, lsm, 0.4, color=GRAY, label="논문 롱숏(비용 없음)")
ax.bar(x + 0.2, lom, 0.4, color=BLUE, label="롱온리 − 시장(보수·회전 비용 뒤)")
ax.axhline(0, color="black", lw=0.6)
ax.set_xticks(x, labels)
ax.set_title("팩터별 연 프리미엄: 롱숏과 롱온리")
ax.set_xlabel("팩터")
ax.set_ylabel("연 평균 (%)")
ax.legend(frameon=False, fontsize=9.5)
save(fig, "ch09_1.png")

# 그림 9-2: 가상 팩터 ETF 넷의 알파와 95% 구간
X, F, panel = c.make_etf_panel()
fig, ax = plt.subplots(figsize=(6.4, 4.0))
names = list(panel)
for i, name in enumerate(names):
    y, yp, f = panel[name]
    b, se = c.ols_nw(y, X)
    a, h = b[0] * 1200, 1.96 * se[0] * 1200
    ax.errorbar(a, i, xerr=h, fmt="o", color=BLUE, capsize=4, lw=1.5)
    ax.plot(c.ETFS[name][0] * 100, i, marker="x", color=RED, ms=9, mew=2)
ax.plot([], [], marker="x", color=RED, ls="none", label="참 알파(가상 자료에 넣은 값)")
ax.errorbar([], [], xerr=[], fmt="o", color=BLUE, label="추정 알파와 95% 구간")
ax.axvline(0, color="black", lw=0.6)
ax.set_yticks(range(len(names)), names)
ax.set_ylim(-0.7, len(names) - 0.3)
ax.set_title("가상 팩터 ETF의 6팩터 알파(176개월)")
ax.set_xlabel("연 알파 (%)")
ax.set_ylabel("가상 ETF")
ax.legend(frameon=False, fontsize=9, loc="upper center", bbox_to_anchor=(0.5, -0.22), ncol=2)
save(fig, "ch09_2.png")

# 그림 9-3: 자료 길이와 알파 구간의 폭
fig, ax = plt.subplots(figsize=(6.4, 3.8))
yrs = np.arange(3, 101)
ax.plot(yrs, [c.ci_halfwidth(int(v)) * 100 for v in yrs], color=BLUE, lw=1.6, label="식: 1.96 × 잔차 변동성 ÷ √연수")
pts = (5, 13, 30, 60)
ax.plot(pts, [c.ci_sim(v) * 100 for v in pts], "o", color=RED, label="모의실험 400번")
ax.axhline(0.3, color=OCHRE, ls="--", lw=1.0, label="연 보수 차이 0.3%p")
ax.set_title("자료가 몇 년이면 알파를 얼마나 좁히나")
ax.set_xlabel("자료 길이 (년)")
ax.set_ylabel("연 알파 95% 구간 폭 (±%p)")
ax.set_ylim(0, 6)
ax.legend(frameon=False, fontsize=9.5)
save(fig, "ch09_3.png")

# 그림 9-4: 10년 이동 창의 뉴이-웨스트 t
fig, ax = plt.subplots(figsize=(6.4, 3.9))
cols = {"value": BLUE, "size": GREEN, "profitability": OCHRE, "momentum": RED, "lowvol": GRAY}
for f in fs:
    net = [v - c.cost_month(f) for v in lo[f]]
    ts = [c.nw_t(net[s - 120:s], 12) for s in range(120, len(net) + 1, 3)]
    ax.plot(np.arange(120, len(net) + 1, 3) / 12, ts, color=cols[f], lw=1.1, label=c.NAMES[f])
ax.axhline(2, color="black", lw=0.7, ls="--")
ax.axhline(-2, color="black", lw=0.7, ls="--")
ax.set_title("최근 10년 창으로 본 롱온리 프리미엄의 t")
ax.set_xlabel("창이 끝나는 시점 (경과 연수)")
ax.set_ylabel("뉴이-웨스트 t (10년 창)")
ax.legend(frameon=False, fontsize=9, ncol=5, loc="upper center", bbox_to_anchor=(0.5, -0.2))
save(fig, "ch09_4.png")

# 그림 9-5: 모멘텀 회전율·거래비용과 보존율
fig, ax = plt.subplots(figsize=(6.4, 3.8))
lsm_mom = np.mean(ls["momentum"]) * 12
tv = np.linspace(0.25, 4.0, 16)
for tc, col in ((0.001, BLUE), (0.005, OCHRE), (0.010, RED)):
    keep = [np.mean([v - c.cost_month("momentum", tc=tc, turn=dict(c.TURN, momentum=t)) for v in lo["momentum"]]) * 12 / lsm_mom * 100 for t in tv]
    ax.plot(tv, keep, color=col, lw=1.6, label=f"거래비용 {tc:.1%}")
ax.axvline(1.5, color=GRAY, ls=":", lw=1.0)
ax.set_title("모멘텀 회전율 가정과 보존율")
ax.set_xlabel("연 회전율 (배)")
ax.set_ylabel("보존율 (%)")
ax.legend(frameon=False, fontsize=9.5)
save(fig, "ch09_5.png")
print("ok")
