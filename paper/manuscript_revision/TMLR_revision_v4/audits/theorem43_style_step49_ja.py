"""v4 step 49 (Japanese): Theorem 4.3 statement style.

- No box; the sum is grouped with parentheses.
- Removed from the theorem: the Lambda_T sentence, "constants do not depend on L, sigma, T, delta",
  and the remark on where the log factor appears. The naming of the geometric and statistical terms
  moves to the text after the theorem; the constant is noted as not optimized.
- Appendix: the boxed proposition is unboxed; grouping brackets \left[ ... \right] (not E[.]) become
  parentheses, as do two bare groupings.
"""
import pathlib
import re

P = pathlib.Path(__file__).resolve().parents[1] / "japanese_reference" / "main.tex"
t = P.read_text(encoding="utf-8")


def sub(old, new):
    global t
    assert t.count(old) == 1, (old[:60], t.count(old))
    t = t.replace(old, new)


sub(r"""\begin{equation}
 \boxed{
 R_T\le C_d\left[
 L T^{(d-1)/d}
 +(L^d\sigma^2\Lambda_T)^{1/(d+2)}T^{(d+1)/(d+2)}
 \right].}
 \label{eq:lip-main}
\end{equation}
ここで $\Lambda_T$ は、式\eqref{eq:cell-statistics}の信頼半径に現れる $\Lambda_t$ で $t=T$ としたものであり、定数は $L,\sigma,T,\delta$ に依存しない。
右辺の第1項 $LT^{(d-1)/d}$ を幾何項、第2項 $(L^d\sigma^2\Lambda_T)^{1/(d+2)}T^{(d+1)/(d+2)}$ を統計項と呼ぶ。幾何項に対数因子は掛からず、$\Lambda_T$ は統計項の中にのみ現れる。
\end{theorem}
証明は付録~\ref{v3:proof-lip-main}に示す。
定数の明示式は式~\eqref{eq:explicit-main-constant}に示す。
""", r"""\begin{equation}
 R_T\le C_d\left(LT^{(d-1)/d}+(L^d\sigma^2\Lambda_T)^{1/(d+2)}T^{(d+1)/(d+2)}\right).
 \label{eq:lip-main}
\end{equation}
\end{theorem}
右辺の第1項 $LT^{(d-1)/d}$ を幾何項、第2項 $(L^d\sigma^2\Lambda_T)^{1/(d+2)}T^{(d+1)/(d+2)}$ を統計項と呼ぶ。
証明は付録~\ref{v3:proof-lip-main}に示す。定数の明示式は式~\eqref{eq:explicit-main-constant}に示すが、最適化はしていない。
""")
sub("定理~\\ref{thm:regret_bound_local_threshold_maintext}のとおり、式\\eqref{eq:lip-main}の右辺の第1項を幾何項、第2項を統計項と呼ぶ。",
    "節~\\ref{sec:noisy_regret_analysis}のとおり、式\\eqref{eq:lip-main}の右辺の第1項を幾何項、第2項を統計項と呼ぶ。")

# Unbox the appendix proposition.
i = t.index("\\begin{equation*}\n \\boxed{\n R_T\\le b_d LT^{(d-1)/d}+\\eps_mT")
j = t.index("\\end{equation*}", i)
block = t[i:j]
assert block.count("\\boxed{") == 1
nb = block.replace(" \\boxed{\n", "", 1)
k = nb.rindex("}")
nb = nb[:k] + nb[k + 1:]
t = t[:i] + nb + t[j:]

# Grouping brackets: \left[ ... \right] -> \left( ... \right), except after \E or \Prob.
tok = re.compile(r"\\left(\[|\(|\\\{|\.|\||\\lVert)|\\right(\]|\)|\\\}|\.|\||\\rVert)")
out, last, stack, n_conv = [], 0, [], 0
for m in tok.finditer(t):
    s = m.group(0)
    if s.startswith("\\left"):
        conv = (s == "\\left[") and not (t[:m.start()].endswith("\\E") or t[:m.start()].endswith("\\Prob"))
        stack.append(conv)
        if conv:
            out.append(t[last:m.start()]); out.append("\\left("); last = m.end(); n_conv += 1
    else:
        conv = stack.pop()
        if conv:
            assert s == "\\right]", s
            out.append(t[last:m.start()]); out.append("\\right)"); last = m.end()
out.append(t[last:])
t = "".join(out)
assert not stack and n_conv == 8, n_conv
sub("                      [1+(L/\\eps_m)^d]}", "                      (1+(L/\\eps_m)^d)}")
sub("$S_M\\le C_{\\mathcal Z}(M+1)[1+C_d^{\\mathrm{pack}}(32/c)^dT]$", "$S_M\\le C_{\\mathcal Z}(M+1)(1+C_d^{\\mathrm{pack}}(32/c)^dT)$")

assert "\\boxed" not in t
P.write_text(t, encoding="utf-8")
print("ok", n_conv)
