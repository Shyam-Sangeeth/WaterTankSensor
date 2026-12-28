"""Makes the box's pictures for the guide, web/box-*.webp, from box/watertank-box.scad. Run it again after changing the
box. Each view is rendered on a light and a dark background; the difference between the two gives a clear background."""
import pathlib
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

from PIL import Image, ImageChops

ROOT = pathlib.Path(__file__).resolve().parent.parent
SCAD = pathlib.Path.home() / ".tools/openscad/openscad.com"
SCHEMES = {"Tomorrow": 0xf8, "Tomorrow Night": 0x1d}     # the red of their backgrounds
# name: (part, picture size, camera angles, projection, how many times larger it's rendered for smooth edges)
VIEWS = {
    "front": ("open", (800, 1100), "90,0,0", "o", 3),
    "wall": ("assembly", (800, 1100), "68,0,28", "p", 3),
    "lid": ("lid_inside", (800, 1100), "32,0,10", "p", 3),
    "cut": ("section", (2800, 4480), "90,0,270", "o", 1),
}


def render(job):
    name, scheme, out = job
    part, (w, h), angles, proj, k = VIEWS[name]
    r = subprocess.run([str(SCAD), "-o", str(out), "-D", f'part="{part}"', "-D", "version=2", f"--imgsize={w * k},{h * k}",
                        f"--projection={proj}", f"--colorscheme={scheme}", "--viewall", "--autocenter", f"--camera=0,0,0,{angles},500",
                        str(ROOT / "box/watertank-box.scad")], capture_output=True, text=True)
    if r.returncode:
        sys.exit(r.stderr)


with tempfile.TemporaryDirectory() as d:
    d = pathlib.Path(d)
    jobs = [(n, s, d / f"{n}{i}.png") for n in VIEWS for i, s in enumerate(SCHEMES)]
    with ThreadPoolExecutor(8) as ex:
        list(ex.map(render, jobs))
    full = SCHEMES["Tomorrow"] - SCHEMES["Tomorrow Night"]
    for n, (_, size, *_) in VIEWS.items():
        a, b = (Image.open(d / f"{n}{i}.png").convert("RGB") for i in (0, 1))
        clear = ImageChops.difference(a, b).getchannel("R")          # 0 where the box is, full where only background shows
        a.putalpha(clear.point([255 - min(255, round(v * 255 / full)) for v in range(256)]))
        a = a.resize(size, Image.Resampling.BOX)
        a.save(ROOT / f"web/box-{n}.webp", quality=88, method=6)
        print(f"box-{n}.webp", size, "drawing", a.getchannel("A").getbbox())
