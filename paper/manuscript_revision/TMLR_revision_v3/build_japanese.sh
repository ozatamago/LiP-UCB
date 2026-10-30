#!/bin/sh
set -eu
project_root=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
cache_dir="/private/tmp/lipucb-v3-texcache"
mkdir -p "$cache_dir" "$project_root/audits" "$project_root/compiled_pdfs"
export LC_ALL=C LANG=C TEXMFVAR="$cache_dir" TEXMFCACHE="$cache_dir"
cd "$project_root/japanese_reference"
latexmk -lualatex -interaction=nonstopmode -halt-on-error -file-line-error main.tex > "$project_root/audits/japanese_build.log" 2>&1
cp main.pdf "$project_root/compiled_pdfs/LiP-UCB_japanese_reference.pdf"
