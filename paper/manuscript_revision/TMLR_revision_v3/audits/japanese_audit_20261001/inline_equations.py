# -*- coding: utf-8 -*-
"""Inline unnumbered displays and remove duplicated/unnecessary numbered equations (2026-10-01)."""
import sys, pathlib
JA = pathlib.Path(__file__).resolve().parents[2] / 'japanese_reference' / 'main.tex'
s = JA.read_text(encoding='utf-8')
def rep(old, new, tag):
    global s
    if s.count(old) != 1: sys.exit(f'[{tag}] {s.count(old)} matches')
    s = s.replace(old, new)

# 1. number the regret definition in the introduction; refer to it in Section 3.1
rep("性能は累積リグレット\n\\[\nR_T=\\sum_{t=1}^T\\{f(x^\\star)-f(x_t)\\}\n\\]\nで測る。",
    "性能は累積リグレット\n\\begin{equation}\nR_T\\triangleq\\sum_{t=1}^T\\{f(x^\\star)-f(x_t)\\}\n\\label{eq:regret}\n\\end{equation}\nで測る。", 'intro-regret')
rep("\\(\\Delta_t\\triangleq\\Delta(x_t)\\)と書き、累積リグレットを\n\\[\nR_T\\triangleq\\sum_{t=1}^T \\Delta_t\n\\]\nと定義する。",
    "\\(\\Delta_t\\triangleq\\Delta(x_t)\\)と書くと、式\\eqref{eq:regret}の累積リグレットは\\(R_T=\\sum_{t=1}^T\\Delta_t\\)である。", 'sec3-regret')

# 2. Assumption 2: inline the moment generating function bound
rep("\\(\\mathbb E[\\eta_t\\mid\\mathcal F_{t-1}]=0\\)かつ\n\\[\n\\mathbb E\n\\left[\n  \\exp(\\lambda\\eta_t)\n  \\,\\middle|\\,\n  \\mathcal F_{t-1}\n\\right]\n\\leq\n\\exp\\left(\n  \\frac{\\lambda^2\\sigma^2}{2}\n\\right)\n\\]\nがほとんど確実に成立する。",
    "\\(\\mathbb E[\\eta_t\\mid\\mathcal F_{t-1}]=0\\)かつ\\(\\mathbb E[\\exp(\\lambda\\eta_t)\\mid\\mathcal F_{t-1}]\\le\\exp(\\lambda^2\\sigma^2/2)\\)がほとんど確実に成立する。", 'assumption2') if "\\(\\mathbb E[\\eta_t\\mid\\mathcal F_{t-1}]=0\\)かつ\n\\[" in s else None
if "$\\mathbb E[\\eta_t\\mid\\mathcal F_{t-1}]=0$かつ\n\\[" in s:
    rep("$\\mathbb E[\\eta_t\\mid\\mathcal F_{t-1}]=0$かつ\n\\[\n\\mathbb E\n\\left[\n  \\exp(\\lambda\\eta_t)\n  \\,\\middle|\\,\n  \\mathcal F_{t-1}\n\\right]\n\\leq\n\\exp\\left(\n  \\frac{\\lambda^2\\sigma^2}{2}\n\\right)\n\\]\nがほとんど確実に成立する。",
        "$\\mathbb E[\\eta_t\\mid\\mathcal F_{t-1}]=0$かつ$\\mathbb E[\\exp(\\lambda\\eta_t)\\mid\\mathcal F_{t-1}]\\le\\exp(\\lambda^2\\sigma^2/2)$がほとんど確実に成立する。", 'assumption2')

# 3. trivial regret bound (old eq. (2)): inline, and refer to it by words in the appendix
rep("したがって、方策によらず\n\\begin{equation}\n R_T\\le T\\min\\{1,L\\sqrt d\\}.\\label{eq:trivial-regret}\n\\end{equation}\n",
    "したがって、方策によらず $R_T\\le T\\min\\{1,L\\sqrt d\\}$ である。\n", 'trivial')
rep("全事象では式\\eqref{eq:trivial-regret}の $R_T\\le T\\min\\{1,L\\sqrt d\\}$ が成り",
    "全事象では節~\\ref{sec:problem_setting}の自明な上界 $R_T\\le T\\min\\{1,L\\sqrt d\\}$ が成り", 'trivial-ref')

# 4. Theorem 3: drop the displayed intermediate bound; the sketch states it inline
rep("より強い中間評価として、すべての $d\\ge1$ で\n\\begin{equation}\n \\sum_{t=1}^{T}\\Delta_t^d\\le(3L\\sqrt d)^d\n \\label{eq:ps-moment-main}\n\\end{equation}\nが成立する。初回の評価も $R_T$ に含む。",
    "初回の評価も $R_T$ に含む。", 'thm3-moment')
rep("体積の和から式\\eqref{eq:ps-moment-main}を得る（",
    "体積の和から $\\sum_{t=1}^{T}\\Delta_t^d\\le(3L\\sqrt d)^d$ を得る（", 'sketch-moment')

# 5. Section 5.1 cell statistics: inline
rep("あらかじめ定義した各セルについて、訪問回数を\n\\[\nN_t(z,m)\\triangleq\\sum_{s=1}^t\\mathbf 1\\{x_s\\in C_m(z)\\}\n\\]\nと定義する。\\(N_t(z,m)\\ge1\\)のとき、\n\\[\n\\hat\\mu_t(z,m)\n\\triangleq\n\\frac{\\sum_{s=1}^tY_s\\mathbf 1\\{x_s\\in C_m(z)\\}}{N_t(z,m)},\n\\qquad\n\\gamma_t(z,m)\n\\triangleq\n\\sigma\\sqrt{\\frac{2\\log(2/\\delta_{t,m,z})}{N_t(z,m)}}\n\\]\nと定義する。また、",
    "あらかじめ定義した各セルについて、訪問回数を\\(N_t(z,m)\\triangleq\\sum_{s=1}^t\\mathbf 1\\{x_s\\in C_m(z)\\}\\)と定義する。\\(N_t(z,m)\\ge1\\)のとき、標本平均と信頼半径を\\(\\hat\\mu_t(z,m)\\triangleq N_t(z,m)^{-1}\\sum_{s=1}^tY_s\\mathbf 1\\{x_s\\in C_m(z)\\}\\)、\\(\\gamma_t(z,m)\\triangleq\\sigma\\sqrt{2\\log(2/\\delta_{t,m,z})/N_t(z,m)}\\)と定義する。また、", 'cell-stats')

# 6. Assumption 8: inline the scale depth
rep("アルゴリズムは、次の最小のスケール深さを用いる：\n\\[\nM\n\\triangleq\n\\left\\lceil\n\\log_2\\left(\n\\frac{2}{\\min\\{1,\\eps_T^\\star\\}}\n\\right)\n\\right\\rceil.\n\\]\n",
    "アルゴリズムは、最小のスケール深さ\\(M\\triangleq\\lceil\\log_2(2/\\min\\{1,\\eps_T^\\star\\})\\rceil\\)を用いる。\n", 'depth')

JA.write_text(s, encoding='utf-8'); print('ok')
