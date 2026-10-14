"""Does the 4.3 experiment need more runs for a percentile report?

The paper's theorem bounds a (1-delta) quantile, so the quantile is the
statistic that corresponds to it. A quantile in the tail is expensive to
estimate: in the 4.1 tuned-C comparison, whose regret distribution is
strongly right-skewed, the distribution-free interval for the 95th percentile
spans 50-86% of the estimate at n = 120.

That cost is a property of the distribution, not of the statistic. Where the
runs are close to symmetric -- no tuned C, no validity break -- the same n
gives a tight interval and more runs buy nothing. This script measures the
actual interval width and prints the verdict, so the decision is made on the
data rather than on a rule of thumb.

Exit code 1 means "top up", 0 means "n is already enough".

Usage:
    lipucb/bin/python scripts/check_oracle_quantile_precision.py [--max-width 0.15]
"""

from __future__ import annotations

import argparse
import json
import statistics
import sys
from pathlib import Path

import numpy as np
from scipy.stats import binom

RUNS = Path("/private/tmp/claude-501/-Users-yusuke-Desktop-Program-LiP-UCB/"
            "b8366692-9ee6-43d7-8619-3ba0e8f8ed20/scratchpad/oracle_main.json")


def quantile_interval(values, p=0.95, conf=0.95):
    """Distribution-free interval for the p-quantile from the order statistics."""
    n = len(values)
    s = np.sort(np.asarray(values))
    lo = int(max(1, binom.ppf((1 - conf) / 2, n, p)))
    hi = int(min(n, binom.ppf(1 - (1 - conf) / 2, n, p) + 1))
    return s[lo - 1], s[hi - 1]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--max-width", type=float, default=0.15,
                    help="top up if any interval is wider than this fraction "
                         "of the estimate")
    args = ap.parse_args()

    table = {}
    for kind, level, seed, regret in json.loads(RUNS.read_text()):
        table.setdefault((kind, level), {})[seed] = regret

    print(f"{'configuration':>28}{'n':>5}{'mean':>9}{'median':>9}{'p95':>9}"
          f"{'p95/mean':>10}{'skew':>7}{'p95 interval':>22}{'width':>8}")
    worst = 0.0
    for (kind, level), by_seed in sorted(table.items()):
        v = np.array([by_seed[s] for s in sorted(by_seed)])
        p95 = float(np.percentile(v, 95))
        lo, hi = quantile_interval(v)
        width = (hi - lo) / p95
        worst = max(worst, width)
        skew = statistics.fmean(((v - v.mean()) / v.std()) ** 3)
        print(f"{f'{kind} {level:.4g}':>28}{v.size:>5}{v.mean():>9.1f}"
              f"{np.median(v):>9.1f}{p95:>9.1f}{p95 / v.mean():>10.2f}"
              f"{skew:>7.2f}{f'[{lo:.1f}, {hi:.1f}]':>22}{width:>8.1%}")

    print(f"\nwidest 95th-percentile interval: {worst:.1%} of the estimate "
          f"(threshold {args.max_width:.0%})")
    if worst > args.max_width:
        print("VERDICT: top up to n = 400.")
        return 1
    print("VERDICT: n is already enough; more runs would not change the "
          "percentile report.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
