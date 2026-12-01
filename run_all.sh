#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"

if [[ -z "${PURPLEAIR_DATA:-}" ]]; then
  echo "Set PURPLEAIR_DATA to the directory containing sonoma/ and camp_fire/." >&2
  exit 1
fi

python analysis/sonoma_robust.py
python analysis/campfire_robust.py
python analysis/file_ambiguity.py
python analysis/k_scheme.py
