"""Aggregate the 4.2 re-run (scripts/run_revision_42.py) from the run store.

Every number the 4.2 tables and figures print comes from here, and every
input comes from ``results/revision_2026_09_26/runs/ablation_4_2``; nothing is
transcribed.  The specs each experiment reads are rebuilt with the driver's
own builders, so what is aggregated is by construction what was run.

Selection and evaluation are separated throughout.  Wherever a "best" fixed
scale or a best coefficient is compared against, it is chosen by median on
the TUNING seeds (9000-) and the ratio is computed on the EVALUATION seeds
(1000-).  Comparisons that involve no selection -- the reference against one
named fixed scale, a truncated family against its own finest member -- use
the evaluation seeds directly.  Hindsight-best values (chosen on the seeds
they are scored on) are kept in the JSON under ``exploratory`` and are not
printed in any table.

Usage:
    lipucb/bin/python scripts/report_revision_42.py            # needs all runs
    lipucb/bin/python scripts/report_revision_42.py --partial  # whatever exists
"""

from __future__ import annotations

import argparse
import json
import statistics
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import run_revision_42 as R  # noqa: E402
from _persist import REVISION, Store, _canonical, run_id  # noqa: E402
from _stats import describe, paired_ratio  # noqa: E402

SUMMARY = REVISION / "summary_4_2.json"


class Runs:
    def __init__(self):
        self.by_id = {}
        store = Store(REVISION, R.EXPERIMENT)
        for rec in store.records():
            self.by_id[run_id(rec["key"])] = rec

    def get(self, spec):
        rec = self.by_id.get(run_id(spec))
        if rec is None or _canonical(rec["key"]) != _canonical(spec):
            return None
        return rec

    def regrets(self, specs):
        """{seed: final cumulative regret} for the specs that exist."""
        out = {}
        for s in specs:
            rec = self.get(s)
            if rec is not None:
                out[s["seed"]] = rec["summary"]["final_cumulative_regret"]
        return out


def ratio_pair(a, b, statistic="median"):
    seeds = sorted(set(a) & set(b))
    if len(seeds) < 5:
        return None
    return paired_ratio([a[s] for s in seeds], [b[s] for s in seeds],
                        statistic)


def spread(values):
    v = np.asarray(list(values), float)
    if v.size == 0:
        return None
    return {"n": int(v.size), "median": float(np.median(v)),
            "q1": float(np.percentile(v, 25)),
            "q3": float(np.percentile(v, 75)), "mean": float(v.mean())}


def pick(candidates, tune_regrets):
    """argmin of the TUNING-seed median; candidates without data are skipped."""
    best, best_v = None, None
    for c in candidates:
        vals = tune_regrets.get(c)
        if not vals:
            continue
        v = statistics.median(vals.values())
        if best_v is None or v < best_v:
            best, best_v = c, v
    return best, best_v


def expected(runs, specs):
    have = sum(1 for s in specs if runs.get(s) is not None)
    return {"expected": len(specs), "found": have}


# ----------------------------------------------------------------- A and D
def exp_A(runs):
    out, diag = {}, {}
    ev = R.eval_seeds(R.N["A"])
    for bench in R.BENCHMARKS:
        for sigma in R.SIGMAS:
            specs = {arm: [R.spec(arm, bench, R.T_A, s, sigma=sigma,
                                  pinned=False) for s in ev]
                     for arm in ("reference", "no_propagation")}
            ref = runs.regrets(specs["reference"])
            var = runs.regrets(specs["no_propagation"])
            key = f"{bench}|{sigma}"
            first = next((runs.get(s) for s in specs["reference"]
                          if runs.get(s)), None)
            resolved = (first or {}).get("algorithm", {}).get("resolved", {})
            out[key] = {"reference": describe(list(ref.values())) if ref else None,
                        "no_propagation": describe(list(var.values())) if var else None,
                        "ratio_median": ratio_pair(ref, var, "median"),
                        "ratio_p95": ratio_pair(ref, var, "p95"),
                        "M": resolved.get("M"),
                        "grid_points": resolved.get("grid_points_per_axis")}
            reps = [runs.get(s)["extra"]["propagation"]
                    for s in specs["reference"]
                    if runs.get(s) and s["diag"] == "D"]
            diag[key] = {
                "n": len(reps),
                "gap_domain": spread(r["mean_gap_over_domain"] for r in reps),
                "grid_fraction": spread(r["final_fraction_grid_tightened"]
                                        for r in reps),
                "query_rounds": spread(r["fraction_rounds_query_tightened"]
                                       for r in reps)}
    return out, diag


# ------------------------------------------------------------------ B, C, E
def exp_B(runs):
    out = {}
    ev, tu = R.eval_seeds(R.N["B"]), R.tune_seeds()
    for bench in R.BENCHMARKS:
        M = R.depth(bench, R.PIN_HORIZON)
        for T in R.HORIZONS:
            ref = runs.regrets([R.spec("reference", bench, T, s) for s in ev])
            single_ev = {m: runs.regrets([R.spec("single_scale", bench, T, s,
                                                 scale=m) for s in ev])
                         for m in range(M + 1)}
            single_tu = {m: runs.regrets([R.spec("single_scale", bench, T, s,
                                                 scale=m) for s in tu])
                         for m in range(M + 1)}
            m_star, _ = pick(range(M + 1), single_tu)
            hind, _ = pick(range(M + 1), single_ev)
            out[f"{bench}|{T}"] = {
                "reference": describe(list(ref.values())) if ref else None,
                "per_scale": {str(m): ratio_pair(ref, single_ev[m])
                              for m in range(M + 1)},
                "tuned": None if m_star is None else {
                    "scale": m_star,
                    "ratio_median": ratio_pair(ref, single_ev[m_star]),
                    "ratio_p95": ratio_pair(ref, single_ev[m_star], "p95"),
                    "n_tune": len(single_tu[m_star]),
                    "n_eval": len(ref)},
                "exploratory": None if hind is None else {
                    "hindsight_scale": hind,
                    "ratio_median": ratio_pair(ref, single_ev[hind])}}
    return out


def exp_C_E(runs):
    c_out, e_out = {}, {}
    ev = R.eval_seeds(R.N["C"])
    for bench in R.BENCHMARKS:
        for T in R.HORIZONS:
            ref_specs = [R.spec("reference", bench, T, s) for s in ev]
            ref = runs.regrets(ref_specs)
            var = runs.regrets([R.spec("no_recursive", bench, T, s)
                                for s in ev])
            c_out[f"{bench}|{T}"] = {"ratio_median": ratio_pair(ref, var),
                                     "ratio_p95": ratio_pair(ref, var, "p95"),
                                     "n": len(set(ref) & set(var))}
            reps = [runs.get(s)["extra"]["recursion"] for s in ref_specs
                    if s["diag"] == "E" and runs.get(s)]
            f = lambda k: spread(r[k] for r in reps)
            e_out[f"{bench}|{T}"] = {
                "n": len(reps), "cells": f("cells_final"),
                "gap": f("mean_gap_over_domain"),
                "level": f("mean_envelope_level"),
                "gap_over_level": f("gap_over_level"),
                "query": f("mean_gap_at_query"),
                "agree": f("fraction_rounds_choice_also_shadow_argmax"),
                "shortfall": f("mean_shortfall_at_choice"),
                "distance": f("median_distance_to_shadow_argmax"),
                "value_diff": f("mean_value_diff_shadow_minus_choice")}
    return c_out, e_out


# ----------------------------------------------------------------------- F
def exp_F(runs):
    out = {}
    ev, tu = R.eval_seeds(R.N["F"]), R.tune_seeds()
    for bench in R.BENCHMARKS:
        scales = R.SWEEP_SCALES[bench]
        arms = [("reference", None)] + [("single_scale", m) for m in scales]
        name = lambda a: "LiP-UCB" if a[0] == "reference" else f"m={a[1]}"
        for T in R.SWEEP_HORIZONS:
            reg = {}
            for a in arms:
                for c in R.SWEEP_COEFFICIENTS:
                    for block, seeds in (("eval", ev), ("tune", tu)):
                        reg[(a, c, block)] = runs.regrets(
                            [R.spec(a[0], bench, T, s, beta=c, scale=a[1])
                             for s in seeds])
            curves = {name(a): [spread(reg[(a, c, "eval")].values())
                                for c in R.SWEEP_COEFFICIENTS] for a in arms}
            per_c = {}
            for c in R.SWEEP_COEFFICIENTS:
                ref = reg[(arms[0], c, "eval")]
                m_star, _ = pick([a for a in arms[1:]],
                                 {a: reg[(a, c, "tune")] for a in arms[1:]})
                per_c[str(c)] = {
                    "per_scale": {name(a): ratio_pair(ref, reg[(a, c, "eval")])
                                  for a in arms[1:]},
                    "vs_tuned_scale": None if m_star is None else {
                        "scale": m_star[1],
                        **(ratio_pair(ref, reg[(m_star, c, "eval")]) or {})}}
            # Each arm's own best C on the tuning block; then the best fixed
            # scale by its tuning median at its own C*.
            c_star = {a: pick(R.SWEEP_COEFFICIENTS,
                              {c: reg[(a, c, "tune")]
                               for c in R.SWEEP_COEFFICIENTS}) for a in arms}
            fixed = [a for a in arms[1:] if c_star[a][0] is not None]
            best = min(fixed, key=lambda a: c_star[a][1]) if fixed else None
            tuned = None
            if best is not None and c_star[arms[0]][0] is not None:
                r_ev = reg[(arms[0], c_star[arms[0]][0], "eval")]
                b_ev = reg[(best, c_star[best][0], "eval")]
                tuned = {"reference_C": c_star[arms[0]][0],
                         "best_scale": best[1], "best_scale_C": c_star[best][0],
                         "reference_eval": spread(r_ev.values()),
                         "best_eval": spread(b_ev.values()),
                         "ratio_median": ratio_pair(r_ev, b_ev),
                         "ratio_p95": ratio_pair(r_ev, b_ev, "p95")}
            out[f"{bench}|{T}"] = {"coefficients": list(R.SWEEP_COEFFICIENTS),
                                   "curves": curves, "per_c": per_c,
                                   "tuned": tuned}
    return out


# ----------------------------------------------------------------------- G
def exp_G(runs):
    out = {}
    for bench in R.BENCHMARKS:
        for T in R.G_HORIZONS:
            for c in R.PRICE_COEFFICIENTS:
                recs = [runs.get(R.spec("reference", bench, T, s, beta=c))
                        for s in R.eval_seeds(R.N["G"])]
                reps = [r["extra"]["binding"] for r in recs
                        if r and r.get("extra") and r["extra"].get("binding")]
                if not reps:
                    continue
                mean = lambda f: float(np.mean([f(r) for r in reps]))
                shares = {}
                for r in reps:
                    for m, v in r["share_by_scale"].items():
                        shares.setdefault(m, []).append(v)
                out[f"{bench}|{T}|{c}"] = {
                    "n": len(reps), "M": recs[0]["extra"]["M"] if recs[0] else None,
                    "ceiling": mean(lambda r: r["ceiling_share"]),
                    "distinct": mean(lambda r: r["distinct_binding_scales"]),
                    "mean_m": mean(lambda r: r["mean_binding_scale"]),
                    "first": mean(lambda r: r["by_decile"][0]),
                    "last": mean(lambda r: r["by_decile"][-1]),
                    "share_by_scale": {m: float(np.mean(v))
                                       for m, v in sorted(shares.items(),
                                                          key=lambda kv: int(kv[0]))}}
    return out


# ------------------------------------------------------------------- H and I
def exp_H(runs):
    out = {}
    ev, tu = R.eval_seeds(R.N["H"]), R.tune_seeds()
    for bench in R.BENCHMARKS:
        M = R.depth(bench, R.T_H)
        for c in R.PRICE_COEFFICIENTS:
            single_ev = {k: runs.regrets([R.spec("single_scale", bench, R.T_H,
                                                 s, beta=c, scale=k) for s in ev])
                         for k in range(M + 1)}
            single_tu = {k: runs.regrets([R.spec("single_scale", bench, R.T_H,
                                                 s, beta=c, scale=k) for s in tu])
                         for k in range(M + 1)}
            rows = []
            for k in range(M + 1):
                pre = runs.regrets([R.spec("prefix", bench, R.T_H, s, beta=c,
                                           scale=k) for s in ev])
                j_star, _ = pick(range(k + 1), single_tu)
                j_hind, _ = pick(range(k + 1), single_ev)
                rows.append({
                    "k": k, "prefix": spread(pre.values()),
                    "single": spread(single_ev[k].values()),
                    "collapse": ratio_pair(pre, single_ev[k]),
                    "selected_j": j_star,
                    "selected_j_eval": spread(single_ev[j_star].values())
                    if j_star is not None else None,
                    "selection": ratio_pair(pre, single_ev[j_star])
                    if j_star is not None else None,
                    "exploratory": None if j_hind is None else {
                        "hindsight_j": j_hind,
                        "ratio": ratio_pair(pre, single_ev[j_hind])}})
            out[f"{bench}|{c}"] = {"M": M, "rows": rows}
    return out


def exp_I(runs):
    out = {}
    ev, tu = R.eval_seeds(R.N["I"]), R.tune_seeds()
    for bench in R.BENCHMARKS:
        for T in R.HORIZONS:
            M = R.depth(bench, T)
            for c in R.PRICE_COEFFICIENTS:
                fam = runs.regrets([R.spec("reference", bench, T, s, beta=c)
                                    for s in ev])
                s_ev = {k: runs.regrets([R.spec("single_scale", bench, T, s,
                                                beta=c, scale=k) for s in ev])
                        for k in range(M + 1)}
                s_tu = {k: runs.regrets([R.spec("single_scale", bench, T, s,
                                                beta=c, scale=k) for s in tu])
                        for k in range(M + 1)}
                have = [k for k in range(M + 1) if s_tu[k]]
                entry = {"M": M, "family": spread(fam.values())}
                if have:
                    order = sorted(have, key=lambda k: statistics.median(
                        s_tu[k].values()))
                    for label, k in (("best", order[0]),
                                     ("median", order[len(order) // 2]),
                                     ("worst", order[-1])):
                        entry[label] = {"scale": k,
                                        "eval": spread(s_ev[k].values()),
                                        "ratio": ratio_pair(fam, s_ev[k])}
                out[f"{bench}|{T}|{c}"] = entry
    return out


def completeness(runs):
    return {name: expected(runs, build()) for name, build in R.BUILDERS.items()}


def build_summary(runs, done=None):
    done = completeness(runs) if done is None else done
    missing = {k: v for k, v in done.items() if v["found"] < v["expected"]}
    A, D = exp_A(runs)
    C, E = exp_C_E(runs)
    return {"partial": bool(missing), "completeness": done,
            "A": A, "D": D, "B": exp_B(runs), "C": C, "E": E,
            "F": exp_F(runs), "G": exp_G(runs), "H": exp_H(runs),
            "I": exp_I(runs),
            "seeds": {"eval_first": R.EVAL0, "tune_first": R.TUNE0,
                      "N": R.N}}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--partial", action="store_true",
                    help="aggregate whatever runs exist (for checking only)")
    args = ap.parse_args()
    runs = Runs()
    done = completeness(runs)
    print("completeness:", done)
    missing = {k: v for k, v in done.items() if v["found"] < v["expected"]}
    if missing and not args.partial:
        print("incomplete; rerun with --partial to aggregate what exists")
        raise SystemExit(1)
    summary = build_summary(runs, done)
    path = SUMMARY.with_name("summary_4_2_partial.json") if missing else SUMMARY
    path.write_text(json.dumps(summary, indent=1))
    print("wrote", path)


if __name__ == "__main__":
    main()
