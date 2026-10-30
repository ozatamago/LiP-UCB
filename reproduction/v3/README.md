# Reproducing the experiment figures and tables of the v3 manuscript

This directory regenerates every experiment figure and table of the v3 manuscript:
- Japanese: `paper/manuscript_revision/TMLR_revision_v3/japanese_reference/main.tex`
- English: `paper/manuscript_revision/TMLR_revision_v3/tmlr_anonymous/main.tex`

It uses only the aggregated inputs committed to the repository, and `compare.py` checks the results against the files the manuscripts use. The raw per-run data (about 30 GB under `results/`) is not committed. The section [Regenerating the aggregated inputs from raw runs](#regenerating-the-aggregated-inputs-from-raw-runs) explains how the aggregated inputs were produced from that data.

Each generator in `generators/` is a copy of the historical script that produced the manuscript file. That script is named in the generator's header and is kept unchanged in the repository. Only the input/output lines differ, and each header lists those changes:
- the repository root is derived from `Path(__file__)`;
- inputs are the committed aggregates;
- outputs go to `reproduction/v3/out/` only.

The plotting and table code is the original's.

## Environment

| Requirement | Used for | Tested version |
|---|---|---|
| Python virtual environment `lipucb/` at the repository root (not committed) | everything | Python 3.13.12 |
| numpy, scipy, pandas | everything | 2.4.6, 1.17.1, 3.0.3 |
| matplotlib | all figures | 3.10.9 (3.10.8 for the English oracle figure, see below) |
| PyXAB | imported through `src/lipucb` by `run_revision_42.py` and `run_exp03_06.py` (ablation figures, recursion table, raw rebuilders) | 0.3.0 |
| pillow, pdftoppm (poppler) | `compare.py` | 12.2.0, poppler 26.08 |
| IPAex Gothic `ipaexg.ttf` from TeX Live 2024/2023, or `/Library/Fonts/ipaexg.ttf` | `scripts/_jafont.py`, imported by both ablation figures and the Japanese oracle figure | TeX Live 2024 |
| macOS Arial `/System/Library/Fonts/Supplemental/Arial.ttf` | Japanese ablation figures | macOS 14 |
| LaTeX with `lmodern` (`text.usetex=True`) | PS schematic `fig:ps_1d` | TeX Live 2024 |

To create the environment:

```bash
python3.13 -m venv lipucb
lipucb/bin/pip install numpy==2.4.6 scipy==1.17.1 pandas==3.0.3 matplotlib==3.10.9 PyXAB==0.3.0 \
    pyyaml==6.0.3 tqdm==4.67.3 pillow==12.2.0 pypdf==6.14.2
```

These are the versions recorded for the 2026-10-14 supplement.

## One-command regeneration

```bash
lipucb/bin/python reproduction/v3/reproduce.py   # 18 generators, about 1 min; writes reproduction/v3/out/
lipucb/bin/python reproduction/v3/compare.py     # prints match/mismatch per item; writes out/compare_summary.json
```

`compare.py` checks figures and tables differently:
- **Figures:** it renders each manuscript figure (every `\includegraphics` of both `main.tex`) and the regenerated PDF with `pdftoppm -r 100`, then compares pixels.
- **Tables:** it compares every number of every row of each table block in both `main.tex` files with the regenerated table.

Its exit code is 0 when nothing unexpected differs.

Other options:
- `reproduce.py --only <name> ...` runs selected generators.
- `reproduce.py --with-raw` also runs the raw-data rebuilders (see below).

**Result on 2026-10-30** with the environment above: 37 MATCH, 3 EXPECTED-DIFF, 0 MISMATCH. The expected differences are:
- **`PS_figure_python_corrected.pdf`** (JA and EN): label typesetting only.
  - `scripts/make_ps_figure.py` was edited on 2026-08-14 to use usetex/Latin Modern. The manuscript PDF (2026-08-06) was made with matplotlib mathtext.
  - Geometry and printed values are identical.
- **`oracle_gradation_camera_en.pdf`**: the reference was rendered with matplotlib 3.10.8. Under 3.10.9 the canvas is 1 px wider with the same content.
  - Under 3.10.8 it is pixel-identical. Check with `python3 reproduction/v3/reproduce.py --only oracle_gradation_en`, using an interpreter with matplotlib 3.10.8; PyXAB is not needed for this generator.

With `--with-raw` (raw data present), the six rebuilt aggregates are byte-identical to the committed ones (6 more MATCH).

Hand-written tables have no generator and are not checked:
- `tab:regret_comparison_combined` (theory);
- `tab:observation_models`, `tab:lipucb_implementation_parameters`, `tab:baseline_implementation_parameters` (configuration).

## Paper item → generator → inputs → original script

Path prefixes used in this table:
- `V3` = `paper/manuscript_revision/TMLR_revision_v3`
- `RE` = `paper/manuscript_revision/report_experiments`
- `CS` = `V3/audits/experiment_section_restructure_20260930`

Figures are the same file in JA and EN unless two names are given.

| Paper item | Manuscript file | Generator (`generators/`) | Committed inputs | Original script (unchanged) |
|---|---|---|---|---|
| `fig:gaussian-comparison` | `figures/experiments_v16/fig1_three_panel.pdf` | `fig1_three_panel.py` | `results/noiseless_ps_2L_20260930/{summary.json,trajectories.npz}`, `results/noiseless_ps_2d_exact_20261006/{summary.json,trajectories.npz}`, `CS/main/curve_statistics.csv` | `V3/audits/japanese_audit_20261001/make_fig1_three_panel.py` |
| `fig:ps_1d` | `figures/PS_figure_python_corrected.pdf` | `ps_figure.py` | none (analytic) | `scripts/make_ps_figure.py` |
| `fig:gg_plugin_fixation_four_frames`, `fig:lip_ucb_mechanism_four_frames` | `figures/{gg_faithful,lip_ucb}_mechanism_aligned_grid.pdf` | `mechanism_figures.py` | none (simulation, seed 0) | `scripts/make_aligned_mechanism_figures.py` |
| `fig:gaussian-main-four` | `figures/experiments_v16/gaussian_main_three.pdf` | `gaussian_main_three.py` | `CS/main/curve_statistics.csv` | `V3/audits/japanese_audit_20261001/make_appendix_figs.py` (first half) |
| `fig:gaussian-remaining` | `figures/experiments_v16/gaussian_remaining_sigma_known.pdf` | `gaussian_remaining_sigma_known.py` | `CS/appendix/curve_statistics.csv` | `CS/render_appendix_sigma_known.py` (same `scripts/plot_corrected_results.py::make_figure`, fed from the CSV) |
| `fig:noiseless-ps-2d` | `figures/experiments_v16/noiseless_ps_2d_appendix.pdf` | `noiseless_ps_2d_appendix.py` | `results/noiseless_ps_2d_exact_20261006/{summary.json,trajectories.npz,hard2d_sweep.json}` | `scripts/make_noiseless_ps_2d_figure.py` |
| `fig:ablation42-propagation`, `fig:ablation42-multiscale` | JA `ablation42_{propagation,multiscale}_ja.pdf`; EN `..._en.pdf` | `ablation42_figures_ja.py`, `ablation42_figures_en.py` | `results/revision_2026_09_26/summary_4_2.json` | `RE/japanese_edited_2026_09_28/tools/render_section_b.py`, `RE/english_camera_2026_09_28/tools/render_section_b.py` (+ `camera_plot_style.py`) |
| `fig:oracle` | JA `oracle_gradation_camera_ja.pdf`; EN `tmlr_anonymous/figures/experiments_v16/oracle_gradation_camera_en.pdf` | `oracle_gradation_ja.py`, `oracle_gradation_en.py` | `results/revision_2026_09_26/summary_4_3.json`, the 960 oracle-arm JSONs in `results/revision_2026_09_26/runs/oracle_4_3/` | `V3/audits/notation_local_symbols_20260930/render_oracle_chi.py`, `V3/audits/english_translation_20260930/render_oracle_chi_en.py` |
| `tab:prod-suite`, `tab:prod-gaussian-absolute`, `tab:tuned` | inline | `tab_prod_suite_gaussian_tuned.py` | `results/exp03_06_20260930/{prod_e1.json,three_eval.json,s1_selection.json,prod_e4.json,prod_e4_selection.json}`, template `V3/audits/integration_20260930/main.before.tex` | `scripts/update_exp03_06_v3.py` |
| `tab:bernoulli-nine` | inline | `tab_bernoulli_nine.py` | `prod_e1.json` | `CS/make_tables.py` |
| `tab:gg-comparison` | inline | `tab_gg_comparison.py` | `results/gg_seeds20_39_20261006/gg_final_regrets.json`, `prod_e1.json` | `results/gg_seeds20_39_20261006/make_gg_table_40seeds.py` |
| `tab:matched` | inline | `tab_matched.py` | `three_eval.json`, `s1_selection.json` | `V3/audits/notation_local_symbols_20260930/make_matched_table.py` |
| `tab:ablation42-multiscale` | inline | `tab_ablation42_multiscale.py` | `summary_4_2.json`, `results/revision_2026_09_26/ablation42_eval_finals.json` | `V3/audits/notation_local_symbols_20260930/make_multiscale_table.py` |
| `tab:ablation42-recursion` | inline | `tab_ablation42_recursion.py` | `summary_4_2.json`, `ablation42_eval_finals.json` | `RE/japanese_edited_2026_09_28/tools/table6_absolute.py` (upper), `scripts/make_ablation42_tables.py::table_recursion` (lower) |
| `tab:oracle-merged` | inline | `tab_oracle_merged.py` | `summary_4_3.json` | `RE/japanese_edited_2026_09_28/tools/merge_oracle_table.py` |
| `tab:prod-setup` | inline | `tab_prod_setup.py` | `results/revision_4_1_sigma_corrected/d_near.json` | `scripts/make_production_tables.py::table_setup_suite` |

### Committed aggregated inputs

The total is about 55.3 MB:
- 20 files of about 52.5 MB, listed below;
- 960 oracle-arm run JSONs, 2.79 MB (`results/revision_2026_09_26/runs/oracle_4_3/`, those with `key.arm == "oracle"` and `seed >= 1000`).

```
results/noiseless_ps_2L_20260930/summary.json                         11,927
results/noiseless_ps_2L_20260930/trajectories.npz                 10,247,768
results/noiseless_ps_2d_exact_20261006/summary.json                   32,921
results/noiseless_ps_2d_exact_20261006/trajectories.npz              632,786
results/noiseless_ps_2d_exact_20261006/hard2d_sweep.json              10,429
V3/audits/experiment_section_restructure_20260930/main/curve_statistics.csv      22,534,480
V3/audits/experiment_section_restructure_20260930/appendix/curve_statistics.csv  16,683,136
results/revision_2026_09_26/summary_4_2.json                         186,453
results/revision_2026_09_26/summary_4_3.json                          31,253
results/revision_2026_09_26/ablation42_eval_finals.json              350,101
results/exp03_06_20260930/prod_e1.json                             1,100,819
results/exp03_06_20260930/three_eval.json                            520,609
results/exp03_06_20260930/s1_selection.json                              166
results/exp03_06_20260930/prod_e4.json                               123,420
results/exp03_06_20260930/prod_e4_selection.json                         310
results/gg_seeds20_39_20261006/gg_final_regrets.json                  29,751
results/gg_seeds20_39_20261006/gg_numbers_40.json                      2,025   (reference values; not read by the pipeline)
paper/manuscript_revision/report_experiments/japanese_edited_2026_09_28/table6_absolute_statistics.json  3,535   (reference values; not read)
results/revision_4_1_sigma_corrected/d_near.json                       1,009
```

## Regenerating the aggregated inputs from raw runs

### Raw-data rebuilders

Run them with `reproduce.py --with-raw` or `--only <name>`. Each writes to `out/raw_rebuild/` and never overwrites the committed file. On 2026-10-30 every one was byte-identical to the committed aggregate.

| Rebuilder | Rebuilds | Reads (raw) | Time |
|---|---|---|---|
| `build_curve_statistics_main.py` | `CS/main/curve_statistics.csv` | 1,440 Gaussian e1 runs (json+npz, 125 MB) in `results/exp03_06_20260930/runs/e1` and `results/revision_4_1_sigma_corrected/runs/e1` | 7 s |
| `build_curve_statistics_appendix.py` | `CS/appendix/curve_statistics.csv` | 1,080 Gaussian e1 runs (95 MB), same folders | 6 s |
| `build_summaries_4_2_4_3.py` | `summary_4_2.json`, `summary_4_3.json` | `results/revision_2026_09_26/runs/{ablation_4_2,oracle_4_3}/*.json`; calls `scripts/report_revision_42.py` and `report_revision_43.py` `main()` unchanged, with the output path redirected | 25 s |
| `build_ablation42_eval_finals.py` | `ablation42_eval_finals.json` | 30,700 records in `runs/ablation_4_2` | 7 s |
| `build_gg_final_regrets.py` | `gg_final_regrets.json` | 400 GG CSVs in `results/raw/paper/e5_gg` and `results/gg_seeds20_39_20261006/raw`; logic of `tools/submission/prepare_supplement.py::gg_results` | 12 s |

### Run commands

The run records themselves come from the runners below. No v3 experiment uses a YAML file under `configs/`: suites, seeds and settings are defined in the Python drivers. Each launch stored its command line, git commit, dirty paths, source sha256 values and a source tarball in the `provenance/` folder named in the table. Every resolved run key and configuration is also stored in the run record.

**Warning:** the runners and `report_revision_4*.py` write into their `results/` folders, so they overwrite the committed aggregates. Run them on a copy.

| Block (manuscript use) | Command (from the repository root) | Seeds / size | Recorded runtime | Provenance |
|---|---|---|---|---|
| Main comparison e1, 1-D tuned/matched s1, 2-D tuned e3/e4 (`prod_e1.json`, `three_tuning.json`, `three_eval.json`, `s1_selection.json`, `prod_e3.json`, `prod_e4*.json`; curve CSVs) | `lipucb/bin/python scripts/run_exp03_06.py --workers 8` | e1: 7 problems × 5 noise models × 9 methods × seeds 0–39 (12,600); s1 tuning seeds 0–15 (1,248); matched eval seeds 1000–1039 and tuned eval seeds 1000–1399 (6,240); e3 40 tuning seeds (1,560); e4 eval seeds 10000–10399 (1,200); T = 10^4, δ = 0.05 | started 2026-09-30 01:46 UTC, restarted 02:57 UTC, `prod_e1.json` written 03:04 UTC (about 80 min, inferred from timestamps); logs `results/exp03_06_run.log`, `results/exp03_06_run_resume.log` | `results/exp03_06_20260930/provenance/20260930T104631_exp03_06.{json,tar.gz}`, `20260930T115700_exp03_06.*`; git `acd246165-dirty` |
| ↳ records reused by `run_exp03_06.py` (identical run keys; 9,775 of 12,600 e1 rows) | `scripts/probe_calibration_production.py --stage e1 [--noise ...] --workers 6\|8`, `--stage e3 --seeds 40`, `--stage e4 --seeds 400 --tuning-seeds 40`; `scripts/probe_three_comparisons.py --stage tuning\|eval\|quantile` | as above | 2026-09-26/27; logs in `results/revision_4_1_sigma_corrected/{run.log,run_e1_remaining.log,logs_2026_09_27/}` | `results/revision_4_1_sigma_corrected/provenance/*.json`; git `7a5af19-dirty` |
| ↳ corrected GPO(HCT) and Zooming slots | `scripts/rerun_gpo_hct.py --workers 6`; `scripts/rerun_zooming_cover.py --workers 6` | GPO(HCT): 1,400 e1 rows replaced | 2026-09-30 / 2026-09-28 | `results/gpo_hct_reimplementation_20260930/provenance/`, `results/zooming_reimplementation_20260928/provenance/` |
| Component ablations (`summary_4_2.json`, `ablation42_eval_finals.json`) | `lipucb/bin/python scripts/run_revision_42.py --workers 10` (an earlier launch used `--workers 6`), then `lipucb/bin/python scripts/report_revision_42.py` (the summary command is inferred; its output is verified by `build_summaries_4_2_4_3.py`) | 30,700 runs; triangle_peak08 and sine_peak08; Gaussian; tuning seeds from 9000; eval seeds from 1000 (55, 150, 40 or 20 depending on the block) | 685.5 min (`results/revision_2026_09_26/run_4_2.log`), started 2026-09-26 12:48 UTC | `results/revision_2026_09_26/provenance/20260926T214715_ablation_4_2.*`, `20260926T214837_ablation_4_2.*`; git `7a5af19-dirty` |
| Finite grid and tolerance oracle (`summary_4_3.json`, oracle-arm JSONs) | `lipucb/bin/python scripts/run_revision_43.py --seeds 120 --workers 3`, then `lipucb/bin/python scripts/report_revision_43.py` (summary command inferred; output verified) | 3,960 runs; triangle_peak08, σ = 0.1, T = 10^4, seeds 1000–1119 | 441.2 min (`run_4_3.log`), started 2026-09-26 12:47 UTC | `results/revision_2026_09_26/provenance/20260926T214709_oracle_4_3.*`; git `7a5af19-dirty` |
| GG plug-in, seeds 0–19 (`results/raw/paper/e5_gg`) | `lipucb/bin/python scripts/run_corrected_experiments.py e5 --seeds 20` (**inferred** from the output folder and `jobs_e5`; not recorded) | triangle_1d and sine_1d × 5 noise models × seeds 0–19; T = 10^4, K = 465 | not recorded | per-run `*.manifest.json` in `results/raw/paper/e5_gg` (2026-08-03, git `e67c362`) |
| GG plug-in, seeds 20–39 (`results/gg_seeds20_39_20261006/raw`) | `PYTHONPATH=src lipucb/bin/python results/gg_seeds20_39_20261006/run_gg_seeds20_39.py` (relative output path, so run from the repository root) | seeds 20–39, `ps_rule="remark4"`, 6 processes | printed at the end; not saved | per-run manifests; 2026-10-06 |
| Noiseless PS, d = 1 (`results/noiseless_ps_2L_20260930`) | `lipucb/bin/python scripts/probe_noiseless_ps_2L.py` | 4 problems × 5 initial points × 2 tie rules (40 runs), T = 10^5; deterministic | about 39 s in total (per-run `seconds` in `summary.json`) | `results/noiseless_ps_2L_20260930/README.md` |
| Noiseless PS, d = 2 exact (`results/noiseless_ps_2d_exact_20261006`) | `lipucb/bin/python scripts/noiseless_ps_2d_exact.py` | 3 problems × 5 initial points × 2 tie rules (30 runs, T = 10^4) plus 36 hard-family runs (T ∈ {100, 300, 1000, 3000}); deterministic; 6 processes | 8,774 + 1,330 CPU-s (per-run `seconds`; `run.log`) | `run.log`; `V3/audits/english_sync_20261006/README.md` |
| Benchmark geometry (`d_near.json`) | `lipucb/bin/python scripts/measure_near_optimality_dimension.py` | not a run | not recorded | none |

`scripts/run_exp03_06.py` substitutes the audited algorithm IDs (`REPLACEMENTS`, `configure()`) at run time. The settings blocks of `scripts/probe_calibration_production.py` and `scripts/probe_three_comparisons.py` still hold the legacy IDs. The script `scripts/activate_exp03_06_configs.py`, which would patch them in place, was not applied: there is no activation marker and no `previous_sources/` folder. The exact code of each launch is the tarball in its `provenance/` folder.

## Known gaps

- **`fig:ps_1d`:** the script version that produced the manuscript PDF is not preserved. The current script reproduces the content but not the label fonts.
- **Hand edits after generation:**
  - bold minima in `tab:bernoulli-nine`;
  - the q → χ header of `tab:oracle-merged`;
  - removal of the "predicted rate" column from `tab:prod-setup`;
  - removal of the diagnostic-cell column and four lower-block columns from `tab:ablation42-recursion` (the edit itself was not identified).
  - The generators emit the v3 layout where a column was removed, and `compare.py` checks the numbers.
- **Manual copying:** no script copied the figures into the manuscript folders; this was established by file hashes.
- **Unrecorded commands and runtimes:** the command and runtime for GG seeds 0–19, the runtime for GG seeds 20–39, and the exact commands for `report_revision_42/43.py` and `scripts/update_exp03_06_v3.py`. Their outputs are verified.
- **Unchecked configuration tables:** `tab:observation_models`, `tab:lipucb_implementation_parameters` and `tab:baseline_implementation_parameters` have no generator and were not cross-checked against the code.
- **External dependencies:** pixel identity depends on fonts outside the repository (IPAex, macOS Arial), on LaTeX (PS figure) and on the matplotlib version (EN oracle figure).
