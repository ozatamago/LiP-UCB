import csv
import json

from lipucb.runner import SingleRunConfig, run_single


def test_runner_writes_single_run_csv(tmp_path) -> None:
    result = run_single(
        SingleRunConfig(
            algorithm="random",
            benchmark="triangle_1d",
            noise="none",
            horizon=5,
            seed=0,
            output_dir=str(tmp_path),
        )
    )

    output_path = tmp_path / "random_triangle_1d_none_T5_seed0.csv"
    assert output_path.exists()
    assert result["summary"]["output_path"] == str(output_path)

    with output_path.open(newline="") as f:
        rows = list(csv.DictReader(f))

    assert len(rows) == 5
    assert list(rows[0]) == [
        "t",
        "x",
        "reward",
        "true_reward",
        "cumulative_regret",
        "simple_regret",
        "best_value",
        "runtime_sec",
    ]
    assert rows[0]["t"] == "1"
    assert isinstance(json.loads(rows[0]["x"]), list)
    assert float(rows[-1]["cumulative_regret"]) >= 0.0
