# arXiv submission metadata (new submission)

**Title**
Cumulative Regret Analysis of the Piyavskii-Shubert Algorithm in Lipschitz Bandits

**Authors**
Yusuke Ozaki, Chong Liu

**Abstract**
The Piyavskii-Shubert (PS) algorithm is a classical method for optimizing functions with Lipschitz constant $L$, but the order of the cumulative regret that it attains in Lipschitz bandits is not well understood. We analyze the cumulative regret of the PS algorithm and of its extension to noisy observations in the original space of input dimension $d$. In the noiseless setting, we show for every $d$ that the upper bound on the cumulative regret of the PS algorithm matches a lower bound in order. In particular, in one dimension the cumulative regret is at most $2L$ regardless of the horizon $T$. In the noisy setting, we propose Lipschitz Propagation Upper Confidence Bound (LiP-UCB), which propagates confidence intervals estimated from nearby observations across the space through Lipschitz continuity. LiP-UCB shares nearby observations without requiring a fixed number of repetitions at the same point and satisfies a high-probability upper bound on the cumulative regret, and its expected cumulative regret matches, up to a logarithmic factor, the order of the lower bound that we prove under Gaussian noise.

**Primary category**: cs.LG (Machine Learning)
**Cross-lists**: stat.ML (Machine Learning)

**Comments**
23 pages, 1 table

**Files**: `submission_packages/LiP-UCB_arxiv_v1.zip` (main.tex, main.bbl, tmlr.sty, fancyhdr.sty; pdfLaTeX)
