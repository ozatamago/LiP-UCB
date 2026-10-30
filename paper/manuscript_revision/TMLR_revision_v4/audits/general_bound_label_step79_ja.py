"""v4 step 79 (Japanese): the appendix proves the general form of eq (10) with C_{d,c,C_Z}; it is displayed in
Appendix C.1 (eq:lip-main-general) and cited instead of eq (10), which uses C_d.
Every replacement must match exactly once.
"""
import pathlib

P = pathlib.Path(__file__).resolve().parents[1] / "japanese_reference" / "main.tex"
t = P.read_text(encoding="utf-8")


def sub(old, new):
    global t
    assert t.count(old) == 1, (old[:60], t.count(old))
    t = t.replace(old, new)


sub("以下では、定理~\\ref{thm:regret_bound_local_threshold_maintext}の定数 $C_d$ を $d,c,C_{\\mathcal Z}$ のみに依存する定数 $C_{d,c,C_{\\mathcal Z}}$ に置き換えた形を示す。"
    "系~\\ref{cor:finite_grid_maximization}、\\ref{cor:fixed_positive_noise_rate}の定数も同様である。\n",
    "以下では、定理~\\ref{thm:regret_bound_local_threshold_maintext}の主張を、式\\eqref{eq:lip-main}の $C_d$ を $d,c,C_{\\mathcal Z}$ のみに依存する定数 $C_{d,c,C_{\\mathcal Z}}$ に置き換えた\n"
    "\\begin{equation}\n R_T\\le C_{d,c,C_{\\mathcal Z}}\\left(LT^{(d-1)/d}+(L^d\\sigma^2\\Lambda_T)^{1/(d+2)}T^{(d+1)/(d+2)}\\right)\n \\label{eq:lip-main-general}\n\\end{equation}\n"
    "の形で示す。$c=C_{\\mathcal Z}=1$ のときの $C_{d,c,C_{\\mathcal Z}}$ が定理~\\ref{thm:regret_bound_local_threshold_maintext}の $C_d$ である。"
    "系~\\ref{cor:finite_grid_maximization}、\\ref{cor:fixed_positive_noise_rate}の定数も同様である。\n")
sub("$C_{d,c,C_{\\mathcal Z}}\\ge1$ であれば式\\eqref{eq:lip-main}が成立する。", "$C_{d,c,C_{\\mathcal Z}}\\ge1$ であれば式\\eqref{eq:lip-main-general}が成立する。")
sub("と選べば、全ての場合で式\\eqref{eq:lip-main}が成立する。\n良事象の確率を戻して主張を得る。",
    "と選べば、全ての場合で式\\eqref{eq:lip-main-general}が成立する。\n良事象の確率を戻し、$c=C_{\\mathcal Z}=1$ とすると定理~\\ref{thm:regret_bound_local_threshold_maintext}を得る。")
sub("$R_T$ は式\\eqref{eq:lip-main}の右辺の括弧内の量の", "$R_T$ は式\\eqref{eq:lip-main-general}の右辺の括弧内の量の")
sub("定理~\\ref{thm:regret_bound_local_threshold_maintext}の右辺は統計項の $2C_{d,c,C_{\\mathcal Z}}$ 倍以下",
    "式\\eqref{eq:lip-main-general}の右辺は統計項の $2C_{d,c,C_{\\mathcal Z}}$ 倍以下")
P.write_text(t, encoding="utf-8")
print("ok")
