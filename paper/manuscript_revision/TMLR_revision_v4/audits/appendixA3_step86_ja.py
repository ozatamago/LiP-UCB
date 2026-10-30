"""v4 step 86 (Japanese): Appendix A.3 without paragraph headings (a lead sentence where needed); the KL definition and
the "not repaired" disclaimer removed from the opening (Section 6 has them); observation H → Y; Tsybakov's constant
nu → c_0 (nu_j are visit counts in Appendix C).
Every replacement must match exactly once.
"""
import pathlib

P = pathlib.Path(__file__).resolve().parents[1] / "japanese_reference" / "main.tex"
t = P.read_text(encoding="utf-8")


def sub(old, new):
    global t
    assert t.count(old) == 1, (old[:60], t.count(old))
    t = t.replace(old, new)


sub("本節は、節~\\ref{sec:discussion}で述べた指摘の詳細である。\n"
    "\\citet[定理~9]{pmlr-v130-singh21a}の証明で用いられるFano型の補題について、KLダイバージェンス $\\kl(P\\|Q)=\\int\\log(dP/dQ)\\,dP$ の向きを検討する。\n"
    "本稿は同証明を修復しない。\n\n\\paragraph{KLダイバージェンスの向き。}\n",
    "本節は、節~\\ref{sec:discussion}で述べた指摘の詳細であり、\\citet[定理~9]{pmlr-v130-singh21a}の証明で用いられるFano型の補題について、KLダイバージェンスの向きを検討する。"
    "記法は節~\\ref{sec:discussion}のとおりとする。\n\n")
sub(" \\frac1J\\sum_{j=1}^J\\kl(P_j\\|P_0)\\le\\nu\\log J,\\qquad 0<\\nu<\\frac18",
    " \\frac1J\\sum_{j=1}^J\\kl(P_j\\|P_0)\\le c_0\\log J,\\qquad 0<c_0<\\frac18")
sub("\\paragraph{向きが必要な理由。}\n仮説のラベル $\\theta$ を",
    "向きが問題になるのは、Fano型の議論が相互情報量の上界を必要とするからである。仮説のラベル $\\theta$ を")
sub("$\\theta=j$ のとき観測 $H$ が $P_j$ に従うとする。", "$\\theta=j$ のとき観測 $Y$ が $P_j$ に従うとする。")
sub(" =I(\\theta;H)+\\kl(\\bar P\\|P_0)\n \\ge I(\\theta;H)", " =I(\\theta;Y)+\\kl(\\bar P\\|P_0)\n \\ge I(\\theta;Y)")
sub("ここで $I(\\theta;H)$ は $\\theta$ と $H$ の相互情報量である。", "ここで $I(\\theta;Y)$ は $\\theta$ と $Y$ の相互情報量である。")
sub("\\paragraph{逆向きの条件だけでは結論が成り立たない例。}\n", "逆向きの条件だけでは補題~8の結論が成り立たない例を示す。")
sub("\\paragraph{適応的な観測での非対称性。}\n", "適応的な観測では、二つの向きのKLダイバージェンスは一般に一致しない。")
P.write_text(t, encoding="utf-8")
print("ok")
