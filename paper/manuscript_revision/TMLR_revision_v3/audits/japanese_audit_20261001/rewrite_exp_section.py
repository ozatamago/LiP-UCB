import pathlib
p = pathlib.Path("japanese_reference/main.tex")
s = p.read_text()

def rep(old, new):
    global s
    assert s.count(old) == 1, (s.count(old), old[:60])
    s = s.replace(old, new)

# 1. 設定段落の並べ直し
rep(r"""主比較では、LiP-UCB、GridUCB、Zooming、StoSOOの信頼半径に観測モデルのsub-Gaussianパラメータ\(\sigma\)を与えた。
主比較の対象は、一様離散化と有限腕UCBの組合せであるGridUCB~\citep{kleinberg2004continuum,auer2007continuous}の二つの変種（粗い格子のものと、LiP-UCBの最も細かいスケールと腕数をそろえたもの）、Zooming~\citep{kleinberg2008metric,kleinberg2019metric}、StoSOO~\citep{valko2013stoso}の四つである。
HOO~\citep{bubeck2011xarmed}、HCT~\citep{azar2014hct}、POO~\citep{grill2015poo}、GPO(HCT)~\citep{shang2019general_parallel_optimization}の解析は報酬範囲\([0,1]\)を前提とし、\(\sigma\)を持たない。これらの四手法とは、全手法が同じ情報を持つ二つの設定で比較した。反復平均に基づくPS型手法~\citep{gokcesu2024ps_aaai}とは、1次元の二つの問題で比較した。
HOO、HCT、GPO(HCT)、POO、StoSOOの実装は、PyXAB~\citep{li2023pyxab}に基づく。
各手法の信頼半径、分割、および最大化の設定を付録~\ref{app:experimental_implementation_details}に示す。
LiP-UCBは、上側包絡線\(\overline f_t\)を有限格子上で最大化した。
問題の定義、実装の詳細、統計的手法、および問題と観測モデルの全35通りの組合せに対する結果は、付録~\ref{app:experimental_implementation_details}に示す。
""",
r"""主比較の対象は、一様離散化と有限腕UCBの組合せであるGridUCB~\citep{kleinberg2004continuum,auer2007continuous}の二つの変種（粗い格子のものと、LiP-UCBの最も細かいスケールと腕数をそろえたもの）、Zooming~\citep{kleinberg2008metric,kleinberg2019metric}、StoSOO~\citep{valko2013stoso}の四つであり、LiP-UCBを含む五つの手法すべての信頼半径に観測モデルのsub-Gaussianパラメータ\(\sigma\)を与えた。
HOO~\citep{bubeck2011xarmed}、HCT~\citep{azar2014hct}、POO~\citep{grill2015poo}、GPO(HCT)~\citep{shang2019general_parallel_optimization}の解析は報酬範囲\([0,1]\)を前提とし、\(\sigma\)を持たない。これらの四手法とは、全手法が同じ情報を持つ二つの設定で比較した。反復平均に基づくPS型手法~\citep{gokcesu2024ps_aaai}とは、1次元の二つの問題で比較した。
LiP-UCBは上側包絡線\(\overline f_t\)を有限格子上で最大化し、HOO、HCT、POO、GPO(HCT)、StoSOOの実装はPyXAB~\citep{li2023pyxab}に基づく。
問題の定義、各手法の信頼半径・分割・最大化の設定、統計的手法、および問題と観測モデルの全35通りの組合せに対する結果は、付録~\ref{app:experimental_implementation_details}に示す。
""")

# 4. 順位の定義 + 2. 解釈の分離
rep(r"""五つの手法の中でのLiP-UCBの順位は、1位が9条件、2位が11条件、3位が15条件だった。
\(\sigma\)を用いずに粗く選んだ格子は、滑らかな合成問題では強い比較手法である。LiP-UCBが格子の尺度を選ばずに済む利点は、付録~\ref{app:components}の多重スケールの結果に表れる。
LiP-UCBの和集合上界（union bound）は、すべてのスケール、セル中心、訪問回数にわたる。
この比較は、同じ\(\sigma\)を与えた各手法の解析上の信頼半径の違いも反映する。
""",
r"""五つの手法の中でのLiP-UCBのリグレット中央値の順位は、1位が9条件、2位が11条件、3位が15条件だった。

\paragraph{解釈}
主比較の結果は二つの点に注意して読む必要がある。
第一に、\(\sigma\)を用いずに粗く選んだ格子は、滑らかな合成問題では強い比較手法である。LiP-UCBが格子の尺度を選ばずに済む利点は、付録~\ref{app:components}の多重スケールの結果に表れる。
第二に、この比較は、同じ\(\sigma\)を与えた各手法の解析上の信頼半径の違いも反映する。例えばLiP-UCBの和集合上界（union bound）は、すべてのスケール、セル中心、訪問回数にわたる。
""")
p.write_text(s)
print("ok")
