#!/bin/sh
# Makes the page's 3D board from the KiCad file: web/pcb.glb (board and parts) and web/pcb-top.jpg (its top face).
set -e
cd "$(dirname "$0")/.."
K="/c/Users/shyam/AppData/Local/Programs/KiCad/10.0/bin"
mkdir -p web
"$K/kicad-cli.exe" pcb export glb --subst-models --user-origin 40x40mm -f -o web/pcb.glb pcb/watertank.kicad_pcb >/dev/null 2>&1
T=pcb/bare-tmp
"$K/python.exe" page/bare_board.py strip pcb/watertank.kicad_pcb $T.kicad_pcb >/dev/null 2>&1
"$K/kicad-cli.exe" pcb render --side top --width 2400 --height 1400 --background transparent -o $T.png $T.kicad_pcb >/dev/null 2>&1
"$K/python.exe" page/bare_board.py crop $T.png web/pcb-top.jpg
rm -f $T.*
