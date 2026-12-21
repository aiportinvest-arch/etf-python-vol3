"""7장 그림: ch07_try.py 의 함수로 같은 가상 자료를 그린다."""
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib import font_manager as fm  # noqa: E402
import numpy as np  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ch07_try as c  # noqa: E402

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


X, months = c.make_data()

# 그림 7-2: 시작 달별 '한 번에 ÷ 나눠 넣기 - 1'
fig, ax = plt.subplots(figsize=(6.4, 3.9))
lumps = c.lump_values(X, months, c.target(1.0))
for k, col in ((6, GRAY), (12, BLUE), (24, RED)):
    d = c.entry(X, months, 1.0, k, lumps=lumps)
    ax.plot([s / 12 for s, _ in d], [v * 100 for _, v in d], color=col, lw=1.1, label=f"{k}개월 분할")
ax.axhline(0, color="black", lw=0.8)
ax.set_title("한 번에 넣기가 나눠 넣기보다 더 번 비율(10년 뒤)")
ax.set_xlabel("시작 시점(가상 자료의 몇 년째)")
ax.set_ylabel("한 번에 ÷ 나눠 넣기 − 1 (%)")
ax.legend(frameon=False, fontsize=9.5)
save(fig, "ch07_2.png")

# 그림 7-3: 리밸런싱 규칙별 연 수익과 변동성
fig, ax = plt.subplots(figsize=(6.4, 4.2))
marks = {"never": ("o", RED), "monthly": ("s", BLUE), "quarterly": ("^", GREEN), "annual": ("D", OCHRE), "band": ("v", GRAY)}
for m, (mk, col) in marks.items():
    xs, ys = [], []
    for e in (0.4, 0.6, 0.8, 1.0):
        s = c.stats(c.run(X, months, c.target(e), m)[0])
        xs.append(s["vol"] * 100)
        ys.append(s["cagr"] * 100)
    ax.plot(xs, ys, marker=mk, color=col, lw=0.8, ms=6, label=c.NAMES[m], alpha=0.9)
ax.set_title("리밸런싱 규칙별 연 수익과 변동성")
ax.set_xlabel("연 변동성 (%)")
ax.set_ylabel("연 수익 (%)")
ax.legend(frameon=False, fontsize=9.5, ncol=3, loc="lower right")
save(fig, "ch07_3.png")

# 그림 7-4: 주식 60% 계좌의 주식 비중 경로
fig, ax = plt.subplots(figsize=(6.4, 3.8))
for m, col in (("never", RED), ("annual", BLUE), ("band", GREEN)):
    eq = c.run(X, months, c.target(0.6), m)[4]
    ax.plot(np.arange(len(eq)) / 12, np.array(eq) * 100, color=col, lw=1.0, label=c.NAMES[m])
ax.axhline(60, color=GRAY, lw=0.8, ls="--")
ax.set_title("주식 60%로 시작한 계좌의 주식 비중")
ax.set_xlabel("경과 연수")
ax.set_ylabel("주식 비중 (%)")
ax.legend(frameon=False, fontsize=9.5)
save(fig, "ch07_4.png")

# 그림 7-1: 원화 주식 100% 계좌, 합 밴드와 칸별 밴드
fig, ax = plt.subplots(figsize=(6.4, 3.8))
for m, col in (("band", RED), ("band_each", BLUE)):
    w_t = c.target(1.0, "kr")
    w = list(w_t)
    us_share = []
    for t in range(len(X)):
        g = [X[t][i] - (c.FEE / 12 if i < 3 else 0) for i in range(4)]
        rp = sum(w[i] * g[i] for i in range(4))
        w = [w[i] * (1 + g[i]) / (1 + rp) for i in range(4)]
        if m == "band" and abs(w[0] + w[1] - 1.0) > c.BAND:
            w = list(w_t)
        if m == "band_each" and any(abs(w[i] - w_t[i]) > c.BAND for i in range(4)):
            w = list(w_t)
        us_share.append(w[0] * 100)
    ax.plot(np.arange(len(X)) / 12, us_share, color=col, lw=1.0, label=f"{c.NAMES[m]}: 미국 주식 비중")
ax.axhline(70, color=GRAY, lw=0.8, ls="--")
ax.axhspan(65, 75, color=GRAY, alpha=0.12)
ax.set_title("원화 주식 100% 계좌: 합만 보는 밴드는 움직이지 않는다")
ax.set_xlabel("경과 연수")
ax.set_ylabel("미국 주식 비중 (%)")
ax.legend(frameon=False, fontsize=9.5)
save(fig, "ch07_1.png")

# 그림 7-5: 밴드 폭과 회전율·최대 낙폭
fig, ax1 = plt.subplots(figsize=(6.4, 3.8))
bands = [0.01, 0.02, 0.03, 0.05, 0.075, 0.10, 0.15, 0.20, 0.30]
turns, mdds = [], []
for b in bands:
    r, turn, *_ = c.run(X, months, c.target(0.6), "band", band=b)
    turns.append(turn * 100)
    mdds.append(c.stats(r)["mdd"] * 100)
bx = [b * 100 for b in bands]
ax1.plot(bx, turns, marker="o", color=BLUE, label="연 회전율")
ax1.set_xlabel("밴드 폭 (±%p)")
ax1.set_ylabel("연 회전율 (%)", color=BLUE)
ax2 = ax1.twinx()
ax2.plot(bx, mdds, marker="s", color=RED, label="최대 낙폭")
ax2.set_ylabel("최대 낙폭 (%)", color=RED)
ax1.set_title("밴드 폭을 넓히면: 회전율은 줄고 낙폭은 커진다")
save(fig, "ch07_5.png")

# 그림 7-6: 기대수익을 낮추면 한 번에 넣기의 승률
fig, ax = plt.subplots(figsize=(6.4, 3.6))
ds = [0.0, 0.0015, 0.003, 0.0045, 0.006, 0.0075, 0.009]
wins, ann = [], []
for d in ds:
    Xs = [[row[0] - d, row[1], row[2], row[3]] for row in X]
    s = c.summarize(c.entry(Xs, months, 1.0, 12))
    wins.append(s["win"] * 100)
    ann.append((sum(row[0] for row in Xs) / len(Xs) - sum(row[3] for row in Xs) / len(Xs)) * 1200)
ax.plot(ann, wins, marker="o", color=BLUE)
ax.axhline(50, color=GRAY, lw=0.8, ls="--")
ax.set_title("주식이 현금보다 더 버는 폭과 한 번에 넣기의 승률")
ax.set_xlabel("주식 − 현금, 연 산술평균 차이 (%p)")
ax.set_ylabel("한 번에가 이긴 비율 (%)")
save(fig, "ch07_6.png")
print("ok")
