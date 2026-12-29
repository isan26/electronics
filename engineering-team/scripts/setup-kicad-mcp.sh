#!/usr/bin/env bash
# Install and build mixelpixx/KiCAD-MCP-Server (pinned) into engineering-team/vendor/.
# Usage: scripts/setup-kicad-mcp.sh [--skip-kicad-check]
#   --skip-kicad-check  build even though KiCad 9 is not installed (the server will not work until it is)
set -euo pipefail

REPO=https://github.com/mixelpixx/KiCAD-MCP-Server.git
COMMIT=5fd371f446c88e487ba356000cd47b2a9d00569c  # main, 2026-12-28 (kicad-mcp 2.10.0)
APP_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
DEST="$APP_DIR/vendor/KiCAD-MCP-Server"
SKIP_KICAD=0
[[ "${1:-}" == "--skip-kicad-check" ]] && SKIP_KICAD=1

fail() { echo "ERROR: $*" >&2; exit 1; }

# -- prerequisites --------------------------------------------------------------
command -v git >/dev/null || fail "git is not installed."
command -v node >/dev/null || fail "Node.js is not installed. Install Node 18+ from https://nodejs.org/ and re-run."
command -v npm >/dev/null || fail "npm is not installed (it comes with Node.js 18+)."
NODE_MAJOR="$(node -p 'process.versions.node.split(".")[0]')"
(( NODE_MAJOR >= 18 )) || fail "Node.js $(node -v) is too old; the KiCad MCP server needs Node 18+."

if (( ! SKIP_KICAD )); then
  CLI="${KICAD_CLI:-$(command -v kicad-cli || true)}"
  [[ -n "$CLI" && -x "$CLI" ]] || fail "KiCad 9 is not installed (kicad-cli not found on PATH or in KICAD_CLI).
       Install KiCad 9 from https://www.kicad.org/download/ and re-run
       (or pass --skip-kicad-check to build the server anyway)."
  VERSION="$("$CLI" version 2>/dev/null || true)"
  [[ "$VERSION" == 9.* || "$VERSION" == 1[0-9].* ]] || fail "KiCad 9+ is required; kicad-cli reports '${VERSION:-unknown}'."
  PY="${KICAD_PYTHON:-python3}"
  "$PY" -c "import pcbnew" 2>/dev/null || fail "KiCad's Python module 'pcbnew' cannot be imported with $PY.
       Set PYTHONPATH (Linux: /usr/lib/kicad/lib/python3/dist-packages) or KICAD_PYTHON and re-run."
fi

# -- clone the pinned commit and build -----------------------------------------
mkdir -p "$APP_DIR/vendor"
if [[ ! -d "$DEST/.git" ]]; then
  git clone --quiet "$REPO" "$DEST" || fail "could not clone $REPO."
fi
git -C "$DEST" fetch --quiet origin "$COMMIT" 2>/dev/null || true
git -C "$DEST" -c advice.detachedHead=false checkout --quiet "$COMMIT" || fail "could not check out $COMMIT."
(cd "$DEST" && npm install --no-audit --no-fund && npm run build) || fail "npm build of the KiCad MCP server failed."
[[ -f "$DEST/dist/index.js" ]] || fail "build finished but $DEST/dist/index.js is missing."

if (( ! SKIP_KICAD )); then
  "${KICAD_PYTHON:-python3}" -m pip install --quiet -r "$DEST/requirements.txt" \
    || echo "WARNING: could not install the server's Python requirements into ${KICAD_PYTHON:-python3}; see $DEST/requirements.txt" >&2
fi
echo "KiCad MCP server built: $DEST/dist/index.js"
