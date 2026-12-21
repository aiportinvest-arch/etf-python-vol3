"""15장 민감도: 적립 비율, 블록 길이, 경로 수, 기간을 바꿔 10/50/90% 범위가 어떻게 움직이나.

ch15_try.py 의 함수를 그대로 쓴다(같은 가상 역사, 같은 씨앗).
실행: python ch15_sens.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ch15_try as c  # noqa: E402

X = c.make_history()


def row(fin, paid):
    q = [c.pct(fin, p) * 10000 for p in (10, 50, 90)]
    below = sum(v < paid for v in fin) / len(fin) * 100
    return q, below


print("[A] 매월 적립 비율 (10년, 블록 12, 경로 2000)")
print("  적립   모델        10%          50%          90%    넣은 돈   적게 끝남")
for cb in (0.0, 0.005, 0.01, 0.02):
    res = c.range10(X, contrib=cb, keys=["M2", "M5"])
    paid = 1 + cb * 120
    for k in ("M2", "M5"):
        q, b = row(res[k], paid)
        print(f"  {cb*100:3.1f}%  {k}   {c.won(q[0]):>11} {c.won(q[1]):>11} {c.won(q[2]):>11}  {c.won(paid*10000):>9}  {b:5.1f}%")

print()
print("[B] 평균 블록 길이 (10년, 적립 1%, 경로 2000) — 1달이면 달마다 따로 뽑는 것과 같다")
print("  블록   모델        10%          50%          90%    90%÷10%   적게 끝남")
for bl in (1, 3, 12, 36):
    res = c.range10(X, block=bl, keys=["M2", "M5"])
    for k in ("M2", "M5"):
        q, b = row(res[k], 2.2)
        print(f"  {bl:>3}달  {k}   {c.won(q[0]):>11} {c.won(q[1]):>11} {c.won(q[2]):>11}   {q[2]/q[0]:.2f}배   {b:5.1f}%")

print()
print("[C] 경로 수와 씨앗 (M5, 10년, 적립 1%) — 숫자가 얼마나 흔들리나")
print("  경로   씨앗+       10%          50%          90%")
for n in (500, 2000, 8000):
    for sd in (0, 1, 2):
        res = c.range10(X, n=n, seed=c.SEED + 100 * sd, keys=["M5"])
        q, _ = row(res["M5"], 2.2)
        print(f"  {n:>5}  {sd:>3}   {c.won(q[0]):>11} {c.won(q[1]):>11} {c.won(q[2]):>11}")

print()
print("[D] 기간 (적립 1%, 블록 12, 경로 1000): 처음 금액 대비 배수, 괄호는 사이트 3D 표의 같은 칸")
SITE3D = {"M2": {5: (1.891, 2.118, 2.357), 10: (3.168, 3.679, 4.247), 20: (7.274, 8.949, 10.949)},
          "M5": {5: (1.813, 2.469, 3.374), 10: (3.275, 4.898, 7.543), 20: (8.922, 15.890, 29.622)}}
for yrs in (5, 10, 20):
    res = c.range10(X, n=1000, years=yrs, keys=["M2", "M5"])
    for k in ("M2", "M5"):
        q = [c.pct(res[k], p) for p in (10, 50, 90)]
        s = SITE3D[k][yrs]
        print(f"  {yrs:>2}년 {k}  " + "  ".join(f"{a:6.2f}배({b:.2f})" for a, b in zip(q, s)))

print()
print("[E] 판정에 원화 표본 최대낙폭만 썼다면 (reason 의 '더 깊은 쪽'을 원화 값으로 바꿈)")
deep_both = dict(c.SITE_MDD)
c.SITE_MDD = {m: (v[0], v[0]) for m, v in deep_both.items()}
for v in (-10, -20, -35, -50):
    head, _, rg = c.reason(v)
    print(f"  골짜기 {c.fmt(v, 0)}%  원화만: 범위 {rg[0]}~{rg[1]}  ({head})")
c.SITE_MDD = deep_both
for v in (-10, -20, -35, -50):
    head, _, rg = c.reason(v)
    print(f"  골짜기 {c.fmt(v, 0)}%  더 깊은 쪽: 범위 {rg[0]}~{rg[1]}")
