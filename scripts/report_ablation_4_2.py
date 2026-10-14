"""Aggregate Major Issue 4.2 and emit the numbers the tables and figures use.

Every quantity is recomputed from the raw run records; nothing is transcribed.
The statistics protocol, shared with 4.1 and 4.3, is in scripts/_stats.py.

Usage:
    lipucb/bin/python scripts/report_ablation_4_2.py
"""

from __future__ import annotations

import json
import statistics
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _stats import describe, pair, paired_ratio  # noqa: E402

OUT = Path("/private/tmp/claude-501/-Users-yusuke-Desktop-Program-LiP-UCB/"
           "b8366692-9ee6-43d7-8619-3ba0e8f8ed20/scratchpad")

BENCHMARKS = ("triangle_peak08", "sine_peak08")
SIGMAS = tuple(round(0.01 * 10 ** (k / 4), 4) for k in range(7))
SIGMA_MAIN = 0.10
HORIZONS = (1_000, 3_000, 10_000, 30_000)
T_A = 10_000
SWEEP_COEFFICIENTS = (0.0156, 0.0312, 0.0625, 0.125, 0.25, 0.5, 1.0, 2.0,
                      4.0, 8.0)
SWEEP_HORIZONS = (1_000, 10_000)
SWEEP_SCALES = {"triangle_peak08": (0, 2, 4, 6), "sine_peak08": (0, 1, 2, 4)}


# ------------------------------------------------------------------ load
def load_main():
    cells = {}
    for exp, arm, lvl, bench, T, sigma, seed, r in json.loads(
            (OUT / "ablation42_main.json").read_text()):
        cells.setdefault((exp, arm, lvl, bench, T, sigma), {})[seed] = r
    return cells


def load_sweep():
    cells = {}
    for arm, scale, c, bench, T, seed, r in json.loads(
            (OUT / "ablation42_sweepb.json").read_text()):
        cells.setdefault((bench, T, arm, scale, c), {})[seed] = r
    return cells


# ----------------------------------------------------------- experiment A
def experiment_a(cells):
    """Lipschitz propagation, swept against the factor that throttles it.

    The cone's reach is (max fbar - f(x_t) - gamma - L r_m)/L and gamma scales
    with sigma, so sigma sets how far the mechanism can carry information.  A
    single noise level would measure one point of this curve and call it the
    effect of the ingredient.
    """
    out = {}
    for bench in BENCHMARKS:
        for sigma in SIGMAS:
            ref, abl = pair(cells,
                            ("A", "reference", None, bench, T_A, sigma),
                            ("A", "no_propagation", None, bench, T_A, sigma))
            if ref is None:
                continue
            out[f"{bench}|{sigma}"] = {
                "sigma": sigma, "benchmark": bench,
                "reference": describe(ref), "ablated": describe(abl),
                "ratio_median": paired_ratio(ref, abl, "median"),
                "ratio_mean": paired_ratio(ref, abl, "mean"),
                "ratio_p95": paired_ratio(ref, abl, "p95")}
    return out


# ----------------------------------------------------------- experiment D
def experiment_d():
    """Is the mechanism firing at all, on the same axis as experiment A?

    An ablation that removes X and sees no change cannot separate "X does not
    matter" from "X never activated".  The gap between the maintained
    envelope and the counterfactual envelope that never leaves its cell
    measures the second directly.
    """
    out = {}
    for bench, sigma, seed, regret, rep in json.loads(
            (OUT / "ablation42_diag.json").read_text()):
        out.setdefault(f"{bench}|{sigma}", {"sigma": sigma,
                                            "benchmark": bench,
                                            "gap_domain": [], "gap_query": [],
                                            "grid_fraction": [],
                                            "rounds_fraction": []})
        e = out[f"{bench}|{sigma}"]
        e["gap_domain"].append(rep["mean_gap_over_domain"])
        e["gap_query"].append(rep["mean_gap_at_query"])
        e["grid_fraction"].append(rep["final_fraction_grid_tightened"])
        e["rounds_fraction"].append(rep["fraction_rounds_query_tightened"])
    for e in out.values():
        for k in ("gap_domain", "gap_query", "grid_fraction",
                  "rounds_fraction"):
            e[k] = describe(e[k])
    return out


# ----------------------------------------------------------- experiment B
def experiment_b(cells):
    """The multiscale family against every fixed scale, at each arm's own
    theoretical constant.

    A fixed scale has a smaller cover, hence a smaller S_M and a smaller beta.
    That was pre-registered as an advantage the reference would overcome a
    fortiori; it did not.  Experiment F repeats the comparison with the
    exploration level held equal, which is where that confound is removed.
    """
    out = {}
    for bench in BENCHMARKS:
        scales = sorted({lvl for (e, a, lvl, b, *_) in cells
                         if e == "B" and a == "single_scale" and b == bench})
        for T in HORIZONS:
            ref_key = ("B", "reference", None, bench, T, SIGMA_MAIN)
            if ref_key not in cells:
                continue
            per_scale, best = {}, None
            for m in scales:
                ref, abl = pair(cells, ref_key,
                                ("B", "single_scale", m, bench, T, SIGMA_MAIN))
                if ref is None:
                    continue
                rec = {"scale": m, "fixed": describe(abl),
                       "ratio_median": paired_ratio(ref, abl, "median"),
                       "ratio_p95": paired_ratio(ref, abl, "p95")}
                per_scale[m] = rec
                if best is None or rec["fixed"]["median"] < best[1]:
                    best = (m, rec["fixed"]["median"])
            out[f"{bench}|{T}"] = {
                "benchmark": bench, "horizon": T,
                "reference": describe(list(cells[ref_key].values())),
                "per_scale": per_scale,
                "best_scale": best[0] if best else None,
                "vs_best": per_scale[best[0]] if best else None}
    return out


# ----------------------------------------------------------- experiment C
def experiment_c(cells):
    """Recursive tightening -- the reviewer's alternative explanation."""
    out = {}
    for bench in BENCHMARKS:
        for T in HORIZONS:
            ref, abl = pair(cells,
                            ("B", "reference", None, bench, T, SIGMA_MAIN),
                            ("C", "no_recursive", None, bench, T, SIGMA_MAIN))
            if ref is None:
                continue
            out[f"{bench}|{T}"] = {
                "benchmark": bench, "horizon": T,
                "reference": describe(ref), "ablated": describe(abl),
                "ratio_median": paired_ratio(ref, abl, "median"),
                "ratio_p95": paired_ratio(ref, abl, "p95")}
    return out


# ----------------------------------------------------------- experiment E
def experiment_e():
    """What the running minimum buys, measured on the path actually taken.

    Running the two variants separately is a different experiment: they
    diverge at the first differing selection and their envelopes then describe
    different histories.  Here one algorithm chooses every point and the
    shadow is fed the same observations, so the gap is attributable.
    """
    out = {}
    for bench, T, seed, gap, query, level, cells_n in json.loads(
            (OUT / "ablation42_recursion.json").read_text()):
        e = out.setdefault(f"{bench}|{T}", {"benchmark": bench, "horizon": T,
                                            "gap": [], "query": [],
                                            "level": [], "cells": []})
        e["gap"].append(gap); e["query"].append(query)
        e["level"].append(level); e["cells"].append(cells_n)
    for e in out.values():
        e["gap_over_level"] = describe(
            [g / lv for g, lv in zip(e["gap"], e["level"])])
        for k in ("gap", "query", "level", "cells"):
            e[k] = describe(e[k])
    return out


# ----------------------------------------------------------- experiment F
def experiment_f(cells):
    """The same family comparison with the exploration level held equal.

    Two readings.  At a common C no selection happens, so the per-scale ratios
    carry no optimism.  The envelope over scales is picked on the same seeds
    it is scored on, so it is an upper bound on how well a fixed scale chosen
    in advance could do -- it is reported as such, not as a fair rival.
    """
    out = {}
    for bench in BENCHMARKS:
        arms = [("reference", None)] + [("single_scale", m)
                                        for m in SWEEP_SCALES[bench]]
        for T in SWEEP_HORIZONS:
            key = f"{bench}|{T}"
            curves, per_c = {}, {}
            ok = True
            for arm, m in arms:
                series = []
                for c in SWEEP_COEFFICIENTS:
                    cell = cells.get((bench, T, arm, m, c))
                    if not cell:
                        ok = False
                        break
                    series.append(describe(list(cell.values())))
                if not ok:
                    break
                curves["LiP-UCB" if arm == "reference" else f"m={m}"] = series
            if not ok:
                continue
            for j, c in enumerate(SWEEP_COEFFICIENTS):
                ratios = {}
                for arm, m in arms[1:]:
                    ref, fix = pair(
                        {k: v for k, v in cells.items()},
                        (bench, T, "reference", None, c),
                        (bench, T, arm, m, c))
                    ratios[f"m={m}"] = paired_ratio(ref, fix, "median")
                envelope = min(arms[1:],
                               key=lambda a: curves[f"m={a[1]}"][j]["median"])
                ref, fix = pair(cells, (bench, T, "reference", None, c),
                                (bench, T, *envelope, c))
                per_c[str(c)] = {
                    "per_scale": ratios,
                    "envelope_scale": envelope[1],
                    "vs_envelope": paired_ratio(ref, fix, "median"),
                    "vs_envelope_p95": paired_ratio(ref, fix, "p95")}
            own_best = {name: min(range(len(s)),
                                  key=lambda j: s[j]["median"])
                        for name, s in curves.items()}
            out[key] = {"benchmark": bench, "horizon": T,
                        "coefficients": list(SWEEP_COEFFICIENTS),
                        "curves": curves, "per_c": per_c,
                        "own_best_index": own_best}
    return out


# ---------------------------------------------------------------- report
def main():
    main_cells, sweep_cells = load_main(), load_sweep()
    summary = {"A": experiment_a(main_cells), "B": experiment_b(main_cells),
               "C": experiment_c(main_cells), "D": experiment_d(),
               "E": experiment_e(), "F": experiment_f(sweep_cells)}
    path = OUT / "ablation42_summary.json"
    path.write_text(json.dumps(summary, indent=1))

    def band(r):
        star = "*" if r["excludes_one"] else " "
        return f"{r['ratio']:>7.3f}{star} [{r['lo']:>6.3f},{r['hi']:>6.3f}]"

    print("=" * 78)
    print("A  Lipschitz propagation  (LiP-UCB / no-propagation, T = 1e4)")
    print("=" * 78)
    print(f"{'instance':>16}{'sigma':>8}{'n':>5}{'median ratio':>28}"
          f"{'p95 ratio':>28}")
    for bench in BENCHMARKS:
        for sigma in SIGMAS:
            e = summary["A"].get(f"{bench}|{sigma}")
            if e:
                print(f"{bench:>16}{sigma:>8.4f}"
                      f"{e['ratio_median']['n']:>5}"
                      f"{band(e['ratio_median']):>28}"
                      f"{band(e['ratio_p95']):>28}")

    print()
    print("=" * 78)
    print("D  Is the mechanism firing?  (same sigma axis as A)")
    print("=" * 78)
    print(f"{'instance':>16}{'sigma':>8}{'gap over domain':>18}"
          f"{'gap at query':>15}{'grid fraction':>15}")
    for bench in BENCHMARKS:
        for sigma in SIGMAS:
            e = summary["D"].get(f"{bench}|{sigma}")
            if e:
                print(f"{bench:>16}{sigma:>8.4f}"
                      f"{e['gap_domain']['median']:>18.5f}"
                      f"{e['gap_query']['median']:>15.6f}"
                      f"{e['grid_fraction']['median']:>15.3f}")

    print()
    print("=" * 78)
    print("B  Multiscale family, each arm at its own theoretical constant")
    print("=" * 78)
    print(f"{'instance':>16}{'T':>8}{'best m':>8}{'n':>5}"
          f"{'LiP / best fixed':>28}")
    for bench in BENCHMARKS:
        for T in HORIZONS:
            e = summary["B"].get(f"{bench}|{T}")
            if e and e["vs_best"]:
                print(f"{bench:>16}{T:>8}{e['best_scale']:>8}"
                      f"{e['vs_best']['ratio_median']['n']:>5}"
                      f"{band(e['vs_best']['ratio_median']):>28}")

    print()
    print("=" * 78)
    print("C  Recursive tightening  (LiP-UCB / no-recursion)")
    print("=" * 78)
    print(f"{'instance':>16}{'T':>8}{'n':>5}{'median ratio':>28}"
          f"{'p95 ratio':>28}")
    for bench in BENCHMARKS:
        for T in HORIZONS:
            e = summary["C"].get(f"{bench}|{T}")
            if e:
                print(f"{bench:>16}{T:>8}{e['ratio_median']['n']:>5}"
                      f"{band(e['ratio_median']):>28}"
                      f"{band(e['ratio_p95']):>28}")

    print()
    print("=" * 78)
    print("E  What the running minimum buys, on the path actually taken")
    print("=" * 78)
    print(f"{'instance':>16}{'T':>8}{'cells':>8}{'mean gap':>11}"
          f"{'envelope':>10}{'gap/level':>11}{'gap at query':>14}")
    for bench in BENCHMARKS:
        for T in HORIZONS:
            e = summary["E"].get(f"{bench}|{T}")
            if e:
                print(f"{bench:>16}{T:>8}{e['cells']['median']:>8.0f}"
                      f"{e['gap']['median']:>11.4f}"
                      f"{e['level']['median']:>10.4f}"
                      f"{e['gap_over_level']['median']:>11.4f}"
                      f"{e['query']['median']:>14.6f}")

    print()
    print("=" * 78)
    print("F  The same family comparison at a matched exploration level")
    print("=" * 78)
    for bench in BENCHMARKS:
        for T in SWEEP_HORIZONS:
            e = summary["F"].get(f"{bench}|{T}")
            if not e:
                continue
            scales = [f"m={m}" for m in SWEEP_SCALES[bench]]
            print(f"\n{bench}, T = {T}: LiP-UCB / fixed scale at the same C")
            print(f"{'C':>9}" + "".join(f"{s:>12}" for s in scales)
                  + f"{'envelope':>12}")
            for c in SWEEP_COEFFICIENTS:
                rec = e["per_c"][str(c)]
                cols = ""
                for s in scales:
                    r = rec["per_scale"][s]
                    cols += f"{r['ratio']:>11.3f}" + (
                        "*" if r["excludes_one"] else " ")
                env = rec["vs_envelope"]
                cols += f"{env['ratio']:>11.3f}" + (
                    "*" if env["excludes_one"] else " ")
                print(f"{c:>9}" + cols)
    print("\n  * = the 95% bootstrap interval excludes 1")
    print(f"\nwrote {path}")


if __name__ == "__main__":
    main()
