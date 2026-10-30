"""List numbered equations and theorem-like statements that are never referenced."""
import re, sys
f = sys.argv[1]
t = open(f, encoding="utf-8").read()
body = t[t.index("\\begin{document}"):]
refs = set()
for m in re.finditer(r"\\(?:ref|eqref|cref|Cref|autoref)\{([^}]+)\}", body):
    refs.update(k.strip() for k in m.group(1).split(","))
line = lambda pos: t[:t.index("\\begin{document}") + pos].count("\n") + 1
print("== numbered equation rows without a referenced label")
for m in re.finditer(r"\\begin\{(equation|align|gather|multline|eqnarray)\}(.*?)\\end\{\1\}", body, re.S):
    env, inner = m.group(1), m.group(2)
    rows = [inner] if env in ("equation", "multline") else re.split(r"\\\\(?:\[[^]]*\])?\s*\n", inner)
    for r in rows:
        if re.search(r"\\(notag|nonumber)\b", r):
            continue
        labs = re.findall(r"\\label\{([^}]+)\}", r)
        if not labs:
            print(f"  L{line(m.start())}: {env} row WITHOUT label: {r.strip()[:70]!r}")
        elif not any(l in refs for l in labs):
            print(f"  L{line(m.start())}: {env} label {labs} NOT referenced")
print("== theorem-like environments whose label is never referenced")
for m in re.finditer(r"\\begin\{(theorem|lemma|proposition|corollary|remark|definition|assumption)\}(\[[^\]]*\])?\s*(\\label\{([^}]+)\})?", body):
    env, title, lab = m.group(1), (m.group(2) or ""), m.group(4)
    if lab is None:
        print(f"  L{line(m.start())}: {env}{title} has NO label")
    elif lab not in refs:
        print(f"  L{line(m.start())}: {env}{title} label {lab} NOT referenced")
