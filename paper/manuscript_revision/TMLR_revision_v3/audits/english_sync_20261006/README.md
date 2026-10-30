# English manuscript sync (2026-10-06)

Source of truth: `japanese_reference/main.tex` (state after the Section 5 restructuring, appendix
rewrite, conclusion rewrite and the two-dimensional noiseless experiment of 2026-10-06).

Procedure
- `src/ja_<N>_*.tex`: nine chunks of the Japanese file; `src/en_<N>_*.tex`: matching chunks of the
  previous English file (`en_main_before_sync.tex`, translated 2026-09-30).
- `AGENT_BRIEF.md`: shared instructions for the nine translation agents (Opus for chunks 1, 4, 8;
  Sonnet for 2, 3, 5, 6, 7, 9). Rules: mirror the Japanese structure; keep labels, refs, math, tables,
  figures verbatim (`_ja.pdf` -> `_en.pdf`); reuse old English sentences where unchanged; new prose in
  plain English (Greene chapters 4, 6, 7, 8, 10 of the private reference, read-only).
- `out/en_<N>_*.tex`: agent outputs. `assemble.py` concatenates the old preamble (173 lines) with the
  nine outputs, checks label parity with the Japanese file, unresolved refs and leftover Japanese
  characters, and writes `tmlr_anonymous/main.tex`.
- Post-assembly fixes: `\triangleq` -> `\coloneqq` (16), `~` inserted before 13 citations glued to a
  word, footnote "drafting and revising" -> "drafting and editing", one sentence in Appendix D
  (maximum of an L-Lipschitz function exceeds the best grid value by at most the tolerance).
- Figures copied to `tmlr_anonymous/figures/experiments_v16/`: fig1_three_panel.pdf,
  gaussian_main_three.pdf, noiseless_ps_2d_appendix.pdf.
- Build: `sh build_tmlr.sh` -> 0 errors, no undefined references or citations, 59 pages; main text
  ends on page 12 (References start on page 13).

Agent-reported renderings worth an author check
- 上に凸 -> "concave" (regret curves); 格子から外した 3×3 の 9 点 -> "nine points of a 3×3 arrangement placed off the grid".
- Chunk 6 kept the old English citation forms (\citet[Proposition 6, ICML version]{malherbe2017}) where the Japanese uses \cite with a note.
- Chunk 2 did not consult the Greene chapters (most sentences reused).

## 2026-10-06 (evening): wording fixes applied to both manuscripts

Backups: `japanese_reference/japanese_main_before_reviewer_points_20261006.tex`, `audits/english_sync_20261006/en_main_before_reviewer_points.tex`.

- Table F.1 (`tab:ablation42-multiscale`): the two lower blocks are wrapped in the `\resizebox` idiom used by the other wide tables; the table no longer overflows the text width.
- (Q3) restated as an ordering question (which methods LiP-UCB beats in median regret, against which the outcome is problem dependent); its purpose sentence and the Section 5 opener changed accordingly.
- Section 5.2 closing paragraph: answer split by method (Zooming/StoSOO: smaller under all 35 conditions; GridUCB: problem dependent, no uniform advantage), ranks kept, plus a sentence that ranks are median based and do not imply expectation or tail orderings (pointer to Appendix E, `app:matched`).
- Conclusion, paragraph 2: "no worse than existing methods" removed; same split; one sentence on tuned HOO/GridUCB and on the multiscale method's cost relative to the tuned fixed scale (pointers to `app:matched`, `app:components`).
- Introduction contribution bullet: "avoids the loss of an unsuitable fixed scale" now also says "but falls short of a fixed scale selected by tuning".
- Appendix G discussion: split by method (shifted grid / oracle: no detected difference; regular grid: significantly smaller median), "undetected difference is not equivalence" added.
- Not yet changed: wording on exact maximization in Section 5.1 and Appendix D.4 (decision pending between an exact rerun and a wording-only fix; prototype of the exact maximizer in `scripts/probe_noiseless_ps_2d_exact.py`).

## 2026-10-06 (night): exact 2-D noiseless PS experiment

Backups: `japanese_reference/japanese_main_before_exact2d_20261006.tex`, `audits/english_sync_20261006/en_main_before_exact2d.tex`.

- New script `scripts/noiseless_ps_2d_exact.py` (repo root): exact maximization of the 2-D PS envelope by incremental maintenance of all envelope vertices (Apollonius vertices, bisector-edge points, corners), closed form + Newton polish; no grid in the selection. Results in `results/noiseless_ps_2d_exact_20261006/` (30 main runs, 36 hard-family runs with T in {100,300,1000,3000}); the flawed first attempt is archived in `attempt1_polish_bug/`.
- Audit: the 1501^2 brute-force grid maximum never exceeded the selected value at any audited round (all 66 runs).
- Figures regenerated: `fig1_three_panel.pdf` (panel (b)) and `noiseless_ps_2d_appendix.pdf` (now with T=3000) in both figure folders.
- Text updated in both manuscripts: Section 5.1 protocol (d=2 exact), pointer sentence, slope bound 0.07 -> 0.10, T range of the hard family; Appendix D.4 intro, protocol (algorithm description and audit), results (slopes 0.08--0.10 on ridge, audit statement, hard medians incl. 21.85, 36 runs).
- Builds: JA 54 pages, EN 60 pages, 0 errors, no undefined references.

## 2026-10-06 (night, 2): Table 1 noisy entries with explicit L, sigma, log T

Backups: `japanese_reference/japanese_main_before_table1_LsigmalogT.tex`, `audits/english_sync_20261006/en_main_before_table1_LsigmalogT.tex`.
- This work, noisy upper: `O((L sigma^2 log T)^{1/3} T^{2/3})` and `O((L^d sigma^2 log T)^{1/(d+2)} T^{(d+1)/(d+2)})` (expected-regret version, delta = T^{-2}; previously `~O(T^{2/3})`, `~O(T^{(d+1)/(d+2)})`).
- Singh (2021) lower bounds: `Omega((L sigma^2 log T)^{1/3} T^{2/3})`, `Omega((L^d sigma^2 log T)^{1/(d+2)} T^{(d+1)/(d+2)})`; L made explicit by rescaling f -> f/L (noise sigma/L, regret x L). Singh's Theorem 9 itself reads T^{(d+1)/(d+2)} (eta^2 log(T/eta^2))^{1/(d+2)} for a fixed Lipschitz radius; the rescaling note was added to Appendix A.1 in both manuscripts, and the sentence on this paper's noisy entry now says Lambda_T replaces log T in the high-probability bound.
- Both PDFs rebuilt: 0 errors, no undefined references.
- Follow-up: the Singh (2021) entries were reverted to `Omega((sigma^2 log T)^{1/3} T^{2/3})` and `Omega((sigma^2 log T)^{1/(d+2)} T^{(d+1)/(d+2)})` (no L); the rescaling paragraph in Appendix A.1 was replaced by one sentence saying that Singh's theorem fixes the Lipschitz radius and the table therefore omits L. This paper's noisy upper entries keep the explicit L, sigma, log T.
- Follow-up 2: Singh entries now read `Omega((sigma^2 log(T/sigma^2))^{1/3} T^{2/3})` and `Omega((sigma^2 log(T/sigma^2))^{1/(d+2)} T^{(d+1)/(d+2)})`. Table 1 caption (both languages) states that sigma^2 is Singh's variance proxy eta^2 in our notation and that log(T/sigma^2) agrees asymptotically with log T for fixed sigma^2 > 0; Appendix A.1 repeats this with Theorem 9's exact form. Both PDFs rebuilt, 0 errors.
