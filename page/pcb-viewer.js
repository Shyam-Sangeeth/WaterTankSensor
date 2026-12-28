import * as THREE from "three";
import { OrbitControls } from "three/addons/controls/OrbitControls.js";
import { RoomEnvironment } from "three/addons/environments/RoomEnvironment.js";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
{
  // The PCB on its own: KiCad's 3D export (pcb.glb) with KiCad's top view (pcb-top.jpg) as its surface, plus the parts
  // KiCad has no model for: the Nano, ESP-01 and LM2596 modules. World: mm, z up, the board's centre at the origin; a
  // KiCad point (x, y) is at (x - 50, 25 - y).
  const box = document.getElementById("pcbview"), msg = document.getElementById("pcbmsg");
  if (box) {
    let started = false;
    new IntersectionObserver((es, ob) => {
      if (es.some((e) => e.isIntersecting) && !started) { started = true; ob.disconnect(); start(); }
    }, { rootMargin: "200px" }).observe(box);

    function start() {
      const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true });
      renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
      renderer.toneMapping = THREE.ACESFilmicToneMapping;
      box.appendChild(renderer.domElement);
      const scene = new THREE.Scene();
      scene.environment = new THREE.PMREMGenerator(renderer).fromScene(new RoomEnvironment(renderer), 0.04).texture;
      const camera = new THREE.PerspectiveCamera(30, 1, 1, 2000);
      camera.up.set(0, 0, 1);
      const controls = new OrbitControls(camera, renderer.domElement);
      controls.enableDamping = true; controls.minDistance = 40; controls.maxDistance = 600;
      const home = () => { camera.position.set(-20, -108, 88); controls.target.set(0, 2, 4); controls.update(); };
      home();
      scene.add(new THREE.HemisphereLight(0xffffff, 0x404050, 0.6));
      const sun = new THREE.DirectionalLight(0xffffff, 1.5); sun.position.set(-80, -120, 260); scene.add(sun);
      const fill = new THREE.DirectionalLight(0xffffff, 0.5); fill.position.set(120, 140, 120); scene.add(fill);

      const std = (color, extra = {}) => new THREE.MeshStandardMaterial({ color, roughness: 0.55, metalness: 0.05, envMapIntensity: 0.35, side: THREE.DoubleSide, ...extra });
      const add = (geo, m, x = 0, y = 0, z = 0) => { const o = new THREE.Mesh(geo, m); o.position.set(x, y, z); scene.add(o); return o; };
      const cube = (w, d, h, m, x, y, z) => add(new THREE.BoxGeometry(w, d, h), m, x, y, z);
      const tbox = (w, d, h, side, top, x, y, z) => add(new THREE.BoxGeometry(w, d, h), [side, side, side, side, top, side], x, y, z);
      const tex = (w, h, draw) => {
        const c = document.createElement("canvas"); c.width = w; c.height = h; draw(c.getContext("2d"), w, h);
        const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; return t;
      };
      const kx = (x) => x - 50, ky = (y) => 25 - y;     // KiCad -> world
      const T = 1.6;                                      // board thickness; z = 0 is its underside

      // the board and its parts from KiCad (glTF: metres, y up)
      const parts = new THREE.Group(); parts.matrixAutoUpdate = false;
      parts.matrix.set(1000, 0, 0, -50, 0, 0, -1000, 25, 0, 1000, 0, 0, 0, 0, 0, 1);
      scene.add(parts);
      new GLTFLoader().load("pcb.glb", (g) => { parts.add(g.scene); if (msg) msg.remove(); },
        undefined, () => { if (msg) msg.textContent = window.tankLang.L("The 3D board couldn't load. Reload the page to try again."); });
      // its top face: KiCad's top view, on the outline with the three holes
      const outline = new THREE.Shape([[0, 0], [100, 0], [100, 50], [0, 50]].map(([x, y]) => new THREE.Vector2(x, y)));
      for (const [x, y] of [[17.2, 3.6], [96.4, 23.75], [17.2, 46.2]]) { const p = new THREE.Path(); p.absarc(x, y, 1.6, 0, Math.PI * 2, true); outline.holes.push(p); }
      const topGeo = new THREE.ShapeGeometry(outline, 24);
      { const uv = topGeo.attributes.uv, pos = topGeo.attributes.position;
        for (let i = 0; i < pos.count; i++) uv.setXY(i, pos.getX(i) / 100, 1 - pos.getY(i) / 50); }
      const topTex = new THREE.TextureLoader().load("pcb-top.jpg"); topTex.colorSpace = THREE.SRGBColorSpace; topTex.anisotropy = 8;
      const top = new THREE.Mesh(topGeo, std(0xffffff, { map: topTex, roughness: 0.5 }));
      top.matrixAutoUpdate = false; top.matrix.set(1, 0, 0, -50, 0, -1, 0, 25, 0, 0, 1, T + 0.02, 0, 0, 0, 1);
      scene.add(top);

      const plastic = std(0x111111, { roughness: 0.6 }), gold = "#c9a646", tin = std(0xcfd2d6, { metalness: 0.85, roughness: 0.3 });
      const chip = std(0x1a1a1a, { roughness: 0.4 });
      const dot = (g, x, y) => { g.fillStyle = gold; g.beginPath(); g.arc(x, y, 8, 0, 7); g.fill(); g.fillStyle = "#111"; g.beginPath(); g.arc(x, y, 3.5, 0, 7); g.fill(); };
      const Z = T + 8.5 + 2.5;                            // module boards sit on 8.5 mm sockets and 2.5 mm pin headers
      const socket = (w, d, x, y) => { cube(w, d, 8.5, plastic, kx(x), ky(y), T + 4.25); cube(w, d, 2.5, plastic, kx(x), ky(y), T + 9.75); };

      // Arduino Nano (U1), USB to the right
      const nanoTex = tex(864, 356, (g, w, h) => {
        g.fillStyle = "#0e5a8a"; g.fillRect(0, 0, w, h);
        for (let i = 0; i < 15; i++) for (const y of [25.6, 330.4]) dot(g, 78.8 + i * 50.8, y);
        g.fillStyle = "#f2f2f2"; g.font = "700 30px Arial"; g.textAlign = "center"; g.fillText("ARDUINO NANO", 270, 100);
      });
      socket(38.1, 2.54, 75.28, 2.56); socket(38.1, 2.54, 75.28, 17.8);
      tbox(43.2, 17.8, 1.6, std(0x0e5a8a), std(0xffffff, { map: nanoTex, roughness: 0.5 }), kx(75.16), ky(10.18), Z + 0.8);
      cube(9, 7.6, 3.9, tin, kx(94.6), ky(10.18), Z + 1.6 + 1.95);
      { const c = cube(7, 7, 1, chip, kx(70), ky(10.6), Z + 2.1); c.rotation.z = Math.PI / 4; }

      // ESP-01 (U2), antenna to the board's edge
      const espTex = tex(143, 248, (g, w, h) => {
        g.fillStyle = "#14233f"; g.fillRect(0, 0, w, h);
        g.strokeStyle = "#b8963e"; g.lineWidth = 5; g.beginPath(); g.moveTo(14, 60);
        for (let i = 0; i < 5; i++) { g.lineTo(14 + i * 24, 14); g.lineTo(26 + i * 24, 14); g.lineTo(26 + i * 24, 50); g.lineTo(38 + i * 24, 50); }
        g.stroke();
        for (const y of [205, 230.4]) for (let i = 0; i < 4; i++) dot(g, 33.4 + i * 25.4, y);
      });
      socket(10.16, 5.08, 45.21, 22.87);
      tbox(14.3, 24.8, 1, std(0x14233f), std(0xffffff, { map: espTex, roughness: 0.5 }), kx(45.21), ky(13.5), Z + 0.5);
      cube(5, 5, 0.9, chip, kx(45.2), ky(11.5), Z + 1.45); cube(4, 5, 1.2, chip, kx(45.2), ky(17), Z + 1.6);

      // LM2596 module (U3) on short pins
      const lmTex = tex(860, 420, (g, w, h) => {
        g.fillStyle = "#1c4fa0"; g.fillRect(0, 0, w, h); g.fillStyle = "#f2f2f2"; g.font = "700 28px Arial"; g.textAlign = "center";
        for (const [x, y, t, d] of [[36, 37, "IN+", 60], [36, 383, "IN-", 60], [824, 383, "OUT-", -64], [824, 37, "OUT+", -64]]) { dot(g, x, y); g.fillStyle = "#f2f2f2"; g.fillText(t, x + d, y + 10); }
      });
      const LZ = T + 3;
      for (const x of [57.1, 96.5]) for (const y of [30.25, 47.55]) cube(0.64, 0.64, 7, tin, kx(x), ky(y), T + 2);
      tbox(43, 21, 1.6, std(0x1c4fa0), std(0xffffff, { map: lmTex, roughness: 0.5 }), kx(76.8), ky(38.9), LZ + 0.8);
      const upright = (r, h2, m, x, y) => { const o = add(new THREE.CylinderGeometry(r, r, h2, 32), m, kx(x), ky(y), LZ + 1.6 + h2 / 2); o.rotation.x = Math.PI / 2; };
      for (const x of [62.5, 91]) { upright(4, 9, std(0xc9ccd1, { metalness: 0.6 }), x, 40.5); }
      cube(12, 12, 7, std(0x2b2b2b, { roughness: 0.7 }), kx(81.5), ky(41.5), LZ + 1.6 + 3.5);
      cube(10, 8.5, 4.4, chip, kx(71.2), ky(41.5), LZ + 1.6 + 2.2);
      cube(9.5, 4.8, 9.5, std(0x2f62c9), kx(76.8), ky(31.4), LZ + 1.6 + 4.75);

      document.getElementById("pcbreset")?.addEventListener("click", home);
      const size = () => { const w = box.clientWidth, h = box.clientHeight; renderer.setSize(w, h, false); renderer.domElement.style.width = "100%"; renderer.domElement.style.height = "100%"; camera.aspect = w / h; camera.updateProjectionMatrix(); };
      new ResizeObserver(size).observe(box); size();
      let visible = true;
      new IntersectionObserver((es) => { visible = es.some((e) => e.isIntersecting); }).observe(box);
      (function tick() { if (visible) { controls.update(); renderer.render(scene, camera); } requestAnimationFrame(tick); })();
    }
  }
}
