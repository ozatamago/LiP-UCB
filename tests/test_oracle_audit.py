"""Issue 4.3 audit: the audited grid must BE the reference grid selection.

The class exists to measure the maximization error the reference commits, so
its only licence is that it chooses exactly what the reference chooses.  If
keeping the exact envelope alongside ever consumed a random draw or changed a
tie, every error it reported would describe a different algorithm.
"""

import numpy as np

from lipucb.experiment.runner import SingleRunConfig, run_single


def _run(algorithm, hooks=None, grid=65, anchor=None, horizon=400, seed=3):
    before = None if hooks is None else hooks.get("before")
    cfg = SingleRunConfig(
        benchmark="triangle_peak08", noise="gaussian", horizon=horizon,
        seed=seed, noise_sigma=0.1, algo_sigma=0.1, delta=0.05,
        output_dir=None, algorithm=algorithm, tie_break="random",
        grid_points_per_axis=grid, grid_anchor=anchor,
        require_grid_condition=False)
    return run_single(cfg, before_update=before)


def test_audited_grid_reproduces_the_reference_trajectory():
    for anchor in (None, 0.3):
        a = _run("lip_ucb_faithful", anchor=anchor)
        b = _run("lip_ucb_grid_audited", anchor=anchor)
        assert a["history"]["x"] == b["history"]["x"]
        assert (a["summary"]["final_cumulative_regret"]
                == b["summary"]["final_cumulative_regret"])


def test_grid_error_never_exceeds_L_times_covering_radius():
    errors = []

    def before(t, x, alg):
        if t > 1:
            errors.append(alg.exact_maximum()
                          - float(alg.exact_envelope(x)[0]))

    grid = 17                       # far outside the corollary's condition
    _run("lip_ucb_grid_audited", {"before": before}, grid=grid)
    L = 1.0
    rho = 1.0 / (2 * (grid - 1))
    assert min(errors) >= -1e-12
    assert max(errors) <= L * rho + 1e-12


def test_tolerance_oracle_error_is_within_its_tolerance():
    zeta = 0.02
    errors = []

    def before(t, x, alg):
        if t > 1:
            errors.append(alg.last_exact_max
                          - float(alg.exact_envelope(x)[0]))

    cfg = SingleRunConfig(
        benchmark="triangle_peak08", noise="gaussian", horizon=300, seed=5,
        noise_sigma=0.1, algo_sigma=0.1, delta=0.05, output_dir=None,
        algorithm="lip_ucb_exact_max", tolerance=zeta, tie_break="random")
    run_single(cfg, before_update=before)
    assert max(errors) <= zeta + 1e-12
    assert max(errors) > 0.0        # the tolerance is actually used


def test_hooks_do_not_change_the_trajectory():
    seen = []
    a = _run("lip_ucb_faithful")
    b = _run("lip_ucb_faithful",
             {"before": lambda t, x, alg: seen.append(float(alg._envelope.max()))})
    assert a["history"]["x"] == b["history"]["x"] and len(seen) == 400
