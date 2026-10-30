# Appendix C reorganization audit (2026-09-30)

The Japanese v3 manuscript was reorganized at the user's request. The saved inputs are `main.before.tex` and `main.before.pdf`. `reorganize.py` reconstructs the edited source deterministically from that saved TeX. The active source is `../../japanese_reference/main.tex` and the built PDF is `../../compiled_pdfs/LiP-UCB_japanese_reference.pdf`.

## Changes

- Appendix C now has eight subsections in dependency order: roadmap, notation, good event and envelope validity, geometric reduction, cell error and confidence-radius sum, packing and cell count, main theorem, finite-grid maximization.
- Removed the conditional near-optimality dimension rate, its local thresholds and near/far dyadic counting, the unused cumulative-width lemma, and the unused `epsilon_{M+1}` and `logplus` notation.
- Moved `b_d`'s formal definition to C.2. Its values remain visible in the main-text noiseless corollary.
- Moved the expectation proof from Appendix A to C.7. C.7 proves the general good-event-to-expectation step; C.8 explicitly applies it to the finite-grid corollary.
- Added the packing-cover example `c=C_Z=1`, explicitly distinguishing it from the experiment's fixed grid centers.
- Removed the predicted regret-rate exponent column of Table D.1. The empirical `d_near` slope remains, with an explicit statement that it is not the exponent of a proved guarantee.
- Updated related work, problem setting, Definition 11, proof overview, Appendix D.3, and Appendix E's empirical-shape wording. The detailed D.3 bound retains the additive `D_cov A_T` term from the original proof.
- The former per-result hard-coded numbers were replaced by automatic counters. The main theorem and finite-grid corollary remain Theorem 12 and Corollary 13; the noiseless and expectation corollaries remain 14a and 14b. The earlier manually labeled 3a becomes 6a under automatic numbering.

## Verification

- The edited TeX has 3,384 lines, down from 3,840; the PDF has 51 pages, down from 55.
- All eight subsection labels resolve to C.1–C.8. No duplicate labels or unresolved `ref`/`eqref` targets remain.
- `depth-interval`, `base-constant`, `gamma_le_gamma_bar`, `cell-bound`, and `total-cells` appear before the C.7 theorem proof that uses them. The general expectation proof precedes C.8's finite-grid application.
- The final LuaLaTeX build completed. The final pass has no undefined references, overfull boxes, or multiply defined labels. The appendix pages 24–34 and Table D.1 page 35 were rendered and visually inspected.
- The original C.10 contained no bibliography citations. No bibliography entry was removed on the basis of the deleted local-rate proof.

The experimental results embedded in this PDF are the pre-EXP-03–06 results. The numerical rerun has its own versioned result directory and has not been integrated. `scripts/update_exp03_06_v3.py` was prepared before this reorganization and builds a staged manuscript from an older TeX snapshot. It must be rebased on this source before any future numerical-result integration; otherwise the Appendix C changes would be lost in the staged output.
