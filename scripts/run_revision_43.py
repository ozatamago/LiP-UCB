"""Issue 4.3, re-run after the 2026-09-26 audit.

Proposition (approximate oracle) assumes each selection satisfies
``fbar_t(x_t) >= sup fbar_t - zeta_t`` and concludes a regret BOUND with an
additive ``sum_t zeta_t``.  It does not say that the measured regret of an
approximate run exceeds that of an exact run by at most ``sum_t zeta_t``: the
two runs see different observations, and a bound on each is not a bound on
their difference.  The earlier write-up divided that measured difference by
``T zeta`` and called the bound tight; that reading is withdrawn.  What this
driver records instead:

  * the PREMISE, on each run's own path: the realised maximization error
    ``e_t = sup fbar_t - fbar_t(x_t)`` every round, checked against ``zeta``;
  * whether ``x*`` lies in the tolerance set ``{fbar_t >= sup fbar_t - zeta}``
    each round.  That set always contains the ENVELOPE's maximizer, not
    ``x*``; the earlier description said otherwise;
  * the geometry each grid actually has: point count, covering radius, and
    the deficit ``f(x*) - max_G f``.  The aligned grid keeps both endpoints
    and so has one point more than the regular grid at every level.

Arms, all at matched zeta for a level q = 4 L rho / eps_M (condition q <= 1):

  exact          exact maximization over [0, 1]
  oracle         exact maximization, then uniform by measure on the
                 zeta-superlevel set
  grid           the reference grid selection, regular grid
  grid_aligned   the same grid shifted so x* is a candidate -- a diagnostic
                 control built knowing x*, never a method
  grid_shifted   the same construction with a RANDOM shift: identical point
                 count and spacing to grid_aligned, x* not deliberately
                 included.  aligned minus shifted is the effect of
                 containing x* with count and spacing held fixed, which the
                 aligned-versus-regular contrast could not isolate

Every grid arm is ``lip_ucb_grid_audited``: the reference selection draw for
draw (tests/test_oracle_audit.py) with the exact envelope kept alongside.

Usage:
    lipucb/bin/python scripts/run_revision_43.py --seeds 120 --workers 4
"""

from __future__ import annotations

import argparse
import math
import sys
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import numpy as np

from lipucb.algorithms.lip_ucb_faithful import FaithfulLiPUCB
from lipucb.experiment.registry import make_benchmark
from lipucb.experiment.runner import SingleRunConfig, run_single
from _persist import REVISION, Store, write_provenance  # noqa: E402

EXPERIMENT = "oracle_4_3"
BENCHMARK = "triangle_peak08"
XSTAR = 0.3
HORIZON = 10_000
SIGMA, DELTA, TIE_BREAK = 0.10, 0.05, "random"
VIOLATIONS = (0.5, 1.0, 2.0, 4.0, 8.0, 16.0, 32.0, 64.0)
FIRST_SEED = 1_000
# Grid arms: audit every 10th round (the exact maximum is O(C log C)); the
# exact and oracle arms compute it for their choice anyway and are audited
# every round.
GRID_AUDIT_STRIDE = 10


def geometry():
    b = make_benchmark(BENCHMARK)
    L = float(b.lipschitz_constant)
    eps_M = 2.0 ** (-FaithfulLiPUCB.scale_family(
        b.dimension, L, SIGMA, HORIZON)["M"])
    out = {}
    for q in VIOLATIONS:
        g = int(round(1.0 / (2.0 * q * eps_M / (4.0 * L)))) + 1
        rho = 1.0 / (2.0 * (g - 1))
        out[q] = dict(grid=g, rho=rho, zeta=L * rho)
    return eps_M, L, out


def shifted_anchor(seed: int, grid: int) -> float:
    """A uniformly random shift of the aligned grid, fixed by the seed."""
    h = 1.0 / (grid - 1)
    u = np.random.default_rng(np.random.SeedSequence([seed, 4_3])).uniform()
    return float((XSTAR + u * h) % 1.0)


def grid_geometry(points: np.ndarray, benchmark) -> dict:
    pts = np.unique(np.clip(points.ravel(), 0.0, 1.0))
    gaps = np.diff(np.concatenate(([0.0], pts, [1.0])))
    # Interior gaps are covered from both sides; the two boundary gaps from
    # one side only.
    rho = float(max(gaps[1:-1].max() / 2.0 if gaps.size > 2 else 0.0,
                    gaps[0], gaps[-1]))
    values = np.asarray([benchmark.evaluate(np.asarray([p])) for p in pts])
    return {"points": int(pts.size), "covering_radius": rho,
            "grid_optimum_deficit": float(benchmark.optimum_value - values.max()),
            "contains_xstar": bool(np.any(np.isclose(pts, XSTAR, atol=1e-12)))}


def build_jobs(seeds: int):
    eps_M, L, geo = geometry()
    jobs = []
    for s in range(seeds):
        seed = FIRST_SEED + s
        jobs.append(dict(arm="exact", q=None, grid=None, anchor=None,
                         tolerance=0.0, seed=seed))
        for q in VIOLATIONS:
            g, zeta = geo[q]["grid"], geo[q]["zeta"]
            jobs.append(dict(arm="oracle", q=q, grid=None, anchor=None,
                             tolerance=zeta, seed=seed))
            jobs.append(dict(arm="grid", q=q, grid=g, anchor=None,
                             tolerance=zeta, seed=seed))
            jobs.append(dict(arm="grid_aligned", q=q, grid=g, anchor=XSTAR,
                             tolerance=zeta, seed=seed))
            jobs.append(dict(arm="grid_shifted", q=q, grid=g,
                             anchor=shifted_anchor(seed, g), tolerance=zeta,
                             seed=seed))
    return jobs


def key_of(job):
    return {"experiment": EXPERIMENT, **job, "benchmark": BENCHMARK,
            "horizon": HORIZON, "sigma": SIGMA, "delta": DELTA,
            "tie_break": TIE_BREAK}


def execute(job):
    store = Store(REVISION, EXPERIMENT)
    key = key_of(job)
    record = store.load(key)
    if record is not None:
        return key, record["summary"]["final_cumulative_regret"], True
    arm, zeta = job["arm"], float(job["tolerance"])
    cfg = dict(benchmark=BENCHMARK, noise="gaussian", horizon=HORIZON,
               seed=job["seed"], noise_sigma=SIGMA, algo_sigma=SIGMA,
               delta=DELTA, output_dir=None, tie_break=TIE_BREAK)
    if arm == "exact":
        cfg["algorithm"] = "lip_ucb_exact_max"
    elif arm == "oracle":
        cfg.update(algorithm="lip_ucb_exact_max", tolerance=zeta)
    else:
        cfg.update(algorithm="lip_ucb_grid_audited",
                   grid_points_per_axis=int(job["grid"]),
                   grid_anchor=job["anchor"], require_grid_condition=False)
    err = np.zeros(HORIZON, dtype=np.float32)
    xgap = np.zeros(HORIZON, dtype=np.float32)
    grid_info = {}

    on_grid = arm.startswith("grid")
    audited = np.zeros(HORIZON, dtype=bool)

    def before(t, x, alg):
        if t == 1:
            if on_grid:
                grid_info.update(grid_geometry(alg._grid, benchmark))
            return
        if on_grid:
            # e_t <= L rho(G) holds for a grid by Lipschitz continuity alone;
            # what is measured is its realised size, so a sample suffices.
            if t % GRID_AUDIT_STRIDE:
                return
            best = alg.exact_maximum()
        else:
            best = alg.last_exact_max      # already computed for the choice
        audited[t - 1] = True
        err[t - 1] = best - float(alg.exact_envelope(x)[0])
        xgap[t - 1] = best - float(alg.exact_envelope(np.asarray([XSTAR]))[0])

    benchmark = make_benchmark(BENCHMARK)
    result = run_single(SingleRunConfig(**cfg), before_update=before)
    e, xg = err[audited].astype(float), xgap[audited].astype(float)
    tol = zeta if arm != "exact" else 0.0
    audit = {
        "zeta": zeta, "audited_rounds": int(audited.sum()),
        "error_max": float(e.max()), "error_mean": float(e.mean()),
        "error_over_zeta_max": (float(e.max() / zeta) if zeta > 0 else None),
        "rounds_error_exceeds_zeta": int(np.sum(e > tol + 1e-9)),
        "xstar_gap_mean": float(xg.mean()),
        "fraction_rounds_xstar_in_tolerance_set": float(np.mean(xg <= tol + 1e-12)),
        "grid": grid_info or None,
    }
    h = result["history"]
    store.save(key, result, extra=audit, history={
        "x": np.asarray(h["x"], dtype=np.float64),
        "reward": np.asarray(h["reward"], dtype=np.float64),
        "maximization_error": err, "xstar_gap": xgap, "audited": audited})
    return key, result["summary"]["final_cumulative_regret"], False


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, default=120)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    eps_M, L, geo = geometry()
    jobs = build_jobs(args.seeds)
    store = Store(REVISION, EXPERIMENT)
    todo = [j for j in jobs if store.load(key_of(j)) is None]
    print(f"=== 4.3 re-run: {len(jobs)} runs, {len(todo)} to run ===", flush=True)
    for q in VIOLATIONS:
        print(f"  q={q:g}: grid {geo[q]['grid']} pts, zeta={geo[q]['zeta']:.3e}")
    if args.dry_run:
        return
    write_provenance(REVISION, EXPERIMENT, {"seeds": args.seeds,
                                            "runs_to_do": len(todo)})
    # Expensive arms first so the pool drains evenly at the end.
    order = {"oracle": 0, "exact": 1, "grid_shifted": 2, "grid_aligned": 3,
             "grid": 4}
    todo.sort(key=lambda j: (order[j["arm"]], -(j["q"] or 0), j["seed"]))
    start = time.time()
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        futures = [pool.submit(execute, j) for j in todo]
        for i, fut in enumerate(as_completed(futures), 1):
            key, regret, _ = fut.result()
            if i % 50 == 0 or i == len(todo):
                el = time.time() - start
                print(f"  {i}/{len(todo)}  {el/60:.1f} min  "
                      f"eta {el/i*(len(todo)-i)/60:.0f} min", flush=True)
    print("DONE", flush=True)


if __name__ == "__main__":
    main()
