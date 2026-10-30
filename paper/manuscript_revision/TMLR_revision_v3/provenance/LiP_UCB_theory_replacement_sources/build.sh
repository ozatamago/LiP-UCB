#!/usr/bin/env bash
# Compile the Japanese proof collection and resolve all cross-references.
set -euo pipefail
cd "$(dirname "$0")"
command -v xelatex >/dev/null 2>&1 || { echo 'XeLaTeX is required.' >&2; exit 1; }
output_dir="${1:-build}"
mkdir -p "$output_dir"
for pass in 1 2 3; do
  xelatex -interaction=nonstopmode -halt-on-error -output-directory="$output_dir" main.tex \
    > "$output_dir/build-pass-$pass.txt" 2>&1
done
printf 'PDF: %s/main.pdf\n' "$output_dir"
