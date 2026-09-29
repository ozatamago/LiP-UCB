#!/usr/bin/env python3
"""Package each submission project separately, including only used assets."""

from pathlib import Path
import hashlib
import json
import re
import zipfile


ROOT = Path(__file__).resolve().parent


def build_archive(project_name: str) -> dict:
    project = ROOT / project_name
    source = (project / "main.tex").read_text()
    files = {Path(name) for name in (
        "main.tex", "bib.bib", "main.bbl", "tmlr.sty", "fancyhdr.sty", "latexmkrc"
    )}
    for name in re.findall(r"\\includegraphics(?:\[[^\]]*\])?\{([^}]+)\}", source):
        path = Path(name)
        if not (project / path).is_file():
            candidates = [path.with_suffix(ext) for ext in (".pdf", ".png", ".jpg")
                          if (project / path.with_suffix(ext)).is_file()]
            if len(candidates) != 1:
                raise ValueError(f"Cannot resolve graphic: {name}")
            path = candidates[0]
        if path.is_absolute() or ".." in path.parts:
            raise ValueError(f"External dependency: {name}")
        files.add(path)
    if re.search(r"\\(?:input|include)\s*\{", source):
        raise ValueError("Resolve included TeX sources before packaging")
    payloads = {str(path): (project / path).read_bytes() for path in sorted(files)}
    payloads["BUILD.txt"] = (
        "Compile main.tex with LuaLaTeX and BibTeX, or use latexmk -lualatex main.tex.\n"
        "This archive contains manuscript sources and the referenced figures only.\n"
        "It does not contain experiment code or raw data.\n"
        "For TMLR review, upload the compiled anonymous PDF to the manuscript field.\n"
    ).encode()
    manifest = {name: hashlib.sha256(data).hexdigest() for name, data in payloads.items()}
    payloads["SHA256SUMS.json"] = (json.dumps(manifest, indent=2) + "\n").encode()
    output = ROOT / "submission_packages"
    output.mkdir(exist_ok=True)
    archive_path = output / f"LiP-UCB_{project_name}_sources.zip"
    with zipfile.ZipFile(archive_path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for name, data in payloads.items():
            entry = zipfile.ZipInfo(name, date_time=(2026, 9, 29, 0, 0, 0))
            entry.compress_type = zipfile.ZIP_DEFLATED
            entry.external_attr = 0o644 << 16
            archive.writestr(entry, data)
    with zipfile.ZipFile(archive_path) as archive:
        assert archive.testzip() is None
        for name, digest in manifest.items():
            assert hashlib.sha256(archive.read(name)).hexdigest() == digest
    return {"file": archive_path.name, "bytes": archive_path.stat().st_size,
            "sha256": hashlib.sha256(archive_path.read_bytes()).hexdigest(),
            "members": len(payloads)}


if __name__ == "__main__":
    print(json.dumps([build_archive(name) for name in
                     ("tmlr_anonymous", "arxiv_preprint")], indent=2))
