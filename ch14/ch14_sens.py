"""14장 민감도: 동전 문항 경계가 총자산 배수·앞면 이익에 얼마나 민감한지, 범위 규칙의 변형 가운데
화면과 맞는 것이 무엇인지, 참고 줄의 CE 1위가 자료(씨앗)에 따라 얼마나 바뀌는지.

ch14_try.py 의 함수를 그대로 불러 쓴다. 표준 라이브러리만 쓴다.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ch14_try as c  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8")

print("민감도 1. 총자산 배수 W (동전 1억 원이 전 재산의 1/W) 에 따른 네 경계 γ (앞면 +3,000만)")
print("W | -1,000만 | -1,500만 | -2,000만 | -2,500만")
for w in (1, 1.5, 2, 3, 5, 10):
    b = [c.indiff_gamma(L, 0.30, w) for _, L in c.COIN[1:]]
    print(f"{w:g} | " + " | ".join(f"{g:.2f}" for g in b))

print("\n민감도 2. 앞면 이익 크기에 따른 네 경계 γ (W=1)")
print("앞면 | -1,000만 | -1,500만 | -2,000만 | -2,500만")
for gain in (0.20, 0.25, 0.30, 0.40, 0.50):
    b = [c.indiff_gamma(L, gain, 1.0) for _, L in c.COIN[1:]]
    print(f"+{gain * 10000:,.0f}만 | " + " | ".join("받지 않음(γ>0 전부)" if g < 0.02 else f"{g:.2f}" for g in b))

print("\n민감도 3. 범위 규칙 변형 8가지: 화면 캡처 세 건(-10, -35, -50%)과 몇 건 맞는가")
print("판정 낙폭 | 이웃 묶기 | 경계 | -10% | -20% | -35% | -50% | 화면과 일치")
for use in ("deeper", "krw", "usd"):
    for nb in (True, False):
        for strict in (False, True):
            if use != "deeper" and strict:
                continue
            labs = {v: c.label(*c.valley_range(v, neighbor=nb, use=use, strict=strict)) for v in c.VALLEYS}
            hit = sum(labs[v] == c.SITE_RANGE[v] for v in (-10, -35, -50))
            name = {"deeper": "깊은 쪽", "krw": "원화만", "usd": "달러만"}[use]
            print(f"{name} | {'한 단계 아래까지' if nb else '꼭대기 하나'} | {'<' if strict else '<='} | "
                  + " | ".join(labs[v] for v in c.VALLEYS) + f" | {hit}/3")

print("\n민감도 4. 참고 줄의 CE 1위·2위가 가상 자료(씨앗)에 따라 바뀌는 정도 (씨앗 1~20)")
targets = {0.66: (5, 4), 2.35: (5, 4), 8: (3, 2)}
cnt = {g: {} for g in targets}
same = {g: 0 for g in targets}
for sd in range(1, 21):
    X = c.make_krw(seed=sd)
    R = {m: c.run(X, c.WEIGHTS[m]) for m in range(1, 6)}
    for g, site in targets.items():
        ces = sorted(((c.ce(R[m], g), m) for m in range(1, 6)), reverse=True)
        top = (ces[0][1], ces[1][1])
        cnt[g][top] = cnt[g].get(top, 0) + 1
        same[g] += top == site
for g in targets:
    dist = ", ".join(f"({a},{b}) {n}번" for (a, b), n in sorted(cnt[g].items(), key=lambda kv: -kv[1]))
    print(f"γ {g}: 화면과 같은 1·2위 {same[g]}/20 | 분포: {dist}")
