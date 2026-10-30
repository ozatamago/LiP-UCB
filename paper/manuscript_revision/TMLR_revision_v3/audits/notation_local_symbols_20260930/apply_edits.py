import re, sys, pathlib
p = pathlib.Path('japanese_reference/main.tex')
s = p.read_text()

def rep(old, new, count=1):
    global s
    n = s.count(old)
    assert n == count, (n, old[:80])
    s = s.replace(old, new)

# ---- 1. Proof of Theorem 12: replace the whole block ----
start = s.index(r'\begin{proof}[定理~\ref{thm:regret_bound_local_threshold_maintext}の証明]')
end_marker = r'\phantomsection\label{v3:proof-positive-noise}'
end = s.index(end_marker)
old_block = s[start:end]
assert r'\mathsf G_T' in old_block and old_block.count(r'\end{proof}') == 1
new_block = r'''\begin{proof}[定理~\ref{thm:regret_bound_local_threshold_maintext}の証明]
補題~\ref{lem:clean_event_probability}より $\Prob(\mathcal E_T)\ge1-\delta$。以下では $\mathcal E_T$ 上で決定的に評価する。
式\eqref{eq:lip-main}の右辺の第1項 $LT^{(d-1)/d}$ を幾何項、第2項 $(L^d\sigma^2\Lambda_T)^{1/(d+2)}T^{(d+1)/(d+2)}$ を統計項と呼ぶ。

\step{1．セル数を代入する。}
式\eqref{eq:cell-bound}と $\sqrt{a+b}\le\sqrt a+\sqrt b$ より、命題~\ref{v3:prop-single-scale}は
\begin{align}
 R_T
 &\le b_dLT^{(d-1)/d}+\eps_mT
  +8\sigma\sqrt{2\Lambda_TK_{\mathrm{cov}}T
                      [1+(L/\eps_m)^d]}\\
 &\le b_dLT^{(d-1)/d}+\eps_mT
  +8\sqrt{2K_{\mathrm{cov}}}\left[
      \sigma\sqrt{\Lambda_TT}+\sqrt{L^d\sigma^2\Lambda_TT\eps_m^{-d}}\right]
 \label{eq:single-scale-expanded}
\end{align}
を与える。係数 $8\sqrt{2K_{\mathrm{cov}}}$ は $d,c,C_{\mathcal Z}$ のみに依存する。

\step{2．粗い場合を自明な上界で処理する。}
$\Lambda_T>1$ は $T\ge2,S_M\ge1,\delta<1$ から従う。
$LT^{-1/d}\ge1$ なら幾何項は $T$ 以上、$(L^d\sigma^2\Lambda_T/T)^{1/(d+2)}\ge1$ なら統計項は $T$ 以上である。
いずれの場合も $R_T\le T$ から、$C_{d,c,C_{\mathcal Z}}\ge1$ であれば式\eqref{eq:lip-main}が成立する。
以下では
\begin{equation}
 LT^{-1/d}<1,\qquad
 \left(\frac{L^d\sigma^2\Lambda_T}{T}\right)^{1/(d+2)}<1
 \label{eq:fine-case}
\end{equation}
とする。

\step{3．アルゴリズムの深さを変えずにスケールを選ぶ。}
二つの条件
\begin{equation}
 \eps_m\ge LT^{-1/d},\qquad
 \eps_m\ge\left(\frac{L^d\sigma^2\Lambda_T}{T}\right)^{1/(d+2)}
 \label{eq:scale-conditions}
\end{equation}
をともに満たす整数 $m\ge0$ のうち、最大のものを $m$ とする。
$\eps_0=1$ と式\eqref{eq:fine-case}から $m=0$ は両条件を満たすので、この $m$ は存在する。
$\Lambda_T>1$ より、$\epsilon_T^\star$ は式\eqref{eq:scale-conditions}の二つの右辺の最大値以下であり、式\eqref{eq:fine-case}からこの最大値は1未満である。
よって $a_T=\epsilon_T^\star$ であり、\eqref{eq:depth-interval}から $\eps_M\le\epsilon_T^\star/2$ である。
したがって $\eps_M$ は両条件のうち少なくとも一方を満たさず、$m<M$ である。
また、$m$ の最大性から $\eps_{m+1}=\eps_m/2$ も両条件のうち少なくとも一方を満たさないので
\begin{equation}
 \eps_m<2\max\left\{LT^{-1/d},
 \left(\frac{L^d\sigma^2\Lambda_T}{T}\right)^{1/(d+2)}\right\}.
 \label{eq:scale-selection}
\end{equation}
すなわち、必要なスケールは既に保持されている。
$\Lambda_T$ を使って $M$ を再定義してはいない。

\step{4．近似誤差と統計誤差を評価する。}
式\eqref{eq:scale-selection}の両辺に $T$ を掛けると
\begin{align}
 \eps_mT
 &<2\max\left\{LT^{(d-1)/d},
   (L^d\sigma^2\Lambda_T)^{1/(d+2)}T^{(d+1)/(d+2)}\right\}\\
 &\le2\left[LT^{(d-1)/d}
   +(L^d\sigma^2\Lambda_T)^{1/(d+2)}T^{(d+1)/(d+2)}\right].
 \label{eq:bias-balanced}
\end{align}
$\sigma>0$ のとき、式\eqref{eq:scale-conditions}の第2の条件から
\begin{align}
 \sqrt{L^d\sigma^2\Lambda_TT\eps_m^{-d}}
 &\le(L^d\sigma^2\Lambda_T)^{1/2}T^{1/2}
   \left(\frac{L^d\sigma^2\Lambda_T}{T}\right)^{-d/(2(d+2))}\\
 &=(L^d\sigma^2\Lambda_T)^{\frac12-\frac{d}{2(d+2)}}
   T^{\frac12+\frac{d}{2(d+2)}}\\
 &=(L^d\sigma^2\Lambda_T)^{1/(d+2)}T^{(d+1)/(d+2)}.
 \label{eq:variance-balanced}
\end{align}
$\sigma=0$ では\eqref{eq:variance-balanced}の両端はともに0なので、除算をせずに同じ不等式が成立する。

\step{5．セル数上界の定数1に由来する項を吸収する。}
式\eqref{eq:single-scale-expanded}に残る項 $\sigma\sqrt{\Lambda_TT}$ を統計項と比較する。
$\sigma\sqrt{\Lambda_TT}\le LT$ なら
\begin{equation}
 \left(\sigma\sqrt{\Lambda_TT}\right)^{d+2}
 \le(LT)^d\sigma^2\Lambda_TT
 =\left[(L^d\sigma^2\Lambda_T)^{1/(d+2)}T^{(d+1)/(d+2)}\right]^{d+2}
 \label{eq:stat-identity}
\end{equation}
なので、$\sigma\sqrt{\Lambda_TT}$ は統計項以下である。
$\sigma=0$ もこの場合に含まれる。
このとき、\eqref{eq:single-scale-expanded}、\eqref{eq:bias-balanced}、\eqref{eq:variance-balanced}から
\begin{equation}
 R_T\le(b_d+2)LT^{(d-1)/d}
 +\left(2+16\sqrt{2K_{\mathrm{cov}}}\right)
  (L^d\sigma^2\Lambda_T)^{1/(d+2)}T^{(d+1)/(d+2)}.
\end{equation}
$\sigma\sqrt{\Lambda_TT}>LT$ なら、\eqref{eq:stat-identity}の等式から統計項の $d+2$ 乗は $(LT)^d\sigma^2\Lambda_TT>(LT)^{d+2}$ であり、統計項は $LT$ を超える。
よって自明な $R_T\le L\sqrt d\,T$ から、$R_T$ は統計項の $\sqrt d$ 倍以下である。

以上から、例えば
\begin{equation}
 C_{d,c,C_{\mathcal Z}}
 =\max\left\{1,\sqrt d,\,b_d+2,\,2+16\sqrt{2K_{\mathrm{cov}}}\right\}
 \label{eq:explicit-main-constant}
\end{equation}
と選べば、全ての場合で式\eqref{eq:lip-main}が成立する。
良事象の確率を戻して主張を得る。
\end{proof}

'''
s = s[:start] + new_block + s[end:]

# ---- 2. Corollary (positive noise) ----
rep(r'''$\sigma>0$ の場合、二つの主要項の比は
\begin{align}
 \frac{\mathsf G_T}{\mathsf S_T}
 &=L^{1-d/(d+2)}''', r'''$\sigma>0$ の場合、幾何項と統計項の比は
\begin{align}
 \frac{LT^{(d-1)/d}}{(L^d\sigma^2\Lambda_T)^{1/(d+2)}T^{(d+1)/(d+2)}}
 &=L^{1-d/(d+2)}''')
rep(r'''十分大きい $T$ で $\mathsf G_T\le\mathsf S_T$ となり、主定理の右辺は
$2C_{d,c,C_{\mathcal Z}}\mathsf S_T$ 以下。''',
    r'''十分大きい $T$ では幾何項が統計項以下となり、主定理の右辺は統計項の $2C_{d,c,C_{\mathcal Z}}$ 倍以下である。''')

# ---- 3. Corollary (expectation) ----
rep(r'''これを $R=R_T$、$E=\mathcal E_T$、$B=B_T(\delta)$ に適用する。
式\eqref{eq:trivial-regret}を $D_T=T\min\{1,L\sqrt d\}$ と書くと、
\begin{align}
 \E[R_T]
 &=\E[R_T\ind_{\mathcal E_T}]+\E[R_T\ind_{\mathcal E_T^c}]\\
 &\le B_T(\delta)\Prob(\mathcal E_T)+D_T\Prob(\mathcal E_T^c)\\
 &\le B_T(\delta)+\delta D_T.
\end{align}''', r'''式\eqref{eq:trivial-regret}より全事象で $R_T\le T\min\{1,L\sqrt d\}$ なので、これを $R=R_T$、$E=\mathcal E_T$、$B=B_T(\delta)$、$D=T\min\{1,L\sqrt d\}$ に適用して
\begin{align}
 \E[R_T]
 &=\E[R_T\ind_{\mathcal E_T}]+\E[R_T\ind_{\mathcal E_T^c}]\\
 &\le B_T(\delta)\Prob(\mathcal E_T)+T\min\{1,L\sqrt d\}\Prob(\mathcal E_T^c)\\
 &\le B_T(\delta)+\delta\,T\min\{1,L\sqrt d\}.
\end{align}''')
rep(r'''$\delta=T^{-2}$ とすると、$D_T\le T$ から $\delta D_T\le T^{-1}$ である。''',
    r'''$\delta=T^{-2}$ とすると、$T\min\{1,L\sqrt d\}\le T$ から、最後の項は $T^{-1}$ 以下である。''')

# ---- 4. Corollary (finite grid) ----
rep(r''' &=\frac18\max\left\{\mathsf G_T,
        (L^d\sigma^2)^{1/(d+2)}T^{(d+1)/(d+2)}\right\}\\
 &\le\frac18(\mathsf G_T+\mathsf S_T).
 \label{eq:grid-absorption}''', r''' &=\frac18\max\left\{LT^{(d-1)/d},
        (L^d\sigma^2)^{1/(d+2)}T^{(d+1)/(d+2)}\right\}\\
 &\le\frac18\left[LT^{(d-1)/d}
   +(L^d\sigma^2\Lambda_T)^{1/(d+2)}T^{(d+1)/(d+2)}\right].
 \label{eq:grid-absorption}''')
rep(r'''従って、定理~\ref{thm:regret_bound_local_threshold_maintext}で選んだ $C\ge1$ に対して
\begin{equation}
 R_T\le(C+1/8)(\mathsf G_T+\mathsf S_T)
 \le2C(\mathsf G_T+\mathsf S_T).
\end{equation}''', r'''従って、定理~\ref{thm:regret_bound_local_threshold_maintext}で選んだ $C_{d,c,C_{\mathcal Z}}\ge1$ に対して、$R_T$ は式\eqref{eq:lip-main}の右辺の括弧内の量の $(C_{d,c,C_{\mathcal Z}}+1/8)\le2C_{d,c,C_{\mathcal Z}}$ 倍以下である。''')

# ---- 5. Appendix D mention of D_cov ----
rep(r'''セル数上界の定数 $1$ に由来する $D_{\mathrm{cov}}\sigma\sqrt{\Lambda_TT}$ も''',
    r'''セル数上界の定数 $1$ に由来する $8\sqrt{2K_{\mathrm{cov}}}\,\sigma\sqrt{\Lambda_TT}$ も''')

# ---- 6. Auxiliary proposition: drop n = T-1 ----
rep(r'''$n=T-1$、$C'_d=2^{2d}/v_d$ とする。''', r'''$C'_d=2^{2d}/v_d$ とする。''')
rep(r''' N_r(T)\le n,\qquad''', r''' N_r(T)\le T-1,\qquad''')
rep(r'''$r_0=\min\{1,(C'_d/n)^{1/d}\}$ と置くと''', r'''$r_0=\min\{1,(C'_d/(T-1))^{1/d}\}$ と置くと''')
rep(r''' \le nr_0+C'_d\int_{r_0}^{1}r^{-d}\,dr+C'_d(\sqrt d-1).''',
    r''' \le(T-1)r_0+C'_d\int_{r_0}^{1}r^{-d}\,dr+C'_d(\sqrt d-1).''')
rep(r'''$r_0=1$ なら $n\le C'_d$ なので、右辺は $d$ だけの定数で抑えられる。
$r_0<1$ の場合、$d=1$ では $nr_0=C'_1$、
$\int_{r_0}^1r^{-1}dr=\log(n/C'_1)$ である。''',
    r'''$r_0=1$ なら $T-1\le C'_d$ なので、右辺は $d$ だけの定数で抑えられる。
$r_0<1$ の場合、$d=1$ では $(T-1)r_0=C'_1$、
$\int_{r_0}^1r^{-1}dr=\log((T-1)/C'_1)$ である。''')
rep(r''' nr_0&=(C'_d)^{1/d}n^{(d-1)/d},\\''', r''' (T-1)r_0&=(C'_d)^{1/d}(T-1)^{(d-1)/d},\\''')
rep(r''' \le\frac{(C'_d/n)^{(1-d)/d}}{d-1}.''', r''' \le\frac{(C'_d/(T-1))^{(1-d)/d}}{d-1}.''')

for bad in [r'\mathsf', r'\vartheta', r'D_{\mathrm{cov}}', r'$Q=', r'D_T=T\min']:
    assert bad not in s, bad
p.write_text(s)
print('ok', len(s.splitlines()))
