"""Remove experimental sections and all figures from the v3 sources (v4 step 1).

Prose outside the removed blocks is left unchanged. Run once on fresh copies of
the v3 main.tex files; the script refuses to run if a marker is missing.
"""
import json
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[1]

# (start marker, end marker): the block from the start line up to, but not
# including, the end line is removed.
BLOCKS = {
    "tmlr_anonymous/main.tex": [
        (r"\section{Experiments}", r"\section{Conclusion}"),
        (r"\subsubsection{Visualizing Irreversible Candidate Rejection}",
         r"\subsubsection{Theoretical Interpretation and Scope of the Claims}"),
        (r"\section{Experimental Implementation and Detailed Results}", r"\FloatBarrier"),
    ],
    "japanese_reference/main.tex": [
        (r"\section{実験}", r"\section{結論}"),
        (r"\subsubsection{不可逆な候補棄却の可視化}",
         r"\subsubsection{理論的な解釈と主張の限界}"),
        (r"\section{実験の実装と詳細な結果}", r"\FloatBarrier"),
    ],
}


def line_index(lines, marker, start=0):
    hits = [i for i in range(start, len(lines)) if lines[i].startswith(marker)]
    if len(hits) != 1 and not (marker == r"\FloatBarrier" and hits):
        raise SystemExit(f"marker {marker!r}: {len(hits)} hits")
    return hits[-1] if marker == r"\FloatBarrier" else hits[0]


def remove_remaining_figures(text):
    pattern = re.compile(r"\\begin\{(figure\*?)\}.*?\\end\{\1\}\n", re.S)
    removed = pattern.findall(text)
    return pattern.sub("", text), len(removed)


report = {}
for rel, blocks in BLOCKS.items():
    path = ROOT / rel
    lines = path.read_text(encoding="utf-8").splitlines(keepends=True)
    entry = []
    for start_marker, end_marker in blocks:
        s = line_index(lines, start_marker)
        e = line_index(lines, end_marker, s + 1)
        removed = lines[s:e]
        labels = re.findall(r"\\label\{([^}]+)\}", "".join(removed))
        entry.append({"block": start_marker, "lines": e - s, "labels": labels})
        lines[s:e] = []
    text = "".join(lines)
    labels_in_figs = re.findall(
        r"\\begin\{figure\*?\}.*?\\label\{([^}]+)\}.*?\\end\{figure\*?\}", text, re.S)
    text, nfig = remove_remaining_figures(text)
    entry.append({"block": "remaining figure environments", "count": nfig,
                  "labels": labels_in_figs})
    assert "\\includegraphics" not in text
    path.write_text(text, encoding="utf-8")
    report[rel] = entry

out = ROOT / "audits" / "remove_experiments_report.json"
out.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps(report, ensure_ascii=False, indent=2))
