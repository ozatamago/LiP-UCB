import pathlib, re
p = pathlib.Path("japanese_reference/main.tex"); s = p.read_text()

def replace_block(start, end, new):
    """Replace text from `start` (inclusive) up to `end` (exclusive); both must occur once."""
    global s
    i = s.index(start); assert s.count(start) == 1
    j = s.index(end, i); assert s.count(end) == 1
    s = s[:i] + new + s[j:]

setup = r"""\paragraph{設定}
\(d\in\{1,2\}\)の七つの合成問題でLiP-UCBを評価した。
観測モデルは、Gaussianノイズ、Rademacherノイズ、一様ノイズ、Bernoulli報酬観測、非対称有界零平均ノイズの5種であり、問題と観測モデルの組合せは35通りである。
各組合せについて、ホライズンを\(T=10{,}000\)とし、手法ごとに40回（シード\(0,\ldots,39\)）実行した。
比較手法は、信頼半径に観測モデルのsub-Gaussianパラメータ\(\sigma\)を与えられるかどうかで二つの群に分けた。
第一の群は、一様離散化と有限腕UCBの組合せであるGridUCB~\citep{kleinberg2004continuum,auer2007continuous}の二つの変種（粗い格子のものと、LiP-UCBの最も細かいスケールと腕数をそろえたもの）、Zooming~\citep{kleinberg2008metric,kleinberg2019metric}、StoSOO~\citep{valko2013stoso}の四つである。これらとLiP-UCBにはいずれも\(\sigma\)を与え、主比較はこの五手法の間で行った。
第二の群は、HOO~\citep{bubeck2011xarmed}、HCT~\citep{azar2014hct}、POO~\citep{grill2015poo}、GPO(HCT)~\citep{shang2019general_parallel_optimization}である。これらの解析は報酬範囲\([0,1]\)を前提とし、\(\sigma\)を持たないため、全手法が同じ情報を持つ二つの設定に限って比較した。
さらに、反復平均に基づくPS型手法~\citep{gokcesu2024ps_aaai}とは、1次元の二つの問題で比較した。
実装については、LiP-UCBは上側包絡線\(\overline f_t\)を有限格子上で最大化し、HOO、HCT、POO、GPO(HCT)、StoSOOはPyXAB~\citep{li2023pyxab}に基づく。
問題の定義、各手法の信頼半径・分割・最大化の設定、統計的手法、および全35通りの組合せに対する結果は、付録~\ref{app:experimental_implementation_details}に示す。

"""
replace_block(r"\paragraph{設定}", r"\paragraph{主な結果}", setup)

main = r"""\paragraph{主な結果}
図~\ref{fig:gaussian-comparison}に、\(\sigma=0.1\)のGaussianノイズ下の累積リグレットを、1次元の二つの問題（\texttt{triangle\_peak08}、\texttt{sine\_peak08}）と2次元の二つの問題（\texttt{single\_peak\_2d\_mid}、\texttt{ridge\_2d}）について示す。
まず曲線の形を見ると、LiP-UCBの曲線は四つの問題すべてで上に凸であり、増加率は時間とともに減少した。これに対して、StoSOOの曲線は階段状に増えた。
次に最終時刻の値を比べると、手法の順位は問題に依存した。
四つすべての問題で、LiP-UCBの平均累積リグレットは、腕数をそろえたGridUCB（腕数 $K$ を、LiP-UCBの統計項に対応するスケール $\eps=(L^d\sigma^2/T)^{1/(d+2)}$ での解像度 $(L/\eps)^d$ に合わせた格子）、Zooming、StoSOOより小さかった。
しかし、粗い格子のGridUCBとの大小関係は問題によって異なり、\texttt{triangle\_peak08}と\texttt{ridge\_2d}ではLiP-UCBが小さく、\texttt{sine\_peak08}と\texttt{single\_peak\_2d\_mid}では大きかった。
この傾向は35通りの組合せ全体でも同じである。すなわち、LiP-UCBのリグレット中央値は、ZoomingとStoSOOに対して35条件すべてで、腕数をそろえたGridUCBに対して20条件で小さかったのに対し、粗い格子のGridUCBに対しては9条件でだけ小さかった（付録~\ref{app:detailed_results}）。その結果、五つの手法の中でのLiP-UCBのリグレット中央値の順位は、1位が9条件、2位が11条件、3位が15条件だった。

\paragraph{解釈}
主比較の結果は二つの点に注意して読む必要がある。
第一に、\(\sigma\)を用いずに粗く選んだ格子は、滑らかな合成問題では強い比較手法である。ただし、その強さは格子の尺度が問題に合っている場合に限られる。LiP-UCBが格子の尺度を選ばずに済む利点は、付録~\ref{app:components}の多重スケールの結果に表れる。
第二に、この比較は、アルゴリズムの設計の違いだけでなく、同じ\(\sigma\)を与えた各手法の解析上の信頼半径の違いも反映する。例えばLiP-UCBの和集合上界（union bound）は、すべてのスケール、セル中心、訪問回数にわたる。

"""
replace_block(r"\paragraph{主な結果}", r"\begin{figure}[t]", main)

aux = r"""\paragraph{補助実験}
付録~\ref{app:detailed_results}の後半と付録~\ref{app:matched}--\ref{app:grid}では、主比較を補う四種類の実験を報告する。
第一は、情報条件を変えた比較である。
報酬範囲だけが既知のBernoulli観測では、全手法がsub-Gaussian上界\(1/2\)を用いる。この条件での七つの問題におけるLiP-UCBの成績は、HOOに対して勝ち3・負け4・未決0、粗い格子のGridUCBに対して勝ち2・負け5・未決0だった（付録~\ref{par:bernoulli-nine}）。
また、反復平均に基づくPS型手法（\(K=465\)回の反復）との比較では、10条件のうちBernoulli観測の\texttt{triangle\_1d}を除く9条件でLiP-UCBの中央値が小さかった（付録~\ref{par:gg-comparison}）。
さらに、対数的な探索スケジュール\(\beta_t=C\log(t+1)\)を全手法で共通にし、係数\(C\)を手法ごとに調整した比較も行った（付録~\ref{app:matched}）。
この比較では、LiP-UCBのリグレット中央値は、\texttt{sine\_1d}ではGridUCBより小さく（比\(0.26\)）、\texttt{triangle\_1d}ではGridUCBより大きかった（比\(1.56\)）。また、試した三つの問題すべてでHOOより大きかった。Bernoulli観測の結果と合わせると、LiP-UCBはいずれの設定でもHOOに優らない。
ただし、この比較は定理の検証ではない。定理とは定数が異なるからである。
第二は、ノイズなし解析の数値的な確認である。
ノイズなしの1次元問題で式\eqref{eq:ps_proxy_noiseless}--\eqref{eq:ps_proxy_argmax_noiseless}のPSを連続領域上で厳密に最大化すると、五つの初期点と二つの同点処理のすべてで、累積リグレットは $T=10^5$ までのすべての時刻で定理~\ref{thm:regret_bound_d_geometric}の上界 $2L$ の $0.6$ 倍以下だった（付録~\ref{par:noiseless-ps-2L}）。

第三は、LiP-UCBの構成要素の寄与である（付録~\ref{app:components}）。
Lipschitz伝播は、低ノイズの場合にだけ、リグレット中央値を検出可能な程度に減らした。
再帰的な区間縮小も、\texttt{sine\_peak08}でリグレット中央値をわずかに減らした。
一方、多重スケール包絡線は、調整用の実行で選んだ固定スケールを上回らなかったが、性能の悪い固定スケールに固定することによる損失は防いだ。
第四は、有限格子の影響である（付録~\ref{app:grid}）。
系~\ref{cor:finite_grid_maximization}の仮定は、検査したすべてのラウンドで成り立った。
また、既定の格子では、ランダムにシフトした格子と許容誤差オラクルのいずれも、リグレット中央値について厳密最大化との差が検出されなかった。
"""
replace_block(r"\paragraph{補助実験}", r"\section{結論}", aux)
p.write_text(s); print("ok")
