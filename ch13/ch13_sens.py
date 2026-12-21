"""13장 민감도: 재조정 방식, 난수 씨앗(같은 규칙의 다른 25년), 표본 길이, 분위수 계산법, 부트스트랩 블록 길이.

ch13_try.py 의 함수를 그대로 불러 쓴다. 표준 라이브러리만 쓴다.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ch13_try as c  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8")
SEQ = ["M1", "M2", "M3", "M4", "M5"]
f = c.f

XK = c.make_krw()

print("민감도 1. 재조정 방식 (원화 가상 자료, 씨앗 20260923)")
print("방식 | " + " | ".join(f"{k} 최대낙폭·최악12" for k in SEQ))
for reb in ("annual", "monthly", "none"):
    cells = []
    for k in SEQ:
        r = c.run(XK, c.MODELS[k][1], rebal=reb)
        cells.append(f"{f(c.max_drawdown(r)[0])} {f(min(c.rolling(r, 12)))}")
    print(f"{reb} | " + " | ".join(cells))

print("\n민감도 2. 같은 규칙, 다른 25년: 씨앗만 바꾼 원화 가상 자료 10개")
print("씨앗 | M1 최대낙폭 | M3 최대낙폭 | M5 최대낙폭 | M5 최악12 | M3 10년 50%(창) | 순서 어긋난 열")
for sd in range(1, 11):
    X = c.make_krw(seed=sd)
    rs = {k: c.run(X, c.MODELS[k][1]) for k in SEQ}
    md = [c.max_drawdown(rs[k])[0] for k in SEQ]
    p10 = [c.pct(c.rolling(rs[k], 12), 10) for k in SEQ]
    ov = [c.ten_year_overlap(rs[k])[0][0] for k in SEQ]
    bad = []
    if not all(md[i] >= md[i + 1] for i in range(4)):
        bad.append("최대낙폭")
    if not all(p10[i] >= p10[i + 1] for i in range(4)):
        bad.append("12개월 하위10%")
    if not all(ov[i] <= ov[i + 1] for i in range(4)):
        bad.append("10년 10%")
    m3ov = c.ten_year_overlap(rs["M3"])[0][1]
    print(f"{sd} | {f(md[0])} | {f(md[2])} | {f(md[4])} | {f(min(c.rolling(rs['M5'], 12)))} | {f(m3ov)} | "
          f"{', '.join(sorted(set(bad))) or '없음'}")

print("\n민감도 3. 표본 길이: 같은 달러 가상 자료의 최근 T달만 쓸 때 M3·M5 최대낙폭 (12월 재조정, 시작 달을 1월로 둠)")
XU = c.make_usd()
for T in (120, 308, 600, 1111):
    r3 = c.run(XU[-T:], c.MODELS["M3"][1], start_month=1)
    r5 = c.run(XU[-T:], c.MODELS["M5"][1], start_month=1)
    print(f"마지막 {T}달 | M3 {f(c.max_drawdown(r3)[0])} | M5 {f(c.max_drawdown(r5)[0])}")


def pct_nearest(xs, q):
    s = sorted(xs)
    return s[max(0, math.ceil(q / 100 * len(s)) - 1)]


def pct_lower(xs, q):
    s = sorted(xs)
    return s[math.floor((len(s) - 1) * q / 100)]


print("\n민감도 4. 분위수 계산법: 12개월 수익 하위 10% (원화 가상 자료)")
print("모델 | 선형 보간 | 가까운 순위 | 아래쪽 값 | 창 수")
for k in SEQ:
    r12 = c.rolling(c.run(XK, c.MODELS[k][1]), 12)
    print(f"{k} | {f(c.pct(r12, 10), 2)} | {f(pct_nearest(r12, 10), 2)} | {f(pct_lower(r12, 10), 2)} | {len(r12)}")

print("\n민감도 5. 부트스트랩 평균 블록 길이: M3·M5 10년 연평균 10/50/90%")
r3 = c.run(XK, c.MODELS["M3"][1])
r5 = c.run(XK, c.MODELS["M5"][1])
for mb in (1, 6, 12, 24, 60):
    P = c.boot_paths(len(XK), 2000, mean_block=mb)
    b3, b5 = c.ten_year_boot(r3, P), c.ten_year_boot(r5, P)
    print(f"블록 {mb}달 | M3 {f(b3[0])}/{f(b3[1])}/{f(b3[2])} | M5 {f(b5[0])}/{f(b5[1])}/{f(b5[2])}")

print("\n민감도 6. 부트스트랩 경로 수: M5 10년 10% 값의 흔들림 (씨앗 다섯 개)")
for n in (200, 2000, 10000):
    vals = [c.ten_year_boot(r5, c.boot_paths(len(XK), n, seed=s))[0] for s in range(5)]
    print(f"{n}경로 | " + " ".join(f(v, 2) for v in vals) + f" | 폭 {100 * (max(vals) - min(vals)):.2f}%p")
