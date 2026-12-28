// Box for the water tank board (V 1.0.1 or V 2.0, both 100 x 50 mm). It hangs on a wall with the cables at the bottom.
// X = across, Y = up the wall, Z = out from the wall. Prints as modelled: the box on its back, the lid on its face.
part = "assembly";   // [assembly, open, section, lid_inside, box, lid, lid_print, clash]; open = without the lid, section = cut through the middle
version = 1;         // the board shown inside: 1 = V 1.0.1, 2 = V 2.0

wall = 2.4;
back = 3;
pcb = [100, 50, 1.6];
standoff = 6;        // room under the board for the solder joints
side = 10;           // beside the board, both sides: the power wires (left on V 1.0.1, right on V 2.0)
below = 36;          // under the board: the cables' foam seal, the tie bar and the bends of the cables
above = 4;
in = [pcb[1] + 2 * side, below + pcb[0] + above, 40];
out = [in[0] + 2 * wall, in[1] + 2 * wall, back + in[2]];

hole = [32, 14, 12];         // the one hole for all the cables: width, height, its middle above the back. A 5-pin JST XH plug passes
tie = [14, 4, 5];            // bar for a cable tie, behind the cables' seal: length, width, height
corner = 6;                  // radius of the box's corners

// The lid's seal: a soft closed-cell foam strip in the lid, pressed by the box's rim
foam = [5, 3, 2];            // strip: width, thickness, thickness when the lid is on
tip = 1.2;                   // the rim is this thin at the top, so it presses in with little force
inner = [1.6, 4.5];          // the lid's inner rim, which holds the strip: thickness, height
// The cables' seal: two foam pieces, one behind and one in front of the cables, squeezed when the lid goes on
plug = [40, 10, 24];         // space for the two pieces: width, depth, height when squeezed (each piece is 40 x 10 x 14 loose)
pocket = 2;                  // walls around them

clip = [8, 1.6, 1.0, 0.3];   // board hooks: width, arm thickness, catch, gap to the board's edge
ends = 0.5;                  // gap at the board's two ends; ASA shrinks up to about 0.7 mm over the board's length
clips_l = [28, 80];          // KiCad x of the hooks on the board's y = 0 edge, and on its y = 50 edge
clips_r = [22, 80];
ledges = [[4, 12], [88, 93]];// more support along both edges, KiCad x from, to

lid_t = 2.4;
skirt = [13, 1.8, 0.3];      // the lid's rim outside the box: how far it reaches down, thickness, gap
snap = [12, 0.6, 11];        // snaps: width, how far they catch, depth below the box's rim. Deep, so their arms bend easily
snap_y = [28, out[1] / 2, out[1] - 28];   // on both sides, plus one in the middle of the top and the bottom
pry = [12, 1.8, 1.8];        // ledges to lift the lid from with a flat screwdriver: width, how far out, gap for the blade
pry_x = [13, out[0] - 13];
ear = [13, 16, 4.5];         // wall ears: width, height, screw hole
ear_y = [14, out[1] - 14];

px = wall + side;            // the board's corner in the box
py = wall + below;
module on_board(kx, ky, z = 0) translate([px + ky, py + kx, back + standoff + z]) children();

module plan(g) translate([-g, -g]) offset(r = max(corner + g, 0.6), $fn = 48) offset(delta = -max(corner + g, 0.6)) square([out[0] + 2 * g, out[1] + 2 * g]);
module at_snaps() {          // x = 0 on the box's outside, +x into the wall, y along it
    for (y = snap_y) { translate([0, y, 0]) children(); translate([out[0], y, 0]) rotate(180) children(); }
    translate([out[0] / 2, 0, 0]) rotate(90) children();
    translate([out[0] / 2, out[1], 0]) rotate(-90) children();
}

module hook() {              // the board's edge at x = 0, the board towards +x
    zt = standoff + pcb[2];
    translate([-clip[3] - clip[1], -clip[0] / 2, 0]) cube([clip[1], clip[0], zt + 2.2]);
    translate([-clip[3], clip[0] / 2, zt + 0.1]) rotate([90, 0, 0]) linear_extrude(clip[0]) polygon([[0, 0], [clip[2] + clip[3], 0], [0, 2.1]]);
    translate([0.3, -clip[0] / 2, 0]) cube([1.2, clip[0], standoff]);
}

module box() difference() {
    union() {
        difference() {
            union() {
                linear_extrude(out[2] - (wall - tip)) plan(0);
                hull() { translate([0, 0, out[2] - (wall - tip) - 0.01]) linear_extrude(0.01) plan(0); translate([0, 0, out[2] - 0.01]) linear_extrude(0.01) plan(tip - wall); }
            }
            translate([0, 0, back]) linear_extrude(out[2]) plan(-wall);
        }
        // the pocket for the cables' foam; its inner wall is open towards the lid
        translate([out[0] / 2, wall, back]) difference() {
            translate([-plug[0] / 2 - pocket, -0.1, -0.1]) cube([plug[0] + 2 * pocket, plug[1] + pocket + 0.1, plug[2] + 3]);
            translate([-plug[0] / 2, -1, 0]) cube([plug[0], plug[1] + 1, 50]);
            hull() for (m = [-1, 1], z = [hole[2], 60]) translate([m * (hole[0] - hole[1]) / 2, plug[1] - 1, z]) rotate([-90, 0, 0]) cylinder(d = hole[1], h = pocket + 2, $fn = 48);
        }
        for (x = pry_x) translate([x, 0.05, out[2] - skirt[0] - pry[2]]) rotate([90, 0, 90]) translate([0, 0, -pry[0] / 2]) linear_extrude(pry[0]) polygon([[0, 0], [-pry[1], 0], [-pry[1], -1], [0, -1 - pry[1]]]);
        for (y = ear_y, m = [0, 1]) translate([m * out[0], y, 0]) mirror([m, 0, 0]) difference() {
            hull() { translate([0, -ear[1] / 2, 0]) cube([1, ear[1], 4]); translate([-ear[0] + 5, 0, 0]) cylinder(r = 5, h = 4, $fn = 40); }
            translate([-ear[0] / 2 - 1, 0, -1]) cylinder(d = ear[2], h = 6, $fn = 32);
        }
        for (k = clips_l) translate([px, py + k, back]) hook();
        for (k = clips_r) translate([px + pcb[1], py + k, back]) mirror([1, 0, 0]) hook();
        for (l = ledges, m = [0, 1]) translate([m ? px + pcb[1] - 1.5 : px, py + l[0], back]) cube([1.5, l[1] - l[0], standoff]);
        translate([out[0] / 2 - tie[0] / 2, wall + plug[1] + pocket + 3, back]) difference() {
            cube(tie);
            translate([3.5, -1, -0.01]) cube([tie[0] - 7, tie[1] + 2, 2.5]);
        }
        // stops at the board's two ends
        for (kx = [-ends - 2, pcb[0] + ends], ky = [4, 40]) translate([px + ky, py + kx, back]) cube([6, 2, standoff + pcb[2]]);
    }
    // the cable hole, with a bevel outside so it can't cut the cables
    hull() for (m = [-1, 1]) translate([out[0] / 2 + m * (hole[0] - hole[1]) / 2, -1, back + hole[2]]) rotate([-90, 0, 0]) cylinder(d = hole[1], h = wall + 2, $fn = 48);
    hull() for (m = [-1, 1]) translate([out[0] / 2 + m * (hole[0] - hole[1]) / 2, -0.01, back + hole[2]]) rotate([-90, 0, 0]) cylinder(d1 = hole[1] + 2, d2 = hole[1], h = 1, $fn = 48);
    // grooves for the lid's snaps, not through the wall
    translate([0, 0, out[2] - snap[2]]) at_snaps() translate([-1, -snap[0] / 2 - 0.5, -1.5]) cube([1 + snap[1] + 0.3, snap[0] + 1, 2.05]);
}

module lid() {               // in place on the box
    g = skirt[2]; t = skirt[1]; f = foam[2];
    translate([0, 0, out[2]]) {
        translate([0, 0, f]) linear_extrude(lid_t) plan(g + t);
        // the outer rim, slit beside each snap so the snap can bend; the slits stay below the foam
        difference() {
            translate([0, 0, -skirt[0]]) linear_extrude(skirt[0] + f + 0.1) difference() { plan(g + t); plan(g); }
            at_snaps() for (d = [-1, 1]) translate([-5, d * (snap[0] / 2 + 1) - 0.4, -skirt[0] - 1]) cube([6, 0.8, skirt[0] + 0.5]);
        }
        translate([0, 0, -snap[2]]) at_snaps() translate([-g, snap[0] / 2, 0]) rotate([90, 0, 0])
            linear_extrude(snap[0]) polygon([[-0.5, -1.5], [0, -1.5], [g + snap[1], -0.3], [g + snap[1], 0.1], [0, 0.6], [-0.5, 0.6]]);
        // the inner rim
        translate([0, 0, f - inner[1]]) linear_extrude(inner[1] + 0.1) difference() { plan(g - foam[0] - 0.2); plan(g - foam[0] - 0.2 - inner[0]); }
        // the foot that squeezes the cables' foam
        y0 = foam[0] + 0.2 - g; z0 = back + plug[2] - out[2];
        translate([out[0] / 2 - plug[0] / 2 + 0.5, 0, 0]) rotate([90, 0, 90]) linear_extrude(plug[0] - 1)
            polygon([[y0, f + 0.1], [y0, z0 + 5], [wall + 0.5, z0 + 2.5], [wall + 0.5, z0], [wall + plug[1] - 0.5, z0], [wall + plug[1] - 0.5, f + 0.1]]);
    }
}
module lid_foam(loose = false) translate([0, 0, out[2] + foam[2] - foam[1]]) difference() {
    linear_extrude(foam[1]) difference() { plan(skirt[2] - 0.05); plan(skirt[2] - foam[0]); }
    if (!loose) translate([0, 0, -1]) linear_extrude(1 + foam[1] - foam[2]) difference() { plan(1); plan(-wall); }
}
module cable_foam(front = true) translate([out[0] / 2 - plug[0] / 2, wall, back]) cube([plug[0], plug[1], front ? plug[2] : hole[2]]);

module block(kx0, ky0, kx1, ky1, z0, z1, c) color(c) translate([px + ky0, py + kx0, back + standoff + pcb[2] + z0]) cube([ky1 - ky0, kx1 - kx0, z1 - z0]);
module can(kx, ky, d, h) color("#33404d") on_board(kx, ky, pcb[2]) cylinder(d = d, h = h, $fn = 40);
module nano(kx0, ky0, usb) { block(kx0, ky0, kx0 + 43.2, ky0 + 18, 11, 12.6, "#1565c0"); block(kx0 + 3, ky0 + 0.2, kx0 + 41, ky0 + 2.7, 0, 11, "#222"); block(kx0 + 3, ky0 + 15.3, kx0 + 41, ky0 + 17.8, 0, 11, "#222"); block(usb - 9, ky0 + 5, usb, ky0 + 13, 12.6, 16.6, "#b8bec4"); }
module board() {
    color("#1f6b45") on_board(0, 0) cube([pcb[1], pcb[0], pcb[2]]);
    // JST plugs with the wires' bends; sizes from the parts' drawings
    if (version == 1) {
        block(2, 2.4, 8, 17.7, 0, 20, "#eee"); block(2, 20, 8, 32.6, 0, 20, "#eee"); block(0.6, 33, 10.6, 48.8, 0, 11, "#2e7d32");
        block(11.4, 0.6, 21.6, 10, 0, 11, "#2e7d32"); nano(54.5, 1.3, 99.5); block(26, 1, 51, 15.8, 11, 13, "#1565c0"); block(46, 3, 50, 14, 0, 11, "#222");
        block(54.5, 26.6, 97.5, 47.6, 2.5, 17, "#1565c0"); can(46.1, 22.6, 10, 21); can(46.5, 44.9, 6.5, 12);
    } else {
        block(2, 0.9, 8.4, 16.1, 0, 20, "#eee"); block(2, 17.9, 8.4, 30.6, 0, 20, "#eee"); block(0.8, 33.6, 11, 49.3, 0, 11, "#2e7d32");
        block(41.3, 39, 51.8, 49.2, 0, 11, "#2e7d32"); nano(53.5, 1.1, 99.6); block(37.7, 0.6, 52.4, 25.8, 11, 13, "#1565c0"); block(40, 20, 50.5, 25.5, 0, 11, "#222");
        block(55.3, 28.4, 98.4, 49.4, 2.5, 17, "#1565c0"); can(33.4, 44.2, 10, 21); can(37.1, 31.6, 6.5, 12);
    }
}
module cables(from = 20) color("#66717c") for (i = [0:5]) translate([out[0] / 2 - 10 + (i % 3) * 10, from, back + (i < 3 ? 8.6 : 15.2)]) rotate([90, 0, 0]) cylinder(d = 5.5, h = from + 38, $fn = 24);

if (part == "box") box();
if (part == "lid") lid();
if (part == "lid_print") translate([0, 0, out[2] + foam[2] + lid_t]) rotate([180, 0, 0]) lid();
if (part == "lid_inside") translate([0, 0, out[2] + foam[2] + lid_t]) rotate([180, 0, 0]) { color("#4a90d9") render() lid(); color("#f5a623") render() lid_foam(true); }
if (part == "clash") { intersection() { box(); union() { board(); cables(); } } intersection() { lid(); union() { board(); cables(); box(); } } }
// as it hangs on the wall
if (part == "assembly" || part == "open") rotate([90, 0, 0]) {
    color("#f2f3f4") box(); board(); cables(); color("#f5a623") render() difference() { cable_foam(part == "assembly"); cables(); }
    if (part == "assembly") color("#4a90d9") render() lid();
}
// cut through the middle, seen from the side
module half(c) color(c) render() difference() { children(); translate([-50, -100, -10]) cube([50 + out[0] / 2, 400, 200]); }
if (part == "section") rotate([90, 0, 0]) {
    half("#c9ced3") box(); half("#4a90d9") lid(); half("#66717c") cables(); half("#1f6b45") on_board(0, 0) cube([pcb[1], pcb[0], pcb[2]]);
    half("#f5a623") lid_foam(); half("#f5a623") difference() { cable_foam(); cables(); }
}
echo(outside = [out[0] + 2 * (skirt[1] + skirt[2]), out[1] + 2 * (skirt[1] + skirt[2])], with_ears = out[0] + 2 * ear[0], depth = out[2] + foam[2] + lid_t);
