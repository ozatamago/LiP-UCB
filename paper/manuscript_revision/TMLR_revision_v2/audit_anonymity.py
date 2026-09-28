#!/usr/bin/env python3
"""Audit the anonymous Overleaf project and its compiled PDF for identifiers."""

from __future__ import annotations

import re
import sys
from pathlib import Path
from typing import Iterable

from PIL import Image
from pypdf import PdfReader
from pypdf.generic import ArrayObject, ByteStringObject, DictionaryObject, StreamObject


ROOT = Path(__file__).resolve().parent
ANONYMOUS_PROJECT = ROOT / "tmlr_anonymous"
ANONYMOUS_PDF = ROOT / "compiled_pdfs" / "LiP-UCB_tmlr_anonymous.pdf"

FORBIDDEN_PATTERNS = {
    "given name": re.compile(rb"yusuke", re.IGNORECASE),
    "family name": re.compile(rb"ozaki", re.IGNORECASE),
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
            try:
                yield obj.get_data()
            except Exception:
                pass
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
        try:
            text = page.extract_text() or ""
        except Exception:
            text = ""
        scan_bytes(text.encode("utf-8", errors="ignore"), f"{path}: page {page_number} text", findings)

    for generation, object_ids in reader.xref.items():
        for object_id in object_ids:
            try:
                obj = reader.get_object(object_id, generation)
            except TypeError:
                from pypdf.generic import IndirectObject

                try:
                    obj = reader.get_object(IndirectObject(object_id, generation, reader))
                except Exception:
                    continue
            except Exception:
                continue
            for payload in object_payloads(obj):
                scan_bytes(payload, f"{path}: object {object_id} {generation}", findings)


def scan_png(path: Path, findings: list[str]) -> None:
    with Image.open(path) as image:
        metadata = repr(image.info).encode("utf-8", errors="ignore")
    scan_bytes(metadata, f"{path}: image metadata", findings)


def main() -> int:
    findings: list[str] = []

    main_tex = ANONYMOUS_PROJECT / "main.tex"
    scan_bytes(main_tex.read_bytes(), str(main_tex), findings)

    for path in sorted((ANONYMOUS_PROJECT / "figures").rglob("*")):
        if path.suffix.lower() == ".pdf":
            scan_pdf(path, findings)
        elif path.suffix.lower() == ".png":
            scan_png(path, findings)

    if not ANONYMOUS_PDF.exists():
        findings.append(f"missing compiled anonymous PDF: {ANONYMOUS_PDF}")
    else:
        scan_pdf(ANONYMOUS_PDF, findings)

    if findings:
        print("ANONYMITY AUDIT: FAIL")
        for finding in sorted(set(findings)):
            print(f"- {finding}")
        return 1

    print("ANONYMITY AUDIT: PASS")
    print(f"- source: {main_tex}")
    print(f"- figures: {ANONYMOUS_PROJECT / 'figures'}")
    print(f"- compiled PDF: {ANONYMOUS_PDF}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
