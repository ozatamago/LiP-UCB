"""Are the 4.2 / 4.3 differences distinguishable from zero at n = 3?

The report draws conclusions from ratios of 1.00-1.08. Every arm is driven by
the SAME seed, so the comparison is paired: the right statistic is the spread
of the per-seed DIFFERENCE, not the spread of each arm. This script recomputes
every ratio the report states from the raw runs and reports, per comparison,
the paired mean difference, its standard error, a two-sided paired t-test
(n - 1 = 2 degrees of freedom, so the critical value is large: t_.975 = 4.303),
and how many seeds would be needed for the observed effect to clear it.

No new runs: this reads what is already on disk.

Usage:
    lipucb/bin/python scripts/check_ablation_significance.py
"""

from __future__ import annotations

import csv
import math
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import numpy as np

TRIAL = ROOT / "results/raw/trial_ablations_tbrandom/summary.csv"
CURVES = ROOT / "results/raw/variant_c_curves"

# Student t, two-sided 0.975, by degrees of freedom. n = 3 gives df = 2.
T_CRIT = {1: 12.706, 2: 4.303, 3: 3.182, 4: 2.776, 5: 2.571, 9: 2.262, 19: 2.093}


def t_crit(df: int) -> float:
    for key in sorted(T_CRIT):
        if df <= key:
            return T_CRIT[key]
    return 1.96


def paired(label: str, treatment: dict[int, float], control: dict[int, float]):
    """Report the paired difference treatment - control over shared seeds."""
    seeds = sorted(set(treatment) & set(control))
    if len(seeds) < 2:
        return None
    a = np.asarray([treatment[s] for s in seeds])
    b = np.asarray([control[s] for s in seeds])
    diff = a - b
    n = len(seeds)
    mean = float(diff.mean())
    sd = float(diff.std(ddof=1))
    se = sd / math.sqrt(n) if sd > 0 else 0.0
    ratio = float(a.mean() / b.mean())
    crit = t_crit(n - 1)
    if se == 0.0:
        t_stat = math.inf if mean != 0 else 0.0
    else:
        t_stat = mean / se
    significant = abs(t_stat) > crit
    # Seeds needed for this effect size and spread to clear the 0.05 bar,
    # ignoring the shrinking critical value (so this is optimistic).
    if sd > 0 and mean != 0:
        needed = math.ceil((crit * sd / abs(mean)) ** 2)
    else:
        needed = n
    return {
        "label": label, "n": n, "ratio": ratio, "mean_diff": mean,
        "sd_diff": sd, "t": t_stat, "crit": crit,
        "significant": significant, "seeds_needed": max(needed, n),
        "per_seed": diff.tolist(),
    }


def load_trial():
    """final regret keyed by (group, algorithm, local_index, benchmark, T, scale) -> {seed: R}"""
    out: dict[tuple, dict[int, float]] = defaultdict(dict)
    with TRIAL.open() as f:
        for row in csv.DictReader(f):
            if not row.get("final_regret"):
                continue
            key = (row["group"], row["algorithm"], row.get("local_index") or "",
                   row["benchmark"], int(float(row["horizon"])),
                   row["scale"] or "")
            out[key][int(float(row["seed"]))] = float(row["final_regret"])
    return out


def load_curves():
    """Final regret from the variant C re-measurement, which has both rules."""
    out: dict[tuple, dict[int, float]] = defaultdict(dict)
    for path in CURVES.glob("*.csv"):
        name = path.stem
        parts = name.split("_")
        seed = int(parts[-1].replace("seed", ""))
        horizon = int(parts[-2].replace("T", ""))
        algo = "lip_ucb_faithful" if name.startswith("lip_ucb_faithful") \
            else "lip_ucb_no_propagation"
        bench = "triangle_1d" if "triangle_1d" in name else "two_peak_1d"
        rule = "flat" if "liflat" in name else "cone_truncated"
        regret = None
        with path.open() as f:
            for row in csv.DictReader(f):
                regret = float(row["cumulative_regret"])
        out[(algo, rule, bench, horizon)][seed] = regret
    return out


def report(rows, title):
    print(f"\n{'='*104}\n{title}\n{'='*104}")
    print(f"{'comparison':52s} {'ratio':>7s} {'mean diff':>10s} "
          f"{'sd(diff)':>9s} {'t':>7s} {'sig?':>5s} {'seeds needed':>12s}")
    for r in rows:
        if r is None:
            continue
        t_display = "inf" if math.isinf(r["t"]) else f"{r['t']:7.2f}"
        print(f"{r['label']:52s} {r['ratio']:7.3f} {r['mean_diff']:10.2f} "
              f"{r['sd_diff']:9.2f} {t_display:>7s} "
              f"{'YES' if r['significant'] else 'no':>5s} "
              f"{r['seeds_needed']:12d}")


def main() -> int:
    trial = load_trial()
    curves = load_curves()
    horizons = (1_000, 3_000, 10_000, 30_000)
    benchmarks = ("triangle_1d", "two_peak_1d")

    # --- variant C: the report's headline decomposition -----------------
    rows = []
    for bench in benchmarks:
        for horizon in horizons:
            ref = curves.get(("lip_ucb_faithful", "cone_truncated", bench, horizon), {})
            for rule in ("cone_truncated", "flat"):
                arm = curves.get(("lip_ucb_no_propagation", rule, bench, horizon), {})
                rows.append(paired(
                    f"C {rule} vs LiP-UCB  {bench} T={horizon}", arm, ref))
    # And the decomposition's second half, flat vs cone_truncated.
    for bench in benchmarks:
        for horizon in horizons:
            flat = curves.get(("lip_ucb_no_propagation", "flat", bench, horizon), {})
            trunc = curves.get(("lip_ucb_no_propagation", "cone_truncated", bench, horizon), {})
            rows.append(paired(
                f"C flat vs C cone_truncated  {bench} T={horizon}", flat, trunc))
    report(rows, "Variant C (Issue 4.2 headline): is the 1-8% real at n = 3?")

    # --- variant A ------------------------------------------------------
    rows = []
    for bench in benchmarks:
        for horizon in horizons:
            ref = trial.get(("reference", "lip_ucb_faithful", "", bench, horizon, ""), {})
            arm = trial.get(("A", "lip_ucb_no_recursive", "", bench, horizon, ""), {})
            rows.append(paired(f"A no-recursion vs LiP-UCB  {bench} T={horizon}",
                               arm, ref))
    report(rows, "Variant A: is the 6-8% real?")

    # --- variant E ------------------------------------------------------
    rows = []
    for bench in benchmarks:
        ref = trial.get(("E", "lip_ucb_faithful", "", bench, 10_000, ""), {})
        for name, label in (("lip_ucb_grid_q025", "x1/4"),
                            ("lip_ucb_grid_q050", "x1/2"),
                            ("lip_ucb_grid_q200", "x2")):
            arm = trial.get(("E", name, "", bench, 10_000, ""), {})
            rows.append(paired(f"E grid {label} vs x1  {bench} T=10000", arm, ref))
    report(rows, "Variant E (Issue 4.3): is the coarse-grid advantage real?")

    # --- variant B: LiP-UCB against the best fixed scale ----------------
    rows = []
    for bench in benchmarks:
        for horizon in horizons:
            ref = trial.get(("reference", "lip_ucb_faithful", "", bench, horizon, ""), {})
            best_scale, best_mean = None, math.inf
            for scale in range(10):
                arm = trial.get(("B", "lip_ucb_single_scale", "", bench, horizon,
                                 str(scale)), {})
                if arm and np.mean(list(arm.values())) < best_mean:
                    best_mean = float(np.mean(list(arm.values())))
                    best_scale = scale
            if best_scale is None:
                continue
            arm = trial[("B", "lip_ucb_single_scale", "", bench, horizon,
                         str(best_scale))]
            rows.append(paired(
                f"LiP-UCB vs best fixed m={best_scale}  {bench} T={horizon}",
                ref, arm))
    report(rows, "Variant B: does LiP-UCB really beat the best fixed scale?")

    print("\nNotes")
    print("  - Paired on seed: every arm sees the same seed, so the per-seed")
    print("    difference is the right unit. The unpaired sd would be larger.")
    print("  - n = 3 gives 2 degrees of freedom, so |t| must exceed 4.303.")
    print("  - 'seeds needed' assumes the observed effect and spread persist;")
    print("    it ignores the shrinking critical value, so it is optimistic.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
