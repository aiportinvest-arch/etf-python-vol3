"""9장 민감도 실험: 회전율, 거래비용, 보수, 뉴이-웨스트 시차, 자기상관, 난수 씨앗을 바꿔 본다.

ch09_try.py 의 함수를 그대로 가져다 쓴다(표준 라이브러리만).
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ch09_try as c  # noqa: E402


def net_mean(lo, f, fee=c.FEE, tc=c.TC, turn=None):
    x = [v - c.cost_month(f, fee, tc, turn) for v in lo[f]]
    return sum(x) / len(x) * 12, x


def main():
    sys.stdout.reconfigure(encoding="utf-8")  # 출력 파일을 UTF-8로
    mkt, ls, lo = c.make_factors()
    ls_m = {f: sum(ls[f]) / len(ls[f]) * 12 for f in c.SPEC}

    print("[민감도 1] 모멘텀 회전율 | 회전 비용(연) | 롱온리-시장, 비용 뒤(연) | 보존율 | t=2에 필요한 기간")
    for tv in (0.5, 0.8, 1.0, 1.5, 2.0, 3.0):
        turn = dict(c.TURN, momentum=tv)
        m, x = net_mean(lo, "momentum", turn=turn)
        s = c.summ(x)
        print(f"  {tv:.2f} | {c.TC * tv:.2%} | {m:+.2%} | {m / ls_m['momentum']:.1%} | {s['months_for_t2'] / 12:.1f}년")
    print()

    print("[민감도 2] 거래비용(회전율1당) | 가치 | 소형 | 수익성 | 모멘텀 | 저변동성   (보존율)")
    for tc in (0.001, 0.003, 0.005, 0.010):
        row = []
        for f in c.SPEC:
            m, _ = net_mean(lo, f, tc=tc)
            row.append(f"{m / ls_m[f]:.0%}")
        print(f"  {tc:.1%} | " + " | ".join(row))
    print()

    print("[민감도 3] 연 보수 | 가치 | 소형 | 수익성 | 모멘텀 | 저변동성   (롱온리-시장, 비용 뒤, 연)")
    for fee in (0.0015, 0.0030, 0.0050):
        row = []
        for f in c.SPEC:
            m, _ = net_mean(lo, f, fee=fee)
            row.append(f"{m:+.2%}")
        print(f"  {fee:.2%} | " + " | ".join(row))
    print()

    print("[민감도 4] 뉴이-웨스트 시차(가치, 롱온리-시장, 비용 뒤) | 시차 | t")
    _, xv = net_mean(lo, "value")
    for lag in (0, 3, 6, 12, 24):
        print(f"  {lag} | {c.nw_t(xv, lag):.2f}")
    print()

    print("[민감도 5] 자기상관 phi(가치 롱숏) | phi | t(단순) | t(뉴이-웨스트, 12) | 단순 ÷ 뉴이-웨스트")
    for phi in (0.0, 0.1, 0.3, 0.5):
        _, ls2, _ = c.make_factors(phi=phi)
        s = c.summ(ls2["value"])
        print(f"  {phi:.1f} | {s['t']:.2f} | {s['t_nw']:.2f} | {s['t'] / s['t_nw']:.2f}")
    print()

    print("[민감도 6] 난수 씨앗 | 가치 | 소형 | 수익성 | 모멘텀 | 저변동성 (보존율) | 최근 10년 t>2 인 팩터 수")
    for seed in (9, 10, 11, 12, 13):
        mk2, ls2, lo2 = c.make_factors(seed=seed)
        row, n2 = [], 0
        for f in c.SPEC:
            lm = sum(ls2[f]) / len(ls2[f]) * 12
            m, x = net_mean(lo2, f)
            row.append(f"{m / lm:.0%}" if lm > 0 else "롱숏 음수")
            n2 += c.summ(x[-120:])["t_nw"] > 2
        print(f"  {seed} | " + " | ".join(row) + f" | {n2}")


if __name__ == "__main__":
    main()
