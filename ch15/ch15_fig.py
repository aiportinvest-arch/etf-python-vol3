"""15장 그림: ch15_try.py 의 함수로 같은 가상 자료를 그리고, 사이트 표시값을 함께 놓는다."""
import os
import sys
import random

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ch15_try as c  # noqa: E402

FONT = "fonts/"
for w in ("400", "700"):
    font_manager.fontManager.addfont(FONT + f"NotoSansKR-{w}.ttf")
plt.rcParams.update({"font.family": "Noto Sans KR", "font.size": 11, "axes.titlesize": 13.5, "axes.titleweight": "bold",
                     "axes.unicode_minus": False, "figure.dpi": 100})
BLUE, GRAY, RED, GREEN, OCHRE = "#1f4e9c", "#6b7280", "#c0392b", "#2e8b57", "#b8860b"
OUT = os.path.join(HERE, "..", "figs")


def save(fig, n):
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, f"ch15_{n}.png"), dpi=300)
    plt.close(fig)


X = c.make_history()

# 그림 15-1 해마다의 10/50/90% (가상) + 10년 칸의 사이트 표시값
rng = random.Random(c.SEED + 1)
idx = c.boot_index(1000, 130, 12, rng)
fig, ax = plt.subplots(figsize=(6.4, 4.0))
for k, col in (("M2", BLUE), ("M5", RED)):
    qs = [[1.0, 1.0, 1.0]]
    for y in range(1, 11):
        fin = [c.grow(X, p[10:], c.MODELS[k][1], 0.01, years=y) for p in idx]
        qs.append([c.pct(fin, q) for q in (10, 50, 90)])
    qs = np.array(qs)
    yrs = np.arange(11)
    ax.fill_between(yrs, qs[:, 0], qs[:, 2], color=col, alpha=0.15)
    ax.plot(yrs, qs[:, 1], color=col, lw=2, label=f"{k} 가운데(가상)")
    ax.plot(yrs, qs[:, 0], color=col, lw=0.8, ls="--")
    ax.plot(yrs, qs[:, 2], color=col, lw=0.8, ls="--")
    s = c.SITE_RANGE[k]
    ax.scatter([10.25] * 3, [v / 10000 for v in s], color=col, marker="D", s=22, zorder=5)
paid = [1 + 0.01 * 12 * y for y in range(11)]
ax.plot(range(11), paid, color=GRAY, lw=1.2, ls=":", label="넣은 돈")
ax.set_title("10년 뒤 범위: 적립 1%를 넣은 10/50/90%")
ax.set_xlabel("햇수 (◆ = 사이트 표시값 10년 칸)")
ax.set_ylabel("금액 (억 원, 처음 1억)")
ax.legend(frameon=False, loc="upper left")
ax.grid(alpha=0.3)
save(fig, 1)

# 그림 15-2 위기 손익: 사이트 표시값(막대)과 가상 재현(점)
plain = {k: c.run_path(X, c.MODELS[k][1]) for k in c.KEYS5}
fig, ax = plt.subplots(figsize=(6.4, 3.9))
cols = [OCHRE, BLUE, RED]
xs = np.arange(5)
for j, (nm, a, b) in enumerate(c.CRISES):
    site = [c.SITE_CRISIS_WON[k][j] for k in c.KEYS5]
    ax.bar(xs + (j - 1) * 0.27, site, width=0.26, color=cols[j], label=f"{nm} (사이트)")
    virt = [c.crisis_stats(plain[k], a, b)[0] * 10000 for k in c.KEYS5]
    ax.scatter(xs + (j - 1) * 0.27, virt, color="white", edgecolor="black", s=18, zorder=5)
ax.scatter([], [], color="white", edgecolor="black", s=18, label="가상 재현(이 판)")
ax.axhline(0, color=GRAY, lw=0.8)
ax.set_xticks(xs, [f"모델 {i}" for i in range(1, 6)])
ax.set_title("과거 위기를 1억 원으로 겪었다면")
ax.set_xlabel("공개 모델")
ax.set_ylabel("구간 손익 (만 원)")
ax.legend(frameon=False, fontsize=8.5, loc="lower left")
ax.grid(axis="y", alpha=0.3)
save(fig, 2)

# 그림 15-3 10년 끝 금액의 분포(가상) — 넣은 돈 선
res = c.range10(X, n=2000, keys=["M2", "M5"])
fig, ax = plt.subplots(figsize=(6.4, 3.8))
bins = np.linspace(1.5, 10, 60)
ax.hist(res["M2"], bins=bins, color=BLUE, alpha=0.6, label="모델 2(가상)")
ax.hist(res["M5"], bins=bins, color=RED, alpha=0.45, label="모델 5(가상)")
ax.axvline(2.2, color="black", lw=1.2, ls="--")
ax.text(2.25, ax.get_ylim()[1] * 0.9, "넣은 돈 2.2억", fontsize=9)
ax.set_title("10년 끝 금액의 분포 (경로 2,000개)")
ax.set_xlabel("10년 뒤 금액 (억 원)")
ax.set_ylabel("경로 수")
ax.legend(frameon=False)
ax.grid(alpha=0.3)
save(fig, 3)

# 그림 15-4 블록 길이와 범위의 폭(가상)
bls = [1, 2, 3, 6, 12, 24, 36]
fig, ax = plt.subplots(figsize=(6.4, 3.6))
for k, col in (("M2", BLUE), ("M5", RED)):
    ratio = []
    for bl in bls:
        r = c.range10(X, n=1000, block=bl, keys=[k])[k]
        ratio.append(c.pct(r, 90) / c.pct(r, 10))
    ax.plot(bls, ratio, marker="o", color=col, label=f"{k} 가상")
    s = c.SITE_RANGE[k]
    ax.axhline(s[2] / s[0], color=col, ls=":", lw=1)
ax.set_xscale("log")
ax.set_xticks(bls, [str(b) for b in bls])
ax.set_title("평균 블록 길이와 90% ÷ 10% 배율")
ax.set_xlabel("평균 블록 길이 (달, 로그 눈금) — 점선 = 사이트 표시값")
ax.set_ylabel("90% 금액 ÷ 10% 금액")
ax.legend(frameon=False)
ax.grid(alpha=0.3)
save(fig, 4)

# 그림 15-5 사이트 표시값끼리: 가운데 금액에서 거꾸로 푼 연율 vs 공개 모델 표
fig, ax = plt.subplots(figsize=(6.4, 3.6))
for q, (col, lab) in enumerate(((GRAY, "10%"), (BLUE, "50%"), (RED, "90%"))):
    imp = [c.implied_rate(c.SITE_RANGE[k][q] / 10000) * 100 for k in c.KEYS5]
    tab = [c.SITE_CAGR10[k][q] for k in c.KEYS5]
    ax.plot(range(1, 6), imp, marker="o", color=col, label=f"{lab}: 결과 화면 금액에서 푼 연율")
    ax.plot(range(1, 6), tab, marker="s", color=col, ls="--", lw=1, label=f"{lab}: 공개 모델 표")
ax.set_xticks(range(1, 6), [f"모델 {i}" for i in range(1, 6)])
ax.set_title("두 화면의 10년 연평균은 같은 숫자인가")
ax.set_xlabel("공개 모델 (사이트 표시값으로 계산)")
ax.set_ylabel("연 %")
ax.legend(frameon=False, fontsize=7.8, ncol=2)
ax.grid(alpha=0.3)
save(fig, 5)

# 그림 15-6 신호를 따랐을 때(가상 역사, 모델 5)
trend = c.run_path(X, c.MODELS["M5"][1], trend=True)
vp = np.cumprod(1 + np.array(plain["M5"]))
vt = np.cumprod(1 + np.array(trend))
t = 2001 + np.arange(len(vp)) / 12
fig, ax = plt.subplots(figsize=(6.4, 3.7))
for nm, a, b in c.CRISES:
    ax.axvspan(2001 + a / 12, 2001 + (b + 1) / 12, color=OCHRE, alpha=0.18)
ax.plot(t, vp, color=BLUE, lw=1.6, label="기본(고정 비중)")
ax.plot(t, vt, color=OCHRE, lw=1.4, ls="--", label="신호를 따랐을 때")
ax.set_yscale("log")
ax.set_title("모델 5의 가상 역사: 고정 비중과 10개월선")
ax.set_xlabel("연도 (황토 띠 = 위기 3개 구간)")
ax.set_ylabel("1원의 가치 (로그)")
ax.legend(frameon=False)
ax.grid(alpha=0.3)
save(fig, 6)
print("그림 6개 저장")
