"""Integrate the supplied theory into a preserved copy of the Japanese manuscript."""
from pathlib import Path
import re, json
ROOT = Path(__file__).resolve().parent
BASE = ROOT.parent / 'TMLR_revision_v2/japanese_reference/main.tex'
SRC = ROOT / 'provenance/LiP_UCB_theory_replacement_sources'
OUT = ROOT / 'japanese_reference'
text = BASE.read_text()
index = json.loads((SRC / 'statement_index.json').read_text())
labels = {
'ass-lipschitz':'asm:lipschitz','ass-noise':'ass:conditional_subgaussian_noise',
 'thm-ps':'thm:regret_bound_d_geometric','lem-ps-pair':'lem:inst_regret_2L_d',
 'prop-distance':'lem:geom_sum_dt_layercake','ass-depth':'ass:scale_depth',
 'def-packing':'def:packing_number','ass-cover':'ass:multiscale_cover',
 'def-local-threshold':'def:local_threshold_nmloc','thm-lip':'thm:regret_bound_local_threshold_maintext',
 'cor-grid':'cor:finite_grid_maximization','cor-positive-noise':'cor:fixed_positive_noise_rate',
 'lem-equal-packing':'lem:packing_dt_r_far','lem-concentration':'lem:clean_event_probability',
 'lem-validity':'lem:validity_interval_tightening','lem-width':'lem:inst_regret_by_width',
 'lem-width-sum':'lem:cum_regret_by_width','lem-packing':'lem:cube_packing_bound',
 'lem-far':'lem:far_term_bound_covering','lem-local-width':'lem:width_to_neighbor',
 'lem-near':'lem:near_term_bound_local_threshold','lem-precount':'lem:pre_near_counting',
 'prop-legacy-epsilon':'prop:noisy_regret_epsilon_form','remark-implementation':'rem:grid_instantiation'}
for item in index:
 labels.setdefault(item['id'], 'v3:'+item['id'])
refmap = {item['label']: labels[item['id']] for item in index}
types={'定理':'theorem','補題':'lemma','注意':'remark','仮定':'assumption','定義':'definition','系':'corollary','命題':'proposition','補足命題':'proposition'}
eqmap={'eq:ps-envelope':'eq:ps_proxy_noiseless','eq:ps-select':'eq:ps_proxy_argmax_noiseless',
'eq:ps-nearest':'eq:inst_regret_d','eq:legacy-distance':'eq:geom_sum_dt_bound',
'eq:equal-packing':'eq:packing_dt_r_far','eq:legacy-epsilon':'eq:noisy_regret_eps_form_appendix',
'eq:local-count-cap':'eq:def_n_m_loc_appendix','eq:radius-domination':'eq:gamma_le_gamma_bar'}

def arguments(s, pos, count):
 values=[]
 for _ in range(count):
  assert s[pos]=='{', s[pos:pos+100]
  start=pos+1; level=1; pos+=1
  while level:
   if s[pos]=='{' and s[pos-1]!='\\': level+=1
   if s[pos]=='}' and s[pos-1]!='\\': level-=1
   pos+=1
  values.append(s[start:pos-1])
 return values,pos

def convert(s):
 # Convert the attachment's presentational statements to native theorem environments.
 pattern=r'\\begin\{statement\}'
 while (m:=re.search(pattern,s)):
  (sid,display,title),end=arguments(s,m.end(),3)
  close=s.index(r'\end{statement}',end)
  typ=re.match(r'[^0-9A-Z]+',display).group(); number=display[len(typ):]
  env=types[typ]
  if number.isdigit():
   opening='\\begin{'+env+'}['+title+']\n\\label{'+labels[sid]+'}'
   ending='\\end{'+env+'}'
  else:
   extra='added'+env
   opening='\\begingroup\n\\renewcommand{\\the'+extra+'}{'+number+'}\n\\begin{'+extra+'}['+title+']\n\\label{'+labels[sid]+'}'
   ending='\\end{'+extra+'}\n\\endgroup'
  s=s[:m.start()]+opening+s[end:close]+ending+s[close+len(r'\end{statement}'):]
 s=re.sub(r'\\place\{[^\n]*\}\n','',s)
 s=re.sub(r'\\proofloc\{([^}]+)\}\{([^}]+)\}',lambda m:'証明は'+m[2]+'（\\hyperref[v3:'+m[1]+']{証明へのリンク}）に示す。',s)
 s=re.sub(r'\\target\{([^}]+)\}',r'\\phantomsection\\label{v3:\1}',s)
 for display,label in sorted(refmap.items(),key=lambda x:-len(x[0])):
  typ=re.match(r'[^0-9A-Z]+',display).group()
  s=re.sub(re.escape(display)+r'(?![0-9a-z])',lambda m:typ+'~\\ref{'+label+'}',s)
 # Preserve manuscript terminology and notation.
 s=s.replace(r'\eps_T^\star',r'\epsilon_T^\star')
 s=s.replace(r'\eta_{q,T}',r'\vartheta_{q,T}').replace(r'\eta_T',r'\vartheta_T')
 s=re.sub(r'(?<![A-Za-z])A_T',lambda m:r'\mathsf A_T',s)
 s=re.sub(r'(?<![A-Za-z])A_t',lambda m:r'\mathcal A_t',s)
 s=re.sub(r'(?<![A-Za-z])E_([Tt0])',lambda m:r'\mathcal E_'+m[1],s)
 s=s.replace('C_Z',r'C_{\mathcal Z}').replace('Z_m',r'\mathcal Z_m')
 s=s.replace('G\\subset',r'\mathcal G\subset').replace(r'\rho(G)',r'\rho(\mathcal G)').replace(r'g\in G',r'g\in\mathcal G').replace(r'g_t\in G',r'g_t\in\mathcal G')
 s=s.replace('リプシッツ','Lipschitz').replace('準ガウス雑音','sub-Gaussianノイズ').replace('雑音','ノイズ').replace('尺度','スケール')
 s=s.replace('本資料','本論文').replace('原稿の','本論文の').replace('原稿付録G',r'付録~\ref{app:grid}')
 s=s.replace('旧解析','幅に基づく解析').replace('新定理','定理').replace('新しい主定理','主定理')
 s=s.replace('旧近傍・遠方解析','近傍・遠方解析').replace('旧近傍計数','近傍計数').replace('旧計数','幅に基づく計数')
 s=s.replace('新しい上界','観測後誤差による上界').replace('従来の','幅に基づく')
 s=s.replace('：旧'+r'補題~\ref{v3:lem-gap-packing}','')
 s=s.replace('：補助結果として維持','')
 s=s.replace(r'\cite{gokcesu2024}',r'\citep{gokcesu2024ps_aaai}').replace('{singh2021}','{pmlr-v130-singh21a}')
 for old,new in eqmap.items():s=s.replace('{'+old+'}','{'+new+'}')
 s=s.replace(r'更新式\eqref{eq:envelope-update}',r'アルゴリズム~\ref{alg:noisy_ps_ucb_interval_tightening}の更新式')
 s=s.replace(r'式\eqref{eq:lip-select}',r'アルゴリズム~\ref{alg:noisy_ps_ucb_interval_tightening}の最大化')
 s=s.replace(r'\eqref{eq:envelope-update}',r'\ref{alg:noisy_ps_ucb_interval_tightening}')
 s=s.replace('アルゴリズム2',r'アルゴリズム~\ref{alg:noisy_ps_ucb_interval_tightening}')
 s=s.replace(r'\eqref{eq:ps-optimism}',r'\eqref{eq:ps_proxy_noiseless}の楽観性')
 return s

def load(name):return convert((SRC/name).read_text())
def replace_between(start,end,new):
 global text
 a=text.index(start); b=text.index(end,a)
 text=text[:a]+new+'\n\n'+text[b:]

def add_equation_label(body,label):
 global text
 needle='\\[\n'+body+'\n\\]'
 assert needle in text, label
 text=text.replace(needle,'\\begin{equation}\n\\label{'+label+'}\n'+body+'\n\\end{equation}',1)

macros=r'''
% Notation for the integrated theory. Existing theorem numbers are preserved.
\newcommand{\X}{\mathcal X}
\newcommand{\F}{\mathcal F_L}
\newcommand{\Prob}{\mathbb P}
\newcommand{\N}{\mathbb N}
\newcommand{\ind}{\mathbf 1}
\newcommand{\norm}[1]{\left\lVert #1\right\rVert_2}
\newcommand{\ub}{\overline f}
\newcommand{\lb}{\underline f}
\newcommand{\gu}{\overline g}
\newcommand{\gl}{\underline g}
\newcommand{\eps}{\varepsilon}
\newcommand{\Pack}{\operatorname{Pack}}
\newcommand{\diam}{\operatorname{diam}}
\newcommand{\Vol}{\operatorname{vol}_d}
\newcommand{\logplus}{\log_{+}}
\newcommand{\pos}[1]{\left(#1\right)_{+}}
\newcommand{\step}[1]{\par\smallskip\noindent\textbf{#1}\quad}
\newtheorem{addedlemma}{補題}
\newtheorem{addedcorollary}{系}
\newtheorem{addedproposition}{命題}
\allowdisplaybreaks[1]
'''
text=text.replace(r'\begin{document}',macros+'\n'+r'\begin{document}',1)
text=text.replace('pdfsubject={Japanese reference manuscript}','pdfsubject={Japanese reference manuscript, TMLR revision v3}')
# Keep the existing algorithm and setup; add minimax definitions and useful identities.
setup=load('sections/03_setup.tex')
extra=setup[setup.index('無ノイズのミニマックス値'):] if '無ノイズのミニマックス値' in setup else setup[setup.index('無ノイズ'):] if False else ''
# The source says "無雑音"; terminology conversion uses "無ノイズ".
start=setup.index('無ノイズのミニマックス値')
end=setup.index('$B(z,r)=',start)
extra=setup[start:end]
extra=extra.replace('無ノイズ','ノイズなし')
identity=r'''
関数 $f$ は試行開始前に固定され、アルゴリズムの実現した乱数を見て変更されない。
$L$ はLipschitz定数の上限であり、最小のLipschitz定数と一致する必要はない。
初回を含むすべての評価を累積リグレットに含める。
ギャップ関数は $L$-Lipschitzであり、
\begin{align}
 |\Delta(x)-\Delta(y)|&=|f(y)-f(x)|\le L\|x-y\|,\label{eq:gap-lipschitz}\\
 0\le\Delta(x)&\le\min\{1,L\|x-x^\star\|\}\le\min\{1,L\sqrt d\}.\label{eq:gap-cap}
\end{align}
したがって、方策によらず
\begin{equation}
 R_T\le T\min\{1,L\sqrt d\}.\label{eq:trivial-regret}
\end{equation}
'''
text=text.replace(r'\noindent\textbf{追加の記法.}',identity+'\n'+extra+'\n'+r'\noindent\textbf{追加の記法.}',1)
# Replacement Section 4.
noiseless=load('sections/04_noiseless.tex')
noiseless=noiseless.replace(r'\section{ノイズなし PS 型楽観的方策}',r'\section{ノイズなしPS型楽観的方策}\label{sec:noiseless_ps_policy}')
noiseless=noiseless.replace(r'\subsection{リグレット解析}',r'\subsection{リグレット解析}\label{sec:noiseless_regret_analysis}')
replace_between(r'\section{ノイズなしPS型楽観的方策}',r'\section{区間縮小を用いたノイズありPS-UCB}',noiseless)
# Preserve Section 5.1, including algorithm, figures, cover, and confidence constants.
noisy=load('sections/05_noisy.tex')
noisy=noisy[noisy.index(r'\subsection{理論解析}'):]
noisy=noisy.replace(r'\subsection{理論解析}',r'\subsection{理論解析}\label{sec:noisy_regret_analysis}',1)
noisy=re.sub(r'本論文の \$\\ell_T=.*?以下の主定理には用いない。',r'\(u>0\) に対し \(\\log_+(u)=\\max\{0,\\log u\}\) と書く。',noisy,flags=re.S)
noisy += r'''
\noindent\textbf{証明の概略.}
良事象上では、上側包絡線は真の関数を上から抑え、時間について単調非増加であり、空間について $L$-Lipschitzである。
観測後誤差 $\omega_t=\overline f_t(x_t)-f(x_t)$ を用いると、
リグレットは幾何項と $2\sum_t\omega_t$ の和で抑えられる（補題~\ref{v3:lem-post-reduction}、\ref{v3:lem-post-one}）。
各 $\omega_t$ を、観測点を含むセルの半径と観測後の信頼半径で評価し、訪問回数について和を取る。
その結果、元の多重スケール方策のリグレットを任意の保持スケールで評価できる（命題~\ref{v3:prop-single-scale}）。
保持スケールの中で空間近似誤差と統計誤差を釣り合わせることで、定理~\ref{thm:regret_bound_local_threshold_maintext}を得る。
この解析上のスケール選択は、アルゴリズムの深さや更新則を変更しない。
幅に基づく近傍・遠方の計数は、命題~\ref{prop:noisy_regret_epsilon_form}と付録~\ref{app:near_optimality_dimension}の補助解析として扱う。
近最適次元による次数の精緻化には、局所被覆条件に加えて、必要なスケールを保持する深さ条件が必要である。

近似最大化では、同じ実行について
\begin{equation}
 \Delta_{t+1}\le2w_t(x_{t+1})+L\rho(\mathcal G)\label{eq:inst_regret_grid}
\end{equation}
も成り立つ。系~\ref{cor:finite_grid_maximization}の条件は同じ次数を保証する十分条件であり、必要条件とは主張しない。
実験の格子はこの条件を2倍の余裕で満たす（注意~\ref{rem:grid_instantiation}）。
'''
replace_between(r'\subsection{理論解析}',r'\section{実験}',noisy)
# Give existing confidence formulas referenceable equation labels.
add_equation_label(r'''S_M\triangleq\sum_{m=0}^{M}|\mathcal Z_m|,
\qquad
\delta_{t,m,z}\triangleq\frac{6\delta}{\pi^2t^2S_M}''','eq:confidence-allocation')
# Additional notation is defined outside the unchanged algorithm block.
needle='この選択により、主定理で釣り合わせる幾何スケールと統計スケールが、保持した二進族に含まれる。'
text=text.replace(needle,r'解析用に $\varepsilon_{M+1}=2^{-(M+1)}$ も定義するが、スケール $M+1$ のセルは保持しない。'+'\n'+needle)
text=text.replace('有限深さ\\(M\\ge0\\)、正の半径', '試行前に有限深さ\\(M\\ge0\\)、正の半径',1)
text=text.replace('系~\\ref{cor:finite_grid_maximization}は、有限格子上の最大化による追加リグレットを評価し、この格子が連続領域版の定理のリグレット次数を保つことを示す。','系~\\ref{cor:finite_grid_maximization}は、有限格子上で最大化する実行の累積リグレットを評価し、所定の被覆半径の下で連続領域版と同じ次数を保証する。')
# Appendices B and C.
b=load('sections/B_proofs.tex').replace(r'\clearpage'+'\n','',1)
b=b.replace(r'\section{ノイズなし解析の証明}',r'\section{ノイズなし解析の証明}\label{app:noiseless_proofs}',1)
b=b.replace(r'\subsection{補題~\ref{lem:inst_regret_2L_d}の証明}',r'\subsection{補題~\ref{lem:inst_regret_2L_d}の証明}\label{app:proof_inst_regret_2L_d}',1)
b=b.replace(r'\subsection{補題~\ref{lem:packing_dt_r_far}の証明}',r'\subsection{補題~\ref{lem:packing_dt_r_far}の証明}\label{app:proof_packing_dt_r_far}',1)
b=b.replace(r'\subsection{補題~\ref{v3:lem-gap-packing}と定理~\ref{thm:regret_bound_d_geometric}の証明}',r'\subsection{ギャップの乗和と累積リグレットの評価}\label{app:proof_geom_sum_dt_layercake_short}',1)
c=r'\section{ノイズあり解析の証明}\label{app:noisy_proofs}'+'\n'
sub_labels=['app:noisy_setup','app:proof_clean_event_and_validity','app:noisy_width_reduction','app:cube_packing','app:proof_far_term_bound_covering','app:noisy_local_width_control','app:near_term_bound','app:proof_thm_regret_bound_local_threshold','app:finite_grid_maximization','app:near_optimality_dimension']
for i,label in enumerate(sub_labels,1):
 part=load(f'sections/c_parts/C{i:02d}.tex')
 part=re.sub(r'(\\subsection\{[^\n]+\})',lambda m:m[1]+'\n\\label{'+label+'}',part,count=1)
 c+=part+'\n'
replace_between(r'\section{ノイズなし解析の証明}',r'\section{実験の実装と詳細な結果}',b+'\n'+c)
# Expectation conversion replaces only the corresponding mathematical paragraph.
a=load('sections/A_expectation.tex')
a=a[a.index(r'\phantomsection'):a.index(r'\end{proof}')+len(r'\end{proof}')]
replace_between(r'定理~\ref{thm:regret_bound_local_threshold_maintext}の右辺を\(B_T(\delta)\)と書く。','両結果は、1次元において同じホライズン指数をもつ。',a+'\n固定した $L,\\sigma>0$ と $\\delta=T^{-2}$ では、期待累積リグレットは $\\widetilde O(T^{2/3})$ となる。')
# Update theory-dependent wording in the otherwise preserved experimental appendix.
text=text.replace(r'定理~\ref{thm:regret_bound_local_threshold_maintext}の証明のように\(\epsilon=\epsilon_T^\star\)とする代わりに、この項と\(\epsilon T\)を釣り合わせるように\(\epsilon\)を選ぶ。',r'この補助評価で統計項と\(\epsilon T\)を釣り合わせるように\(\epsilon\)を選ぶと、主定理の統計項と同じ次数が得られる。')
# Attachment-only editorial directions do not belong in the manuscript.
text=text.replace('無ノイズ','ノイズなし')
text=text.replace('本論文で追加する解析量は','観測後の上界誤差を表す解析量は')
text=text.replace('原稿の式(8)と付録Gの最大化誤差の定義は、この式に対応して維持できる。',r'式~\eqref{eq:inst_regret_grid}と付録~\ref{app:grid}の最大化誤差は、この評価に対応する。')
text=text.replace('本論文は原稿の実験にその変更を遡及適用しない。','本論文の実験ではその変更を行っていない。')
text=text.replace('元の下界に用いられる','下界に用いられる')
text=text.replace('これは既存の局所関数を隠す構成と同種の、自己完結な再証明である。','以下では、局所的なピークを隠す標準的な構成により、値域と乱択の扱いを明示して証明する。')
text=text.replace('原稿の実装は','本論文の実装は')
text=text.replace('この格子の指定は変更しない。','')
text=text.replace('この結果は維持するが、','この結果は補助評価であり、')
text=text.replace('この命題は幅に基づく解析の正しい補助結果であり、','この命題は幅に基づく補助評価であり、')
text=text.replace('補題~\\ref{v3:lem-gap-packing}の差し替え', '補題~\\ref{v3:lem-gap-packing}')
# Resolve legacy equation names retained in experimental prose.
text=text.replace(r'\rho(\mathcal G)\le\eps_M/(4L)',r'\rho(\mathcal G)\le\eps_M/(4L)')
# Add the original compatibility label to the new oracle corollary without changing its bound.
text=text.replace(r'が $\rho(\mathcal G)\le\eps_M/(4L)$ を満たすなら、',r'''が
\begin{equation}
 \rho(\mathcal G)\le\frac{\eps_M}{4L}\label{eq:grid_compatibility}
\end{equation}
を満たすなら、''',1)
# Proof subsection has a self-contained definition of the one-dimensional diameter.
text=text.replace(r'粗スケールが存在するには $cr_m>D$',r'$D=\sqrt d$ と置く。粗スケールが存在するには $cr_m>D$')
# References to allocation radii use their actual definitions in Section 5.1.
text=text.replace(r'式\eqref{eq:cell-radius}',r'節~\ref{sec:noisy_algorithm}の信頼半径')
# Preserve a stable source for subsequent prose edits and validation.
OUT.joinpath('main.tex').write_text(text)
# Merge only bibliographic entries actually used by the integrated theory.
bib=(OUT/'bib.bib').read_text(); additions=(SRC/'references.bib').read_text()
for key in ['malherbe2017','malherbe2017appendix']:
 if not re.search(r'@\w+\{'+key+r'\s*,',bib):
  m=re.search(r'@\w+\{'+key+r',',additions); pos=m.end(); depth=1
  while depth:
   if additions[pos]=='{':depth+=1
   elif additions[pos]=='}':depth-=1
   pos+=1
  bib+='\n'+additions[m.start():pos]+'\n'
OUT.joinpath('bib.bib').write_text(bib)
(ROOT/'audits/statement_label_map.json').write_text(json.dumps(labels,ensure_ascii=False,indent=2)+'\n')
print('Integrated theory into',OUT/'main.tex')
