#!/bin/sh
# Builds the board, then checks the saved file exactly as it is. Don't add --refill-zones: it fills the pours in memory
# only, which would hide a saved board without any.
set -e
cd "$(dirname "$0")"
K="/c/Users/shyam/AppData/Local/Programs/KiCad/10.0"
export PYTHONDONTWRITEBYTECODE=1
KICAD_SHARE="$(cygpath -w "$K/share/kicad")" "$K/bin/python.exe" build.py 2>&1 | tail -1
"$K/bin/kicad-cli.exe" pcb drc --severity-all --exit-code-violations -o drc.txt watertank.kicad_pcb || { cat drc.txt; exit 1; }
rm -f drc.txt
