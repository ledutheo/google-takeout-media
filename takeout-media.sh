#!/usr/bin/env bash
# Extrait les médias (photos, vidéos, audio) d'un export Google Takeout
# Usage simple et rapide.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PY_SCRIPT="$SCRIPT_DIR/google-takeout-media.py"

if [[ $# -lt 1 ]]; then
  echo "Usage: $0 /chemin/vers/Takeout [autres...] [-o sortie] [--flatten] [-n]"
  echo
  echo "Exemples :"
  echo "  $0 ~/Downloads/Takeout"
  echo "  $0 takeout-part* -o ~/medias-pris --flatten"
  echo "  $0 . --dry-run -v"
  exit 1
fi

python3 "$PY_SCRIPT" "$@"
