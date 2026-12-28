"""Writes watertank.kicad_sch from the parts and nets in place.py, so the schematic and the board can't disagree."""
import os
import re
import uuid
from place import HERE, NETS, PARTS

LIB = os.path.join(os.environ["KICAD_SHARE"], "symbols")
uid = lambda s: str(uuid.uuid5(uuid.NAMESPACE_URL, "watertank/" + s))
ROOT = uid("root")
g = lambda v: round(v * 2.54, 2)                     # positions below are in 2.54 mm grid steps


def library_symbol(lib, name):
    t = open(f"{LIB}/{lib}.kicad_sym", encoding="utf-8").read()
    i = j = t.index(f'(symbol "{name}"')
    depth, quoted = 0, False
    while True:
        c = t[j]
        if c == '"' and t[j - 1] != "\\":
            quoted = not quoted
        elif not quoted:
            depth += (c == "(") - (c == ")")
        j += 1
        if depth == 0:
            return t[i:j].replace(f'(symbol "{name}"', f'(symbol "{lib}:{name}"', 1)


def lm2596_symbol():
    fx = "(effects (font (size 1.27 1.27)))"
    pins = "".join(f'(pin passive line (at {x} {y} {a}) (length 2.54) (name "{n}" {fx}) (number "{k}" {fx}))'
                   for k, n, x, y, a in (("1", "IN+", -12.7, 2.54, 0), ("2", "IN-", -12.7, -2.54, 0), ("3", "OUT-", 12.7, -2.54, 180), ("4", "OUT+", 12.7, 2.54, 180)))
    return (f'(symbol "watertank:LM2596_Module" (exclude_from_sim no) (in_bom yes) (on_board yes) (property "Reference" "U" (at 0 7 0) {fx})'
            f' (property "Value" "LM2596" (at 0 -7 0) {fx})'
            f' (symbol "LM2596_Module_0_1" (rectangle (start -10.16 5.08) (end 10.16 -5.08) (stroke (width 0.254) (type default)) (fill (type background))))'
            f' (symbol "LM2596_Module_1_1" {pins}))')


KIND = {"U1": "MCU_Module:Arduino_Nano_v2.x", "U2": "RF_Module:ESP-01", "U3": "watertank:LM2596_Module", "U4": "Regulator_Linear:AP1117-15",
        "J1": "Connector_Generic:Conn_01x05", "J2": "Connector_Generic:Conn_01x02", "J3": "Connector_Generic:Conn_01x04",
        "J4": "Connector_Generic:Conn_01x03", "C1": "Device:C_Polarized", "C2": "Device:C_Polarized"}
kind = lambda ref: KIND.get(ref) or {"R": "Device:R", "C": "Device:C", "D": "Device:D_Schottky", "#": "power:PWR_FLAG"}[ref[0]]
AT = {"J2": (15, 15), "U3": (30, 14), "C1": (42, 15), "U4": (53, 13), "C2": (64, 15), "C5": (74, 15), "#FLG01": (83, 13),
      "J1": (15, 33), "R3": (25, 33), "R2": (32, 33), "J3": (15, 47), "R1": (25, 47), "J4": (15, 60), "R4": (25, 61),
      "R9": (39, 33), "C3": (39, 47), "U1": (57, 46), "D1": (79, 32), "D2": (79, 38), "R5": (90, 35), "C4": (90, 51), "R6": (97, 35),
      "U2": (108, 46), "R7": (75, 53), "R8": (82, 53)}
TITLES = {(8, 7): "Power: the LM2596 module makes 5 V, U4 makes 3.3 V for the ESP-01", (8, 24): "Sensors", (72, 24): "Restart and ESP-01",
          (72, 26): "D4 restarts the board through D1; the ESP-01 restarts with it through D2", (72, 45): "Nano TX to the ESP-01: 5 V to 3.3 V"}
pin_net = {(r, p): n for n, m in NETS.items() for r, p in m}
pin_net[("#FLG01", "1")] = "GND"
value = {p[0]: p[6] for p in PARTS}
footprint = {p[0]: f"{p[1]}:{p[2]}" for p in PARTS}
value["#FLG01"], footprint["#FLG01"] = "PWR_FLAG", ""

libs, body = {}, []
fx = lambda size=1.27, more="": f"(effects (font (size {size} {size})){more})"
for ref, (cx, cy) in AT.items():
    k = kind(ref)
    if k not in libs:
        libs[k] = lm2596_symbol() if k.startswith("watertank") else library_symbol(*k.split(":"))
    X, Y = g(cx), g(cy)
    pins = [(m[4], float(m[0]), float(m[1]), int(m[2])) for m in re.findall(
        r'\(pin \S+ \S+\s*\(at (\S+) (\S+) (\d+)\)\s*\(length ([^)]*)\)[\s\S]*?\(number "([^"]*)"', libs[k])]
    small = ref[0] in "RCD"
    dx, dy = ((3.0, 0) if ref[0] in "RC" else (0, -3.4)) if small else {"U1": (-20, -25.5), "U2": (-30, -10.5), "J1": (0, -11.5)}.get(ref, (0, -9.2))
    just = " (justify left)" if ref[0] in "RC" or ref in ("U1", "U2") else ""
    hide = " (hide yes)" if ref[0] == "#" else ""
    vy = Y + dy + 2.2 if ref[0] != "D" else Y + 3.6
    body.append(f'(symbol (lib_id "{k}") (at {X} {Y} 0) (unit 1) (exclude_from_sim no) (in_bom yes) (on_board yes) (dnp no) (uuid "{uid(ref)}")'
                f' (property "Reference" "{ref}" (at {X + dx} {Y + dy} 0){hide} {fx(1.27, just)})'
                f' (property "Value" "{value[ref]}" (at {X + dx} {vy} 0) {fx(1.27, just)})'
                f' (property "Footprint" "{footprint[ref]}" (at {X} {Y} 0) (hide yes) {fx()})'
                + "".join(f' (pin "{n}" (uuid "{uid(ref + n)}"))' for n, *_ in pins)
                + f' (instances (project "watertank" (path "/{ROOT}" (reference "{ref}") (unit 1)))))')
    for num, px, py, a in pins:
        x, y = round(X + px, 2), round(Y - py, 2)
        net = pin_net.get((ref, num))
        if not net:
            body.append(f'(no_connect (at {x} {y}) (uuid "{uid(ref + num + "nc")}"))')
            continue
        ox, oy, la, j = {0: (-1, 0, 180, "right"), 180: (1, 0, 0, "left"), 90: (0, 1, 270, "right"), 270: (0, -1, 90, "left")}[a]
        ex, ey = round(x + ox * 1.27, 2), round(y + oy * 1.27, 2)
        body.append(f'(wire (pts (xy {x} {y}) (xy {ex} {ey})) (stroke (width 0) (type default)) (uuid "{uid(ref + num + "w")}"))')
        body.append(f'(global_label "{net}" (shape passive) (at {ex} {ey} {la}) {fx(1.0, f" (justify {j})")} (uuid "{uid(ref + num + "l")}"))')
for (x, y), s in TITLES.items():
    size = 1.5 if y in (26, 45) else 2.2
    body.append(f'(text "{s}" (exclude_from_sim no) (at {g(x)} {g(y)} 0) {fx(size, " (justify left)")} (uuid "{uid(s)}"))')

for ref in value:
    assert ref in AT or ref[0] == "H", ref
with open(os.path.join(HERE, "watertank.kicad_sch"), "w", encoding="utf-8", newline="\n") as f:
    f.write(f'(kicad_sch (version 20250114) (generator "schematic.py") (generator_version "9.0") (uuid "{ROOT}") (paper "A4")\n'
            f'(title_block (title "Water tank sensor") (rev "2.0") (company "Shyam Sangeeth"))\n(lib_symbols\n' + "\n".join(libs.values()) + "\n)\n"
            + "\n".join(body) + '\n(sheet_instances (path "/" (page "1")))\n(embedded_fonts no))\n')
with open(os.path.join(HERE, "watertank.kicad_sym"), "w", encoding="utf-8", newline="\n") as f:
    f.write('(kicad_symbol_lib (version 20241209) (generator "schematic.py") (generator_version "9.0")\n'
            + lm2596_symbol().replace("watertank:LM2596_Module", "LM2596_Module", 1) + "\n)\n")
with open(os.path.join(HERE, "sym-lib-table"), "w", encoding="utf-8", newline="\n") as f:
    f.write('(sym_lib_table\n  (version 7)\n  (lib (name "watertank")(type "KiCad")(uri "${KIPRJMOD}/watertank.kicad_sym")(options "")(descr ""))\n)\n')
print("saved watertank.kicad_sch")
