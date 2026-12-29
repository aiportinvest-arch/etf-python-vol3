"""Cap. 14, sensibilidad: cómo se mueven los límites de la moneda con el
patrimonio y la ganancia, qué variantes de la regla del rango coinciden
con la pantalla y cuánto cambian los dos mayores CE con la semilla.

Importa las funciones de ch14_try.py. Solo biblioteca estándar.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ch14_try as c  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8")

print("Sens. 1. Cuatro límites según W (la apuesta de KRW 100M es 1/W del "
      "patrimonio), cara +30M")
print("W | -10M | -15M | -20M | -25M")
for w in (1, 1.5, 2, 3, 5, 10):
    b = [c.indiff_gamma(L, 0.30, w) for _, L in c.COIN[1:]]
    print(f"{w:g} | " + " | ".join(f"{g:.2f}" for g in b))

print("\nSens. 2. Cuatro límites según la ganancia de cara (W=1)")
print("cara | -10M | -15M | -20M | -25M")
for gain in (0.20, 0.25, 0.30, 0.40, 0.50):
    b = [c.indiff_gamma(L, gain, 1.0) for _, L in c.COIN[1:]]
    print(f"+{gain * 100:,.0f}M | " + " | ".join(
        "nunca (toda γ>0)" if g < 0.02 else f"{g:.2f}" for g in b))

print("\nSens. 3. Ocho variantes de la regla: coincidencias con las tres "
      "capturas (-10, -35, -50%)")
print("caída | vecino | límite | -10% | -20% | -35% | -50% | coincide")
for use in ("deeper", "krw", "usd"):
    for nb in (True, False):
        for strict in (False, True):
            if use != "deeper" and strict:
                continue
            labs = {v: c.label(*c.valley_range(v, neighbor=nb, use=use, strict=strict)) for v in c.VALLEYS}
            hit = sum(labs[v] == c.SITE_RANGE[v] for v in (-10, -35, -50))
            name = {"deeper": "más profunda", "krw": "solo won",
                    "usd": "solo dólar"}[use]
            print(f"{name} | {'un nivel abajo' if nb else 'solo el tope'} | "
                  f"{'<' if strict else '<='} | "
                  + " | ".join(labs[v] for v in c.VALLEYS) + f" | {hit}/3")

print("\nSens. 4. Los dos mayores CE según los datos sintéticos (semillas 1-20)")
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
    dist = ", ".join(f"({a},{b}) x{n}" for (a, b), n in
                     sorted(cnt[g].items(), key=lambda kv: -kv[1]))
    print(f"γ {g}: igual que la pantalla {same[g]}/20 | conteo: {dist}")
