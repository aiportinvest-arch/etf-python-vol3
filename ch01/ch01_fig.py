"""1장 그림: ch01_try 의 함수를 불러 같은 가상 자료로 그린다."""
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ch01_try as m

FONT = "fonts"
for w in (400, 700):
    font_manager.fontManager.addfont(f"{FONT}/NotoSansKR-{w}.ttf")
plt.rcParams.update({"font.family": "Noto Sans KR", "font.size": 11, "axes.titlesize": 13.5,
                     "axes.titleweight": "bold", "axes.unicode_minus": False, "figure.dpi": 100})
BLUE, GRAY, RED, GREEN, OCHRE = "#1f4e9c", "#6b7280", "#c0392b", "#2e8b57", "#b8860b"
OUT = os.path.join(HERE, "..", "figs")


def save(fig, name):
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, name), dpi=300)
    plt.close(fig)


r = m.make_returns()

# 그림 1-1: 시작 달별 20년 적립 배수
rows = m.dca_fast(r, 20)
s = np.array([row[0] for row in rows])
mult = np.array([row[1] for row in rows])
fig, ax = plt.subplots(figsize=(6.4, 3.6))
ax.plot(s, mult, color=BLUE, lw=1.2, label="20년 적립 배수")
ax.axhline(1.0, color=RED, lw=1, ls="--", label="원금(1.0)")
for k in range(5):
    ax.axvspan(k * 240, k * 240 + 1, color=OCHRE, alpha=0.9)
ax.scatter([k * 240 for k in range(5)], mult[[k * 240 for k in range(5)]], color=OCHRE, zorder=3, s=22,
           label="겹치지 않는 창 5개의 시작")
ax.set_yscale("log")
ax.set_yticks([1, 1.5, 2, 3, 4]); ax.set_yticklabels(["1", "1.5", "2", "3", "4"])
ax.set_title("시작 달별 20년 적립 배수 (가상 자료)")
ax.set_xlabel("시작 달 번호"); ax.set_ylabel("끝 평가액 ÷ 납입액 (로그)")
ax.legend(fontsize=8.5, loc="lower right")
save(fig, "ch01_1.png")

# 그림 1-2: 가는 길(평가액 ÷ 납입액)
srt = sorted(rows, key=lambda row: row[1])
w, ws, lg, ls = m.inside_stats(r, 20)
fig, ax = plt.subplots(figsize=(6.4, 3.6))
for start, col, lab in ((srt[0][0], RED, f"끝이 가장 나쁜 창(시작 {srt[0][0]})"),
                        (ws, OCHRE, f"가는 길이 가장 깊은 창(시작 {ws})"),
                        (srt[len(srt) // 2][0], BLUE, f"중앙 창(시작 {srt[len(srt) // 2][0]})")):
    ax.plot(np.arange(1, 241), m.path(r, 20, start), color=col, lw=1.4, label=lab)
ax.axhline(1.0, color=GRAY, lw=1, ls="--")
ax.set_title("20년 적립의 가는 길 (가상 자료)")
ax.set_xlabel("적립 개월"); ax.set_ylabel("평가액 ÷ 그때까지 납입액")
ax.legend(fontsize=8.5, loc="upper left")
save(fig, "ch01_2.png")

# 그림 1-3: 적립 기간별 배수 분포
fig, ax = plt.subplots(figsize=(6.4, 3.4))
data = [[row[1] for row in m.dca_fast(r, y)] for y in (10, 20, 30)]
bp = ax.boxplot(data, whis=(5, 95), showfliers=False, patch_artist=True, widths=0.5)
for b, c in zip(bp["boxes"], (GRAY, BLUE, GREEN)):
    b.set_facecolor(c); b.set_alpha(0.55)
for med in bp["medians"]:
    med.set_color("black")
ax.axhline(1.0, color=RED, lw=1, ls="--")
ax.set_xticks([1, 2, 3]); ax.set_xticklabels(["10년 (1,081창)", "20년 (961창)", "30년 (841창)"])
ax.set_title("적립 기간별 끝 배수의 분포 (가상 자료)")
ax.set_xlabel("적립 기간 (수염: 5%~95%)"); ax.set_ylabel("끝 평가액 ÷ 납입액")
save(fig, "ch01_3.png")

# 그림 1-4: 월평균을 바꿀 때 20년 창의 원금 아래 비율
mus = np.arange(0.003, 0.0101, 0.0005)
below, mins = [], []
for mu in mus:
    rr = m.make_returns(mu=float(mu))
    below.append(m.dist(m.dca_fast(rr, 20), 20, len(rr))["below"] * 100)
    mins.append(m.inside_stats(rr, 20)[0])
fig, ax = plt.subplots(figsize=(6.4, 3.5))
ax.plot(mus * 1200, below, color=BLUE, marker="o", ms=4, label="끝이 원금 아래인 창 비율(왼쪽)")
ax.set_xlabel("가상 시장의 연 기대수익(월평균 × 12, %)"); ax.set_ylabel("원금 아래 창 비율 (%)")
ax2 = ax.twinx()
ax2.plot(mus * 1200, mins, color=OCHRE, marker="s", ms=4, label="경로 안 최저(오른쪽)")
ax2.set_ylabel("경로 안 최저 (평가액 ÷ 납입액)")
ax.set_title("시장의 기대수익과 20년 적립의 실패 (가상 자료)")
h1, l1 = ax.get_legend_handles_labels(); h2, l2 = ax2.get_legend_handles_labels()
ax.legend(h1 + h2, l1 + l2, fontsize=8.5, loc="center left")
save(fig, "ch01_5.png")

# 그림 1-5: 겹치는 창과 겹치지 않는 창
fig, ax = plt.subplots(figsize=(6.4, 2.9))
for i, st in enumerate(range(0, 961, 60)):
    ax.plot([st, st + 240], [i, i], color=GRAY, lw=2.2, alpha=0.7)
for k in range(5):
    ax.plot([k * 240 + 4, k * 240 + 236], [-2, -2], color=(OCHRE if k % 2 == 0 else BLUE), lw=5)
ax.text(0, -4.6, "겹치지 않는 20년 창: 1,200 ÷ 240 = 5개", fontsize=9, color=OCHRE)
ax.text(0, 17.6, "겹치는 20년 창 961개 가운데 60달 간격으로 17개만 표시", fontsize=9, color=GRAY)
ax.set_ylim(-5.5, 19.5); ax.set_yticks([])
ax.set_xlabel("달 번호"); ax.set_ylabel("창")
ax.set_title("계산한 창의 수와 독립 표본의 수 (가상 자료)")
save(fig, "ch01_4.png")
print("ok")
