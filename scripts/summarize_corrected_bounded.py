"""Validate and summarize the corrected bounded-noise E1 rerun."""

from __future__ import annotations

import csv
import hashlib
import json
import math
from pathlib import Path

from _stats import describe, paired_ratio
from probe_calibration_production import CALIBRATED, OUT, ROOT, SUITE


def main():
    rows = json.loads((OUT / "prod_e1.json").read_text())
    expected = {(label, bench, seed) for label, _, _ in CALIBRATED
                for bench in SUITE for seed in range(40)}
    observed = {(label, bench, seed) for tag, label, bench, noise, seed, r in rows
                if tag == "e1" and noise == "bounded_zero_mean"}
    if len(rows) != len(expected) or observed != expected:
        raise RuntimeError(f"Incomplete or duplicate results: {len(rows)}/{len(expected)}")
    provenance = json.loads((OUT / "rerun_provenance.json").read_text())
    for relative, digest in provenance["source_hashes"].items():
        actual = hashlib.sha256((ROOT / relative).read_bytes()).hexdigest()
        if actual != digest:
            raise RuntimeError(f"Source changed during rerun: {relative}")

    cells = {}
    history_count = 0
    for tag, label, bench, noise, seed, regret in rows:
        directory = OUT / "raw" / tag / label.replace(" ", "_")
        matches = list(directory.glob(f"*_{bench}_{noise}_*T10000_seed{seed}.manifest.json"))
        if len(matches) != 1:
            raise RuntimeError(f"Expected one manifest: {label}, {bench}, {seed}")
        manifest = json.loads(matches[0].read_text())
        config = manifest["config"]
        assert config["noise_sigma"] == 0.1
        assert config["effective_algo_sigma"] == 0.15
        assert config["horizon"] == 10_000
        assert config["seed"] == seed
        assert config["beta_coefficient"] is None
        assert config["confidence_rule"] is None
        resolved = manifest["algorithm"]["resolved"]
        assert resolved["sigma"] == 0.15
        if label == "LiP-UCB":
            assert manifest["algorithm"]["class"] == "FaithfulLiPUCB"
            assert resolved["require_grid_condition"] is True
            assert resolved["grid_condition_satisfied"] is True
            assert resolved["ablation"] is None
            assert resolved["beta_coefficient"] is None
        csv_path = Path(str(matches[0]).replace(".manifest.json", ".csv"))
        cumulative = 0.0
        count = 0
        with csv_path.open() as stream:
            for count, row in enumerate(csv.DictReader(stream), 1):
                assert int(row["t"]) == count
                eta = float(row["reward"]) - float(row["true_reward"])
                assert min(abs(eta + 0.1), abs(eta - 0.2)) < 1e-12
                cumulative = float(row["cumulative_regret"])
        assert count == 10_000
        assert math.isclose(cumulative, regret, rel_tol=1e-12, abs_tol=1e-9)
        history_count += count
        cells.setdefault(bench, {}).setdefault(label, {})[seed] = regret

    summary = {"validated_runs": len(rows), "validated_history_rows": history_count,
               "noise_sigma": 0.1, "algo_sigma": 0.15, "benchmarks": {}}
    lines = ["# Corrected bounded-noise comparison", "",
             "E1 only: 7 benchmarks, 9 methods, seeds 0–39, T=10,000.",
             "Noise: -0.1 with probability 2/3, +0.2 with probability 1/3; "
             "all calibrated methods receive sub-Gaussian sigma=0.15.", "",
             "The noise has mean zero and support width 0.3. Hoeffding's lemma "
             "therefore bounds its moment-generating function by "
             "exp(lambda^2 * 0.15^2 / 2). Its variance is 0.02, so the old "
             "sigma=0.1 could not be a valid sub-Gaussian bound.", "",
             "All saved configurations, resolved noise scales, 10,000-row "
             "histories, final regrets, and snapshotted source hashes were "
             "validated. LiP-UCB uses FaithfulLiPUCB with its default confidence "
             "rule and enforced finite-grid condition. This corrects the "
             "noise-scale mismatch; it is not an independent audit of every "
             "baseline theorem.", "",
             "The remaining four noise models were not rerun. This report does not "
             "replace the 35-condition aggregate in Table 7.", "",
             "Intervals are paired-seed percentile bootstrap intervals for the "
             "ratio of medians, LiP-UCB / comparator; they are not simultaneous intervals.", ""]
    for bench in SUITE:
        lines += [f"## {bench}", "",
                  "| Method | Mean | Median [IQR] | p95 | LiP / method [95% CI] |",
                  "|---|---:|---:|---:|---:|"]
        ref = [cells[bench]["LiP-UCB"][s] for s in range(40)]
        block = {}
        for label, _, _ in CALIBRATED:
            values = [cells[bench][label][s] for s in range(40)]
            stats = describe(values)
            contrast = None if label == "LiP-UCB" else paired_ratio(ref, values)
            block[label] = {"statistics": stats, "lip_over_method": contrast}
            ratio = ("—" if contrast is None else
                     f"{contrast['ratio']:.3f} [{contrast['lo']:.3f}, {contrast['hi']:.3f}]")
            lines.append(f"| {label} | {stats['mean']:.2f} | {stats['median']:.2f} "
                         f"[{stats['q1']:.2f}, {stats['q3']:.2f}] | {stats['p95']:.2f} | {ratio} |")
        lines.append("")
        summary["benchmarks"][bench] = block
    (OUT / "bounded_summary.json").write_text(json.dumps(summary, indent=2))
    (OUT / "bounded_summary.md").write_text("\n".join(lines))
    print(f"Validated {len(rows)} runs and {history_count} history rows.")
    print(OUT / "bounded_summary.md")


if __name__ == "__main__":
    main()
