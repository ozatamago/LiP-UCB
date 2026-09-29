#!/usr/bin/env python3
"""Audit the anonymous Overleaf project and its compiled PDF for identifiers."""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path
from typing import Iterable

from PIL import Image
from pypdf import PdfReader
from pypdf.generic import ArrayObject, ByteStringObject, DictionaryObject, IndirectObject, StreamObject


ROOT = Path(__file__).resolve().parent
ANONYMOUS_PROJECT = ROOT / "tmlr_anonymous"
ANONYMOUS_PDF = ROOT / "compiled_pdfs" / "LiP-UCB_tmlr_anonymous.pdf"

FORBIDDEN_PATTERNS = {
    "given name": re.compile(rb"yusuke", re.IGNORECASE),
    "family name": re.compile(rb"ozaki", re.IGNORECASE),
    "author account": re.compile(rb"ozatamago", re.IGNORECASE),
    "author email local part": re.compile(rb"inq31294|cliu24", re.IGNORECASE),
    "Japanese affiliation": re.compile(rb"kwansei|riken center|biosystems dynamics", re.IGNORECASE),
    "US affiliation": re.compile(rb"university at albany|state university of new york", re.IGNORECASE),
    "program name": re.compile(rb"advanced general intelligence for science|\bagis\b", re.IGNORECASE),
}
EMAIL_PATTERN = re.compile(rb"[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}", re.IGNORECASE)


def scan_bytes(data: bytes, origin: str, findings: list[str], *, check_email: bool = True) -> None:
    for label, pattern in FORBIDDEN_PATTERNS.items():
        if pattern.search(data):
            findings.append(f"{origin}: {label}")
    if check_email and EMAIL_PATTERN.search(data):
        findings.append(f"{origin}: email address")


def object_payloads(obj: object) -> Iterable[bytes]:
    if isinstance(obj, bytes):
        yield obj
    elif isinstance(obj, ByteStringObject):
        yield bytes(obj)
    elif isinstance(obj, str):
        yield obj.encode("utf-8", errors="ignore")
    elif isinstance(obj, StreamObject):
        stream_type = str(obj.get("/Type", ""))
        stream_subtype = str(obj.get("/Subtype", ""))
        if stream_type == "/Metadata" or stream_subtype == "/XML":
            yield obj.get_data()
        for key, value in obj.items():
            yield from object_payloads(key)
            yield from object_payloads(value)
    elif isinstance(obj, DictionaryObject):
        for key, value in obj.items():
            yield from object_payloads(key)
            yield from object_payloads(value)
    elif isinstance(obj, ArrayObject):
        for value in obj:
            yield from object_payloads(value)


def scan_pdf(path: Path, findings: list[str]) -> None:
    reader = PdfReader(path)
    if reader.metadata:
        scan_bytes(str(reader.metadata).encode("utf-8"), f"{path}: document metadata", findings)

    for page_number, page in enumerate(reader.pages, start=1):
        text = page.extract_text() or ""
        scan_bytes(text.encode("utf-8", errors="ignore"), f"{path}: page {page_number} text", findings)

    object_keys = {(object_id, generation)
                   for generation, object_ids in reader.xref.items()
                   for object_id in object_ids if object_id != 0}
    object_keys.update((object_id, 0) for object_id in reader.xref_objStm)
    for object_id, generation in sorted(object_keys):
        obj = reader.get_object(IndirectObject(object_id, generation, reader))
        if obj is None:
            raise ValueError(f"Unreadable PDF object: {path}: {object_id} {generation}")
        for payload in object_payloads(obj):
            scan_bytes(payload, f"{path}: object {object_id} {generation}", findings)


def scan_png(path: Path, findings: list[str]) -> None:
    with Image.open(path) as image:
        metadata = repr(image.info).encode("utf-8", errors="ignore")
    scan_bytes(metadata, f"{path}: image metadata", findings)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", type=Path, default=ANONYMOUS_PROJECT)
    parser.add_argument("--pdf", type=Path, default=ANONYMOUS_PDF)
    args = parser.parse_args()
    findings: list[str] = []

    main_tex = args.project / "main.tex"
    scan_bytes(main_tex.read_bytes(), str(main_tex), findings)
    for name in ("bib.bib", "main.bbl", "BUILD.txt", "latexmkrc"):
        path = args.project / name
        if path.exists():
            scan_bytes(path.read_bytes(), str(path), findings)

    for path in sorted((args.project / "figures").rglob("*")):
        if path.suffix.lower() == ".pdf":
            scan_pdf(path, findings)
        elif path.suffix.lower() == ".png":
            scan_png(path, findings)

    if not args.pdf.exists():
        findings.append(f"missing compiled anonymous PDF: {args.pdf}")
    else:
        scan_pdf(args.pdf, findings)

    if findings:
        print("ANONYMITY AUDIT: FAIL")
        for finding in sorted(set(findings)):
            print(f"- {finding}")
        return 1

    print("ANONYMITY AUDIT: PASS")
    print(f"- source: {main_tex}")
    print(f"- figures: {args.project / 'figures'}")
    print(f"- compiled PDF: {args.pdf}")
    print("- PDF parsing failures are fatal; compressed objects are included.")
    print("- Rasterized lettering requires separate visual inspection.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
