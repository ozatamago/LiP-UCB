"""v4 step 48 (Japanese): Assumptions 4.2 (scale depth) and 4.3 (centers) merged into one assumption
「複数スケールのセル族」; the explanations after them form one paragraph.
Every replacement must match exactly once.
"""
import pathlib

P = pathlib.Path(__file__).resolve().parents[1] / "japanese_reference" / "main.tex"
t = P.read_text(encoding="utf-8")


def sub(old, new):
    global t
    assert t.count(old) == 1, (old[:60], t.count(old))
    t = t.replace(old, new)


start = "\\begin{assumption}[スケール深さ]\n"
end = "立方格子などのより一般の構成は付録~\\ref{app:noisy_setup}で扱う。\n"
assert t.count(start) == 1
i = t.index(start)
j = t.index(end, i) + len(end)
t = t[:i] + r"""\begin{assumption}[複数スケールのセル族]
\label{ass:scale_depth}
\(d\ge1\)、\(L>0\)、\(\sigma\ge0\)、\(T\ge2\)とする。アルゴリズムはスケール深さ
\[
M\coloneqq\left\lceil\log_2\frac{2}{\min\bigl\{1,\max\bigl\{LT^{-1/d},(L^d\sigma^2/T)^{1/(d+2)}\bigr\}\bigr\}}\right\rceil
\]
を用い、各\(m\in\{0,\dots,M\}\)について二進幅とセル半径を\(\varepsilon_m\coloneqq2^{-m}\)、\(r_m\coloneqq\varepsilon_m/(8L)\)とする。
さらに、各スケールの中心集合は\(|\mathcal Z_m|\le\mathrm{Pack}(\mathcal X,r_m)\)を満たす。
\end{assumption}

この深さ\(M\)により、定理~\ref{thm:regret_bound_local_threshold_maintext}の証明で選ぶスケール、すなわち幾何誤差と統計誤差が釣り合うスケールが、アルゴリズムの持つスケール\(\varepsilon_0,\dots,\varepsilon_M\)の中に必ず含まれる。
アルゴリズムはすべてのスケールのセルを同時に用いるので、釣り合うスケールを事前に選ぶ必要はない。
中心集合の条件は各スケールのセル数を抑え、セル数は信頼半径の総和を通じて定理~\ref{thm:regret_bound_local_threshold_maintext}の統計項に、全セルについての和集合上界を通じて対数因子\(\Lambda_T\)に現れる。
例えば、極大な\(r_m\)-分離集合を中心に選ぶと、その\(r_m\)-球は\(\mathcal X\)を被覆し、中心の数は定義から\(\mathrm{Pack}(\mathcal X,r_m)\)以下なので、この条件を満たす。
立方格子などのより一般の構成は付録~\ref{app:noisy_setup}で扱う。
""" + t[j:]

sub("仮定~\\ref{asm:lipschitz}、\\ref{ass:conditional_subgaussian_noise}、\\ref{ass:scale_depth}、\\ref{ass:multiscale_cover}を満たす",
    "仮定~\\ref{asm:lipschitz}、\\ref{ass:conditional_subgaussian_noise}、\\ref{ass:scale_depth}を満たす")
sub("本付録では、仮定~\\ref{ass:multiscale_cover}を一般化した条件",
    "本付録では、仮定~\\ref{ass:scale_depth}の中心集合の条件を一般化した条件")
sub("$c=C_{\\mathcal Z}=1$ が仮定~\\ref{ass:multiscale_cover}である。",
    "$c=C_{\\mathcal Z}=1$ が同仮定の条件である。")
assert "ass:multiscale_cover" not in t
P.write_text(t, encoding="utf-8")
print("ok")
