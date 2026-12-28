#!/bin/sh
# Builds and checks the board and the schematic, then makes everything that comes from them.
set -e
cd "$(dirname "$0")"
sh drc.sh
sh check_schematic.sh
K="/c/Users/shyam/AppData/Local/Programs/KiCad/10.0/bin/kicad-cli.exe"
B=watertank.kicad_pcb
L=F.Cu,B.Cu,F.SilkS,B.SilkS,F.Mask,B.Mask,Edge.Cuts
rm -rf gerbers svg-layers watertank-gerbers.zip
mkdir gerbers svg-layers
"$K" pcb export gerbers --layers $L -o gerbers/ $B >/dev/null
"$K" pcb export drill --format excellon --excellon-separate-th -o gerbers/ $B >/dev/null
for f in gerbers/watertank-F_Cu.gtl gerbers/watertank-B_Cu.gbl; do
  grep -q G36 "$f" || { echo "$f has no copper pour"; exit 1; }
done
python -c "import shutil; shutil.make_archive('watertank-gerbers', 'zip', 'gerbers')"
"$K" pcb export svg --mode-multi --black-and-white --page-size-mode 2 --exclude-drawing-sheet --drill-shape-opt 0 --layers $L -o svg-layers/ $B >/dev/null &
"$K" sch export pdf -o watertank-schematic.pdf watertank.kicad_sch >/dev/null &
"$K" sch export svg --no-background-color -e -o . watertank.kicad_sch >/dev/null &
"$K" pcb render --side top --width 1600 --height 850 --zoom 1.3 --quality high --background opaque -o render-top.png $B >/dev/null 2>&1 &
"$K" pcb render --side bottom --width 1600 --height 850 --zoom 1.3 --quality high --background opaque -o render-bottom.png $B >/dev/null 2>&1 &
wait
"$K" pcb render --width 1600 --height 1000 --quality high --background opaque --rotate "-45,0,30" --zoom 1.0 -o render-3d.png $B >/dev/null 2>&1
echo exported
