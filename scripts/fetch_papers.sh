#!/bin/bash
# Fetch only the formalization.yaml of every paper in Google DeepMind's formal-papers-* repositories (one repository at
# a time, partial clones, nothing else checked out). Usage: fetch_papers.sh <dir>
set -u
D="$1"; mkdir -p "$D"; cd "$D" || exit 1
repos=$(gh api 'orgs/google-deepmind/repos?per_page=100' --paginate --jq '.[] | select(.name|startswith("formal-papers-")) | .name' | sort)
for r in $repos; do
  if [ -d "$r/.git" ]; then echo "$r: already here"; continue; fi
  git clone -q --depth 1 --filter=blob:none --no-checkout "https://github.com/google-deepmind/$r.git" "$r" || { echo "$r: clone failed"; continue; }
  git -C "$r" sparse-checkout set --no-cone '/*/*/formalization.yaml' '/*/*/*/formalization.yaml' >/dev/null 2>&1
  git -C "$r" checkout -q 2>/dev/null || git -C "$r" checkout -q main
  echo "$r: $(find "$r" -name formalization.yaml | wc -l) papers"
done
