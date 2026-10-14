"""A Japanese font matplotlib can actually embed in a PDF.

The obvious choice on macOS, Hiragino, ships as a TrueType *collection*
(.ttc). matplotlib declares `pdf.fonttype: 42` and then cannot subset a
collection correctly, so the glyphs reach the file with a broken cmap: Preview
guesses well enough to look right, and Adobe Acrobat renders the Japanese as
gibberish or drops it. The failure is invisible unless the PDF is opened in
Acrobat, which is how it survived several rounds of figures here.

IPAex Gothic ships with TeX Live as a single .ttf, so the declared font type
and the embedded file agree. `pdffonts` reports `CID TrueType ... emb yes sub
yes uni yes` and no type mismatch, and the text extracts with `pdftotext`.

Harano Aji Gothic (the family the LaTeX documents set) would match the body
text, but it is OpenType/CFF: it embeds and extracts correctly, yet leaves a
"Mismatch between font type and embedded font file" in the file because
matplotlib still labels it TrueType. Not worth the risk for a figure label.
"""

from __future__ import annotations

from pathlib import Path

import matplotlib.font_manager as fm

CANDIDATES = (
    "/usr/local/texlive/2024/texmf-dist/fonts/truetype/public/ipaex/ipaexg.ttf",
    "/usr/local/texlive/2023/texmf-dist/fonts/truetype/public/ipaex/ipaexg.ttf",
    "/Library/Fonts/ipaexg.ttf",
)


def japanese_family() -> str:
    """Register an embeddable Japanese font and return its family name.

    Raising rather than falling back is deliberate. A silent fallback to
    Hiragino reintroduces exactly the bug this module exists to prevent, and
    it would not be noticed until someone opened the PDF in Acrobat.
    """
    for candidate in CANDIDATES:
        path = Path(candidate)
        if path.exists():
            fm.fontManager.addfont(str(path))
            return fm.FontProperties(fname=str(path)).get_name()
    raise FileNotFoundError(
        "no embeddable Japanese TrueType font found; looked for "
        + ", ".join(CANDIDATES)
        + ". A .ttc such as Hiragino is not a substitute: matplotlib cannot "
          "subset a collection for pdf.fonttype 42 and Acrobat will not "
          "render the result.")
