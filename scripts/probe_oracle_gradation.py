"""Issue 4.3: what does inexact envelope maximization cost?

The manuscript's finite-grid corollary covers one inexact maximizer, a grid
with covering radius rho(G) <= eps_M/(4L), and shows the regret bound survives
with a constant depending only on d. It says nothing when that condition
fails. The review asks for the general statement instead: any selection with
fbar_t(x_t) >= sup fbar_t - zeta_t costs at most an additive sum_t zeta_t.

Two mechanisms realise a tolerance zeta, and they are not the same thing.

  grid       A grid of covering radius rho gives zeta = L rho, because the
             envelope is L-Lipschitz. But the grid also REMOVES x* from the
             feasible set whenever x* is not a grid point, so its handicap
             persists however long the run goes.
  oracle     Exact maximization with an explicit tolerance zeta, sampling the
             zeta-superlevel set by measure. The tolerance set always contains
             the exact maximizer, so nothing is permanently unreachable.

Both are parameterised by the same zeta, which makes the comparison a
controlled one: at matched zeta, any residual gap is the reachability effect
rather than the sloppiness effect.

The violation factor of the corollary's hypothesis is

    q = 4 L rho(G) / eps_M,      the condition being q <= 1,

and the shipped grid has q = 1/2. Doubling q halves the number of grid points.

f* = 0.8 < 1 throughout: on an instance whose maximum coincides with the
envelope's ceiling, max fbar_t is identically 1 and the argmax carries no
value information, so every maximizer behaves the same and the experiment
would measure nothing.

Usage:
    lipucb/bin/python scripts/probe_oracle_gradation.py --stage pilot
    lipucb/bin/python scripts/probe_oracle_gradation.py --stage main --seeds N
"""

from __future__ import annotations

import argparse
import json
import math
import statistics
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import numpy as np

from lipucb.algorithms.lip_ucb_faithful import FaithfulLiPUCB
from lipucb.experiment.registry import make_benchmark
from lipucb.experiment.runner import SingleRunConfig, run_single

BENCHMARK = "triangle_peak08"
HORIZON = 10_000
SIGMA, DELTA = 0.10, 0.05
TIE_BREAK = "random"
# q = 4 L rho / eps_M. The corollary requires q <= 1; the shipped grid is 0.5.
VIOLATIONS = (0.5, 1.0, 2.0, 4.0, 8.0, 16.0, 32.0, 64.0)
OUT = Path("/private/tmp/claude-501/-Users-yusuke-Desktop-Program-LiP-UCB/"
           "b8366692-9ee6-43d7-8619-3ba0e8f8ed20/scratchpad")


def geometry():
    """(eps_M, L, grid size for each q, zeta implied by each q)."""
    b = make_benchmark(BENCHMARK)
    L = float(b.lipschitz_constant)
    fam = FaithfulLiPUCB.scale_family(b.dimension, L, SIGMA, HORIZON)
    eps_M = 2.0 ** (-fam["M"])
    out = {}
    for q in VIOLATIONS:
        rho = q * eps_M / (4.0 * L)      # target covering radius
        h = 2.0 * rho                    # d = 1: rho = h/2
        g = int(round(1.0 / h)) + 1      # grid points including both endpoints
        actual_rho = 1.0 / (2.0 * (g - 1))
        out[q] = dict(grid=g, rho=actual_rho, zeta=L * actual_rho,
                      q_actual=4.0 * L * actual_rho / eps_M)
    return eps_M, L, out


XSTAR = 0.3   # the optimum of triangle_peak08; the anchor for the aligned grid


def job(spec):
    kind, level, seed = spec
    common = dict(benchmark=BENCHMARK, noise="gaussian", horizon=HORIZON,
                  seed=seed, noise_sigma=SIGMA, algo_sigma=SIGMA, delta=DELTA,
                  output_dir=None, tie_break=TIE_BREAK)
    if kind == "exact":
        cfg = dict(algorithm="lip_ucb_exact_max")
    elif kind == "oracle":
        cfg = dict(algorithm="lip_ucb_exact_max", tolerance=level)
    elif kind == "grid_aligned":
        cfg = dict(algorithm="lip_ucb_faithful",
                   grid_points_per_axis=int(level),
                   grid_anchor=XSTAR,
                   require_grid_condition=False)
    else:
        cfg = dict(algorithm="lip_ucb_faithful",
                   grid_points_per_axis=int(level),
                   require_grid_condition=False)
    result = run_single(SingleRunConfig(**common, **cfg))
    return kind, level, seed, float(
        result["summary"]["final_cumulative_regret"])


def build_jobs(seeds, first_seed=0):
    _, _, geo = geometry()
    jobs = [("exact", 0.0, first_seed + s) for s in range(seeds)]
    for q in VIOLATIONS:
        jobs += [("grid", geo[q]["grid"], first_seed + s) for s in range(seeds)]
        jobs += [("grid_aligned", geo[q]["grid"], first_seed + s)
                 for s in range(seeds)]
        jobs += [("oracle", geo[q]["zeta"], first_seed + s)
                 for s in range(seeds)]
    return jobs


def run(jobs, path):
    rows = json.loads(path.read_text()) if path.exists() else []
    done = {(k, l, s) for k, l, s, _ in rows}
    todo = [j for j in jobs if j not in done]
    print(f"{len(jobs)} runs ({len(todo)} to run) -> {path}", flush=True)
    with ProcessPoolExecutor(max_workers=6) as pool:
        for i, row in enumerate(pool.map(job, todo, chunksize=1), 1):
            rows.append(row)
            if i % 50 == 0:
                path.write_text(json.dumps(rows))
                print(f"  {i}/{len(todo)}", flush=True)
    path.write_text(json.dumps(rows))
    return rows


def required_n(mu, sd, alpha_z=1.96, power_z=0.84):
    return math.inf if mu == 0 else math.ceil(((alpha_z + power_z) * sd / abs(mu)) ** 2)


def stage_pilot(seeds):
    eps_M, L, geo = geometry()
    print(f"=== 4.3 GRADATION: PILOT ({BENCHMARK}, T={HORIZON}) ===")
    print(f"eps_M = {eps_M:.6g}, L = {L:g}; the corollary requires q <= 1\n")
    print(f"{'q target':>9}{'grid pts':>10}{'rho':>11}{'q actual':>10}"
          f"{'zeta = L rho':>14}{'T zeta':>9}")
    for q in VIOLATIONS:
        g = geo[q]
        print(f"{q:>9g}{g['grid']:>10}{g['rho']:>11.3e}{g['q_actual']:>10.2f}"
              f"{g['zeta']:>14.3e}{g['zeta']*HORIZON:>9.1f}")

    rows = run(build_jobs(seeds), OUT / "oracle_pilot.json")
    tab = {}
    for kind, level, seed, r in rows:
        tab.setdefault((kind, level), {})[seed] = r
    ref = tab[("exact", 0.0)]
    ks = sorted(ref)
    print(f"\nn = {len(ks)} pilot runs per configuration; "
          f"exact median {statistics.median(ref.values()):.1f}")
    print(f"\n{'mechanism':>10}{'q':>7}{'zeta':>11}{'median':>10}"
          f"{'ratio':>8}{'sd(log)':>9}{'n for 80% power':>17}")
    for q in VIOLATIONS:
        for kind, key in (("grid", geo[q]["grid"]),
                          ("grid_aligned", geo[q]["grid"]),
                          ("oracle", geo[q]["zeta"])):
            if (kind, key) not in tab:
                continue
            vals = tab[(kind, key)]
            a = [vals[s] for s in ks]
            b = [ref[s] for s in ks]
            d = [math.log(x) - math.log(y) for x, y in zip(a, b)]
            mu, sd = statistics.fmean(d), statistics.stdev(d)
            print(f"{kind:>10}{q:>7g}{geo[q]['zeta']:>11.3e}"
                  f"{statistics.median(a):>10.1f}{math.exp(mu):>8.3f}"
                  f"{sd:>9.3f}{required_n(mu, sd):>17}")
    print("\nDONE", flush=True)


def main():
    raise SystemExit(
        "Superseded on 2026-09-26 by scripts/run_revision_43.py. This driver\n"
        "writes to a purged session scratchpad and predates the audit in\n"
        "paper/manuscript_revision/rerun_audit_4_2_4_3_2026_09_26.md; it is\n"
        "kept only as a record of how the earlier numbers were produced.")
    ap = argparse.ArgumentParser()
    ap.add_argument("--stage", required=True, choices=("pilot", "main"))
    ap.add_argument("--seeds", type=int, default=12)
    args = ap.parse_args()
    if args.stage == "pilot":
        stage_pilot(args.seeds)
    else:
        run(build_jobs(args.seeds, first_seed=1_000), OUT / "oracle_main.json")
        print("DONE", flush=True)


if __name__ == "__main__":
    main()
