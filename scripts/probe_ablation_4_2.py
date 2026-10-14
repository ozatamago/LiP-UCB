"""Major Issue 4.2: does the advertised mechanism cause the gain?

Four experiments, each pairing an ingredient with the factor that governs how
much that ingredient can buy. A one-factor-at-a-time design that holds the
governing factor fixed measures nothing; three retracted conclusions in this
project came from exactly that.

  A  Lipschitz propagation  x  noise scale sigma
       The cone reaches (1 - f(x_t) - gamma - L r_m)/L, and gamma is
       proportional to sigma, so the noise level throttles the mechanism.
       Variant C removes the cone and keeps everything else; its cover is
       unchanged, so S_M and hence beta are identical to the reference and no
       matched-beta sweep is needed.

  B  Multiscale family  x  near-optimality dimension  x  horizon
       The claim is adaptivity: match the best fixed scale without knowing
       it. The best scale moves with T, so a single horizon cannot test it.
       A single-scale variant has a SMALLER cover, hence a smaller beta and
       an advantage; if the reference matches it anyway, the claim holds a
       fortiori and no matched-beta sweep is needed.

  C  Recursive tightening  x  horizon
       Named by the review as an alternative explanation. Confirmatory.

  D  Diagnostic: is the mechanism firing at all?
       An ablation shows that removing X changes performance; it cannot
       distinguish "X does not matter" from "X never activated". The
       counterfactual envelope that never leaves a cell gives the second.

Instances have f* = 0.8: at f* = 1 the envelope's ceiling is attained, the
maximum of fbar_t is identically 1, and the selection rule degenerates to
tie-breaking -- which is precisely what these ablations perturb.

Usage:
    lipucb/bin/python scripts/probe_ablation_4_2.py --stage pilot --seeds 12
    lipucb/bin/python scripts/probe_ablation_4_2.py --stage main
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

BENCHMARKS = ("triangle_peak08", "sine_peak08")
DELTA = 0.05
TIE_BREAK = "random"

# Experiment A: seven half-decade steps. sigma = 0 is excluded; the diagnostic
# shows sigma = 0.01 already carries essentially the whole propagation effect
# (domain-mean gap 0.0825 against 0.0834 at sigma = 0).
SIGMAS = tuple(round(0.01 * 10 ** (k / 4), 4) for k in range(7))
SIGMA_MAIN = 0.10
HORIZONS = (1_000, 3_000, 10_000, 30_000)
T_A = 10_000

OUT = Path("/private/tmp/claude-501/-Users-yusuke-Desktop-Program-LiP-UCB/"
           "b8366692-9ee6-43d7-8619-3ba0e8f8ed20/scratchpad")


def max_scale(bench: str) -> int:
    """Largest scale index over the horizon scan, from the largest horizon."""
    b = make_benchmark(bench)
    return FaithfulLiPUCB.scale_family(
        b.dimension, float(b.lipschitz_constant), SIGMA_MAIN, max(HORIZONS))["M"]


def pinned_grid(bench: str) -> int:
    """Argmax resolution, fixed across the horizon scan.

    The default resolution is itself a function of T, so a horizon scan would
    otherwise move the scale family and the candidate grid together. Pinning
    at the largest horizon keeps the finite-grid condition satisfied at every
    smaller one, since eps_M only grows as T falls.
    """
    b = make_benchmark(bench)
    return FaithfulLiPUCB.default_grid_points_per_axis(
        b.dimension, float(b.lipschitz_constant), SIGMA_MAIN, max(HORIZONS))


def job(spec):
    exp, arm, level, bench, horizon, sigma, seed = spec
    cfg = dict(benchmark=bench, noise="gaussian", horizon=horizon, seed=seed,
               noise_sigma=sigma, algo_sigma=sigma, delta=DELTA,
               output_dir=None, tie_break=TIE_BREAK)
    if arm == "reference":
        cfg["algorithm"] = "lip_ucb_faithful"
    elif arm == "no_propagation":
        cfg.update(algorithm="lip_ucb_no_propagation",
                   local_index="cone_truncated")
    elif arm == "single_scale":
        cfg.update(algorithm="lip_ucb_single_scale", scale=int(level),
                   allow_scale_beyond_M=True)
    elif arm == "no_recursive":
        cfg["algorithm"] = "lip_ucb_no_recursive"
    else:
        raise ValueError(arm)
    if exp in ("B", "C"):
        cfg.update(grid_points_per_axis=pinned_grid(bench))
    result = run_single(SingleRunConfig(**cfg))
    return (exp, arm, level, bench, horizon, sigma, seed,
            float(result["summary"]["final_cumulative_regret"]))


def build_jobs(seeds_a, seeds_b, seeds_c, first_seed):
    # Experiment C is compared against experiment B's reference arm, so the
    # paired test can only use the seeds the two have in common. Running C
    # deeper than B would silently discard the extra runs.
    if seeds_c > seeds_b:
        print(f"  seeds_b raised {seeds_b} -> {seeds_c}: experiment C pairs "
              f"against experiment B's reference arm", flush=True)
        seeds_b = seeds_c
    jobs = []
    for bench in BENCHMARKS:
        for sigma in SIGMAS:                                   # experiment A
            for arm in ("reference", "no_propagation"):
                jobs += [("A", arm, None, bench, T_A, sigma, first_seed + s)
                         for s in range(seeds_a)]
        M = max_scale(bench)
        for horizon in HORIZONS:                               # experiment B
            jobs += [("B", "reference", None, bench, horizon, SIGMA_MAIN,
                      first_seed + s) for s in range(seeds_b)]
            for m in range(M + 1):
                jobs += [("B", "single_scale", m, bench, horizon, SIGMA_MAIN,
                          first_seed + s) for s in range(seeds_b)]
            jobs += [("C", "no_recursive", None, bench, horizon, SIGMA_MAIN,
                      first_seed + s) for s in range(seeds_c)]
    return jobs


def run_jobs(jobs, path):
    rows = json.loads(path.read_text()) if path.exists() else []
    done = {tuple(r[:7]) for r in rows}
    todo = [j for j in jobs if j not in done]
    print(f"{len(jobs)} runs ({len(todo)} to run) -> {path}", flush=True)
    with ProcessPoolExecutor(max_workers=6) as pool:
        for i, row in enumerate(pool.map(job, todo, chunksize=1), 1):
            rows.append(row)
            if i % 100 == 0:
                path.write_text(json.dumps(rows))
                print(f"  {i}/{len(todo)}", flush=True)
    path.write_text(json.dumps(rows))
    return rows


def required_n(mu, sd):
    return math.inf if mu == 0 else math.ceil(((1.96 + 0.84) * sd / abs(mu)) ** 2)


def stage_pilot(seeds):
    print("=== 4.2 PILOT ===")
    for bench in BENCHMARKS:
        print(f"  {bench}: scales 0..{max_scale(bench)}, "
              f"pinned argmax grid {pinned_grid(bench)}")
    print(f"  sigma levels: {SIGMAS}")
    rows = run_jobs(build_jobs(seeds, seeds, seeds, 0), OUT / "ablation42_pilot.json")
    tab = {}
    for exp, arm, level, bench, horizon, sigma, seed, r in rows:
        tab.setdefault((exp, arm, level, bench, horizon, sigma), {})[seed] = r

    def contrast(key_a, key_b, label):
        a, b = tab[key_a], tab[key_b]
        ks = sorted(set(a) & set(b))
        d = [math.log(a[s]) - math.log(b[s]) for s in ks]
        mu, sd = statistics.fmean(d), statistics.stdev(d)
        print(f"{label:>46}{math.exp(mu):>9.3f}{sd:>9.3f}{required_n(mu, sd):>10}")

    print(f"\n{'contrast (reference / variant)':>46}{'ratio':>9}{'sd(log)':>9}{'n':>10}")
    for bench in BENCHMARKS:
        for sigma in SIGMAS:
            contrast(("A", "reference", None, bench, T_A, sigma),
                     ("A", "no_propagation", None, bench, T_A, sigma),
                     f"A {bench} sigma={sigma}")
    for bench in BENCHMARKS:
        for horizon in HORIZONS:
            contrast(("B", "reference", None, bench, horizon, SIGMA_MAIN),
                     ("C", "no_recursive", None, bench, horizon, SIGMA_MAIN),
                     f"C {bench} T={horizon}")
    print("\nDONE", flush=True)


def _pilot_table():
    rows = json.loads((OUT / "ablation42_pilot.json").read_text())
    tab = {}
    for exp, arm, level, bench, horizon, sigma, seed, r in rows:
        tab.setdefault((exp, arm, level, bench, horizon, sigma), {})[seed] = r
    return tab


def _required(tab, key_a, key_b):
    a, b = tab.get(key_a), tab.get(key_b)
    if not a or not b:
        return None
    ks = sorted(set(a) & set(b))
    d = [math.log(a[s]) - math.log(b[s]) for s in ks]
    mu, sd = statistics.fmean(d), statistics.stdev(d)
    return required_n(mu, sd)


def seeds_from_pilot():
    """Derive each experiment's seed count from the pilot's dispersion.

    Floors and caps are deliberate. The floor keeps the 95th percentile
    estimable: on the near-symmetric distributions these runs produce, the
    distribution-free interval at n = 120 is a few percent wide, and the
    paper's bound is a quantile, so the headline experiment is not run below
    that. The cap stops a near-null contrast -- where the required n diverges
    because the effect is zero, not because it is unresolved -- from setting
    the budget; such a contrast is reported as an equivalence statement
    instead.
    """
    tab = _pilot_table()
    needs = {"A": [], "B": [], "C": []}
    for bench in BENCHMARKS:
        for sigma in SIGMAS:
            n = _required(tab, ("A", "reference", None, bench, T_A, sigma),
                          ("A", "no_propagation", None, bench, T_A, sigma))
            if n is not None and math.isfinite(n):
                needs["A"].append((n, f"sigma={sigma}", bench))
        M = max_scale(bench)
        for horizon in HORIZONS:
            ref = ("B", "reference", None, bench, horizon, SIGMA_MAIN)
            # The claim is "matches the BEST fixed scale", so the contrast that
            # sets the budget is against whichever scale wins at this horizon.
            best, best_m = None, None
            for m in range(M + 1):
                key = ("B", "single_scale", m, bench, horizon, SIGMA_MAIN)
                if key in tab:
                    med = statistics.median(tab[key].values())
                    if best is None or med < best:
                        best, best_m = med, m
            if best_m is not None:
                n = _required(tab, ref,
                              ("B", "single_scale", best_m, bench, horizon,
                               SIGMA_MAIN))
                if n is not None and math.isfinite(n):
                    needs["B"].append((n, f"T={horizon} best m={best_m}", bench))
            n = _required(tab, ref,
                          ("C", "no_recursive", None, bench, horizon, SIGMA_MAIN))
            if n is not None and math.isfinite(n):
                needs["C"].append((n, f"T={horizon}", bench))

    floors = {"A": 120, "B": 40, "C": 40}
    caps = {"A": 300, "B": 120, "C": 120}
    chosen = {}
    print(f"{'experiment':>11}{'hardest resolved contrast':>34}"
          f"{'n needed':>10}{'chosen':>8}")
    for exp in ("A", "B", "C"):
        if needs[exp]:
            n, label, bench = max(needs[exp])
        else:
            n, label, bench = 0, "none resolved", "--"
        chosen[exp] = int(min(caps[exp], max(floors[exp], n)))
        print(f"{exp:>11}{f'{bench} {label}':>34}{n:>10}{chosen[exp]:>8}")
    return chosen


def stage_main_auto():
    chosen = seeds_from_pilot()
    print(flush=True)
    run_jobs(build_jobs(chosen["A"], chosen["B"], chosen["C"], 1_000),
             OUT / "ablation42_main.json")


# ----------------------------------------------------------- experiment D
DIAG_SEEDS = 20


def diag_job(spec):
    bench, sigma, seed = spec
    result = run_single(SingleRunConfig(
        benchmark=bench, noise="gaussian", horizon=T_A, seed=seed,
        noise_sigma=sigma, algo_sigma=sigma, delta=DELTA, output_dir=None,
        algorithm="lip_ucb_faithful", tie_break=TIE_BREAK,
        propagation_gap=True))
    report = result["summary"]["propagation_report"]
    return (bench, sigma, seed,
            float(result["summary"]["final_cumulative_regret"]), report)


def stage_diagnostic(seeds):
    """Is the mechanism firing, and does its activity track the ablation?

    An ablation shows that removing the cone changes performance; it cannot
    distinguish "the cone does not matter" from "the cone never activated".
    This measures the second directly, as the gap between the maintained
    envelope and the counterfactual envelope that never leaves a cell. The
    two experiments share a horizontal axis, so the question "does the
    mechanism's activity move with the performance difference" can be read
    off rather than argued.
    """
    jobs = [(bench, sigma, 1_000 + s)
            for bench in BENCHMARKS for sigma in SIGMAS for s in range(seeds)]
    path = OUT / "ablation42_diag.json"
    rows = json.loads(path.read_text()) if path.exists() else []
    done = {(b, sg, sd) for b, sg, sd, _, _ in rows}
    todo = [j for j in jobs if j not in done]
    print(f"=== 4.2 EXPERIMENT D (diagnostic) ===")
    print(f"{len(jobs)} runs ({len(todo)} to run) -> {path}", flush=True)
    with ProcessPoolExecutor(max_workers=6) as pool:
        for i, row in enumerate(pool.map(diag_job, todo, chunksize=1), 1):
            rows.append(row)
            if i % 20 == 0:
                path.write_text(json.dumps(rows))
                print(f"  {i}/{len(todo)}", flush=True)
    path.write_text(json.dumps(rows))

    table = {}
    for bench, sigma, seed, regret, report in rows:
        table.setdefault((bench, sigma), []).append((regret, report))
    print(f"\n{'instance':>16}{'sigma':>9}{'regret':>9}"
          f"{'domain-mean gap':>17}{'grid fraction':>15}{'query rounds':>14}")
    for bench in BENCHMARKS:
        for sigma in SIGMAS:
            entries = table[(bench, sigma)]
            reg = statistics.median(r for r, _ in entries)
            gap = statistics.median(p["mean_gap_over_domain"] for _, p in entries)
            frac = statistics.median(
                p["final_fraction_grid_tightened"] for _, p in entries)
            qr = statistics.median(
                p["fraction_rounds_query_tightened"] for _, p in entries)
            print(f"{bench:>16}{sigma:>9.4f}{reg:>9.1f}{gap:>17.5f}"
                  f"{frac:>15.3f}{qr:>14.3f}")
    print("\nDONE", flush=True)


# ------------------------------------- experiment E: value of the running min
def recursion_job(spec):
    """Run the reference and shadow the same data with a no-recursion envelope.

    The counterfactual has to be taken ON THE PATH THE ALGORITHM ACTUALLY
    TOOK. Running the two variants separately is not the same experiment:
    they diverge at the first differing selection, after which their
    envelopes describe different histories. Here the reference chooses every
    point and the shadow is fed the same observations, so

        gap(x) = gbar_t(x) - fbar_t(x) >= 0

    is exactly what the minimum with the past buys at x at round t.
    """
    import numpy as np
    from lipucb.algorithms.lip_ucb_ablations import NoRecursiveLiPUCB
    from lipucb.algorithms.lip_ucb_faithful import FaithfulLiPUCB
    from lipucb.experiment.registry import make_benchmark, make_noise

    bench_name, horizon, seed = spec
    benchmark = make_benchmark(bench_name)
    noise = make_noise("gaussian", SIGMA_MAIN)
    common = dict(bounds=benchmark.bounds, horizon=horizon,
                  lipschitz_constant=float(benchmark.lipschitz_constant),
                  sigma=SIGMA_MAIN, delta=DELTA, tie_break=TIE_BREAK)
    ref = FaithfulLiPUCB(rng=np.random.default_rng(seed), **common)
    shadow = NoRecursiveLiPUCB(rng=np.random.default_rng(seed), **common)

    rng = np.random.default_rng(seed + 500_000)
    gaps, levels, cells, at_query = [], [], [], []
    for t in range(1, horizon + 1):
        x = ref.pull(t)
        reward = noise.observe(benchmark.evaluate(x), rng)
        ref.receive_reward(t, reward)
        shadow._last_point = x
        shadow.receive_reward(t, reward)
        if t % 10 == 0:                       # subsample; the series is smooth
            gap = shadow._envelope - ref._envelope
            index = int(np.argmin(
                np.linalg.norm(ref._grid - x[None, :], axis=1)))
            gaps.append(float(gap.mean()))
            at_query.append(float(gap[index]))
            levels.append(float(ref._envelope.mean()))
            cells.append(int(shadow._cell_count))
    return (bench_name, horizon, seed, float(np.mean(gaps)),
            float(np.mean(at_query)), float(np.mean(levels)), cells[-1])


def stage_recursion(seeds):
    jobs = [(bench, T, 1_000 + s)
            for bench in BENCHMARKS for T in HORIZONS for s in range(seeds)]
    path = OUT / "ablation42_recursion.json"
    rows = json.loads(path.read_text()) if path.exists() else []
    done = {(b, T, s) for b, T, s, *_ in rows}
    todo = [j for j in jobs if j not in done]
    print("=== 4.2 EXPERIMENT E: what the running minimum buys ===")
    print(f"{len(jobs)} runs ({len(todo)} to run)", flush=True)
    with ProcessPoolExecutor(max_workers=6) as pool:
        for i, row in enumerate(pool.map(recursion_job, todo, chunksize=1), 1):
            rows.append(row)
            if i % 10 == 0:
                path.write_text(json.dumps(rows))
                print(f"  {i}/{len(todo)}", flush=True)
    path.write_text(json.dumps(rows))

    table = {}
    for bench, T, seed, gap, query, level, cells in rows:
        table.setdefault((bench, T), []).append((gap, query, level, cells))
    print(f"\n{'instance':>16}{'T':>8}{'cells':>8}{'mean gap':>11}"
          f"{'envelope':>10}{'gap/level':>11}{'gap at query':>14}"
          f"{'regret ratio':>14}")
    ratio = {("triangle_peak08", 1000): 0.981, ("triangle_peak08", 3000): 0.985,
             ("triangle_peak08", 10000): 0.975, ("triangle_peak08", 30000): 0.978,
             ("sine_peak08", 1000): 0.896, ("sine_peak08", 3000): 0.932,
             ("sine_peak08", 10000): 0.945, ("sine_peak08", 30000): 0.966}
    for bench in BENCHMARKS:
        for T in HORIZONS:
            entries = table[(bench, T)]
            g = statistics.median(e[0] for e in entries)
            q = statistics.median(e[1] for e in entries)
            lv = statistics.median(e[2] for e in entries)
            c = statistics.median(e[3] for e in entries)
            print(f"{bench:>16}{T:>8}{c:>8.0f}{g:>11.5f}{lv:>10.4f}"
                  f"{g/lv:>11.4f}{q:>14.5f}"
                  f"{ratio.get((bench, T), float('nan')):>14.3f}")
    print("\nDONE", flush=True)


# --------------------------- experiment F: is experiment B an artefact of C?
SWEEP_HORIZONS = (1_000, 10_000)
SWEEP_SCALES = {"triangle_peak08": (0, 2, 4, 6),
                "sine_peak08": (0, 1, 2, 4)}
SWEEP_COEFFICIENTS = (0.0156, 0.0312, 0.0625, 0.125, 0.25, 0.5, 1.0, 2.0,
                      4.0, 8.0)


def sweep_job(spec):
    arm, scale, coefficient, bench, horizon, seed = spec
    cfg = dict(benchmark=bench, noise="gaussian", horizon=horizon, seed=seed,
               noise_sigma=SIGMA_MAIN, algo_sigma=SIGMA_MAIN, delta=DELTA,
               output_dir=None, tie_break=TIE_BREAK,
               beta_coefficient=coefficient,
               grid_points_per_axis=pinned_grid(bench))
    if arm == "reference":
        cfg["algorithm"] = "lip_ucb_faithful"
    else:
        cfg.update(algorithm="lip_ucb_single_scale", scale=int(scale),
                   allow_scale_beyond_M=True)
    result = run_single(SingleRunConfig(**cfg))
    return (arm, scale, coefficient, bench, horizon, seed,
            float(result["summary"]["final_cumulative_regret"]))


def stage_sweep_b(seeds):
    """Does the multiscale family lose only because it explores more?

    Experiment B compares each arm at the constants its own analysis gives.
    A single fixed scale has a smaller cover, hence a smaller S_M, hence a
    smaller beta -- and also fewer cells to visit. If the reference's deficit
    is the price of an over-conservative exploration level rather than a
    property of the family, then giving every arm the same
    beta_t = C log(t+1) and comparing each at its own best C should remove it.
    """
    jobs = []
    for bench in BENCHMARKS:
        for horizon in SWEEP_HORIZONS:
            for c in SWEEP_COEFFICIENTS:
                jobs += [("reference", None, c, bench, horizon, 2_000 + s)
                         for s in range(seeds)]
                for m in SWEEP_SCALES[bench]:
                    jobs += [("single_scale", m, c, bench, horizon, 2_000 + s)
                             for s in range(seeds)]
    path = OUT / "ablation42_sweepb.json"
    rows = json.loads(path.read_text()) if path.exists() else []
    done = {tuple(r[:6]) for r in rows}
    todo = [j for j in jobs if j not in done]
    print("=== 4.2 EXPERIMENT F: multiscale family at matched exploration ===")
    print(f"{len(jobs)} runs ({len(todo)} to run)", flush=True)
    with ProcessPoolExecutor(max_workers=6) as pool:
        for i, row in enumerate(pool.map(sweep_job, todo, chunksize=1), 1):
            rows.append(row)
            if i % 100 == 0:
                path.write_text(json.dumps(rows))
                print(f"  {i}/{len(todo)}", flush=True)
    path.write_text(json.dumps(rows))

    tab = {}
    for arm, scale, c, bench, horizon, seed, r in rows:
        tab.setdefault((bench, horizon, arm, scale, c), {})[seed] = r
    for bench in BENCHMARKS:
        for horizon in SWEEP_HORIZONS:
            print(f"\n{bench}, T = {horizon}: median regret against C")
            head = "".join(f"{c:>9}" for c in SWEEP_COEFFICIENTS)
            print(f"{'arm':>16}{head}{'best C':>9}{'best':>9}")
            best = {}
            for arm, scale in [("reference", None)] + [
                    ("single_scale", m) for m in SWEEP_SCALES[bench]]:
                meds = [statistics.median(
                    tab[(bench, horizon, arm, scale, c)].values())
                    for c in SWEEP_COEFFICIENTS]
                i = min(range(len(meds)), key=lambda j: meds[j])
                best[(arm, scale)] = (SWEEP_COEFFICIENTS[i], meds[i])
                label = "LiP-UCB" if arm == "reference" else f"fixed m={scale}"
                print(f"{label:>16}" + "".join(f"{v:>9.1f}" for v in meds)
                      + f"{SWEEP_COEFFICIENTS[i]:>9}{meds[i]:>9.1f}")
            ref_c, ref_v = best[("reference", None)]
            rival = min((v for k, v in best.items() if k[0] != "reference"),
                        key=lambda kv: kv[1])
            print(f"{'LiP / best fixed':>16}{ref_v / rival[1]:>9.3f}"
                  f"   (at own best C: {ref_c} vs {rival[0]})")
    print("\nDONE", flush=True)


def main():
    raise SystemExit(
        "Superseded on 2026-09-26 by scripts/run_revision_42.py. This driver\n"
        "writes to a purged session scratchpad and predates the audit in\n"
        "paper/manuscript_revision/rerun_audit_4_2_4_3_2026_09_26.md; it is\n"
        "kept only as a record of how the earlier numbers were produced.")
    ap = argparse.ArgumentParser()
    ap.add_argument("--stage", required=True, choices=("pilot", "main", "main_auto", "diagnostic", "recursion", "sweep_b"))
    ap.add_argument("--seeds", type=int, default=12)
    ap.add_argument("--seeds-a", type=int, default=120)
    ap.add_argument("--seeds-b", type=int, default=40)
    ap.add_argument("--seeds-c", type=int, default=40)
    ap.add_argument("--seeds-d", type=int, default=DIAG_SEEDS)
    ap.add_argument("--seeds-e", type=int, default=10)
    args = ap.parse_args()
    if args.stage == "pilot":
        stage_pilot(args.seeds)
    elif args.stage == "sweep_b":
        stage_sweep_b(args.seeds_b)
    elif args.stage == "recursion":
        stage_recursion(args.seeds_e)
    elif args.stage == "diagnostic":
        stage_diagnostic(args.seeds_d)
    elif args.stage == "main_auto":
        stage_main_auto()
        print("DONE", flush=True)
    else:
        run_jobs(build_jobs(args.seeds_a, args.seeds_b, args.seeds_c, 1_000),
                 OUT / "ablation42_main.json")
        print("DONE", flush=True)


if __name__ == "__main__":
    main()
