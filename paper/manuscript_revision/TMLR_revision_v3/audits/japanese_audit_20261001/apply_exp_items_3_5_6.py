import pathlib, re
p = pathlib.Path("japanese_reference/main.tex"); s = p.read_text()
def rep(old, new):
    global s
    assert s.count(old) == 1, (s.count(old), old[:70]); s = s.replace(old, new)
# 3. 図1の曲線の形
rep(r"""手法の順位は問題に依存した。
四つすべての問題で、LiP-UCBの平均累積リグレットは""",
r"""手法の順位は問題に依存した。
四つの問題でLiP-UCBの曲線は上に凸で、増加率は時間とともに減少した。一方、StoSOOの曲線は階段状に増えた。
四つすべての問題で、LiP-UCBの平均累積リグレットは""")
# 6. Bernoulli の勝敗（順序を明示、GridUCB coarse を追加）
rep(r"""七つの問題におけるLiP-UCBのHOOに対する勝・負・未決は3・4・0だった（付録~\ref{par:bernoulli-nine}）。""",
r"""七つの問題におけるLiP-UCBの成績は、HOOに対して勝ち3・負け4・未決0、粗い格子のGridUCBに対して勝ち2・負け5・未決0だった（付録~\ref{par:bernoulli-nine}）。""")
# 5. GG 比較を40シードへ
rep(r"""\texttt{triangle\_1d}と\texttt{sine\_1d}の五つの観測モデルで実行した（シード\(0,\ldots,19\)）。""",
r"""\texttt{triangle\_1d}と\texttt{sine\_1d}の五つの観測モデルで実行した（シード\(0,\ldots,39\)）。""")
rep(r"""\(T=10^4\)、シード\(0,\ldots,19\)の20回の実行における中央値。""",
r"""\(T=10^4\)、シード\(0,\ldots,39\)の40回の実行における中央値。""")
new_body = pathlib.Path("../../../results/gg_seeds20_39_20261006/gg_table_40.tex").read_text().strip()
m = re.search(r"\\label\{tab:gg-comparison\}\n(\\begin\{tabular\}.*?\\end\{tabular\})", s, re.S)
assert m; s = s[:m.start(1)] + new_body + s[m.end(1):]
p.write_text(s); print("ok")
