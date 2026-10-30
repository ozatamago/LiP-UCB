# LiP-UCB: TMLR revision v3

This version integrates the supplied theory replacement into the Japanese
reference manuscript. The v2 directory remains unchanged. The English
anonymous TMLR manuscript was translated from the final v3 Japanese source
on 2026-09-30 and re-synchronized on 2026-10-06 (`tmlr_anonymous/`, build with `build_tmlr.sh`, PDF in
`compiled_pdfs/LiP-UCB_tmlr_anonymous.pdf`; see
`audits/english_translation_20260930/README.md` and `audits/english_sync_20261006/README.md`). The arXiv manuscript has
not yet been migrated to v3.

## Review artifacts

- `japanese_reference/main.tex`: authoritative, self-contained Japanese source.
- `japanese_reference/bib.bib`: bibliography, including the lower-bound references.
- `compiled_pdfs/LiP-UCB_japanese_reference.pdf`: compiled Japanese reference.
- `build_japanese.sh`: rebuild with LuaLaTeX and latexmk.
- `tmlr_anonymous/main.tex`: English anonymous TMLR source (translation of the Japanese source).
- `compiled_pdfs/LiP-UCB_tmlr_anonymous.pdf`: compiled English manuscript.
- `build_tmlr.sh`: rebuild the English manuscript.

Run `sh build_japanese.sh` from any directory. The build uses a writable
TeX cache under the temporary directory. The manuscript retains the existing
TMLR preprint style and Japanese fonts. It is identified, for internal review,
and is not an anonymous TMLR submission artifact.

## Integrated theory

- Section 3: bounded Lipschitz function class and noiseless minimax value.
- Section 4 and Appendix B: pairwise gap inequalities, variable-radius packing,
  the `2L` one-dimensional noiseless bound, and cumulative lower bounds.
- Section 5 and Appendix C: post-observation upper-envelope error, confidence
  radius summation, and the improved noisy bound with a logarithm only in
  the statistical term.
- Appendix A.2: conversion to expected regret at the confidence level used by
  the actual algorithm.
- Appendix C.9: finite-grid and approximate maximization for the same run.
- Appendix C.10: finite-depth local bounds and explicit additional conditions.
- Abstract, introduction, related work, Table 1, proof summaries and conclusion:
  synchronized with the integrated results.

Original theorem numbers 1-26 are retained; added statements use suffixed
numbers and independent counters. Propositions 27 and 28 specify the local
conditions. Internal equation and theorem references are linked.

The attachment's optional Holder extension and editorial integration appendix
are not part of the manuscript. The article remains Sections 1-7 and
Appendices A-G. Supplementary geometric and width bounds retain their own
logarithms; they are not replaced by constant bounds.

## Preservation and provenance

The supplied ZIP and its extracted contents are preserved under `provenance/`.
Its baseline-PDF hash matches the v2 Japanese PDF. Source hashes are stored
in `provenance/v2_sha256_before.json` and `provenance/integration_origin.json`.
At the initial theory integration, the original algorithm blocks, experimental
Section 6, and all figure assets were unchanged. Subsequent experimental
corrections are recorded separately below; the initial preservation audit
is a historical snapshot, not a claim about the current experimental text.

The one-time integration scripts record the initial transformation, not the
subsequent editorial pass. Rebuild from `japanese_reference/main.tex` using
`build_japanese.sh`; do not rerun those integration scripts to reproduce the
final source.

See `audits/` for source preservation, mathematical integration notes,
algebra checks, build logs, final validation, and rendered-page inspection.
Finite algebra checks are not a proof or formal verification. Literature
priority and optimal constants have not been established by this integration.

## Experimental correction EXP-01 (2026-09-30)

The former PCT slot now uses corrected GPO(HCT), with independent learners
and complete training/validation phases. All 2,880 affected runs were repeated
and their histories verified. The Japanese manuscript, two comparison figure
assets, and result indexes have been updated. The HCT confidence constants
remain subject to a separate audit. See
`audits/audit_correction_log_20260930.md` for the three-part correction record
and `audits/pct_gpo_20260930/` for preserved inputs and verification evidence.

## Japanese audit and parity edits (2026-10-01)

The three audits applied to the English manuscript on 2026-09-30 (symbols
defined before use, strength of the claims, grammar and ambiguous modifiers)
were applied to `japanese_reference/main.tex`, together with the same
notation clean-up (epsilon glyph, `S_t -> W_t`, `\hat f`, `\hat\mu`, positive
part defined at first use) and the equation-numbering rule (no number on an
equation that is referenced nowhere; 86 environments starred, 11 rows
`\notag`). The English source received the matching edits that keep the two
versions aligned (Proposition 7 provenance sentence moved out of the
statement, geometric/statistical term defined in Theorem 13, conclusion
states the minimax rate). Both PDFs rebuild with exit 0 and no undefined
references. Record: `audits/japanese_audit_20261001/README.md`, script
`apply_edits.py`, pre-edit sources `*_before.tex`.

The proposal for fitting the English main text into 12 pages is in
`audits/japanese_audit_20261001/main_text_12pages_proposal.md`. Its
selected items were applied to the Japanese source the same day
(`restructure_main_text.py`): abstract rewritten in the Nature structure,
Table 1 caption shortened with its assumptions moved to Appendix A.1,
introduction closed by requirements and approach instead of a contribution
list, Algorithm 1 and Figure 1 removed from Section 3 (the PS method and
Figure 1 now live in Appendix A.2), Lemmas 5 and 6 replaced by a proof sketch
in Section 4 and restated in Appendix B, Figure 2 moved to Appendix A.3.5,
conclusion condensed to interpretation / contribution to the problem /
contribution to the field. Appendix A is now "Details of existing methods".
The Japanese main text ends on page 11 instead of page 14. The English
source has NOT yet been synchronized with this restructuring.
