"""Does a cross-validated coefficient break the envelope's validity?

This tests the MECHANISM behind the horizon-safety question directly, instead
of inferring it from a regret slope. Algorithm 2's guarantee rests on

    f(x) <= f_bar_t(x)   for all x, for all t,   w.p. >= 1 - delta,

and the confidence radius gamma_t(z,m) = sigma sqrt(2 log(2/delta_{t,m,z})/N)
is exactly what makes that hold under a union bound over scales, centres and
visit counts. Replacing it with sigma sqrt(2 C log(t+1) / N) for a C chosen by
cross-validation discards the union bound. If C is too small the envelope
stops being an upper bound, and once f_bar_t drops below f near the optimum
that region is pruned and never revisited.

Reported per run:
  * first round at which f_bar_t(x*) < f(x*)  (envelope invalid AT the optimum)
  * fraction of rounds in which the envelope is invalid anywhere on the grid
  * whether the optimum's own cell is still being played in the last decile

Usage:
    lipucb/bin/python scripts/probe_validity_under_tuning.py
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import numpy as np

from lipucb.experiment.registry import make_algorithm, make_benchmark, make_noise

BENCH = "sine_1d"
HORIZON = 30_000
SIGMA, DELTA = 0.10, 0.05
SEEDS = 3
# 0.25 is the value cross-validated at T = 10^4; 3.3 is the coefficient the
# theoretical beta implies at the balanced scale; "paper" is the union bound
# itself, with no tuning at all.
SETTINGS = (("tuned", 0.25), ("tuned", 1.0), ("tuned", 3.3), ("paper", None))


def run(rule, coefficient, seed):
    benchmark = make_benchmark(BENCH)
    noise = make_noise("gaussian", SIGMA)
    rng = np.random.default_rng(seed)
    algo_rng = np.random.default_rng(seed + 10_000)
    params = dict(horizon=HORIZON, sigma=SIGMA, delta=DELTA,
                  tie_break="random", confidence_rule=rule)
    if coefficient is not None:
        params["confidence_coefficient"] = coefficient
    algo = make_algorithm("lip_ucb_tight_confidence", benchmark, algo_rng, params)

    grid = algo._grid
    truth = np.array([benchmark.evaluate(g) for g in grid], dtype=float)
    star = int(np.argmax(truth))
    r_M = algo.radii[-1]

    first_bad_at_star = None
    bad_rounds = 0
    last_decile_visits_near_star = 0
    decile_start = HORIZON - HORIZON // 10
    regret = 0.0
    for t in range(1, HORIZON + 1):
        x = algo.pull(t)
        value = benchmark.evaluate(x)
        algo.receive_reward(t, noise.observe(value, rng))
        regret += benchmark.optimum_value - value
        env = algo._envelope
        if env[star] < truth[star] - 1.0e-12:
            if first_bad_at_star is None:
                first_bad_at_star = t
        if np.any(env < truth - 1.0e-12):
            bad_rounds += 1
        if t > decile_start and abs(float(x[0]) - float(grid[star][0])) <= r_M:
            last_decile_visits_near_star += 1
    return dict(first_bad_at_star=first_bad_at_star,
                bad_fraction=bad_rounds / HORIZON,
                near_star_last_decile=last_decile_visits_near_star,
                regret=regret)


def main() -> None:
    print(f"=== ENVELOPE VALIDITY UNDER A TUNED beta_t ===")
    print(f"{BENCH}, T={HORIZON}, sigma={SIGMA}, {SEEDS} seeds\n", flush=True)
    print(f"{'rule':>8}{'C':>7}{'seed':>6}{'first invalid at x*':>22}"
          f"{'invalid fraction':>19}{'plays near x* (last 10%)':>27}{'regret':>10}")
    for rule, coefficient in SETTINGS:
        for seed in range(SEEDS):
            r = run(rule, coefficient, seed)
            first = "never" if r["first_bad_at_star"] is None else str(r["first_bad_at_star"])
            label = "-" if coefficient is None else f"{coefficient}"
            print(f"{rule:>8}{label:>7}{seed:>6}{first:>22}"
                  f"{r['bad_fraction']:>19.4f}"
                  f"{r['near_star_last_decile']:>27d}{r['regret']:>10.1f}",
                  flush=True)
    print("\nDONE", flush=True)


if __name__ == "__main__":
    main()
