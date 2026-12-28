"""A small two-layer maze router: finds a path for each net on a 0.25 mm grid, keeping clear of everything else."""
import heapq
import math

G = 0.25           # grid, mm
CLEAR = 0.25       # copper to copper, mm
VIA_D = 0.8


class Router:
    def __init__(self, w, h, pads, holes, keepout):
        self.nx, self.ny = int(w / G) + 1, int(h / G) + 1
        self.w, self.h = w, h
        self.pads = pads              # (net, layers, x, y, half width, half height)
        self.holes = holes            # (x, y, radius)
        self.keepout = keepout        # (x0, y0, x1, y1): no tracks
        self.segs = []                # (net, layer, x0, y0, x1, y1, width)
        self.vias = []                # (net, x, y)

    def blocked(self, net, half):
        """Grid points a track of this half width can't use, per layer."""
        out = [bytearray(self.nx * self.ny), bytearray(self.nx * self.ny)]

        def fill(layers, x0, y0, x1, y1, r, dist):
            for iy in range(max(0, int((y0 - r) / G)), min(self.ny - 1, int((y1 + r) / G) + 1) + 1):
                for ix in range(max(0, int((x0 - r) / G)), min(self.nx - 1, int((x1 + r) / G) + 1) + 1):
                    if dist(ix * G, iy * G) < r - 1e-6:
                        for l in layers:
                            out[l][iy * self.nx + ix] = 1
        for n, layers, x, y, hw, hh in self.pads:
            if n != net:
                fill(layers, x - hw, y - hh, x + hw, y + hh, half + CLEAR,
                     lambda px, py: math.hypot(max(abs(px - x) - hw, 0), max(abs(py - y) - hh, 0)))
        for x, y, r in self.holes:
            fill((0, 1), x, y, x, y, r + half + 0.4, lambda px, py: math.hypot(px - x, py - y))
        for n, l, x0, y0, x1, y1, w in self.segs:
            if n != net:
                def d(px, py):
                    dx, dy = x1 - x0, y1 - y0
                    q = dx * dx + dy * dy
                    t = 0 if q == 0 else max(0, min(1, ((px - x0) * dx + (py - y0) * dy) / q))
                    return math.hypot(px - x0 - t * dx, py - y0 - t * dy)
                fill((l,), min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1), half + CLEAR + w / 2, d)
        for n, x, y in self.vias:
            if n != net:
                fill((0, 1), x, y, x, y, half + CLEAR + VIA_D / 2, lambda px, py: math.hypot(px - x, py - y))
        e = 0.5 + half
        for iy in range(self.ny):
            for ix in range(self.nx):
                x, y = ix * G, iy * G
                if x < e or y < e or x > self.w - e or y > self.h - e or any(a < x < c and b < y < d for a, b, c, d in self.keepout):
                    out[0][iy * self.nx + ix] = out[1][iy * self.nx + ix] = 1
        return out

    def route(self, net, points, width, bottom_cost=1.0, via_cost=8.0):
        """Joins the pads in points [(x, y, layers)] one at a time to what is already joined."""
        block = self.blocked(net, width / 2)
        vblock = self.blocked(net, VIA_D / 2)
        nx = self.nx
        cost = (1.0, bottom_cost)
        node = lambda x, y: (round(x / G), round(y / G))
        tree = set()
        real = {}
        for l in points[0][2]:
            ix, iy = node(*points[0][:2]); tree.add((l, ix, iy))
        for x, y, layers in points:
            real[node(x, y)] = (x, y)
        todo = list(points[1:])
        while todo:
            goals = {}
            for p in todo:
                ix, iy = node(*p[:2])
                for l in p[2]:
                    goals[(l, ix, iy)] = p
            dist = {s: 0 for s in tree}
            prev = {}
            q = [(0, s, None) for s in tree]
            heapq.heapify(q)
            end = None
            while q:
                d, s, came = heapq.heappop(q)
                if d > dist.get(s, 1e9):
                    continue
                if s in goals:
                    end = s
                    break
                l, x, y = s
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1)):
                    a, c = x + dx, y + dy
                    if not (0 <= a < nx and 0 <= c < self.ny):
                        continue
                    if block[l][c * nx + a] and (l, a, c) not in goals:
                        continue
                    nd = d + (1.414 if dx and dy else 1.0) * cost[l] + (0 if came in (None, (dx, dy)) else 0.6)
                    t = (l, a, c)
                    if nd < dist.get(t, 1e9):
                        dist[t] = nd; prev[t] = s; heapq.heappush(q, (nd, t, (dx, dy)))
                k = y * nx + x
                if not vblock[0][k] and not vblock[1][k]:
                    t = (1 - l, x, y)
                    nd = d + via_cost
                    if nd < dist.get(t, 1e9):
                        dist[t] = nd; prev[t] = s; heapq.heappush(q, (nd, t, None))
            if end is None:
                raise SystemExit(f"no route for {net} to {[p[:2] for p in todo]}")
            path = [end]
            while path[-1] in prev:
                path.append(prev[path[-1]])
            self.emit(net, path, width, real)
            tree.update(path)
            done = goals[end]
            for l in done[2]:
                tree.add((l,) + node(*done[:2]))
            todo.remove(done)

    def emit(self, net, path, width, real):
        xy = lambda s: real.get((s[1], s[2]), (s[1] * G, s[2] * G))
        i = 0
        while i < len(path) - 1:
            a, c = path[i], path[i + 1]
            if a[0] != c[0]:
                if (a[1], a[2]) not in real:          # a plated pad already joins both layers
                    self.vias.append((net, *xy(a)))
                i += 1
                continue
            d = (c[1] - a[1], c[2] - a[2])
            j = i + 1
            while j < len(path) - 1 and path[j + 1][0] == a[0] and (path[j + 1][1] - path[j][1], path[j + 1][2] - path[j][2]) == d \
                    and (path[j][1], path[j][2]) not in real:
                j += 1
            self.segs.append((net, a[0], *xy(a), *xy(path[j]), width))
            i = j
