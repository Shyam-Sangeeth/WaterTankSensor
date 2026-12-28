"""Builds watertank.kicad_pcb: placement from place.py, tracks from router.py, copper pours and silkscreen."""
import json
import os
import pcbnew
import place
from place import W, H, NETS
from router import Router, VIA_D

os.chdir(place.HERE)
OUT = "watertank.kicad_pcb"
mm = pcbnew.FromMM
t2 = pcbnew.ToMM
P = lambda x, y: pcbnew.VECTOR2I(mm(x), mm(y))
F, B = pcbnew.F_Cu, pcbnew.B_Cu
b, fps, nets = place.build_board()

ds = b.GetDesignSettings()
ds.SetCopperLayerCount(2)
ds.m_TrackMinWidth = mm(0.25)
ds.m_MinClearance = mm(0.2)
ds.m_ViasMinSize = mm(0.6)
ds.m_MinThroughDrill = mm(0.3)
ds.m_CopperEdgeClearance = mm(0.5)

ANTENNA = (37.2, 0.0, 53.0, 8.0)               # no copper under the ESP-01's antenna

pads, holes, where = [], [], {}
for ref, fp in fps.items():
    for p in fp.Pads():
        x, y = t2(p.GetPosition().x), t2(p.GetPosition().y)
        if p.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH:
            holes.append((x, y, t2(p.GetDrillSize().x) / 2)); continue
        bb = p.GetBoundingBox()
        layers = (0,) if p.GetAttribute() == pcbnew.PAD_ATTRIB_SMD else (0, 1)
        pads.append((p.GetNetname() or f"-{ref}.{p.GetNumber()}", layers, x, y, t2(bb.GetWidth()) / 2, t2(bb.GetHeight()) / 2))
        where.setdefault((ref, p.GetNumber()), []).append((x, y, layers))

r = Router(W, H, pads, holes, [ANTENNA])
def join(net, width, members=None, **kw):
    r.route(net, [q for m in (members or NETS[net]) for q in where[m]], width, **kw)

# the regulator's ground pin is on the top only: two vias take it to the ground plane
gx, gy, _ = where[("U4", "1")][0]
for dx in (1.9, 2.9):
    r.segs.append(("GND", 0, gx, gy, gx + dx, gy, 0.8)); r.vias.append(("GND", gx + dx, gy))

# power first, wide; then the signals, kept off the bottom layer where possible so the ground plane stays whole
join("VIN", 2.0)
join("+3V3", 0.8, bottom_cost=1.5)
join("+5V", 1.2, bottom_cost=2.0)
for net in ("ESP_TX", "ESP_RX", "NANO_TX", "LEVEL", "NANO_RST", "RESTART", "ESP_EN", "ESP_RST", "FLOW", "TANK_FULL", "DRY_RUN", "DHT",
            "DHT_NC", "LEVEL_IN"):
    join(net, 0.35, bottom_cost=1.6)

for net, l, x0, y0, x1, y1, w in r.segs:
    t = pcbnew.PCB_TRACK(b); t.SetStart(P(x0, y0)); t.SetEnd(P(x1, y1)); t.SetWidth(mm(w)); t.SetLayer((F, B)[l]); t.SetNet(nets[net]); b.Add(t)
for net, x, y in r.vias:
    v = pcbnew.PCB_VIA(b); v.SetPosition(P(x, y)); v.SetDrill(mm(0.4)); v.SetWidth(mm(VIA_D)); v.SetNet(nets[net]); b.Add(v)

# copper pours: ground underneath, 5 V on top; neither under the antenna
for net, layer in (("+5V", F), ("GND", B)):
    z = pcbnew.ZONE(b)
    z.SetLayer(layer); z.SetNet(nets[net]); z.SetMinThickness(mm(0.25)); z.SetLocalClearance(mm(0.3))
    z.SetThermalReliefGap(mm(0.4)); z.SetThermalReliefSpokeWidth(mm(0.8))
    o = z.Outline(); o.NewOutline()
    x0, _, x1, y1 = ANTENNA
    for x, y in [(0.6, 0.6), (x0, 0.6), (x0, y1), (x1, y1), (x1, 0.6), (W - 0.6, 0.6), (W - 0.6, H - 0.6), (0.6, H - 0.6)]:
        o.Append(mm(x), mm(y))
    b.Add(z)


def text(s, x, y, size=1.0, bold=False, just=None, layer=pcbnew.F_SilkS):
    t = pcbnew.PCB_TEXT(b)
    t.SetText(s); t.SetPosition(P(x, y)); t.SetLayer(layer)
    t.SetTextSize(P(size, size)); t.SetTextThickness(mm(size * (0.2 if bold else 0.15)))
    if just == "left":
        t.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_LEFT)
    b.Add(t)

for ref, names in (("J1", {"5": "D5 pipe", "4": "D3 tank", "3": "5V", "2": "A0 level", "1": "GND"}),
                   ("J3", {"4": "GND", "3": "D7 nc", "2": "D6 data", "1": "5V"}), ("J4", {"1": "GND", "2": "D2", "3": "5V"})):
    for num, s in names.items():
        x, y, _ = where[(ref, num)][0]
        text(s, 9.1 if ref != "J4" else 11.7, y, 0.8, just="left")
text("SENSORS", 9.1, 1.4, 0.9, True, "left")
text("DHT22", 9.1, 18.2, 0.9, True, "left")
text("FLOW", 11.7, 34.2, 1.0, True, "left")
text("+", 41.6, 37.8, 1.6, True); text("-", 51.6, 37.8, 1.6, True)
text("POWER IN", 46.5, 37.6, 0.9, True)
for num, s, dx, dy in (("1", "IN+", 3.6, 0), ("2", "IN-", 3.6, 0), ("3", "OUT-", -4.0, 0), ("4", "OUT+", -4.0, 0)):
    x, y, _ = where[("U3", num)][0]
    text(s, x + dx, y + dy, 1.0, True)
text("LM2596 module: set it to 5.0 V", 76.8, 37.4, 1.2)
text("before fitting the Nano and ESP-01", 76.8, 39.6, 1.2)
text("ESP-01: take out", 45.2, 13.2, 0.9); text("before uploading", 45.2, 14.8, 0.9); text("to the Nano", 45.2, 16.4, 0.9)
text("antenna", 45.2, 3.0, 0.9)
text("Water Tank V 2.0", 22.6, 31.4, 1.2, True)
text("Designed by:", 22.6, 33.6, 0.9); text("Shyam Sangeeth", 22.6, 35.2, 0.9)

for ref, (x, y) in {"J1": (10.2, 15.9), "J3": (10.2, 30.3), "J4": (5.6, 32.3), "J2": (39.6, 40.0), "U1": (77.0, 10.2), "U2": (45.2, 8.6),
                    "U3": (76.8, 42.4), "U4": (47.0, 27.4), "C1": (27.0, 40.2), "C2": (37.2, 36.0), "C3": (79.6, 22.4), "C4": (25.6, 19.0),
                    "C5": (25.6, 14.2), "D1": (67.4, 26.4), "D2": (80.9, 26.4)}.items():
    f = fps[ref].Reference(); f.SetPosition(P(x, y)); f.SetTextAngleDegrees(0)
for ref, fp in fps.items():
    if ref[0] == "H":
        fp.Reference().SetVisible(False)
    if ref[0] in "RC" and ref not in ("C1", "C2"):             # values between the legs, to make soldering easier
        x = (where[(ref, "1")][0][0] + where[(ref, "2")][0][0]) / 2
        tight = ref in ("R7", "R8", "R9")                      # no room above these for the name
        fp.Reference().SetVisible(not tight)
        text((ref + " " if tight else "") + fp.GetValue().replace("nF", "n"), x, where[(ref, "1")][0][1], 0.8)

for item in list(b.GetDrawings()) + list(b.GetFootprints()) + list(b.GetTracks()) + list(b.Zones()):
    item.Move(P(40, 40))                                       # onto the middle of the sheet

b.BuildConnectivity()                                          # without this the filler drops the pours
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
b.Save(OUT)
open("fp-lib-table", "w", newline="\n").write('(fp_lib_table\n  (version 7)\n  (lib (name "watertank")(type "KiCad")(uri "${KIPRJMOD}/watertank.pretty")(options "")(descr ""))\n)\n')
if not os.path.exists("watertank.kicad_pro"):
    json.dump({"meta": {"filename": "watertank.kicad_pro", "version": 1}}, open("watertank.kicad_pro", "w"))
print(f"saved {OUT}: {len(r.segs)} track segments, {len(r.vias)} vias, "
      f"{sum(((s[2]-s[4])**2+(s[3]-s[5])**2)**.5 for s in r.segs if s[1] == 1):.0f} mm of track on the bottom")
