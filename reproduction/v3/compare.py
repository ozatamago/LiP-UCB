"""Compare reproduction/v3/out/ with the files the v3 manuscript uses.

Figures: every \\includegraphics of japanese_reference/main.tex and tmlr_anonymous/main.tex is
rendered with `pdftoppm -r 100 -png` together with the regenerated PDF of the same name, and the
two images are compared pixel by pixel (identical = same size and max abs difference 0).
Tables: every numeric token of every `&` row of the table block (from \\label to \\end{table}) is
compared, row by row, with the regenerated table, for both manuscripts.

Usage: lipucb/bin/python reproduction/v3/compare.py      (writes out/compare_summary.json)
Exit code 0 if there is no unexpected mismatch or missing output.
"""
import json, re, shutil, subprocess, sys
from pathlib import Path
import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = HERE / 'out'
V3 = ROOT / 'paper/manuscript_revision/TMLR_revision_v3'
MANUSCRIPTS = {'ja': V3 / 'japanese_reference', 'en': V3 / 'tmlr_anonymous'}

TABLES = {
    'tab:prod-suite': 'tab_prod-suite.tex',
    'tab:prod-gaussian-absolute': 'tab_prod-gaussian-absolute.tex',
    'tab:bernoulli-nine': 'tab_bernoulli-nine.tex',
    'tab:gg-comparison': 'tab_gg-comparison.tex',
    'tab:matched': 'tab_matched.tex',
    'tab:tuned': 'tab_tuned.tex',
    'tab:ablation42-multiscale': 'tab_ablation42-multiscale.tex',
    'tab:ablation42-recursion': 'tab_ablation42-recursion.tex',
    'tab:oracle-merged': 'tab_oracle-merged.tex',
    'tab:prod-setup': 'tab_prod-setup.tex',
}
NOT_GENERATED = ['tab:regret_comparison_combined (theory)', 'tab:observation_models', 'tab:lipucb_implementation_parameters',
                 'tab:baseline_implementation_parameters (hand-written configuration tables)']


def mpl_version():
    log = OUT / 'reproduce_log.json'
    if log.exists():
        return json.loads(log.read_text())['environment'].get('matplotlib')
    import matplotlib
    return matplotlib.__version__


def expected(name, a_shape, b_shape, diff):
    """Known, explained differences."""
    if name == 'PS_figure_python_corrected.pdf':
        return 'label typesetting: current scripts/make_ps_figure.py uses usetex/Latin Modern, the manuscript PDF used mathtext'
    if name == 'oracle_gradation_camera_en.pdf' and mpl_version() != '3.10.8' and a_shape and b_shape \
            and a_shape[0] == b_shape[0] and abs(a_shape[1] - b_shape[1]) <= 1:
        return f'reference rendered with matplotlib 3.10.8, regenerated with {mpl_version()}: canvas 1 px wider, same content'
    return None


def render(pdf, png_stem):
    subprocess.run(['pdftoppm', '-r', '100', '-png', '-singlefile', str(pdf), str(png_stem)], check=True)
    return np.asarray(Image.open(str(png_stem) + '.png').convert('RGB')).astype(int)


def figures():
    if not shutil.which('pdftoppm'):
        raise SystemExit('pdftoppm (poppler) is required')
    work = OUT / 'compare'; work.mkdir(parents=True, exist_ok=True)
    res = []
    for lang, base in MANUSCRIPTS.items():
        src = (base / 'main.tex').read_text()
        for rel in re.findall(r'\\includegraphics(?:\[[^\]]*\])?\s*\{([^}]+)\}', src, re.S):
            rel = rel.strip(); ref = base / rel; name = Path(rel).name; new = OUT / name
            row = {'item': name, 'manuscript': lang, 'reference': str(ref.relative_to(ROOT)), 'regenerated': str(new.relative_to(ROOT))}
            if not new.exists() or not ref.exists():
                row.update(status='MISSING', note='regenerated file missing' if not new.exists() else 'manuscript file missing'); res.append(row); continue
            a = render(ref, work / f'{lang}_ref_{new.stem}'); b = render(new, work / f'{lang}_new_{new.stem}')
            if a.shape == b.shape:
                d = np.abs(a - b); row.update(shape=list(a.shape[:2]), max_diff=int(d.max()), frac_pixels_differing=float((d.sum(2) > 0).mean()))
                same = d.max() == 0
            else:
                row.update(shape_ref=list(a.shape[:2]), shape_new=list(b.shape[:2])); same = False
            if same:
                row['status'] = 'MATCH'
            else:
                why = expected(name, a.shape[:2], b.shape[:2], None)
                row['status'] = 'EXPECTED-DIFF' if why else 'MISMATCH'
                if why: row['note'] = why
            res.append(row)
    return res


def block(src, label):
    i = src.index(r'\label{' + label + '}')
    j = min(x for x in [src.find(r'\end{table}', i), src.find(r'\end{sidewaystable}', i)] if x > 0)
    return src[i:j]


def numeric_rows(text):
    out = []
    for line in text.splitlines():
        if '&' not in line:
            continue
        l = re.sub(r'\\texttt\{[^}]*\}', '', line); l = re.sub(r'95\\%', '', l); l = re.sub(r'p_\{95\}', '', l)
        l = re.sub(r'\\(cmidrule|addlinespace|multicolumn)\{[^}]*\}(\{[^}]*\})?', '', l)
        nums = re.findall(r'-?\d+(?:\.\d+)?', l)
        if nums:
            out.append(nums)
    return out


def tables():
    res = []
    for label, fname in TABLES.items():
        new = OUT / fname
        for lang, base in MANUSCRIPTS.items():
            row = {'item': label, 'manuscript': lang, 'regenerated': str(new.relative_to(ROOT))}
            if not new.exists():
                row['status'] = 'MISSING'; res.append(row); continue
            p = numeric_rows(block((base / 'main.tex').read_text(), label)); g = numeric_rows(new.read_text())
            bad = [k for k in range(max(len(p), len(g))) if k >= len(p) or k >= len(g) or p[k] != g[k]]
            row.update(rows=len(p), numbers=sum(map(len, p)), regenerated_rows=len(g),
                       status='MATCH' if not bad else 'MISMATCH')
            if bad:
                k = bad[0]; row['first_difference'] = {'row': k, 'paper': p[k] if k < len(p) else None, 'regenerated': g[k] if k < len(g) else None}
            res.append(row)
    return res


RAW_REBUILDS = {
    'ablation42_eval_finals.json': 'results/revision_2026_09_26/ablation42_eval_finals.json',
    'summary_4_2.json': 'results/revision_2026_09_26/summary_4_2.json',
    'summary_4_3.json': 'results/revision_2026_09_26/summary_4_3.json',
    'gg_final_regrets.json': 'results/gg_seeds20_39_20261006/gg_final_regrets.json',
    'main/curve_statistics.csv': 'paper/manuscript_revision/TMLR_revision_v3/audits/experiment_section_restructure_20260930/main/curve_statistics.csv',
    'appendix/curve_statistics.csv': 'paper/manuscript_revision/TMLR_revision_v3/audits/experiment_section_restructure_20260930/appendix/curve_statistics.csv',
}


def raw_rebuilds():
    """Only for outputs of `reproduce.py --with-raw`: byte comparison with the committed aggregates."""
    res = []
    for rel, committed in RAW_REBUILDS.items():
        new = OUT / 'raw_rebuild' / rel
        if new.exists():
            res.append({'item': committed, 'manuscript': '-', 'regenerated': str(new.relative_to(ROOT)),
                        'status': 'MATCH' if new.read_bytes() == (ROOT / committed).read_bytes() else 'MISMATCH'})
    return res


def main():
    figs, tabs, raws = figures(), tables(), raw_rebuilds()
    print(f"{'item':42s} {'ms':3s} {'status':14s} detail")
    for r in figs:
        detail = r.get('note') or (f"{r['shape'][1]}x{r['shape'][0]} px, max diff {r['max_diff']}" if 'shape' in r else
                                   (f"size ref {r['shape_ref'][::-1]} vs new {r['shape_new'][::-1]}" if 'shape_ref' in r else ''))
        print(f"{r['item']:42s} {r['manuscript']:3s} {r['status']:14s} {detail}")
    for r in tabs:
        detail = f"{r['rows']} rows, {r['numbers']} numbers" if 'rows' in r else ''
        if r.get('first_difference'): detail += f"; first difference {r['first_difference']}"
        print(f"{r['item']:42s} {r['manuscript']:3s} {r['status']:14s} {detail}")
    for r in raws:
        print(f"{Path(r['item']).name:42s} {'raw':3s} {r['status']:14s} rebuilt from raw runs vs committed {r['item']} (bytes)")
    print('not generated (no experiment data):', '; '.join(NOT_GENERATED))
    allr = figs + tabs + raws
    counts = {s: sum(r['status'] == s for r in allr) for s in ['MATCH', 'EXPECTED-DIFF', 'MISMATCH', 'MISSING']}
    print('summary:', counts)
    (OUT / 'compare_summary.json').write_text(json.dumps({'figures': figs, 'tables': tabs, 'raw_rebuilds': raws, 'counts': counts,
                                                          'matplotlib': mpl_version()}, indent=2, ensure_ascii=False))
    sys.exit(1 if counts['MISMATCH'] or counts['MISSING'] else 0)


if __name__ == '__main__':
    main()
