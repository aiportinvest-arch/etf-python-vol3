"""8장 민감도 실험: 곡선 모양, 금리 상승 속도, 금리 수준, 난수 씨앗을 바꿔 본다.

ch08_try.py 의 함수를 그대로 가져다 쓴다(표준 라이브러리만).
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ch08_try as c  # noqa: E402


def r12(start, shift, M):
    """시작 금리 start 에서 12개월 동안 직선으로 shift 만큼 움직일 때 만기 M 의 12개월 누적 수익."""
    return c.cum(c.par(c.linear(start, start + shift, 12), M)[1:])


def breakeven(y3, y10):
    """10년물 12개월 수익 = 3년물 12개월 수익이 되는 평행 이동 폭(이분법)."""
    lo, hi = -0.04, 0.04
    for _ in range(60):
        mid = (lo + hi) / 2
        f = r12(y10, mid, 10) - r12(y3, mid, 3)  # mid 가 커질수록(금리 상승) f 는 작아진다
        if f > 0:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def main():
    sys.stdout.reconfigure(encoding="utf-8")  # 출력 파일을 UTF-8로
    print("[민감도 1] 첫 인하 뒤 12개월, 끝 금리를 0.5%p 간격으로(평평한 곡선, 시작 4.5%) | 끝 금리 | 3년 | 10년 | 10년-3년")
    for k in range(30, 51, 5):
        end = k / 10
        a, b = r12(0.045, end / 100 - 0.045, 3), r12(0.045, end / 100 - 0.045, 10)
        print(f"  {end:.1f}% | {a:+.2%} | {b:+.2%} | {(b - a) * 100:+.2f}%p")
    print()

    print("[민감도 2] 곡선 모양을 바꾸면: 10년이 3년을 이기려면 12개월 동안 금리가 얼마나 내려야 하나(평행 이동)")
    print("  3년 금리 | 10년 금리 | 10년-3년 금리차 | 손익분기 이동 폭")
    for y3, y10 in ((0.050, 0.043), (0.048, 0.045), (0.045, 0.045), (0.042, 0.047), (0.040, 0.050)):
        be = breakeven(y3, y10)
        print(f"  {y3:.1%} | {y10:.1%} | {(y10 - y3) * 100:+.1f}%p | {be * 100:+.2f}%p")
    print()

    print("[민감도 3] 0.7%→4.5% 상승의 속도 | 오르는 기간 | 10년 최대 낙폭 | 10년 회복 | 30년 최대 낙폭 | 30년 회복(96개월 안)")
    for months in (6, 12, 24, 48):
        y = [0.007] * 12 + c.linear(0.007, 0.045, months)[1:] + [0.045] * (96 - months)
        row = []
        for M in (10, 30):
            mdd, below, back = c.path_stats(c.par(y, M)[1:], horizon=96)
            row += [f"{mdd:.1%}", f"{back}개월째" if back else "못 함"]
        print(f"  {months}개월 | " + " | ".join(row))
    print()

    print("[민감도 4] 금리 수준과 볼록성(30년, 한 달에 ±1%p) | 시작 금리 | +1%p | -1%p | 이익/손실 배수")
    for y0 in (0.02, 0.03, 0.05, 0.08):
        up = c.par([y0, y0 + 0.01], 30)[1]
        dn = c.par([y0, y0 - 0.01], 30)[1]
        print(f"  {y0:.0%} | {up:+.1%} | {dn:+.1%} | {abs(dn / up):.2f}배")
    print()

    print("[민감도 5] 난수 씨앗(주식-채권 가상 자료) | 씨앗 | 이동 상관 양수 비율 | 둘 다 마이너스(고물가) | 둘 다 마이너스(나머지)")
    for seed in (8, 9, 10, 11, 12):
        eq, bd, hi, _ = c.make_stock_bond(seed=seed)
        s = c.stock_bond(eq, bd, hi)
        print(f"  {seed} | {s['share_pos']:.1%} | {s['share_hi']:.1%} | {s['share_lo']:.1%}")


if __name__ == "__main__":
    main()
