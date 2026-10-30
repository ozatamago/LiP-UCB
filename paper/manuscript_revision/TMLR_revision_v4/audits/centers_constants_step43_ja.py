"""v4 step 43 (Japanese): Assumption 4.3 with c = C_Z = 1; the general form is stated in one sentence
and proved in the appendix. Main-text constants depend only on d.
Every replacement must match exactly once.
"""
import pathlib

P = pathlib.Path(__file__).resolve().parents[1] / "japanese_reference" / "main.tex"
t = P.read_text(encoding="utf-8")


def sub(old, new):
    global t
    assert t.count(old) == 1, (old[:60], t.count(old))
    t = t.replace(old, new)


sub("定数\\(C_{\\mathcal Z}>0\\)と\\(c\\in(0,1]\\)が存在し、どちらもスケールの添字とホライズンに依存しないと仮定する。\n"
    "各スケールの中心集合は\\(|\\mathcal Z_m|\\le C_{\\mathcal Z}\\,\\mathrm{Pack}(\\mathcal X,c r_m)\\)を満たす。\n",
    "各スケールの中心集合は\\(|\\mathcal Z_m|\\le\\mathrm{Pack}(\\mathcal X,r_m)\\)を満たす。\n")
sub("この標準構成では仮定~\\ref{ass:multiscale_cover}の定数を $c=C_{\\mathcal Z}=1$ とできる（付録~\\ref{app:cube_packing}）。\n",
    "この標準構成は仮定~\\ref{ass:multiscale_cover}を満たす。\n"
    "より一般に、スケールとホライズンに依存しない定数 \\(C_{\\mathcal Z}>0\\)、\\(c\\in(0,1]\\) について "
    "\\(|\\mathcal Z_m|\\le C_{\\mathcal Z}\\,\\mathrm{Pack}(\\mathcal X,cr_m)\\) を満たす構成"
    "（例えば \\(c=1/\\sqrt d\\) とした立方格子）でも、定数が \\(c,C_{\\mathcal Z}\\) にも依存するだけで以下の結論が成り立つ（付録~\\ref{app:noisy_setup}）。\n")
sub("\\(d\\)、\\(L\\)、\\(\\sigma\\)、\\(c\\)、\\(C_{\\mathcal Z}\\)を固定すると、セルの総数は",
    "\\(d\\)、\\(L\\)、\\(\\sigma\\)を固定すると、セルの総数は")
sub("$d,c,C_{\\mathcal Z}$ のみに依存する有限定数 $C_{d,c,C_{\\mathcal Z}}$ が存在し、",
    "$d$ のみに依存する有限定数 $C_d$ が存在し、")
sub(" R_T\\le C_{d,c,C_{\\mathcal Z}}\\left[\n L T^{(d-1)/d}", " R_T\\le C_d\\left[\n L T^{(d-1)/d}")
sub("標準的な構成（$c=C_{\\mathcal Z}=1$）では、定数は $d$ のみに依存する。定数の明示式は",
    "定数の明示式は")
sub("定理~\\ref{thm:regret_bound_local_threshold_maintext}と同じ次数の上界が、$d,c,C_{\\mathcal Z}$ のみに依存する定数で成立する。",
    "定理~\\ref{thm:regret_bound_local_threshold_maintext}と同じ次数の上界が、$d$ のみに依存する定数で成立する。")
sub("$d,L,\\sigma>0,c,C_{\\mathcal Z}$ を $T$ と独立に固定する。", "$d,L,\\sigma>0$ を $T$ と独立に固定する。")
sub("二つの式の隠れた定数は $d,c,C_{\\mathcal Z}$ のみに依存するが", "二つの式の隠れた定数は $d$ のみに依存するが")

# Appendix C.2: general condition.
sub("\\noindent\\textbf{観測後の誤差。}\n",
    "\\noindent\\textbf{中心集合の一般化。}\n"
    "本付録では、仮定~\\ref{ass:multiscale_cover}を一般化した条件\n"
    "\\begin{equation*}\n |\\mathcal Z_m|\\le C_{\\mathcal Z}\\,\\Pack(\\X,cr_m)\\qquad(m=0,\\dots,M)\n\\end{equation*}\n"
    "の下で証明する。ここで $C_{\\mathcal Z}>0$ と $c\\in(0,1]$ はスケールの添字とホライズンに依存しない定数であり、$c=C_{\\mathcal Z}=1$ が仮定~\\ref{ass:multiscale_cover}である。\n"
    "以下では、定理~\\ref{thm:regret_bound_local_threshold_maintext}の定数 $C_d$ を $d,c,C_{\\mathcal Z}$ のみに依存する定数 $C_{d,c,C_{\\mathcal Z}}$ に置き換えた形を示す。系~\\ref{cor:finite_grid_maximization}、\\ref{cor:fixed_positive_noise_rate}の定数も同様に $d,c,C_{\\mathcal Z}$ のみに依存する。\n"
    "立方格子では、間隔 $h=2r_m/\\sqrt d$ の格子点が被覆を与え、格子点間の距離は $h>r_m/\\sqrt d$ なので、$c=1/\\sqrt d$、$C_{\\mathcal Z}=1$ とできる。\n\n"
    "\\noindent\\textbf{観測後の誤差。}\n")
sub("仮定~\\ref{ass:multiscale_cover}と $r_m=\\eps_m/(8L)$ より、任意の保持スケールで",
    "付録~\\ref{app:noisy_setup}の一般化した条件と $r_m=\\eps_m/(8L)$ より、任意の保持スケールで")

P.write_text(t, encoding="utf-8")
print("ok")
