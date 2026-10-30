"""v4 step 11: numbered items that are never referenced, both languages.

- eq:lower-transfer: unnumbered (equation*).
- eq:grid_compatibility: referenced where the grid condition is used (proof of Corollary 11).
- def:packing_number, def:confidence_log_factor: referenced where the notation is used far
  from its definition (packing lemma, Appendix A.1).
- Remark on exact vs finite-grid maximization (Section 4): unnumbered paragraph.
- Remark on realizing the cover constants (Appendix C): deleted; Section 4.1 already states it.
Every replacement must match exactly once.
"""
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]

COMMON_LOWER = ("\\begin{equation}\n R_T=\\sum_{t=1}^{T}\\Delta_t\\ge T\\min_{t\\le T}\\Delta_t\n =T s_T^{\\mathrm{best}}.\n \\label{eq:lower-transfer}\n\\end{equation}",
                "\\begin{equation*}\n R_T=\\sum_{t=1}^{T}\\Delta_t\\ge T\\min_{t\\le T}\\Delta_t\n =T s_T^{\\mathrm{best}}.\n\\end{equation*}")

JA = [
    COMMON_LOWER,
    ("従って格子条件は $Lh\\sqrt d\\le\\eps_M/2$ と同値である。",
     "従って格子条件\\eqref{eq:grid_compatibility}は $Lh\\sqrt d\\le\\eps_M/2$ と同値である。"),
    ("\\step{格子条件の下で主次数に吸収する。}\n$\\zeta\\le\\eps_M/4$ と\\eqref{eq:depth-interval}より",
     "\\step{格子条件の下で主次数に吸収する。}\n格子では式\\eqref{eq:grid_compatibility}から $\\zeta=L\\rho(\\mathcal G)\\le\\eps_M/4$ であり、一般の選択則でも $\\zeta\\le\\eps_M/4$ を仮定する。これと\\eqref{eq:depth-interval}より"),
    ("\\begin{lemma}[単位立方体の充填数]\n\\label{lem:cube_packing_bound}\n",
     "\\begin{lemma}[単位立方体の充填数]\n\\label{lem:cube_packing_bound}\n定義~\\ref{def:packing_number}の充填数について、\n"),
    ("一般の高確率上界では $\\log T$ の位置に $\\Lambda_T$ が入り、",
     "一般の高確率上界では $\\log T$ の位置に定義~\\ref{def:confidence_log_factor}の $\\Lambda_T$ が入り、"),
    ("\\begin{remark}[厳密な最大化と有限格子上の最大化]\n", "\\paragraph{厳密な最大化と有限格子上の最大化}\n"),
    ("所定の被覆半径の下で連続領域版と同じ次数を保証する。\n\\end{remark}\n", "所定の被覆半径の下で連続領域版と同じ次数を保証する。\n"),
    ("\\begin{remark}[被覆定数の一つの実現方法]\n各スケールの中心を極大 $r_m$-分離集合として選ぶと、中心の $r_m$-球は $\\X$ を被覆し、仮定~\\ref{ass:multiscale_cover}を $c=C_{\\mathcal Z}=1$ で満たす。\nこの構成は被覆の存在例の一つである。\n\\end{remark}\n\n", ""),
]

EN = [
    COMMON_LOWER,
    ("The grid condition is therefore equivalent to $Lh\\sqrt d\\le\\eps_M/2$.",
     "The grid condition \\eqref{eq:grid_compatibility} is therefore equivalent to $Lh\\sqrt d\\le\\eps_M/2$."),
    ("\\step{Absorption into the leading order under the grid condition.}\nBy $\\zeta\\le\\eps_M/4$ and \\eqref{eq:depth-interval},",
     "\\step{Absorption into the leading order under the grid condition.}\nFor the grid, \\eqref{eq:grid_compatibility} gives $\\zeta=L\\rho(\\mathcal G)\\le\\eps_M/4$, and for a general selection rule we assume $\\zeta\\le\\eps_M/4$. By this and \\eqref{eq:depth-interval},"),
    ("\\begin{lemma}[Packing number of the unit cube]\n\\label{lem:cube_packing_bound}\nLet\n",
     "\\begin{lemma}[Packing number of the unit cube]\n\\label{lem:cube_packing_bound}\nFor the packing number of Definition~\\ref{def:packing_number}, let\n"),
    ("In the general high-probability bound, $\\Lambda_T$ takes the place of $\\log T$,",
     "In the general high-probability bound, $\\Lambda_T$ of Definition~\\ref{def:confidence_log_factor} takes the place of $\\log T$,"),
    ("\\begin{remark}[Exact and finite-grid maximization]\n", "\\paragraph{Exact and finite-grid maximization.}\n"),
    ("guarantees the same order as the continuous-domain version under the prescribed covering radius.\n\\end{remark}\n",
     "guarantees the same order as the continuous-domain version under the prescribed covering radius.\n"),
    ("\\begin{remark}[One way to realize the cover constants]\nIf the centers at each scale form a maximal $r_m$-separated set, then their $r_m$-balls cover $\\X$, and Assumption~\\ref{ass:multiscale_cover} holds with $c=C_{\\mathcal Z}=1$.\nThis construction is one example of a cover.\n\\end{remark}\n\n", ""),
]

for d, edits in (("japanese_reference", JA), ("tmlr_anonymous", EN)):
    p = ROOT / d / "main.tex"
    t = p.read_text(encoding="utf-8")
    for old, new in edits:
        assert t.count(old) == 1, (d, old[:60], t.count(old))
        t = t.replace(old, new)
    p.write_text(t, encoding="utf-8")
print("ok")
