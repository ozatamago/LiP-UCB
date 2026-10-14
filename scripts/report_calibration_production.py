"""Aggregate Major Issue 4.1's production suite, E1-E5.

The review asks that every stochastic experiment be re-run with noise-
calibrated bonuses, that every constant and convention be stated, and that a
sensitivity check be added for a confidence multiplier and a grid resolution.
These five stages answer that; this script turns their 25,280 runs into the
numbers the tables and figures use.  Nothing is transcribed.

  E1  every method at the constants its own analysis prescribes,
      7 instances x 5 noise models x 9 methods x 40 seeds
  E2  the calibration's direction.  Each stock implementation fixes the
      constant in sigma sqrt(2 beta / n) and so assumes an implicit sigma;
      calibration should help the methods whose implicit sigma exceeds the
      true one and hurt the rest.  This is our own check that the calibration
      does what we say it does, not a request of the review.  40 seeds per
      cell; the calibrated arm is E1's own run on the same seed.
  E3  the matched-coefficient sweep in two dimensions
  E4  the best-coefficient comparison in two dimensions at n = 400, the size
      a 95th percentile needs
  E5  grid-resolution sensitivity in two dimensions

Statistics protocol: scripts/_stats.py.

Usage:
    lipucb/bin/python scripts/report_calibration_production.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _stats import describe, pair, paired_ratio  # noqa: E402

from probe_calibration_production import ALGO_SIGMA, OUT

SUITE = ("triangle_1d", "sine_1d", "triangle_peak08", "sine_peak08",
         "single_peak_2d_mid", "multi_peak_2d", "ridge_2d")
NOISES = ("gaussian", "rademacher", "uniform", "bernoulli",
          "bounded_zero_mean")
BASELINES = ("GridUCB coarse", "GridUCB matched", "HOO", "Zooming", "HCT",
             "POO", "PCT", "StoSOO")
COEFFICIENTS = (0.002, 0.004, 0.008, 0.0156, 0.0312, 0.0625, 0.125, 0.25,
                0.5, 1.0, 2.0, 4.0, 8.0)
MATCHED = ("LiP-UCB", "GridUCB matched", "HOO")

# The constant each stock implementation fixes in sigma sqrt(2 beta / n),
# read back as the sigma it thereby assumes.  The suite's true sigma is 0.1
# (0.5 under Bernoulli), so a value above that is over-exploration, which
# calibration removes, and a value below it is under-exploration, which
# calibration adds back.
IMPLICIT_SIGMA = {"Zooming": 0.50, "GridUCB matched": 1.41, "HOO": 1.00,
                  "StoSOO": 0.50, "HCT": 0.071, "POO": 0.071, "PCT": 0.071}
TRUE_SIGMA = dict(ALGO_SIGMA)


def load(stem, key):
    cells = {}
    for tag, label, bench, noise, seed, regret in json.loads(
            (OUT / stem).read_text()):
        cells.setdefault(key(tag, label, bench, noise), {})[seed] = regret
    return cells


def band(r):
    return (f"{r['ratio']:>7.3f}" + ("*" if r["excludes_one"] else " ")
            + f" [{r['lo']:>6.3f},{r['hi']:>6.3f}]")


# --------------------------------------------------------------------- E1
def experiment_1():
    cells = load("prod_e1.json", lambda t, l, b, n: (b, n, l))
    out, tally = {}, {m: {"win": 0, "loss": 0, "unresolved": 0}
                      for m in BASELINES}
    for bench in SUITE:
        for noise in NOISES:
            ref = cells.get((bench, noise, "LiP-UCB"))
            if not ref:
                continue
            entry = {"reference": describe(list(ref.values())), "vs": {}}
            for m in BASELINES:
                a, b = pair(cells, (bench, noise, "LiP-UCB"),
                            (bench, noise, m))
                if a is None:
                    continue
                rec = {"baseline": describe(b),
                       "ratio_median": paired_ratio(a, b, "median"),
                       "ratio_p95": paired_ratio(a, b, "p95")}
                entry["vs"][m] = rec
                r = rec["ratio_median"]
                tally[m]["win" if r["excludes_one"] and r["ratio"] < 1 else
                         "loss" if r["excludes_one"] else "unresolved"] += 1
            out[f"{bench}|{noise}"] = entry
    return out, tally


# --------------------------------------------------------------------- E2
def experiment_2():
    """Does calibration move each method in the direction we claim?"""
    cells = load("prod_e2.json", lambda t, l, b, n: (b, n, l, t))
    out, tally = {}, {}
    for m, implicit in IMPLICIT_SIGMA.items():
        agree = total = 0
        for bench in SUITE:
            for noise in NOISES:
                before, after = pair(cells, (bench, noise, m, "e2_before"),
                                     (bench, noise, m, "e2_after"))
                if before is None:
                    continue
                # after / before: below 1 means calibration helped.
                rec = paired_ratio(after, before, "median")
                predicted_help = implicit > TRUE_SIGMA[noise]
                observed_help = rec["ratio"] < 1.0
                predicted_same = implicit == TRUE_SIGMA[noise]
                same = abs(rec["ratio"] - 1.0) <= 1e-12
                agree += int(same if predicted_same else predicted_help == observed_help)
                total += 1
                out[f"{m}|{bench}|{noise}"] = {
                    "method": m, "benchmark": bench, "noise": noise,
                    "implicit_sigma": implicit,
                    "true_sigma": TRUE_SIGMA[noise],
                    "predicted_help": predicted_help,
                    "predicted_direction": "same" if predicted_same else
                        "lower" if predicted_help else "higher", "ratio": rec}
        tally[m] = {"agree": agree, "total": total, "implicit": implicit}
    return out, tally


# ------------------------------------------------------------------ E3-E5
def experiment_3():
    cells = load("prod_e3.json", lambda t, l, b, n: l)
    out = {}
    for m in MATCHED:
        series = []
        for c in COEFFICIENTS:
            cell = cells.get(f"{m}@{c}")
            series.append(describe(list(cell.values())) if cell else None)
        best = min((j for j, e in enumerate(series) if e),
                   key=lambda j: series[j]["median"])
        out[m] = {"coefficients": list(COEFFICIENTS), "curve": series,
                  "best_coefficient": COEFFICIENTS[best],
                  "best": series[best]}
    return out


def experiment_4():
    cells = load("prod_e4.json", lambda t, l, b, n: l.split("@")[0])
    out = {"arms": {m: describe(list(cells[m].values()))
                    for m in MATCHED if m in cells}, "vs": {}}
    for m in MATCHED[1:]:
        a, b = pair(cells, "LiP-UCB", m)
        if a is None:
            continue
        out["vs"][m] = {"ratio_median": paired_ratio(a, b, "median"),
                        "ratio_mean": paired_ratio(a, b, "mean"),
                        "ratio_p95": paired_ratio(a, b, "p95")}
    return out


def experiment_5():
    cells = load("prod_e5.json", lambda t, l, b, n: l)
    out = {"arms": {k: describe(list(v.values()))
                    for k, v in sorted(cells.items())}, "vs": {}}
    for k in cells:
        if k == "grid x1.0":
            continue
        a, b = pair(cells, k, "grid x1.0")
        out["vs"][k] = paired_ratio(a, b, "median")
    return out


# ------------------------------------------------------------------ print
def e1_completeness():
    """Every cell must hold every method at every seed before it is tabled.

    Returns the list of (instance, noise, method) cells short of 40 runs.  The
    bounded_zero_mean cells were re-run with the corrected algorithm sigma
    (0.15, Hoeffding for {-tau, +2 tau}); the other four noise models on
    09-26/27 after the originals were lost with the session scratchpad.
    """
    rows = json.loads((OUT / "prod_e1.json").read_text())
    count = {}
    for tag, label, bench, noise, seed, regret in rows:
        count.setdefault((bench, noise, label), set()).add(seed)
    labels = ("LiP-UCB",) + BASELINES
    return [(b, n, m, len(count.get((b, n, m), ())))
            for b in SUITE for n in NOISES for m in labels
            if len(count.get((b, n, m), ())) < 40]


def main_e1():
    """E1 alone, for Table 7; ``main`` needs E2-E5 as well."""
    short = e1_completeness()
    if short:
        print(f"E1 incomplete: {len(short)} of {len(SUITE) * len(NOISES) * 9}"
              f" (instance, noise, method) cells below 40 runs, e.g. {short[:3]}")
        raise SystemExit(1)
    e1, e1_tally = experiment_1()
    path = OUT / "prod_summary_e1.json"
    path.write_text(json.dumps({"E1": e1, "E1_tally": e1_tally}, indent=1))
    print(f"{'baseline':>18}{'LiP-UCB wins':>14}{'loses':>8}"
          f"{'unresolved':>12}   median ratio range over the cells")
    for m in BASELINES:
        t = e1_tally[m]
        ratios = sorted(e1[k]["vs"][m]["ratio_median"]["ratio"]
                        for k in e1 if m in e1[k]["vs"])
        print(f"{m:>18}{t['win']:>14}{t['loss']:>8}{t['unresolved']:>12}"
              f"   {ratios[0]:.3f} to {ratios[-1]:.3f}")
    print(f"\nwrote {path}")


# Runs each stage must hold before anything is tabled.  E2's calibrated arm
# is E1's run on the same seed, so only its uncalibrated arm is counted here.
EXPECTED = {"prod_e2.json": 2 * 7 * len(SUITE) * len(NOISES) * 40,
            "prod_e3.json": len(MATCHED) * len(COEFFICIENTS) * 40,
            "prod_e4.json": len(MATCHED) * 400,
            "prod_e5.json": 3 * 40}


def completeness():
    """Short stages, by the row index each driver rebuilds from the store.

    The drivers decide completion by exact key, one run at a time; the row
    index is rewritten from the store on every call, so a row count here is
    a count of key-matched runs, not of files that happen to exist."""
    short = {}
    if e1_completeness():
        short["prod_e1.json"] = "cells below 40 runs"
    for stem, n in EXPECTED.items():
        path = OUT / stem
        found = len(json.loads(path.read_text())) if path.exists() else 0
        if found != n:
            short[stem] = f"{found} of {n}"
    return short


def main():
    short = completeness()
    if short:
        raise SystemExit(f"incomplete, refusing to write: {short}")
    e1, e1_tally = experiment_1()
    e2, e2_tally = experiment_2()
    summary = {"E1": e1, "E1_tally": e1_tally, "E2": e2,
               "E2_tally": e2_tally, "E3": experiment_3(),
               "E4": experiment_4(), "E5": experiment_5()}
    path = OUT / "prod_summary.json"
    path.write_text(json.dumps(summary, indent=1))

    print("=" * 78)
    print("E1  every method at its own theoretical constants")
    print("    7 instances x 5 noise models = 35 cells, n = 40 each")
    print("=" * 78)
    print(f"{'baseline':>18}{'LiP-UCB wins':>14}{'loses':>8}"
          f"{'unresolved':>12}   median ratio range over the cells")
    for m in BASELINES:
        t = e1_tally[m]
        ratios = sorted(e1[k]["vs"][m]["ratio_median"]["ratio"]
                        for k in e1 if m in e1[k]["vs"])
        print(f"{m:>18}{t['win']:>14}{t['loss']:>8}{t['unresolved']:>12}"
              f"   {ratios[0]:.3f} to {ratios[-1]:.3f}")
    print("\n  a win is a paired median ratio below 1 whose 95% bootstrap"
          "\n  interval excludes 1; unresolved cells are counted, not hidden")

    print()
    print("=" * 78)
    print("E1  detail: Gaussian noise, LiP-UCB / baseline")
    print("=" * 78)
    print(f"{'instance':>20}" + "".join(f"{m.split()[0][:7]:>9}"
                                        for m in BASELINES))
    for bench in SUITE:
        e = e1.get(f"{bench}|gaussian")
        if not e:
            continue
        cols = ""
        for m in BASELINES:
            r = e["vs"].get(m)
            cols += (f"{r['ratio_median']['ratio']:>8.2f}"
                     + ("*" if r["ratio_median"]["excludes_one"] else " ")
                     ) if r else f"{'--':>9}"
        print(f"{bench:>20}{cols}")
    print("  (GridUCB coarse and GridUCB matched are the first two columns)")

    print()
    print("=" * 78)
    print("E2  does calibration move each method the way we claim?")
    print("=" * 78)
    print(f"{'method':>18}{'implicit sigma':>16}{'predicted':>16}"
          f"{'cells agreeing':>16}")
    for m, t in e2_tally.items():
        # The prediction is per cell, because the true sigma is 0.5 under
        # Bernoulli and 0.1 elsewhere; a method whose implicit sigma sits
        # between the two is predicted to improve on some cells and worsen on
        # others, and a single-word column would misreport it.
        helped = sum(1 for k, v in e2.items()
                     if v["method"] == m and v["predicted_help"])
        neutral = sum(v.get("predicted_direction") == "same" for v in e2.values()
                      if v["method"] == m)
        direction = (f"helps {helped}, same {neutral}" if neutral else
                     "helps" if helped == t["total"] else
                     "hurts" if helped == 0 else f"helps {helped}/{t['total']}")
        share = f"{t['agree']}/{t['total']}"
        print(f"{m:>18}{t['implicit']:>16.3f}{direction:>16}{share:>16}")

    print()
    print("=" * 78)
    print("E3  matched coefficient in two dimensions (single_peak_2d_mid)")
    print("=" * 78)
    print(f"{'method':>18}" + "".join(f"{c:>9}" for c in COEFFICIENTS)
          + f"{'best C':>9}")
    for m in MATCHED:
        e = summary["E3"][m]
        print(f"{m:>18}" + "".join(
            f"{x['median']:>9.1f}" if x else f"{'--':>9}"
            for x in e["curve"]) + f"{e['best_coefficient']:>9}")

    print()
    print("=" * 78)
    print("E4  best coefficient in two dimensions, n = 400")
    print("=" * 78)
    print(f"{'method':>18}{'mean':>9}{'median [IQR]':>24}{'p95':>9}")
    for m in MATCHED:
        d = summary["E4"]["arms"].get(m)
        if d:
            spread = f"{d['median']:.1f} [{d['q1']:.1f}, {d['q3']:.1f}]"
            print(f"{m:>18}{d['mean']:>9.1f}{spread:>24}{d['p95']:>9.1f}")
    for m, v in summary["E4"]["vs"].items():
        print(f"  LiP-UCB / {m}: median {band(v['ratio_median'])}   "
              f"p95 {band(v['ratio_p95'])}")

    print()
    print("=" * 78)
    print("E5  grid-resolution sensitivity in two dimensions")
    print("=" * 78)
    print(f"{'arm':>18}{'mean':>9}{'median':>9}{'p95':>9}"
          f"{'ratio to full grid':>28}")
    for k, d in summary["E5"]["arms"].items():
        v = summary["E5"]["vs"].get(k)
        print(f"{k:>18}{d['mean']:>9.1f}{d['median']:>9.1f}{d['p95']:>9.1f}"
              + (f"{band(v):>28}" if v else f"{'---':>28}"))
    print(f"\nwrote {path}")


if __name__ == "__main__":
    if "--only" in sys.argv and sys.argv[sys.argv.index("--only") + 1] == "e1":
        main_e1()
    else:
        main()
