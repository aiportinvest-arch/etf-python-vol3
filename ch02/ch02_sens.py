"""2장 민감도: 부풀림 진폭, 행사가·덮는 비율, 옵션 비용, 분배 상한, 난수 씨앗."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # -I 로 돌려도 ch02_try 를 찾게
import ch02_try as m

S, vol, vix = m.make_market()
_, _, K0 = m.calibrate(S, vol, vix)

print("[가] VIX 부풀림의 시기별 진폭 AMP 를 바꾼다(씨앗 2)")
print("AMP | VIX/진짜(보정) | VIX/진짜(검증) | k* | 보정 차이 | 검증 차이 | 판정")
for amp in (0.0, 0.05, 0.10, 0.20):
    s_, v_, x_ = m.make_market(amp=amp)
    cal, oos, k = m.calibrate(s_, v_, x_)
    rc = sum(x_[t] / v_[t] for t in range(m.CAL)) / m.CAL
    rv = sum(x_[t] / v_[t] for t in range(m.CAL, m.T)) / (m.T - m.CAL)
    print(f"{amp:.2f} | {rc:.3f} | {rv:.3f} | {k:.2f} | {cal[k]:+.2%} | {oos[k]:+.2%} | {'통과' if abs(oos[k]) <= m.PASS else '실패'}")
print()

print(f"[나] 행사가 x 덮는 비율 아홉 가지 (k*={K0:.2f}, 보수 0.35%, 옵션 비용 2%, 분배는 전부 내줌)")
print("행사가 | 덮는 비율 | 총수익(연) | 분배율(연) | 분배 뒤 원금(연) | 상승 포착 | 하락 포착")
idx = m.cagr([o["r_idx"] for o in m.simulate(S, vix, 0.0, 1.0, skew=K0)])
for mm in (0.0, 0.02, 0.05):
    for c in (1.0, 0.5, 0.3):
        rows = m.simulate(S, vix, mm, c, skew=K0)
        up, dn = m.capture(rows)
        print(f"{mm:.0%} 외가격 | {c:.0%} | {m.cagr([o['r_cc'] for o in rows]):.1%} | "
              f"{sum(o['dist'] for o in rows) / len(rows) * 12:.1%} | {m.cagr([o['r_price'] for o in rows]):+.1%} | {up:.0%} | {dn:.0%}")
print(f"(같은 기간 지수 총수익 {idx:.1%})")
print()

print("[다] 옵션을 팔 때 잃는 몫(등가격 100%)")
print("옵션 비용 | 커버드콜 총수익(연) | 지수와의 차이")
for cost in (0.0, 0.02, 0.05, 0.10):
    cc = m.cagr([o["r_cc"] for o in m.simulate(S, vix, 0.0, 1.0, cost=cost, skew=K0)])
    print(f"{cost:.0%} | {cc:.1%} | {cc - idx:+.1%}")
print()

print("[라] 월 분배 상한(등가격 100%), 은퇴 A 의 20년 뒤 실질 원금 중앙값")
print("상한(월) | 분배율(연) | 분배 뒤 원금(연) | A 중앙값 | B 중앙값")
raw = m.simulate(S, vix, 0.0, 1.0, skew=K0)
for cap in (0.006, 0.008, 0.010, 0.012, 1.0):
    rows = m.with_policy(raw, "capped", cap)
    res = [m.retirement(rows, s) for s in range(0, m.T - 240 + 1, 12)]
    lab = "없음" if cap >= 1 else f"{cap:.1%}"
    print(f"{lab} | {sum(o['dist'] for o in rows) / len(rows) * 12:.1%} | {m.cagr([o['r_price'] for o in rows]):+.1%} | "
          f"{m.median([x[0] for x in res]):.2f} | {m.median([x[1] for x in res]):.2f}")
print()

print("[마] 같은 설정(AMP 0.10), 난수 씨앗만 바꾼다")
print("씨앗 | k* | 보정 차이 | 검증 차이 | 판정")
for seed in (2, 3, 4, 5, 6):
    s_, v_, x_ = m.make_market(seed=seed)
    cal, oos, k = m.calibrate(s_, v_, x_)
    print(f"{seed} | {k:.2f} | {cal[k]:+.2%} | {oos[k]:+.2%} | {'통과' if abs(oos[k]) <= m.PASS else '실패'}")
