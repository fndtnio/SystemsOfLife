#!/usr/bin/env bash
#
# sync-languages.sh — vendor each diagram language's engine (and, for the
# published languages, its spec and the example models the book embeds) from
# GitHub into src/diagrams/<slug>/.
#
# The language repos on github.com/fndtnio are the source of truth. This book
# only *hosts* the runnable players; tests, package manifests, and the unused
# example gallery stay on GitHub. Run whenever a language repo has changed:
#
#   ./sync-languages.sh
#
# Each language vendors an EXPLICIT allowlist (the *_FILES arrays below), paths
# relative to the repo root. To vendor a newly added player, runtime file, or
# example, add its path to the array. This script copies; it does not prune, so
# to drop a file also delete it from src/diagrams/<slug>/.
#
# Book-owned content is authored here and is NEVER touched by this script:
#   - schauplatz/*.scene   the book's own scenes (the repo ships only the
#                          engine; motor.scene is the sole overlap)
#   - werdenfaltung/*      no repo exists yet — engine, models and spec all
#                          live in-tree
set -euo pipefail
cd "$(dirname "$0")"

CACHE=".langsrc"             # shallow clones, gitignored, reused between runs
DEST_ROOT="src/diagrams"

# ── engine + content each language vendors (repo-relative paths) ─────────────
STRANGSCHRIFT_FILES=(
  strangschrift.md                       # language spec — a Reference chapter
  player.html player-fold.html player-chain.html player3d.html
  strangschrift.js strangschrift-render.js strangschrift-structure.js
  strangschrift-chain.js strangschrift-3d.js
  examples/amino-acids.strang  examples/beta-globin.strang  examples/chromatin.strang
  examples/dna-base.strang     examples/dna-helix.strang    examples/gene-duplex.strang
  examples/hairpin.strang      examples/insulin-maturation.strang
  examples/kinesin.strang      examples/regulatory-circuit.strang
  examples/rna-strand.strang   examples/splicing.strang     examples/tf-binding.strang
  examples/transcription-embed.strang
)

STROMBILD_FILES=(
  strombild.md                           # language spec — a Reference chapter
  player.html strombild.js strombild-render.js
  examples/cafe.strombild      examples/cell-fate.strombild  examples/gene-express.strombild
  examples/golgi.strombild     examples/mito-demand.strombild examples/tub2.strombild
)

# Schauplatz ships only the engine; the book authors its own *.scene files.
SCHAUPLATZ_FILES=(
  index.html lang.js
)

# ── clone-or-update a repo into CACHE, print the checked-out short SHA ───────
fetch() {
  local repo="$1" src="$CACHE/$repo"
  if [ -d "$src/.git" ]; then
    git -C "$src" fetch --depth 1 origin main --quiet
    git -C "$src" reset --hard origin/main --quiet
  else
    rm -rf "$src"
    git clone --depth 1 "https://github.com/fndtnio/$repo.git" "$src" --quiet
  fi
  git -C "$src" rev-parse --short HEAD
}

# ── copy an explicit file list from a repo into its dest slug ───────────────
sync() {
  local repo="$1" slug="$2"; shift 2
  local files=("$@")
  local src="$CACHE/$repo" dest="$DEST_ROOT/$slug"
  local ver; ver="$(fetch "$repo")"
  echo "── $repo @ $ver → $dest  (${#files[@]} files)"
  mkdir -p "$dest"
  local missing=0
  for f in "${files[@]}"; do
    if [ ! -f "$src/$f" ]; then
      echo "   !! not in repo: $f" >&2
      missing=$((missing + 1))
      continue
    fi
    mkdir -p "$dest/$(dirname "$f")"
    cp "$src/$f" "$dest/$f"
  done
  [ "$missing" -eq 0 ] || echo "   ($missing file(s) missing — check the array against the repo)" >&2
}

mkdir -p "$CACHE"
sync Strangschrift strangschrift "${STRANGSCHRIFT_FILES[@]}"
sync Strombild     strombild     "${STROMBILD_FILES[@]}"
sync Schauplatz    schauplatz    "${SCHAUPLATZ_FILES[@]}"

echo "Languages synced. (werdenfaltung/ is book-owned — not synced.)"
echo "Next: ./build.py"
