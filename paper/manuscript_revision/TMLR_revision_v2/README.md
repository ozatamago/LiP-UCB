# LiP-UCB manuscript version 15 (v2, pre-submission-review revision)

This directory contains three self-contained Overleaf projects. It was created
on 2026-09-15 as a byte-identical copy of `../TMLR_revision/` (manuscript
version 14) and is the working copy for the revisions answering the
pre-submission review report (`TMLR_Pre_Submission_Review_Report.pdf`).

`../TMLR_revision/` is now frozen as the version-14 record. Do not edit it.
All edits for issues 4.1-4.3 go here.

## Revision scope

- 4.1 Statistical calibration of the baselines: Section 5 (compared methods)
  and Appendix D (baseline settings).
- 4.2 Ablation isolating Lipschitz propagation: Section 6 (experiments).
- 4.3 Exact versus finite-grid maximization: a new corollary after
  Theorem 12, the rewritten Remark 10, and Appendix D. The source material is
  `../addendum_grid_argmax.tex`.

Any change made to the theory or the experiment description must be applied to
all three projects, because each `main.tex` is a standalone copy.

## Project directories

- `arxiv_preprint/`: identified preprint for arXiv. The TMLR style is loaded
  with the `preprint` option, and the title page and PDF metadata contain the
  authors and affiliations.
- `tmlr_anonymous/`: anonymous manuscript for TMLR double-blind review. The
  source omits author names, affiliations, email addresses, and the
  acknowledgment. Its PDF metadata uses `Anonymous` as the author.
- `japanese_reference/`: identified Japanese reference version for internal
  review. Do not include this directory in a TMLR submission archive.

Each project directory mirrors the existing Overleaf layout: `main.tex`,
`figures/`, `bib.bib`, and `tmlr.sty`. The local `fancyhdr.sty` is also included
because version 14 was compiled against that exact file. `latexmkrc` selects
LuaLaTeX; the Japanese reference requires LuaLaTeX, and the English projects
are verified with the same engine.

## Overleaf use

1. Create a separate Overleaf project for the intended target.
2. Upload only the contents of `arxiv_preprint/` or `tmlr_anonymous/`.
3. Set `main.tex` as the main document if Overleaf does not select it
   automatically.
4. Use LuaLaTeX. The included `latexmkrc` normally selects it automatically.

The version-14 upload zips live in `../TMLR_revision/`. Rebuild them from
this directory once the revision is complete; do not reuse the version-14
archives for a version-15 submission.

Do not upload the entire `TMLR_revision_v2` directory as a TMLR submission source:
the sibling `arxiv_preprint/` and `japanese_reference/` projects contain author
identifiers. Upload only `tmlr_anonymous/` for double-blind review.

## Submission roles

- arXiv: use `arxiv_preprint/main.tex` and its compiled PDF.
- TMLR review: use `tmlr_anonymous/main.tex` and its compiled PDF.
- Internal Japanese review: use `japanese_reference/main.tex`.

## Anonymity audit

`audit_anonymity.py` checks the anonymous source, PDF-object metadata and
streams in embedded PDF figures, PNG metadata, and the compiled anonymous PDF
for the authors' identifying strings and email addresses. Run it after
compilation with a Python environment containing `pypdf` and Pillow.

## Source archives

After building the English projects, run `python3 package_sources.py`.
It writes separate anonymous and identified source archives to
`submission_packages/`. Each archive contains `main.tex`, its bibliography,
the compiled bibliography, the style files, the build configuration, and only
the referenced figures. A SHA-256 manifest records every payload file.
Japanese sources, revision notes, build logs, backups, and unused assets are
excluded. The archives do not contain experiment code or raw data.

These ZIP files are for source transfer and rebuilding, including Overleaf
import. For TMLR review, the manuscript upload is the compiled anonymous PDF;
the source ZIP is not a replacement for that upload. The identified arXiv
archive must not be uploaded as anonymous review material.

The pre-disclosure manuscript is preserved in Git commit `cca77de`.
The September 29 update adds a first-page LLM-use disclosure and relaxes float
placement in the experimental appendices without changing scientific text,
table values, figure contents, or the official style files.
