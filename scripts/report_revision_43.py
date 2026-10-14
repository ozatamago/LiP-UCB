"""Aggregate the 4.3 re-run (scripts/run_revision_43.py) from the run store.

What is summarised, and what is not claimed:

  regret      each arm against exact maximization, paired by seed.  This is
              a descriptive performance comparison.  It is NOT a test of the
              approximate-oracle bound: the bound limits each run's regret,
              not the difference between two runs that saw different data.
  premise     the maximization error actually committed on each run's own
              path, e_t = sup fbar_t - fbar_t(x_t), against zeta.  This is
              what Proposition (approximate oracle) assumes.
  reach       the share of rounds in which x* lies in the tolerance set.  The
              set always contains the envelope's maximizer, not x*.
  geometry    each grid's actual point count, covering radius and deficit
              f(x*) - max_G f.  The aligned and shifted grids keep both
              endpoints and so carry one point more than the regular grid.

Usage:
    lipucb/bin/python scripts/report_revision_43.py [--partial]
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import run_revision_43 as R  # noqa: E402
from _persist import REVISION, Store  # noqa: E402
from _stats import describe, paired_ratio  # noqa: E402

SUMMARY = REVISION / "summary_4_3.json"
ARMS = ("grid", "grid_aligned", "grid_shifted", "oracle")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--partial", action="store_true")
    args = ap.parse_args()
    store = Store(REVISION, R.EXPERIMENT)
    cells = {}
    for rec in store.records():
        k = rec["key"]
        cells.setdefault((k["arm"], k["q"]), {})[k["seed"]] = rec
    jobs = R.build_jobs(120)
    found = sum(1 for j in jobs if (j["arm"], j["q"]) in cells
                and j["seed"] in cells[(j["arm"], j["q"])])
    print(f"completeness: {found}/{len(jobs)}")
    if found < len(jobs) and not args.partial:
        print("incomplete; rerun with --partial to aggregate what exists")
        raise SystemExit(1)

    eps_M, L, geo = R.geometry()
    regret = lambda arm, q: {s: r["summary"]["final_cumulative_regret"]
                             for s, r in cells.get((arm, q), {}).items()}
    exact = regret("exact", None)
    out = {"partial": found < len(jobs), "horizon": R.HORIZON, "L": L,
           "eps_M": eps_M, "exact": describe(list(exact.values())) if exact else None,
           "levels": {}}
    for q in R.VIOLATIONS:
        level = {"zeta": geo[q]["zeta"], "arms": {}}
        for arm in ARMS:
            reg = regret(arm, q)
            recs = list(cells.get((arm, q), {}).values())
            if not reg:
                continue
            seeds = sorted(set(reg) & set(exact))
            audits = [r["extra"] for r in recs]
            ratio_e = lambda k: [a[k] for a in audits if a.get(k) is not None]
            entry = {
                "regret": describe(list(reg.values())),
                "vs_exact": (paired_ratio([reg[s] for s in seeds],
                                          [exact[s] for s in seeds])
                             if len(seeds) >= 5 else None),
                "difference_over_T_zeta": (
                    (np.median([reg[s] for s in seeds])
                     - np.median([exact[s] for s in seeds]))
                    / (R.HORIZON * geo[q]["zeta"]) if seeds else None),
                "premise": {
                    "error_over_zeta_max": max(ratio_e("error_over_zeta_max")),
                    "error_over_zeta_mean": float(np.mean(
                        [a["error_mean"] / a["zeta"] for a in audits])),
                    "rounds_error_exceeds_zeta": int(sum(
                        a["rounds_error_exceeds_zeta"] for a in audits)),
                    "audited_rounds": int(sum(a["audited_rounds"] for a in audits)),
                    "runs": len(audits)},
                "reach": {"xstar_in_tolerance_set_median": float(np.median(
                    ratio_e("fraction_rounds_xstar_in_tolerance_set")))},
            }
            grids = [a["grid"] for a in audits if a.get("grid")]
            if grids:
                entry["geometry"] = {
                    "points": sorted({g["points"] for g in grids}),
                    "covering_radius_max": max(g["covering_radius"] for g in grids),
                    "deficit_median": float(np.median(
                        [g["grid_optimum_deficit"] for g in grids])),
                    "contains_xstar_share": float(np.mean(
                        [g["contains_xstar"] for g in grids]))}
            level["arms"][arm] = entry
        # Containment of x* with point count and spacing held fixed.
        a, s = regret("grid_aligned", q), regret("grid_shifted", q)
        common = sorted(set(a) & set(s))
        if len(common) >= 5:
            level["aligned_vs_shifted"] = paired_ratio(
                [a[x] for x in common], [s[x] for x in common])
            level["aligned_minus_shifted_median"] = float(
                np.median([a[x] for x in common]) - np.median([s[x] for x in common]))
        g = regret("grid", q)
        if g and a:
            level["grid_minus_aligned_median"] = float(
                np.median(list(g.values())) - np.median(list(a.values())))
            h = 1.0 / (geo[q]["grid"] - 1)
            dist = abs(R.XSTAR - round(R.XSTAR / h) * h)
            level["regular_grid_deficit_times_T"] = dist * L * R.HORIZON
        out["levels"][str(q)] = level
    path = SUMMARY.with_name("summary_4_3_partial.json") if out["partial"] else SUMMARY
    path.write_text(json.dumps(out, indent=1))
    print("wrote", path)


if __name__ == "__main__":
    main()
