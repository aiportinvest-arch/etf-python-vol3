"""16장 그림: ch16_try.py 의 함수로 가상 자료를 그리고, 사이트 표시값을 함께 놓는다."""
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
import ch16_try as d  # noqa: E402

c = d.c
FONT = "fonts/"
for w in ("400", "700"):
    font_manager.fontManager.addfont(FONT + f"NotoSansKR-{w}.ttf")
plt.rcParams.update({"font.family": "Noto Sans KR", "font.size": 11, "axes.titlesize": 13.5, "axes.titleweight": "bold",
                     "axes.unicode_minus": False, "figure.dpi": 100})
BLUE, GRAY, RED, GREEN, OCHRE = "#1f4e9c", "#6b7280", "#c0392b", "#2e8b57", "#b8860b"
OUT = os.path.join(HERE, "..", "figs")
MCOL = [GREEN, BLUE, OCHRE, RED, "#6a3d9a"]


def save(fig, n):
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, f"ch16_{n}.png"), dpi=300)
    plt.close(fig)


X = c.make_history()

# 그림 16-1 모델 2, 10년 적립 뒤 연 4% 인출: 해마다의 10/50/90%(가상)
rng = random.Random(c.SEED + 7)
idx = c.boot_index(400, 360, 12, rng)
qs = [[1.0, 1.0, 1.0]]
for y in range(1, 31):
    fin = [d.draw_path(X, p, c.MODELS["M2"][1], 0.04, start=10, horizon=y)[0] for p in idx]
    qs.append([c.pct(fin, q) for q in (10, 50, 90)])
qs = np.array(qs)
yrs = np.arange(31)
fig, ax = plt.subplots(figsize=(6.4, 3.9))
ax.fill_between(yrs, qs[:, 0], qs[:, 2], color=BLUE, alpha=0.15, label="10~90% (가상)")
ax.plot(yrs, qs[:, 1], color=BLUE, lw=2, label="가운데 (가상)")
ax.axvline(10, color=GRAY, ls=":", lw=1)
ax.text(10.3, qs[:, 2].max() * 0.95, "꺼내기 시작", fontsize=9, color=GRAY)
s = d.SITE_DRAW_M2[0.04]
ax.scatter([30.4, 30.4], [s[1] / 10000, s[2] / 10000], marker="D", color=RED, zorder=5, label="사이트 30년 10%·50%")
ax.set_title("모델 2: 10년 적립 뒤 해마다 4%씩 꺼내면")
ax.set_xlabel("햇수")
ax.set_ylabel("잔고 (억 원, 처음 1억)")
ax.legend(frameon=False, loc="upper left", fontsize=9)
ax.grid(alpha=0.3)
save(fig, 1)

# 그림 16-2 바닥날 확률: 인출 비율 × 시작 햇수(가상)
rates = [0.03, 0.04, 0.05, 0.06, 0.07, 0.08]
fig, axs = plt.subplots(1, 2, figsize=(6.4, 3.4), sharey=True)
for ax, k in zip(axs, ("M2", "M5")):
    for start, col in ((5, RED), (10, BLUE), (20, GREEN)):
        t = d.draw_table(X, [k], rates, start=start, horizon=30, n=400)
        ax.plot([r * 100 for r in rates], [t[(k, r)][0] for r in rates], marker="o", color=col, label=f"{start}년 뒤 시작")
    ax.set_title(f"모델 {k[1]}")
    ax.set_xlabel("해마다 꺼내는 비율 (%)")
    ax.grid(alpha=0.3)
axs[0].set_ylabel("30년 안에 바닥날 확률 (%)")
axs[0].legend(frameon=False, fontsize=9)
fig.suptitle("인출 비율과 시작 시점 (가상 자료)", fontsize=13.5, fontweight="bold")
save(fig, 2)

# 그림 16-3 두 사람 공통 범위 4×4
vs = [-10, -20, -35, -50]
fig, ax = plt.subplots(figsize=(6.4, 4.4))
M = np.zeros((4, 4))
for i, v1 in enumerate(vs):
    for j, v2 in enumerate(vs):
        lo, hi = d.common(d.rng_of(v1), d.rng_of(v2))
        M[i, j] = hi
        ax.text(j, i, f"모델 {lo}" if lo == hi else f"모델 {lo}~{hi}", ha="center", va="center", fontsize=10,
                color="white" if hi >= 3 else "black")
ax.imshow(M, cmap="Blues", vmin=0, vmax=4.6)
ax.set_xticks(range(4), [f"{v}%" for v in vs])
ax.set_yticks(range(4), [f"{v}% ({d.rng_of(v)[0]}~{d.rng_of(v)[1]})" for v in vs])
ax.set_xlabel("함께 답한 분의 골짜기")
ax.set_ylabel("본인의 골짜기 (본인 범위)")
ax.set_title("두 분 공통 범위: 위 끝·아래 끝 모두 낮은 쪽")
save(fig, 3)

# 그림 16-4 3D 격자를 옆에서: 가운데 배수와 칸 사이 보간
fig, ax = plt.subplots(figsize=(6.4, 4.0))
fine = np.linspace(0, 40, 161)
for m, col in zip(c.KEYS5, MCOL):
    g = d.grid_mult(m, 1)
    ax.plot(fine, [d.interp(m, 1, y) for y in fine], color=col, lw=1.6, label=f"모델 {m[1]}")
    ax.scatter(d.KNOTS, g, color=col, s=16, zorder=5)
ax.plot(fine, [d.interp("M2", 1, y, log=True) for y in fine], color=BLUE, lw=1, ls=":", label="모델 2 로그 보간")
ax.set_yscale("log")
ax.set_title("3D 곡면의 가운데(50%) 줄: 칸과 직선 보간")
ax.set_xlabel("기간 (년, 점 = 사이트 3D 표의 칸)")
ax.set_ylabel("처음 금액의 몇 배 (로그)")
ax.legend(frameon=False, fontsize=8.5, ncol=2)
ax.grid(alpha=0.3, which="both")
save(fig, 4)

# 그림 16-5 한국어·영어 화면: 모델 2 10년 배수
ko = [v / 10000 for v in d.SITE_3D["M2"][10]]
en = [v / 100000 for v in d.SITE_EN["M2"]]
fig, ax = plt.subplots(figsize=(6.4, 3.4))
x = np.arange(3)
ax.bar(x - 0.18, ko, width=0.34, color=BLUE, label="한국어 화면 (원화, 2001~)")
ax.bar(x + 0.18, en, width=0.34, color=OCHRE, label="영어 화면 (달러, 1990~)")
for i in range(3):
    ax.text(i - 0.18, ko[i] + 0.05, f"{ko[i]:.2f}", ha="center", fontsize=9)
    ax.text(i + 0.18, en[i] + 0.05, f"{en[i]:.2f}", ha="center", fontsize=9)
ax.set_xticks(x, ["10%", "50%", "90%"])
ax.set_ylim(0, 5.2)
ax.set_title("같은 모델 2, 다른 자료: 10년 뒤 배수")
ax.set_xlabel("범위 (사이트 표시값)")
ax.set_ylabel("처음 금액의 몇 배")
ax.legend(frameon=False, fontsize=9, loc="upper left")
ax.grid(axis="y", alpha=0.3)
save(fig, 5)

# 그림 16-6 연 4% 인출 30년 뒤 모델별: 사이트와 가상
t4 = d.draw_table(X, c.KEYS5, (0.04,), n=1000)
fig, ax = plt.subplots(figsize=(6.4, 3.6))
x = np.arange(5)
ax.bar(x - 0.2, [d.SITE_DRAW_4[k][2] / 10000 for k in c.KEYS5], width=0.38, color=BLUE, label="사이트 가운데")
ax.bar(x + 0.2, [t4[(k, 0.04)][2] / 10000 for k in c.KEYS5], width=0.38, color=GRAY, label="가상 재현 가운데")
ax.scatter(x - 0.2, [d.SITE_DRAW_4[k][1] / 10000 for k in c.KEYS5], color=RED, marker="_", s=300, lw=2, label="하위 10% (사이트)", zorder=5)
ax.scatter(x + 0.2, [t4[(k, 0.04)][1] / 10000 for k in c.KEYS5], color="black", marker="_", s=300, lw=2, label="하위 10% (가상)", zorder=5)
ax.set_xticks(x, [f"모델 {i}" for i in range(1, 6)])
ax.set_title("연 4%로 꺼낼 때 30년 뒤 남은 돈")
ax.set_xlabel("공개 모델")
ax.set_ylabel("억 원 (처음 1억)")
ax.legend(frameon=False, fontsize=8.5)
ax.grid(axis="y", alpha=0.3)
save(fig, 6)
print("그림 6개 저장")
