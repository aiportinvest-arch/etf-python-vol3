"""4장 민감도: 원래 책이 '바꿔 보자'고 한 되돌림 강도와 추세, 비용, 난수 씨앗을 실제로 바꿔 돌린다.

ch04_try.py 의 함수를 그대로 불러 쓴다(표준 라이브러리만).
사용: python -I ch04_sens.py
"""
import os
import statistics
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # -I 는 스크립트 폴더를 경로에서 빼므로 직접 넣는다
import ch04_try as m


def key_numbers(revert, trend, seed=4):
    mkt, ind, cs, rows, ext = m.run_all(revert, trend, seed)
    d = {(F, H): s for F, H, s in rows}
    x60 = [e["x60"] for e in ext if "x60" in e]
    beat = sum(v > 0 for v in x60) / len(x60) if x60 else float("nan")
    med = statistics.median(x60) if x60 else float("nan")
    return d[(12, 1)], d[(12, 60)], d[(36, 60)], len(ext), beat, med


def line(label, r):
    a, b, c, n, beat, med = r
    print(f"{label:<22} {a['mean']:+7.1%} ({a['t']:4.1f}) {b['mean']:+7.1%} {b['median']:+7.1%} "
          f"{c['mean']:+7.1%} {n:>5} {beat:6.0%} {med:+8.1%}")


HEAD = ("바꾼 것                 12m/1m(NW t)  12m/60m 평균  중앙값  36m/60m  극단수 5년승률 5년중앙")

print("[민감도 1] 되돌림 강도와 추세 강도 (씨앗 4, 비용 기본)")
print(HEAD)
for rv in (0.0, 0.0125, 0.025, 0.04):
    for tr in (0.0, 0.0045):
        line(f"되돌림 {rv:<6} 추세 {tr}", key_numbers(rv, tr))
print()

print("[민감도 2] 난수 씨앗만 바꾸기 (되돌림 0.025, 추세 0.0045)")
print(HEAD)
for sd in (1, 2, 3, 4, 5, 6):
    line(f"씨앗 {sd}", key_numbers(0.025, 0.0045, sd))
print()

print("[민감도 3] 비용 (씨앗 4, 기본 모형)")
print(HEAD)
for fee, tc in ((0.0, 0.0), (0.002, 0.001), (0.005, 0.001), (0.005, 0.005), (0.009, 0.003)):
    m.FEE, m.TC = fee, tc
    line(f"보수 {fee:.1%} 거래 {tc:.1%}", key_numbers(0.025, 0.0045))
m.FEE, m.TC = 0.005, 0.001
