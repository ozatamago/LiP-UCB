"""v4 step 51 (Japanese): text after Corollary 4.4 explains why the order is kept and how fine the grid must be;
the "sufficient, not necessary" disclaimer after the proof sketch is removed.
Every replacement must match exactly once.
"""
import pathlib

P = pathlib.Path(__file__).resolve().parents[1] / "japanese_reference" / "main.tex"
t = P.read_text(encoding="utf-8")


def sub(old, new):
    global t
    assert t.count(old) == 1, (old[:60], t.count(old))
    t = t.replace(old, new)


sub("証明は付録~\\ref{v3:proof-grid}に示す。\n"
    "この系は、格子版と厳密版を独立に実行した際のリグレット差を抑える主張ではない。\n"
    "評価するのは、近似最大化を行う実行そのものの $R_T$ である。\n",
    "証明は付録~\\ref{v3:proof-grid}に示す。\n"
    "近似最大化による誤差は1ラウンドあたり $\\zeta\\le\\eps_M/4$ であり、その総和は定理~\\ref{thm:regret_bound_local_threshold_maintext}の上界の次数に吸収される。\n"
    "間隔 $h$ の立方格子では $\\rho(\\mathcal G)=h\\sqrt d/2$ なので、条件は $h\\le\\eps_M/(2\\sqrt d\\,L)$ となり、"
    "必要な格子点の数は最も細かいスケールのセル数と同じ $\\eps_M^{-d}$ の次数である。\n")
sub("\n系~\\ref{cor:finite_grid_maximization}の条件は同じ次数を保証する十分条件であり、必要条件とは主張しない。\n", "\n")
P.write_text(t, encoding="utf-8")
print("ok")
