"""v4 step 57 (Japanese): no heading「期待累積リグレットの下界」; the text after Proposition 4.6 is split into a proof
sketch and a paragraph on the comparison and the log factor.
Every replacement must match exactly once.
"""
import pathlib

P = pathlib.Path(__file__).resolve().parents[1] / "japanese_reference" / "main.tex"
t = P.read_text(encoding="utf-8")


def sub(old, new):
    global t
    assert t.count(old) == 1, (old[:60], t.count(old))
    t = t.replace(old, new)


sub("\\paragraph{期待累積リグレットの下界}\n", "")
sub(r"""証明は付録~\ref{app:gaussian_lower_bound}に示す。証明では、仮定~\ref{ass:conditional_subgaussian_noise}を満たす独立な $N(0,\sigma^2)$ のノイズについて下界を示すので、この下界はノイズを Gaussian に限っても成り立つ。
山の位置だけが異なる候補関数を作り、零関数の下での訪問回数を、KLダイバージェンスの連鎖律とPinskerの不等式によって各候補の下での訪問回数と比較する。
$T$ の指数は""", r"""証明は付録~\ref{app:gaussian_lower_bound}に示す。

\noindent\textbf{証明の概略.}
観測ノイズを、仮定~\ref{ass:conditional_subgaussian_noise}を満たす独立な $N(0,\sigma^2)$ とする。
山の位置だけが異なる候補関数を作り、零関数の下での訪問回数を、KLダイバージェンスの連鎖律とPinskerの不等式によって各候補の下での訪問回数と比較する。
この下界はノイズを Gaussian に限っても成り立つ。

$T$ の指数は""")
P.write_text(t, encoding="utf-8")
print("ok")
