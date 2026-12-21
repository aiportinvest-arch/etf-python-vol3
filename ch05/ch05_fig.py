"""5장 그림: ch05_try.py 의 함수와 가상 자료로 그림 5개를 그린다."""
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ch05_try as m

FONT = "fonts/"
for w in ("400", "700"):
    font_manager.fontManager.addfont(FONT + f"NotoSansKR-{w}.ttf")
plt.rcParams.update({"font.family": "Noto Sans KR", "font.size": 11, "axes.titlesize": 13.5,
                     "axes.titleweight": "bold", "axes.unicode_minus": False, "savefig.dpi": 300})
BLUE, GRAY, RED, GREEN, OCHRE = "#1f4e9c", "#6b7280", "#c0392b", "#2e8b57", "#b8860b"
OUT = os.path.join(HERE, "..", "figs")
KEYS = ["pre", "A", "B", "C", "D"]
NAMES = ["세전", "A 미국상장", "B 국내상장", "C ISA", "D 연금저축"]
COLS = [GRAY, OCHRE, BLUE, GREEN, RED]


def save(fig, n):
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, f"ch05_{n}.png"))
    plt.close(fig)


# 그림 5-1: 네 그릇의 세후 배수 분포, 50만 원과 100만 원
fig, axes = plt.subplots(1, 2, figsize=(6.4, 3.9), sharey=True)
for ax, C in zip(axes, (500_000, 1_000_000)):
    res = m.all_windows(C)
    bp = ax.boxplot([res[k] for k in KEYS], widths=0.6, patch_artist=True, showfliers=False)
    for patch, c in zip(bp["boxes"], COLS):
        patch.set_facecolor(c); patch.set_alpha(0.75)
    for med_line in bp["medians"]:
        med_line.set_color("black")
    ax.set_xticks(range(1, 6), ["세전", "A", "B", "C", "D"])
    ax.set_title(f"매달 {C // 10_000}만 원", fontsize=12)
    ax.set_xlabel("그릇")
axes[0].set_ylabel("20년 세후 배수(평가액/납입액)")
fig.suptitle("같은 지수, 다른 그릇: 시작 달 301개의 분포", fontweight="bold", fontsize=13.5)
save(fig, 1)

# 그림 5-2: B(보수 0.10%) 대비 차이. 그릇 차이와 보수 차이를 같은 축에
base = m.all_windows(500_000)
b = m.med(base["B"])
items = [("D 연금저축", m.med(base["D"]) - b, RED), ("C ISA", m.med(base["C"]) - b, GREEN),
         ("A 미국상장", m.med(base["A"]) - b, OCHRE)]
for fee in (0.0005, 0.003, 0.005):
    items.append((f"B 보수 {fee:.2%}", m.med(m.all_windows(500_000, fee=fee)["B"]) - b, BLUE))
items.append(("B 한 번에 매도", m.med(m.all_windows(500_000, one_shot=True)["B"]) - b, GRAY))
fig, ax = plt.subplots(figsize=(6.4, 3.8))
ys = np.arange(len(items))[::-1]
ax.barh(ys, [v for _, v, _ in items], color=[c for _, _, c in items])
for y, (_, v, _) in zip(ys, items):
    ax.text(v + (0.008 if v >= 0 else -0.008), y, f"{v:+.2f}", va="center", ha="left" if v >= 0 else "right", fontsize=9)
ax.set_yticks(ys, [n for n, _, _ in items])
ax.axvline(0, color="black", lw=0.8)
ax.set_xlim(-0.3, 0.4)
ax.set_xlabel("세후 배수 중앙값의 차이(B 보수 0.10% 기준)")
ax.set_title("계좌 하나의 차이가 보수 차이보다 크다")
save(fig, 2)

# 그림 5-3: 첫 창의 세전 평가액에서 세후까지(만 원)
pr, cal = m.make_returns()
dv = [m.DIV_YIELD / 12] * m.N_MONTHS
o, tax, refunds, acc = m.run_window(pr[:m.WIN], dv[:m.WIN], cal[:m.WIN], 500_000)
a, ta = m.run_window_A(pr[:m.WIN], dv[:m.WIN], 500_000)
after = [o["pre"], a, o["B"], o["C"], o["D"]]
taxes = [0, ta, tax["B"], tax["C"], tax["D"]]
fig, ax = plt.subplots(figsize=(6.4, 3.8))
x = np.arange(5)
ax.bar(x, np.array(after) / 1e4, color=COLS, alpha=0.85, label="세후 평가액")
ax.bar(x, np.array(taxes) / 1e4, bottom=np.array(after) / 1e4, color="white", edgecolor=RED, hatch="///", label="끝에서 낸 세금")
ax.axhline(o["pre"] / 1e4, color=GRAY, ls="--", lw=1)
ax.axhline(500_000 * m.WIN / 1e4, color="black", lw=0.8)
ax.text(4.45, 500_000 * m.WIN / 1e4 + 200, "납입 1억 2천만", ha="right", fontsize=9)
ax.set_xticks(x, NAMES, fontsize=9.5)
ax.set_ylim(10000, 22500)
ax.set_ylabel("만 원")
ax.set_title("첫 창(1981-05 시작): 세후 평가액과 끝의 세금")
ax.legend(frameon=False, fontsize=9, loc="upper left")
save(fig, 3)

# 그림 5-4: 납입액이 커지면 연금 한도가 먼저 찬다
Cs = [300_000, 500_000, 750_000, 1_000_000, 1_250_000, 1_500_000]
dd, cc, aa = [], [], []
for C in Cs:
    r = m.all_windows(C)
    bb = m.med(r["B"])
    dd.append(m.med(r["D"]) - bb); cc.append(m.med(r["C"]) - bb); aa.append(m.med(r["A"]) - bb)
fig, ax = plt.subplots(figsize=(6.4, 3.6))
xs = [c / 10_000 for c in Cs]
ax.plot(xs, dd, "o-", color=RED, label="D 연금저축 - B")
ax.plot(xs, cc, "s-", color=GREEN, label="C ISA - B")
ax.plot(xs, aa, "^-", color=OCHRE, label="A 미국상장 - B")
ax.axvline(75, color=GRAY, ls=":", lw=1)
ax.text(76, 0.2, "연 900만 원\n공제 한도", fontsize=9, color=GRAY)
ax.axhline(0, color="black", lw=0.8)
ax.set_xlabel("매달 납입액(만 원)")
ax.set_ylabel("세후 배수 중앙값 차이")
ax.set_title("납입액별 그릇 차이(B 기준)")
ax.legend(frameon=False, fontsize=9, loc="center right")
save(fig, 4)

# 그림 5-5: 가상 괴리율 계열
pm = np.array(m.make_premium()) * 100
fig, ax = plt.subplots(figsize=(6.4, 3.3))
ax.plot(range(len(pm)), pm, color=BLUE, lw=0.7)
ax.axhline(0, color="black", lw=0.8)
ma = np.abs(pm).mean()
ax.axhline(ma, color=RED, ls="--", lw=1, label=f"절댓값 평균 {ma:.2f}%")
ax.axhline(-ma, color=RED, ls="--", lw=1)
ax.set_xlabel("개월(가상)")
ax.set_ylabel("괴리율(%)")
ax.set_title("시장가와 NAV의 차이(괴리율), 가상 계열")
ax.legend(frameon=False, fontsize=9, loc="upper right")
save(fig, 5)
print("그림 5개 저장")
