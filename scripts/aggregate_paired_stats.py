"""Paired per-seed comparison of final cumulative regret.

For each (benchmark, noise) panel, this script pairs runs of a reference
algorithm with every other algorithm BY SEED (all methods share the per-seed
noise stream by construction of the runner) and reports:

- mean final cumulative regret of both methods,
- the mean paired difference (other - reference),
- a 95% t-confidence interval for the paired difference,
- the seed-wise win count for the reference method.

Usage:
    python scripts/aggregate_paired_stats.py \
        --results-dir results/raw/paper/faithful_algorithm2_t10000_seeds0_19_gaussian \
        --results-dir results/raw \
        --reference lip_ucb_faithful --noise gaussian --horizon 10000
"""

from __future__ import annotations

import argparse
import math
import re
from collections import defaultdict
from pathlib import Path

_FILENAME = re.compile(
    r"^(?P<algo>[a-z0-9_]+?)_(?P<bench>triangle_1d|sine_1d|single_peak_2d_mid|"
    r"single_peak_2d|multi_peak_2d)_(?P<noise>[a-z_]+?)"
    r"(?:_asig(?P<asig>[0-9p]+))?(?:_(?P<part>[a-z]{4})part)?"
    r"_T(?P<horizon>\d+)_seed(?P<seed>\d+)\.csv$"
)

_ALGO_ALIASES = {"stosoo": "sto_soo"}


def _algo_identity(m: re.Match) -> str:
    """Algorithm identity for pairing: name + non-default sigma/partition tags
    so that, e.g., a sigma-corrected run never merges with a legacy run."""
    algo = _ALGO_ALIASES.get(m["algo"], m["algo"])
    if m["asig"]:
        algo += f"[sigma={m['asig'].replace('p', '.')}]"
    if m["part"]:
        algo += f"[{m['part']}part]"
    return algo


def _t_critical_975(df: int) -> float:
    """Two-sided 95% t critical value; scipy if available, else a table."""
    try:
        from scipy.stats import t

        return float(t.ppf(0.975, df))
    except ImportError:  # pragma: no cover
        table = {9: 2.262, 19: 2.093, 29: 2.045, 49: 2.010}
        return table.get(df, 1.96)


def _final_cumulative_regret(path: Path) -> float:
    with path.open("rb") as f:
        try:
            f.seek(-400, 2)
        except OSError:
            f.seek(0)
        last = f.read().decode().strip().splitlines()[-1]
    # columns: t, x(json, may contain commas), reward, true_reward,
    # cumulative_regret, simple_regret, best_value, runtime_sec
    return float(last.split(",")[-4])


def collect(results_dirs: list[Path], noise: str, horizon: int):
    """Collect final regrets keyed by (algo identity, bench, seed).

    Duplicate keys with IDENTICAL values (the same run present under two
    roots) are tolerated; duplicates with CONFLICTING values abort with the
    offending paths, so runs from different provenance can never be mixed
    silently."""
    values: dict[tuple[str, str, int], float] = {}
    sources: dict[tuple[str, str, int], Path] = {}
    conflicts: list[str] = []
    for root in results_dirs:
        for path in sorted(root.rglob("*.csv")):
            if any(part.startswith("_superseded") for part in path.parts):
                continue
            m = _FILENAME.match(path.name)
            if m is None:
                continue
            if m["noise"] != noise or int(m["horizon"]) != horizon:
                continue
            key = (_algo_identity(m), m["bench"], int(m["seed"]))
            value = _final_cumulative_regret(path)
            if key in values:
                if abs(values[key] - value) > 1e-9:
                    conflicts.append(
                        f"{key}: {values[key]:.4f} from {sources[key]} vs "
                        f"{value:.4f} from {path}"
                    )
                continue
            values[key] = value
            sources[key] = path
    if conflicts:
        details = "\n  ".join(conflicts[:20])
        raise SystemExit(
            f"conflicting duplicate runs detected ({len(conflicts)}); refusing "
            f"to aggregate mixed provenance:\n  {details}"
        )
    return values


def paired_stats(diffs: list[float]) -> tuple[float, float, float]:
    n = len(diffs)
    mean = sum(diffs) / n
    if n < 2:
        return mean, math.nan, math.nan
    var = sum((d - mean) ** 2 for d in diffs) / (n - 1)
    half = _t_critical_975(n - 1) * math.sqrt(var / n)
    return mean, mean - half, mean + half


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--results-dir", action="append", required=True, type=Path)
    parser.add_argument("--reference", default="lip_ucb_faithful")
    parser.add_argument("--noise", default="gaussian")
    parser.add_argument("--horizon", type=int, default=10000)
    args = parser.parse_args()

    values = collect(args.results_dir, args.noise, args.horizon)
    by_bench: dict[str, dict[str, dict[int, float]]] = defaultdict(
        lambda: defaultdict(dict)
    )
    for (algo, bench, seed), value in values.items():
        by_bench[bench][algo][seed] = value

    ref = args.reference
    for bench in sorted(by_bench):
        algos = by_bench[bench]
        if ref not in algos:
            print(f"## {bench}: reference '{ref}' not found, skipping")
            continue
        ref_runs = algos[ref]
        print(f"\n## {bench} (noise={args.noise}, T={args.horizon}, ref={ref})")
        print(
            "| algorithm | n | ref mean | algo mean | paired diff "
            "(algo - ref) | 95% CI | ref wins |"
        )
        print("|---|---|---|---|---|---|---|")
        for algo in sorted(a for a in algos if a != ref):
            seeds = sorted(set(ref_runs) & set(algos[algo]))
            if not seeds:
                continue
            diffs = [algos[algo][s] - ref_runs[s] for s in seeds]
            mean, lo, hi = paired_stats(diffs)
            ref_mean = sum(ref_runs[s] for s in seeds) / len(seeds)
            algo_mean = sum(algos[algo][s] for s in seeds) / len(seeds)
            wins = sum(1 for d in diffs if d > 0)
            print(
                f"| {algo} | {len(seeds)} | {ref_mean:.1f} | {algo_mean:.1f} "
                f"| {mean:+.1f} | [{lo:+.1f}, {hi:+.1f}] | {wins}/{len(seeds)} |"
            )


if __name__ == "__main__":
    main()
