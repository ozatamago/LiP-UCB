"""v4 step 3: add the Gaussian-noise lower bound (end of App. C) and the
examination of Singh (2021), Lemma 8 / Theorem 9 (end of App. A).
Main text is not changed. Run once, after revise_experiment_mentions.py."""
import pathlib
ROOT = pathlib.Path(__file__).resolve().parents[1]
A = ROOT / "audits"
CFG = {
    "tmlr_anonymous": dict(
        appA=A / "step3_en_appA.tex", appC=A / "step3_en_appC.tex",
        anchorA="\\section{Proofs for the Noiseless Analysis}\\label{app:noiseless_proofs}",
        singh_end="so the table omits $L$ in these entries.",
        pointer=" Our examination of the proof of that theorem is given in Appendix~\\ref{app:singh_lower_bound_proof}.",
    ),
    "japanese_reference": dict(
        appA=A / "step3_ja_appA.tex", appC=A / "step3_ja_appC.tex",
        anchorA="\\section{ノイズなし解析の証明}\\label{app:noiseless_proofs}",
        singh_end="表でも $L$ を書かない。",
        pointer="同定理の証明に関する本稿の検討は付録~\\ref{app:singh_lower_bound_proof}に述べる。",
    ),
}
END = "\\FloatBarrier\n\\end{document}"
BIB = r"""
@book{lattimore2020bandit,
  author    = {Lattimore, Tor and Szepesv{\'a}ri, Csaba},
  title     = {Bandit Algorithms},
  publisher = {Cambridge University Press},
  year      = {2020}
}

@book{tsybakov2009,
  author    = {Tsybakov, Alexandre B.},
  title     = {Introduction to Nonparametric Estimation},
  series    = {Springer Series in Statistics},
  publisher = {Springer},
  address   = {New York},
  year      = {2009},
  doi       = {10.1007/b13794}
}

@misc{scarlett2019fano,
  author        = {Scarlett, Jonathan and Cevher, Volkan},
  title         = {An Introductory Guide to {F}ano's Inequality with Applications in Statistical Estimation},
  year          = {2019},
  eprint        = {1901.00555},
  archiveprefix = {arXiv},
  primaryclass  = {cs.IT},
  note          = {arXiv:1901.00555}
}
"""
for d, c in CFG.items():
    p = ROOT / d / "main.tex"
    t = p.read_text(encoding="utf-8")
    for key in ("anchorA", "singh_end"):
        assert t.count(c[key]) == 1, (d, key)
    assert t.count(END) == 1, (d, "END")
    t = t.replace(c["singh_end"], c["singh_end"] + c["pointer"])
    t = t.replace(c["anchorA"], c["appA"].read_text(encoding="utf-8") + "\n" + c["anchorA"])
    t = t.replace(END, c["appC"].read_text(encoding="utf-8") + "\n" + END)
    p.write_text(t, encoding="utf-8")
    b = ROOT / d / "bib.bib"
    bt = b.read_text(encoding="utf-8")
    assert "lattimore2020bandit" not in bt
    b.write_text(bt.rstrip("\n") + "\n" + BIB, encoding="utf-8")
print("ok")
