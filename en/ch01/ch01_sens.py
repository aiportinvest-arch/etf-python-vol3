"""Chapter 1 sensitivity: change the monthly mean, crash chance, fee
and seed, and measure the 20-year windows again."""

import os
import sys

# lets "python -I" find ch01_try
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ch01_try as m


def one(mu, p, fee, seed):
    r = m.make_returns(mu=mu, p_crash=p, seed=seed)
    rows = m.dca_fast(r, 20, fee=fee)
    d = m.dist(rows, 20, len(r))
    w, _, lg, _ = m.inside_stats(r, 20, fee=fee)
    return d, w, lg


def show(title, cases):
    print(title)
    print(
        "Setting | Median multiple | Multiple 5% | Below paid-in "
        "| Path low | Longest below"
    )
    for label, (mu, p, fee, seed) in cases:
        d, w, lg = one(mu, p, fee, seed)
        print(
            f"{label} | {d['p50']:.2f} | {d['p5']:.2f} "
            f"| {d['below']:.1%} | {w:.2f} | {lg} mo"
        )
    print()


show(
    "[A] Lower monthly mean (crash 1%, fee 0.1%, seed 1)",
    [
        (f"mean {mu}", (mu, 0.01, 0.001, 1))
        for mu in (0.0095, 0.008, 0.006, 0.004)
    ],
)
show(
    "[B] Change the crash chance (monthly mean 0.0095)",
    [
        (f"crash prob {p}", (0.0095, p, 0.001, 1))
        for p in (0.0, 0.01, 0.02, 0.03)
    ],
)
show(
    "[C] Change the annual fee (monthly mean 0.0095)",
    [
        (f"fee {fee:.1%}", (0.0095, 0.01, fee, 1))
        for fee in (0.001, 0.005, 0.01, 0.02)
    ],
)
show(
    "[D] Same setting, only the seed changes",
    [
        (f"seed {s}", (0.0095, 0.01, 0.001, s))
        for s in (1, 2, 3, 4, 5)
    ],
)
show(
    "[E] Japan-like (monthly mean 0.006), only the seed changes",
    [
        (f"seed {s}", (0.006, 0.01, 0.001, s))
        for s in (1, 2, 3, 4, 5)
    ],
)
