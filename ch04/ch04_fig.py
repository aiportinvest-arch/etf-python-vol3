"""4장 그림: ch04_try.py 의 가상 자료와 함수를 그대로 불러 그림 5개를 그린다."""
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
import ch04_try as m

FONT = "fonts/"
for w in ("400", "700"):
    font_manager.fontManager.addfont(FONT + f"NotoSansKR-{w}.ttf")
plt.rcParams.update({"font.family": "Noto Sans KR", "font.size": 11, "axes.titlesize": 13.5,
                     "axes.titleweight": "bold", "axes.unicode_minus": False, "savefig.dpi": 300})
BLUE, GRAY, RED, GREEN, OCHRE = "#1f4e9c", "#6b7280", "#c0392b", "#2e8b57", "#b8860b"
OUT = os.path.join(HERE, "..", "figs")


def save(fig, n):
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, f"ch04_{n}.png"))
    plt.close(fig)


mkt, ind, cs, rows, ext = m.run_all()

# 그림 4-1: 판단 기간 x 보유 기간별 연 초과수익
fig, ax = plt.subplots(figsize=(6.4, 3.8))
labels = ["1개월", "12개월", "36개월", "60개월"]
x = np.arange(4)
for k, (F, col) in enumerate(((12, BLUE), (36, OCHRE))):
    vals = [s["mean"] * 100 for FF, H, s in rows if FF == F]
    meds = [s["median"] * 100 for FF, H, s in rows if FF == F]
    ax.bar(x + (k - 0.5) * 0.38, vals, 0.38, color=col, label=f"직전 {F}개월 승자 (평균)")
    ax.scatter(x + (k - 0.5) * 0.38, meds, color="black", marker="_", s=160, zorder=3,
               label="중앙값" if k == 0 else None)
ax.axhline(0, color=GRAY, lw=0.8)
ax.set_xticks(x, labels)
ax.set_xlabel("사서 들고 있는 기간")
ax.set_ylabel("시장 대비 연 초과수익(%p)")
ax.set_title("직전 승자 3개 산업, 보유 기간별 초과수익")
ax.legend(fontsize=9, frameon=False)
save(fig, 1)

# 그림 4-2: 12개월 판단 · 60개월 보유 사건의 분포(평균과 중앙값)
ev = m.event_study(mkt, ind, cs, 12, 3, 60)
xs = np.array(ev) * 100
fig, ax = plt.subplots(figsize=(6.4, 3.6))
ax.hist(xs, bins=24, color=BLUE, alpha=0.85, edgecolor="white")
ax.axvline(xs.mean(), color=RED, lw=2, label=f"평균 {xs.mean():+.1f}%p")
ax.axvline(np.median(xs), color=OCHRE, lw=2, ls="--", label=f"중앙값 {np.median(xs):+.1f}%p")
ax.axvline(0, color=GRAY, lw=0.8)
ax.set_xlabel("5년 누적, 시장 대비 초과(%p, 비용 뒤)")
ax.set_ylabel("사건 수")
ax.set_title("12월에 직전 1년 승자를 사서 5년 보유")
ax.legend(frameon=False, fontsize=9)
save(fig, 2)

# 그림 4-3: 극단 상승 산업의 그 뒤 60개월 상대 가치
fig, ax = plt.subplots(figsize=(6.4, 3.8))
paths = []
mcs = [0.0]
for v in mkt:
    mcs.append(mcs[-1] + math.log1p(v))
for e in ext:
    t, i = e["t"], e["ind"]
    if t + 60 >= m.T:
        continue
    p = [math.exp((cs[t + 1 + h][i] - cs[t + 1][i]) - (mcs[t + 1 + h] - mcs[t + 1])) for h in range(61)]
    paths.append(p)
    ax.plot(range(61), p, color=GRAY, lw=0.5, alpha=0.35)
P = np.array(paths)
ax.plot(range(61), np.median(P, axis=0), color=RED, lw=2.2, label="중앙값 경로")
ax.plot(range(61), np.percentile(P, 75, axis=0), color=BLUE, lw=1.4, ls="--", label="상위 25%")
ax.plot(range(61), np.percentile(P, 25, axis=0), color=BLUE, lw=1.4, ls=":", label="하위 25%")
ax.axhline(1, color="black", lw=0.8)
ax.set_ylim(0.2, 2.2)
ax.set_xlabel("사건 뒤 개월")
ax.set_ylabel("시장 대비 상대 가치(시작=1)")
ax.set_title(f"3년에 시장보다 +60%p 넘게 오른 산업의 그 뒤 ({len(paths)}건)")
ax.legend(frameon=False, fontsize=9, loc="upper left")
save(fig, 3)

# 그림 4-4: 되돌림 강도에 따른 초과수익(민감도 그림)
rvs = [0.0, 0.0075, 0.0125, 0.0175, 0.025, 0.0325, 0.04]
a1, a60 = [], []
for rv in rvs:
    _, _, _, rr, _ = m.run_all(rv, 0.0045)
    d = {(F, H): s for F, H, s in rr}
    a1.append(d[(12, 1)]["mean"] * 100)
    a60.append(d[(12, 60)]["mean"] * 100)
fig, ax = plt.subplots(figsize=(6.4, 3.6))
ax.plot(rvs, a1, "o-", color=BLUE, label="12개월 판단 · 1개월 보유")
ax.plot(rvs, a60, "s-", color=RED, label="12개월 판단 · 60개월 보유")
ax.axhline(0, color=GRAY, lw=0.8)
ax.axvline(0.025, color=OCHRE, lw=1, ls="--")
ax.text(0.0255, max(a1) * 0.9, "이 판의 기본값", color=OCHRE, fontsize=9)
ax.set_xlabel("되돌림 강도(달마다 상대 수준에 곱하는 값)")
ax.set_ylabel("시장 대비 연 초과(%p)")
ax.set_title("되돌림이 셀수록 오래 들고 가는 쪽이 먼저 무너진다")
ax.legend(frameon=False, fontsize=9)
save(fig, 4)

# 그림 4-5: 매달 갈아타기의 누적 초과(로그) 100년
ms = m.monthly_strategy(mkt, ind, cs, 12, 3)
cum = np.cumsum([math.log1p(r[1]) - math.log1p(r[3]) for r in ms])
yrs = [1926.5 + (11 + k) / 12 for k in range(len(cum))]
fig, ax = plt.subplots(figsize=(6.4, 3.4))
ax.plot(yrs, np.exp(cum), color=BLUE, lw=1.4)
ax.set_yscale("log"); ax.yaxis.set_major_formatter(PLAIN); ax.yaxis.set_minor_formatter(NullFormatter())
ax.set_xlabel("연도(가상)")
ax.set_ylabel("시장 대비 누적 상대 가치(로그)")
ax.set_title("매달 직전 1년 승자 3개로 갈아타기, 시장 대비")
save(fig, 5)
print("그림 5개 저장")
