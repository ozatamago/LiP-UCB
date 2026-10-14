"""End-to-end check of the 4.2 re-run pipeline at toy scale.

The production run takes about fifteen hours, so the aggregation cannot wait
for it to be tested.  This drives every builder, every diagnostic hook and
every aggregation path on horizons of a few hundred rounds, in a temporary
store, and checks the properties the audit asked for:

  * a "best" scale is chosen on tuning seeds and scored on evaluation seeds;
  * diagnostics E ride on the same runs experiment C compares against;
  * a stored run is only reused when its key matches exactly.
"""

import importlib
import sys
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))


@pytest.fixture()
def toy(tmp_path, monkeypatch):
    R = importlib.import_module("run_revision_42")
    rep = importlib.import_module("report_revision_42")
    monkeypatch.setattr(R, "REVISION", tmp_path)
    monkeypatch.setattr(rep, "REVISION", tmp_path)
    monkeypatch.setattr(rep, "SUMMARY", tmp_path / "summary_4_2.json")
    monkeypatch.setattr(R, "HORIZONS", (100, 200))
    monkeypatch.setattr(R, "PIN_HORIZON", 200)
    monkeypatch.setattr(R, "T_A", 150)
    monkeypatch.setattr(R, "SWEEP_HORIZONS", (100, 200))
    monkeypatch.setattr(R, "T_H", 200)
    monkeypatch.setattr(R, "G_HORIZONS", (100, 200))
    monkeypatch.setattr(R, "SIGMAS", (0.05, 0.1))
    monkeypatch.setattr(R, "SWEEP_COEFFICIENTS", (0.25, 1.0))
    monkeypatch.setattr(R, "SWEEP_SCALES", {"triangle_peak08": (0, 2),
                                            "sine_peak08": (0, 1)})
    monkeypatch.setattr(R, "E_STRIDE", 5)
    monkeypatch.setattr(R, "N", {"A": 5, "B": 5, "C": 5, "D": 2, "E": 2,
                                 "F": 5, "G": 5, "H": 5, "I": 5, "TUNE": 3})
    return R, rep


def test_pipeline_runs_and_separates_tuning_from_evaluation(toy):
    R, rep = toy
    jobs = R.all_jobs()
    for j in jobs:
        R.execute(j)
    runs = rep.Runs()
    assert all(v["found"] == v["expected"]
               for v in rep.completeness(runs).values())

    B = rep.exp_B(runs)
    for entry in B.values():
        tuned = entry["tuned"]
        assert tuned["n_tune"] == 3 and tuned["n_eval"] == 5
    F = rep.exp_F(runs)
    assert all(v["tuned"] is not None for v in F.values())
    H = rep.exp_H(runs)
    for entry in H.values():
        assert entry["rows"][0]["collapse"]["ratio"] == pytest.approx(1.0)
    I = rep.exp_I(runs)
    assert all({"best", "median", "worst"} <= set(v) for v in I.values())

    C, E = rep.exp_C_E(runs)
    for key, e in E.items():
        assert e["n"] == 2 and 0.0 <= e["agree"]["median"] <= 1.0
    G = rep.exp_G(runs)
    assert G and all(v["n"] == 5 for v in G.values())
    A, D = rep.exp_A(runs)
    assert all(v["n"] == 2 for v in D.values())

    # The paper tables and figures build from the same summary.
    summary = rep.build_summary(runs)
    assert summary["partial"] is False
    tables = importlib.import_module("make_ablation42_tables")
    collapse = importlib.import_module("make_collapse_tables")
    for lang in ("en", "ja"):
        for fn in (tables.table_propagation, tables.table_multiscale,
                   tables.table_recursion, collapse.table_binding,
                   collapse.table_collapse, collapse.table_price,
                   collapse.table_horizon):
            tex = fn(summary, lang)
            assert "\\begin{table}" in tex and "@n" not in tex
    figures = importlib.import_module("make_ablation42_figures")
    import matplotlib
    matplotlib.use("Agg")
    figures.OUTDIR = R.REVISION / "figs"
    for lang in ("en", "ja"):
        assert figures.figure_propagation(summary, lang).exists()
        assert figures.figure_multiscale(summary, lang, horizon=max(R.SWEEP_HORIZONS)).exists()


def test_diagnostic_E_rides_on_Cs_comparison_arm(toy):
    R, _ = toy
    for bench in R.BENCHMARKS:
        for T in R.HORIZONS:
            ref = [R.spec("reference", bench, T, s)
                   for s in R.eval_seeds(R.N["C"])]
            assert [j["diag"] for j in ref[:2]] == ["E", "E"]
            assert ref[0] in R.jobs_C() and ref[0] in R.jobs_B()


def test_store_reuses_only_an_exact_key(toy):
    R, _ = toy
    j = R.spec("single_scale", "triangle_peak08", 200, 1000, scale=1)
    R.execute(j)
    store = R.Store(R.REVISION, R.EXPERIMENT)
    assert store.load(j) is not None
    assert store.load({**j, "scale": 2}) is None
    assert store.load({**j, "sigma": 0.2}) is None
