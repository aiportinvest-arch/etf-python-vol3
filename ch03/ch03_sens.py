"""3장 민감도: 단기금리, 거친 해(40%) 빼기, 배수 L, 3배에 3분의 1만 담기, 난수 씨앗."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # -I 로 돌려도 ch03_try 를 찾게
import ch03_try as m


def row(label, r, L=3.0, rf=0.03, PL=None):
    P1 = m.one_x(r)
    PL = PL or m.lever(r, L=L, rf=rf)
    out = [label]
    for y in (1, 10):
        w = m.windows(P1, PL, y, L=L)
        out += [f"{w['above_Ltimes']:.1%}", f"{w['below_1x']:.1%}", f"{w['mdd90']:.1%}"]
    d, _ = m.drag(r, L=L, rf=rf)
    out += [f"{d['slope']:.3f}", f"{d['r2']:.3f}", f"{PL[-1] ** (1 / m.YEARS) - 1:+.1%}"]
    print(" | ".join(out))


HEAD = ("설정 | 1년: L배>지수 L배 | 1년: <1배 | 1년: -90% | 10년: L배>지수 L배 | 10년: <1배 | 10년: -90% "
        "| 끌림 기울기 | 결정계수 | 40년 연수익(L배)")
r, yvol = m.make_days()

print("[가] 단기금리를 바꾼다(L=3, 씨앗 3)")
print(HEAD)
for rf in (0.0, 0.03, 0.05):
    row(f"금리 {rf:.0%}", r, rf=rf)
print()

print("[나] 해마다 뽑는 변동성 목록에서 40%를 뺀다(같은 씨앗)")
print(HEAD)
row("40% 포함", r)
r2, yv2 = m.make_days(vols=m.VOLS[:-1])
print(f"(40%를 뺀 목록에서 뽑힌 해: " + ", ".join(f"{v:.0%} {yv2.count(v)}년" for v in m.VOLS[:-1]) + ")")
row("40% 뺌", r2)
print()

print("[다] 배수 L을 바꾼다(금리 3%). L=-3은 '지수의 -3배' 비교가 뜻이 다르므로 끌림과 낙폭만 본다")
print(HEAD)
for L in (2.0, 3.0, -3.0):
    row(f"L={L:g}", r, L=L)
print()

print("[라] 3배에 3분의 1만 담고 나머지는 단기금리(한 달마다 다시 맞춤) vs 지수 1배")
PL3 = m.lever(r)
mix, v = [1.0], 1.0
a, b = v / 3, 2 * v / 3
for t in range(len(r)):
    if t % 21 == 0:
        a, b = v / 3, 2 * v / 3
    a *= PL3[t + 1] / PL3[t] if PL3[t] > 0 else 0.0
    b *= 1 + m.RF / m.D
    v = a + b
    mix.append(v)
P1 = m.one_x(r)
print("보유 | 1배 연수익 중앙값 | 혼합 연수익 중앙값 | 혼합이 1배에 못 미친 비율 | 혼합 -90% 낙폭 | 3배 -90% 낙폭")
for y in (1, 5, 10):
    w1 = m.windows(P1, mix, y, L=1.0)
    w3 = m.windows(P1, PL3, y)
    print(f"{y}년 | {w1['c1_med']:.1%} | {w1['cL_med']:.1%} | {w1['below_1x']:.1%} | {w1['mdd90']:.1%} | {w3['mdd90']:.1%}")
print(f"40년 연수익: 1배 {P1[-1] ** (1 / m.YEARS) - 1:.1%}, 혼합 {mix[-1] ** (1 / m.YEARS) - 1:.1%}, 3배 {PL3[-1] ** (1 / m.YEARS) - 1:.1%}")
print()

print("[마] 같은 설정, 난수 씨앗만 바꾼다(L=3, 금리 3%)")
print(HEAD)
for seed in (3, 4, 5, 6, 7):
    rs, ys = m.make_days(seed=seed)
    row(f"씨앗 {seed} (40%인 해 {ys.count(0.40)}개)", rs)
