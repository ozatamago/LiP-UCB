"""Aggregate experiment F (4.2): multiscale family at matched exploration.

The built-in report in probe_ablation_4_2.py prints medians only, and picks
each arm's best C on the same seeds it then evaluates on.  This script adds
the two readings that carry a claim:

  (a) at each common C, LiP-UCB against the best fixed scale at that same C
      -- no selection is involved, so no split is needed;
  (b) C chosen on a tuning half of the seeds, the ratio evaluated on the
      disjoint half, with a seed-paired percentile bootstrap.
"""
import json
import statistics
import sys
from pathlib import Path

import numpy as np

SWEEP_COEFFICIENTS = (0.0156, 0.0312, 0.0625, 0.125, 0.25, 0.5, 1.0, 2.0,
                      4.0, 8.0)
SWEEP_HORIZONS = (1_000, 10_000)
SWEEP_SCALES = {"triangle_peak08": (0, 2, 4, 6), "sine_peak08": (0, 1, 2, 4)}
BOOT = 10_000


def label(arm, scale):
    return "LiP-UCB" if arm == "reference" else f"fixed m={scale}"


def paired_ratio_ci(num, den, rng, level=0.95):
    """Percentile bootstrap for median(num)/median(den) over seed pairs."""
    num = np.asarray(num, float)
    den = np.asarray(den, float)
    point = float(np.median(num) / np.median(den))
    idx = rng.integers(0, num.size, size=(BOOT, num.size))
    draws = (np.median(num[idx], axis=1) / np.median(den[idx], axis=1))
    lo, hi = np.percentile(draws, [(1 - level) / 2 * 100,
                                   (1 + level) / 2 * 100])
    return point, float(lo), float(hi)


def main(path):
    rows = json.loads(Path(path).read_text())
    tab = {}
    for arm, scale, c, bench, horizon, seed, r in rows:
        tab.setdefault((bench, horizon, arm, scale, c), {})[seed] = r
    rng = np.random.default_rng(20260920)

    for bench in SWEEP_SCALES:
        arms = [("reference", None)] + [("single_scale", m)
                                        for m in SWEEP_SCALES[bench]]
        for horizon in SWEEP_HORIZONS:
            cells = {a: {c: tab.get((bench, horizon, *a, c), {})
                         for c in SWEEP_COEFFICIENTS} for a in arms}
            if any(not cells[a][c] for a in arms for c in SWEEP_COEFFICIENTS):
                print(f"\n{bench}, T={horizon}: incomplete, skipped")
                continue
            seeds = sorted(cells[arms[0]][SWEEP_COEFFICIENTS[0]])
            tune, ev = seeds[::2], seeds[1::2]

            print(f"\n=== {bench}, T = {horizon} "
                  f"(n = {len(seeds)} seeds) ===")
            print("median regret against the matched coefficient C")
            print(f"{'arm':>16}" +
                  "".join(f"{c:>9}" for c in SWEEP_COEFFICIENTS))
            meds = {}
            for a in arms:
                meds[a] = [statistics.median(cells[a][c].values())
                           for c in SWEEP_COEFFICIENTS]
                print(f"{label(*a):>16}" +
                      "".join(f"{v:>9.1f}" for v in meds[a]))

            # (a) same-C comparison, no selection
            print("\n(a) LiP-UCB / best fixed scale AT THE SAME C")
            print(f"{'C':>9}{'ratio':>9}{'95% CI':>18}  best fixed")
            for j, c in enumerate(SWEEP_COEFFICIENTS):
                rivals = [a for a in arms if a[0] != "reference"]
                best = min(rivals, key=lambda a: meds[a][j])
                num = [cells[("reference", None)][c][s] for s in seeds]
                den = [cells[best][c][s] for s in seeds]
                p, lo, hi = paired_ratio_ci(num, den, rng)
                print(f"{c:>9}{p:>9.3f}   [{lo:>6.3f}, {hi:>6.3f}]"
                      f"  {label(*best)}")

            # (a') the envelope in (a) is itself picked on the evaluation
            # seeds, which biases the ratio against LiP-UCB.  Each fixed
            # scale on its own carries no such selection.
            print("\n(a') LiP-UCB / each fixed scale, at the same C")
            rivals = [a for a in arms if a[0] != "reference"]
            print(f"{'C':>9}" + "".join(f"{label(*a):>12}" for a in rivals))
            for c in SWEEP_COEFFICIENTS:
                num = [cells[("reference", None)][c][s] for s in seeds]
                cells_c = []
                for a in rivals:
                    den = [cells[a][c][s] for s in seeds]
                    pt, lo, hi = paired_ratio_ci(num, den, rng)
                    mark = "*" if hi < 1.0 or lo > 1.0 else " "
                    cells_c.append(f"{pt:>11.3f}{mark}")
                print(f"{c:>9}" + "".join(cells_c))
            print("  * = the 95% interval excludes 1")

            # (b) C tuned on one half, evaluated on the other
            print("\n(b) C tuned on half the seeds, ratio on the other half")
            pick = {}
            for a in arms:
                tuned = [statistics.median([cells[a][c][s] for s in tune])
                         for c in SWEEP_COEFFICIENTS]
                pick[a] = SWEEP_COEFFICIENTS[
                    min(range(len(tuned)), key=lambda j: tuned[j])]
            ev_med = {a: statistics.median([cells[a][pick[a]][s] for s in ev])
                      for a in arms}
            for a in arms:
                print(f"{label(*a):>16}  C* = {pick[a]:<7}"
                      f"eval median = {ev_med[a]:.1f}")
            best = min((a for a in arms if a[0] != "reference"),
                       key=lambda a: ev_med[a])
            num = [cells[("reference", None)][pick[("reference", None)]][s]
                   for s in ev]
            den = [cells[best][pick[best]][s] for s in ev]
            p, lo, hi = paired_ratio_ci(num, den, rng)
            print(f"  LiP-UCB / {label(*best)} = {p:.3f} "
                  f"[{lo:.3f}, {hi:.3f}]  (n_eval = {len(ev)})")


if __name__ == "__main__":
    main(sys.argv[1])
