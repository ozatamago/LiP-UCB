from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd

ALGORITHMS = ("random", "grid_ucb", "hoo", "zooming")
NOISES = ("none", "gaussian", "bernoulli")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Aggregate raw Lipschitz bandit CSV outputs.")
    parser.add_argument("--raw-dir", default="results/raw")
    parser.add_argument("--output", default="results/aggregated/aggregate.csv")
    return parser.parse_args()


def parse_metadata(path: Path) -> dict[str, str | int]:
    stem = path.stem
    prefix, seed_part = stem.rsplit("_seed", 1)
    name_part, horizon_part = prefix.rsplit("_T", 1)

    algorithm = next((name for name in ALGORITHMS if name_part.startswith(f"{name}_")), None)
    noise = next((name for name in NOISES if name_part.endswith(f"_{name}")), None)
    if algorithm is None or noise is None:
        raise ValueError(f"cannot parse result filename: {path.name}")

    benchmark = name_part[len(algorithm) + 1 : -len(noise) - 1]
    return {
        "algorithm": algorithm,
        "benchmark": benchmark,
        "noise": noise,
        "horizon": int(horizon_part),
        "seed": int(seed_part),
    }


def aggregate(raw_dir: Path) -> pd.DataFrame:
    frames = []
    for path in sorted(raw_dir.glob("*.csv")):
        frame = pd.read_csv(path)
        metadata = parse_metadata(path)
        for key, value in metadata.items():
            frame[key] = value
        frames.append(frame)

    if not frames:
        return pd.DataFrame()

    data = pd.concat(frames, ignore_index=True)
    group_cols = ["algorithm", "benchmark", "noise", "horizon", "t"]
    metric_cols = ["cumulative_regret", "simple_regret", "best_value", "runtime_sec"]
    grouped = data.groupby(group_cols)[metric_cols]
    mean = grouped.mean().add_suffix("_mean")
    se = grouped.sem().fillna(0.0).add_suffix("_se")
    return pd.concat([mean, se], axis=1).reset_index()


def main() -> None:
    args = parse_args()
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    result = aggregate(Path(args.raw_dir))
    result.to_csv(output, index=False)
    print(f"wrote {len(result)} rows to {output}")


if __name__ == "__main__":
    main()
