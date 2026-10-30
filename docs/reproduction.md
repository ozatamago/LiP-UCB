# Reproduction guide

This repository holds two manuscript versions and the experiments behind them.

| Directory | Content |
|---|---|
| `paper/manuscript_revision/TMLR_revision_v4/` | Current manuscript (theory only, no experiments): English TMLR version, arXiv version, Japanese version (bachelor's thesis format) |
| `paper/manuscript_revision/TMLR_revision_v3/` | Last manuscript version that contains the numerical experiments (English and Japanese) |
| `reproduction/v3/` | Regenerates every experiment figure and table of v3 from the committed aggregated inputs and checks them against the manuscript files |
| `src/lipucb/`, `scripts/` | Algorithms, benchmarks, experiment runners and aggregation scripts |
| `results/` | Only the aggregated inputs of the v3 figures and tables and the run provenance records are committed; the raw per-run data (about 30 GB) stays local |

## Building the manuscripts

Both versions need TeX Live (LuaLaTeX and latexmk). Each script writes the PDF to the version's `compiled_pdfs/`.

```bash
sh paper/manuscript_revision/TMLR_revision_v4/build_tmlr.sh       # English TMLR version
sh paper/manuscript_revision/TMLR_revision_v4/build_arxiv.sh      # arXiv version (pdfLaTeX)
sh paper/manuscript_revision/TMLR_revision_v4/build_japanese.sh   # Japanese version
sh paper/manuscript_revision/TMLR_revision_v3/build_tmlr.sh       # v3 English
sh paper/manuscript_revision/TMLR_revision_v3/build_japanese.sh   # v3 Japanese
```

The submission archives of v4 are in `TMLR_revision_v4/submission_packages/` (arXiv) and `TMLR_revision_v4/overleaf/` (TMLR, for upload to Overleaf). `TMLR_revision_v4/README.md` logs every revision step.

## Regenerating the experiment figures and tables

```bash
lipucb/bin/python reproduction/v3/reproduce.py   # about 1 min; writes reproduction/v3/out/
lipucb/bin/python reproduction/v3/compare.py     # compares with the files the v3 manuscript uses
```

`reproduction/v3/README.md` covers:
- the environment;
- the mapping from each paper item to its generator, inputs and original script;
- the commands, seeds and runtimes that produced the aggregated inputs from the raw runs;
- the known gaps.
