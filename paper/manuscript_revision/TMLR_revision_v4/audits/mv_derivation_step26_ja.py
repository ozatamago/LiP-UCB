"""v4 step 26 (Japanese): the derivation from the existing simple-regret lower bound moves to Appendix A.1.

It is a positioning argument, not part of the proof of Proposition 3.2; it is shortened to five sentences
without displays. The related-work sentence in the introduction points to it.
Every replacement must match exactly once.
"""
import pathlib

P = pathlib.Path(__file__).resolve().parents[1] / "japanese_reference" / "main.tex"
t = P.read_text(encoding="utf-8")


def sub(old, new):
    global t
    assert t.count(old) == 1, (old[:60], t.count(old))
    t = t.replace(old, new)


# Remove the derivation from B.2.
s = "\\paragraph{既存の単純リグレット下界からの導出。}\n"
e = "$d$ への依存性を $\\sqrt d$ に評価する命題~\\ref{v3:cor-minimax}を証明する。\n\n"
assert t.count(s) == 1 and t.count(e) == 1
i = t.index(s); j = t.index(e) + len(e)
t = t[:i] + t[j:]

# Insert the short version in A.1 after the Gokcesu lower-bound paragraph.
sub("乱択方策の期待値、値域制約による $\\min\\{T,\\cdot\\}$ の飽和、および定数は扱われない。\n",
    r"""乱択方策の期待値、値域制約による $\min\{T,\cdot\}$ の飽和、および定数は扱われない。

累積リグレットは $R_T\ge T\min_{t\le T}\Delta_t$ を満たすので、既観測最良点の単純リグレット $s_T^{\mathrm{best}}=\min_{t\le T}\Delta_t$ のミニマックス下界を $T$ 倍すると累積リグレットの下界が得られる。
\citet[ICML版命題~6]{malherbe2017}は、Lipschitz定数が $k$ 以下の実数値関数と適応的な乱択方策について $\inf_{\mathcal A}\sup_f\E[s_T^{\mathrm{best}}]\ge kT^{-1/d}/(16\sqrt d)$ を示した（$\X=[0,1]^d$ の場合）。
その証明\citep[arXiv版命題~5]{malherbe2017appendix}で用いるピーク関数の値域は $[0,k/2]$ に含まれるので、$k=\min\{L,1\}$ とすれば本稿の関数クラス $\F$ に属し、$V_T(L)\ge\min\{L,1\}T^{(d-1)/d}/(16\sqrt d)$ を得る。
この下界は $d$ への依存性が $1/\sqrt d$ であり、$L>1$ では $L$ に比例しない。
命題~\ref{v3:cor-minimax}は、ピークの中心を一様に選んで隠す構成により、この二点を改善する（証明は付録~\ref{app:proof_noiseless_lower}）。
""")

# Introduction: point to the derivation.
sub("既存の単純リグレット下界\\citep{malherbe2017}から導けるが、その次元依存は $1/\\sqrt d$ であり、",
    "既存の単純リグレット下界\\citep{malherbe2017}から導けるが（付録~\\ref{app:table_assumptions}）、その次元依存は $1/\\sqrt d$ であり、")

P.write_text(t, encoding="utf-8")
print("ok")
