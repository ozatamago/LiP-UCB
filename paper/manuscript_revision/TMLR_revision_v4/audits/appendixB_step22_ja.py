"""v4 step 22 (Japanese): Appendix B has one subsection per main-text result.

B.1 holds Lemmas B.1-B.3 and the proof of Theorem 3.1; B.2 holds the proof of Proposition 3.2.
Unused phantom labels are removed and the main-text pointers refer to the new subsections.
Every replacement must match exactly once.
"""
import pathlib

P = pathlib.Path(__file__).resolve().parents[1] / "japanese_reference" / "main.tex"
t = P.read_text(encoding="utf-8")


def sub(old, new):
    global t
    assert t.count(old) == 1, (old[:60], t.count(old))
    t = t.replace(old, new)


sub("\\subsection{二点間のギャップ評価}\\label{app:proof_inst_regret_2L_d}\n",
    "\\subsection{\\texorpdfstring{定理~\\ref{thm:regret_bound_d_geometric}の証明}{定理3.1の証明}}\\label{app:proof_ps_theorem}\n")
sub("\\phantomsection\\label{v3:proof-ps-pair}\n", "")
sub("\\subsection{ギャップの乗和と累積リグレットの評価}\\label{app:proof_geom_sum_dt_layercake_short}\n\\phantomsection\\label{v3:proof-gap-packing}\n", "")
sub("\\phantomsection\\label{v3:proof-ps-main}\n", "")
sub("\\subsection{既存下界からの導出と乱択を含む直接構成}\n\\phantomsection\\label{v3:proof-literature-lower}\n",
    "\\subsection{\\texorpdfstring{命題~\\ref{v3:cor-minimax}の証明}{命題3.2の証明}}\\label{app:proof_noiseless_lower}\n")
sub("証明は付録~\\ref{v3:proof-ps-main}に示す。", "証明は付録~\\ref{app:proof_ps_theorem}に示す。")
sub("証明は付録~\\ref{v3:proof-literature-lower}に示す。", "証明は付録~\\ref{app:proof_noiseless_lower}に示す。")

P.write_text(t, encoding="utf-8")
print("ok")
