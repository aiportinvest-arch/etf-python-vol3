"""7장 민감도 실험: 밴드 폭, 거래비용, 주식 기대수익, 비교 기간, 난수 씨앗을 바꿔 본다.

ch07_try.py 의 함수를 그대로 가져다 쓴다(표준 라이브러리만).
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ch07_try as c  # noqa: E402


def shifted(X, d):
    """미국 주식 칸의 월 수익에서 d 를 뺀 자료(나머지 칸은 그대로)."""
    return [[row[0] - d, row[1], row[2], row[3]] for row in X]


def main():
    sys.stdout.reconfigure(encoding="utf-8")  # 출력 파일을 UTF-8로
    X, months = c.make_data()
    w60 = c.target(0.6)

    print("[민감도 1] 밴드 폭(주식 60%, 미국 계좌) | 연 수익 | 변동성 | 최대 낙폭 | 연 회전율 | 리밸런싱 횟수 | CE(γ=3)")
    for b in (0.02, 0.05, 0.10, 0.20):
        r, turn, eq_end, n_reb, _, _ = c.run(X, months, w60, "band", band=b)
        s = c.stats(r)
        print(f"  ±{b:.0%}p | {s['cagr']:.2%} | {s['vol']:.1%} | {s['mdd']:.1%} | {turn:.1%} | {n_reb} | {s['ce'][3]:.2%}")
    print()

    print("[민감도 2] 거래비용(회전율1당) | 매월 연 수익 | 분기 | 매년 | 밴드 ±5%p | 매월-매년 차이")
    for cr in (0.001, 0.005, 0.010, 0.020):
        res = {}
        for m in ("monthly", "quarterly", "annual", "band"):
            res[m] = c.stats(c.run(X, months, w60, m, cost_rate=cr)[0])["cagr"]
        print(f"  {cr:.1%} | {res['monthly']:.2%} | {res['quarterly']:.2%} | {res['annual']:.2%} | {res['band']:.2%} | "
              f"{(res['monthly'] - res['annual']) * 100:+.2f}%p")
    print()

    print("[민감도 3] 미국 주식 기대수익을 낮추면(주식 100%, 12개월 분할, 10년 창) | 연 산술평균 | 한 번에가 이긴 비율 | 중앙값 | 가장 큰 후회")
    for d in (0.0, 0.003, 0.006, 0.009):
        Xs = shifted(X, d)
        mean = sum(row[0] for row in Xs) / len(Xs) * 12
        s = c.summarize(c.entry(Xs, months, 1.0, 12))
        print(f"  월 -{d:.3f} | {mean:.1%} | {s['win']:.1%} | {s['med']:+.1%} | {s['worst']:+.1%}")
    print()

    print("[민감도 4] 비교 기간(주식 100%, 12개월 분할) | 창 수 | 한 번에가 이긴 비율 | 중앙값 | 가장 큰 후회")
    for h in (36, 60, 120, 180):
        s = c.summarize(c.entry(X, months, 1.0, 12, horizon=h))
        print(f"  {h // 12}년 | {s['n']} | {s['win']:.1%} | {s['med']:+.1%} | {s['worst']:+.1%}")
    print()

    print("[민감도 5] 난수 씨앗(주식 100%, 12개월 분할, 10년 창) | 한 번에가 이긴 비율 | 중앙값 | 가장 큰 후회 | 매월-매년 연 수익 차(60%)")
    for seed in (7, 8, 9, 10, 11):
        Xs, ms = c.make_data(seed=seed)
        s = c.summarize(c.entry(Xs, ms, 1.0, 12))
        gm = c.stats(c.run(Xs, ms, w60, "monthly")[0])["cagr"]
        ga = c.stats(c.run(Xs, ms, w60, "annual")[0])["cagr"]
        print(f"  {seed} | {s['win']:.1%} | {s['med']:+.1%} | {s['worst']:+.1%} | {(gm - ga) * 100:+.2f}%p")


if __name__ == "__main__":
    main()
