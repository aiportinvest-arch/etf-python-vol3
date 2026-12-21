"""12장 민감도: 자료 길이 T, 블록 길이, 부트스트랩 횟수, 견딜 낙폭.

ch12_try.py 의 함수를 그대로 부른다. 같은 씨앗이므로 T=1200 의 처음 300달은 T=300 과 같은 역사다.
"""
import os
import statistics
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ch12_try as c  # noqa: E402


def build(T):
    X = c.make_blocks(T)
    return {f"{m}:plain": c.run_path(X, base)[0] for m, (_, base) in c.LADDER.items()}


def summary(rows):
    width = statistics.mean((hi - lo) * 100 for *_, lo, hi, _d in rows)
    n = sum(r[7] for r in rows)
    firsts = " ".join(f"{r[0]}:{r[2]}" for r in rows)
    return width, n, firsts


print("[1] 자료 길이 T (고정 비중, 부트스트랩 300번, 블록 12달)")
print("T | 평균 95% 구간 폭 | 가려진 γ | γ별 1등")
for T in (300, 600, 1200):
    rows = c.gamma_table(build(T), nb=300, sets=("plain",))
    w, n, f = summary(rows)
    print(f"{T}달({T // 12}년) | {w:.2f}%p | {n}/{len(rows)} | {f}")
print()
print("T=1200 의 γ별 판정")
for g, sset, b, ru, gap, lo, hi, d in c.gamma_table(build(1200), nb=300, sets=("plain",)):
    print(f"γ={g} | {b} 대 {ru} | {gap * 100:+.2f}%p | {lo * 100:+.2f} ~ {hi * 100:+.2f}%p | {'예' if d else '아니오'}")
print()
S300 = build(300)
print("[2] 블록 길이 (T=300, 부트스트랩 500번)")
print("블록 | 평균 95% 구간 폭 | 가려진 γ")
for bl in (1, 3, 6, 12, 24):
    rows = c.gamma_table(S300, nb=500, block=bl, sets=("plain",))
    w, n, _ = summary(rows)
    print(f"{bl}달 | {w:.2f}%p | {n}/{len(rows)}")
print()
print("[3] 부트스트랩 횟수 (T=300, 블록 12달) — γ=2 의 95% 구간")
for nb in (200, 500, 2000):
    rows = c.gamma_table(S300, nb=nb, gammas=[2], sets=("plain",))
    g, s, b, ru, gap, lo, hi, d = rows[0]
    print(f"{nb}번 | {b} 대 {ru} | {lo * 100:+.2f} ~ {hi * 100:+.2f}%p")
print()
print("[4] 견딜 낙폭으로 고르는 범위 (가상 표본 T=300 의 최대 낙폭)")
deep = {m: c.stats(S300[f"{m}:plain"])["mdd"] for m in c.LADDER}
print("모델별 최대 낙폭: " + ", ".join(f"{m} {v:.1%}" for m, v in deep.items()))
for tol in (-0.05, -0.10, -0.15, -0.20, -0.25, -0.35):
    print(f"견딜 낙폭 {tol:.0%} → {'~'.join(c.pick_range(tol, deep)) or '없음(예금)'}")
