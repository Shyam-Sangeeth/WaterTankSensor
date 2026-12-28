#!/bin/sh
# Writes the schematic, runs KiCad's electrical rule check, and compares its netlist with place.py's, pin by pin.
set -e
cd "$(dirname "$0")"
K="/c/Users/shyam/AppData/Local/Programs/KiCad/10.0"
export PYTHONDONTWRITEBYTECODE=1 KICAD_SHARE="$(cygpath -w "$K/share/kicad")"
python schematic.py
"$K/bin/kicad-cli.exe" sch erc --severity-all -o erc.txt watertank.kicad_sch | head -1
grep -A2 '^\[' erc.txt | head -40 || true
"$K/bin/kicad-cli.exe" sch export netlist -o net.txt watertank.kicad_sch >/dev/null
python - <<'PY'
import re
from place import NETS
t = open("net.txt", encoding="utf-8").read()
got = {}
for part in re.split(r"\(net\s", t[t.index("(nets"):])[1:]:
    name = re.search(r'\(name "([^"]*)"', part).group(1)
    got[name] = {(a, p) for a, p in re.findall(r'\(node\s*\(ref "([^"]*)"\)\s*\(pin "([^"]*)"', part) if a[0] != "#"}
got = {n: m for n, m in got.items() if not n.startswith("unconnected")}
bad = [n for n in set(got) | set(NETS) if got.get(n) != set(NETS.get(n, []))]
print("schematic and board nets match:", len(NETS) if not bad else f"NO: {bad}")
raise SystemExit(bool(bad))
PY
rm -f erc.txt net.txt
