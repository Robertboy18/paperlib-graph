#!/bin/bash
# Fetch (or refresh) every paper of Google DeepMind's formal-papers-* repositories: shallow clones, one repository at a
# time. With --meta only each paper's formalization.yaml is checked out; by default the Lean sources too (to read which
# PaperLib modules each paper imports). Usage: fetch_papers.sh <dir> [--meta]
set -u
D="$1"; MODE="${2:-}"; mkdir -p "$D"; cd "$D" || exit 1
repos=$(gh api 'orgs/google-deepmind/repos?per_page=100' --paginate --jq '.[] | select(.name|startswith("formal-papers-")) | .name' | sort)
for r in $repos; do
  if [ -d "$r/.git" ]; then
    git -C "$r" fetch -q --depth 1 origin main && git -C "$r" reset -q --hard origin/main
  else
    git clone -q --depth 1 --filter=blob:none --no-checkout "https://github.com/google-deepmind/$r.git" "$r" || { echo "$r: clone failed"; continue; }
    if [ "$MODE" = "--meta" ]; then
      git -C "$r" sparse-checkout set --no-cone '/*/*/formalization.yaml' '/*/*/*/formalization.yaml' >/dev/null 2>&1
    else
      git -C "$r" sparse-checkout set --no-cone '/*/*/formalization.yaml' '/*/*/*/formalization.yaml' '*.lean' >/dev/null 2>&1
    fi
    git -C "$r" checkout -q main 2>/dev/null || git -C "$r" checkout -q
  fi
  echo "$r: $(find "$r" -name formalization.yaml | wc -l) papers, $(find "$r" -name '*.lean' | wc -l) Lean files"
done
