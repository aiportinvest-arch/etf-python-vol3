"""1장 민감도: 월평균·급락 확률·보수·난수 씨앗을 바꿔 20년 적립 창을 다시 잰다."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # -I 로 돌려도 ch01_try 를 찾게
import ch01_try as m


def one(mu, p, fee, seed):
    r = m.make_returns(mu=mu, p_crash=p, seed=seed)
    rows = m.dca_fast(r, 20, fee=fee)
    d = m.dist(rows, 20, len(r))
    w, _, lg, _ = m.inside_stats(r, 20, fee=fee)
    return d, w, lg


def show(title, cases):
    print(title)
    print("설정 | 중앙 배수 | 배수 5% | 원금 아래 창 | 경로 안 최저 | 원금 아래 최장")
    for label, (mu, p, fee, seed) in cases:
        d, w, lg = one(mu, p, fee, seed)
        print(f"{label} | {d['p50']:.2f} | {d['p5']:.2f} | {d['below']:.1%} | {w:.2f} | {lg}개월")
    print()


show("[가] 월평균을 낮춘다(급락 1%, 보수 0.1%, 씨앗 1)",
     [(f"월평균 {mu}", (mu, 0.01, 0.001, 1)) for mu in (0.0095, 0.008, 0.006, 0.004)])
show("[나] 급락 확률을 바꾼다(월평균 0.0095)",
     [(f"급락 확률 {p}", (0.0095, p, 0.001, 1)) for p in (0.0, 0.01, 0.02, 0.03)])
show("[다] 연 보수를 바꾼다(월평균 0.0095)",
     [(f"보수 {fee:.1%}", (0.0095, 0.01, fee, 1)) for fee in (0.001, 0.005, 0.01, 0.02)])
show("[라] 같은 설정, 난수 씨앗만 바꾼다",
     [(f"씨앗 {s}", (0.0095, 0.01, 0.001, s)) for s in (1, 2, 3, 4, 5)])
show("[마] 일본형(월평균 0.006), 씨앗만 바꾼다",
     [(f"씨앗 {s}", (0.006, 0.01, 0.001, s)) for s in (1, 2, 3, 4, 5)])
