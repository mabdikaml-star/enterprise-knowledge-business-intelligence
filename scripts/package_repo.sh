#!/usr/bin/env bash
# =============================================================================
# EKBI — repository packaging script
# -----------------------------------------------------------------------------
# Builds a clean zip of the project for upload to GitHub, excluding everything a
# fresh clone can regenerate:
#
#   * ekbi.db and any other local databases
#   * backend/uploads/*  (recreated by database/seed/seed_all.py)
#   * analytics/outputs/* (recreated by analytics/scripts/run_analytics.py)
#   * caches, coverage, virtualenvs, .env, IDE files, *.pbix
#
# Usage:
#   bash scripts/package_repo.sh            # -> dist/ekbi-repository-<ts>.zip
#   INCLUDE_UPLOADS=1 bash scripts/package_repo.sh   # keep the demo documents
# =============================================================================
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

STAMP="$(date +%Y%m%d-%H%M%S)"
OUT_DIR="$ROOT/dist"
ARCHIVE="$OUT_DIR/ekbi-repository-$STAMP.zip"

mkdir -p "$OUT_DIR"

EXCLUDES=(
  "*.pyc" "__pycache__" ".pytest_cache" ".coverage" "htmlcov" ".mypy_cache" ".ruff_cache"
  "ekbi.db" "*.db" "*.sqlite3"
  ".env" ".venv" "venv" "env"
  ".vscode" ".idea" ".DS_Store"
  "dist" "*.log" "*.pbix" "*.pbit" "*.zip"
  "backend/uploads/documents"
  "analytics/outputs/charts"
  "analytics/outputs/*.csv"
  ".pytest_tmp"
  "screenshots/*.tmp.png"
)

if [[ "${INCLUDE_UPLOADS:-0}" != "1" ]]; then
  EXCLUDES+=("backend/uploads/documents/*")
fi

ARGS=("dist/*" ".git/*")
for pattern in "${EXCLUDES[@]}"; do
  # Match both the directory entry and everything inside it.
  ARGS+=("$pattern" "$pattern/" "$pattern/*")
done

if command -v zip >/dev/null 2>&1; then
  rm -f "$ARCHIVE"
  zip -r -q "$ARCHIVE" . -x "${ARGS[@]}"
  # Drop leftover empty directory entries (zip keeps them even when empty).
  zip -q -d "$ARCHIVE" "*__pycache__/*" "*__pycache__/" \
      "*.pytest_cache/*" "*.pytest_cache/" >/dev/null 2>&1 || true
else
  echo "zip is not installed — using Python's zipfile instead" >&2
  python3 - "$ARCHIVE" "${EXCLUDES[@]}" <<'PY'
import os
import sys
import zipfile

archive = sys.argv[1]
patterns = sys.argv[2:]
root = os.getcwd()

def excluded(rel: str) -> bool:
    parts = rel.split(os.sep)
    if rel.startswith("dist") or rel.startswith(".git"):
        return True
    for pattern in patterns:
        base = os.path.basename(pattern.rstrip("/"))
        if pattern.endswith("/*"):
            if rel.startswith(pattern[:-1]):
                return True
        elif "*" in base:
            if fnmatch(os.path.basename(rel), base):
                return True
        elif base in parts or rel == pattern:
            return True
    return False

from fnmatch import fnmatch

with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as zf:
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if not excluded(os.path.relpath(os.path.join(dirpath, d), root))]
        for name in filenames:
            full = os.path.join(dirpath, name)
            rel = os.path.relpath(full, root)
            if not excluded(rel):
                zf.write(full, rel)
print("wrote", archive)
PY
fi

echo "Repository package written to: $ARCHIVE"
echo "Size: $(du -h "$ARCHIVE" | cut -f1)"
echo
echo "Next steps:"
echo "  1. Unzip into a fresh folder and confirm 'pytest' passes from a clean clone."
echo "  2. Create the GitHub repository and push:"
echo "       git init && git add . && git commit -m 'feat: complete EKBI system (phases 1-10)'"
echo "       git branch -M main"
echo "       git remote add origin <your-repo-url>"
echo "       git push -u origin main"
