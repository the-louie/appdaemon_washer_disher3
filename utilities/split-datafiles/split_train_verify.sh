#!/usr/bin/env bash
# Split data/*.parquet randomly into data/train and data/verify (equal count each). Run from project root.
[ -d data ] || { echo "Run from project root (directory 'data' not found)."; exit 1; }
tmp=$(mktemp) || exit 1
trap 'rm -f "$tmp"' EXIT
a=()
for f in data/*.parquet; do
  [ -f "$f" ] && a+=("$f")
done
[ ${#a[@]} -eq 0 ] && { echo "No data/*.parquet files."; exit 0; }
mkdir -p data/train data/verify
printf '%s\n' "${a[@]}" | shuf > "$tmp"
h=$((${#a[@]} / 2))
while IFS= read -r f; do mv "$f" data/train/; done < <(head -n "$h" "$tmp")
while IFS= read -r f; do mv "$f" data/verify/; done < <(tail -n +$((h + 1)) "$tmp")
