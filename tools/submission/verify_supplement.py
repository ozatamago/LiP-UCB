"""Verify file integrity, manuscript statistics, and optional query histories."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import tempfile
from collections import defaultdict
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / 'src'))
sys.path.insert(0, str(ROOT / 'scripts'))


def read(name):
    return json.loads((ROOT / name).read_text())


def close(actual, expected, location='root'):
    if isinstance(expected, dict):
        assert set(actual) == set(expected), location
        for key in expected:
            close(actual[key], expected[key], location + '/' + key)
    elif isinstance(expected, list):
        assert len(actual) == len(expected), location
        for i, (a, b) in enumerate(zip(actual, expected)):
            close(a, b, location + '/' + str(i))
    elif isinstance(expected, (int, float)) and not isinstance(expected, bool):
        assert np.isclose(actual, expected, atol=1e-9, rtol=1e-10, equal_nan=True), (location, actual, expected)
    else:
        assert actual == expected, (location, actual, expected)


def verify_records():
    totals = read('data/run_record_counts.json')
    for name, expected in totals.items():
        count = 0
        with (ROOT / name).open() as stream:
            for line in stream:
                r = json.loads(line)
                assert r['key'] and r['summary']
                assert np.isfinite(r['summary']['final_cumulative_regret'])
                count += 1
        assert count == expected, (name, count, expected)
    return sum(totals.values())


def verify_main_tables():
    from _stats import paired_ratio
    rows = read('results/exp03_06_20260930/prod_e1.json')
    cells = defaultdict(dict)
    for stage, method, benchmark, noise, seed, regret in rows:
        assert stage == 'e1'
        assert seed not in cells[benchmark, noise, method]
        cells[benchmark, noise, method][seed] = regret
    assert len(rows) == 12600
    assert len(cells) == 315
    assert all(set(v) == set(range(40)) for v in cells.values())
    source = (ROOT / 'paper/v3/main.tex').read_text()
    table_source = source.split(r'\label{tab:prod-gaussian-absolute}', 1)[1].split(r'\end{sidewaystable}', 1)[0]
    # Compare every printed mean and sample standard deviation in the Gaussian table.
    methods = ['LiP-UCB', 'GridUCB coarse', 'GridUCB matched', 'HOO',
               'Zooming', 'HCT', 'POO', 'PCT', 'StoSOO']
    checked = 0
    for benchmark in sorted({b for b, n, m in cells}):
        prefix = r'\texttt{' + benchmark.replace('_', r'\_') + '}'
        candidates = [line for line in table_source.splitlines() if line.startswith(prefix + ' & ') and r'\pm' in line]
        assert len(candidates) == 1, benchmark
        numbers = re.findall(r'([\d.]+)\s*\\pm\s*([\d.]+)', candidates[0])
        assert len(numbers) == 9
        for method, (mean, sd) in zip(methods, numbers):
            vals = np.array(list(cells[benchmark, 'gaussian', method].values()))
            assert f'{vals.mean():.1f}' == mean, (benchmark, method, 'mean')
            assert f'{vals.std(ddof=1):.1f}' == sd, (benchmark, method, 'sample_sd')
            checked += 2
    bernoulli_table = source.split(r'\label{tab:bernoulli-nine}', 1)[1].split(r'\end{table}', 1)[0]
    bernoulli_checked = 0
    for benchmark in sorted({b for b, n, m in cells}):
        prefix = r'\texttt{' + benchmark.replace('_', r'\_') + '}'
        line = next(line for line in bernoulli_table.splitlines() if line.startswith(prefix + ' & '))
        entries = line.split(' & ')[1:]
        assert len(entries) == 9
        for method, entry in zip(methods, entries):
            number = re.search(r'\d+', entry)[0]
            vals = list(cells[benchmark, 'bernoulli', method].values())
            assert f'{np.median(vals):.0f}' == number, (benchmark, method, 'Bernoulli median')
            bernoulli_checked += 1
    expected = {'GridUCB coarse': (9, 26, 0), 'GridUCB matched': (20, 15, 0),
                'Zooming': (35, 0, 0), 'StoSOO': (35, 0, 0)}
    tallies = {}
    for method, wanted in expected.items():
        counts = [0, 0, 0]
        ratios = []
        for benchmark, noise in sorted({(b, n) for b, n, m in cells}):
            a, b = cells[benchmark, noise, 'LiP-UCB'], cells[benchmark, noise, method]
            seeds = sorted(a)
            ratio = paired_ratio([a[s] for s in seeds], [b[s] for s in seeds])
            ratios.append(ratio['ratio'])
            counts[0 if ratio['excludes_one'] and ratio['ratio'] < 1 else
                   1 if ratio['excludes_one'] else 2] += 1
        assert tuple(counts) == wanted, (method, counts, wanted)
        tallies[method] = {'counts': counts, 'ratio_range': [min(ratios), max(ratios)]}
    return {'run_count': len(rows), 'printed_gaussian_statistics_checked': checked,
            'printed_bernoulli_statistics_checked': bernoulli_checked, 'tallies': tallies}


def verify_tuned():
    from report_exp03_06_only import tuned_summary
    actual = tuned_summary()
    expected = read('results/exp03_06_20260930/results_report.json')['tuned']
    close(actual, expected)
    source = (ROOT / 'paper/v3/main.tex').read_text()
    table = source.split(r'\label{tab:tuned}', 1)[1].split(r'\end{table}', 1)[0]
    checked = 0
    for benchmark, groups in actual['comparisons'].items():
        marker = r'\texttt{' + benchmark.replace('_', r'\_') + '}'
        section = table.split(marker, 1)[1].split(r'\multicolumn{5}{l}', 1)[0]
        for method, stats in groups['new']['methods'].items():
            line = next(l for l in section.splitlines() if l.startswith(r'\quad ' + method + ' &'))
            line = re.sub(r'\\textbf\{([^{}]+)\}', r'\1', line)
            entries = line.split(' & ')
            assert np.isclose(float(entries[1].strip('$')), groups['new']['selected_c'][method])
            medians = re.findall(r'[\d.]+', entries[3])
            numbers = [entries[2], *medians, re.search(r'[\d.]+', entries[4])[0]]
            for got, key in zip(numbers, ['mean', 'median', 'q1', 'q3', 'p95']):
                assert got == f'{stats[key]:.1f}', (benchmark, method, key, got, stats[key])
                checked += 1
    return {'tuning_summary_recomputed': True, 'printed_tuned_statistics_checked': checked}


def verify_gg():
    cells = defaultdict(dict)
    for b, n, s, r in read('data/gg_final_regrets.json'):
        cells[b, n][s] = r
    lip = defaultdict(dict)
    for stage, m, b, n, s, r in read('results/exp03_06_20260930/prod_e1.json'):
        if m == 'LiP-UCB':
            lip[b, n][s] = r
    expected = read('data/gg_expected_statistics.json')
    rng = np.random.default_rng(0)
    for benchmark in ['triangle_1d', 'sine_1d']:
        for noise in ['gaussian', 'rademacher', 'uniform', 'bernoulli', 'bounded_zero_mean']:
            a, b = lip[benchmark, noise], cells[benchmark, noise]
            assert set(a) == set(b) == set(range(40))
            a, b = np.array([a[s] for s in range(40)]), np.array([b[s] for s in range(40)])
            indices = rng.integers(0, 40, size=(10000, 40))
            bootstrap = np.median(a[indices], axis=1) / np.median(b[indices], axis=1)
            stats = dict(lip_median=float(np.median(a)), gg_median=float(np.median(b)),
                         ratio=float(np.median(a) / np.median(b)),
                         ci=np.percentile(bootstrap, [2.5, 97.5]).tolist(), n=40)
            close(stats, expected[benchmark + '|' + noise])
    return {'conditions': 10, 'runs_per_condition': 40}


def verify_ablation_and_oracle():
    import report_revision_42 as ablation
    import report_revision_43 as oracle

    class ScalarStore:
        def __init__(self, root, experiment):
            self.experiment = experiment

        def records(self):
            name = 'data/run_records/revision_2026_09_26__' + self.experiment + '.jsonl'
            with (ROOT / name).open() as stream:
                for line in stream:
                    yield json.loads(line)

    ablation.Store = ScalarStore
    oracle.Store = ScalarStore
    actual = ablation.build_summary(ablation.Runs())
    close(actual, read('results/revision_2026_09_26/summary_4_2.json'))
    with tempfile.TemporaryDirectory() as temporary:
        oracle.SUMMARY = Path(temporary) / 'oracle.json'
        old_args = sys.argv
        sys.argv = [sys.argv[0]]
        try:
            oracle.main()
        finally:
            sys.argv = old_args
        close(json.loads(oracle.SUMMARY.read_text()), read('results/revision_2026_09_26/summary_4_3.json'))
    return {'ablation_summary_recomputed': True, 'oracle_summary_recomputed': True}


def verify_histories():
    from verify_zooming_runs import loss_for
    expected = {(m, b, s): r for _, m, b, n, s, r in read('results/exp03_06_20260930/prod_e1.json') if n == 'gaussian'}
    index = read('data/gaussian_history_index.json')
    assert len(index) == 2520
    max_error = 0.
    with np.load(ROOT / 'data/gaussian_query_histories.npz', allow_pickle=False) as arrays:
        assert set(arrays.files) == {row['array'] for row in index}
        for row in index:
            x = arrays[row['array']]
            assert x.shape[0] == 10000
            assert np.isfinite(x).all() and ((x >= 0) & (x <= 1)).all()
            value = float(np.cumsum(loss_for(row['benchmark'], x))[-1])
            error = abs(value - expected[row['method'], row['benchmark'], row['seed']])
            assert error < 1e-8
            max_error = max(max_error, error)
    return {'runs': len(index), 'max_endpoint_error': max_error}


def verify_integrity():
    manifest = ROOT / 'MANIFEST_SHA256.json'
    if not manifest.exists():
        return {'manifest': 'not yet generated'}
    entries = read('MANIFEST_SHA256.json')
    for name, sha in entries.items():
        assert hashlib.sha256((ROOT / name).read_bytes()).hexdigest() == sha, name
    return {'hashed_files': len(entries)}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--full-histories', action='store_true')
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    report = {'integrity': verify_integrity(), 'scalar_records': verify_records(),
              'main_tables': verify_main_tables(), 'gg': verify_gg(), 'tuned': verify_tuned(),
              'ablation_and_oracle': verify_ablation_and_oracle()}
    if args.full_histories:
        report['gaussian_histories'] = verify_histories()
    report['verification_passed'] = True
    if args.output:
        args.output.write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
