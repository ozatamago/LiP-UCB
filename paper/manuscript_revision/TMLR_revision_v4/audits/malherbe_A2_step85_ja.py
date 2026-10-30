"""v4 step 85 (Japanese): Malherbe & Vayatis cited as one reference (arXiv v3, extended version of the ICML 2017 paper;
Proposition 5 for both statement and proof); Appendix A.2 rewritten (disclaimers → one positive sentence, alpha' related
to the alpha of Table 1, "包絡線が f を上から抑えること", "PSアルゴリズム").
Every replacement must match exactly once.
"""
import pathlib

root = pathlib.Path(__file__).resolve().parents[1] / "japanese_reference"
P, B = root / "main.tex", root / "bib.bib"
t, b = P.read_text(encoding="utf-8"), B.read_text(encoding="utf-8")


def sub(s, old, new):
    assert s.count(old) == 1, (old[:60], s.count(old))
    return s.replace(old, new)


# Bibliography: one entry.
i = b.index("@inproceedings{malherbe2017,")
j = b.index("@article{bull2011ego,", i)
b = b[:i] + r"""@misc{malherbe2017,
  author = {C{\'e}dric Malherbe and Nicolas Vayatis},
  title = {Global optimization of {L}ipschitz functions},
  year = {2017}, eprint = {1703.02628}, archivePrefix = {arXiv},
  note = {Version 3. Extended version of the paper in Proceedings of the 34th International Conference on Machine Learning (ICML 2017)},
  url = {https://arxiv.org/abs/1703.02628}
}

""" + b[j:]
assert "malherbe2017appendix" not in b

# Main text and Appendix A.1.
t = sub(t, "\\citet[ICML版命題~6]{malherbe2017}と同種の局所的なピーク", "\\citet[命題~5]{malherbe2017}と同種の局所的なピーク")
t = sub(t, "\\citet[ICML版命題~6]{malherbe2017}は、Lipschitz定数が", "\\citet[命題~5]{malherbe2017}は、Lipschitz定数が")
t = sub(t, "その証明\\citep[arXiv版命題~5]{malherbe2017appendix}で用いるピーク関数", "その証明で用いるピーク関数")

# Appendix A.2.
t = sub(t, "\\subsection{反復平均Piyavskii--Shubertアルゴリズムとの保証の比較}", "\\subsection{反復平均PSアルゴリズムとの保証の比較}")
t = sub(t, "その経験平均をノイズなし関数値としてPiyavskii--Shubertアルゴリズムに渡す構成", "その経験平均をノイズなし関数値としてPSアルゴリズムに渡す構成")
t = sub(t, "に対して $\\mathbb E[R_T]\\le\\widetilde O(T^{(1+\\alpha')/(1+2\\alpha')})$ を与える。\n",
        "に対して $\\mathbb E[R_T]\\le\\widetilde O(T^{(1+\\alpha')/(1+2\\alpha')})$ を与える。表~\\ref{tab:regret_comparison_combined}の欄は、$\\alpha'=\\alpha/d$ とした値である（$d=1$ では $\\alpha'=\\alpha$）。\n")
t = sub(t, "したがって、本研究は同論文より良いホライズン指数を主張しない。\n"
           "違いは保証の形式にある。同論文はi.i.d.\\ Gaussianノイズの下で期待リグレットを抑え、本研究は条件付きsub-Gaussianノイズの下で、包絡線の被覆性とリグレット上界を少なくとも $1-\\delta$ の確率で保証する。\n"
           "仮定の異なる設定まで含めた優越性は主張しない。\n",
        "したがって、両者の違いはホライズン指数ではなく保証の形式にある。同論文はi.i.d.\\ Gaussianノイズの下で期待リグレットを抑え、本研究は条件付きsub-Gaussianノイズの下で、"
        "包絡線が $f$ を上から抑えること（補題~\\ref{lem:validity_interval_tightening}）とリグレット上界を、少なくとも $1-\\delta$ の確率で保証する。\n")
assert "malherbe2017appendix" not in t and "ICML版" not in t
P.write_text(t, encoding="utf-8")
B.write_text(b, encoding="utf-8")
print("ok")
