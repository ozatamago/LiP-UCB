"""v4 step 59 (Japanese): Appendix C reorganized by claim, as Appendix B.

C.1 設定と記法 / C.2 定理4.3の証明 (Lemmas C.1-C.7, Proposition C.8, proof) / C.3 系4.4の証明 /
C.4 系4.5の証明 / C.5 命題4.6の証明. The roadmap subsection and the paragraph「期待値上界への適用」are removed;
all bold run-in headings (\\step and \\noindent\\textbf) in Appendix C are removed, paragraph breaks kept.
"""
import pathlib
import re

P = pathlib.Path(__file__).resolve().parents[1] / "japanese_reference" / "main.tex"
t = P.read_text(encoding="utf-8")


def idx(s, start=0):
    assert t.count(s) == 1, (s[:60], t.count(s))
    return t.index(s, start)


SEC = "\\section{ノイズあり解析の証明}\\label{app:noisy_proofs}\n"
ROAD = "\\subsection{証明の見取り図}\n"
SETUP = "\\subsection{設定と記法}\n\\label{app:noisy_setup}\n"
VALID = "\\subsection{良事象と伝播包絡線の妥当性}\n\\label{app:proof_clean_event_and_validity}\n"
RED = "\\subsection{観測後誤差によるリグレットの帰着（幾何項）}\n\\label{app:noisy_width_reduction}\n"
LOC = "\\subsection{セルによる観測後誤差と信頼半径の総和}\n\\label{app:noisy_local_width_control}\n"
PACK = "\\subsection{充填上界とセル数}\n\\label{app:cube_packing}\n"
MAIN = "\\subsection{任意の保持スケールによる上界と主定理の証明}\n\\label{app:proof_thm_regret_bound_local_threshold}\n"
THM = "\\phantomsection\\label{v3:proof-lip-main}\n"
COR5 = "\\phantomsection\\label{v3:proof-positive-noise}\n"
GRID = "\\subsection{有限格子上での包絡線最大化}\n\\label{app:finite_grid_maximization}\n"
COR4 = "\\phantomsection\\label{v3:proof-grid}\n"
EXPAPP = "\\noindent\\textbf{期待値上界への適用。}\n"
GAUSS = "\\subsection{Gaussianノイズ下の累積リグレット下界}\n\\label{app:gaussian_lower_bound}\n"
END = "\\end{document}"

i_sec, i_road, i_setup, i_valid = idx(SEC), idx(ROAD), idx(SETUP), idx(VALID)
i_red, i_loc, i_pack, i_main = idx(RED), idx(LOC), idx(PACK), idx(MAIN)
i_thm, i_cor5, i_grid, i_cor4 = idx(THM), idx(COR5), idx(GRID), idx(COR4)
i_exp, i_gauss, i_end = idx(EXPAPP), idx(GAUSS), idx(END)
assert i_sec < i_road < i_setup < i_valid < i_red < i_loc < i_pack < i_main < i_thm < i_cor5 < i_grid < i_cor4 < i_exp < i_gauss < i_end

head = t[:i_sec]
setup = t[i_setup + len(SETUP):i_valid]
lemmas = (t[i_valid + len(VALID):i_red] + t[i_red + len(RED):i_loc]
          + t[i_loc + len(LOC):i_pack] + t[i_pack + len(PACK):i_main])
prop_and_thm = t[i_main + len(MAIN):i_thm] + t[i_thm + len(THM):i_cor5]
cor5 = t[i_cor5 + len(COR5):i_grid]
grid_lemma = t[i_grid + len(GRID):i_cor4]
cor4 = t[i_cor4 + len(COR4):i_exp]
exp_par = t[i_exp:i_gauss]
assert exp_par.count("\n\n") == 1, exp_par  # the paragraph is the only block here
gauss = t[i_gauss + len(GAUSS):i_end]
tail = t[i_end:]

new_c = (SEC + "\n" + SETUP + setup
         + "\\subsection{\\texorpdfstring{定理~\\ref{thm:regret_bound_local_threshold_maintext}の証明}{定理4.3の証明}}\\label{v3:proof-lip-main}\n"
         "以下の補題~\\ref{lem:clean_event_probability}〜\\ref{lem:cube_packing_bound}と命題~\\ref{v3:prop-single-scale}を順に示し、"
         "定理~\\ref{thm:regret_bound_local_threshold_maintext}を証明する。流れは節~\\ref{sec:noisy_regret_analysis}の証明の概略のとおりである。\n\n"
         + lemmas + prop_and_thm.rstrip("\n") + "\n\n"
         + "\\subsection{\\texorpdfstring{系~\\ref{cor:finite_grid_maximization}の証明}{系4.4の証明}}\\label{v3:proof-grid}\n"
         + grid_lemma + cor4.rstrip("\n") + "\n\n"
         + "\\subsection{\\texorpdfstring{系~\\ref{cor:fixed_positive_noise_rate}の証明}{系4.5の証明}}\\label{v3:proof-positive-noise}\n"
         + cor5.rstrip("\n") + "\n\n"
         + "\\subsection{\\texorpdfstring{命題~\\ref{prop:gaussian_lower_bound}の証明}{命題4.6の証明}}\\label{app:gaussian_lower_bound}\n"
         + gauss)
c = new_c

# Bold run-in headings in Appendix C.
c, n_tb = re.subn(r"\\noindent\\textbf\{[^}]*。\}\n", "", c)
assert n_tb == 3, n_tb


def drop_step(m):
    before = c[:m.start()]
    if before.endswith("\\begin{proof}\n") or re.search(r"\\begin\{proof\}\[[^\n]*\]\n$", before):
        return ""
    return "\n"


steps = list(re.finditer(r"\\step\{[^\n]*\}\n", c))
assert len(steps) == 20, len(steps)
out, last = [], 0
for m in steps:
    out.append(c[last:m.start()]); out.append(drop_step(m)); last = m.end()
out.append(c[last:])
c = "".join(out)
c = re.sub(r"\n{3,}", "\n\n", c)
assert "\\step{" not in c

t = head + c + tail
macro = "\\newcommand{\\step}[1]{\\par\\smallskip\\noindent\\textbf{#1}\\quad}\n"
assert t.count(macro) == 1
t = t.replace(macro, "")  # no \\step left in the document
P.write_text(t, encoding="utf-8")
print("ok")
