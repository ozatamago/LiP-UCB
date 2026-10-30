# -*- coding: utf-8 -*-
"""PS則の定義を問題設定から第3節冒頭(3.1 方策の定義)へ移し、第2節を「問題設定」に平坦化する。"""
p='japanese_reference/main.tex'; s=open(p,encoding='utf-8').read()

# 1. PS則の段落を切り出す
a=s.index('\\noindent\\textbf{Piyavskii--Shubert則.}')
b=s.index('\\section{ノイズなしPS型楽観的方策}')
ps_block=s[a:b].rstrip('\n')+'\n'
s=s[:a].rstrip('\n')+'\n\n'+s[b:]

# 2. 第3節冒頭に 3.1 方策の定義 を作り、リグレット解析を 3.2 に
old='\\section{ノイズなしPS型楽観的方策}\\label{sec:noiseless_ps_policy}\n\\subsection{リグレット解析}\\label{sec:noiseless_regret_analysis}'
assert s.count(old)==1
ps_body=ps_block.replace('\\noindent\\textbf{Piyavskii--Shubert則.}\n','')
new=('\\section{ノイズなしPS型楽観的方策}\\label{sec:noiseless_ps_policy}\n'
     '\\subsection{方策の定義}\\label{sec:noiseless_ps_definition}\n'+ps_body+
     '\n\\subsection{リグレット解析}\\label{sec:noiseless_regret_analysis}')
s=s.replace(old,new)

# 3. 第2節を平坦化
old2='\\section{準備}\n\\label{sec:preliminaries}\n\n\\subsection{問題設定}\n\\label{sec:problem_setting}\n'
assert s.count(old2)==1,s.count(old2)
s=s.replace(old2,'\\section{問題設定}\n\\label{sec:preliminaries}\n\\label{sec:problem_setting}\n')

# 4. 序論の構成文
old3='次の節で問題設定とノイズなしPS方策を定義する。'
assert s.count(old3)==1
s=s.replace(old3,'次の節で問題設定を述べ、節~\\ref{sec:noiseless_ps_policy}でノイズなしPS方策を定義して解析する。')

# 5. 付録A.2の節参照
old4='節~\\ref{sec:preliminaries}の式\\eqref{eq:ps_proxy_noiseless}--\\eqref{eq:ps_proxy_argmax_noiseless}の多変量定式化は'
assert s.count(old4)==1
s=s.replace(old4,'節~\\ref{sec:noiseless_ps_definition}の式\\eqref{eq:ps_proxy_noiseless}--\\eqref{eq:ps_proxy_argmax_noiseless}の多変量定式化は')

open(p,'w',encoding='utf-8').write(s); print("moved PS rule")
