"""10장 그림: ch10_try.py 의 함수로 같은 가상 자료를 그린다."""
import os
import sys
import statistics

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ch10_try as c  # noqa: E402

FONT = "fonts/"
for w in ("400", "700"):
    font_manager.fontManager.addfont(FONT + f"NotoSansKR-{w}.ttf")
plt.rcParams.update({"font.family": "Noto Sans KR", "font.size": 11, "axes.titlesize": 13.5, "axes.titleweight": "bold",
                     "axes.unicode_minus": False, "figure.dpi": 100})
BLUE, GRAY, RED, GREEN, OCHRE = "#1f4e9c", "#6b7280", "#c0392b", "#2e8b57", "#b8860b"
OUT = os.path.join(HERE, "..", "figs")


def save(fig, n):
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, f"ch10_{n}.png"), dpi=300)
    plt.close(fig)


H = c.make_history(10)
runs = {k: c.simulate(H, k) for k in ("core", "conviction", "evidence")}

# 그림 10-1 1달러 가치
fig, ax = plt.subplots(figsize=(6.4, 3.8))
for k, col, lab in (("core", GRAY, "코어만"), ("conviction", RED, "확신 배분"), ("evidence", BLUE, "증거 배분")):
    v = np.cumprod(1 + np.array(runs[k][0]))
    ax.plot(np.arange(1, len(v) + 1) / 12, v, color=col, lw=1.6, label=lab, ls=(0, (3, 2)) if k == "core" else "-", zorder=3 if k == "core" else 2)
ax.set_yscale("log")
ax.set_title("1달러의 가치 (가상 자료, 씨앗 10)")
ax.set_xlabel("평가 시작 뒤 햇수")
ax.set_ylabel("가치 (달러, 로그)")
ax.legend(frameon=False)
ax.grid(alpha=0.3)
save(fig, 1)

# 그림 10-2 해마다 위성 비중
cols = [OCHRE, RED, GREEN, BLUE]
names = ["커버드콜", "3배", "승자 산업", "모멘텀"]
fig, axs = plt.subplots(1, 2, figsize=(6.4, 3.4), sharey=True)
for ax, k, ttl in ((axs[0], "conviction", "확신 배분"), (axs[1], "evidence", "증거 배분")):
    P = np.array(runs[k][2]) * 100
    x = np.arange(len(P))
    bottom = np.zeros(len(P))
    for j in range(4):
        ax.bar(x, P[:, j], bottom=bottom, color=cols[j], width=0.85, label=names[j])
        bottom += P[:, j]
    ax.set_title(ttl)
    ax.set_xlabel("해(평가 시작 뒤)")
    ax.grid(axis="y", alpha=0.3)
axs[0].set_ylabel("위성 비중 (%)")
axs[1].legend(frameon=False, fontsize=9, loc="upper right")
fig.suptitle("해마다 위성에 들어간 비중 (가상 자료, 씨앗 10)", fontsize=13.5, fontweight="bold")
save(fig, 2)

# 그림 10-3 20개 역사에서 코어 대비 CE(γ=8) 차이
d_conv, d_ev = [], []
for sd in c.SEEDS:
    Hs = c.make_history(sd)
    cm = [0.7 * a + 0.3 * b for a, b in zip(Hs["core_eq"][c.WARM:], Hs["core_bd"][c.WARM:])]
    base = c.stats(c.simulate(Hs, "core")[0], cm)["ce8"]
    d_conv.append((c.stats(c.simulate(Hs, "conviction")[0], cm)["ce8"] - base) * 100)
    d_ev.append((c.stats(c.simulate(Hs, "evidence")[0], cm)["ce8"] - base) * 100)
fig, ax = plt.subplots(figsize=(6.4, 3.4))
seeds = list(c.SEEDS)
ax.scatter(seeds, d_conv, color=RED, label="확신 − 코어", zorder=3)
ax.scatter(seeds, d_ev, color=BLUE, label="증거 − 코어", zorder=3)
ax.axhline(0, color=GRAY, lw=1)
ax.set_title("코어 대비 확실성등가(γ=8) 차이, 20개 역사")
ax.set_xlabel("난수 씨앗(역사 번호)")
ax.set_ylabel("차이 (연 %p)")
ax.legend(frameon=False)
ax.grid(alpha=0.3)
save(fig, 3)

# 그림 10-4 확신 비중을 줄일 때
ws = [0.30, 0.20, 0.10, 0.05, 0.0]
mdd, ce8 = [], []
for w in ws:
    m1, m2 = [], []
    for sd in c.SEEDS:
        Hs = c.make_history(sd)
        cm = [0.7 * a + 0.3 * b for a, b in zip(Hs["core_eq"][c.WARM:], Hs["core_bd"][c.WARM:])]
        s = c.stats(c.simulate(Hs, "conviction", conv_w=w)[0], cm)
        m1.append(s["mdd"]); m2.append(s["ce8"])
    mdd.append(statistics.mean(m1) * 100); ce8.append(statistics.mean(m2) * 100)
fig, ax = plt.subplots(figsize=(6.4, 3.4))
xs = [w * 100 for w in ws]
ax.plot(xs, mdd, "o-", color=RED, label="최대 낙폭 평균")
ax.plot(xs, ce8, "s-", color=BLUE, label="CE(γ=8) 평균")
ax.axhline(0, color=GRAY, lw=0.8)
ax.set_title("확신 배분의 크기를 줄이면 (20개 역사 평균)")
ax.set_xlabel("1등 위성에 주는 비중 (%)")
ax.set_ylabel("연 % / 낙폭 %")
ax.legend(frameon=False)
ax.grid(alpha=0.3)
save(fig, 4)

# 그림 10-5 결정 때마다 잰 t값의 분포와 단계
ts = []
for sd in c.SEEDS:
    Hs = c.make_history(sd)
    cm = [0.7 * a + 0.3 * b for a, b in zip(Hs["core_eq"], Hs["core_bd"])]
    for t in range(c.WARM, len(cm), 12):
        for s in c.SATS:
            ts.append(c.tstat([Hs[s][k] - cm[k] for k in range(t - 60, t)]))
fig, ax = plt.subplots(figsize=(6.4, 3.4))
ax.hist(ts, bins=np.arange(-4, 4.01, 0.25), color=GRAY, alpha=0.8)
for th, lab in ((1, "1/3"), (2, "2/3"), (3, "1단계")):
    ax.axvline(th, color=RED, ls="--", lw=1)
    ax.text(th + 0.05, ax.get_ylim()[1] * 0.9, lab, color=RED, fontsize=9)
share = sum(t >= 1 for t in ts) / len(ts)
ax.set_title(f"결정 때마다 잰 60달 t값 (1 이상 {share:.0%})")
ax.set_xlabel("위성 − 코어의 t값")
ax.set_ylabel("결정 횟수")
ax.grid(alpha=0.3)
save(fig, 5)
print("t>=1 비율", round(share, 3), "t>=2", round(sum(t >= 2 for t in ts) / len(ts), 3), "t>=3", round(sum(t >= 3 for t in ts) / len(ts), 4), "n", len(ts))
print("d_conv", [round(x, 2) for x in d_conv])
print("d_ev", [round(x, 2) for x in d_ev])
print("w", ws, "mdd", [round(x, 1) for x in mdd], "ce8", [round(x, 2) for x in ce8])
