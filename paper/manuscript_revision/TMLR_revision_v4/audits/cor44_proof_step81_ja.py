"""v4 step 81 (Japanese): proof of Corollary 4.4: the probability of the good event is stated (Lemma C.1 holds for any
policy); the remark on the first point is removed; the trivial bounds are named; the cubic-grid paragraph is written
in full sentences and matches the main text (h <= eps_M/(2 sqrt d L)).
Every replacement must match exactly once.
"""
import pathlib

P = pathlib.Path(__file__).resolve().parents[1] / "japanese_reference" / "main.tex"
t = P.read_text(encoding="utf-8")


def sub(old, new):
    global t
    assert t.count(old) == 1, (old[:60], t.count(old))
    t = t.replace(old, new)


sub("\\begin{proof}[系~\\ref{cor:finite_grid_maximization}の証明]\n任意の $t\\ge2$ について\n",
    "\\begin{proof}[系~\\ref{cor:finite_grid_maximization}の証明]\n"
    "補題~\\ref{lem:clean_event_probability}は任意の方策について成り立つので、確率 $1-\\delta$ 以上で $\\mathcal E_T$ が起こる。以下ではその上で評価する。\n"
    "任意の $t\\ge2$ について\n")
sub("よって $\\zeta=L\\rho(\\mathcal G)$ とすれば補題~\\ref{v3:lem-approx}を適用できる。\n初回点は任意でよい。$\\ub_0\\equiv1$ なので初回の最大化誤差は0である。\n",
    "よって $\\zeta=L\\rho(\\mathcal G)$ とすれば補題~\\ref{v3:lem-approx}を適用できる。\n")
sub("式\\eqref{eq:approx-scale}の最初の3項には定理~\\ref{thm:regret_bound_local_threshold_maintext}のスケール選択と場合分けを使える。\n自明な上界を用いる場合も選択則に依存しない。\n",
    "式\\eqref{eq:approx-scale}の最初の3項には定理~\\ref{thm:regret_bound_local_threshold_maintext}のスケール選択と場合分けを使え、"
    "場合分けで用いる自明な上界 $R_T\\le T$ と $R_T\\le L\\sqrt d\\,T$ は任意の選択則で成り立つ。\n")
sub("端点を含み各軸間隔が $h$ の正則テンソル格子では、各座標の最近格子点までの距離が $h/2$ 以下。\n"
    "セル中心で等号となるので、$\\rho(\\mathcal G)=h\\sqrt d/2$。\n"
    "従って系~\\ref{cor:finite_grid_maximization}の格子条件は $Lh\\sqrt d\\le\\eps_M/2$ と同値である。\n",
    "本文で述べた立方格子の条件は、次のように確かめられる。端点を含み各軸の間隔が $h$ の立方格子では、各座標の最も近い格子点までの距離は $h/2$ 以下であり、"
    "格子のセルの中心で等号となるので、$\\rho(\\mathcal G)=h\\sqrt d/2$ である。従って系~\\ref{cor:finite_grid_maximization}の格子条件は $h\\le\\eps_M/(2\\sqrt d\\,L)$ と同値である。\n")
P.write_text(t, encoding="utf-8")
print("ok")
