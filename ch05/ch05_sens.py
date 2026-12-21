"""5장 민감도: 납입액, 분배 수익, ISA 비과세 한도, 종합과세 한계세율, 난수 씨앗을 바꿔 돌린다.

ch05_try.py 의 함수를 그대로 불러 쓴다(표준 라이브러리만).
사용: python -I ch05_sens.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ch05_try as m

KEYS = ("pre", "A", "B", "C", "D")


def row(label, res):
    md = {k: m.med(res[k]) for k in KEYS}
    print(f"{label:<24}" + "".join(f"{md[k]:7.2f}" for k in KEYS) + f"   D-B {md['D'] - md['B']:+.2f}  C-B {md['C'] - md['B']:+.2f}")


HEAD = "바꾼 것                    세전     A      B      C      D"

print("[민감도 1] 매달 납입액 (보수 0.10%, 분배 1.8%)")
print(HEAD)
for C in (300_000, 500_000, 750_000, 1_000_000, 1_500_000):
    row(f"매달 {C // 10_000}만 원", m.all_windows(C))
print()

print("[민감도 2] 연 분배 수익 (매달 50만 원)")
print(HEAD)
for dy in (0.0, 0.018, 0.035):
    row(f"분배 {dy:.1%}", m.all_windows(500_000, div=dy))
print()

print("[민감도 3] ISA 비과세 400만 원(서민형) (매달 50만 원)")
print(HEAD)
m.TAX["isa"]["tax_free_krw"] = [4_000_000, 4_000_000]
row("ISA 비과세 400만 원", m.all_windows(500_000))
m.TAX["isa"]["tax_free_krw"] = [2_000_000, 4_000_000]
print()

print("[민감도 4] 한 번에 전부 팔 때 2,000만 원 넘는 이익의 한계세율 (B 그릇만 의미)")
print(HEAD)
for mr in (0.264, 0.385, 0.495):
    m.TAX["kr_general"]["comprehensive"]["sensitivity_marginal_rate"] = mr
    row(f"한계세율 {mr:.1%}", m.all_windows(500_000, one_shot=True))
m.TAX["kr_general"]["comprehensive"]["sensitivity_marginal_rate"] = 0.385
print()

print("[민감도 5] 가상 수익률의 난수 씨앗 (매달 50만 원)")
print(HEAD)
for sd in (1, 2, 3, 5):
    row(f"씨앗 {sd}", m.all_windows(500_000, seed=sd))
