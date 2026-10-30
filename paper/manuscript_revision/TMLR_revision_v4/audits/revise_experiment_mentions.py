"""v4 step 2: revise prose that referred to the removed experiments and figures.

Each (old, new) pair must occur exactly once; an empty `new` deletes the text.
Run once, after remove_experiments.py.
"""
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]

EN = [
    # Abstract: method sentence that announced numerical experiments.
    ("We then evaluate the cumulative regret of these methods by theoretical analysis and numerical experiments.\n", ""),
    # LLM-use footnote: no code or experimental reporting remains in the paper.
    ("to assist with drafting and editing the manuscript, developing code, and checking the mathematical exposition and experimental reporting.",
     "to assist with drafting and editing the manuscript and checking the mathematical exposition."),
    # Introduction: contribution item on the experiments.
    (r"\item In numerical experiments on seven synthetic problems", None),
    # Section 3: pointer to numerical runs of PS.
    (r"Appendix~\ref{par:noiseless-ps-2L} illustrates,", None),
    # Section 5: pointer to the visualization.
    (r"Appendix~\ref{app:lipucb_self_correction} visualizes", None),
    # Section 5: remark on maximization.
    ("\\begin{remark}[Theoretical maximization and experimental discretization]",
     "\\begin{remark}[Exact and finite-grid maximization]"),
    ("The experiments in Section~\\ref{sec:experiments} instead maximize \\(\\overline f_t\\) over the finite grid of Appendix~\\ref{app:experimental_implementation_details}.",
     "In computation, \\(\\overline f_t\\) can instead be maximized over a finite grid."),
    (r"Appendix~\ref{app:grid} examines the effect of this grid on the experiments.", None),
    (r"The grid used in the experiments satisfies this condition", None),
    # Conclusion: paragraph on the experiments.
    (r"The numerical experiments matched these guarantees", None),
    # Appendix A.2: pointer to the removed PS figure.
    (r"Figure~\ref{fig:ps_1d} gives a one-dimensional example.", None),
    # Appendix A.3.6: interpretation without the single-run figure.
    ("Figure~\\ref{fig:gg_plugin_fixation_four_frames} shows that, even with the calibration \\(K=465\\) of Theorem~7, the candidate set can become empty after seven evaluated locations in a single finite-sample realization.\n"
     "A single run cannot refute an expected cumulative regret upper bound.",
     "Under the update rule of Algorithm~1, the sequence of events in Appendix~\\ref{app:irreversibility_empirical_mean_ps} can empty the candidate set in a finite-sample realization, even with the calibration of \\(K\\) in Theorem~7.\n"
     "Such a realization alone cannot refute an expected cumulative regret upper bound."),
    (r"A numerical comparison of cumulative regret is given in Appendix~\ref{par:gg-comparison}", None),
    # Appendix C.1 and C.2: symbols defined only in the experimental appendices.
    (r"We do not claim that the numerical shape index $d_{\mathrm{near}}$", None),
    (r"It is a different symbol from the maximization error $e_t$", None),
    # Appendix C: remark on cover constants.
    ("This construction is an example of a cover; it does not mean that the same constants automatically apply to the finite grid centers used in the experiments.",
     "This construction is one example of a cover."),
    # Appendix C.9: remark on the implemented grid.
    ("\\begin{remark}[Correspondence between the implemented grid and the incremental update]\n"
     "\\label{rem:grid_instantiation}\n"
     "The implementation in this paper uses a grid with $Lh\\sqrt d\\le\\eps_M/4$, so $\\rho(\\mathcal G)\\le\\eps_M/(8L)$, and the condition of Corollary~\\ref{cor:finite_grid_maximization} holds with a factor-of-two margin.\n"
     "\n"
     "Moreover, the procedure",
     "\\begin{remark}[Incremental update of the envelopes]\n"
     "\\label{rem:grid_instantiation}\n"
     "The procedure"),
]

JA = [
    ("さらに、理論解析と数値実験により、これらの方法の累積リグレットを評価する。\n", ""),
    ("原稿の作成・推敲、コード開発、および数学的記述と実験報告の点検に、",
     "原稿の作成・推敲および数学的記述の点検に、"),
    (r"\item 七つの合成問題と五つの観測モデルを用いた数値実験で", None),
    (r"$d=1$ の上界 $2L$ が $T$ に依存しないことは、連続領域上でPSを厳密に最大化した実行によって", None),
    (r"付録~\ref{app:lipucb_self_correction}に、代表的な実行における", None),
    ("\\begin{remark}[理論上の最大化と実験上の離散化]",
     "\\begin{remark}[厳密な最大化と有限格子上の最大化]"),
    ("一方、節~\\ref{sec:experiments}の実験では、付録~\\ref{app:experimental_implementation_details}の有限格子上で\\(\\overline f_t\\)を最大化する。",
     "計算上は、\\(\\overline f_t\\)を有限格子上で最大化することもできる。"),
    (r"この格子が実験に与える影響は、付録~\ref{app:grid}で調べる。", None),
    (r"実験の格子はこの条件を2倍の余裕で満たす", None),
    (r"数値実験はこれらの保証に三つの形で対応した。", None),
    (r"図~\ref{fig:ps_1d}に1次元の例を示す。", None),
    ("図~\\ref{fig:gg_plugin_fixation_four_frames}は、定理~7の較正\\(K=465\\)を用いても、単一の有限標本実現では7地点の評価後に候補集合が空になり得ることを示す。\n"
     "単一の実行から期待累積リグレット上界を反証することはできない。",
     "Algorithm~1の更新規則の下では、定理~7の\\(K\\)の較正を用いても、付録~\\ref{app:irreversibility_empirical_mean_ps}の連鎖によって、有限標本の実現で候補集合が空になり得る。\n"
     "このような実現だけから期待累積リグレット上界を反証することはできない。"),
    (r"累積リグレットの数値比較は付録~\ref{par:gg-comparison}に示すが", None),
    (r"付録~\ref{app:experimental_implementation_details}の数値的な形状指標 $d_{\mathrm{near}}$", None),
    (r"付録~\ref{app:grid}の最大化誤差 $e_t$ とは別の記号である。", None),
    ("この構成は被覆の存在例であり、実験で使う有限の格子中心に同じ定数が自動的に適用されるという意味ではない。",
     "この構成は被覆の存在例の一つである。"),
    ("\\begin{remark}[実装の格子と増分更新の対応]\n"
     "\\label{rem:grid_instantiation}\n"
     "本論文の実装は、$Lh\\sqrt d\\le\\eps_M/4$ を満たす格子を用いるので\n"
     "$\\rho(\\mathcal G)\\le\\eps_M/(8L)$ であり、系~\\ref{cor:finite_grid_maximization}の条件を2倍の余裕で満たす。\n"
     "\n"
     "また、観測を含むセルだけを",
     "\\begin{remark}[包絡線の増分更新]\n"
     "\\label{rem:grid_instantiation}\n"
     "観測を含むセルだけを"),
]


def apply(path, edits):
    text = path.read_text(encoding="utf-8")
    for old, new in edits:
        if new is None:
            # Delete the whole line that starts with (or contains) `old`,
            # together with one following blank line if the line is a paragraph.
            lines = text.split("\n")
            hits = [i for i, l in enumerate(lines) if old in l]
            assert len(hits) == 1, (path, old, len(hits))
            i = hits[0]
            drop = 2 if (i + 1 < len(lines) and lines[i + 1] == "" and i > 0 and lines[i - 1] == "") else 1
            del lines[i:i + drop]
            text = "\n".join(lines)
        else:
            assert text.count(old) == 1, (path, old[:60], text.count(old))
            text = text.replace(old, new)
    path.write_text(text, encoding="utf-8")


apply(ROOT / "tmlr_anonymous/main.tex", EN)
apply(ROOT / "japanese_reference/main.tex", JA)
print("ok")
