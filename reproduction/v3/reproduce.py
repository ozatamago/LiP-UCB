"""Regenerate every v3 experiment figure and table into reproduction/v3/out/.

Usage (from any directory):
    lipucb/bin/python reproduction/v3/reproduce.py            # all generators (aggregated inputs only)
    lipucb/bin/python reproduction/v3/reproduce.py --with-raw # also the raw-data rebuilders
    lipucb/bin/python reproduction/v3/reproduce.py --only fig1_three_panel tab_matched

Each generator runs in its own subprocess with this interpreter; logs go to out/logs/.
Run compare.py afterwards to check the outputs against the manuscript files.
"""
import argparse, json, platform, subprocess, sys, time
from importlib.metadata import version, PackageNotFoundError
from pathlib import Path

HERE = Path(__file__).resolve().parent
GEN = HERE / 'generators'
OUT = HERE / 'out'

GENERATORS = [
    'fig1_three_panel', 'gaussian_main_three', 'gaussian_remaining_sigma_known', 'noiseless_ps_2d_appendix',
    'ablation42_figures_en', 'ablation42_figures_ja', 'oracle_gradation_ja', 'oracle_gradation_en',
    'ps_figure', 'mechanism_figures',
    'tab_prod_suite_gaussian_tuned', 'tab_bernoulli_nine', 'tab_gg_comparison', 'tab_matched',
    'tab_ablation42_multiscale', 'tab_ablation42_recursion', 'tab_oracle_merged', 'tab_prod_setup',
]
RAW = ['build_ablation42_eval_finals', 'build_curve_statistics_main', 'build_curve_statistics_appendix',
       'build_gg_final_regrets', 'build_summaries_4_2_4_3']


def versions():
    v = {'python': platform.python_version(), 'executable': sys.executable}
    for p in ['numpy', 'scipy', 'matplotlib', 'pandas', 'PyXAB', 'pillow']:
        try:
            v[p] = version(p)
        except PackageNotFoundError:
            v[p] = None
    return v


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--with-raw', action='store_true', help='also run the rebuilders that need raw run data')
    ap.add_argument('--only', nargs='*', help='run only these generators')
    args = ap.parse_args()
    names = args.only or (GENERATORS + (RAW if args.with_raw else []))
    (OUT / 'logs').mkdir(parents=True, exist_ok=True)
    log = {'environment': versions(), 'runs': []}
    failed = 0
    for name in names:
        t0 = time.time()
        p = subprocess.run([sys.executable, str(GEN / f'{name}.py')], cwd=str(HERE), capture_output=True, text=True)
        dt = time.time() - t0
        (OUT / 'logs' / f'{name}.log').write_text(p.stdout + ('\n--- stderr ---\n' + p.stderr if p.stderr else ''))
        ok = p.returncode == 0
        failed += not ok
        log['runs'].append({'generator': name, 'ok': ok, 'returncode': p.returncode, 'seconds': round(dt, 1)})
        print(f"{'ok  ' if ok else 'FAIL'} {name:34s} {dt:7.1f} s" + ('' if ok else '   (see out/logs/' + name + '.log)'), flush=True)
    previous = OUT / 'reproduce_log.json'
    if args.only and previous.exists():
        old = json.loads(previous.read_text())
        keep = [r for r in old.get('runs', []) if r['generator'] not in names]
        log['runs'] = keep + log['runs']
    previous.write_text(json.dumps(log, indent=2))
    print(f'{len(names) - failed}/{len(names)} generators succeeded; outputs in {OUT}')
    sys.exit(1 if failed else 0)


if __name__ == '__main__':
    main()
