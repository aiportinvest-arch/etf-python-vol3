"""10장 민감도: 확신 비중, 증거 한 칸, 확신의 되돌아보기 기간, 비교 기준, 진짜 우위가 있는 위성.

ch10_try.py 의 함수를 그대로 불러 20개 역사(씨앗 10~29) 평균을 낸다.
"""
import os
import statistics
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ch10_try as c  # noqa: E402

HS = {sd: c.make_history(sd) for sd in c.SEEDS}


def core_m(H):
    return [0.7 * a + 0.3 * b for a, b in zip(H["core_eq"][c.WARM:], H["core_bd"][c.WARM:])]


def avg(rule, hist=HS, **kw):
    rows, base = [], []
    for sd, H in hist.items():
        r, satw, _ = c.simulate(H, rule, **kw)
        s = c.stats(r, core_m(H))
        s["satw"] = statistics.mean(satw)
        rows.append(s)
        base.append(c.stats(c.simulate(H, "core")[0], core_m(H)))
    m = lambda k: statistics.mean(x[k] for x in rows)
    win = sum(x["ce8"] > b["ce8"] for x, b in zip(rows, base))
    return f"{m('cagr'):.1%} | {m('mdd'):.1%} | {m('ce8'):.1%} | {m('satw'):.1%} | {m('te'):.1%} | {win}/20"


print("표 머리: 연 수익 | 최대 낙폭 | CE(γ=8) | 평균 위성 비중 | 추적오차 | CE8가 코어보다 높은 역사")
print("코어만 | " + avg("core"))
print()
print("[1] 확신 배분의 크기")
for w in (0.30, 0.20, 0.10, 0.05):
    print(f"확신 {w:.2f} | " + avg("conviction", conv_w=w))
print()
print("[2] 증거 배분의 한 칸")
for e in (0.05, 0.10, 0.20):
    print(f"증거 {e:.2f} | " + avg("evidence", ev_step=e))
print()
print("[3] 확신 배분의 되돌아보기 기간(달)")
for lk in (120, 60, 36):
    print(f"확신 {lk}달 | " + avg("conviction", look=lk))
print()
print("[4] 비교 기준: 매달 70:30(원래 코드) 대 해마다 70:30(simulate 와 같은 규칙)")
for name, rule in (("코어만", "core"), ("증거", "evidence"), ("확신", "conviction")):
    te_m, te_a = [], []
    for H in HS.values():
        r = c.simulate(H, rule)[0]
        te_m.append(c.stats(r, core_m(H))["te"])
        te_a.append(c.stats(r, c.core_annual(H))["te"])
    print(f"{name} | 매달 기준 추적오차 {statistics.mean(te_m):.2%} | 해마다 기준 추적오차 {statistics.mean(te_a):.2%}")
print()
print("[5] 승자 산업 위성에 진짜 우위(월 +a)를 더하면")
for a in (0.0, 0.002, 0.004, 0.008):
    H2 = {}
    for sd, H in HS.items():
        G = dict(H)
        G["theme"] = [x + a for x in H["theme"]]
        H2[sd] = G
    print(f"a={a:.3f} | 증거 | " + avg("evidence", hist=H2) + " || 확신 | " + avg("conviction", hist=H2))
