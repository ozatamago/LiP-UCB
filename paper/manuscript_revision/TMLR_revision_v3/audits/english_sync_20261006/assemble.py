"""Assemble tmlr_anonymous/main.tex from the English preamble (lines 1-173 of the pre-sync file)
and the nine translated chunks in out/."""
from pathlib import Path
import re, sys
H = Path(__file__).resolve().parent
V3 = H.parent.parent
pre = Path(H / "en_main_before_sync.tex").read_text().split("\n")[:173]
order = ["en_1_front", "en_2_setting_noiseless", "en_3_noisy", "en_4_exp_concl", "en_5_appA",
         "en_6_appB", "en_7_appC", "en_8_appD", "en_9_appEFG"]
parts = []
for name in order:
    f = H / "out" / f"{name}.tex"
    if not f.exists():
        sys.exit(f"missing {f}")
    parts.append(f.read_text().rstrip("\n"))
text = "\n".join(pre) + "\n" + "\n\n".join(parts) + "\n"
# sanity checks
assert text.count("\\begin{document}") == 1 and text.count("\\end{document}") == 1, "document env"
assert text.count("\\appendix") == 1, "appendix count"
assert text.count("\\bibliography{bib}") == 1, "bibliography count"
ja = (V3 / "japanese_reference/main.tex").read_text()
lab_ja = set(re.findall(r"\\label\{([^}]+)\}", ja)); lab_en = set(re.findall(r"\\label\{([^}]+)\}", text))
ref_en = set(re.findall(r"\\(?:ref|eqref|autoref|cref)\{([^}]+)\}", text))
print("labels only in JA:", sorted(lab_ja - lab_en)[:40])
print("labels only in EN:", sorted(lab_en - lab_ja)[:40])
print("refs in EN without label:", sorted(ref_en - lab_en)[:40])
jp = re.findall(r"[\u3040-\u30ff\u4e00-\u9fff]", text)
print("Japanese characters remaining in EN:", len(jp))
if jp:
    for m in re.finditer(r"[^\n]*[\u3040-\u30ff\u4e00-\u9fff][^\n]*", text):
        print("  JP LINE:", m.group(0)[:120]); 
(V3 / "tmlr_anonymous/main.tex").write_text(text)
print("wrote tmlr_anonymous/main.tex,", text.count("\n"), "lines")
