"""16장 민감도: 인출 비율, 인출 시작 햇수, 물가만큼 인출액 올리기, 평가 햇수를 바꿔 본다.

ch16_try.py 의 draw_table 을 그대로 쓴다(같은 가상 역사). 경로는 600개로 줄였다.
실행: python ch16_sens.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ch16_try as d  # noqa: E402

c = d.c
X = c.make_history()
N = 600

RATES = (0.03, 0.04, 0.05, 0.06, 0.08)
print("[A] 인출 비율과 시작 햇수 (30년 뒤, 물가 반영 없음)")
print("    윗줄 = 바닥날 확률, 아랫줄 = 남은 돈 하위 10%(억 원)")
print("                  " + "".join(f"{r*100:>7.0f}%" for r in RATES))
for start in (5, 10, 20):
    t = d.draw_table(X, ["M2", "M5"], RATES, start=start, horizon=30, n=N)
    for k in ("M2", "M5"):
        print(f"  {start:>2}년 뒤 시작 {k} " + "".join(f"{t[(k, r)][0]:>7.1f}%" for r in RATES))
        print("                  " + "".join(f"{t[(k, r)][1] / 10000:>8.2f}" for r in RATES))

print()
print("[B] 인출액을 해마다 2.5%씩 올리면 (10년 뒤 시작)")
print("    평가·인상률·모델·비율  바닥날 확률  하위 10%  가운데 (억 원)")
for hz in (30, 40):
    for infl in (0.0, 0.025):
        t = d.draw_table(X, ["M2", "M5"], (0.04, 0.05), start=10, horizon=hz, n=N, infl=infl)
        for k in ("M2", "M5"):
            for r in (0.04, 0.05):
                ru, p10, p50 = t[(k, r)]
                print(f"  {hz}년 뒤 인상 {infl*100:3.1f}% {k} {r*100:.0f}%   {ru:6.1f}%  {p10 / 10000:8.2f}  {p50 / 10000:8.2f}")
