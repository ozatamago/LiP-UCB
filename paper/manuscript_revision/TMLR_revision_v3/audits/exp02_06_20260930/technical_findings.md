# EXP-02–06: technical findings and correction policy

This file records the interpretation of source evidence, not an additional theorem of the manuscript. Run completion and manuscript integration are separate acceptance checks.

## EXP-02
The active E1/E2/S1 Zooming rows all match exact keys for CoverZooming (1,400 / 2,800 / 80 rows). The earlier tree-based Zooming files are historical; they are not selected by these indexes. The two embedded core figures match producer assets byte for byte. Evidence: `zooming_provenance.json`, `core_figure_provenance.json` and the producers' per-run validation manifests.

## EXP-03
1. Flagged: confidence constants and the statement that each method uses its published analytical constants.
2. Previous: HOO used sigma*sqrt(2 log(T)/N); HCT used sqrt(2)*sigma as c. Published truncated HOO uses sqrt(2 log(T)/N); HCT-iid uses c=2/sqrt(1-rho), c1=(rho/(3 nu))^(1/8). StoSOO's general theorem allows its specified k, hmax and delta; its asymptotic corollary should not be invoked for arbitrary defaults. HOO's fixed log(T) is correct for truncated HOO, not itself an error. Its depth stopping rule was one layer too deep in the PyXAB-derived implementation. HCT's library refresh occurred after selecting the point; its epoch formula also differs at powers of two.
3. Correction: separate reference variants retain the published HOO/HCT constants with a conservative 1/2-sub-Gaussian noise bound, valid for all five current models. HOO stops at the published truncation depth. HCT refreshes before traversal, uses its own local observation clock, and chooses its rho-dependent c separately in every POO/GPO learner. Old calibrated variants and results remain available. New run IDs prevent stale reuse. StoSOO and CoverZooming are not changed by this item.

The concentration transfer is explicit: for sigma <= 1/2, 2 exp(-N a^2/(2 sigma^2)) <= 2 exp(-2 N a^2). Thus the bounded-observation concentration estimates used in the iid HOO/HCT proofs still hold. Gaussian rewards are not asserted to be bounded. For HCT's realized-regret martingale, the corresponding conditional sub-Gaussian bound also holds; the experiments report pseudo-regret. This does not convert the simple-regret guarantees of POO/GPO/StoSOO into cumulative-regret guarantees.

Sources: Bubeck et al. (2011), Section 4.3, printed pp.1670–1671, Theorem 8; Azar et al. (2014), Eq.(2), Algorithm 1, Section 3 and supplementary Lemma 3/Theorem 1; Valko et al. (2013), Theorem 1 and Corollaries 1–2.
- https://www.jmlr.org/papers/volume12/bubeck11a/bubeck11a.pdf
- https://proceedings.mlr.press/v32/azar14.pdf
- https://proceedings.mlr.press/v32/azar14-supp.zip
- https://proceedings.mlr.press/v28/valko13.pdf

## EXP-04
1. Flagged: C log(t) versus C log(t+1).
2. Previous: at decision s+1, all three scalar formulas actually use C log(s+1), with s completed observations. GridUCB's total is s; LiP-UCB and HOO use the last receive_reward(s). However, matched HOO only refreshed the selected path, leaving other nodes at older s. The fixed-horizon fast update cannot be used with a growing beta.
3. Correction: make the clock convention explicit. New matched HOO globally refreshes all visited-node scores and propagates B-values before the next choice; a vectorized implementation is tested against a literal full-tree reference. Its depth is also corrected. Repeat tuning and evaluation, selecting C* on the same disjoint tuning blocks as before.

## EXP-05
All inspected resolved LiP-UCB objects, not just input configurations, use random tie selection: E1 1,400; E3 520; E4 400; E5 120; S1 2,256; ablation 30,700; oracle 3,960. See `lip_tie_provenance.json`. The class default first therefore does not affect these results. Random ties include values within 1e-12 of the maximum. In E1 the remaining slack in eps_M/4 - L*rho(G) - 1e-12 is at least 0.000488281249, so this tolerance fits within the stated approximate-oracle condition. Document the tolerance rather than pretending it is exact arithmetic. No LiP-UCB rerun is needed for this item.

## EXP-06
1. Flagged: approximate ties in GridUCB and clipping in GG plug-in.
2. Previous: np.isclose allowed a strictly smaller GridUCB index to defeat the maximizer. GG clips a proposed point to [x_l+epsilon,x_r-epsilon], epsilon=1e-9*(x_r-x_l), and omits intervals of width <=1e-12. The active Japanese v3 manuscript contains no GG numerical comparison, so adding an unrelated GG experiment paragraph there would be misleading.
3. Correction: exact equality defines the maximizer set in a separately versioned GridUCB; affected comparisons must be rerun. Preserve the legacy implementation for reproduction. GG remains unchanged, with its conventions recorded here. Its admission test score > incumbent >= max(endpoint means) mathematically puts an admitted cone intersection strictly inside the interval; the clip is an additional finite-precision interior margin, not a confidence guarantee.

## Reporting references
NeurIPS 2026 reviewer guidelines, Quality and Theory sections: check that claims are supported by appropriate experiments and assumptions, and distinguish theoretical contribution from empirical superiority. Anne E. Greene, *Writing Science in Plain English*, Chapter 5, PDF pp.47–51: keep technical terms consistent and define them for the reader. These are reporting references, not instructions supplied by the papers themselves.

Regression suite after implementation: 255 tests passed, including eight new tests for strict GridUCB maximization, HCT epoch refresh and per-learner rho constants, HOO truncation, and equality of the vectorized matched-HOO traversal with a literal full-tree reference over 1,000 rounds. See `full_tests.log`.
