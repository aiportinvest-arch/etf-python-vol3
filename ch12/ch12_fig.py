"""12장 그림: ch12_try.py 의 함수로 같은 가상 자료를 그린다. 그림 12-4 의 사이트 값은 공개 모델 화면의 표시값."""
import math
import os
import random
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker
from matplotlib import font_manager
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ch12_try as c  # noqa: E402

FONT = "fonts/"
for w in ("400", "700"):
    font_manager.fontManager.addfont(FONT + f"NotoSansKR-{w}.ttf")
plt.rcParams.update({"font.family": "Noto Sans KR", "font.size": 11, "axes.titlesize": 13.5, "axes.titleweight": "bold",
                     "axes.unicode_minus": False})
BLUE, GRAY, RED, GREEN, OCHRE = "#1f4e9c", "#6b7280", "#c0392b", "#2e8b57", "#b8860b"
COL = {"M1": GRAY, "M2": GREEN, "M3": BLUE, "M4": OCHRE, "M5": RED}
OUT = os.path.join(HERE, "..", "figs")


def save(fig, n):
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, f"ch12_{n}.png"), dpi=300)
    plt.close(fig)


X = c.make_blocks()
S = {}
for m, (name, base) in c.LADDER.items():
    S[m] = c.run_path(X, base)[0]
    S[m + "t"] = c.run_path(X, base, trend=True)[0]

# 그림 12-1 γ에 따른 확실성등가
gs = np.linspace(0.5, 10, 39)
fig, ax = plt.subplots(figsize=(6.4, 3.8))
for m in c.LADDER:
    ax.plot(gs, [c.ce(S[m], g) * 100 for g in gs], color=COL[m], lw=1.8, label=f"{m} {c.LADDER[m][0]}")
    ax.plot(gs, [c.ce(S[m + "t"], g) * 100 for g in gs], color=COL[m], lw=1.2, ls="--")
ax.set_title("γ에 따른 확실성등가 (실선 고정, 점선 추세)")
ax.set_xlabel("위험회피도 γ")
ax.set_ylabel("확실성등가 (연 %)")
ax.legend(frameon=False, fontsize=9, ncol=2)
ax.grid(alpha=0.3)
save(fig, 1)

# 그림 12-2 낙폭 경로
fig, ax = plt.subplots(figsize=(6.4, 3.6))
for m in c.LADDER:
    v = np.cumprod(1 + np.array(S[m]))
    ax.plot(np.arange(1, len(v) + 1) / 12, (v / np.maximum.accumulate(v) - 1) * 100, color=COL[m], lw=1.2, label=m)
ax.set_title("고정 비중일 때의 낙폭 경로 (가상 원화 자료)")
ax.set_xlabel("햇수")
ax.set_ylabel("고점 대비 (%)")
ax.legend(frameon=False, ncol=5, fontsize=9, loc="lower left")
ax.grid(alpha=0.3)
save(fig, 2)

# 그림 12-3 γ=2.35 에서 1위−2위 차이의 부트스트랩 분포
g = 2.35
pt = {m: c.ce(S[m], g) for m in c.LADDER}
order = sorted(pt, key=lambda k: -pt[k])
b, ru = order[0], order[1]
L = {m: [math.log1p(x) for x in S[m]] for m in (b, ru)}
B = c.block_idx(len(X), 2000, 12, random.Random(c.SEED))
gaps = [(c.ce_log([L[b][i] for i in idx], g) - c.ce_log([L[ru][i] for i in idx], g)) * 100 for idx in B]
lo, hi = c.pct(gaps, 2.5), c.pct(gaps, 97.5)
fig, ax = plt.subplots(figsize=(6.4, 3.4))
ax.hist(gaps, bins=50, color=BLUE, alpha=0.75)
for v in (lo, hi):
    ax.axvline(v, color=OCHRE, ls="--", lw=1.2)
ax.axvline(0, color=RED, lw=1.4)
ax.set_title(f"γ=2.35, {b} − {ru} 차이 (블록 부트스트랩 2,000번)")
ax.set_xlabel("확실성등가 차이 (연 %p)")
ax.set_ylabel("횟수")
ax.grid(alpha=0.3)
save(fig, 3)
print("fig3", b, ru, round(lo, 2), round(hi, 2), "share>0", round(sum(x > 0 for x in gaps) / len(gaps), 3))

# 그림 12-4 10년 연평균 범위: 가상 자료 대 사이트 표시값
site = {"M1": (4.2, 6.2, 6.9), "M2": (5.8, 7.0, 7.7), "M3": (7.1, 7.8, 8.8), "M4": (7.6, 8.8, 10.4), "M5": (7.5, 10.0, 13.3)}
P10 = c.stationary_paths(len(X), 1000, 120, random.Random(c.SEED + 1))
mine = {m: [(v ** 0.1 - 1) * 100 for v in c.horizon_range(S[m], P10)] for m in c.LADDER}
fig, ax = plt.subplots(figsize=(6.4, 3.6))
x = np.arange(5)
for off, src, col, lab in ((-0.15, mine, BLUE, "이 판의 가상 자료"), (0.15, site, OCHRE, "사이트 표시값")):
    for i, m in enumerate(c.LADDER):
        p10, p50, p90 = src[m]
        ax.plot([i + off, i + off], [p10, p90], color=col, lw=3, solid_capstyle="butt", label=lab if i == 0 else None)
        ax.plot(i + off, p50, "o", color="white", mec=col, mew=1.6)
ax.set_xticks(x, [f"{m}\n{c.LADDER[m][0]}" for m in c.LADDER])
ax.set_title("10년 연평균의 10~90% 범위와 가운데(○)")
ax.set_xlabel("모델")
ax.set_ylabel("10년 연평균 (%)")
ax.legend(frameon=False, fontsize=9, loc="upper left")
ax.grid(axis="y", alpha=0.3)
save(fig, 4)

# 그림 12-5 기간별 가운데 배수(3D 화면의 한 단면)
P40 = c.stationary_paths(len(X), 400, 480, random.Random(c.SEED + 2))
Hs = [12 * k for k in range(1, 41)]
fig, ax = plt.subplots(figsize=(6.4, 3.6))
for m in c.LADDER:
    r = S[m]
    mids = []
    for H in Hs:
        mids.append(c.pct([math.prod(1 + r[i] for i in idx[:H]) for idx in P40], 50))
    ax.plot([h / 12 for h in Hs], mids, color=COL[m], lw=1.6, label=f"{m} {c.LADDER[m][0]}")
ax.set_yscale("log")
ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, p: f"{v:g}배"))
ax.yaxis.set_minor_formatter(matplotlib.ticker.NullFormatter())
ax.set_yticks([1, 2, 5, 10])
ax.set_title("기간별 가운데(50%) 배수, 적립 없음 (가상 자료)")
ax.set_xlabel("기간 (년)")
ax.set_ylabel("처음 금액의 배수 (로그)")
ax.legend(frameon=False, fontsize=9)
ax.grid(alpha=0.3)
save(fig, 5)

# 그림 12-6 자료 길이와 구간 폭
Ts = [300, 600, 900, 1200]
widths, dist = [], []
for T in Ts:
    Xt = c.make_blocks(T)
    ser = {f"{m}:plain": c.run_path(Xt, base)[0] for m, (_, base) in c.LADDER.items()}
    rows = c.gamma_table(ser, nb=300, sets=("plain",))
    widths.append(np.mean([(r[6] - r[5]) * 100 for r in rows]))
    dist.append(sum(r[7] for r in rows))
fig, ax = plt.subplots(figsize=(6.4, 3.4))
ax.plot([t / 12 for t in Ts], widths, "o-", color=BLUE, label="평균 95% 구간 폭")
yy = np.array(widths[0]) * np.sqrt(300 / np.array(Ts))
ax.plot([t / 12 for t in Ts], yy, ":", color=GRAY, label="1/√T 로 줄 때")
for t, w_, d in zip(Ts, widths, dist):
    ax.text(t / 12, w_ + 0.06, f"가려짐 {d}/8", ha="center", fontsize=9, color=RED)
ax.set_title("자료가 길어지면 1위·2위 구간이 좁아지나")
ax.set_xlabel("자료 길이 (년)")
ax.set_ylabel("구간 폭 (연 %p)")
ax.set_ylim(0, max(widths) + 0.5)
ax.legend(frameon=False, fontsize=9)
ax.grid(alpha=0.3)
save(fig, 6)
print("fig6", [round(w_, 2) for w_ in widths], dist)
