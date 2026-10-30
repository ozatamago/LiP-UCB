"""Bring the English source in line with the Japanese steps 5-8.

Step 5: shorter introduction (approach paragraph, three contribution items, no
        "Technically, ..." paragraph).
Step 6: appendix compaction (same approved items as the Japanese source).
Step 7: acknowledgments -- the anonymous English source has none.
Step 8: App. A.2 reduced to the comparison of guarantees.
Also fixes the wording of the second contribution item in the Japanese source.
Every edit must match exactly once. Run once, after step 8.
"""
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]
P = ROOT / "tmlr_anonymous" / "main.tex"
t = P.read_text(encoding="utf-8")


def cut(start, end, new=""):
    global t
    assert t.count(start) == 1, ("start", start[:70], t.count(start))
    i = t.index(start)
    j = t.index(end, i + len(start))
    t = t[:i] + new + t[j:]


def sub(old, new):
    global t
    assert t.count(old) == 1, (old[:70], t.count(old))
    t = t.replace(old, new)


# ------------------------------------------------------------------ step 5
INTRO = r"""Answering this question requires two properties.
First, the cumulative regret of the noiseless PS policy must be bounded from above by the geometry of the original $d$-dimensional space alone, without a reduction to a one-dimensional path, and this upper bound must have a rate that matches a lower bound for adaptive randomized policies.
Second, under noise, the upper envelope obtained by propagating confidence intervals from nearby observations through the Lipschitz condition must be valid with high probability, and the cumulative regret of maximizing it must be bounded through the same geometry as in the noiseless setting.
If the first property holds, the cumulative regret of the PS policy matches the order of the noiseless lower bound; if the second holds, the same geometric analysis extends to a noisy policy that shares observations spatially without evaluating the same point repeatedly.
Throughout this paper, the Lipschitz constant $L$ is known, and in the noisy setting the sub-Gaussian parameter $\sigma$ is also known.
Estimating an unknown $L$ is a separate research problem~\citep{wang2020practical_lipschitz}, and we do not address it.

The noiseless upper bound follows from an inequality, derived from the PS selection rule, that bounds the sum of the optimality gaps of two evaluated points by their distance, combined with a packing argument.
The lower bound bounds by volume the probability that an evaluated point hits a local peak whose center is chosen uniformly at random.
In the noisy setting, we construct Lipschitz Propagation Upper Confidence Bound (LiP-UCB), which propagates the confidence intervals of cells at several levels of coarseness (scales) across the input space as Lipschitz cones and queries a maximizer of the tightened envelope; through the gap that remains between the envelope and the true value after an evaluation (the post-observation error), we split the cumulative regret into a geometric term and a statistical term.
The noisy lower bound compares visit counts among candidate functions that differ only in the location of a bump.

The contribution of this paper is to bound, in the original $d$-dimensional input space, the cumulative regret of policies built on the basic principle of the PS method, maximizing the upper envelope, and to show that these upper bounds match the order of lower bounds: up to constants without noise, and up to a logarithmic factor with noise. Specifically:
\begin{itemize}
\item In the noiseless setting, we show that the PS policy satisfies $R_T\le2L$ for $d=1$ and $R_T\le3\sqrt d\,LT^{(d-1)/d}$ for $d\ge2$, for any initial point and any choice among several maximizers of the envelope (Theorem~\ref{thm:regret_bound_d_geometric}). The bound for $d=1$ does not depend on the horizon $T$ and improves the logarithmic upper bound of \citet{gokcesu2024ps_aaai}. Together with a lower bound for adaptive randomized policies (Proposition~\ref{v3:cor-minimax}), we show that, for the Lipschitz class with range $[0,1]$, this upper bound cannot be improved beyond constants independent of $d$.
\item In the noisy setting, we show that, with probability at least $1-\delta$, the cumulative regret of LiP-UCB is bounded by a geometric term of the same order as in the noiseless setting plus a statistical term, and that the logarithmic factor appears only in the statistical term (Theorem~\ref{thm:regret_bound_local_threshold_maintext}). The expected-regret version with $\delta=T^{-2}$ is $O\bigl((L^d\sigma^2\log T)^{1/(d+2)}T^{(d+1)/(d+2)}\bigr)$ for fixed $d,L,\sigma$ (Corollary~\ref{cor:fixed_positive_noise_rate}). Maximizing the envelope over a sufficiently fine finite grid preserves the same order (Corollary~\ref{cor:finite_grid_maximization}).
\item We prove a lower bound on the expected cumulative regret under Gaussian noise (Proposition~\ref{prop:gaussian_lower_bound}). For $T\ge\sigma^2\max\{L^{-2},L^d\}$ it is $\Omega\bigl((L^d\sigma^2)^{1/(d+2)}T^{(d+1)/(d+2)}\bigr)$, and it differs from the expected-regret upper bound of LiP-UCB only by the factor $(\log T)^{1/(d+2)}$. We also point out that the Fano-type lemma used in the proof of an existing lower bound with this logarithmic factor~\citep[Theorem~9]{pmlr-v130-singh21a} reverses the direction of the KL divergence relative to the theorem it cites (Section~\ref{sec:discussion}).
\end{itemize}
The next section states the problem setting, Section~\ref{sec:noiseless_ps_policy} analyzes the noiseless PS policy, and Section~\ref{sec:noisy_ps_ucb_interval_tightening} analyzes LiP-UCB.
Table~\ref{tab:regret_comparison_combined} summarizes the upper and lower bounds of related work and of this work. Appendix~\ref{app:table_assumptions} and the subsequent appendices give the assumptions behind the comparison and the details of existing methods, and the appendices contain all proofs. Section~\ref{sec:discussion}, after the conclusion, examines the proof of the existing noisy lower bound.

"""
cut("Answering this question requires two properties.", "\\section{Problem Setting}", INTRO)

# ------------------------------------------------------------------ step 6 + 8: Appendix A
A1 = r"""\subsection{Assumptions behind the Comparison in Table~\ref{tab:regret_comparison_combined}}
\label{app:table_assumptions}

This subsection states the assumptions behind the entries of Table~\ref{tab:regret_comparison_combined}.

In the upper bound of \citet{gokcesu2024ps_aaai}, $\alpha$ denotes the H\"older exponent, with $0<\alpha\le1$.
We attribute to that paper a noisy rate for $d>1$.
This rate follows from applying Theorem~7 to the noiseless exponent $\alpha/d$ of Theorem~6 of that paper; the paper does not state it as a separate multidimensional noisy theorem.
Its noisy upper bound is an expected-regret bound that assumes repeated averaging under i.i.d.\ Gaussian noise; Appendix~\ref{app:comparison_repeated_sampling_ps} compares it with our guarantee.

The upper bounds for metric bandits in the $d'$ column \citep{bubeck2011xarmed,kleinberg2019metric} and the noisy lower bounds concern expected regret.
The noisy entry for this paper shows the statistical term of the expected-regret version with $\delta=T^{-2}$ (Corollary~\ref{cor:fixed_positive_noise_rate}).
In the general high-probability bound, $\Lambda_T$ takes the place of $\log T$, and the bound contains, in addition, a geometric term $O_d(LT^{(d-1)/d})$.

We compare our noiseless upper and lower bounds in the range $0<L\le T^{1/d}/\sqrt d$ of Proposition~\ref{v3:cor-minimax}.
The noiseless upper and lower bounds that we attribute to \citet{gokcesu2022minimax} for $d>1$ are the cumulative forms obtained by multiplying by $T$ the bounds $O(L\sqrt d\,T^{-1/d})$ and $\Omega(L\sqrt d\,T^{-1/d})$ that the paper states for the average regret $r_T=R_T/T$.
The upper bound concerns a non-adaptive method that generates query points by a prescribed rule and does not build a PS-type envelope.
The lower bound gives, by a covering-radius argument for real-valued Lipschitz functions, the asymptotic order for fixed $L$; it does not treat the expectation over randomized policies, the saturation $\min\{T,\cdot\}$ caused by the range constraint, or the constants.

\citet[Theorem~9]{pmlr-v130-singh21a} gives the order $T^{(d+1)/(d+2)}(\eta^2\log(T/\eta^2))^{1/(d+2)}$ of the expected cumulative regret under sub-Gaussian noise with variance proxy $\eta^2$. The theorem concerns a class with a fixed radius of the Lipschitz seminorm and does not make the dependence on $L$ explicit, so the table omits $L$ in these entries. Our examination of the proof of that theorem is given in Appendix~\ref{app:singh_lower_bound_proof}.

"""
cut("\\subsection{Assumptions behind the Comparison in Table~\\ref{tab:regret_comparison_combined}}",
    "\\subsection{The Noiseless Piyavskii--Shubert Method}", A1)

A2 = r"""\subsection{Comparison of Guarantees with the Repeated-Averaging Piyavskii--Shubert Method}
\label{app:comparison_repeated_sampling_ps}

\citet[Theorem~7]{gokcesu2024ps_aaai} give an expected cumulative regret bound for a construction that observes each candidate point $K$ times and passes the empirical mean to the Piyavskii--Shubert method as a noiseless function value.
When the noiseless regret is $\widetilde O(T^{1-\alpha})$ with $0\le\alpha\le1$ and the observation noise is i.i.d.\ Gaussian with unknown mean and variance, that theorem gives $\mathbb E[R_T]\le\widetilde O(T^{(1+\alpha)/(1+2\alpha)})$ for $K=\lceil T^{2\alpha/(1+2\alpha)}\rceil$.
For a one-dimensional Lipschitz problem, $\alpha=1$, so $K=\lceil T^{2/3}\rceil$ and $\mathbb E[R_T]=\widetilde O(T^{2/3})$; this has the same horizon exponent as the expected cumulative regret of LiP-UCB given by Corollary~\ref{cor:fixed_positive_noise_rate} with $\delta=T^{-2}$.
We therefore do not claim a better horizon exponent than that paper.
The difference lies in the form of the guarantees. That paper bounds the expected regret under i.i.d.\ Gaussian noise, whereas this paper guarantees the coverage of the envelope and the regret bound with probability at least $1-\delta$ under conditionally sub-Gaussian noise.
We do not claim superiority across settings with different assumptions.

"""
cut("\\subsection{The Noiseless Piyavskii--Shubert Method}", "\\subsection{On the Existing Proof of the Noisy Lower Bound}", A2)

cut("Among the noisy lower bounds in Table~\\ref{tab:regret_comparison_combined}, the entries of \\citet{pmlr-v130-singh21a} rest on Theorem~9 of that paper.",
    "\\paragraph{Direction of the KL divergence.}",
    "This subsection gives the details of the observation in Section~\\ref{sec:discussion}.\n"
    "It examines the direction of the KL divergence $\\kl(P\\|Q)=\\int\\log(dP/dQ)\\,dP$ in the Fano-type lemma used in the proof of \\citet[Theorem~9]{pmlr-v130-singh21a}.\n"
    "We do not repair the proof.\n\n")
cut("\\paragraph{Summary.}", "\\section{Proofs for the Noiseless Analysis}")

# Pointers to A.2 in the main text.
sub("\nAppendix~\\ref{app:noiseless_ps_method} gives a one-dimensional example and the relation to the classical methods.", "")
sub(" Appendix~\\ref{app:comparison_repeated_sampling_ps} discusses the difference between the expected-value guarantee of that work and the high-probability guarantee of this paper, and the stability of the sequence of candidate updates based on empirical means.",
    " Appendix~\\ref{app:comparison_repeated_sampling_ps} compares the expected-value guarantee of that work with the high-probability guarantee of this paper.")

# ------------------------------------------------------------------ Appendix B
sub("\\begin{lemma}[Two-point gap bounds and the nearest-neighbor bound]", "\\begin{lemma}[Two-point gap bounds]")
B1 = r"""\begin{proof}
Fix $1\le i<j\le T$. Immediately before $x_j$ is selected, the envelope contains the $i$th evaluation, so the optimism of \eqref{eq:ps_proxy_noiseless} and the selection rule give
\begin{equation*}
 f^\star\le\hat f_{j-1}(x^\star)\le\hat f_{j-1}(x_j)\le f(x_i)+L\norm{x_j-x_i},
\end{equation*}
that is, $\Delta_i\le L\norm{x_j-x_i}$.
By the Lipschitz property, $\Delta_j\le\Delta_i+|f(x_i)-f(x_j)|\le\Delta_i+L\norm{x_j-x_i}\le2L\norm{x_j-x_i}$,
and furthermore $\Delta_i+\Delta_j\le2\Delta_i+L\norm{x_j-x_i}\le3L\norm{x_j-x_i}$.
The last inequality is symmetric in the two points, so it can be used regardless of the order of the two times.
\end{proof}

"""
cut("\\begin{proof}\nFix any $1\\le i<j\\le T$. Immediately before $x_j$ is selected", "\\noindent\\textbf{Repeated points.}", B1)
cut("\\subsection{Packing Bound for Rounds with a Large Nearest-Neighbor Distance}", "\\subsection{Power Sums of the Gaps and the Cumulative Regret}")
cut("\\begin{proposition}[Nearest-neighbor distance sum of an arbitrary point sequence]",
    "\\subsection{Derivation from an Existing Lower Bound and a Direct Construction with Randomization}")
sub("This argument also applies to $T=1$; more directly, $R_1\\le L$.\nAll inequalities hold for a single fixed function and a single realized sequence of evaluation points.\n", "")
cut("\\noindent\\textbf{A sum that we do not use.}", "\\section{Proofs for the Noisy Analysis}")

# ------------------------------------------------------------------ Appendix C
C1 = r"""\subsection{Roadmap of the Proof}
\label{app:noisy_roadmap}
The proof follows the proof outline in Section~\ref{sec:noisy_regret_analysis}.
Lemma~\ref{lem:clean_event_probability} bounds the probability of the good event $\mathcal E_T$, and the properties of the envelopes on that event (Lemma~\ref{lem:validity_interval_tightening}) and the selection rule give
\begin{equation*}
 R_T\le b_dLT^{(d-1)/d}+2\sum_{t=1}^{T}\omega_t
\end{equation*}
(Lemmas~\ref{v3:lem-post-reduction} and~\ref{v3:lem-post-one}; $b_d$ and $\omega_t$ are defined in Appendix~\ref{app:noisy_setup}).
We bound the sum of the post-observation errors at an arbitrary retained scale by the cell radii and the confidence radii (Lemmas~\ref{v3:lem-post-cell} and~\ref{v3:lem-radius-sum}, Proposition~\ref{v3:prop-single-scale}), substitute the packing bound on the number of cells (Lemma~\ref{lem:cube_packing_bound}), and choose the scale in the analysis.

"""
cut("\\subsection{Roadmap of the Proof}", "\\subsection{Setup and Notation}", C1)
cut("\\step{The case of noise bound zero.}", "\\step{Conversion to round times and union bound.}",
    "\\step{The case of noise bound zero.}\n"
    "If $\\sigma=0$, then Assumption~\\ref{ass:conditional_subgaussian_noise} and the conditional Jensen inequality give $\\eta_t=0$ almost surely, so the failure probability in \\eqref{eq:visit-tail} is $0$.\n\n")
C4 = r"""\begin{proof}
By \eqref{eq:post-past-gap} and $\Delta_j\le\Delta_i+L|x_j-x_i|$, for $i<j$,
\begin{equation}
 \Delta_i+\Delta_j\le2\omega_i+3L|x_i-x_j|.
 \label{eq:post-pair-one}
\end{equation}
As in the proof of Theorem~\ref{thm:regret_bound_d_geometric}, we arrange the actual evaluation points and the maximizer $x^\star$, added for the analysis, in coordinate order and sum over adjacent pairs.
For two adjacent actual evaluation points we use \eqref{eq:post-pair-one}; if one of the two is the maximizer, no error term is needed.
Each actual evaluation point belongs to at most two adjacent pairs, and $2\omega_t$ is counted only when that point is the earlier-evaluated one of the pair, so the error terms sum to at most $4\sum_t\omega_t$.
Hence the inequality $2R_T\le4L$ of that proof becomes $2R_T\le4L+4\sum_t\omega_t$, and dividing both sides by $2$ gives the claim.
\end{proof}
"""
i = t.index("\\begin{lemma}[Improved coefficient in one dimension]")
j = t.index("\\begin{proof}", i)
k = t.index("\\end{proof}\n", j) + len("\\end{proof}\n")
t = t[:j] + C4 + t[k:]
sub("This derivation concerns a single run with approximate maximization as a whole.\nIt does not add $T\\zeta$ to the loss of a separate run with exact maximization.\n", "")
cut("\\begin{remark}[Incremental update of the envelopes]", "\\noindent\\textbf{Application to the expected-regret bound.}")

P.write_text(t, encoding="utf-8")

# ------------------------------------------------------------------ Japanese wording fix
J = ROOT / "japanese_reference" / "main.tex"
j_t = J.read_text(encoding="utf-8")
old = "LiP-UCBの累積リグレットが、少なくとも $1-\\delta$ の確率で、ノイズなしと同じ次数の幾何項と、対数因子を統計項にだけ含む項の和で抑えられることを示す"
new = "LiP-UCBの累積リグレットが、少なくとも $1-\\delta$ の確率で、ノイズなしと同じ次数の幾何項と統計項の和で抑えられ、対数因子は統計項にだけ現れることを示す"
assert j_t.count(old) == 1
J.write_text(j_t.replace(old, new), encoding="utf-8")
print("ok")
