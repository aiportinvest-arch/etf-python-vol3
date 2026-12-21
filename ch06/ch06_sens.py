"""6장 민감도: 첫 구간 금리차, 헤지 마찰, 환율-주식 연결, 헤지 비율, 난수 씨앗을 바꿔 돌린다.

ch06_try.py 의 함수를 그대로 불러 쓴다(표준 라이브러리만).
사용: python -I ch06_sens.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ch06_try as m


def four(s):
    return {k: m.stats(s[k]) for k in ("eq_uh", "eq_h", "bd_uh", "bd_h")}


def show(label, st):
    e1, e2, b1, b2 = st["eq_uh"], st["eq_h"], st["bd_uh"], st["bd_h"]
    print(f"{label:<22} {e1['cagr']:6.1%} {e2['cagr']:6.1%} {e1['mdd']:7.1%} {e2['mdd']:7.1%} {e1['ce5']:6.1%} {e2['ce5']:6.1%}"
          f" | {b1['ce5']:6.1%} {b2['ce5']:6.1%}")


HEAD = ("바꾼 것                주식수익(노출/헤지) 최대낙폭(노출/헤지) CE5(노출/헤지) | 채권CE5(노출/헤지)")

eq, bd, fx = m.make_data()
print("[민감도 1] 첫 구간(1998~2007) 금리차")
print(HEAD)
for c in (0.0, 0.027, 0.05):
    show(f"첫 구간 {c:.1%}", four(m.build(eq, bd, fx, m.carry_path(c))))
print()

print("[민감도 2] 헤지 마찰(연)")
print(HEAD)
for f in (0.002, 0.005, 0.011):
    show(f"마찰 {f:.2%}", four(m.build(eq, bd, fx, m.carry_path(), friction=f)))
print()

print("[민감도 3] 환율이 주식과 얼마나 같이 움직이나")
print("설정                     주식-환율 상관  변동성(노출/헤지)  CE5(노출/헤지)")
for beta, cr in ((0.0, 0.0), (0.0, 0.03), (0.175, 0.03), (0.35, 0.03), (0.5, 0.03)):
    e, b, f = m.make_data(fx_beta=beta, crisis_fx=cr)
    st = four(m.build(e, b, f, m.carry_path()))
    print(f"베타 {beta:<5} 위기 가산 {cr:.0%}   {m.corr(e, f):+8.2f}       {st['eq_uh']['vol']:6.1%} {st['eq_h']['vol']:6.1%}"
          f"     {st['eq_uh']['ce5']:6.1%} {st['eq_h']['ce5']:6.1%}")
print()

print("[민감도 4] 헤지 비율(0 = 전부 노출, 1 = 전부 헤지)")
print("비율    주식 변동성  최대낙폭  CE5   |  채권 변동성  최대낙폭  CE5")
for hr in (0.0, 0.25, 0.5, 0.75, 1.0):
    st = four(m.build(eq, bd, fx, m.carry_path(), hedge_ratio=hr))
    e, b = st["eq_h"], st["bd_h"]
    print(f"{hr:4.2f}    {e['vol']:8.1%} {e['mdd']:9.1%} {e['ce5']:6.1%}  | {b['vol']:9.1%} {b['mdd']:9.1%} {b['ce5']:6.1%}")
print()

print("[민감도 5] 난수 씨앗")
print(HEAD)
for sd in (1, 2, 3, 4, 5, 6):
    e, b, f = m.make_data(seed=sd)
    show(f"씨앗 {sd}", four(m.build(e, b, f, m.carry_path())))
