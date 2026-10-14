"""The three comparisons of the revised experimental section.

    (1) as analysed   every method at the constants its own analysis gives
    (2) matched       every method at a common beta_t = C log(t+1), C swept
    (3) tuned         every method at its own best C

(1) answers "how do the algorithms behave as published". It confounds the
algorithm with the conservativeness of its analysis: the union-bound log terms
are 30.23 (LiP-UCB, S_M = 2044 cells), 19.52 (GridUCB, K = 22 arms) and 9.21
(HOO, no union over nodes), and beta enters the regret as beta^(1/(d+2)).
(2) removes that confound. (3) asks what each method can do at its best.

Two protocol points:

  * C* is selected on a TUNING seed block and the comparison is reported on a
    DISJOINT evaluation block. Selecting and testing on the same seeds biases
    the winner downwards.
  * Regret distributions under a tuned C are heavily skewed -- the same
    configuration produced 15.3 and 395.4 on different seeds -- so the summary
    is the median with an interquartile range, and the test is the Wilcoxon
    signed-rank test on paired seeds, with a paired t on log regret as a
    secondary check.

Usage:
    lipucb/bin/python scripts/probe_three_comparisons.py --stage tuning --seeds 16
    lipucb/bin/python scripts/probe_three_comparisons.py --stage power
    lipucb/bin/python scripts/probe_three_comparisons.py --stage eval --seeds 40
"""

from __future__ import annotations

import argparse
import json
import math
import os
import statistics
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import numpy as np

from lipucb.experiment.runner import SingleRunConfig, run_single

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _persist import Store, write_provenance  # noqa: E402

BENCHMARKS = ("triangle_1d", "sine_1d")
HORIZON = 10_000
SIGMA, DELTA = 0.10, 0.05
COEFFICIENTS = (0.002, 0.004, 0.008, 0.0156, 0.0312, 0.0625, 0.125, 0.25,
                0.5, 1.0, 2.0, 4.0, 8.0)
MATCHED = ("LiP-UCB", "GridUCB", "HOO")
# Seed blocks are disjoint by construction.
TUNING_BASE, EVAL_BASE = 0, 1_000

AS_ANALYSED = [
    ("LiP-UCB",            "lip_ucb_faithful", {}),
    ("GridUCB width only", "grid_ucb_cal",     {"grid_rule": "legacy"}),
    ("GridUCB width+grid", "grid_ucb_cal",     {"grid_rule": "calibrated"}),
    ("HOO",                "hoo_cal",          {}),
    ("Zooming",            "zooming_cover_cal",      {}),
    ("HCT",                "hct_cal",          {}),
    ("POO",                "poo_cal",          {}),
    ("PCT",                "gpo_hct_cal",          {}),
    ("StoSOO",             "sto_soo_cal",      {"partition": "deterministic"}),
]

# Runs are stored one per key under STORE/runs/s1; the three_*.json files in
# OUT are row indexes rebuilt from the store, never the record of what ran.
STORE = ROOT / "results/revision_4_1_sigma_corrected"
EXPERIMENT = "s1"
OUT = STORE / "s1"
TUNING_SEEDS, EVAL_SEEDS, QUANTILE_SEEDS = 16, 40, 400


def matched_config(method, coefficient):
    if method == "LiP-UCB":
        return dict(algorithm="lip_ucb_tight_confidence",
                    confidence_rule="tuned",
                    confidence_coefficient=coefficient)
    if method == "GridUCB":
        return dict(algorithm="grid_ucb_cal",
                    confidence_coefficient_grid=coefficient)
    return dict(algorithm="hoo_cal", confidence_coefficient_hoo=coefficient)


def _config(spec):
    kind, label, coefficient, bench, seed, extra = spec
    # "tuned" is the same construction as "matched", just at C* only.
    return (matched_config(label, coefficient)
            if kind in ("matched", "tuned") else extra)


def run_key(spec):
    """Everything that determines the run.  "matched" and "tuned" share a
    construction, so a tuned run at C* on an evaluation seed IS the matched
    run there and is stored once."""
    kind, label, coefficient, bench, seed, extra = spec
    return {"experiment": EXPERIMENT,
            "construction": "matched" if kind in ("matched", "tuned")
            else kind,
            "label": label, "coefficient": coefficient,
            "config": _config(spec), "benchmark": bench, "noise": "gaussian",
            "noise_sigma": SIGMA, "algo_sigma": SIGMA, "delta": DELTA,
            "horizon": HORIZON, "tie_break": "random", "seed": seed}


def job(spec, root=None):
    kind, label, coefficient, bench, seed, extra = spec
    store = Store(Path(root or STORE), EXPERIMENT)
    key = run_key(spec)
    record = store.load(key)
    if record is None:
        result = run_single(SingleRunConfig(
            benchmark=bench, noise="gaussian", horizon=HORIZON, seed=seed,
            noise_sigma=SIGMA, algo_sigma=SIGMA, delta=DELTA, output_dir=None,
            tie_break="random", **_config(spec)))
        store.save(key, result)
        regret = float(result["summary"]["final_cumulative_regret"])
    else:
        regret = float(record["summary"]["final_cumulative_regret"])
    return (kind, label, coefficient, bench, seed, regret)


def run_jobs(jobs, path, workers=6, extra=None):
    """Run whatever the store does not hold under the exact key.

    The row index at ``path`` is merged, not trusted: rows for these jobs are
    rewritten from the store, rows for other jobs are kept, so a later stage
    writing to the same index cannot drop an earlier one's rows.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    store = Store(STORE, EXPERIMENT)
    index = {}
    if path.exists():
        for row in json.loads(path.read_text()):
            index[tuple(row[:5])] = row
    todo = []
    for spec in jobs:
        record = store.load(run_key(spec))
        if record is None:
            todo.append(spec)
        else:
            index[tuple(spec[:5])] = list(spec[:5]) + [
                float(record["summary"]["final_cumulative_regret"])]
    print(f"{len(jobs)} runs ({len(todo)} to run) -> {path}", flush=True)
    write_provenance(STORE, f"{EXPERIMENT}_{path.stem}",
                     {"runs_total": len(jobs), "runs_to_do": len(todo),
                      **(extra or {})})
    with ProcessPoolExecutor(max_workers=workers) as pool:
        futures = [pool.submit(job, spec, str(STORE)) for spec in todo]
        for i, future in enumerate(futures, 1):
            row = future.result()
            index[tuple(row[:5])] = list(row)
            if i % 100 == 0 or i == len(todo):
                _write_index(path, index)
                print(f"  {i}/{len(todo)}", flush=True)
    return _write_index(path, index)


def _write_index(path, index):
    """Merge into whatever is on disk now: two stages writing the same index
    concurrently must not drop each other's rows (as eval once dropped the
    quantile rows by writing an index it had loaded before they existed)."""
    merged = {}
    if path.exists():
        for row in json.loads(path.read_text()):
            merged[tuple(row[:5])] = row
    merged.update(index)
    tmp = path.with_suffix(f".json.{os.getpid()}.tmp")
    tmp.write_text(json.dumps(list(merged.values())))
    tmp.replace(path)
    return list(merged.values())


def stage_tuning(seeds, workers=6):
    jobs = [("matched", m, c, b, TUNING_BASE + s, None)
            for b in BENCHMARKS for m in MATCHED
            for c in COEFFICIENTS for s in range(seeds)]
    run_jobs(jobs, OUT / "three_tuning.json", workers)


def tuned_coefficients():
    """C* per method per benchmark, fixed on the tuning block.

    Selected before the evaluation seeds are touched, so the reported
    comparison is not biased by the selection.  The criterion is the median,
    as everywhere else in the revision (E4, 4.2), not the mean.
    """
    table = load(OUT / "three_tuning.json")
    n = len(BENCHMARKS) * len(MATCHED) * len(COEFFICIENTS) * TUNING_SEEDS
    if sum(len(v) for v in table.values()) < n:
        raise SystemExit("tuning block incomplete; run --stage tuning first")
    best = {}
    for bench in BENCHMARKS:
        for m in MATCHED:
            cs = available_coefficients(table, "matched", bench, m)
            medians = [statistics.median(
                table[("matched", bench, m, c)].values()) for c in cs]
            i = min(range(len(medians)), key=lambda j: medians[j])
            best[(bench, m)] = cs[i]
    return best


def stage_eval(seeds, workers=6):
    """Comparisons (1) and (2) on the evaluation block.

    Neither depends on the tuning block, so this runs alongside it; the
    C*-only top-up for (3) is ``--stage quantile``, after tuning.
    """
    jobs = [("matched", m, c, b, EVAL_BASE + s, None)
            for b in BENCHMARKS for m in MATCHED
            for c in COEFFICIENTS for s in range(seeds)]
    jobs += [("as_analysed", label, None, b, EVAL_BASE + s, dict(
                  algorithm=algorithm, **extra))
             for b in BENCHMARKS for label, algorithm, extra in AS_ANALYSED
             for s in range(seeds)]
    run_jobs(jobs, OUT / "three_eval.json", workers)


def eval_coefficients(sweep_seeds=40):
    """C* selected on the EVALUATION sweep itself.

    This is the optimistic protocol: selecting and testing on the same seeds
    biases every method's reported regret downwards (the winner's curse).
    After the 2026-09-26 audit it is printed by ``--stage report --selection
    eval`` as an exploratory statistic only; no table uses it.
    """
    table = load(OUT / "three_eval.json")
    best = {}
    for bench in BENCHMARKS:
        for m in MATCHED:
            cs = available_coefficients(table, "matched", bench, m)
            medians = []
            for c in cs:
                vals = table[("matched", bench, m, c)]
                keep = [v for s, v in sorted(vals.items())][:sweep_seeds]
                medians.append(statistics.median(keep))
            i = min(range(len(medians)), key=lambda j: medians[j])
            best[(bench, m)] = (cs[i], medians[i], i in (0, len(cs) - 1))
    return best


# ----------------------------------------------------------------- report
def _quartiles(values):
    v = sorted(values)
    return (statistics.median(v),
            np.percentile(v, 25), np.percentile(v, 75))


def _bootstrap_ratio_ci(a, b, rng, draws=20_000):
    """Percentile CI for median(a)/median(b), resampling seed PAIRS.

    The pairing is what makes the comparison low-variance: the same seed
    drives both arms, so a hard instantiation of the noise moves both.
    """
    a, b = np.asarray(a), np.asarray(b)
    idx = rng.integers(0, len(a), size=(draws, len(a)))
    ratios = np.median(a[idx], axis=1) / np.median(b[idx], axis=1)
    return np.percentile(ratios, 2.5), np.percentile(ratios, 97.5)


def _compare(a, b, rng, margin=1.20):
    """Wilcoxon signed-rank, a bootstrap CI, and a TOST equivalence verdict."""
    from scipy.stats import wilcoxon
    stat, pvalue = wilcoxon(a, b)
    lo, hi = _bootstrap_ratio_ci(a, b, rng)
    # Equivalence: the whole CI inside [1/margin, margin].
    equivalent = (lo > 1.0 / margin) and (hi < margin)
    return pvalue, lo, hi, equivalent


def stage_report(margin, selection="tuning"):
    table = load(OUT / "three_eval.json")
    rng = np.random.default_rng(0)
    if selection == "eval":
        best = {k: v[0] for k, v in eval_coefficients().items()}
    else:
        best = tuned_coefficients()

    def seeds_of(key):
        return sorted(table[key].keys())

    for bench in BENCHMARKS:
        print("\n" + "=" * 100)
        print(bench)
        print("=" * 100)

        # ---------------------------------------------------- (1)
        key = ("as_analysed", bench, "LiP-UCB", None)
        lip_seeds = seeds_of(key)
        lip = [table[key][s] for s in lip_seeds]
        print(f"\n(1) AS ANALYSED -- each method at its own constants "
              f"(n = {len(lip)})")
        print(f"{'method':>20}{'median':>10}{'IQR':>19}{'ratio to LiP':>14}"
              f"{'95% CI':>20}{'p':>10}")
        rows = []
        for label, _, _ in AS_ANALYSED:
            vals = [table[("as_analysed", bench, label, None)][s]
                    for s in lip_seeds]
            rows.append((statistics.median(vals), label, vals))
        for med, label, vals in sorted(rows):
            q1, q3 = np.percentile(vals, 25), np.percentile(vals, 75)
            if label == "LiP-UCB":
                print(f"{label:>20}{med:>10.1f}"
                      f"{f'[{q1:.1f}, {q3:.1f}]':>19}{'1.000':>14}"
                      f"{'--':>20}{'--':>10}")
                continue
            pvalue, lo, hi, _ = _compare(lip, vals, rng, margin)
            print(f"{label:>20}{med:>10.1f}{f'[{q1:.1f}, {q3:.1f}]':>19}"
                  f"{statistics.median(lip)/med:>14.3f}"
                  f"{f'[{lo:.3f}, {hi:.3f}]':>20}{pvalue:>10.2e}")

        # ---------------------------------------------------- (2)
        cs = available_coefficients(table, "matched", bench, "LiP-UCB")
        n2 = len(seeds_of(("matched", bench, "LiP-UCB", cs[0])))
        print(f"\n(2) MATCHED -- beta_t = C log(t+1) for every method "
              f"(n = {n2}); median regret")
        head = "".join(f"{c:>9}" for c in cs)
        print(f"{'method':>10}{head}")
        for m in MATCHED:
            row = "".join(
                f"{statistics.median(table[('matched', bench, m, c)].values()):>9.1f}"
                for c in cs)
            print(f"{m:>10}{row}")
        print(f"\n{'LiP-UCB / rival, median ratio (bold = p < 0.05)':>10}")
        print(f"{'pair':>18}{head}")
        for m in ("GridUCB", "HOO"):
            row = ""
            for c in cs:
                ks = seeds_of(("matched", bench, "LiP-UCB", c))
                a = [table[("matched", bench, "LiP-UCB", c)][s] for s in ks]
                b = [table[("matched", bench, m, c)][s] for s in ks]
                pvalue, _, _, _ = _compare(a, b, rng, margin)
                ratio = statistics.median(a) / statistics.median(b)
                row += f"{(f'*{ratio:.2f}' if pvalue < 0.05 else f'{ratio:.3f}'):>9}"
            print(f"{'LiP-UCB / ' + m:>18}{row}")

        # ---------------------------------------------------- (3)
        origin = ("the EVALUATION block (optimistic: selection and test "
                  "share seeds)" if selection == "eval"
                  else "a DISJOINT tuning block (unbiased)")
        print(f"\n(3) TUNED -- each method at its own C*, selected on {origin}")
        print(f"{'method':>10}{'C*':>8}{'n':>5}{'median':>10}{'IQR':>19}")
        series = {}
        for m in MATCHED:
            c = best[(bench, m)]
            merged = dict(table[("matched", bench, m, c)])
            merged.update(table.get(("tuned", bench, m, c), {}))
            ks = sorted(merged)
            series[m] = (c, ks, [merged[s] for s in ks])
            med, q1, q3 = _quartiles(series[m][2])
            print(f"{m:>10}{c:>8}{len(ks):>5}{med:>10.1f}"
                  f"{f'[{q1:.1f}, {q3:.1f}]':>19}")
        c_lip, ks_lip, lip3 = series["LiP-UCB"]
        print(f"\n{'pair':>18}{'n':>5}{'median ratio':>14}{'95% CI':>20}"
              f"{'p':>10}   verdict at +-{round((margin - 1) * 100)}%")
        for m in ("GridUCB", "HOO"):
            _, ks_m, other = series[m]
            common = sorted(set(ks_lip) & set(ks_m))
            a = [v for s, v in zip(ks_lip, lip3) if s in common]
            b = [v for s, v in zip(ks_m, other) if s in common]
            pvalue, lo, hi, equivalent = _compare(a, b, rng, margin)
            if pvalue < 0.05:
                verdict = "different"
            elif equivalent:
                verdict = "EQUIVALENT"
            else:
                verdict = "inconclusive"
            print(f"{'LiP-UCB / ' + m:>18}{len(common):>5}"
                  f"{statistics.median(a)/statistics.median(b):>14.3f}"
                  f"{f'[{lo:.3f}, {hi:.3f}]':>20}{pvalue:>10.2e}   {verdict}")


# ------------------------------------------------------------------ latex
TEX_DIR = Path(__file__).resolve().parents[1] / "paper/manuscript_revision"

PRETTY = {"triangle_1d": r"\texttt{triangle\_1d}",
          "sine_1d": r"\texttt{sine\_1d}"}

NICE = {"en": {"GridUCB width only": "GridUCB (coarse grid)",
               "GridUCB width+grid": "GridUCB (rate-matched grid)"},
        "ja": {"GridUCB width only": r"GridUCB（粗い格子）",
               "GridUCB width+grid": r"GridUCB（整合腕数の格子）"}}

STR = {
 "en": {
  "t1cap": r"\textbf{Every method at the constants its own analysis "
           r"prescribes.} Median cumulative regret at $T=10^4$ over $n=40$ "
           r"independent runs, with the interquartile range. The noise scale "
           r"$\sigma=0.1$ and the confidence level $\delta=0.05$ are common "
           r"to all methods. The ratio is "
           r"$\mathrm{med}(\text{LiP-UCB})/\mathrm{med}(\text{method})$, so a "
           r"value above one means the method beats LiP-UCB; the interval is "
           r"a percentile bootstrap over the $n$ seed pairs, so an interval "
           r"that excludes $1$ is a difference at the $5\%$ level. @rank@",
  "t1head": r"method & median & IQR & ratio to LiP-UCB [95\% CI] \\",
  "t2cap": r"\textbf{Every method at a matched exploration level.} Median "
           r"cumulative regret at $T=10^4$ over $n=40$ runs when every method "
           r"uses the confidence width $\sigma\sqrt{2\beta_t/n}$ with the "
           r"common $\beta_t=C\log(t+1)$. Lines are medians and bands are "
           r"interquartile ranges; diamonds mark each method's $C^\star$ as "
           r"chosen on the tuning runs. "
           r"Zooming is excluded because its radius controls coverage and arm "
           r"activation. For HCT, POO, PCT and StoSOO, changing the radius "
           r"also affects partition refinement. The minimum "
           r"sits at a different $C$ for each method and each instance, so no "
           r"single vertical slice is a fair comparison; "
           r"Table~\ref{tab:tuned} reports each method at its own.",
  "t2acap": r"\textbf{Numerical form of Figure~\ref{fig:matched}.} Median "
            r"cumulative regret over $n=40$ runs; the minimum of each row is "
            r"in bold.",
  "t3cap": r"\textbf{Every method at its own best exploration level.} Median "
           r"cumulative regret at $T=10^4$ over $n=@n@ runs with $C^\star$ "
           r"chosen per method and per instance by median regret on "
           r"@ntune@ tuning runs whose seeds are disjoint from the evaluation "
           r"runs. Intervals are percentile bootstraps over "
           r"seed pairs over the $n$ paired runs; an interval that excludes "
           r"$1$ is a difference at the $5\%$ level. Intervals are reported "
           r"rather than $p$-values because the interval carries the size of "
           r"the effect as well as its uncertainty, whereas the magnitude of "
           r"a $p$-value here tracks $n$: @pnote@ @grid@ @hoo@",
  "t3g1": r"tuning block (unbiased)",
  "t3g2": r"evaluation block (optimistic)",
  "t3head": r"method & $C^\star$ & median [IQR] / ratio [95\% CI] & "
            r"$p_{95}$ / ratio [95\% CI] \\",
  "near": r"$d_{\mathrm{near}}$",
 },
 "ja": {
  "t1cap": r"\textbf{各手法を、自身の解析が定める定数で走らせた場合。}"
           r"$T=10^4$ における累積リグレットの中央値（独立な $n=40$ 回）と"
           r"四分位範囲。雑音尺度 $\sigma=0.1$ と信頼水準 $\delta=0.05$ は"
           r"全手法で共通。比は "
           r"$\mathrm{med}(\text{LiP-UCB})/\mathrm{med}(\text{当該手法})$ "
           r"であり、1 を超える値はその手法が LiP-UCB に勝つことを表す。"
           r"区間は $n$ 個の seed の組を単位とする百分位ブートストラップであり、"
           r"$1$ を含まなければ有意水準 $5\%$ で差があることを意味する。@rank@",
  "t1head": r"手法 & 中央値 & 四分位範囲 & LiP-UCB との比 [95\% 信頼区間] \\",
  "t2cap": r"\textbf{探索水準を揃えた場合。}全手法の信頼幅を "
           r"$\sigma\sqrt{2\beta_t/n}$ とし、$\beta_t=C\log(t+1)$ を共通に"
           r"与えたときの、$T=10^4$ における累積リグレットの中央値"
           r"（$n=40$）。実線は中央値、帯は四分位範囲、菱形は調整用 run で"
           r"選んだ各手法の $C^\star$。Zooming・HCT・POO・PCT・StoSOO は構造上除外している。"
           r"これらは信頼幅を $\nu\rho^{h}$ と比較して分割を決めるため、"
           r"$C$ を変えると離散化も変わってしまう。最小値の位置は手法ごと"
           r"問題例ごとに異なるので、$C$ を固定した縦の断面は公正な比較に"
           r"ならない。各手法を自身の最良係数で比較したものが"
           r"表~\ref{tab:tuned} である。",
  "t2acap": r"\textbf{図~\ref{fig:matched} の数値表。}$n=40$ 回の累積"
            r"リグレットの中央値。各行の最小値を太字で示す。",
  "t3cap": r"\textbf{各手法を、自身の最良の探索水準で走らせた場合。}"
           r"$T=10^4$ における累積リグレットの中央値（$n=@n@）。$C^\star$ "
           r"は手法ごと問題例ごとに、評価用 run と seed の重ならない "
           r"@ntune@ 回の調整用 run の中央値で選ぶ。区間は seed の組を単位とする百分位ブートストラップ、"
           r"区間が $1$ を含まなければ、有意水準 $5\%$ で差があることを意味する。"
           r"$p$ 値ではなく区間を報告するのは、区間が効果の大きさと不確実性を"
           r"同時に伝えるのに対し、$p$ 値の桁数はここでは主に $n$ を反映する"
           r"ためである。実際、@pnote@@grid@@hoo@",
  "t3g1": r"調整用ブロック（不偏）",
  "t3g2": r"評価ブロック（楽観的）",
  "t3head": r"手法 & $C^\star$ & 中央値 [四分位範囲] / 比 [95\% 区間] & "
            r"$p_{95}$ / 比 [95\% 区間] \\",
  "near": r"近最適次元",
 },
}


def _p(value):
    if value < 1e-4:
        return "$<10^{%d}$" % (int(math.floor(math.log10(value))) + 1)
    return f"{value:.3f}"



def _tex_p(value):
    """A p-value as TeX, in scientific form once it leaves the decimal range."""
    if value >= 1e-3:
        return f"{value:.2f}"
    exponent = math.floor(math.log10(value))
    return f"{value / 10 ** exponent:.1f}\\times10^{{{exponent}}}"


def _tuned_caption(S, lang, table, series, picks, rng, margin):
    """Fill the caption's data-dependent sentences from the runs themselves.

    These three sentences -- the sample size, the p-value illustration and
    the verdict against HOO -- used to be fixed text. A later topup raised
    the seed count, which changed all three and silently falsified two of
    them: the ratio moved, and the HOO comparison on sine_1d, reported as
    unresolved, now resolves. A caption that states a conclusion has to be
    generated from the same runs as the table beneath it.
    """
    from scipy.stats import wilcoxon

    def paired(bench, rival, protocol):
        ks_l, a_all = series(bench, "LiP-UCB", picks[protocol][(bench, "LiP-UCB")])
        ks_r, b_all = series(bench, rival, picks[protocol][(bench, rival)])
        common = set(ks_l) & set(ks_r)
        return ([v for k, v in zip(ks_l, a_all) if k in common],
                [v for k, v in zip(ks_r, b_all) if k in common])

    n = min(len(series(b, m, picks[p][(b, m)])[0])
            for b in BENCHMARKS for m in MATCHED for p in ("tuning",))

    # The illustration: one real contrast, priced at a small and a large n.
    a, b = paired(BENCHMARKS[0], "GridUCB", "tuning")
    ratio = statistics.median(a) / statistics.median(b)
    small = _tex_p(float(wilcoxon(a[:10], b[:10]).pvalue))
    large = _tex_p(float(wilcoxon(a, b).pvalue))
    pnote = {"en": f"the same ${ratio:.2f}$ ratio moves from $p={small}$ at "
                   f"$n=10$ to $p={large}$ at $n={len(a)}$.",
             "ja": f"同じ比 ${ratio:.2f}$ に対して $p$ は $n=10$ で "
                   f"${small}$、$n={len(a)}$ で ${large}$ となる。"}[lang]

    # The verdict against HOO, on the unbiased protocol.
    parts, resolved_all = [], True
    for bench in BENCHMARKS:
        a, b = paired(bench, "HOO", "tuning")
        _, lo, hi, _ = _compare(a, b, rng, margin)
        ratio = statistics.median(a) / statistics.median(b)
        resolved_all &= (hi < 1.0 or lo > 1.0)
        mark = "" if (hi < 1.0 or lo > 1.0) else {
            "en": " (unresolved)", "ja": "（未決）"}[lang]
        joiner = {"en": " ", "ja": " は "}[lang]
        parts.append(f"{PRETTY[bench]}{joiner}${ratio:.2f}$ "
                     f"$[{lo:.2f},{hi:.2f}]${mark}")
    lead = {"en": ("Against HOO, LiP-UCB is worse on both instances: "
                   if resolved_all else "Against HOO: "),
            "ja": ("HOO に対しては両方の問題例で LiP-UCB が劣る。"
                   if resolved_all else "HOO に対しては、")}[lang]
    tail = {"en": ".", "ja": "。"}[lang]
    hoo = lead + {"en": "; ", "ja": "、"}[lang].join(parts) + tail
    # Whether the ordering against GridUCB differs between the instances is
    # read off the intervals, not asserted.
    signs = {}
    for bench in BENCHMARKS:
        a, b = paired(bench, "GridUCB", "tuning")
        _, lo, hi, _ = _compare(a, b, rng, margin)
        signs[bench] = (statistics.median(a) / statistics.median(b), lo, hi,
                        -1 if hi < 1.0 else (1 if lo > 1.0 else 0))
    cells = [f"{PRETTY[b]} ${r:.2f}$ $[{lo:.2f},{hi:.2f}]$"
             for b, (r, lo, hi, _) in signs.items()]
    sep = {"en": "; ", "ja": "、"}[lang]
    if {v[3] for v in signs.values()} == {-1, 1}:
        grid = {"en": "Against GridUCB the ordering differs between the "
                      "instances: ", "ja": "GridUCB との優劣は問題例によって"
                      "入れ替わる。"}[lang] + sep.join(cells) + tail
    else:
        grid = {"en": "Against GridUCB: ", "ja": "GridUCB に対しては、"}[lang] \
            + sep.join(cells) + tail
    caption = S["t3cap"]
    for token, value in (("@n@", f"{n}$"), ("@pnote@", pnote),
                         ("@ntune@", f"${TUNING_SEEDS}$"), ("@grid@", grid),
                         ("@hoo@", hoo)):
        assert token in caption, f"{token} missing from the caption"
        caption = caption.replace(token, value)
    return caption


def stage_latex(margin, lang="en"):
    """Emit the tables and the figure float from the stored runs.

    Generated, never transcribed: every number in the experimental section
    should be traceable to the run file that produced it.
    """
    S, nice = STR[lang], NICE[lang]
    table = load(OUT / "three_eval.json")
    rng = np.random.default_rng(0)
    suffix = "" if lang == "en" else "_ja"
    L = ["% Generated by scripts/probe_three_comparisons.py --stage latex"
         f" --lang {lang}.", "% Do not edit by hand; regenerate instead.", ""]

    # ---------------------------------------------------------- Table 1
    ranks = []
    for bench in BENCHMARKS:
        meds = sorted((statistics.median(
            table[("as_analysed", bench, lab, None)].values()), lab)
            for lab, _, _ in AS_ANALYSED)
        ranks.append(1 + [lab for _, lab in meds].index("LiP-UCB"))
    rank = ({"en": f"LiP-UCB ranks {ranks[0]} and {ranks[1]} of "
                   f"{len(AS_ANALYSED)} on the two instances.",
             "ja": f"LiP-UCB の順位は {len(AS_ANALYSED)} 手法中、"
                   f"{PRETTY[BENCHMARKS[0]]} で {ranks[0]} 位、"
                   f"{PRETTY[BENCHMARKS[1]]} で {ranks[1]} 位である。"}[lang])
    D_NEAR = json.loads((STORE / "d_near.json").read_text())
    L += [r"\begin{table}[htbp]", r"\centering", r"\small",
          r"\caption{" + S["t1cap"].replace("@rank@", rank) + "}",
          r"\label{tab:as-analysed}",
          r"\begin{tabular}{lrll}", r"\toprule", S["t1head"], r"\midrule"]
    for bench in BENCHMARKS:
        key = ("as_analysed", bench, "LiP-UCB", None)
        seeds = sorted(table[key])
        lip = [table[key][s] for s in seeds]
        rows = sorted(
            (statistics.median([table[("as_analysed", bench, lab, None)][s]
                                for s in seeds]), lab)
            for lab, _, _ in AS_ANALYSED)
        L.append(r"\multicolumn{4}{l}{%s, %s $=%s$} \\"
                 % (PRETTY[bench], S["near"],
                    "%.2f" % D_NEAR[bench]["d_near"]))
        for med, lab in rows:
            vals = [table[("as_analysed", bench, lab, None)][s] for s in seeds]
            q1, q3 = np.percentile(vals, 25), np.percentile(vals, 75)
            name = nice.get(lab, lab)
            if lab == "LiP-UCB":
                L.append(r"\quad \textbf{%s} & \textbf{%.1f} & [%.1f, %.1f] "
                         r"& --- \\" % (name, med, q1, q3))
                continue
            pvalue, lo, hi, _ = _compare(lip, vals, rng, margin)
            del pvalue   # see the caption: the interval is the report
            L.append(r"\quad %s & %.1f & [%.1f, %.1f] & %.2f [%.2f, %.2f] \\"
                     % (name, med, q1, q3,
                        statistics.median(lip) / med, lo, hi))
        L.append(r"\midrule" if bench != BENCHMARKS[-1] else r"\bottomrule")
    L += [r"\end{tabular}", r"\end{table}", ""]

    # ------------------------------------------------- Figure (was Table 2)
    i_fig = len(L)
    L += [r"\begin{figure}[htbp]", r"\centering",
          r"\includegraphics[width=\textwidth]{figures/matched_beta%s.pdf}"
          % suffix,
          r"\caption{" + S["t2cap"] + "}", r"\label{fig:matched}",
          r"\end{figure}", ""]

    # ---------------------------------------------------------- Table 3
    i_tuned = len(L)
    picks = {"tuning": tuned_coefficients()}

    def series(bench, m, c):
        merged = dict(table[("matched", bench, m, c)])
        merged.update(table.get(("tuned", bench, m, c), {}))
        ks = sorted(merged)
        return ks, [merged[s] for s in ks]

    L += [r"\begin{table}[htbp]", r"\centering", r"\small",
          r"\caption{" + _tuned_caption(S, lang, table, series, picks, rng,
                                        margin) + "}",
          r"\label{tab:tuned}",
          r"\begin{tabular}{lrll}", r"\toprule", S["t3head"], r"\midrule"]
    for bench in BENCHMARKS:
        L.append(r"\multicolumn{4}{l}{%s} \\" % PRETTY[bench])
        for m in MATCHED:
            c = picks["tuning"][(bench, m)]
            _, vals = series(bench, m, c)
            med, q1, q3 = _quartiles(vals)
            L.append(r"\quad %s & $%g$ & %.1f [%.1f, %.1f] & %.1f \\"
                     % (m, c, med, q1, q3, float(np.percentile(vals, 95))))
        L.append(r"\addlinespace")
        for m in ("GridUCB", "HOO"):
            ks_l, a_all = series(bench, "LiP-UCB",
                                 picks["tuning"][(bench, "LiP-UCB")])
            ks_m, b_all = series(bench, m, picks["tuning"][(bench, m)])
            common = sorted(set(ks_l) & set(ks_m))
            a = [v for s, v in zip(ks_l, a_all) if s in common]
            b = [v for s, v in zip(ks_m, b_all) if s in common]
            _, lo, hi, _ = _compare(a, b, rng, margin)
            ra = np.asarray(a); rb = np.asarray(b)
            idx = rng.integers(0, len(ra), size=(20_000, len(ra)))
            p95 = (np.percentile(ra[idx], 95, axis=1)
                   / np.percentile(rb[idx], 95, axis=1))
            L.append(r"\quad \emph{LiP-UCB / %s} & & %.2f [%.2f, %.2f] & "
                     r"%.2f [%.2f, %.2f] \\"
                     % (m, statistics.median(a) / statistics.median(b), lo, hi,
                        np.percentile(ra, 95) / np.percentile(rb, 95),
                        np.percentile(p95, 2.5), np.percentile(p95, 97.5)))
        L.append(r"\midrule" if bench != BENCHMARKS[-1] else r"\bottomrule")
    L += [r"\end{tabular}", r"\end{table}", ""]

    path = TEX_DIR / f"tables_three_comparisons{suffix}.tex"
    path.write_text("\n".join(L) + "\n")
    print("wrote", path)
    # The same floats one per file, for documents that use only some of them.
    for stem, part in (("figure_s1_matched", L[i_fig:i_tuned]),
                       ("table_s1_tuned", L[i_tuned:])):
        path = TEX_DIR / f"{stem}{suffix}.tex"
        path.write_text("\n".join(L[:3] + part) + "\n")
        print("wrote", path)

    # ------------------------------------------- appendix: the sweep numbers
    cs = available_coefficients(table, "matched", BENCHMARKS[0], "LiP-UCB")
    A = [L[0], L[1], "", r"\begin{table}[htbp]", r"\centering", r"\footnotesize",
         r"\setlength{\tabcolsep}{3.0pt}",
         r"\caption{" + S["t2acap"] + "}", r"\label{tab:matched-appendix}",
         r"\begin{tabular}{l" + "r" * len(cs) + "}", r"\toprule",
         r"$C$ & " + " & ".join("$%g$" % c for c in cs) + r" \\", r"\midrule"]
    for bench in BENCHMARKS:
        A.append(r"\multicolumn{%d}{l}{%s} \\" % (len(cs) + 1, PRETTY[bench]))
        for m in MATCHED:
            meds = [statistics.median(table[("matched", bench, m, c)].values())
                    for c in cs]
            lo = min(range(len(meds)), key=lambda j: meds[j])
            cells = [(r"\textbf{%.0f}" % v) if i == lo else ("%.0f" % v)
                     for i, v in enumerate(meds)]
            A.append(r"\quad %s & " % m + " & ".join(cells) + r" \\")
        A.append(r"\midrule" if bench != BENCHMARKS[-1] else r"\bottomrule")
    A += [r"\end{tabular}", r"\end{table}", ""]
    path = TEX_DIR / f"table_matched_sweep_appendix{suffix}.tex"
    path.write_text("\n".join(A) + "\n")
    print("wrote", path)




def _sci(value, digits=2):
    """LaTeX scientific notation; a naive string replace put the
    closing brace outside the math mode."""
    exponent = int(math.floor(math.log10(abs(value))))
    mantissa = value / 10 ** exponent
    return "$%.*f \\cdot 10^{%d}$" % (digits, mantissa, exponent)


def stage_setup_table(lang="en"):
    """Instance constants, derived rather than quoted.

    Everything here follows from (d, L, sigma, T) through the formulas in the
    algorithm and in the calibration rule, so it is computed from the registry
    instead of being copied into the text by hand.
    """
    from lipucb.algorithms.lip_ucb_faithful import FaithfulLiPUCB
    from lipucb.experiment.registry import (
        make_benchmark, _rate_matched_grid_size)

    cap = {
     "en": r"\textbf{Constants of the two instances.} Everything below the "
           r"double rule is derived from $(d, L, \sigma, T)$ and is not a "
           r"free choice: $\varepsilon^\star$ and $M$ from the scale family, "
           r"$S_M=\sum_m k_m^d$ from the cover, and $K$ from balancing the "
           r"discretisation error $LTK^{-1/d}$ against the finite-armed "
           r"statistical term $\sigma\sqrt{KT}$. $d_{\mathrm{near}}$ is "
           r"measured, as the log-log slope of the $\varepsilon/(8L)$-packing "
           r"number of the $2\varepsilon$-optimal set over "
           r"$\varepsilon=2^{-2},\dots,2^{-10}$.",
     "ja": r"\textbf{2 つの問題例の定数。}二重線より下はすべて "
           r"$(d, L, \sigma, T)$ から導かれるもので、自由に選べる量では"
           r"ない。$\varepsilon^\star$ と $M$ は尺度族から、"
           r"$S_M=\sum_m k_m^d$ は被覆から、$K$ は離散化誤差 "
           r"$LTK^{-1/d}$ と有限腕の統計項 $\sigma\sqrt{KT}$ の釣り合いから"
           r"定まる。$d_{\mathrm{near}}$ は実測値であり、"
           r"$2\varepsilon$-最適集合の半径 $\varepsilon/(8L)$ における "
           r"packing 数を $\varepsilon=2^{-2},\dots,2^{-10}$ で両対数回帰"
           r"した傾きである。"}[lang]
    lbl = {"en": ["dimension $d$", "Lipschitz constant $L$", "maximum $f^\\star$",
                  "near-optimality dimension $d_{\\mathrm{near}}$ (measured)",
                  "balanced scale $\\varepsilon^\\star$", "number of scales $M$",
                  "cover cardinality $S_M$", "finest cell radius $r_M$",
                  "argmax grid points", "rate-matched arms $K$",
                  "$\\beta$ at $T$: LiP-UCB", "\\quad GridUCB (at $N=T/K$)",
                  "\\quad HOO"],
           "ja": ["次元 $d$", "リプシッツ定数 $L$", "最大値 $f^\\star$",
                  "近最適次元 $d_{\\mathrm{near}}$（実測）",
                  "均衡尺度 $\\varepsilon^\\star$", "尺度の数 $M$",
                  "被覆の濃度 $S_M$", "最細セル半径 $r_M$",
                  "argmax 格子点数", "整合腕数 $K$",
                  "$T$ での $\\beta$：LiP-UCB", "\\quad GridUCB（$N=T/K$）",
                  "\\quad HOO"]}[lang]
    D_NEAR = {"triangle_1d": "0.019", "sine_1d": "0.482"}
    T, SIGMA, DELTA = 10_000, 0.10, 0.05

    cols, head = [], []
    for name in BENCHMARKS:
        b = make_benchmark(name)
        d, Lc = b.dimension, float(b.lipschitz_constant)
        fam = FaithfulLiPUCB.scale_family(d, Lc, SIGMA, T)
        S_M = sum(k ** d for k in fam["k"])
        K = _rate_matched_grid_size(b, T, SIGMA)
        N = max(T // K, 1)
        head.append(PRETTY[name])
        cols.append([
            f"${d}$", f"${Lc:.4g}$", f"${b.optimum_value:g}$", D_NEAR[name],
            f"${fam['eps_star']:.4g}$", f"${fam['M']}$", f"${S_M}$",
            _sci(fam["radii"][-1]),
            f"${FaithfulLiPUCB.default_grid_points_per_axis(d, Lc, SIGMA, T)}$",
            f"${K}$",
            "$%.1f$" % (math.log(math.pi**2 * S_M / (3*DELTA)) + 2*math.log(T)),
            "$%.1f$" % (math.log(math.pi**2 * K / (3*DELTA)) + 2*math.log(N)),
            "$%.1f$" % math.log(T)])
    L = ["% Generated by scripts/probe_three_comparisons.py --stage setup.",
         "% Do not edit by hand; regenerate instead.", "",
         r"\begin{table}[htbp]", r"\centering", r"\small",
         r"\caption{" + cap + "}", r"\label{tab:setup}",
         r"\begin{tabular}{lrr}", r"\toprule",
         " & " + " & ".join(head) + r" \\", r"\midrule"]
    for i, name in enumerate(lbl):
        L.append(name + " & " + " & ".join(c[i] for c in cols) + r" \\")
        if i == 2:
            L.append(r"\midrule")
    L += [r"\bottomrule", r"\end{tabular}", r"\end{table}", ""]
    suffix = "" if lang == "en" else "_ja"
    path = TEX_DIR / f"table_setup{suffix}.tex"
    path.write_text("\n".join(L) + "\n")
    print("wrote", path)


def stage_quantile(total_seeds, workers=6):
    """Raise every C* configuration to `total_seeds`, for the p95 report.

    Comparison (3) is the one whose distribution is skewed: tuning C down
    lowers the median and thickens the right tail, and it does so by different
    amounts for different methods. The paper's theorem bounds a (1-delta)
    quantile, not a mean, so the quantile is the statistic that corresponds to
    it -- and a quantile in the tail needs far more runs than a median. At
    n = 120 the distribution-free interval for the 95th percentile is 50-86%
    of the estimate; at n = 400 it is roughly a third of that.

    Only the C* configurations are raised. The full C sweep stays at n = 40:
    its job is the shape of the curve, for which the median suffices, and
    raising all 13 coefficients would cost tens of thousands of runs.
    """
    selection = tuned_coefficients()
    configs = {(bench, method, c) for (bench, method), c in selection.items()}
    print(f"{len(configs)} C* configurations -> n = {total_seeds}")
    for bench, method, c in sorted(configs):
        print(f"  {bench}/{method} at C = {c}")
    jobs = [("tuned", m, c, b, EVAL_BASE + s)
            for (b, m, c) in sorted(configs)
            for s in range(total_seeds)]
    jobs = [(k, m, c, b, s, None) for k, m, c, b, s in jobs]
    (OUT / "three_selection.json").write_text(json.dumps(
        {f"{b}|{m}": c for (b, m), c in selection.items()}, indent=1))
    run_jobs(jobs, OUT / "three_eval.json", workers,
             extra={"selection": {f"{b}|{m}": c
                                  for (b, m), c in selection.items()}})


# ----------------------------------------------------------------- analysis
def available_coefficients(table, kind, bench, method):
    return tuple(c for c in COEFFICIENTS if (kind, bench, method, c) in table)


def load(path):
    table = {}
    for kind, label, coefficient, bench, seed, regret in json.loads(
            path.read_text()):
        key = (kind, bench, label, coefficient)
        table.setdefault(key, {})[seed] = regret
    return table


def paired_log_sd(a, b):
    """SD of paired differences of log regret; the effect is multiplicative."""
    d = [math.log(x) - math.log(y) for x, y in zip(a, b)]
    return statistics.fmean(d), statistics.stdev(d)


def required_n(mean_diff, sd, alpha_z=1.96, power_z=0.84):
    if mean_diff == 0.0:
        return math.inf
    return math.ceil(((alpha_z + power_z) * sd / abs(mean_diff)) ** 2)


def stage_power():
    table = load(OUT / "three_tuning.json")
    seeds = sorted(next(iter(table.values())).keys())
    print("=== SEEDS REQUIRED, FROM THE TUNING BLOCK ===")
    print(f"pilot n = {len(seeds)}; target: alpha = 0.05 two-sided, power 0.80")
    print("effect measured on log regret (the differences are multiplicative)\n")
    for bench in BENCHMARKS:
        best = {}
        for m in MATCHED:
            means = [statistics.fmean(table[("matched", bench, m, c)].values())
                     for c in COEFFICIENTS]
            i = min(range(len(means)), key=lambda j: means[j])
            best[m] = COEFFICIENTS[i]
        print(f"--- {bench}   tuned C*: " +
              ", ".join(f"{m}={best[m]}" for m in MATCHED))
        lip_best = [table[("matched", bench, "LiP-UCB", best["LiP-UCB"])][s]
                    for s in seeds]
        for m in ("GridUCB", "HOO"):
            other = [table[("matched", bench, m, best[m])][s] for s in seeds]
            mu, sd = paired_log_sd(lip_best, other)
            n = required_n(mu, sd)
            print(f"  (3) tuned   LiP-UCB vs {m:<8} ratio "
                  f"{math.exp(mu):>6.3f}  sd(log) {sd:>5.3f}  -> n = {n}")
        worst = {}
        for m in ("GridUCB", "HOO"):
            needs = []
            for c in COEFFICIENTS:
                a = [table[("matched", bench, "LiP-UCB", c)][s] for s in seeds]
                o = [table[("matched", bench, m, c)][s] for s in seeds]
                mu, sd = paired_log_sd(a, o)
                needs.append((required_n(mu, sd), c, math.exp(mu)))
            needs.sort()
            worst[m] = needs[-1]
            median_n = needs[len(needs) // 2][0]
            print(f"  (2) matched LiP-UCB vs {m:<8} median n over the 10 C "
                  f"= {median_n};  hardest C = {needs[-1][1]} "
                  f"(ratio {needs[-1][2]:.3f}) -> n = {needs[-1][0]}")
        print()


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--stage", required=True,
                    choices=("tuning", "power", "eval", "quantile", "report",
                             "latex", "setup"))
    ap.add_argument("--seeds", type=int, default=None,
                    help=f"default {TUNING_SEEDS} for tuning, "
                         f"{EVAL_SEEDS} for eval")
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--selection", default="tuning",
                    choices=("tuning", "eval"),
                    help="where C* is chosen for comparison (3)")
    ap.add_argument("--lang", default="en", choices=("en", "ja"))
    ap.add_argument("--margin", type=float, default=1.20,
                    help="equivalence margin as a regret ratio")
    ap.add_argument("--tuned-seeds", type=int, default=QUANTILE_SEEDS,
                    help="total seeds for comparison (3); the extra ones are "
                         "run only at each method's C*")
    args = ap.parse_args()
    if args.stage == "tuning":
        stage_tuning(args.seeds or TUNING_SEEDS, args.workers)
    elif args.stage == "eval":
        stage_eval(args.seeds or EVAL_SEEDS, args.workers)
    elif args.stage == "latex":
        stage_latex(args.margin, args.lang)
    elif args.stage == "quantile":
        stage_quantile(args.tuned_seeds, args.workers)
    elif args.stage == "setup":
        stage_setup_table(args.lang)
    elif args.stage == "report":
        stage_report(args.margin, args.selection)
    else:
        stage_power()
    print("DONE", flush=True)


if __name__ == "__main__":
    main()
