#!/bin/sh
# Build the arXiv preprint with pdfLaTeX (the engine arXiv uses).
set -eu
project_root=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
cache_dir="/private/tmp/lipucb-v4-texcache"
mkdir -p "$cache_dir" "$project_root/audits" "$project_root/compiled_pdfs"
export LC_ALL=C LANG=C TEXMFVAR="$cache_dir" TEXMFCACHE="$cache_dir"
cd "$project_root/arxiv_preprint"
latexmk -pdf -interaction=nonstopmode -halt-on-error -file-line-error main.tex > "$project_root/audits/arxiv_build.log" 2>&1
cp main.pdf "$project_root/compiled_pdfs/LiP-UCB_arxiv_preprint.pdf"
