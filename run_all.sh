#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"

if [[ -z "${PURPLEAIR_DATA:-}" ]]; then
  echo "Set PURPLEAIR_DATA to the directory containing sonoma/ and camp_fire/." >&2
  exit 1
fi

python analysis/field_sign_sonoma.py
python analysis/field_sign_2018.py
python analysis/sonoma_list_concentrations.py
python analysis/campfire_list_concentrations.py
python analysis/trigger_proxy.py
python analysis/sonoma_robust.py
python analysis/campfire_robust.py
python analysis/file_ambiguity.py
python analysis/k_scheme.py
