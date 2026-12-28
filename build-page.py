"""Builds the guide, web/index.html, from page/ and pcb/. Run page/board-3d.sh as well after changing the board,
and page/box-pictures.py after changing the box."""
import csv
import html
import pathlib
import re
import shutil
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent
PAGE, WEB, PCB = ROOT / "page", ROOT / "web", ROOT / "pcb"
REPO = "https://github.com/Shyam-Sangeeth/WaterTankSensor"
read = lambda p: p.read_text(encoding="utf-8")
# robu.in prices with GST, read on 27 Dec 2026, by the part's name or its Ref in BOM.csv. "similar" is another model of the
# same kind; "estimate" has no matching product page
PRICES = {r["part"]: r for r in csv.DictReader(read(PAGE / "prices.csv").splitlines())}

subprocess.run([sys.executable, str(PAGE / "gerber-view.py")], check=True)

# (heading, [(name, link, note, quantity)])
SENSORS = [("Sensors", [
    ("Pressure sensor, 0 to 0.2 MPa, 5 V, G1/4 thread", "https://robu.in/product/0-2mpa-stainless-steel-pressure-transducer-sensor/", "water level", "1"),
    ("Float switch, 3 wires", "https://amzn.in/d/03xZU4kQ", "in the tank", "1"),
    ("Float switch FSH01, horizontal", "https://robocraze.com/products/magnetic-float-sensor-fsh01-horizontal", "in the reducer on the pump's pipe", "1"),
    ("Pipe reducer, 1 to 2 inch", "", "inside the tank, holds the FSH01", "1"),
    ("Water flow sensor", "https://www.amazon.in/dp/B0HSTNV92Y", "in the pump's pipe", "1"),
    ("Two elbows, a T and a valve", "", "for the pressure sensor and the drain", "1 set"),
    ("DHT22", "", "a bare sensor or a module", "1"),
    ("Power adapter", "https://amzn.in/d/08TJmobA", "", "1"),
    ("USB adapter for the ESP-01, with a programming switch", "", "only to load the software", "1")])]


def item(name, link, note, qty, n):
    e = lambda s: html.escape(s, quote=False)
    shop = re.sub(r"^www\.", "", link.split("/")[2]) if link else ""
    shop = {"amzn.in": "amazon.in"}.get(shop, shop)
    label = (f'<a href="{html.escape(link)}" target="_blank" rel="noopener noreferrer"><span data-u>{e(name)}</span><span class="shopx" aria-hidden="true"> &#8599;</span></a> <span class="shoph" translate="no">{shop}</span>'
             if link else f'<span class="shopn" data-u>{e(name)}</span>')
    p = PRICES.get(name) or PRICES.get(note)
    price = ""
    if p:
        cost = f'&#8377;{max(1, round(float(p["each"]) * int(p["count"]))):,}'
        price = f'<a href="{html.escape(p["link"])}" target="_blank" rel="noopener noreferrer">{cost}</a>' if p["link"] else cost
        price += f'<span class="shopk" data-u>{p["kind"]}</span>' if p["kind"] else ""
    note = f'<span class="shopnote" data-u>{e(note)}</span>' if note else ""
    return f'<li value="{n}"><div class="shoprow"><span class="shopi">{label}{note}</span><span class="shopq" data-u>{qty}</span><span class="shopp">{price}</span></div></li>'


def parts():
    groups = SENSORS + [("On the PCB", [
        (r["Value"].replace("uF ", " µF ").replace("nF", " nF").replace("25V", "25 V") + (f', {(r["Part"] if r["Part"].startswith("Schottky") else r["Part"][0].lower() + r["Part"][1:])}' if not r["Part"].startswith("Module") else ""), "", r["Ref"], r["Qty"])
        for r in csv.DictReader(read(PCB / "BOM.csv").splitlines())] + [("Female headers, 2.54 mm: two 1 x 15 and one 2 x 4", "", "sockets for the Nano and the ESP-01", "1 set")])]
    groups[-1][1].insert(0, ("Circuit board, V 2.0", "", "made from the Gerber files; five is the least you can order", "5"))
    groups.append(("For the box", [
        ("Printed box and lid", "", "ASA, files under The box", "1 set"),
        ("Soft closed-cell foam strip, self-adhesive, 5 mm wide, 3 mm thick", "", "seals the lid", "45 cm"),
        ("Soft closed-cell foam, 10 mm thick", "", "seals the cables, each piece 40 x 14 mm", "2 pieces"),
        ("Cable tie, up to 3.5 mm wide", "", "holds the cables", "1"),
        ("Screws, 4 mm, with wall plugs", "", "", "4")]))
    out, n, used, total = [], 0, set(), 0
    for title, items in groups:
        keys = [k for name, _, note, _ in items for k in (name, note) if k in PRICES]
        used.update(keys)
        cost = sum(float(PRICES[k]["each"]) * int(PRICES[k]["count"]) for k in keys)
        total += cost
        out.append(f'<h3 class="shopg"><span data-u>{title}</span><span class="shops"><span data-u>about</span> &#8377;{round(cost, -1):,.0f}</span></h3><ol class="shop">')
        for i in items:
            n += 1
            out.append(item(*i, n))
        out.append("</ol>")
    assert used == set(PRICES), set(PRICES) - used
    return "\n".join(out), f"{round(total, -2):,.0f}"


CODE = [("The Nano&rsquo;s program", "firmware/nano/src/main.cpp"), ("The ESP-01&rsquo;s program", "firmware/esp01/src/main.cpp"),
        ("Wi-Fi and MQTT details, to fill in", "firmware/esp01/include/secrets.example.h"),
        ("Helpers", "homeassistant/helpers.yaml"), ("Scripts", "homeassistant/scripts.yaml"), ("Automations", "homeassistant/automations.yaml"),
        ("Dashboard view", "homeassistant/dashboard.yaml"), ("Heartbeat for the pump&rsquo;s relay (ESPHome)", "homeassistant/pump-relay-heartbeat.yaml")]


def code():
    return "\n".join(f'<details class="code"><summary><span class="cname" data-u>{name}</span> <span class="cfile" translate="no">{path}</span></summary>'
                     f'<div class="cbox"><button type="button" class="copy">Copy</button><pre translate="no"><code>{html.escape(read(ROOT / path).strip(), quote=False)}</code></pre></div></details>'
                     for name, path in CODE)


# the schematic: cut to its drawing, with coordinates rounded to 0.01 mm
svg = read(PCB / "watertank.svg")
svg = re.sub(r'width="[\d.]+mm" height="[\d.]+mm" viewBox="[^"]*"', 'viewBox="16 13 277 160"', svg, count=1)
svg = re.sub(r"(\d+\.\d{2})\d+", r"\1", svg)
(WEB / "schematic.svg").write_text(svg, encoding="utf-8", newline="\n")
for f in ("watertank-schematic.pdf", "watertank-gerbers.zip", "BOM.csv"):
    shutil.copy(PCB / f, WEB / f)
if (PAGE / "ml.json").exists():
    shutil.copy(PAGE / "ml.json", WEB / "ml.json")      # the Malayalam, see translate/README.md
shutil.copy(PAGE / "dashboard.webp", WEB / "dashboard.webp")
for f in ("box.stl", "lid.stl"):
    shutil.copy(ROOT / "box" / f, WEB / f)

scripts = ('<script type="importmap">{"imports":{"three":"https://cdn.jsdelivr.net/npm/three@0.160.0/build/three.module.js",'
           '"three/addons/":"https://cdn.jsdelivr.net/npm/three@0.160.0/examples/jsm/"}}</script>\n'
           '<script type="module">\n' + read(PAGE / "pcb-viewer.js") + "</script>")
s = read(PAGE / "index.html")
parts_list, total = parts()
for key, value in {"STYLE": "<style>\n" + read(PAGE / "style.css") + "</style>", "HERO": read(PAGE / "hero.svg").strip(),
                   "PIPE_DRY": read(PAGE / "pipe-dry.svg").strip(), "PIPE_FLOW": read(PAGE / "pipe-flow.svg").strip(),
                   "PRESSURE": read(PAGE / "pressure.svg").strip(), "GERBER": read(PAGE / "gerber_view.html"),
                   "CODE": code(), "PARTS": parts_list, "TOTAL": total, "SCRIPTS": scripts, "LANG": "<script>\n" + read(PAGE / "lang.js") + "</script>",
                   "REPO": f'<p class="note">Design files and code: <a href="{REPO}">on GitHub</a>.</p>' if REPO else ""}.items():
    assert s.count("{{" + key + "}}") == 1, key
    s = s.replace("{{" + key + "}}", value)
(WEB / "index.html").write_text(s, encoding="utf-8", newline="\n")
print("web/index.html", len(s) // 1024, "KB; schematic", len(svg) // 1024, "KB")
