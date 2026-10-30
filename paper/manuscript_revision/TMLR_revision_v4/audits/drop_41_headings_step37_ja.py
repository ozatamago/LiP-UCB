"""v4 step 37 (Japanese): remove the three run-in headings of Section 4.1 (paragraph breaks are kept).
Every replacement must match exactly once.
"""
import pathlib

P = pathlib.Path(__file__).resolve().parents[1] / "japanese_reference" / "main.tex"
t = P.read_text(encoding="utf-8")
for h in ["\\paragraph{複数スケールのセル}\n", "\\paragraph{セルごとの上側信頼限界}\n", "\\paragraph{Lipschitz伝播と上側包絡線}\n"]:
    assert t.count(h) == 1, h
    t = t.replace(h, "")
P.write_text(t, encoding="utf-8")
print("ok")
