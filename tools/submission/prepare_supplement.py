"""Build a history-free anonymous experiment supplement without editing sources."""
from __future__ import annotations

import argparse
import ast
import csv
import hashlib
import io
import json
import re
import shutil
import subprocess
import sys
import zipfile
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
IDENTITY = re.compile(
    r"yusuke|ozatamago|inq31294|ozaki|尾崎|勇介|/Users/|/home/|"
    r"[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}", re.I)
PRIVATE_KEYS = {"git_commit", "git_describe", "git_dirty_paths", "argv",
                "executable", "hostname", "username", "user", "cwd"}
ACTIVE = "results/exp03_06_20260930"
REVISION = "results/revision_2026_09_26"
DATA_ROOTS = [ACTIVE, REVISION, "results/revision_4_1_sigma_corrected",
              "results/revision_4_1_sigma_corrected/s1",
              "results/gpo_hct_reimplementation_20260930",
              "results/zooming_reimplementation_20260928",
              "results/noiseless_ps_2L_20260930",
              "results/noiseless_ps_2d_exact_20261006"]


def digest(data):
    return hashlib.sha256(data).hexdigest()


def clean_json(value):
    if isinstance(value, dict):
        return {k: clean_json(v) for k, v in value.items() if k not in PRIVATE_KEYS}
    if isinstance(value, list):
        return [clean_json(v) for v in value]
    if isinstance(value, str):
        value = value.replace(str(ROOT), ".")
        if IDENTITY.search(value):
            return "[redacted identifying metadata]"
    return value


def clean_source(text):
    text = re.sub(
        r'sys\.path\.insert\(0, ["\x27]/Users/[^"\x27]+/src["\x27]\)',
        'from pathlib import Path\nsys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))',
        text)
    text = re.sub(
        r'Path\("/private/tmp/claude-\d+/-Users-[^"]+/"\s*"[^"/]+/scratchpad([^"\n]*)"\)',
        lambda m: '(Path(__file__).resolve().parents[1] / "results/legacy_scratch"'
        + ((' / "' + m[1].lstrip('/') + '"') if m[1] else '') + ')', text)
    return text


def write_json(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(clean_json(obj), ensure_ascii=False, sort_keys=True, indent=2) + "\n")


def code_snapshot(dest, private):
    tracked = subprocess.check_output(['git', 'ls-files', '-z'], cwd=ROOT).decode().split('\0')
    changed = []
    for name in tracked:
        if not name or not (name.split('/')[0] in {'src', 'scripts', 'tests', 'configs'}
                            or name in {'README.md', 'LICENSE', 'requirements.txt', 'pyproject.toml'}):
            continue
        source = ROOT / name
        text = source.read_text()
        sanitized = clean_source(text)
        if name == 'src/lipucb/experiment/runner.py':
            sanitized = sanitized.replace(
                '    try:\n        prov["git_commit"] = git("rev-parse", "HEAD")',
                '    if not (repo / ".git").exists():\n        return prov\n'
                '    try:\n        prov["git_commit"] = git("rev-parse", "HEAD")')
        if name == 'scripts/_jafont.py':
            sanitized = sanitized.replace('CANDIDATES = (',
                'CANDIDATES = (\n    str(Path(__file__).resolve().parents[1] / "assets/fonts/ipaexg.ttf"),')
        if IDENTITY.search(sanitized):
            raise RuntimeError(f'Unresolved source identity: {name}')
        if name.endswith('.py'):
            ast.parse(sanitized, filename=name)
        target = dest / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(sanitized)
        if sanitized != text:
            changed.append(name)
    private['portable_source_copies'] = changed
    font = dest / 'assets/fonts'
    font.mkdir(parents=True, exist_ok=True)
    shutil.copyfile('/usr/local/texlive/2024/texmf-dist/fonts/truetype/public/ipaex/ipaexg.ttf', font / 'ipaexg.ttf')
    shutil.copyfile('/usr/local/texlive/2024/texmf-dist/doc/fonts/ipaex/IPA_Font_License_Agreement_v1.0.txt', font / 'LICENSE.txt')
    return changed


def aggregate_data(dest):
    counts = {}
    for name in DATA_ROOTS:
        base = ROOT / name
        for source in sorted(base.glob('*.json')):
            if any(x in source.name for x in ['partial', 'pre_keyed', 'provenance', 'backup',
                                               'history_validation', 'final_artifacts']):
                continue
            write_json(dest / source.relative_to(ROOT), json.loads(source.read_text()))
        if name.endswith('/s1'):
            continue
        runs = base / 'runs'
        if not runs.exists():
            continue
        for stage in sorted(runs.iterdir()):
            if not stage.is_dir():
                continue
            records = sorted(stage.glob('*.json'))
            if not records:
                continue
            target = dest / 'data/run_records' / (name.replace('results/', '').replace('/', '__') + '__' + stage.name + '.jsonl')
            target.parent.mkdir(parents=True, exist_ok=True)
            with target.open('w') as stream:
                for source in records:
                    record = json.loads(source.read_text())
                    record.pop('written_utc', None)
                    record['record_id'] = source.stem
                    stream.write(json.dumps(clean_json(record), separators=(',', ':'), sort_keys=True) + '\n')
            counts[str(target.relative_to(dest))] = len(records)
    write_json(dest / 'data/run_record_counts.json', counts)
    return counts


def gg_results(dest):
    rows = {}
    pattern = re.compile(r'gg_ps_plugin_(triangle_1d|sine_1d)_(bernoulli|bounded_zero_mean|gaussian|rademacher|uniform)(?:_psremark4)?_T10000_seed(\d+)\.csv$')
    # The later seed block is authoritative for seeds 20-39.
    for root in ['results/raw/paper/e5_gg', 'results/gg_seeds20_39_20261006/raw']:
        for file in sorted((ROOT / root).glob('*.csv')):
            match = pattern.match(file.name)
            if not match:
                continue
            with file.open() as stream:
                final = None
                for row in csv.DictReader(stream):
                    final = row
            key = (match[1], match[2], int(match[3]))
            rows[key] = float(final['cumulative_regret'])
    counts = Counter((b, n) for b, n, s in rows)
    if len(counts) != 10 or any(n != 40 for n in counts.values()):
        raise RuntimeError('GG comparison lacks the 40-seed block')
    write_json(dest / 'data/gg_final_regrets.json',
               [[b, n, s, r] for (b, n, s), r in sorted(rows.items())])
    write_json(dest / 'data/gg_expected_statistics.json',
               json.loads((ROOT / 'results/gg_seeds20_39_20261006/gg_numbers_40.json').read_text()))


def gaussian_histories(dest):
    import numpy as np
    sys.path.insert(0, str(ROOT / 'scripts'))
    import probe_calibration_production as prod
    from run_exp03_06 import REPLACEMENTS
    from _persist import run_id
    from verify_zooming_runs import loss_for
    values = {(m, b, n, s): r for _, m, b, n, s, r in json.loads((ROOT / ACTIVE / 'prod_e1.json').read_text())}
    target = dest / 'data/gaussian_query_histories.npz'
    target.parent.mkdir(parents=True, exist_ok=True)
    index = []
    max_error = 0.
    with zipfile.ZipFile(target, 'w', compression=zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        for benchmark in prod.SUITE:
            for label, algorithm, extra in prod.CALIBRATED:
                algorithm = REPLACEMENTS.get(algorithm, algorithm)
                for seed in range(40):
                    key = prod.run_key(('e1', label, algorithm, extra, benchmark, 'gaussian', seed))
                    rid = run_id(key)
                    source = ROOT / ACTIVE / 'runs/e1' / (rid + '.json')
                    if not source.exists():
                        source = ROOT / 'results/revision_4_1_sigma_corrected/runs/e1' / (rid + '.json')
                    record = json.loads(source.read_text())
                    assert record['key'] == key
                    with np.load(source.with_suffix('.npz'), allow_pickle=False) as data:
                        x = data['x']
                    loss = loss_for(benchmark, x)
                    regret = np.cumsum(loss)
                    error = abs(float(regret[-1]) - values[label, benchmark, 'gaussian', seed])
                    if error > 1e-8:
                        raise RuntimeError(f'History endpoint mismatch: {benchmark}, {label}, {seed}')
                    max_error = max(max_error, error)
                    payload = io.BytesIO()
                    np.save(payload, x, allow_pickle=False)
                    array_name = f'h{len(index):04d}'
                    archive.writestr(array_name + '.npy', payload.getvalue())
                    index.append({'array': array_name, 'benchmark': benchmark, 'method': label,
                                  'seed': seed, 'rounds': len(x), 'endpoint_error': error})
            print('Gaussian histories verified:', benchmark, flush=True)
    write_json(dest / 'data/gaussian_history_index.json', index)
    return {'runs': len(index), 'max_endpoint_error': max_error,
            'query_history_bytes': target.stat().st_size,
            'observed_rewards_included': False}


def manuscript_assets(dest):
    base = ROOT / 'paper/manuscript_revision/TMLR_revision_v3/tmlr_anonymous'
    source = (base / 'main.tex').read_text()
    files = ['main.tex', 'bib.bib', 'tmlr.sty', 'fancyhdr.sty']
    files += re.findall(r'\\includegraphics(?:\[[^\]]*\])?\s*\{([^}]+)\}', source, re.S)
    for name in files:
        original = base / name
        if not original.exists():
            continue
        target = dest / 'paper/v3' / name
        target.parent.mkdir(parents=True, exist_ok=True)
        if original.suffix != '.pdf' and name not in {'tmlr.sty', 'fancyhdr.sty'}:
            text = original.read_text()
            if IDENTITY.search(text):
                raise RuntimeError(f'Manuscript source has identifying text: {name}')
        shutil.copyfile(original, target)
    for name in ['results/noiseless_ps_2L_20260930/trajectories.npz',
                 'results/noiseless_ps_2d_exact_20261006/trajectories.npz']:
        target = dest / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / name, target)
    return files


def make_zip(dest, output):
    with zipfile.ZipFile(output, 'w', compression=zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        for file in sorted(dest.rglob('*')):
            if not file.is_file():
                continue
            name = file.relative_to(dest).as_posix()
            if any(part in {'.git', '__pycache__', '.DS_Store', '.venv'} for part in file.relative_to(dest).parts):
                raise RuntimeError(f'Excluded path entered release: {name}')
            info = zipfile.ZipInfo('lipucb_supplement/' + name, date_time=(2026, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o100644 << 16
            archive.writestr(info, file.read_bytes())
    if output.stat().st_size > 100_000_000:
        raise RuntimeError('Supplement exceeds the 100 MB submission limit')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--resume', action='store_true')
    args = parser.parse_args()
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=True)
    dest = output / 'lipucb_supplement'
    if dest.exists() and not args.resume:
        raise RuntimeError('Refusing to overwrite an existing package directory')
    dest.mkdir(exist_ok=True)
    private = {'source_commit': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT).decode().strip()}
    print('Exporting portable code copies', flush=True)
    changes = code_snapshot(dest, private)
    print('Exporting scalar records', flush=True)
    if args.resume and (dest / 'data/run_record_counts.json').exists():
        counts = json.loads((dest / 'data/run_record_counts.json').read_text())
    else:
        counts = aggregate_data(dest)
    if not args.resume or not (dest / 'data/gg_final_regrets.json').exists():
        gg_results(dest)
    if args.resume and (dest / 'data/gaussian_history_index.json').exists():
        index = json.loads((dest / 'data/gaussian_history_index.json').read_text())
        curves = {'runs': len(index), 'max_endpoint_error': max(r['endpoint_error'] for r in index),
                  'query_history_bytes': (dest / 'data/gaussian_query_histories.npz').stat().st_size,
                  'observed_rewards_included': False}
    else:
        curves = gaussian_histories(dest)
    manuscript_assets(dest)
    shutil.copyfile(Path(__file__).with_name('verify_supplement.py'), dest / 'verify_supplement.py')
    private['data_record_counts'] = counts
    private['gaussian_histories'] = curves
    (output / 'PRIVATE_build_record.json').write_text(json.dumps(private, indent=2) + '\n')
    write_json(dest / 'ANONYMIZATION.json', {'git_history_included': False,
                'absolute_paths_replaced_in_source_copies': changes,
                'git_identifiers_removed_from_exported_json': True,
                'raw_observations_included': False,
                'original_files_modified': False})
    print('Prepared package directory:', dest, flush=True)
    print('Scalar records:', sum(counts.values()), 'Gaussian histories:', curves, flush=True)


if __name__ == '__main__':
    main()
