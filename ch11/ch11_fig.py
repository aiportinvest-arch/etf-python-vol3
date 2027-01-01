"""11장 그림: ch11_try.py·ch11_sens.py 의 함수로 같은 가상 자료를 그린다."""
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker
from matplotlib import font_manager
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ch11_try as c  # noqa: E402
import ch11_sens as cs  # noqa: E402

FONT = "fonts/"
for w in ("400", "700"):
    font_manager.fontManager.addfont(FONT + f"NotoSansKR-{w}.ttf")
plt.rcParams.update({"font.family": "Noto Sans KR", "font.size": 11, "axes.titlesize": 13.5, "axes.titleweight": "bold",
                     "axes.unicode_minus": False})
BLUE, GRAY, RED, GREEN, OCHRE = "#1f4e9c", "#6b7280", "#c0392b", "#2e8b57", "#b8860b"
OUT = os.path.join(HERE, "..", "figs")
NAMES = {"buy_hold": "보유", "sma10": "10개월선", "tsmom12": "12개월 모멘텀", "voltarget": "변동성 목표", "ensemble": "셋 평균"}


def save(fig, n):
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, f"ch11_{n}.png"), dpi=300)
    plt.close(fig)


daily, rf = c.make_daily()
m = c.monthly(daily, rf)
bt = c.backtest(m)

# 그림 11-1 최대 낙폭
keys = ["buy_hold"] + c.RULES
vals = [bt[k]["mdd"] * 100 for k in keys]
fig, ax = plt.subplots(figsize=(6.4, 3.4))
bars = ax.bar([NAMES[k] for k in keys], vals, color=[GRAY, BLUE, BLUE, BLUE, BLUE])
for b, v in zip(bars, vals):
    ax.text(b.get_x() + b.get_width() / 2, v - 3, f"{v:.1f}%", ha="center", va="top", fontsize=10)
ax.set_ylim(min(vals) - 12, 0)
ax.set_title("보유와 규칙 넷의 최대 낙폭 (가상 지수, 씨앗 11)")
ax.set_ylabel("최대 낙폭 (%)")
ax.set_xlabel("규칙")
ax.grid(axis="y", alpha=0.3)
save(fig, 1)

# 그림 11-2 신호 적중
fig, ax = plt.subplots(figsize=(6.4, 3.4))
x = np.arange(4)
ax.bar(x - 0.2, [bt[k]["hit_cut"] * 100 for k in c.RULES], 0.4, color=RED, label="줄인 신호")
ax.bar(x + 0.2, [bt[k]["hit_raise"] * 100 for k in c.RULES], 0.4, color=GREEN, label="늘린 신호")
ax.axhline(50, color=GRAY, ls="--", lw=1)
ax.set_xticks(x, [NAMES[k] for k in c.RULES])
ax.set_ylim(0, 100)
ax.set_title("신호가 맞은 비율 (다음 3달, 가상 지수)")
ax.set_ylabel("적중 (%)")
ax.set_xlabel("규칙")
ax.legend(frameon=False, loc="upper left", ncol=2)
ax.grid(axis="y", alpha=0.3)
save(fig, 2)

# 그림 11-3 가장 깊은 낙폭 구간에서 지수와 10개월선 비중
s = bt["start"]
tri = np.array(m["tri"][s:]) / m["tri"][s - 1]
r = np.array(bt["hold_ret"])
wv = np.cumprod(1 + r)
dd = wv / np.maximum.accumulate(wv) - 1
bot = int(np.argmin(dd))
lo, hi = max(bot - 60, 0), min(bot + 60, len(r))
W = c.weights(m)
w_applied = ([None] + W["sma10"][:-1])[s:]
rule_v = np.cumprod(1 + np.array(bt["sma10"]["ret"]))
fig, ax = plt.subplots(figsize=(6.4, 3.6))
months = np.arange(lo, hi) / 12
ax.plot(months, wv[lo:hi], color=GRAY, lw=1.6, label="보유")
ax.plot(months, rule_v[lo:hi], color=BLUE, lw=1.6, label="10개월선")
off = [i for i in range(lo, hi) if w_applied[i] == 0.0]
for i in off:
    ax.axvspan(i / 12, (i + 1) / 12, color=RED, alpha=0.12, lw=0)
ax.set_yscale("log")
ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, p: f"{v:g}"))
ax.yaxis.set_minor_formatter(matplotlib.ticker.NullFormatter())
ax.set_yticks([1.5, 2, 3, 4, 6])
ax.set_title("가장 깊은 낙폭 앞뒤 10년 (분홍 = 예금으로 비킨 달)")
ax.set_xlabel("평가 시작 뒤 햇수")
ax.set_ylabel("1의 가치 (로그)")
ax.legend(frameon=False)
ax.grid(alpha=0.3)
save(fig, 3)

# 그림 11-4 신뢰수열
strat, spy = c.forward_path()
act = [a - b for a, b in zip(strat, spy)]
rows = c.confidence_sequence(act)
mean = np.array([q[0] for q in rows]) * 100
lo_ = np.array(cs.lo_path(act)) * 100
hi_ = 2 * mean - lo_
t = np.arange(1, len(act) + 1)
fig, ax = plt.subplots(figsize=(6.4, 3.6))
ax.fill_between(t, lo_, hi_, color=BLUE, alpha=0.15, label="신뢰수열(그 시점의 계산)")
ax.plot(t, mean, color=BLUE, lw=1.4, label="누적 평균")
ax.axhline(EDGE := c.EDGE * 100, color=GREEN, ls="--", lw=1, label="참 초과수익 0.4%")
ax.axhline(0, color=GRAY, lw=1)
fp = c.first_promotion(strat, spy)
if fp:
    ax.axvline(fp, color=RED, ls=":", lw=1.2)
    ax.text(fp + 2, -2.2, f"첫 승격 {fp}달", color=RED, fontsize=9)
ax.set_ylim(-3, 3)
ax.set_title("전진 기록의 신뢰수열 (가상 전략, 씨앗 8660)")
ax.set_xlabel("셈한 개월")
ax.set_ylabel("월 초과수익 (%)")
ax.legend(frameon=False, fontsize=9, loc="upper right")
ax.grid(alpha=0.3)
save(fig, 4)

# 그림 11-5 승격까지 걸린 달의 누적 비율
fig, ax = plt.subplots(figsize=(6.4, 3.6))
grid = np.arange(0, 241)
for e, col in ((0.0, GRAY), (0.004, OCHRE), (0.01, BLUE), (0.02, GREEN)):
    ms = [cs.promote_month(e, sd) for sd in range(8660, 8860)]
    share = [sum(1 for q in ms if q and q <= g) / len(ms) * 100 for g in grid]
    ax.plot(grid, share, color=col, lw=1.8, label=f"월 {e * 100:+.1f}%")
ax.set_title("참 초과수익별로 승격까지 걸린 달 (200개 가상 전략)")
ax.set_xlabel("셈한 개월")
ax.set_ylabel("승격한 비율 (%)")
ax.legend(frameon=False, title="참 초과수익", ncol=4, loc="upper center", bbox_to_anchor=(0.5, -0.24))
ax.grid(alpha=0.3)
save(fig, 5)
print("bottom month", bot, "off months in window", len(off), "fp", fp)
