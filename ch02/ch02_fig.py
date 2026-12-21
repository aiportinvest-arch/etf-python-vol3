"""2장 그림: ch02_try 의 함수를 불러 같은 가상 자료로 그린다."""
import math
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ch02_try as m

FONT = "fonts"
for w in (400, 700):
    font_manager.fontManager.addfont(f"{FONT}/NotoSansKR-{w}.ttf")
plt.rcParams.update({"font.family": "Noto Sans KR", "font.size": 11, "axes.titlesize": 13.5,
                     "axes.titleweight": "bold", "axes.unicode_minus": False})
BLUE, GRAY, RED, GREEN, OCHRE = "#1f4e9c", "#6b7280", "#c0392b", "#2e8b57", "#b8860b"
OUT = os.path.join(HERE, "..", "figs")


def save(fig, name):
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, name), dpi=300)
    plt.close(fig)


S, vol, vix = m.make_market()
cal, oos, k_star = m.calibrate(S, vol, vix)

# 그림 2-1: 만기 손익 구조
s1 = np.linspace(85, 115, 200)
fig, ax = plt.subplots(figsize=(6.4, 3.6))
ax.plot(s1 - 100, s1 - 100, color=GRAY, lw=1.4, ls="--", label="지수만 보유")
for mm, col in ((0.0, BLUE), (0.02, OCHRE)):
    K = 100 * (1 + mm)
    prem = m.bs_call(100, K, 1 / 12, math.log1p(m.RF), m.Q, 0.16)
    ax.plot(s1 - 100, s1 - 100 + prem - np.maximum(s1 - K, 0), color=col, lw=1.8,
            label=f"커버드콜 {mm:.0%} 외가격 (프리미엄 {prem:.2f})")
ax.axhline(0, color="black", lw=0.6); ax.axvline(0, color="black", lw=0.6)
ax.set_title("한 달 만기의 손익 구조 (가상 예, 변동성 16%)")
ax.set_xlabel("한 달 뒤 지수 변화 (처음 100 기준)"); ax.set_ylabel("손익 (배당 제외)")
ax.legend(fontsize=8.5, loc="upper left")
save(fig, "ch02_1.png")

# 그림 2-2: VIX 부풀림 배수의 시기별 변화
ratio = np.array(vix) / np.array(vol)
fig, ax = plt.subplots(figsize=(6.4, 3.3))
ax.plot(ratio, color=GRAY, lw=0.8, label="가상 VIX ÷ 진짜 변동성")
ax.plot([1.25 + m.AMP * math.sin(t / 70) for t in range(m.T)], color=BLUE, lw=2, label="부풀림의 느린 성분")
ax.axvline(m.CAL, color=RED, ls="--", lw=1.2)
ax.text(m.CAL + 5, ratio.max() * 0.99, "보정 | 검증", color=RED, fontsize=9, va="top")
ax.set_title("VIX는 시기마다 다르게 부풀려졌다 (가상 자료)")
ax.set_xlabel("달 번호"); ax.set_ylabel("부풀림 배수")
ax.legend(fontsize=8.5, loc="lower left")
save(fig, "ch02_2.png")

# 그림 2-3: k 격자의 보정·검증 차이
ks = m.GRID_K
fig, ax = plt.subplots(figsize=(6.4, 3.5))
ax.axhspan(-1.5, 1.5, color=GREEN, alpha=0.12, label="통과 기준 ±1.5%p")
ax.plot(ks, [cal[k] * 100 for k in ks], color=BLUE, marker="o", label="보정 구간(앞 143달)")
ax.plot(ks, [oos[k] * 100 for k in ks], color=RED, marker="s", label="검증 구간(나머지 297달)")
ax.axvline(k_star, color=OCHRE, ls="--", lw=1.2)
ax.text(k_star + 0.005, 6, f"k* = {k_star:.2f}", color=OCHRE, fontsize=9)
ax.axhline(0, color="black", lw=0.6)
ax.set_title("k를 보정 구간에서 고르면 검증에서 빗나간다 (가상 자료)")
ax.set_xlabel("변동성 배수 k"); ax.set_ylabel("합성 − 실제 (연, %p)")
ax.legend(fontsize=8.5, loc="lower right")
save(fig, "ch02_3.png")

# 그림 2-4: 지수와 커버드콜의 월 수익률
rows = m.simulate(S, vix, 0.0, 1.0, skew=k_star)
x = np.array([o["r_idx"] for o in rows]) * 100
y = np.array([o["r_cc"] for o in rows]) * 100
fig, ax = plt.subplots(figsize=(6.4, 4.0))
ax.scatter(x, y, s=7, color=BLUE, alpha=0.55, label="달마다 (440달)")
lim = [x.min() - 1, x.max() + 1]
ax.plot(lim, lim, color=GRAY, ls="--", lw=1, label="대각선(지수와 같음)")
ax.axhline(0, color="black", lw=0.5); ax.axvline(0, color="black", lw=0.5)
ax.set_title("지수와 등가격 커버드콜의 월 수익률 (가상 자료)")
ax.set_xlabel("지수 월 총수익 (%)"); ax.set_ylabel("커버드콜 월 총수익 (%)")
ax.legend(fontsize=8.5, loc="upper left")
save(fig, "ch02_4.png")

# 그림 2-5: 아홉 변형의 분배율과 총수익
fig, ax = plt.subplots(figsize=(6.4, 3.8))
idx = m.cagr([o["r_idx"] for o in rows]) * 100
for mm, col in ((0.0, BLUE), (0.02, OCHRE), (0.05, GREEN)):
    for c, mk in ((1.0, "o"), (0.5, "s"), (0.3, "^")):
        rr = m.simulate(S, vix, mm, c, skew=k_star)
        d = sum(o["dist"] for o in rr) / len(rr) * 1200
        g = m.cagr([o["r_cc"] for o in rr]) * 100
        ax.scatter(d, g, color=col, marker=mk, s=45)
        lab = f"{mm:.0%}/{c:.0%}"
        off = (5, -13) if lab in ("2%/50%", "5%/50%") else ((-52, -14) if lab == "5%/100%" else (5, 3))
        ax.annotate(lab, (d, g), textcoords="offset points", xytext=off, fontsize=8)
ax.axhline(idx, color=RED, ls="--", lw=1.2, label=f"지수 총수익 {idx:.1f}%")
ax.set_title("분배율이 높을수록 총수익은 낮다 (가상 자료)")
ax.set_xlabel("분배율 (연, %, 전부 내줌)"); ax.set_ylabel("총수익 (연, %)")
ax.legend(fontsize=8.5, loc="upper right")
ax.text(0.02, 0.04, "점 이름: 외가격 정도 / 덮는 비율", transform=ax.transAxes, fontsize=8.5, color=GRAY)
save(fig, "ch02_5.png")

# 그림 2-6: 은퇴 세 사람의 실질 원금 경로 (중앙 시작 창)
capped = m.with_policy(rows, "capped")
starts = list(range(0, m.T - 240 + 1, 12))
res = sorted((m.retirement(capped, s)[0], s) for s in starts)
s0 = res[len(res) // 2][1]
a = b = c = 1.0
pa, pb, pc = [1.0], [1.0], [1.0]
for i, t in enumerate(range(s0, s0 + 240)):
    o = capped[t]
    pay = a * o["dist"]
    a *= 1 + o["r_price"]
    b = max(b * (1 + o["r_idx"]) - pay, 0.0)
    c = max(c * (1 + o["r_idx"]) - 0.04 / 12, 0.0)
    real = 1.025 ** (-(i + 1) / 12)
    pa.append(a * real); pb.append(b * real); pc.append(c * real)
fig, ax = plt.subplots(figsize=(6.4, 3.6))
ax.plot(pa, color=RED, lw=1.6, label="A 커버드콜 분배금 사용")
ax.plot(pb, color=BLUE, lw=1.6, label="B 지수를 팔아 A와 같은 돈")
ax.plot(pc, color=GREEN, lw=1.6, label="C 지수에서 처음 원금의 4%")
ax.set_title(f"은퇴 20년의 실질 원금 (가상 자료, 시작 {s0}번 달)")
ax.set_xlabel("인출 개월"); ax.set_ylabel("실질 원금 (처음 = 1)")
ax.legend(fontsize=8.5, loc="lower left")
save(fig, "ch02_6.png")
print("ok", s0)
