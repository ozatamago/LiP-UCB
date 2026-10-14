"""Experiment G: is more than one scale ever the binding constraint?

Major Issue 4.2 found that the multiscale family does not match the best
fixed scale, and that the deficit survives matching the exploration level.
Two readings remain open:

  (a) a balance effect -- a single scale happens to explore a better amount,
  (b) the family is unnecessary -- the extra scales never bind, so LiP-UCB
      did not need to be multiscale in the first place.

This measures (b) directly. At every round it records which scale's cone
determines the envelope at the point the algorithm actually selects. If one
scale binds in essentially every round, the others are inert and the family
buys nothing on this instance; if the binding scale moves with the round, the
family is doing something a single member could not, and the deficit has to
be explained elsewhere.

The run is the reference algorithm, unmodified: the diagnostic is observation
only, and a test asserts the trajectory is bit-identical with it on and off.

Usage:
    lipucb/bin/python scripts/probe_binding_scale.py --seeds 20
"""

from __future__ import annotations

import argparse
import json
import statistics
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import numpy as np

from lipucb.experiment.registry import make_benchmark, make_noise

OUT = Path("/private/tmp/claude-501/-Users-yusuke-Desktop-Program-LiP-UCB/"
           "b8366692-9ee6-43d7-8619-3ba0e8f8ed20/scratchpad")
BENCHMARKS = ("triangle_peak08", "sine_peak08")
HORIZONS = (1_000, 10_000)
SIGMA, DELTA, TIE_BREAK = 0.10, 0.05, "random"
# The coefficients the earlier sweep found each arm settles at, plus the
# reference's own best. Binding structure could differ between the level the
# family prefers and the level a fixed scale prefers.
COEFFICIENTS = (0.0625, 1.0)


def job(spec):
    from lipucb.algorithms.lip_ucb_faithful import FaithfulLiPUCB
    bench_name, horizon, coefficient, seed = spec
    benchmark = make_benchmark(bench_name)
    noise = make_noise("gaussian", SIGMA)
    algo = FaithfulLiPUCB(
        bounds=benchmark.bounds, horizon=horizon,
        lipschitz_constant=float(benchmark.lipschitz_constant),
        sigma=SIGMA, delta=DELTA, tie_break=TIE_BREAK,
        beta_coefficient=coefficient,
        rng=np.random.default_rng(seed), binding_scale=True)
    rng = np.random.default_rng(seed + 500_000)
    regret = 0.0
    best = float(benchmark.optimum_value)
    for t in range(1, horizon + 1):
        x = algo.pull(t)
        regret += best - float(benchmark.evaluate(x))
        algo.receive_reward(t, noise.observe(benchmark.evaluate(x), rng))
    report = algo.binding_scale_report()
    return (bench_name, horizon, coefficient, seed, regret, algo.M, report)


def main():
    raise SystemExit(
        "Superseded on 2026-09-26 by scripts/run_revision_42.py (diagnostic G rides on experiment I). This driver\n"
        "writes to a purged session scratchpad and predates the audit in\n"
        "paper/manuscript_revision/rerun_audit_4_2_4_3_2026_09_26.md; it is\n"
        "kept only as a record of how the earlier numbers were produced.")
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, default=20)
    args = ap.parse_args()

    jobs = [(b, T, c, 3_000 + s)
            for b in BENCHMARKS for T in HORIZONS for c in COEFFICIENTS
            for s in range(args.seeds)]
    path = OUT / "binding_scale.json"
    rows = json.loads(path.read_text()) if path.exists() else []
    done = {tuple(r[:4]) for r in rows}
    todo = [j for j in jobs if j not in done]
    print("=== 4.2 EXPERIMENT G: which scale binds at the selected point ===")
    print(f"{len(jobs)} runs ({len(todo)} to run)", flush=True)
    with ProcessPoolExecutor(max_workers=6) as pool:
        for i, row in enumerate(pool.map(job, todo, chunksize=1), 1):
            rows.append(row)
            if i % 10 == 0:
                path.write_text(json.dumps(rows))
                print(f"  {i}/{len(todo)}", flush=True)
    path.write_text(json.dumps(rows))

    table = {}
    for bench, horizon, c, seed, regret, M, report in rows:
        table.setdefault((bench, horizon, c), []).append((M, report))
    for bench in BENCHMARKS:
        for horizon in HORIZONS:
            for c in COEFFICIENTS:
                entries = table.get((bench, horizon, c))
                if not entries:
                    continue
                M = entries[0][0]
                print(f"\n{bench}, T = {horizon}, C = {c}  (M = {M}, "
                      f"n = {len(entries)})")
                ceiling = statistics.median(
                    r["ceiling_share"] for _, r in entries)
                distinct = statistics.median(
                    r["distinct_binding_scales"] for _, r in entries)
                print(f"  ceiling binds in {ceiling:.3f} of rounds; "
                      f"distinct binding scales (median) {distinct:.0f}")
                scales = sorted(
                    {int(k) for _, r in entries for k in r["share_by_scale"]})
                head = "".join(f"{m:>8}" for m in scales)
                print(f"  {'scale':>8}{head}")
                # Means, not medians: a median taken per column does not
                # sum to one, so a column-wise median table cannot be read
                # as a distribution.
                shares = [statistics.fmean(
                    r["share_by_scale"].get(str(m), 0.0) for _, r in entries)
                    for m in scales]
                print(f"  {'share':>8}" + "".join(f"{v:>8.3f}"
                                                  for v in shares))
                deciles = [statistics.median(
                    r["by_decile"][k] for _, r in entries
                    if not np.isnan(r["by_decile"][k])) for k in range(10)]
                print("  mean binding scale by decile of rounds: "
                      + " ".join(f"{v:.2f}" for v in deciles))
    print("\nDONE", flush=True)


if __name__ == "__main__":
    main()
