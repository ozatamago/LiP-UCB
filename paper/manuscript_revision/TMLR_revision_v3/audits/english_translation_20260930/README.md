# English TMLR manuscript (anonymous): translation of the v3 Japanese reference (2026-09-30)

## Sources and outputs

- Source of truth: `japanese_reference/main.tex` (v3, final state of 2026-09-30).
- English source: `tmlr_anonymous/main.tex`, written fresh from the Japanese source. The stale English
  draft found in `tmlr_anonymous/` earlier that evening is preserved as `tmlr_anonymous_main_before.tex`;
  it and `TMLR_revision_v2/tmlr_anonymous/main.tex` served only as terminology references.
- Build: `sh build_tmlr.sh` (latexmk + LuaLaTeX, same cache as the Japanese build); log in
  `audits/tmlr_build.log`; PDF in `compiled_pdfs/LiP-UCB_tmlr_anonymous.pdf`.
- Rendered pages for inspection: `pages/p-NN.png` (60 dpi).
- English oracle figure: `render_oracle_chi_en.py` regenerates
  `tmlr_anonymous/figures/experiments_v16/oracle_gradation_camera_en.pdf` with the coarseness index
  chi on the horizontal axis, from the same data as the Japanese figure
  (`results/revision_2026_09_26/summary_4_3.json`, `runs/oracle_4_3`). The other figure assets are shared
  with the Japanese manuscript and already carry English labels
  (`gaussian_*_sigma_known.pdf`, `noiseless_ps_2L.pdf`, `ablation42_*_en.pdf`).

## Anonymity and front matter

- Author block "Anonymous authors"; PDF metadata anonymized; the acknowledgments subsection of the
  Japanese manuscript is omitted, as in the v2 anonymous version.
- The LLM-assistance footnote of the abstract is kept (translated).

## Translation rules applied

- Plain-English guidance from the private reference library (Greene, *Writing Science in Plain English*,
  chs. 4-7; Higham, *Handbook of Writing for the Mathematical Sciences*, 3rd ed., sections 2.5, 2.7, 2.13,
  3.8, 3.13, 3.19, 3.37-3.39, ch. 5): active voice with "we", one claim per sentence, old information
  first, no ambiguous "this/it", no dangling participles, present tense for forward references, past tense
  for what the experiments did.
- Terminology fixed across the paper (checked by counting variants): cumulative regret, optimality gap,
  upper/lower envelope, Lipschitz cone, Lipschitz propagation, recursive interval tightening, multiscale
  envelope/cover, retained scale, cell, confidence radius, post-observation error, geometric term /
  statistical term, good event, time-uniform, packing number, covering radius, maximal separated set,
  cover-regularity constants, tie-breaking rule, initial point, finite grid, exact maximization,
  continuum-armed bandits, X-armed bandits, GridUCB coarse / GridUCB matched (matched number of arms),
  tuning runs / evaluation runs, wins / losses / undecided, IQR, p95.
- Equation numbers: only equations that are referenced carry a number. Unreferenced equations were
  converted to `equation*`/`align*` or `\notag`. Mechanical check: zero unreferenced labels, zero numbered
  environments without a label. `eq:approx-rule` is referenced from the lemma on uniform maximization error
  and keeps its number.
- Figures and tables: all table headers, captions, and in-figure text are English; the oracle figure was
  regenerated in English with the chi axis.

## Notation changes relative to the Japanese source

- `\epsilon_T^\star` unified to `\varepsilon_T^\star` (the Japanese source mixed the two glyphs).
- The martingale partial sum in the proof of the good-event lemma is renamed S_t -> W_t to avoid the clash
  with the cell count S_M.
- `\widehat f` in the proof of Lemma 5 unified to `\hat f`, the symbol used in the main text.
- The positive part (u)_+ = max{u, 0} is defined at its first use (Appendix B).

## Audit 1: symbols defined before use

Mechanical scan (first-use line vs definition line for 56 symbols) followed by manual reading of every flag.

| Symbols | Result |
| --- | --- |
| R_T, L, d, sigma, S_M, Lambda_T, c, C_Z in the abstract | defined inline in the abstract |
| Delta, d_t, v_d, B(z,r), X_t, max norm, vol_d, V_T(L), F_L | defined in Section 3.1 before use |
| M, r_m, Z_m, C_m(z), S_M, delta_{t,m,z}, N_t, mu-hat, gamma_t, A_t | defined in Section 5.1 before Algorithm 2 |
| eps_T^star, eps_m, a_T, Pack, C_d^pack, w_t, E_T, f-bar, Lambda_T, gamma-bar | defined in Sections 5.1-5.2 before the theorems |
| rho(G), zeta, omega_t, C_{d,c,C_Z} | defined in Corollary 14 / proof outline before use |
| b_d, K_cov, delta^vis, W_t, E_t, q(x) | defined in Appendix C before use (the roadmap states b_d with a forward pointer) |
| s_T^best, Lip(k), rad, (u)_+, N_r(T) | defined in Appendix B at first use |
| d_near, p95, IQR, beta_t, C^star, chi, e_t, A_t(zeta) | defined in Appendices D-G at first use; the two forward mentions of d_near and e_t in Appendix C point to their appendices |
| K | overloaded in three separate contexts (Lemma 6 constant, GridUCB arms, repeated observations), each defined locally; unchanged from the Japanese source |

No symbol is used without a definition.

## Audit 2: strength of the claims

The Japanese manuscript already states the main results assertively (explicit constants, matching
minimax rates, honest negative experimental findings). Two places were sharpened because the translation
understated what is proved or observed:

1. Abstract: the matching lower bound now yields the minimax rate Theta_d(min{T, L T^{(d-1)/d}}) of
   noiseless Lipschitz optimization, attained by the PS policy for 0 < L <= T^{1/d} (Proposition 7).
2. Introduction, "Numerical experiments": the positive result against the repeated-averaging PS-type method
   (9 of 10 conditions), already in the conclusion, is added so the paragraph is not only negative.

Deliberately kept: that the confidence-width-plus-geometry principle is not our novelty, that we do not
refute Theorem 7 of Gokcesu and Gokcesu, that LiP-UCB does not outperform HOO, and that the exploration
coefficient experiments do not test the theorems. These are honesty statements consistent with the results.

## Audit 3: grammar and ambiguity

- Dangling participles: 11 candidate openers found by pattern; 4 were genuine (a participial phrase
  followed by a displayed equation, or a wrong subject) and were rewritten (union bound in the good-event
  lemma, the chain in the post-observation lemma, the chain in the single-scale proposition, the HOO
  sentence in Section 6).
- Vague "This is/holds/gives ..." openers: 13 rewritten with a noun ("This inequality", "This bound",
  "This proposition", "This grid maximization", ...). The remaining "This + noun" openers are unambiguous.
- Spot checks of rendered pages 1, 2, 10, 13, 37, 45, 56 for layout, table headers, and figure text.

## Build

`sh build_tmlr.sh`: exit 0, 0 undefined references or citations, 58 pages, 0 lines with Japanese characters.
