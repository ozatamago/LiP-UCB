# LiP-UCB: TMLR revision v4 (theory-only)

v4 removes all experimental content and every figure; the paper is reduced to
the theoretical analysis. `TMLR_revision_v3/` remains unchanged.

- `tmlr_anonymous/main.tex`: English anonymous TMLR source (build: `sh build_tmlr.sh`).
- `japanese_reference/main.tex`: Japanese source, kept in parallel with the English one (build: `sh build_japanese.sh`).
- `compiled_pdfs/`: compiled PDFs.
- `audits/remove_experiments.py`: step 1 script; `audits/remove_experiments_report.json`: removed blocks and labels.

## Step 1 (2026-10-09): removal of experimental sections and figures

Applied identically to both sources from the v3 files of 2026-10-06. Prose outside
the removed blocks is unchanged.

| Removed | English | Japanese |
|---|---|---|
| Section 6 (Experiments / 実験), incl. its figure | 55 lines | 55 lines |
| App. A.3.4 Visualizing Irreversible Candidate Rejection, A.3.5 Contrast with Self-Correction in LiP-UCB (run figures) | 72 lines | 72 lines |
| App. D Experimental Implementation and Detailed Results, E Common Exploration Coefficient, F Contributions of the Algorithm Components, G Effects of the Finite Grid | 1002 lines | 934 lines |
| Figure A.1 (PS illustration, `fig:ps_1d`) | figure env only | figure env only |

Table 1 (regret comparison) and Algorithm 1 are kept. No `\includegraphics`
remains, so the `figures/` directories were not copied.

Pages: English 60 → 31, Japanese 54 → 28.

### Open after step 1

Thirteen references to removed labels and several sentences that mentioned the
experiments. All were resolved in step 2.

## Step 2 (2026-10-09): prose that referred to the removed content

Script `audits/revise_experiment_mentions.py`; pre-edit sources
`audits/*_main_after_step1.tex`. Same edits in both languages.

Deleted sentences or paragraphs:
- Abstract: "We then evaluate ... by theoretical analysis and numerical experiments."
- Introduction: the contribution item on numerical experiments.
- Section 3: pointer to numerical PS runs (`par:noiseless-ps-2L`).
- Section 5: pointer to the self-correction visualization; the sentence on the experimental grid's factor-of-two margin.
- Conclusion: the paragraph summarizing the experiments.
- App. A.2: pointer to Figure A.1. App. A.3.6: pointer to the numerical comparison.
- App. C: sentences on `d_near` and on `e_t`, which were defined only in the removed appendices.

Rewritten:
- LLM-use footnote: "drafting and editing the manuscript and checking the mathematical exposition" (code development and experimental reporting removed).
- Section 5 remark retitled "Exact and finite-grid maximization"; the experiment sentence now states that the envelope can be maximized over a finite grid in computation.
- App. A.3.6 first paragraph: the early emptying of the candidate set is stated as a possibility of the mechanism of App. A.3.3 instead of a single-run figure.
- App. C cover remark: "This construction is one example of a cover."
- App. C.9 remark retitled "Incremental update of the envelopes"; the sentence on the implemented grid is removed.

Result: no undefined references; English 30 pages (main text ends p. 10),
Japanese 28 pages (main text ends p. 9).

## Step 3 (2026-10-09): Gaussian-noise lower bound and examination of Singh (2021)

Script `audits/insert_step3.py`; inserted text `audits/step3_{en,ja}_app{A,C}.tex`;
pre-edit sources `audits/*_main_after_step2.tex`. Main text unchanged.

- App. C.10 (new, end of App. C): Proposition `prop:gaussian_lower_bound`,
  $V_T^{\mathrm G}\ge\frac1{16}\min\{T,LT,L^{d/(d+2)}\sigma^{2/(d+2)}T^{(d+1)/(d+2)}\}$,
  with a full proof (visit counts, KL chain rule, Pinsker). Proof symbols
  $k,J,\xi_j,\mathcal Q_j,\kappa,\nu_j,\vartheta$ avoid clashes with $\Delta,M,m,c,q,a_T$.
- App. A.4 (new): KL direction in Singh (2021) Lemma 8 versus Tsybakov (2009)
  Theorem 2.5, the mutual-information identity, a counterexample to the reverse
  condition, asymmetry under adaptive sampling, and the scope of the claim.
- App. A.1: one pointer sentence to A.4 at the end of the Singh paragraph.
- bib: `lattimore2020bandit`, `tsybakov2009`, `scarlett2019fano`.

Sources checked: Singh (2021) PMLR PDF, Lemma 8 (p. 7) and proof of Theorem 9 (p. 8);
Tsybakov (2009) Theorem 2.5 and Eq. (2.69) (the latter averages over j=0..M with weight
1/(M+1), so it is cited as an identity "of the same form"); Lattimore and Szepesvari
(2020) Eq. (14.12), Lemma 15.1, Exercise 15.8; Scarlett and Cevher (2019) Lemma 4.

Result: no undefined references or citations; English 34 pages, Japanese 31 pages.

### Open after step 3

The main text still relied on Singh (2021, Theorem 9) for the noisy comparison.
Resolved in step 4.

## Step 4 (2026-10-10): main text with weakened claims

Script `audits/revise_main_text_step4.py`; pre-edit sources `audits/*_main_after_step3.tex`.
Same edits in both languages.

- Title: 「Piyavskii--Shubert法のLipschitzバンディットにおける累積リグレット解析」 /
  "Cumulative Regret Analysis of the Piyavskii--Shubert Method in Lipschitz Bandits".
- Abstract: short version (no "minimax optimal"); noisy result stated as matching the
  order of the Gaussian-noise lower bound up to a logarithmic factor.
- Introduction, Section 4 opening, Conclusion: "minimax-optimal" claims replaced by
  "matches the order of a lower bound" (noiseless: up to constants; noisy: up to
  $(\log T)^{1/(d+2)}$). The noiseless $\Theta$ statement of Proposition 4 is kept, since
  this paper proves both bounds.
- Section 4: the Gaussian-noise lower bound (`prop:gaussian_lower_bound`) is now stated
  at the end of Section 4.2, with the comparison to Corollary 12; Singh (2021) is not used
  for the comparison. Corollary 12 no longer states a match with Singh (2021).
- Table 1: noisy lower-bound cells list both Singh (2021) and Proposition 13; the caption
  states the conditions of Proposition 13 and links to Section 6.
- New Section 6 (Discussion / 考察) after the Conclusion: the question about the proof of
  Singh (2021, Theorem 9), its scope, and what remains undecided.
- Appendices: A.1 points to Proposition 13; A.4 refers to Section 6; C.7 drops the
  comparison step with Singh; C.10 keeps only the proof of Proposition 13.

Result: no undefined references; English 34 pages (main text ends p. 11),
Japanese 32 pages (main text ends p. 10).

## Step 5 (2026-10-10): shorter introduction (Japanese only)

Inserted text `audits/step5_ja_intro.tex`; pre-edit source `audits/japanese_main_after_step4.tex`.
The English source has NOT been synchronized with this step.

- Deleted the paragraph 「技術的には…」. Its content is already in the proof outlines of
  Sections 3 and 4 (the power-mean step appears there as Hölder's inequality) and in the
  paragraph after Proposition 13.
- Approach paragraph cut to four sentences (noiseless upper bound, lower bound, LiP-UCB and
  its decomposition, noisy lower bound).
- Requirement 2 no longer repeats the decomposition into geometric and statistical terms.
- Contributions: three items of two to three sentences (noiseless; noisy upper bound; noisy
  lower bound and the remark on Singh 2021). Definitions of $O_{d,c,C_Z}$, $\Lambda_T$, $c$, $C_Z$
  and the comparison with Gokcesu (2022) are left to Sections 3 and 4.

Introduction: 5,240 -> 3,529 characters. Main text ends on p. 9 (bibliography from p. 10).

## Step 6 (2026-10-10): compact appendices (Japanese only)

Script `audits/compact_appendix_step6_ja.py`; pre-edit source `audits/japanese_main_after_step5.tex`.
The English source has NOT been synchronized with steps 5 and 6.

Deleted (unreferenced or no longer needed):
- App. B.2 (packing bound for rounds with a large nearest-neighbour distance), the auxiliary
  proposition on nearest-neighbour distance sums with its remark, and the two sentences
  defining $d_t(\cdot)$ in the two-point lemma (title shortened to 「二点間のギャップ評価」).
- App. B.4 paragraph 「使用しない総和」.
- App. C.9 remark on incremental updates and its proof (Algorithm 1 recomputes all active cells).
- Former App. A.2 (noiseless PS method, two sentences left after the figure was removed) and the
  pointer to it in Section 3.1.

Merged or shortened:
- App. A.1: repetitions of the Table 1 caption and of the text after Propositions 4 and 13 removed.
- App. A.2 (former A.3): four subsubsections merged into one subsection with three paragraphs;
  each disclaimer and the comparison with LiP-UCB now appear once.
- App. A.3 (former A.4): scope sentences and the summary paragraph, which repeat Section 6, removed.
- App. C.1: roadmap reduced to the decomposition and the chain of lemmas.
- Proofs: two-point lemma (B.1), sigma = 0 step (C.3), one-dimensional coefficient (C.4, now
  refers to the proof of Theorem 3); trivial remarks at the end of the proof of Theorem 3 and the
  sentence in the proof of Corollary 11 that repeats the text after Corollary 11.

Kept on purpose: B.4 derivation via Malherbe--Vayatis, B.4 one-dimensional first-round bound,
C.9 tensor-grid paragraph.

Result: appendix 51,702 -> 43,432 characters; Japanese PDF 32 -> 28 pages; no undefined references.

## Step 7 (2026-10-10): acknowledgments removed (Japanese)

The 謝辞 subsection after Section 6 was deleted at the authors' request. The English anonymous source has no acknowledgments. Pre-edit source `audits/japanese_main_after_step6.tex`.

## Step 8 (2026-10-10): App. A.2 reduced to the guarantee comparison (Japanese)

A numerical and analytic check (`results/gg_emptiness_check_20261010/`) showed that the candidate
set of Gokcesu & Gokcesu (2024, Algorithm 1) empties in almost every run under K = T^{2/3}, but the
returned point's gap is bounded by the range of the averaged noises, so emptiness is consistent with
their Theorem 7. App. A.2 now keeps only the comparison of guarantees (retitled
「反復平均Piyavskii--Shubert法との保証の比較」); the paragraphs on the proof's stability argument and on
irreversible candidate rejection were deleted. The pointers in Section 4.1 and App. A.1 now say that
A.2 compares the guarantees. Pre-edit source `audits/japanese_main_after_step7.tex`.
Japanese PDF: 27 pages.

## Step 9 (2026-10-10): English synchronized with steps 5-8

Script `audits/sync_english_steps5_8.py`; pre-edit sources `audits/tmlr_main_after_step4.tex`,
`audits/japanese_main_after_step8.tex`.

- Step 5 (introduction): approach paragraph in four sentences, three contribution items, no
  "Technically, ..." paragraph. English introduction 1,850 -> 1,199 words.
- Step 6 (appendices): same approved deletions and merges as the Japanese source.
- Step 7: not applicable (the anonymous English source has no acknowledgments).
- Step 8: App. A.2 reduced to the comparison of guarantees; pointers in Section 4.1 and A.1 updated.
- Japanese wording of the second contribution item clarified to match the English
  (「…幾何項と統計項の和で抑えられ、対数因子は統計項にだけ現れる…」).

Parity check: identical label sets, identical sequence of 26 theorem-like environments, 18 proofs,
identical citation keys, 18 appendix (sub)sections in the same order. No undefined references.
English PDF 34 -> 29 pages (main text ends p. 10); Japanese PDF 27 pages.

## Steps 10-12 (2026-10-10): factual corrections, numbering and notation audit (both languages)

Step 10 (`audits/fix_points_step10.py`): GG2022 described as adaptive (fixed geometric candidate
rule, observation-dependent scores); the introduction states that a cumulative lower bound follows
from Malherbe--Vayatis with dimension dependence 1/sqrt(d), and Proposition 4's value is the
matching dimension dependence, range saturation and explicit constants; Table 1 caption explains d'
(near-optimality/zooming dimension for upper bounds, packing/covering dimension for lower bounds);
"without repeated observations" replaced by "without requiring a fixed number of repetitions at
the same point, sharing nearby observations"; v_d -> V_d; Z_m subset of X in the general
definition; Singh (2021) noise stated as IID sub-Gaussian; unknown-L citation changed from
Wang et al. (2020) to Malherbe and Vayatis (2017) and Jones et al. (1993).

Step 11 (`audits/fix_numbering_step11.py`, checker `audits/audit_numbering.py`): every numbered
equation and every theorem-like statement is now referenced. eq:lower-transfer unnumbered;
eq:grid_compatibility referenced in the proof of Corollary 11; Definitions of the packing number
and of Lambda_T referenced where used; Section 4 remark on exact/grid maximization turned into a
paragraph; Appendix C remark on cover constants deleted (stated in Section 4.1).

Step 12 (`audits/fix_symbols_step12.py`): symbols defined before use (sigma in the Table 1 caption,
delta in the contributions, policy A and R_T(A,f) in Section 2, C_d^pack via Lemma 23, KL and
P_0, P_j, J, H in Section 6, bump centre z); undefined generic c, X removed; unused D_t removed;
packing number defined for a generic set A; clashes resolved by scoped renames: hypotheses M -> J
and Theta -> H (Section 6, App. A.3), pseudometric rho -> varrho and Tsybakov alpha -> nu (A.3),
Theorem 7 exponent alpha -> alpha' (A.2), supermartingale M_t -> Q_t, good index set G -> I,
open ball B -> B^circ (proof of Prop. 4), active cells A_t -> C_t, first-round functions f_0,f_1 ->
h_0,h_1, Singh's eta^2 written as sigma^2. Not changed (established, distinct scopes): F_t vs F_L,
Lipschitz L vs L_{t,z,m}, local K, k, a.

Result: no undefined references; labels, 24 theorem-like environments and citation keys identical
across languages. English 29 pages, Japanese 27 pages.

## Step 13 (2026-10-10): shorter derivations in proofs (Japanese only)

Script `audits/terse_proofs_step13_ja.py`; pre-edit source `audits/japanese_main_after_step12.tex`.
Policy (from a survey of proof style in 12 related papers): keep chains that carry this paper's
argument line by line (two-point inequality, propagation of post-observation errors, scale
selection, stopping-time concentration, construction and KL sums of the lower bound); reduce
standard tools to one line naming them; state trivial facts and edge cases in one sentence;
track only constants that appear in statements.

Shortened: proof of the basic gap lemma; the repeated-points remark; proof of the gap-sum packing
lemma (disjointness, boundary length, Hoelder); d = 1 part of the proof of Theorem 3; volume
constant in the proof of Proposition 4; Lipschitz property of minima/maxima (validity lemma);
empty-set remark (reduction lemma); proof of the sum of confidence radii (sum k^{-1/2} <= 2 sqrt a and
Cauchy--Schwarz); steps 4-5 of the proof of Theorem 10 (eq:stat-identity removed); ratio and
expectation split in the proof of Corollary 12; T zeta bound in the proof of Corollary 11.

Result: Japanese appendix 41,930 -> 38,659 characters; Japanese PDF 27 -> 25 pages; no undefined
references; numbering audit clean. English not yet synchronized with this step.

## Step 14 (2026-10-10): Section 2 rewritten, notation reduced (Japanese; one bug fix in English)

Script `audits/setting_and_notation_step14_ja.py`; pre-edit sources
`audits/japanese_main_after_step13.tex`, `audits/tmlr_main_after_step12.tex`.
Also: restored the definition of Vol in Lemma 15 (lost in step 13).

- Section 2 in four \paragraph blocks (記法 / 目的関数 / 方策と観測 / 評価基準), no subsections.
  F_L defined with Assumption 1; policy defined once with what it knows (d, L, T, sigma) and no
  computational limit; f fixed before the run; filtration stated once; sigma = 0 case; IID
  Gaussian noise for the lower bound announced; arbitrary measurable tie-breaking; R_T(A,f) defined
  once (first evaluation included); guarantee types; V_T(L). The trivial bound R_T <= T min{1,L sqrt d}
  is no longer repeated in Section 2 (Lemma 13).
- Remark on small L after rescaling moved next to Assumption 5; a_T defined before M.
- Notation removed: closed ball B (cells written as {x : ||x-z|| <= r_m}), open ball B^circ (plain B
  inside the proof of Proposition 4), O_{d,c,C_Z} and O_d, half-width w_t (never used in the
  analysis), overline gamma_T(n) (inlined). Duplicate definition of C_m(z) removed.
- Bug fixes: active set A_s -> C_s in the definition of E_T (both languages); stale pointer to a
  deleted remark (Japanese).

Result: Japanese 24 pages; English 29 pages; no undefined references; numbering audit clean.
English not yet synchronized with steps 13-14 (except the A_s fix).

## Step 15 (2026-10-10): "IID" -> "i.i.d."

The remaining "IID" (Section 2 in both languages) now read "i.i.d.", as elsewhere in the text.

## Step 16 (2026-10-10): Section 3 headings (Japanese)

Section 3 「ノイズがない場合」, Section 3.1 「Piyavskii--Shubertアルゴリズム」; Section 3.2 unchanged. Labels unchanged. Pre-edit source `audits/japanese_main_after_step15.tex`.

## Step 17 (2026-10-10): citations for the PS algorithm in Section 3.1 (Japanese)

Section 3.1 now opens with the origin (Piyavskii 1972; Shubert 1972), the multivariate extension (Mladineo 1986), and analyses of evaluation counts (Hansen, Jaumard and Lu 1991; Bouttier et al. 2020), a survey (Hansen, Jaumard and Lu 1992), and cumulative regret (Gokcesu and Gokcesu 2024). The body of 3.1 calls the method 「PSアルゴリズム」. New bib entries: mladineo1986algorithm, hansen1991number, hansen1992global (bibliographic data as cited in Bouttier et al. 2020). Pre-edit sources `audits/japanese_main_after_step16.tex`, `audits/japanese_bib_after_step16.bib`.

## Step 18 (2026-10-10): PS algorithm naming; Section 3.1 citations trimmed (Japanese)

Section 3.1 cites only Piyavskii (1972) and Shubert (1972); the sentences and bib entries added in
step 17 (Mladineo 1986; Hansen, Jaumard and Lu 1991, 1992; and the citations of Bouttier et al. and
Gokcesu and Gokcesu there) were removed. The method is called 「PSアルゴリズム」 /
「Piyavskii--Shubertアルゴリズム」 throughout the body (PS法, PS方策, PSの選択則 replaced: 20
occurrences); the title chosen by the authors (「Piyavskii--Shubert法の…」) is unchanged.
Pre-edit sources `audits/japanese_main_after_step17.tex`, `audits/japanese_bib_after_step17.bib`.

## Step 19 (2026-10-10): numbering within sections; statement titles removed (Japanese)

TMLR's author guide and official template (tmlr.sty, main.tex; checked 2026-10-10) do not
prescribe how theorems or assumptions are numbered; our tmlr.sty is identical to the official one.
Theorem-like environments now share a counter numbered within sections (\newtheorem{theorem}{定理}[section]):
e.g. 仮定2.1, 定理3.1, 命題3.2, 定理4.5, 補題B.1, 補題C.7. Titles were removed from the 18
theorems, propositions, corollaries and lemmas; assumptions and definitions keep their short names.
Equation and algorithm numbers are unchanged. Pre-edit source `audits/japanese_main_after_step18.tex`.

## Step 20 (Japanese only): proof sketch of Theorem 3.1
Script `audits/proof_sketch_step20_ja.py`. The sketch now opens with "任意の $i\ne j$ について" and states
the pair inequality (eq:ps-pair) without its derivation; the cube side length, volume lower bound and the
value of the gap-power sum were replaced by a qualitative description, and the closing remark on
nearest-neighbour distance sums was removed. eq:ps-final is referenced at the end of the d>=2 sentence.
Pre-edit source `audits/japanese_main_after_step19.tex`.

## Step 21 (Japanese only): Proposition 3.2 reduced to the d-free two-sided bound
Script `audits/prop32_step21_ja.py`. The proposition states only eq:literature-lower; the special cases
(L <= T^{1/d}/sqrt d, d = 1) follow in one sentence after it. The explicit-volume bound eq:direct-lower is
now a numbered display inside the appendix proof; eq:minimax-order, u_d and the constant 17 were removed.
V_d is defined at the start of the proof and in the packing lemma (C_d^pack), which also uses it.
Pre-edit source `audits/japanese_main_after_step20.tex`.
Step 21 follow-up: the sentence after Proposition 3.2 names its subject ("式(5)の下界は…") and refers to
Gokcesu & Gokcesu's bound as "同論文の下界", removing the ambiguous "この下界".

## Step 22 (Japanese only): Appendix B with one subsection per result
Script `audits/appendixB_step22_ja.py`. B.1「定理3.1の証明」 holds Lemmas B.1-B.3, the remark on repeated
points and the proof of Theorem 3.1; B.2「命題3.2の証明」 holds the derivation from the existing simple-regret
lower bound, the proof of Proposition 3.2 and the one-dimensional first-round bound. New labels
app:proof_ps_theorem and app:proof_noiseless_lower; unused phantom labels removed.
Pre-edit source `audits/japanese_main_after_step21.tex`.
Step 22 follow-up: the paragraph「一次元の初回下界」at the end of B.2 was deleted (not used by any main-text claim).

## Step 23 (Japanese only): basic gap facts stated in Section 2
Script `audits/gap_facts_step23_ja.py`. Lemma B.1 (Lipschitz gap, 0 <= Delta <= min{1, L||x-x*||} <= min{1, L sqrt d},
trivial bound on R_T) was deleted; the facts are stated after the definition of Delta in Section 2 as eq:gap-cap.
All six uses in Appendices B and C now cite eq:gap-cap, including the previously uncited uses in the d = 1 part of
the proof of Theorem 3.1, Lemma C.3 (hypothesis a_i <= L sqrt d of the packing lemma), step 5 of the proof of
Theorem 4.5 and Lemma C.9. The former Lemmas B.2 and B.3 are now B.1 and B.2.
Pre-edit source `audits/japanese_main_after_step22.tex`.

## Step 24 (Japanese only): two remarks removed from Appendix B
The paragraph「重複点」after Lemma B.1 (repeated points are handled by the hypotheses of Lemma B.2 and by the
d = 1 argument) and the sentence in Lemma B.2 announcing its reuse in Appendix C were deleted.
Pre-edit source `audits/japanese_main_after_step23.tex`.

## Step 25 (Japanese only): step heading removed from the proof of Theorem 3.1
The bold step heading「任意の初期点のままで最適点を解析上追加する。」before the d = 1 argument was deleted, so the
d = 1 part reads as a continuation of the same proof. Pre-edit source `audits/japanese_main_after_step24.tex`.

## Step 26 (Japanese only): derivation from the existing simple-regret lower bound moved to Appendix A.1
Script `audits/mv_derivation_step26_ja.py`. The paragraph「既存の単純リグレット下界からの導出」was removed from B.2
(which now contains only the proof of Proposition 3.2) and a five-sentence version without displays was added to
A.1 after the Gokcesu & Gokcesu lower-bound paragraph. Removed: eq:minimax-transfer, eq:mv-bound, Lip(k), rad(X),
the explicit peak function g and width D, the policy-class remarks; Bull (2011) is no longer cited. The related-work
sentence in the introduction points to A.1. PDF now 23 pages. Pre-edit source `audits/japanese_main_after_step25.tex`.

## Step 27 (Japanese only): step headings removed from the proof of Proposition 3.2
The five bold step headings (関数クラスへの所属 / 乱択を固定したときの履歴の一致 / 中心の分布と体積評価 / 体積定数の評価 /
上界と特別な場合) were deleted; paragraph breaks are kept. Pre-edit source `audits/japanese_main_after_step26.tex`.

## Step 28 (Japanese only): proof of Proposition 3.2 shortened
Script `audits/prop32_proof_step28_ja.py`. Four paragraphs and one display (eq:direct-lower) instead of six
paragraphs and four displays: Lipschitz property and range of f_z in one sentence, the history-coincidence
induction in one sentence, the volume bound inline, the duplicated remark on the independence of the center
removed, the auxiliary symbols beta, u in the Gamma step replaced by c, and the check of the special case after
the proposition removed. Pre-edit source `audits/japanese_main_after_step27.tex`.
Step 28 follow-up: the last paragraph substitutes the Gamma bound into eq:direct-lower and cites it, so the display stays referenced.

## Step 29 (Japanese only): Section 4 headings
Section 4「区間縮小を用いたノイズありPS-UCB」→「ノイズありの場合」; 4.2「理論解析」→「リグレット解析」; 4.1「Lipschitz伝播上側信頼限界」unchanged.
Pre-edit source `audits/japanese_main_after_step28.tex`.

## Step 30 (Japanese only): Algorithm 1 keeps only quantities used by the selection rule and the analysis
Script `audits/upper_only_step30_ja.py`. Deleted: the lower envelopes (L_{t,z,m}, underline g_t, underline f_t), the
Ensure line, and the paragraph「包絡線と行動選択」(its last sentence now closes the comparison paragraph).
U_{t,z,m} and overline f_t are defined before the algorithm (eq:propagated-ucb, eq:upper-envelope); overline g_t
is gone. Lemma C.2 states f <= overline f_t <= 1, monotonicity and Lipschitz continuity of the upper envelope only.
Unused macros \lb, \gl, \gu removed. Pre-edit source `audits/japanese_main_after_step29.tex`.

## Step 31 (Japanese only): opening paragraphs of Sections 3 and 4
Script `audits/section_openings_step31_ja.py`. Section 4 opens with five sentences: why the noiseless PS envelope is not an
upper confidence bound under noise, LiP-UCB (full name, Algorithm 1) as the noise-robust PS algorithm, the cell-wise upper
confidence bound from nearby observations, its Lipschitz propagation, and the results in words. The terms「PS型包絡線最大化」
and「補間上界」are gone from this paragraph. Section 3 gets a two-sentence opening (setting and results in words).
Pre-edit source `audits/japanese_main_after_step30.tex`.

## Step 32 (Japanese only): wording of the Section 4 opening
Script `audits/section4_opening_step32_ja.py`.「信頼上界」→「上側信頼限界」; the fourth sentence now reads「この各点における上側信頼限界を
Lipschitz連続性によって入力空間全体へ伝播し、上側包絡線を構成する。」Pre-edit source `audits/japanese_main_after_step31.tex`.

## Step 33 (Japanese only): first sentence of the Section 4 opening
Script `audits/section4_first_sentence_step33_ja.py`. The sentence on the noiseless cone envelope is replaced by
「ノイズありの問題設定では、f の上側信頼限界を統計的に較正する必要がある。」Pre-edit source `audits/japanese_main_after_step32.tex`.

## Step 34 (Japanese only): Section 4.1 keeps only symbols the main text uses; comparison becomes Remark 4.4
Script `audits/symbols_remark_step34_ja.py`. delta_{t,m,z} replaced by Lambda_t = log(pi^2 t^2 S_M/(3 delta)) in eq (6), so
gamma_t = sigma sqrt(2 Lambda_t/N_t); Definition 4.4 (Lambda_T) removed and Lambda_T explained in Theorem 4.5 as t = T.
a_T, the good event E_T and bar f_s(z,m) are defined in Appendix C.2; the S_M bound with C_d^pack is left to eq:total-cells,
the main text keeps log S_M = O(log T). The comparison paragraph is Remark 4.4 (rem:repeated_sampling), cited from App. A.2.
Pre-edit source `audits/japanese_main_after_step33.tex`.

## Step 35 (Japanese only): Section 4.1 describes only the algorithm; theorem-only choices move to 4.2
Script `audits/restructure_41_step35_ja.py`. 4.1: run-in paragraphs「複数スケールのセル」「セルごとの上側信頼限界」
「Lipschitz伝播と上側包絡線」(ends with the selection rule and the exact-maximization clause), Algorithm 1, Remark 4.1.
4.2 opens with「定理で用いるスケール族」: Assumption 4.2 (scale depth), Definition 4.3 (packing number), Assumption 4.4
(renamed「中心集合の大きさ」, cardinality only; covering is required in 4.1), standard construction, log S_M = O(log T).
Paragraph「厳密な最大化と有限格子上の最大化」replaced by the clause in 4.1 and a lead-in sentence before Corollary 4.6.
The coarse-case note is removed (Appendix C covers it). Pre-edit source `audits/japanese_main_after_step34.tex`.

## Step 36 (Japanese only): eq (7) is the cell statistics
Script `audits/cell_statistics_eq_step36_ja.py`. S_M and Lambda_t are defined inline; the numbered display (7)
(eq:cell-statistics) defines hat mu_t and gamma_t. Theorem 4.5, App. A.1 and Lemma C.1 now cite the confidence radius
of eq (7). Pre-edit source `audits/japanese_main_after_step35.tex`.

## Step 37 (Japanese only): Section 4.1 without run-in headings
Script `audits/drop_41_headings_step37_ja.py`. The three \paragraph headings of 4.1 are removed; paragraph breaks are kept.
The two headings of 4.2 stay. Pre-edit source `audits/japanese_main_after_step36.tex`.

## Step 38 (Japanese only): 4.2 starts with Assumption 4.2
Script `audits/drop_42_lead_step38_ja.py`. The heading「定理で用いるスケール族」and its two lead-in sentences are removed.
Pre-edit source `audits/japanese_main_after_step37.tex`.

## Step 39 (Japanese only): Assumption 4.2 displays the scale depth M
Script `audits/scale_depth_display_step39_ja.py`. eps_T^star is defined inline with one sentence on its meaning
(the per-round accuracy at which geometric and statistical errors balance; T eps_T^star is the bound of Theorem 4.5
without the log factor); M is the displayed formula. Pre-edit source `audits/japanese_main_after_step38.tex`.

## Step 40 (Japanese only): eps_m and r_m inline in Assumption 4.2
Script `audits/scale_inline_step40_ja.py`. Pre-edit source `audits/japanese_main_after_step39.tex`.

## Step 41 (Japanese only): packing number in Section 2; M written explicitly
Script `audits/pack_and_depth_step41_ja.py`. The packing number Pack(A,r) is defined in the notation paragraph of
Section 2 (Definition environment removed). Assumption 4.2 displays M = ceil(log2(2/min{1,max{L T^{-1/d},
(L^d sigma^2/T)^{1/(d+2)}}})); eps_T^star and a_T are defined in Appendix C.2. Numbering in 4.2 shifts by one:
Assumption 4.3 (centers), Theorem 4.4, Corollaries 4.5/4.6, Proposition 4.7. Pre-edit source `audits/japanese_main_after_step40.tex`.

## Step 42 (Japanese only): packing number as a formula in Section 2
Script `audits/pack_formula_step42_ja.py`. Pack(A,r) := max{|S| : S ⊆ A, ||x−y|| > r (x,y ∈ S, x ≠ y)}.
Pre-edit source `audits/japanese_main_after_step41.tex`.

## Step 43 (Japanese only): Assumption 4.3 with c = C_Z = 1
Script `audits/centers_constants_step43_ja.py`. Assumption 4.3 is |Z_m| <= Pack(X, r_m) (met by maximal r_m-separated
sets). One sentence states that |Z_m| <= C_Z Pack(X, c r_m) (e.g. cubic grids with c = 1/sqrt d) gives the same
conclusions with constants depending also on c, C_Z. Theorem 4.4 and Corollaries 4.5/4.6 now have constants depending
only on d (C_d). Appendix C.2 adds「中心集合の一般化」: the appendix proves the general form with C_{d,c,C_Z}.
Pre-edit source `audits/japanese_main_after_step42.tex`.

## Step 44 (Japanese only): role of Assumption 4.3
Script `audits/centers_role_step44_ja.py`. The sentence「この条件は、各スケールで更新・計数するセルの数を制御する。」is replaced by
two sentences: the cell count is at most a d-only constant times 1+(L/eps_m)^d (eq:cell-bound), and it enters the
statistical term through the sum of confidence radii and Lambda_T through the union bound. Pre-edit source
`audits/japanese_main_after_step43.tex`.

## Step 45 (Japanese only): sentence after Assumption 4.2
Script `audits/depth_sentence_step45_ja.py`.「この選択により、定理で釣り合わせる幾何スケールと統計スケールが、保持した二進族に含まれる。」→
the depth M guarantees that the scale chosen in the proof of Theorem 4.4 (where geometric and statistical errors balance)
is among eps_0, ..., eps_M. Pre-edit source `audits/japanese_main_after_step44.tex`.

## Step 46 (Japanese only): the algorithm need not choose the balancing scale
Script `audits/scale_free_sentence_step46_ja.py`. After Assumption 4.2:「アルゴリズムはすべてのスケールのセルを同時に用いるので、
釣り合うスケールを事前に選ぶ必要はない。」The last sentence of the proof sketch (「この解析上のスケール選択は…変更しない。」) is removed.
Pre-edit source `audits/japanese_main_after_step45.tex`.

## Step 47 (Japanese only): paragraph after Assumption 4.3 shortened
Script `audits/centers_paragraph_step47_ja.py`. Six sentences → three: role (statistical term, Lambda_T), the maximal
r_m-separated example, pointer to App. C.2 for general constructions. The cell-count formula (eq:cell-bound) and the
log S_M = O(log T) sentence (eq:total-cells) are left to the appendix. Pre-edit source `audits/japanese_main_after_step46.tex`.

## Step 48 (Japanese only): one assumption for the multiscale cell family
Script `audits/merge_scale_assumptions_step48_ja.py`. Assumptions「スケール深さ」and「中心集合の大きさ」are merged into
Assumption 4.2「複数スケールのセル族」(depth M, eps_m, r_m, and |Z_m| <= Pack(X, r_m)); label ass:scale_depth, and
ass:multiscale_cover is gone. The two explanation paragraphs are one paragraph. Theorem 4.3 cites Assumptions 2.1, 2.2, 4.2.
Numbering: Theorem 4.3, Corollaries 4.4/4.5, Proposition 4.6. Pre-edit source `audits/japanese_main_after_step47.tex`.

## Step 49 (Japanese only): Theorem 4.3 statement style
Script `audits/theorem43_style_step49_ja.py`. Theorem 4.3: no box, the sum grouped with parentheses; the sentences on
Lambda_T, on the constant not depending on L, sigma, T, delta, and on where the log factor appears are removed. The
naming of the geometric and statistical terms follows the theorem; the explicit constant (eq:explicit-main-constant)
is noted as not optimized. Appendix: the boxed proposition is unboxed; eight \left[...\right] groupings (not E[.]) and
two bare groupings use parentheses. Pre-edit source `audits/japanese_main_after_step48.tex`.

## Step 50 (Japanese only): Corollary 4.4 with inline conditions
Script `audits/cor44_inline_step50_ja.py`. The covering radius, the grid condition (was eq:grid_compatibility) and the
approximation condition (was eq:approx-rule) are inline; zeta is quantified before t ("ある zeta <= eps_M/4 について、
すべての t >= 2 で"). Appendix references now cite the conditions of Corollary 4.4 in words. Pre-edit source
`audits/japanese_main_after_step49.tex`.

## Step 51 (Japanese only): text after Corollary 4.4
Script `audits/cor44_remarks_step51_ja.py`. The disclaimer (not a bound on the difference between grid and exact runs)
is replaced by two sentences: the per-round error zeta <= eps_M/4 sums to within the order of Theorem 4.3, and a
cubic grid of spacing h needs h <= eps_M/(2 sqrt(d) L), i.e. eps_M^{-d} points, the order of the finest-scale cell count.
The "sufficient, not necessary" sentence after the proof sketch is removed. Pre-edit source `audits/japanese_main_after_step50.tex`.

## Step 52 (Japanese only): Corollary 4.5
Script `audits/cor45_step52_ja.py`. The high-probability bound is inline (eq:positive-noise removed); only the expected
bound (eq:expected-bound) is displayed. The sentence on hidden constants and the "sufficiently large T" threshold moves
into the proof (App. C.7): the geometric term is below the statistical term once T >= (L/sigma)^d. Pre-edit source
`audits/japanese_main_after_step51.tex`.

## Step 53 (Japanese only): proof sketch of Theorem 4.3
Script `audits/thm43_sketch_step53_ja.py`. The sketch moves right after Theorem 4.3 (after the term names) and has four
sentences: the good event and the envelope properties; the two-point inequality of eq (5) loosened by omega_i, so the
packing argument of Theorem 3.1 applies where Delta_t > 2 omega_t (Lemmas C.3, C.4); the cell bound on omega_t and the
sum of confidence radii (Lemmas C.5, C.6); the analysis-only choice of scale. Pre-edit source `audits/japanese_main_after_step52.tex`.

## Step 54 (Japanese only): norm without subscript
Script `audits/norm_macro_step54_ja.py`. \norm{.} now prints ||.|| (no subscript 2), matching the notation of Section 2
and the inline ||x-z|| of Section 4.1 (3 uses in the main text, 37 in the appendix). Pre-edit source
`audits/japanese_main_after_step53.tex`.

## Step 55 (Japanese only): one minimax value V_T(L, sigma) in Section 2
Script `audits/minimax_unified_step55_ja.py`. Section 2 defines V_T(L, sigma) = inf_A sup_f sup_{P_sigma} E[R_T] for sigma >= 0,
where P_sigma is the set of noise processes satisfying Assumption 2.2 (as in Singh 2021), and V_T(L) = V_T(L, 0).
V_T^G is gone: Proposition 4.6 bounds V_T(L, sigma); one sentence after it says the proof uses i.i.d. Gaussian noise,
so the bound holds even for Gaussian noise. Appendix C.10 states the Gaussian model and that it belongs to P_sigma.
E_A in the proof of Proposition 3.2 is now E. Pre-edit source `audits/japanese_main_after_step54.tex`.

## Step 56 (Japanese only): Proposition 4.6 with the general bound inline
Script `audits/prop46_inline_step56_ja.py`. The min{T, LT, ...} bound (was eq:gaussian-lower) is inline; only the bound
for T >= sigma^2 max{L^{-2}, L^d} is displayed. The appendix cites "the first inequality of Proposition 4.6".
Pre-edit source `audits/japanese_main_after_step55.tex`.

## Step 57 (Japanese only): text after Proposition 4.6
Script `audits/prop46_text_step57_ja.py`. The heading「期待累積リグレットの下界」is removed. After the proof pointer:
a proof sketch (Gaussian noise in Assumption 2.2; candidate functions with shifted peaks; KL chain rule and Pinsker;
the bound holds for Gaussian noise alone), then a separate paragraph on the T exponent, the comparison with eq (11),
the (log T)^{1/(d+2)} gap, and Singh (2021). Pre-edit source `audits/japanese_main_after_step56.tex`.

## Step 58 (Japanese only): premise of Proposition 4.6
Script `audits/prop46_premise_step58_ja.py`.「d≥1、L>0、σ>0、整数 T≥1 とする。このとき」→「整数 d,T≥1 と L,σ>0 に対し、」,
so the inline general bound fits on the first line without stretched inter-word spaces. Pre-edit source
`audits/japanese_main_after_step57.tex`.

## Step 59 (Japanese only): Appendix C organized by claim
Script `audits/appendixC_structure_step59_ja.py`. C.1 設定と記法; C.2 定理4.3の証明 (one lead sentence, Lemmas C.1–C.7,
Proposition C.8, proof); C.3 系4.4の証明 (Lemma C.9, proof); C.4 系4.5の証明; C.5 命題4.6の証明. The roadmap subsection
(duplicated the main-text sketch) and the paragraph「期待値上界への適用」(a claim not made in the main text) are removed.
All 20 \step headings and the 3 bold headings in C.1 are removed (paragraph breaks kept); the unused \step macro is
deleted. Main-text proof pointers now point to the subsections. Pre-edit source `audits/japanese_main_after_step58.tex`.

## Step 60 (Japanese only): Appendix C.1
Script `audits/appendixC1_step60_ja.py`. Order: generalized center condition (with the cubic-grid example and the
constants C_{d,c,C_Z}) → good event E_T (bar f_s inline, E_t, E_0) → post-observation error omega_t (nonnegative on
E_T by Lemma C.2) → eps_T^star, a_T and eq:depth-interval (one line). Five displays → two. The disclaimer on cell
means and the "not ub_{t-1}" phrase are removed. b_d is defined in Lemma C.4 (eq:base-constant removed); Proposition
C.8 cites Lemma C.4. Pre-edit source `audits/japanese_main_after_step59.tex`.

## Step 61 (Japanese only): omega_t displayed; Lemma C.1 rewritten
Script `audits/omega_lemmaC1_step61_ja.py`. C.1: omega_t is an unnumbered display; a_T/4 < eps_M <= a_T/2 is inline
(eq:depth-interval removed; the two uses now cite eps_M <= a_T/2). Lemma C.1: one-sentence statement for any policy and
any cell family fixed before the run; proof starts with the trivial sigma = 0 case, keeps the supermartingale /
stopping time / optional stopping / Markov / union bound steps, uses Lambda_n instead of delta^vis_{n,m,z}, and has one
display (eq:visit-tail). Pre-edit source `audits/japanese_main_after_step60.tex`.

## Step 62 (Japanese only): cell mean renamed mu_s(z,m)
Script `audits/cell_mean_symbol_step62_ja.py`. bar f_s(z,m) (mean of f over the observed points in a cell) is now
mu_s(z,m), the target of the sample mean hat mu_s(z,m); 11 occurrences in Appendix C. It no longer resembles the upper
envelope overline f_t(x). Pre-edit source `audits/japanese_main_after_step61.tex`.

## Step 63 (Japanese only): union bound of Lemma C.1 displayed
Script `audits/lemmaC1_union_display_step63_ja.py`. P(E_T^c) <= S_M sum_n 6 delta/(pi^2 n^2 S_M) = delta is an unnumbered
display. Pre-edit source `audits/japanese_main_after_step62.tex`.

## Step 64 (Japanese only): Lemma C.2
Script `audits/lemmaC2_step64_ja.py`. Statement: "under Assumption 2.1, for 0 <= t <= T, f <= ub_t on E_t; regardless of
the good event, ub_t <= ub_{t-1} (t >= 1) and ub_t is L-Lipschitz" (the trivial ub_t <= 1 and eq:validity removed).
Proof: one two-line one-sided chain f(x) <= ... = U_{t,z,m}(x) instead of three displays; "伝播錐" → "伝播上界"; the
redundant "良事象を使わない" removed. Pre-edit source `audits/japanese_main_after_step63.tex`.

## Step 65 (Japanese only): Lemma C.2 restored except two points
Script `audits/lemmaC2_revert_step65_ja.py`. The step-64 rewrite is undone (displays and proof as in step 63); only
"仮定2.1の下で" (instead of "仮定2.1と式(8)、(9)の下で") and the removal of the trivial ub_t <= 1 from eq:validity remain.
Pre-edit source `audits/japanese_main_after_step64.tex`.

## Step 66 (Japanese only): conclusion of Lemma C.1 displayed
Script `audits/lemmaC1_display_step66_ja.py`. P(E_T) >= 1 - delta is an unnumbered display. Pre-edit source
`audits/japanese_main_after_step65.tex`.

## Step 67 (Japanese only): Lemma C.2, range of t and terms
Script `audits/lemmaC2_terms_step67_ja.py`. "0 <= t <= T" for f <= ub_t on E_t and "t >= 1" for monotonicity;
「良事象を使わない」removed from the proof (the statement says 良事象とは無関係に);「伝播錐」→「伝播上界 U_{t,z,m}」.
Pre-edit source `audits/japanese_main_after_step66.tex`.

## Step 68 (Japanese only): Lemma C.3
Script `audits/lemmaC3_step68_ja.py`. The index sets I and B are inline; the sentence「この結果は、包絡線のセルによる具体的な構成を
必要としない。」is removed; the remark on recursive tightening now reads「第3の不等式で、包絡線の時間についての単調性、すなわち過去の包絡線
との最小値を取る更新を使う。」All other displays (the five-line chain, eq:post-past-gap, eq:bad-gap, the three-line step, the
pair inequality with 5L, the packing step) are kept. Pre-edit source `audits/japanese_main_after_step67.tex`.

## Step 69 (Japanese only): Lemma C.3, one line fewer
Script `audits/lemmaC3_line_step69_ja.py`. The line Delta_i <= 2L||x_j - x_i|| is removed from the aligned step (it follows
from the first line). Pre-edit source `audits/japanese_main_after_step68.tex`.

## Step 70 (Japanese only): step 69 undone
Script `audits/lemmaC3_line_restore_step70_ja.py`. Lemma C.3 is again as after step 68 (three-line step kept).
Pre-edit source `audits/japanese_main_after_step69.tex`.

## Step 71 (Japanese only): proof of Lemma C.4
Script `audits/lemmaC4_step71_ja.py`. Reasons added (Lipschitz continuity of Delta; eq (1) for pairs with x*), terms as in
the proof of Theorem 3.1 (「評価点」「解析用の x*」), and the conclusion 2R_T <= 4L + 4 sum_t omega_t displayed.
Pre-edit source `audits/japanese_main_after_step70.tex`.

## Step 72 (Japanese only): leftover paragraph before Lemma C.5 removed
Script `audits/orphan_radius_step72_ja.py`. The former lead-in of the old subsection on confidence radii (the bound
gamma_t <= sigma sqrt(2 Lambda_T/N_t) and a disclaimer that gamma_t need not decrease) is removed; the proof of Lemma C.6
now says "Lambda_t <= Lambda_T (t <= T) から gamma_t <= ...". Pre-edit source `audits/japanese_main_after_step71.tex`.

## Step 73 (Japanese only): Lemma C.5
Script `audits/lemmaC5_step73_ja.py`. Reasons stated: existence of z_t by covering (Section 4.1), Lipschitz continuity
(Assumption 2.1) for mu_t - f(x_t) <= 2Lr_m, and ub_t(x_t) <= U_{t,z_t,m}(x_t) from eq (9) since (z_t,m) is active.
「過去の任意の観測点」→「このセルに入った任意の観測点 x_s（s ≤ t）」;「f(x_t) を引く。」→「両辺から f(x_t) を引けば上界を得る。」
Displays unchanged. Pre-edit source `audits/japanese_main_after_step72.tex`.

## Step 74 (Japanese only): 「保持スケール」 → 「スケール m∈{0,…,M}」
Script `audits/scale_term_step74_ja.py`. Four places in Appendix C (Lemma C.6, the cell count, Proposition C.8, the proof
of Corollary 4.4). Pre-edit source `audits/japanese_main_after_step73.tex`.

## Step 75 (Japanese only): proof of Lemma C.6
Script `audits/lemmaC6_step75_ja.py`. The counts a_z are replaced by the time sets T_z = {t <= T : z_t = z}, which
partition [T]; the k-th time in T_z has N_t(z,m) >= k, so gamma_t(z,m) <= sigma sqrt(2 Lambda_T/k); the chain starts with
sum_t = sum_z sum_{t in T_z}. Pre-edit source `audits/japanese_main_after_step74.tex`.

## Step 76 (Japanese only): Lemma C.7 includes the cell counts
Script `audits/lemmaC7_step76_ja.py`. Statement: Pack([0,1]^d, r) <= 1 + C_d^pack r^{-d} for all r > 0 (the case split
moves to the proof; C_d^pack and K_cov inline), and, under the generalized center condition, eq:cell-bound and
eq:total-cells (previously stated in the text after the lemma). Removed: the paragraph on log S_M = O(log T) (done in
the proof of Corollary 4.5), "この評価には…", "r > sqrt d のとき Pack = 1 であることから". Six displays → four.
Pre-edit source `audits/japanese_main_after_step75.tex`.

## Step 77 (Japanese only): Proposition C.8
Script `audits/propC8_step77_ja.py`. Premise "仮定2.1の下で、r_m = eps_m/(8L) とする" (Assumption 2.2 is not used on E_T;
covering is required in Section 4.1); the two disclaimers (not a single-scale algorithm; no need to exclude t = 1) are
removed; the proof names the last step (8L r_m = eps_m); the bare grouping [4L r_m + 2 gamma] is now parentheses.
A scan of the source found no other bare square-bracket groupings in math. Pre-edit source
`audits/japanese_main_after_step76.tex`.

## Step 78 (Japanese only): proof of Theorem 4.3
Script `audits/thm43_proof_step78_ja.py`. Lead phrases「まず、粗い場合を扱う。」「次に、解析で用いるスケールを選ぶ。」「このスケールで、
近似誤差と統計誤差を評価する。」replace the removed step headings; removed: the term-name reminder,「すなわち、必要なスケールは既に
保持されている。」and「Λ_T を使って M を再定義してはいない。」; the case sigma sqrt(Lambda_T T) > LT now states sigma^2 Lambda_T T >
(LT)^2 ⇒ (stat)^{d+2} > (LT)^{d+2}. Displays unchanged. Pre-edit source `audits/japanese_main_after_step77.tex`.

## Step 79 (Japanese only): general form of eq (10) in the appendix
Script `audits/general_bound_label_step79_ja.py`. Appendix C.1 displays eq:lip-main-general (eq (10) with C_{d,c,C_Z});
the proofs of Theorem 4.3 and Corollaries 4.4/4.5 cite it instead of eq (10), which uses C_d. The proof of Theorem 4.3
ends with "c = C_Z = 1 とすると定理4.3を得る". Pre-edit source `audits/japanese_main_after_step78.tex`.

## Step 80 (Japanese only): Lemma C.9
Script `audits/lemmaC9_step80_ja.py`. Statement: the disclaimer on zeta <= eps_M/4 removed; the second claim holds "under
the conditions of Proposition C.8". Proof: reasons named before the three-line chain; q defined inline with
0 <= q <= Delta <= min{L sqrt d, L||x - x*||}; the d >= 2 and d = 1 paragraphs replaced by one reduction to the proofs of
Lemmas C.3 and C.4 (eq:post-past-gap → eq:approx-corrected, Delta_t → q_t); clipped sentences completed; Lemma C.5 cited.
Pre-edit source `audits/japanese_main_after_step79.tex`.

## Step 81 (Japanese only): proof of Corollary 4.4
Script `audits/cor44_proof_step81_ja.py`. Added: Lemma C.1 holds for any policy, so E_T occurs with probability >= 1 -
delta. Removed: the remark on the first point. The trivial bounds R_T <= T and R_T <= L sqrt(d) T are named as holding for
any selection rule. The cubic-grid paragraph is in full sentences and gives h <= eps_M/(2 sqrt(d) L) as in the main text.
Pre-edit source `audits/japanese_main_after_step80.tex`.

## Step 82 (Japanese only): proof of Corollary 4.5
Script `audits/cor45_proof_step82_ja.py`. First paragraph: ratio → threshold T >= (L/sigma)^d → first claim (five
sentences → three). Removed: the disclaimer on a single event over all T. Second paragraph starts with "アルゴリズムを
delta = T^{-2} で実行する" and cites eq:lip-main-general instead of Theorem 4.3. Pre-edit source
`audits/japanese_main_after_step81.tex`.

## Step 83 (Japanese only): proof of Proposition 4.6
Script `audits/prop46_proof_step83_ja.py`. Removed: "本節では命題4.6を証明する。" (duplicates the subsection title), the
three-sentence overview at the start of the proof (duplicates the main-text sketch), and the three sentences after the
proof. vartheta, k, kappa are defined inline; "二つの環境" → "環境 f_0 と f_j"; the max norm is named where Q_j is
defined. The remark on the KL direction and the attribution to Lattimore and Szepesvári stay. Pre-edit source
`audits/japanese_main_after_step82.tex`.

## Step 84 (Japanese only): Appendix A.1 ordered by the rows of Table 1
Script `audits/appendixA1_step84_ja.py`. Paragraphs follow the table rows (upper/noiseless, upper/noisy, lower/noiseless
with the Malherbe–Vayatis derivation, lower/noisy with Singh). Removed: the lead sentence. alpha is explained "as stated
in the caption of Table 1"; Lambda_T without the long description; Gokcesu & Gokcesu (2022) upper and lower bounds are in
their own rows; Theorem 6 of Gokcesu & Gokcesu (2024) is named for the noiseless d > 1 rate. Since eq (7) lost its last
citation, the definition of the good event in C.1 now cites it. Pre-edit source `audits/japanese_main_after_step83.tex`.

## Step 85 (Japanese only): one Malherbe–Vayatis reference; Appendix A.2
Script `audits/malherbe_A2_step85_ja.py`. bib: the ICML entry and the arXiv entry are merged into one @misc malherbe2017
(arXiv v3, noted as the extended version of the ICML 2017 paper); Section 3.2 and A.1 cite "命題5" (statement and proof).
A.2: title「反復平均PSアルゴリズムとの保証の比較」; "PSアルゴリズム"; alpha' = alpha/d related to Table 1; the two disclaimers become
「両者の違いはホライズン指数ではなく保証の形式にある」;「包絡線の被覆性」→「包絡線が f を上から抑えること（補題C.2）」.
Pre-edit sources `audits/japanese_main_after_step84.tex`, `audits/japanese_bib_after_step84.bib`.

## Step 86 (Japanese only): Appendix A.3 without paragraph headings
Script `audits/appendixA3_step86_ja.py`. The four \paragraph headings are removed; lead sentences are added where the
topic would otherwise be unclear (why the direction matters; the counterexample; asymmetry under adaptive sampling).
Opening: the KL definition and「本稿は同証明を修復しない。」are removed ("記法は節6のとおり"). Observation H → Y (H clashed with
the hypothesis set); Tsybakov's constant nu → c_0 (nu_j are visit counts in Appendix C). Pre-edit source
`audits/japanese_main_after_step85.tex`.

## Step 87 (Japanese only): Section 6 (discussion)
Paragraph 1: the "if this bound holds, the upper bound matches up to log T" sentence is removed (duplicate of paragraph 3);
Singh's bound written with Omega. Paragraph 2: P_0, P_1..P_J and KL are defined before use; both sums use (1/J)sum_j,
so H no longer appears in the main text (A.3 defines it); P_0 is "the distribution of the history" (matches A.3 and
the proof of Prop 4.6);「意図された識別誤りの下界」→「補題8が結論する識別誤りの下界」; the pointer reads「その理由と例」;
the scope sentence (not claiming the conclusion is wrong) is removed per instruction. Paragraph 3: adds why Prop 4.6
avoids the issue (it also bounds KL(P_0||P_j) via E_0 visit counts, but uses Pinsker, and TV is symmetric);
「ミニマックスのオーダー」→「ミニマックス値 V_T(L,sigma) のオーダー」.

## Step 88 (Japanese only): Section 5 (conclusion)
Opening follows the abstract (「PSアルゴリズムとそのノイズあり観測への拡張について」), removing「錐状包絡線最大化」. Noiseless and
noisy results are each split into a result sentence and a consequence sentence, with the theorem/proposition cited right
after each claim; the propagation wording follows the Section 4 opening. The two "より広くは…設計原理へと広げる／基点となる"
sentences are removed (overclaim; HOO/zooming already use cells in the design) and replaced by the verifiable sentence
"both upper bounds are derived by packing in the original input space, without the 1-d path reduction". Open problems:
whether the (log T)^{1/(d+2)} factor is needed (Section 6), approximate computation of the envelope maximizer,
unknown L and sigma, high dimensions.

## Step 89: English synchronized with the Japanese version (Steps 13-88)
The English body (`tmlr_anonymous/main.tex`) was rebuilt as a line-for-line translation of the Japanese Step 88 source
(`audits/en_sync/japanese_source_step88.tex`): eight translators each took one line range (abstract-Section 1, Sections 2-3,
Section 4, Sections 5-6 + Appendix A, Appendix B, C.1-C.4, C.5-proof of Theorem 4.3, C.3-C.5) under the shared rules in
`audits/en_sync/BRIEF.md` (one English line per Japanese line, math/labels/refs copied byte-for-byte, glossary). Each chunk
was checked with `audits/en_sync/check_chunk.py` and reviewed side by side against the Japanese; review fixes: singular
"our noisy lower bound" in the Table 1 caption; Proposition 3.2 ends "holds, where V_T(L) is the minimax value defined in
Section 2"; "except by a constant factor" unified; 時刻 → "round" throughout; envelope recursion sentence; the scale choice in
the proof of Theorem 4.3 ("Consider the two conditions ... and let m be the largest integer"); Lattimore citation after the
KL display in A.3; KL remark in C.5. English preamble: theorem counters within sections, \norm without subscript, unused
\lb/\gu/\gl/\step removed. `bib.bib` copied from the Japanese version (single Malherbe-Vayatis arXiv v3 entry).
Result: no undefined references; all 81 labels receive the same numbers in both languages; numbering audit clean;
English 23 pages, Japanese 20 pages. Pre-sync sources `audits/english_main_before_step89.tex`, `audits/english_bib_before_step89.bib`.

## Step 90 (both languages): source of the adjacent-pair bound in the proof of Theorem 3.1
The sentence credited every adjacent pair to Lemma B.1; it now states the bound for every adjacent pair and then its two
sources: Lemma B.1 for two evaluation points, (gap-cap) for a pair containing x*.

## Step 91 (both languages): 「包絡線最大化」 removed from the introduction
「元の d 次元入力空間で包絡線最大化の累積リグレットを直接数えてはいない」→「…で累積リグレットを直接評価してはいない」
("does not evaluate the cumulative regret directly ..."); 「その包絡線最大化を」→「上側包絡線を最大化するという選択則を」
("its selection rule of maximizing the upper envelope"), matching the contribution paragraph. Not renamed to
「上側信頼限界最大化」: the noiseless envelope is a deterministic bound, and the question in the introduction is precisely
whether this rule can be extended with confidence widths.

## Step 92 (both languages): title uses "Algorithm"
「Piyavskii--Shubert法の…」→「Piyavskii--Shubertアルゴリズムの…」; "…of the Piyavskii--Shubert Method…" → "…Algorithm…" (\title
and pdftitle), matching the naming in the body (Tips 2.8). Tips 2.1 updated.

## Step 93 (both languages): introduction, Section 2, parameter lists, notation
- Intro, second reason: 「同論文」/"the same paper" → explicit \citet{gokcesu2024ps_aaai}; the repeated-averaging construction now
  "uses the spatial information of Lipschitz continuity but, since the envelope ignores the errors of the averages, gives no
  upper confidence bound valid with high probability, and does not share nearby observations".
- Intro question: "(up to a logarithmic factor in the noisy case)" removed.
- Contribution paragraph: two sentences contrasting HOO/zooming (mainly instance-dependent, near-optimality/zooming dimension)
  with this paper's worst-case analysis over a function class in the ambient d, "like Singh (2021)". Checked against the
  sources: HOO and zooming also give worst-case bounds (hence "mainly"); Singh does not state the contrast himself.
- "continuum-armed bandits" kept (standard term: Agrawal 1995, Kleinberg 2004, Auer et al. 2007, Singh 2021).
- Parameter lists written separately in Theorem 4.3, Corollary 4.5, Proposition 4.6 and the proof of Theorem 4.3.
  Proposition 4.6 uses (L^d sigma^2)^{1/(d+2)} (also in (12) and the end of its proof) so that the first line is not
  stretched; English reads "the minimax value satisfies" for the same reason (checked on the rendered pages).
- Section 2: the four \paragraph headings removed; one opening sentence lists the order of the contents.
- Function class \F: \mathcal F_L → \mathrm{Lip}_L (distinct from the filtration \mathcal F_t).
- Subsection 4.1 title → "LiP-UCB" (acronym-only headings are the most common pattern in the surveyed papers).
- Proof sketch of Theorem 4.3: Lemmas C.1 and C.2 cited for the good event and the envelope properties.
Pre-edit sources `audits/japanese_main_after_step92.tex`, `audits/english_main_after_step92.tex`.

## Overleaf package (Step 93 sources)
`overleaf/LiP-UCB_tmlr_submission.zip` (folder `overleaf/LiP-UCB_tmlr_submission/`): main.tex, bib.bib, main.bbl, tmlr.sty,
fancyhdr.sty, latexmkrc (selects LuaLaTeX). Clean builds tested with both LuaLaTeX and pdfLaTeX: 23 pages, no undefined
references. Anonymous (no author names, affiliations or URLs in the source).

## Step 94 (both languages): visual check of every page
All pages of both PDFs were rendered and inspected. Fixes: English title broke "Algo-/rithm" → line break moved before
"Algorithm"; English abstract footnote mark had a preceding space (% added); bibliography titles lost capitals
("piyavskii-shubert", "lipschitz") → proper nouns braced in both bib files; Japanese 「HOO(Bubeck」 → tie before \citep.
Overleaf package rebuilt from these sources (clean LuaLaTeX build: 23 pages, no undefined references).

## Step 95 (Japanese only): thesis front matter and page breaks (Okuda's thesis format)
Following the format of the Kwansei Gakuin School of Engineering thesis used by Okuda (jbook): a separate cover page
(関西学院大学 工学部 / 令和9年2月 / 卒業論文 / title / 情報工学課程 / 37022486 尾崎 勇介 / 指導教員 猪口 明博 教授;
values from the user's documents, editable as \Thesis... macros), then 概要, then 目次 (tmlr.sty disables the TOC; hyperref
restores \addcontentsline). Each section (including appendices) and the references start a new page, with no float above
a section heading (\section wrapper with \clearpage and \suppressfloats[t]; Table 1 is now called right after the
introduction heading; Algorithm 1 placement [!t] → [tb]). Body, section structure, punctuation and citation style unchanged.
26 pages; no undefined references; all pages inspected. Pre-edit source `audits/japanese_main_before_step95_thesis_format.tex`.

## Step 96: arXiv preprint (new submission)
`arxiv_preprint/` is derived from `tmlr_anonymous/` (Step 94): `\usepackage[preprint]{tmlr}` (no "Under review" header;
real authors), author block (Yusuke Ozaki: Kwansei Gakuin University, RIKEN BDR, AGIS; Chong Liu: University at Albany,
SUNY), pdfauthor/pdfsubject, an empty "Acknowledgments" heading before the references (to be filled), stale template
comments removed. No mention of the TMLR submission. Body, appendices and references unchanged.
Build: `sh build_arxiv.sh` (pdfLaTeX, as on arXiv). Package `submission_packages/LiP-UCB_arxiv_v1.zip`
(main.tex, main.bbl, tmlr.sty, fancyhdr.sty); clean pdfLaTeX build from the package gives 23 pages, no undefined
references, same text as the local PDF. Form metadata in `arxiv_preprint/ARXIV_METADATA.md`. All pages inspected.

## Step 97 (arXiv version only): AI-assistance footnote removed
The abstract footnote on the use of OpenAI Codex and Anthropic Claude was removed from `arxiv_preprint/main.tex` at the
authors' request; the TMLR and Japanese versions keep it. Package `submission_packages/LiP-UCB_arxiv_v1.zip` rebuilt;
clean pdfLaTeX build: 23 pages, no undefined references; all pages inspected.

- Step 98 (Japanese thesis version only): chapter-based wording for the bachelor's thesis. References to top-level sections now read 第n章 and references to subsections read n.m節; the opening 本節 of Chapters 2, 3, 4 and 6 became 本章. Headings and table-of-contents entries read 第n章 (付録A in the appendix). 本稿 became 本論文 throughout. An unnumbered 謝辞 (acknowledging Chong Liu) was added after Chapter 6 and listed in the table of contents. 27 pages. Backup: `audits/japanese_main_before_step98_chapters.tex`. The English versions are unchanged.
