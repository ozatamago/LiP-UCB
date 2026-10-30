# -*- coding: utf-8 -*-
"""Apply the 2026-10-01 audit edits to the Japanese v3 source and the parity edits to the English source.

Run from TMLR_revision_v3:  python3 audits/japanese_audit_20261001/apply_edits.py
Each textual replacement must match exactly once; otherwise the script aborts without writing.
"""
import re, sys, pathlib

ROOT = pathlib.Path(__file__).resolve().parents[2]
JA = ROOT / 'japanese_reference' / 'main.tex'
EN = ROOT / 'tmlr_anonymous' / 'main.tex'

def replace_once(src, old, new, tag):
    n = src.count(old)
    if n != 1:
        sys.exit(f'[{tag}] expected 1 match, found {n}')
    return src.replace(old, new)

# ---------------------------------------------------------------- Japanese
ja = JA.read_text(encoding='utf-8')
E = []  # (tag, old, new)

# Claims ----------------------------------------------------------------
E.append(('abstract-minimax',
 "この解析により、$d=1$ では $R_T\\le2L$、$d\\ge2$ では $R_T\\le3\\sqrt d\\,LT^{(d-1)/d}$ を得る。値域を $[0,1]$ とする関数クラスでは、$0<L\\le T^{1/d}$ の下で、$L$ と $T$ への依存性が累積下界と一致する。",
 "この解析により、$d=1$ では $R_T\\le2L$、$d\\ge2$ では $R_T\\le3\\sqrt d\\,LT^{(d-1)/d}$ を得る。値域を $[0,1]$ とする関数クラスでは、これと一致する累積リグレットの下界も示し、ノイズなしLipschitz最適化のミニマックスリグレットが $\\Theta_d(\\min\\{T,LT^{(d-1)/d}\\})$ であることを確立する。$0<L\\le T^{1/d}$ では、PS方策はこの率を $L$ と $T$ の両方について達成する。"))
E.append(('intro-gg-nine',
 "HOOには報酬範囲だけを与えた設定でも探索係数を調整した設定でも優らなかった（節~\\ref{sec:experiments}）。\n",
 "HOOには報酬範囲だけを与えた設定でも探索係数を調整した設定でも優らなかった（節~\\ref{sec:experiments}）。\n反復平均に基づくPS型手法に対しては、10条件のうち9条件でLiP-UCBのリグレット中央値が小さかった。\n"))
E.append(('conclusion-minimax',
 "値域を $[0,1]$ とする関数クラスでは、$0<L\\le T^{1/d}$ の下で、$L$ と $T$ への依存性が累積下界と一致する（命題~\\ref{v3:cor-minimax}）。",
 "値域を $[0,1]$ とする関数クラスでは一致する累積下界も示し、ノイズなしLipschitz最適化のミニマックスリグレットが $\\Theta_d(\\min\\{T,LT^{(d-1)/d}\\})$ であること、特に $0<L\\le T^{1/d}$ ではPS方策がこの率を $L$ と $T$ の両方について達成することを確立した（命題~\\ref{v3:cor-minimax}）。"))

# Structure / grammar ----------------------------------------------------
E.append(('prop7-provenance-out-of-statement',
 "\\label{v3:cor-minimax}\n下界の構成は\\citet[ICML版命題~6]{malherbe2017}に基づく。\n$d\\ge1$、",
 "\\label{v3:cor-minimax}\n$d\\ge1$、"))
E.append(('prop7-after',
 "下界の証明には同命題と同種の局所的なピークの構成を用い、値域制約と累積リグレットへの適用を本稿で明示する。",
 "下界の証明では、\\citet[ICML版命題~6]{malherbe2017}と同種の局所的なピークの構成を用い、値域制約と累積リグレットへの適用を本稿で明示する。"))
E.append(('remark-ps-last',
 "任意の点列の最近傍距離和を定数で抑えるわけではない。",
 "この議論は、任意の点列の最近傍距離和を定数で抑えるものではない。"))
E.append(('thm1-after',
 "$d=1$ の上界 $2L$ が $T$ に依存しない挙動は、連続領域上でPSを厳密に最大化した実行により付録~\\ref{par:noiseless-ps-2L}で示す。",
 "$d=1$ の上界 $2L$ が $T$ に依存しないことは、連続領域上でPSを厳密に最大化した実行によって付録~\\ref{par:noiseless-ps-2L}でも数値的に確かめる。"))
E.append(('thm13-define-terms',
 "定数は $L,\\sigma,T,\\delta$ に依存しない。\n幾何項に対数因子は掛からず、$\\Lambda_T$ は統計項の中にのみ現れる。",
 "定数は $L,\\sigma,T,\\delta$ に依存しない。\n右辺の第1項 $LT^{(d-1)/d}$ を幾何項、第2項 $(L^d\\sigma^2\\Lambda_T)^{1/(d+2)}T^{(d+1)/(d+2)}$ を統計項と呼ぶ。幾何項に対数因子は掛からず、$\\Lambda_T$ は統計項の中にのみ現れる。"))
E.append(('thm13-proof-terms',
 "式\\eqref{eq:lip-main}の右辺の第1項 $LT^{(d-1)/d}$ を幾何項、第2項 $(L^d\\sigma^2\\Lambda_T)^{1/(d+2)}T^{(d+1)/(d+2)}$ を統計項と呼ぶ。",
 "定理~\\ref{thm:regret_bound_local_threshold_maintext}のとおり、式\\eqref{eq:lip-main}の右辺の第1項を幾何項、第2項を統計項と呼ぶ。"))
E.append(('remark11-kore',
 "これは、連続領域上の厳密最大化に対する計算上の近似である。",
 "この格子上の最大化は、連続領域上の厳密最大化に対する計算上の近似である。"))
E.append(('cor14-kore',
 "これは格子版と厳密版を独立に実行した際のリグレット差を抑える主張ではない。",
 "この系は、格子版と厳密版を独立に実行した際のリグレット差を抑える主張ではない。"))
E.append(('packing-moment-kore',
 "これが式\\eqref{eq:packing-moment}である。",
 "この不等式が式\\eqref{eq:packing-moment}である。"))
E.append(('d2-conclusion-kore',
 "これは $d\\ge2$ の結論を与える。",
 "この評価が $d\\ge2$ の結論である。"))
E.append(('transfer-kore',
 "これは時刻ごとに異なる最悪関数を選んで足す操作ではない。",
 "この帰着は、時刻ごとに異なる最悪関数を選んで足す操作ではない。"))
E.append(('literature-lower-kore',
 "これが\\eqref{eq:literature-lower}である。",
 "この評価が式\\eqref{eq:literature-lower}である。"))
E.append(('good-event-kore',
 "これは厳密最大化・近似最大化のいずれの点列にも成立する。",
 "この評価は、厳密最大化と近似最大化のいずれの点列にも成立する。"))
E.append(('single-scale-kore',
 "これはスケールを一つだけ使う別アルゴリズムの解析ではない。",
 "この命題は、スケールを一つだけ使う別アルゴリズムの解析ではない。"))
E.append(('positive-noise-kore',
 "これが式\\eqref{eq:positive-noise}である。",
 "この評価が式\\eqref{eq:positive-noise}である。"))
E.append(('stosoo-kore',
 "これは、原論文の\\([0,1]\\)有界観測の半径に\\(2\\sigma\\)を掛けたもので、",
 "この信頼項は、原論文の\\([0,1]\\)有界観測の半径に\\(2\\sigma\\)を掛けたもので、"))
E.append(('zooming-kore',
 "これは有界観測の解析を明示的に拡張したものであり、",
 "この議論は、有界観測の解析を明示的に拡張したものであり、"))
E.append(('roadmap-dangling',
 "これらの性質と選択則により、累積リグレットを次の形で抑える。係数 $b_d$ は $d=1$ で $2$、$d\\ge2$ で $5\\sqrt d$ とし、次節の式~\\eqref{eq:base-constant}で定義する。\n\\begin{equation}\n R_T\\le b_dLT^{(d-1)/d}+2\\sum_{t=1}^{T}\\omega_t,\n \\qquad \\omega_t=\\ub_t(x_t)-f(x_t)\n \\label{eq:noisy-roadmap}\n\\end{equation}\nと分ける。観測後誤差 $\\omega_t$ は次節で改めて定義する。",
 "これらの性質と選択則により、累積リグレットを幾何項と観測後誤差の和に\n\\begin{equation}\n R_T\\le b_dLT^{(d-1)/d}+2\\sum_{t=1}^{T}\\omega_t,\n \\qquad \\omega_t=\\ub_t(x_t)-f(x_t)\n \\label{eq:noisy-roadmap}\n\\end{equation}\nと分ける。係数 $b_d$ は $d=1$ で $2$、$d\\ge2$ で $5\\sqrt d$ とし、次節の式~\\eqref{eq:base-constant}で定義する。観測後誤差 $\\omega_t$ も次節で改めて定義する。"))
E.append(('post-reduction-remark',
 "この箇所で再帰的縮小を使う。過去の上界を保持しない別方策に、\n同じ不等式を仮定せず適用することはできない。",
 "この不等式は再帰的な区間縮小に依存する。過去の上界を保持しない方策には、\n同じ不等式を仮定なしに適用できない。"))
E.append(('appF-nested-claim',
 "この結果は、付録~\\ref{app:comparison_repeated_sampling_ps}で述べた、点ごとの経験平均をそのまま候補スコアに用いるPS型手法はノイズに弱く、推定誤差が候補集合を通じて不可逆に伝わり得るという主張とも整合する。",
 "この結果は、付録~\\ref{app:comparison_repeated_sampling_ps}の指摘とも整合する。同付録では、点ごとの経験平均をそのまま候補スコアに用いるPS型手法はノイズに弱く、推定誤差が候補集合を通じて不可逆に伝わり得ると述べた。"))

# Symbols ----------------------------------------------------------------
E.append(('positive-part-def',
 "という関数を用いる。$\\X=[0,1]^d$ では $\\operatorname{rad}(\\X)=1/2$ である。",
 "という関数を用いる。ここで $(u)_+=\\max\\{u,0\\}$ は正の部分を表す。$\\X=[0,1]^d$ では $\\operatorname{rad}(\\X)=1/2$ である。"))

for tag, old, new in E:
    ja = replace_once(ja, old, new, tag)

# Notation (global, counted) ----------------------------------------------
n_eps = ja.count('\\epsilon_T^\\star'); ja = ja.replace('\\epsilon_T^\\star', '\\eps_T^\\star')
n_eps2 = ja.count('\\epsilon=(L^d\\sigma^2/T)^{1/(d+2)}$ での解像度 $(L/\\epsilon)^d$')
ja = ja.replace('\\epsilon=(L^d\\sigma^2/T)^{1/(d+2)}$ での解像度 $(L/\\epsilon)^d$', '\\eps=(L^d\\sigma^2/T)^{1/(d+2)}$ での解像度 $(L/\\eps)^d$')
n_eps3 = ja.count('\\epsilon=(L^d\\sigma^2/T)^{1/(d+2)}\\)における解像度\\((L/\\epsilon)^d\\)')
ja = ja.replace('\\epsilon=(L^d\\sigma^2/T)^{1/(d+2)}\\)における解像度\\((L/\\epsilon)^d\\)', '\\eps=(L^d\\sigma^2/T)^{1/(d+2)}\\)における解像度\\((L/\\eps)^d\\)')
n_hatf = ja.count('\\widehat f_{j-1}'); ja = ja.replace('\\widehat f_{j-1}', '\\hat f_{j-1}')
n_hatmu = len(re.findall(r'\\widehat\\mu_(t|\{t-1\})(\(z|\\le)', ja))
ja = re.sub(r'\\widehat\\mu_(t|\{t-1\})(\(z|\\le)', r'\\hat\\mu_\1\2', ja)
# S_t -> W_t inside the good-event lemma proof only
a = ja.index('\\begin{lemma}[良事象の確率]'); b = ja.index('\\end{proof}', a)
seg = ja[a:b]
n_S = len(re.findall(r'S_t\b|S_\{\\tau_n\}', seg))
seg = re.sub(r'S_t\b', 'W_t', seg); seg = seg.replace('S_{\\tau_n}', 'W_{\\tau_n}')
ja = ja[:a] + seg + ja[b:]
print(f'notation: eps_T {n_eps}, eps grid {n_eps2+n_eps3}, hat f {n_hatf}, hat mu {n_hatmu}, S_t->W_t {n_S}')

# Equation numbering ------------------------------------------------------
def referenced_labels(src):
    refs = set()
    for m in re.finditer(r'\\(?:eqref|ref|cref|Cref|autoref|pageref|nameref)\{([^}]*)\}', src):
        refs.update(x.strip() for x in m.group(1).split(','))
    for m in re.finditer(r'\\hyperref\[([^\]]*)\]', src):
        refs.add(m.group(1).strip())
    return refs

def split_rows(body):
    """Split on \\\\ at brace/environment depth 0; keep every piece (including trailing whitespace)."""
    out = []; depth = 0; i = 0; cur = ''
    while i < len(body):
        if body[i] == '\\' and i + 1 < len(body) and body[i+1] in '{}':
            cur += body[i:i+2]; i += 2; continue
        if body.startswith('\\\\', i) and depth == 0:
            out.append(cur); cur = ''; i += 2; continue
        if body.startswith('\\begin{', i): depth += 1
        elif body.startswith('\\end{', i): depth -= 1
        elif body[i] == '{': depth += 1
        elif body[i] == '}': depth -= 1
        cur += body[i]; i += 1
    out.append(cur)
    return out

def fix_numbering(src):
    refs = referenced_labels(src)
    envs = ['equation', 'align', 'gather', 'multline']
    pat = re.compile(r'\\begin\{(' + '|'.join(envs) + r')\}(.*?)\\end\{\1\}', re.S)
    stats = {'starred': 0, 'notag_label': 0, 'notag_row': 0}
    def repl(m):
        env, body = m.group(1), m.group(2)
        labels = re.findall(r'\\label\{([^}]*)\}', body)
        refd = [l for l in labels if l in refs]
        if not refd:
            stats['starred'] += 1
            body2 = re.sub(r'[ \t]*\\label\{[^}]*\}[ \t]*\n', '', body)   # label alone on a line
            body2 = re.sub(r'\\label\{[^}]*\}', '', body2)                 # label inline
            return '\\begin{' + env + '*}' + body2 + '\\end{' + env + '*}'
        rows = split_rows(body)
        new_rows = []
        for r in rows:
            ls = re.findall(r'\\label\{([^}]*)\}', r)
            if ls and not any(l in refs for l in ls):
                for l in ls:
                    r = r.replace('\\label{' + l + '}', '\\notag'); stats['notag_label'] += 1
            elif not ls and r.strip() and '\\notag' not in r and '\\nonumber' not in r:
                # append \notag before trailing whitespace
                stripped = r.rstrip(); tail = r[len(stripped):]
                r = stripped + '\\notag' + tail; stats['notag_row'] += 1
            new_rows.append(r)
        return '\\begin{' + env + '}' + '\\\\'.join(new_rows) + '\\end{' + env + '}'
    out = pat.sub(repl, src)
    return out, stats

ja, st = fix_numbering(ja)
print('numbering (ja):', st)
JA.write_text(ja, encoding='utf-8')

# ---------------------------------------------------------------- English parity
en = EN.read_text(encoding='utf-8')
P = []
P.append(('en-conclusion-minimax',
 "For the class of functions with range $[0,1]$, the dependence on $L$ and $T$ matches the cumulative lower bound whenever $0<L\\le T^{1/d}$ (Proposition~\\ref{v3:cor-minimax}).",
 "For the class of functions with range $[0,1]$, we also proved a matching cumulative lower bound, so the minimax regret of noiseless Lipschitz optimization is $\\Theta_d(\\min\\{T,LT^{(d-1)/d}\\})$, and for $0<L\\le T^{1/d}$ the PS policy attains this rate in both $L$ and $T$ (Proposition~\\ref{v3:cor-minimax})."))
P.append(('en-prop7-provenance',
 "\\label{v3:cor-minimax}\nThe lower-bound construction follows \\citet[Proposition~6, ICML version]{malherbe2017}.\nLet $d\\ge1$",
 "\\label{v3:cor-minimax}\nLet $d\\ge1$"))
P.append(('en-prop7-after',
 "The proof of the lower bound uses a local-peak construction of the same kind as in the cited proposition; we make the range constraint and the application to cumulative regret explicit.",
 "The proof of the lower bound uses a local-peak construction of the same kind as \\citet[Proposition~6, ICML version]{malherbe2017}; we make the range constraint and the application to cumulative regret explicit."))
P.append(('en-thm13-terms',
 "The constant does not depend on $L$, $\\sigma$, $T$, or $\\delta$.\nNo logarithmic factor multiplies the geometric term; $\\Lambda_T$ appears only in the statistical term.",
 "The constant does not depend on $L$, $\\sigma$, $T$, or $\\delta$.\nWe call the first term $LT^{(d-1)/d}$ on the right-hand side the geometric term and the second term $(L^d\\sigma^2\\Lambda_T)^{1/(d+2)}T^{(d+1)/(d+2)}$ the statistical term. No logarithmic factor multiplies the geometric term; $\\Lambda_T$ appears only in the statistical term."))
P.append(('en-thm13-proof-terms',
 "We call the first term $LT^{(d-1)/d}$ on the right-hand side of \\eqref{eq:lip-main} the geometric term and the second term $(L^d\\sigma^2\\Lambda_T)^{1/(d+2)}T^{(d+1)/(d+2)}$ the statistical term.",
 "As in Theorem~\\ref{thm:regret_bound_local_threshold_maintext}, we call the first term on the right-hand side of \\eqref{eq:lip-main} the geometric term and the second term the statistical term."))
for tag, old, new in P:
    en = replace_once(en, old, new, tag)
n_hatmu_en = len(re.findall(r'\\widehat\\mu_(t|\{t-1\})(\(z|\\le)', en))
en = re.sub(r'\\widehat\\mu_(t|\{t-1\})(\(z|\\le)', r'\\hat\\mu_\1\2', en)
print(f'english parity: hat mu {n_hatmu_en}')
EN.write_text(en, encoding='utf-8')
print('done')
