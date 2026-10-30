"""Finish and independently audit a prepared anonymous experiment package."""
from __future__ import annotations

import argparse
import ast
import hashlib
import json
import re
import shutil
from importlib.metadata import version
from pathlib import Path

from prepare_supplement import ROOT, IDENTITY, code_snapshot, make_zip, manuscript_assets


README = """# LiP-UCB Anonymous Experiment Supplement

This package supports the experiment section, implementation appendix, and
experimental appendices of the supplied v3 manuscript. It contains the code,
experiment configurations, saved per-run scalar results, Gaussian query
histories, noiseless regret trajectories, and the ten figures used in that
manuscript. The manuscript source is under `paper/v3/`.

The main experimental claims compare fixed benchmark and observation-model
conditions; they do not establish uniform superiority or a causal explanation
of the performance differences. The ablation and finite-grid experiments have
the scope stated in the manuscript. Empirical results do not independently
prove the theoretical regret guarantees.

## Installation and verification

Use Python 3.13 (the environment tested for this package) in a fresh environment:

```bash
python3.13 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-review.txt
python -m pytest -q
python verify_supplement.py --full-histories
python reproduce_figures.py
```

The last command reconstructs all ten scientific figures and writes PDFs under
`reproduced_figures/`. Fonts, PDF creation dates, and rendering libraries can
affect binary PDF equality; the saved figures remain the reference artifacts.
The commands also write intermediate figure inputs in the package's own tree.
The original implementation README is `README_IMPLEMENTATION.md`.

`verify_supplement.py` checks the SHA-256 file manifest, all scalar record counts,
the 12,600 primary-comparison rows (315 cells, exactly seeds 0-39), all 126
printed Gaussian mean/standard-deviation values, the four primary-comparison
win/loss counts, the GG comparison with 40 paired seeds and its bootstrap
intervals, and the full ablation and finite-grid summaries regenerated from
individual records. `--full-histories` additionally recomputes all 2,520 Gaussian
terminal regrets from the supplied query points and known benchmark functions.

## Data and manuscript correspondence

| Manuscript content | Authoritative input in this package |
| --- | --- |
| Main comparison; `tab:prod-suite`, `tab:prod-gaussian-absolute`, `tab:bernoulli-nine` | `results/exp03_06_20260930/prod_e1.json` |
| Exploration-coefficient and independently tuned comparisons; `tab:matched`, `tab:tuned` | `results/exp03_06_20260930/three_tuning.json`, `three_eval.json`, `prod_e3.json`, `prod_e4.json`, and selection files |
| Repeated-averaging comparison; `tab:gg-comparison` | `data/gg_final_regrets.json` (40 seeds in each of ten conditions) |
| Component ablations; `tab:ablation42-multiscale`, `tab:ablation42-recursion` | `results/revision_2026_09_26/summary_4_2.json` and the matching scalar record JSONL |
| Finite-grid and tolerance-oracle comparison; `tab:oracle-merged` | `results/revision_2026_09_26/summary_4_3.json` and the matching scalar record JSONL |
| Noiseless panels | `results/noiseless_ps_2L_20260930/` and `results/noiseless_ps_2d_exact_20261006/` |
| Gaussian regret curves | `data/gaussian_query_histories.npz`, indexed by `data/gaussian_history_index.json` |
| Frozen figures | `paper/v3/figures/` |

The older revision and separate baseline-correction files are included as
context for saved runs reused by the active experiment suite. Their aggregates
must not replace the primary-comparison input named above. In saved data, `PCT`
is the internal legacy label for the corrected GPO(HCT) implementation; the
manuscript explains the distinction from POO(HCT).

## Full experiment reruns

These commands create full query and observation histories. They are much more
expensive than checking saved results, and overwrite or extend files within
their named result directories. Keep an archival copy before rerunning.

```bash
python scripts/run_exp03_06.py --workers 4
python scripts/run_revision_42.py --workers 4
python scripts/run_revision_43.py --workers 4
```

The submitted scalar records retain configurations, keys, resolved parameters,
seeds, final regrets, and stored diagnostics. The primary Gaussian data also
retain all query points, so every round's latent regret can be reconstructed.
Observed noisy rewards and every full non-Gaussian/ablation history are omitted
to meet the supplement size limit. Full raw histories remain in the author's
private archive. A query-only archive supports regret verification and does
not by itself replay an algorithm's noisy updates.

## Environment and anonymous export

`requirements-review.txt` records the tested software versions. It specifies the
verification environment, not a claim that every historical run used exactly
that inventory. Per-run settings and the results themselves are retained.

The package contains no Git history, remote configuration, virtual environment,
cache, notebook output, private audit report, or original source snapshot TAR.
User-specific paths were replaced only in exported source copies. Git commit
identifiers and identifying launch metadata were removed from exported JSON.
The runner does not inherit a Git identity from an enclosing checkout when
executed from this history-free package. Scientific values and seed labels were
not altered by anonymization. SHA-256 hashes identify the exported files.

Original software uses the included MIT license. The bundled IPAex Gothic font
retains its original license in `assets/fonts/LICENSE.txt`. Third-party LaTeX
style copyright notices and their maintainer contact are retained; they are not
the submission authors' identities.

This ZIP is prepared as supplementary material under the TMLR rules requiring
anonymous PDF or ZIP supplements of at most 100 MB. See the
[TMLR author guidelines](https://jmlr.org/tmlr/author-guide.html).
"""


def setup(dest):
    private = {}
    changes = code_snapshot(dest, private)
    manuscript_assets(dest)
    shutil.copyfile(dest / 'README.md', dest / 'README_IMPLEMENTATION.md')
    (dest / 'README.md').write_text(README)
    for name in ['reproduce_figures.py', 'verify_supplement.py']:
        shutil.copyfile(Path(__file__).with_name(name), dest / name)
    reproduction = dest / 'reproduction'
    reproduction.mkdir(exist_ok=True)
    sources = {
        'make_fig1_three_panel.py': 'japanese_audit_20261001/make_fig1_three_panel.py',
        'make_appendix_figs.py': 'japanese_audit_20261001/make_appendix_figs.py',
        'render_oracle_chi_en.py': 'english_translation_20260930/render_oracle_chi_en.py',
    }
    for name, relative in sources.items():
        text = (ROOT / 'paper/manuscript_revision/TMLR_revision_v3/audits' / relative).read_text()
        text = text.replace('Path(__file__).resolve().parents[5]', 'Path(__file__).resolve().parents[1]')
        text = text.replace("Path('/Users/yusuke/Desktop/Program/LiP-UCB')", 'Path(__file__).resolve().parents[1]')
        if name == 'make_appendix_figs.py':
            text = text.split('fig, ax = plt.subplots(figsize=(19, 5.4))')[0]
        (reproduction / name).write_text(text)
    for name in ['camera_plot_style.py', 'render_section_b.py']:
        text = (ROOT / 'paper/manuscript_revision/report_experiments/english_camera_2026_09_28/tools' / name).read_text()
        text = text.replace("Path('/Users/yusuke/Desktop/Program/LiP-UCB')", 'Path(__file__).resolve().parents[1]')
        text = text.replace("P=ROOT/'paper/manuscript_revision/report_experiments/english_camera_2026_09_28';OUT=P/'figures'", "P=ROOT/'reproduced_figures';OUT=P")
        (reproduction / name).write_text(text)
    packages = ['numpy', 'scipy', 'pandas', 'matplotlib', 'PyXAB', 'pyyaml', 'tqdm',
                'pytest', 'pillow', 'pypdf', 'fonttools', 'contourpy', 'cycler',
                'kiwisolver', 'packaging', 'python-dateutil', 'six']
    (dest / 'requirements-review.txt').write_text('\n'.join(p + '==' + version(p) for p in packages) + '\n')
    return changes


def audit(dest):
    from pypdf import PdfReader
    from pypdf.generic import DictionaryObject, ArrayObject, TextStringObject, ByteStringObject, StreamObject
    third_party = {'paper/v3/fancyhdr.sty', 'paper/v3/tmlr.sty', 'assets/fonts/LICENSE.txt'}
    identity_names = re.compile(r'yusuke|ozatamago|inq31294|ozaki|尾崎|勇介|/Users/|/home/', re.I)
    checked, pdfs, failures = 0, [], []
    for file in sorted(dest.rglob('*')):
        if not file.is_file():
            continue
        name = file.relative_to(dest).as_posix()
        if set(file.relative_to(dest).parts) & {'.git', '__pycache__', '.pytest_cache', '.DS_Store', '.venv'}:
            failures.append({'file': name, 'reason': 'excluded path'})
            continue
        if file.suffix in {'.py', '.md', '.txt', '.json', '.jsonl', '.yaml', '.toml', '.tex', '.bib', '.sty'}:
            text = file.read_text(errors='strict')
            pattern = identity_names if name in third_party else IDENTITY
            if pattern.search(text):
                failures.append({'file': name, 'reason': 'identifying text'})
            if file.suffix == '.py':
                ast.parse(text, filename=name)
            checked += 1
        if file.suffix == '.pdf':
            reader = PdfReader(file)
            seen, hits = set(), []

            def walk(obj, location):
                if id(obj) in seen:
                    return
                seen.add(id(obj))
                if isinstance(obj, (TextStringObject, ByteStringObject)):
                    if IDENTITY.search(str(obj)):
                        hits.append(location)
                elif isinstance(obj, DictionaryObject):
                    for key, value in obj.items():
                        walk(value, location + '/' + str(key))
                    if isinstance(obj, StreamObject) and obj.get('/Type') == '/Metadata':
                        if IDENTITY.search(obj.get_data().decode('utf-8', errors='replace')):
                            hits.append(location + '/metadata_stream')
                elif isinstance(obj, ArrayObject):
                    for i, value in enumerate(obj):
                        walk(value, location + '/' + str(i))

            numbers = set(reader.xref_objStm)
            for group in reader.xref.values():
                numbers.update(group)
            for number in numbers - {0}:
                walk(reader.get_object(number), str(number))
            for page in reader.pages:
                if IDENTITY.search(page.extract_text() or ''):
                    hits.append('page_text')
            if hits:
                failures.append({'file': name, 'reason': 'PDF identity', 'locations': hits})
            pdfs.append({'file': name, 'pages': len(reader.pages), 'objects': len(numbers), 'identifying_hits': len(hits)})
    report = {'text_files_checked': checked, 'pdfs': pdfs, 'failures': failures,
              'known_author_identity_hits': len(failures),
              'third_party_license_contacts_retained': sorted(third_party),
              'git_history_included': False, 'anonymity_checks_passed': not failures}
    return report


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--setup', action='store_true')
    parser.add_argument('--release', action='store_true')
    args = parser.parse_args()
    output = args.output.resolve()
    dest = output / 'lipucb_supplement'
    if args.setup:
        changes = setup(dest)
        doc = json.loads((dest / 'ANONYMIZATION.json').read_text())
        doc['portable_source_copies'] = changes
        doc['parent_git_provenance_disabled'] = True
        (dest / 'ANONYMIZATION.json').write_text(json.dumps(doc, indent=2) + '\n')
    if args.release:
        # Drop only generated caches in the derivative, never in the source repo.
        for name in ['__pycache__', '.pytest_cache']:
            for path in list(dest.rglob(name)):
                if path.is_dir():
                    shutil.rmtree(path)
        report = audit(dest)
        (output / 'anonymity_audit.json').write_text(json.dumps(report, indent=2) + '\n')
        if report['failures']:
            raise RuntimeError(report['failures'])
        verification = json.loads((output / 'verification.json').read_text())
        assert verification['verification_passed']
        test_log = (output / 'package_tests.log').read_text()
        assert re.search(r'255 passed', test_log) and 'failed' not in test_log
        verification['tests'] = {'passed': 255}
        (dest / 'VALIDATION.json').write_text(json.dumps(verification, indent=2) + '\n')
        (dest / 'ANONYMITY_AUDIT.json').write_text(json.dumps(report, indent=2) + '\n')
        manifest = {file.relative_to(dest).as_posix(): hashlib.sha256(file.read_bytes()).hexdigest()
                    for file in sorted(dest.rglob('*')) if file.is_file() and file.name != 'MANIFEST_SHA256.json'}
        (dest / 'MANIFEST_SHA256.json').write_text(json.dumps(manifest, indent=2) + '\n')
        archive = output / 'LiP-UCB_v3_anonymous_supplement.zip'
        make_zip(dest, archive)
        release = {'zip_bytes': archive.stat().st_size, 'zip_sha256': hashlib.sha256(archive.read_bytes()).hexdigest(),
                   'under_100_MB': archive.stat().st_size < 100_000_000, 'file_count': len(manifest) + 1}
        (output / 'release.json').write_text(json.dumps(release, indent=2) + '\n')
        print(json.dumps(release, indent=2))


if __name__ == '__main__':
    main()
