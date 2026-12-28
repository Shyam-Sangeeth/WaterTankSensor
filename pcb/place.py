"""Placement and nets for the water tank board. Imported by build.py and schematic.py; run alone to print the layout."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
W, H = 100.0, 50.0                 # the same as the old V 1.0.1 board
NANO = (57.5, 17.8)
LM = (76.8, 38.9)

# (ref, library, footprint, x, y, rotation, value)
R_FP = ("Resistor_THT", "R_Axial_DIN0207_L6.3mm_D2.5mm_P7.62mm_Horizontal")
D_FP = ("Diode_THT", "D_DO-41_SOD81_P7.62mm_Horizontal")
C_FP = ("Capacitor_THT", "C_Disc_D5.0mm_W2.5mm_P5.00mm")
HOLE = ("MountingHole", "MountingHole_3.2mm_M3")
PARTS = [
    # Left edge, in the old board's order. The JST slots and the terminal's openings face the edge.
    ("J1", "Connector_JST", "JST_XH_B5B-XH-A_1x05_P2.50mm_Vertical", 4.8, 13.5, 90, "SENSORS (JST XH)"),
    ("J3", "Connector_JST", "JST_XH_B4B-XH-A_1x04_P2.50mm_Vertical", 4.8, 28.0, 90, "DHT22 (JST XH)"),
    ("J4", "TerminalBlock_Phoenix", "TerminalBlock_Phoenix_MKDS-1,5-3-5.08_1x03_P5.08mm_Horizontal", 5.6, 36.4, 270, "FLOW"),
    ("J2", "TerminalBlock_Phoenix", "TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal", 44.0, 44.4, 0, "Power in"),
    ("U1", "Module", "Arduino_Nano", *NANO, 90, "Arduino Nano"),
    ("U2", "watertank", "ESP-01_Socket", 41.4, 21.6, 0, "ESP-01 / ESP-01S"),
    ("U3", "watertank", "LM2596_Module", *LM, 0, "LM2596 module, set to 5.0 V"),
    ("U4", "Package_TO_SOT_SMD", "SOT-223-3_TabPin2", 47.0, 32.0, 180, "IL1117C-3.3"),
    ("C1", "Capacitor_THT", "CP_Radial_D10.0mm_P5.00mm", 30.9, 44.2, 0, "1000uF 25V"),
    ("C2", "Capacitor_THT", "CP_Radial_D6.3mm_P2.50mm", 38.4, 31.6, 180, "100uF 25V"),
    ("C3", *C_FP, 72.4, 22.4, 0, "100nF"),
    ("C4", *C_FP, 28.0, 19.0, 0, "10nF"),
    ("C5", *C_FP, 28.0, 14.2, 0, "100nF"),
    ("R1", *R_FP, 15.4, 26.0, 0, "10k"),
    ("R2", *R_FP, 14.6, 14.8, 0, "10k"),
    ("R3", *R_FP, 14.6, 9.8, 0, "10k"),
    ("R4", *R_FP, 14.6, 40.0, 0, "10k"),
    ("R5", *R_FP, 26.6, 9.0, 0, "10k"),
    ("R6", *R_FP, 26.6, 4.0, 0, "10k"),
    ("R7", *R_FP, 82.0, 22.4, 0, "1k"),
    ("R8", *R_FP, 84.0, 26.4, 0, "2k"),
    ("R9", *R_FP, 57.0, 22.4, 0, "1k"),
    ("D1", *D_FP, 57.0, 26.4, 0, "1N5819"),
    ("D2", *D_FP, 70.5, 26.4, 0, "1N5819"),
    # three holes: the corners are taken by the connectors and modules
    ("H1", *HOLE, 17.2, 3.6, 0, ""), ("H2", *HOLE, 96.4, 23.75, 0, ""), ("H3", *HOLE, 17.2, 46.2, 0, ""),
]

# net: [(ref, pad), ...]
NETS = {
    "VIN": [("J2", "1"), ("U3", "1")],
    "GND": [("J2", "2"), ("U3", "2"), ("U3", "3"), ("U1", "4"), ("U1", "29"), ("U2", "1"), ("U4", "1"), ("C1", "2"), ("C2", "2"),
            ("C3", "2"), ("C4", "2"), ("C5", "2"), ("R2", "1"), ("R8", "2"), ("J1", "1"), ("J3", "4"), ("J4", "1")],
    "+5V": [("U3", "4"), ("U1", "27"), ("U4", "3"), ("C1", "1"), ("R1", "1"), ("R3", "1"), ("R4", "1"), ("J1", "3"), ("J3", "1"),
            ("J4", "3")],
    "+3V3": [("U4", "2"), ("U2", "8"), ("C2", "1"), ("C5", "1"), ("R5", "1"), ("R6", "1")],
    "FLOW": [("J4", "2"), ("R4", "2"), ("U1", "5")],           # D2
    "TANK_FULL": [("J1", "4"), ("R2", "2"), ("U1", "6")],      # D3
    "DRY_RUN": [("J1", "5"), ("R3", "2"), ("U1", "8")],        # D5
    "DHT": [("J3", "2"), ("R1", "2"), ("U1", "9")],            # D6
    "DHT_NC": [("J3", "3"), ("U1", "10")],                     # D7, the DHT22's unused pin
    "LEVEL_IN": [("J1", "2"), ("R9", "1")],
    "LEVEL": [("R9", "2"), ("C3", "1"), ("U1", "19")],         # A0
    "NANO_TX": [("U1", "1"), ("R7", "1")],
    "ESP_RX": [("R7", "2"), ("R8", "1"), ("U2", "4")],
    "ESP_TX": [("U2", "5"), ("U1", "2")],
    "RESTART": [("U1", "7"), ("D1", "1")],                     # D4: pulls RESET low through D1, never drives it high
    "NANO_RST": [("U1", "3"), ("D1", "2"), ("D2", "1")],       # diode pad 1 is the cathode
    "ESP_RST": [("D2", "2"), ("R5", "2"), ("C4", "1"), ("U2", "7")],
    "ESP_EN": [("R6", "2"), ("U2", "6")],
}


def make_lm2596():
    """LM2596 module: hole positions from the old board, holes widened from 0.8 to 1.3 mm so header pins fit."""
    s = ['(footprint "LM2596_Module" (version 20240108) (generator "place.py") (layer "F.Cu") (attr through_hole)',
         '(property "Reference" "REF**" (at 0 -12 0) (layer "F.SilkS") (effects (font (size 1 1) (thickness 0.15))))',
         '(property "Value" "LM2596" (at 0 0 0) (layer "F.Fab") (effects (font (size 1 1) (thickness 0.15))))']
    for n, x, y in (("1", -19.70, -8.65), ("2", -19.70, 8.65), ("3", 19.70, 8.65), ("4", 19.70, -8.65)):
        s.append(f'(pad "{n}" thru_hole {"rect" if n == "1" else "circle"} (at {x} {y}) (size 2.6 2.6) (drill 1.3) (layers "*.Cu" "*.Mask"))')
    for layer, w, gx, gy in (("F.SilkS", 0.2, 21.5, 10.5), ("F.Fab", 0.1, 21.5, 10.5), ("F.CrtYd", 0.05, 21.75, 10.75)):
        s.append(f'(fp_rect (start {-gx} {-gy}) (end {gx} {gy}) (stroke (width {w}) (type solid)) (fill none) (layer "{layer}"))')
    s.append(")")
    d = os.path.join(HERE, "watertank.pretty")
    os.makedirs(d, exist_ok=True)
    open(os.path.join(d, "LM2596_Module.kicad_mod"), "w", newline="\n").write("\n".join(s) + "\n")


def make_esp_socket():
    """KiCad's ESP-01 with bigger holes, for the 2x4 socket the module plugs into."""
    import pcbnew
    fp = pcbnew.FootprintLoad(os.path.join(os.environ["KICAD_SHARE"], "footprints", "RF_Module.pretty"), "ESP-01")
    size = lambda v: pcbnew.VECTOR2I(pcbnew.FromMM(v), pcbnew.FromMM(v))
    for p in fp.Pads():
        p.SetDrillSize(size(1.0)); p.SetSize(size(1.7))
    fp.SetFPIDAsString("ESP-01_Socket")
    pcbnew.FootprintSave(os.path.join(HERE, "watertank.pretty"), fp)


def build_board():
    import pcbnew
    mm = pcbnew.FromMM
    P = lambda x, y: pcbnew.VECTOR2I(mm(x), mm(y))
    make_lm2596()
    make_esp_socket()
    b = pcbnew.BOARD()
    pts = [(0, 0), (W, 0), (W, H), (0, H), (0, 0)]
    for (ax, ay), (bx, by) in zip(pts, pts[1:]):
        s = pcbnew.PCB_SHAPE(b); s.SetShape(pcbnew.SHAPE_T_SEGMENT)
        s.SetStart(P(ax, ay)); s.SetEnd(P(bx, by)); s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(mm(0.1)); b.Add(s)
    fps = {}
    for ref, lib, name, x, y, rot, val in PARTS:
        d = os.path.join(HERE, "watertank.pretty") if lib == "watertank" else os.path.join(os.environ["KICAD_SHARE"], "footprints", lib + ".pretty")
        fp = pcbnew.FootprintLoad(d, name)
        assert fp is not None, name
        fp.SetFPIDAsString(f"{lib}:{name}")
        fp.SetReference(ref); fp.SetValue(val); fp.SetPosition(P(x, y)); fp.SetOrientationDegrees(rot)
        b.Add(fp); fps[ref] = fp
    nets = {}
    for name, members in NETS.items():
        n = pcbnew.NETINFO_ITEM(b, name); b.Add(n); nets[name] = n
        for ref, pad in members:
            hit = [p for p in fps[ref].Pads() if p.GetNumber() == pad]
            assert hit, (ref, pad)
            for p in hit:
                p.SetNet(n)
    return b, fps, nets


if __name__ == "__main__":
    import pcbnew
    b, fps, nets = build_board()
    out = []
    boxes = {}
    for ref, fp in fps.items():
        cy = fp.GetCourtyard(pcbnew.F_CrtYd)
        bb = cy.BBox() if cy.OutlineCount() else fp.GetBoundingBox(False)
        t = pcbnew.ToMM
        boxes[ref] = (t(bb.GetX()), t(bb.GetY()), t(bb.GetRight()), t(bb.GetBottom()))
        out.append(f"{ref:3s} " + " ".join(f"{v:6.2f}" for v in boxes[ref]) + "  " + " ".join(
            f"{p.GetNumber()}({t(p.GetPosition().x):.1f},{t(p.GetPosition().y):.1f})" for p in fp.Pads() if ref[0] in "UJDC" and ref != "U1"))
    r = list(boxes)
    for i, a in enumerate(r):
        for c in r[i + 1:]:
            A, C = boxes[a], boxes[c]
            if A[0] < C[2] and C[0] < A[2] and A[1] < C[3] and C[1] < A[3]:
                out.append(f"OVERLAP {a} {c}")
    open(sys.argv[1], "w").write("\n".join(out))
