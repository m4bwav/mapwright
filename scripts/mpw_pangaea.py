"""mapwright way back round the whole globe: the lands of a world map put together again (wishlist W14). Standard library only.

mpw_back hands over to this module when a map holds the whole globe. Then every land is there in full and none is cut by the edge:
the lands move on the ball (mpw_globe), and the world before they parted becomes a map of its own.
  lands    the heights of the map on cells of one degree. Every land is one; two that hang together by a narrow neck are two
  ways     every land turns about poles, as atlases of plate motions write it: latitude, longitude, degrees
  middle   a map of a globe has to be cut somewhere: the old one is cut where that parts the least land
  views    the old lands seen from above their middle, and the stages as ovals. Both keep areas true
What mpw_back says of the flat version holds here too: it is a guess, and a made-up map has no past.
"""
import functools
import math
import os

import mpw_gen as G
import mpw_plates as P
from mpw_back import (BESIDE, CROSS, LAND, LEAST, NEW, OLD, RIDE_KM, RIFT, SEAM, SHELF, SHELF_KM, SPEED, STEEP, TEAR, TINT, WAS, between, compass, drained, outline,
                      again_today, pieces, strip, years)
from mpw_globe import (PIN_KM, R, STILL, Globe, Land, Rings, after, axis, cross, dot, far, lonlat, nearest, put, spin, step, toward, undo, unit, vec, whole)       # noqa: F401

VERSION = "back-2"


# ------------------------------------------------------------------ a map of the whole globe
DEGREES = 1.0                           # size of the cells on which the lands are fitted
BIG_KM2, FAR_KM = 120000.0, 2000.0      # an island at least this large rides with the nearest land even from this far out
YIELD = 1.0 / 3.0                       # share of an island that may lie where another land lay; with more it has come up since
GAP, TOL = 150.0, 107.0                 # km between two coasts that lie together, and how much more or less passes


class Frame:
    """The even map of a globe: longitudes from -180 at its left edge to 180, latitudes from `top` down to `low`."""

    def __init__(self, frame, band):
        (self.w, self.h), (self.top, self.low) = frame, band

    def place(self, x, y):
        return vec(2.0 * math.pi * (x / self.w - 0.5), math.radians(max(-90.0, min(90.0, self.top + (self.low - self.top) * y / self.h))))

    def spot(self, p):
        lon, lat = lonlat(p)
        return (lon / (2.0 * math.pi) + 0.5) * self.w, (math.degrees(lat) - self.top) / (self.low - self.top) * self.h


def level(e):
    """Metres between some points, from [(weight, metres)]: land where most of what lies round is land, at the height of the land alone,
    and sea likewise. So a steep coast does not creep out into the sea."""
    dry = sum(w * max(-1.0, min(1.0, z / 250.0 + (0.02 if z >= 0 else -0.02))) for w, z in e) >= 0
    t = sum(w for w, z in e if (z >= 0) == dry)
    v = sum(w * z for w, z in e if (z >= 0) == dry) / t if t else 0.0
    return max(0.0, v) if dry else min(-0.1, v)


class Ground:
    """The heights of a map, at any place."""

    def __init__(self, frame, M, z):
        self.frame, self.M, self.z, self.sp, X, Y = frame, M, z, M["sp"], M["X"], M["Y"]
        self.box, self.net = (min(X), min(Y), max(X), max(Y)), {}
        for t in M["tris"]:                             # triangles of the mesh by the square they lie in
            xs, ys = [X[c] for c in t], [Y[c] for c in t]
            for i in range(int(min(xs) // self.sp), int(max(xs) // self.sp) + 1):
                for j in range(int(min(ys) // self.sp), int(max(ys) // self.sp) + 1):
                    self.net.setdefault((i, j), []).append(t)

    def corners(self, p):
        """[(mesh point, its weight)] for a place: the triangle it lies in. Beyond the points at the rim it is that of the rim."""
        X, Y, (x, y), (x0, y0, x1, y1) = self.M["X"], self.M["Y"], self.frame.spot(p), self.box
        x, y = min(x1, max(x0, x)), min(y1, max(y0, y))
        for a, b, c in self.net.get((int(x // self.sp), int(y // self.sp)), ()):
            ux, uy, vx, vy, px, py = X[b] - X[a], Y[b] - Y[a], X[c] - X[a], Y[c] - Y[a], x - X[a], y - Y[a]
            t = ux * vy - uy * vx
            v, w = (px * vy - py * vx) / t, (ux * py - uy * px) / t
            if v >= -1e-9 and w >= -1e-9 and v + w <= 1 + 1e-9:
                return (a, 1.0 - v - w), (b, v), (c, w)
        nx, ny = self.M["nx"], self.M["ny"]             # a gap at the rim: the nearest point
        i, j = int(x / self.sp) - self.M["gx0"], int(y / self.sp) - self.M["gy0"]
        near = [b * nx + a for b in range(j - 2, j + 3) for a in range(i - 2, i + 3) if 0 <= a < nx and 0 <= b < ny]
        return ((min(near, key=lambda c: ((X[c] - x) ** 2 + (Y[c] - y) ** 2, c)), 1.0),)

    def sampled(self, S):
        """Heights on the cells of the globe."""
        return [round(level([(w, self.z[c]) for c, w in self.corners(p)]), 1) for p in S.places]


def pole(g):
    """A motion as its pole and angle, in degrees: (latitude, longitude, angle), the way atlases of plate motions write it."""
    p, t = axis(g)
    lon, lat = lonlat(p)
    return round(math.degrees(lat), 6), round(math.degrees(lon), 6), round(math.degrees(t), 6)


def turn_of(e):
    """The motion of a pole and an angle."""
    return spin(vec(math.radians(e[1]), math.radians(e[0])), math.radians(e[2]))


def where(way, t):
    """The motion that brings a land from today to where it lay t million years ago. way: [((lat, lon, angle), age)]."""
    g = STILL
    for e, age in way if t > 0 else ():
        g = after(g, turn_of((e[0], e[1], e[2] * min(1.0, t / age if age > 0 else 1.0))))
    return g


def northing(p):
    """The directions to the east and to the north at a place."""
    e = (-p[1], p[0], 0.0)
    e = unit(e) if abs(p[2]) < 1.0 - 1e-12 else (1.0, 0.0, 0.0)
    return e, cross(p, e)


def heading(p, way):
    """A direction at a place as (to the east, to the south), as on a map."""
    e, n = northing(p)
    return dot(way, e), -dot(way, n)


def touching(lab, S):
    """Where two pieces hang together today: {(i, j): [places]}, one place for each side of a cell on their border."""
    out = {}
    for c, k in enumerate(lab):
        for o, *_ in S.beside[c] if k >= 0 else ():
            if o > c and lab[o] >= 0 and lab[o] != k:
                p, q = S.places[c], S.places[o]
                out.setdefault((min(k, lab[o]), max(k, lab[o])), []).append(unit((p[0] + q[0], p[1] + q[1], p[2] + q[2])))
    return out


def seams(shapes, at, gap, tol, joined):
    """Where two lands lay side by side: for each pair (i, j) the places of the crack, each a dict(run: km of coast, then: km between the
    coasts, now: km today, i, j: its place on either land today, u, v: which way the coast of i and of j looks)."""
    out = {}
    for i in range(len(shapes)):
        for j in range(i + 1, len(shapes)):
            a, g, rows = shapes[i], after(undo(at[i]), at[j]), []
            for x, y, z, u, v, w, run, *_ in shapes[j].coast:
                p, way = put(g, (x, y, z)), put(g, (u, v, w))
                d, n = a.at(p), a.side[a.S.at(p)]
                if d <= gap + 1.5 * tol and n and -dot(n, way) >= 0.3:
                    rows.append(dict(run=run, then=d, now=far(p, (x, y, z)), i=p, j=(x, y, z), u=n, v=(u, v, w)))
            for q in joined.get((i, j), ()):
                p = put(g, q)
                d = a.at(p)
                if d <= gap + 1.5 * tol:
                    rows.append(dict(run=a.S.km, then=d, now=far(p, q), i=p, j=q, u=None, v=None))
            if sum(r["run"] for r in rows) >= max(3 * a.S.km, 0.02 * min(a.length, shapes[j].length)):
                out[(i, j)] = rows
    return out


def order(shapes, at, cracks):
    """The seas from the one that opened last to the one that opened first: [dict(kids, parts, wide)]. wide: km between the two sides
    today, and no less than the seas within them."""
    nodes, live = [], {k: ([k], 0.0) for k in range(len(shapes))}
    while len(live) > 1:
        best = None
        for a in sorted(live):
            for b in sorted(live):
                if a < b:
                    rows = between(cracks, live[a][0], live[b][0])
                    if rows:
                        key = (0, sum(r["run"] * r["now"] for r in rows) / sum(r["run"] for r in rows), a, b)
                    else:                       # they do not touch: how far their nearest lands have come
                        key = (1, min(far(put(after(undo(at[i]), at[j]), shapes[j].mid), shapes[j].mid) for i in live[a][0] for j in live[b][0]), a, b)
                    best = min(best or key, key)
        _, wide, a, b = best
        wide = max(wide, live[a][1], live[b][1])
        nodes.append(dict(kids=[a, b], parts=[sorted(live[a][0]), sorted(live[b][0])], wide=wide))
        live[len(shapes) + len(nodes) - 1] = (live.pop(a)[0] + live.pop(b)[0], wide)
    return nodes


def travels(shapes, at, nodes, ages):
    """For each land the motions that carry it from today to where it lay, the outermost first: [((lat, lon, angle), age at which it is
    done)]. Every group of lands turns about a pole of its own, so nothing drifts away as a whole."""
    n, S = len(shapes), shapes[0].S
    spots = [[S.places[c] for c in p.cells[::max(1, len(p.cells) // 120)]] for p in shapes]
    heavy = [len(p.cells) / float(len(q)) for p, q in zip(shapes, spots)]
    place = [undo(at[k]) for k in range(n)]
    for e in nodes:
        some = [(put(at[k], q), q, heavy[k]) for k in sorted(e["parts"][0] + e["parts"][1]) for q in spots[k]]
        place.append(nearest([t[:2] for t in some], [t[2] for t in some]))
    out = {}

    def down(node, way):
        if node < n:
            out[node] = way
            return
        for kid in nodes[node - n]["kids"]:
            down(kid, way + [(pole(after(place[node], undo(place[kid]))), ages[node - n])])
    down(n + len(nodes) - 1, [])
    return [out[k] for k in range(n)]


def crossed(S, body, sea, ways, total):
    """The largest share of the land that lies over other land at eleven times from the break to today. body: the cells of each land.
    sea: km from each."""
    worst = 0.0
    for q in range(11):
        at = [where(w, total * (1.0 - q / 10.0)) for w in ways]
        back, hit, n = [undo(g) for g in at], 0, 0
        for i, cells in enumerate(body):
            for c in cells[::5]:
                n += 1
                v = put(at[i], S.places[c])
                hit += any(S.value(sea[j], put(back[j], v)) < 0 for j in range(len(body)) if j != i)
        worst = max(worst, 0.5 * hit / n)           # both lands count the same place
    return worst


# ------------------------------------------------------------------ the ground at any time
class Ball:
    """The globe of today, its lands and their ways: gives the ground of any time in between."""

    def __init__(self, ground, lab, shapes, sea, ways, nodes, ages, gap, seed, shallow=False):
        """shallow: the map does not know the depths of its sea, so the floor of the run stays to the end."""
        self.shallow = shallow
        self.ground, self.lab, self.shapes, self.sea, self.ways = ground, lab, shapes, sea, ways
        self.gap, self.seed, self.total, S = gap, seed, ages[-1], shapes[0].S
        self.S, self.top = S, [-3000.0 if k == -3 else v for k, v in zip(lab, ground.z)]        # islands far out are not there yet
        self.closed = [where(w, self.total) for w in ways]
        self.open = [undo(g) for g in self.closed]
        self.when, self.bond = {}, list(range(len(shapes)))     # how long ago two lands parted; those that never did are one
        for e, age in zip(nodes, ages):
            if not age:
                one = [self.bond[p[0]] for p in e["parts"]]
                self.bond = [min(one) if v in one else v for v in self.bond]
            for i in e["parts"][0]:
                for j in e["parts"][1]:
                    self.when[(i, j)] = self.when[(j, i)] = age

    def high(self, k, p):
        """Metres of land k, and of those it hangs together with, at a place of today. The coast runs midway between land and sea."""
        lab, top, bond = self.lab, self.top, self.bond
        e = [(w, top[c] if lab[c] < 0 or bond[lab[c]] == bond[k] else -200.0) for c, w in self.ground.corners(p)]
        return level(e)

    def rough(self, p):
        """Low hills from 0 to 1 that fit together all round the globe."""
        import mpw_gen as G
        x, y, z = (v * R / 900.0 for v in p)
        return sum(w * w * G.fbm(self.seed + 73 + k, a, b, 1.0, 3) for k, (w, a, b) in enumerate(((p[2], x, y), (p[0], y, z), (p[1], z, x))))

    def trail(self, k, j, t):
        """Motions from today's place of land k to today's place of land j at eight times since the two parted: where j passed by."""
        times = [t + (self.when[(k, j)] - t) * q / 8.0 for q in range(1, 9)]
        return [after(undo(where(self.ways[j], s)), where(self.ways[k], s)) for s in times]

    def scene(self, t, places):
        """The globe t million years ago at given places: dict of metres, land, what it is (mpw_back: LAND, SEAM, NEW, OLD, SHELF),
        whether it lay between two lands, the mesh point of today each piece of land came from, whether it has land under other land,
        and how many km inland it lies."""
        from mpw_drift import depth
        S, sea, n, gap, real, lab, bond, ground = self.S, self.sea, len(self.shapes), self.gap, self.ground.z, self.lab, self.bond, self.ground
        back, near, soft = [undo(where(w, t)) for w in self.ways], 3.0 * S.km, 60.0
        now = max(0.0, 1.0 - t / self.total) ** 3 if self.total else 1.0        # how much of today's sea floor shows
        z, who, what, mid, home, double, deep, trails = [], [], [], [], [], [], [], {}
        for p in places:
            top, best, first, second, over = None, -1, (1e18, -1, None), 1e18, set()
            for k, g in enumerate(back):
                q = put(g, p)
                d = S.value(sea[k], q)
                if d < first[0]:
                    first, second = (d, k, q), first[0]
                elif d < second:
                    second = d
                if d < near:
                    h = self.high(k, q)
                    if h >= 0:
                        over.add(bond[k])
                        if top is None or h > top:
                            top, best, at = h, k, q
            double.append(len(over) > 1)
            deep.append(0.0 if top is None else -S.value(self.shapes[best].d, at))
            if top is not None:
                mine = [(w, c) for c, w in ground.corners(at) if lab[c] >= 0 and bond[lab[c]] == bond[best]]
                z.append(top)
                who.append(lab[max(mine)[1]] if mine else best)
                what.append(LAND)
                mid.append(True)
                home.append(max(mine)[1] if mine else -1)
                continue
            d, k, q = first
            who.append(k)
            home.append(-1)
            a = put(self.closed[k], q)                  # where this place lay before the break, and what lay beside it
            o, j = min((S.value(sea[i], put(self.open[i], a)), i) for i in range(n) if bond[i] != bond[k])
            inner, age = d + o <= 2.2 * gap, self.when[(k, j)]
            sunk = 1.0 if t <= 0 else min(1.0, max(0.0, age - t) / (RIFT * age))
            if inner and d <= 1.1 * gap and sunk < 1.0:
                v = (40.0 + 260.0 * self.rough(a) ** 2) * (1 - sunk) - 250.0 * sunk
                what.append(SEAM)
                mid.append(True)
            else:                                       # was: the sea floor of today there
                was = sum(w * (real[c] if lab[c] < 0 or bond[lab[c]] == bond[k] else -200.0) for c, w in ground.corners(q))
                fresh = 0.0
                if o < d and age > t:                   # the other side was here: if its land passed by, the floor has come up since
                    if (k, j) not in trails:
                        trails[(k, j)] = self.trail(k, j, t)
                    near_by = min([o] + [S.value(sea[j], put(g, q)) for g in trails[(k, j)]])
                    fresh = 1.0 - min(1.0, max(0.0, near_by - gap) / (2.0 * gap))
                mid.append(inner or fresh >= 0.5)
                if d <= SHELF_KM and (inner or fresh > 0 or was >= -1000.0):
                    v = -150.0 - 500.0 * max(0.0, d) / SHELF_KM
                    what.append(SHELF)
                else:
                    v = -1000.0 * depth(self.total - t + WAS) * min(1.0, 0.35 + 0.65 * max(0.0, d) / (SHELF_KM + soft))
                    if fresh:
                        e = second if second < 1e8 else d
                        v += (-1000.0 * depth(max(0.0, age - t) * max(0.0, e - d) / max(1e-9, e + d)) - v) * fresh
                    what.append(NEW if fresh >= 0.5 else OLD)
                if was >= 0 or not self.shallow:
                    v += (was - v) * now
            z.append(v)
        return dict(t=t, z=[round(v, 1) if v >= 0 else min(round(v, 1), -0.1) for v in z], who=who, what=what, mid=mid, home=home, double=double, deep=deep)

    def meridian(self):
        """The longitude of the middle of the old map, in radians: the one whose far side cuts the least land."""
        P, cut, lie = self.S.places, [0.0] * 72, [0.0, 0.0]
        for p, g in zip(self.shapes, self.closed):
            for c in p.cells:
                x, y, z = put(g, P[c])
                cut[int((math.atan2(y, x) / (2 * math.pi) % 1.0) * 72) % 72] += 1.0
                lie = [lie[0] + x, lie[1] + y]
        mid = math.atan2(lie[1], lie[0])
        away = lambda k: abs((2 * math.pi * k / 72 - mid + math.pi) % (2 * math.pi) - math.pi)       # noqa: E731
        side = lambda k: cut[(k + 36) % 72] + cut[(k + 35) % 72]        # noqa: E731
        k = min(range(72), key=lambda k: (side(k) > 1.5 * min(map(side, range(72))) + 2, away(k), k))
        return 2 * math.pi * (k if k <= 36 else k - 72) / 72


# ------------------------------------------------------------------ views of the globe
class Oval:
    """The whole globe in an oval that keeps areas true (Hammer 1892). mid: the longitude of its middle, in radians."""

    def __init__(self, mid=0.0):
        self.mid, self.wide, self.high = mid, 2.0 * math.sqrt(2.0), math.sqrt(2.0)

    def show(self, p):
        """A place as (x, y), y up, both from -1 to 1 times half the width and the height of the oval."""
        lon, lat = lonlat(p)
        return self.spot((lon - self.mid + math.pi) % (2.0 * math.pi) - math.pi, lat)

    def spot(self, lon, lat):
        """The same for a longitude counted from the middle: -180 degrees is the left rim, 180 the right one."""
        c = math.cos(lat)
        t = math.sqrt(2.0 / (1.0 + c * math.cos(0.5 * lon)))
        return 2.0 * t * c * math.sin(0.5 * lon), t * math.sin(lat)

    def place(self, x, y):
        """The place shown at (x, y); beside the oval that of the nearest rim, and False."""
        t = (x / self.wide) ** 2 + (y / self.high) ** 2
        if t > 0.9999:
            f = math.sqrt(0.9999 / t)
            x, y = x * f, y * f
        z = math.sqrt(1.0 - (0.25 * x) ** 2 - (0.5 * y) ** 2)
        lon, lat = 2.0 * math.atan2(z * x, 2.0 * (2.0 * z * z - 1.0)), math.asin(max(-1.0, min(1.0, z * y)))
        return vec(lon + self.mid, lat), t <= 0.9999


class Disc:
    """The globe from above a place, with areas true (Lambert's azimuthal view), as far as `reach` radians round it."""

    def __init__(self, mid, reach):
        self.mid = mid
        self.east, self.north = northing(mid)
        self.wide = self.high = 2.0 * math.sin(0.5 * reach)

    def show(self, p):
        t = math.sqrt(2.0 / max(1e-9, 1.0 + dot(p, self.mid)))
        return t * dot(p, self.east), t * dot(p, self.north)

    def place(self, x, y):
        t = math.hypot(x, y)
        ok = t <= self.wide
        if not ok:
            x, y, t = x * self.wide / t, y * self.wide / t, self.wide
        k, z = math.sqrt(1.0 - 0.25 * t * t), 1.0 - 0.5 * t * t
        return unit(tuple(z * m + k * (x * e + y * n) for m, e, n in zip(self.mid, self.east, self.north))), ok


def grid(view, nx):
    """The places at the middles of a grid over a view: (places, whether each lies in it, rows). Beside the view it is the nearest place
    on its rim, and None two cells further out."""
    ny, places, inside = int(round(nx * view.high / view.wide)), [], []
    for j in range(ny):
        for i in range(nx):
            x, y = (i + 0.5) / nx * 2.0 - 1.0, 1.0 - (j + 0.5) / ny * 2.0
            p, ok = view.place(x * view.wide, y * view.high)
            places.append(p if ok or math.hypot(x, y) < 1.0 + 5.0 / nx else None)
            inside.append(ok)
    return places, inside, ny


# ------------------------------------------------------------------ a whole run
@functools.lru_cache(maxsize=2)
def rings(degrees):
    return Rings(degrees)


def welded(plate, nx, ny):
    """Plates that the edge of the map cuts in two are one on the globe: {plate: the one it goes by}."""
    meet, edge, boss = {}, {}, {p: p for p in plate}
    for j in range(ny):
        a, b = plate[j * nx], plate[j * nx + nx - 1]
        edge[a], edge[b] = edge.get(a, 0) + 1, edge.get(b, 0) + 1
        if a != b:
            meet[(min(a, b), max(a, b))] = meet.get((min(a, b), max(a, b)), 0) + 1
    for (a, b), n in sorted(meet.items()):
        if 2 * n >= min(edge[a], edge[b]) and boss[a] != boss[b]:
            low, high = sorted((boss[a], boss[b]))
            boss = {p: low if q == high else q for p, q in boss.items()}
    return boss


def lands(s):
    """The lands of a map of the whole globe: dict(M: its mesh, frame, ground, S: the cells of the globe, z and lab: heights and piece of
    every cell of the globe, of: the cell of the globe each land point of the mesh goes with, mesh: its piece, count, split)."""
    import mpw_import
    M = mpw_import.make_mesh(s["mesh"]["seed"], *s["mesh"]["frame"], s["mesh"]["cells"])
    frame, S, plate = Frame(s["mesh"]["frame"], s["band"]), rings(s["globe"]), None
    ground = Ground(frame, M, s["z"])
    z = ground.sampled(S)
    if s["plate"]:
        boss = welded(s["plate"], M["nx"], M["ny"])
        plate = [boss[s["plate"][max(ground.corners(p), key=lambda e: (e[1], -e[0]))[0]]] for p in S.places]

    def split(cut):
        """The lands, when they come apart along lines in map units."""
        along = set()                               # the cells that the lines go through
        for line in cut:
            for (x, y), (u, v) in zip(line, line[1:]):
                n = max(1, int(math.hypot(u - x, v - y) / frame.w * 360.0 / s["globe"] * 4))
                along.update(S.at(frame.place(x + (u - x) * q / n, y + (v - y) * q / n)) for q in range(n + 1))
        return pieces(z, 0, 0, S.km, 1.0, plate, on=S, cut=along, ride=lambda n: FAR_KM if n * S.km ** 2 >= BIG_KM2 else RIDE_KM, scraps=bool(plate))
    lab, count = split(s.get("cut", ()))
    dist, near = S.spread([c for c, k in enumerate(lab) if k in (-3, *range(count))]) if count else (None, None)
    of = [near[S.at(frame.place(x, y))] if v >= 0 and count else -1 for x, y, v in zip(M["X"], M["Y"], s["z"])]
    return dict(M=M, frame=frame, ground=ground, S=S, z=z, lab=lab, of=of, mesh=[lab[c] if c >= 0 else -1 for c in of], count=count, split=split)


def pinned(s, w):
    """The pairs of places that lay side by side, as [(land, place, other land, its place)]. s["beside"]: [[[x, y], [x, y], name, name]]."""
    S, out = w["S"], []
    dist, near = S.spread([c for c, k in enumerate(w["lab"]) if k >= 0])
    for e in s.get("beside", ()):
        row = []
        for p in (w["frame"].place(*v) for v in e[:2]):
            row += [w["lab"][near[S.at(p)]] if dist[S.at(p)] <= RIDE_KM else -1, p]
        out.append(tuple(row))
    return out


def result(s, frames=0, proof=False):
    """All that follows from a start: (heights in metres before the break, what drift.json holds, the stages for the strip). proof: the last
    stage also holds today's heights as the run gives them back."""
    from mpw_drift import LIGHT, RISE, SEA_T, TOP_SPEED, WET
    w = lands(s)
    M, frame, S, lab, count = w["M"], w["frame"], w["S"], w["lab"], w["count"]
    nx, ny, sp, (wide, _) = M["nx"], M["ny"], M["sp"], s["mesh"]["frame"]
    grow = wide * s["km"] / sp / (2.0 * math.pi * R)            # this globe may be larger or smaller than the Earth
    gap, tol = GAP, max(TOL, 1.2 * S.km)
    shapes = [Land(k, lab, w["z"], S, STEEP, bool(s["plate"]), True) for k in range(count)]
    out = lambda cells: [v - 0.5 * S.km if v else -0.5 * S.km for v in S.spread(cells)[0]]       # km from some land, with every cape     # noqa: E731
    body, isles, least = [], [], LEAST * sum(k >= 0 for k in lab)
    for k in range(count):
        parts = sorted(S.parts([v == k for v in lab]), key=lambda p: -len(p))
        body.append([c for i, p in enumerate(parts) for c in p if not i or len(p) >= least])
        isles += [(k, p) for i, p in enumerate(parts) if i and len(p) < least]
    sea = [out(cells) for cells in body]
    joined, pins, good, rest = touching(lab, S), pinned(s, w), [], []
    hold = {p: v for p, v in joined.items() if list(p) in s["hold"]}

    def ways():                                     # if land goes through land in all of them, lands that hang together stay so
        for tie in (hold, joined)[:1 + (len(joined) > len(hold))]:
            on = Globe(shapes, None, S, gap, tol, pins, hold=tie)
            for at in on.arrangements():
                if at:
                    yield on, at
                elif not good:
                    break
            if good:
                return

    def same(on, a, b, *cracks):
        """Whether two arrangements are one guess: every pair with a good length of coast side by side in either of them lies alike."""
        pairs = {p for c in cracks for p, rows in c.items() if sum(r["run"] for r in rows) >= BESIDE * min(shapes[k].length for k in p)}
        return all(on.alike(i, j, after(undo(a[i]), a[j]), after(undo(b[i]), b[j])) for i, j in pairs)
    for on, at in ways():
        for _ in range(2):
            cracks = seams(shapes, at, gap, tol, joined)
            nodes = order(shapes, at, cracks)
            for e in nodes:
                if e["wide"] <= S.km:               # less than a cell is no sea: the two hang together, and did so then
                    g = after(at[e["parts"][0][0]], undo(at[e["parts"][1][0]]))
                    e["wide"], at = 0.0, {p: after(g, v) if p in e["parts"][1] else v for p, v in at.items()}
        most = nodes[-1]["wide"]                    # km that the sea which opened first is wide
        if most < 2 * S.km:                         # nothing moves
            if good or rest:
                continue
            raise ValueError("the lands of this map lie together already")
        if any(same(on, at, o[2], cracks, o[3]) for o in good):
            continue
        over = crossed(S, body, sea, travels(shapes, at, nodes, [e["wide"] for e in nodes]), most)
        (good if over <= CROSS else rest).append((over, len(rest), at, cracks, nodes, most))           # no land goes through another
        if len(good) == s["guess"]:
            break
    good += sorted(rest, key=lambda t: t[:2])
    if len(good) < s["guess"]:
        raise ValueError("this map gives only %d clearly different way%s to put its lands together" % (len(good), "" if len(good) == 1 else "s"))
    _, _, at, cracks, nodes, most = good[s["guess"] - 1]
    most *= grow
    age = s["myr"] or most / (s["speed"] or SPEED) / 10.0
    if not s["myr"]:                                # a round number, so that a run forward by the time in the title ends today
        age = max(0.1, round(age, 0 if age >= 10 else 1))
    speed = most / age / 10.0
    if s["myr"] and speed > TOP_SPEED:
        raise ValueError("the widest sea is %s km across; to open in %g million years it would need %.0f cm a year, and the fastest plates of the "
                         "Earth do about %g. --myr %d is the least" % (format(int(round(most)), ","), s["myr"], speed, TOP_SPEED, math.ceil(most / TOP_SPEED / 10.0)))
    ages = [round(e["wide"] * grow / speed / 10.0, 3) for e in nodes]
    path = travels(shapes, at, nodes, ages)
    then, gone = [where(way, ages[-1]) for way in path], set()
    for k, part in isles:                           # an island in the way of another land is not there yet
        moves = [(sea[j], after(undo(then[j]), then[k])) for j in range(count) if j != k]
        if sum(any(S.value(d, put(g, S.places[c])) < 0 for d, g in moves) for c in part) > YIELD * len(part):
            gone.update(part)
    lab = [-3 if c in gone else k for c, k in enumerate(lab)]
    mesh = [lab[c] if c >= 0 else -1 for c in w["of"]]
    for p in shapes:
        p.cells = [c for c in p.cells if c not in gone]
    ball = Ball(w["ground"], mesh, shapes, [out(p.cells) for p in shapes], path, nodes, ages, gap, s["seed"], bool(s.get("shallow")))
    mid = ball.meridian()
    turn = spin((0.0, 0.0, 1.0), mid)               # from a place on the old map to the globe: its middle is not that of today
    first = ball.scene(ages[-1], [put(turn, frame.place(x, y)) for x, y in zip(M["X"], M["Y"])])
    stages = []
    for q in range(frames):
        t = ages[-1] * (1.0 - q / (frames - 1.0))
        places, inside, _ = grid(Oval(mid * t / ages[-1]), OVAL)
        some = [c for c, p in enumerate(places) if p]
        f = ball.scene(t, [places[c] for c in some])
        full = dict(z=[-3000.0] * len(places), who=[-1] * len(places), what=[-1] * len(places), mid=[False] * len(places), deep=[0.0] * len(places))
        for key, row in full.items():
            for c, v in zip(some, f[key]):
                row[c] = v
        stages.append(dict(full, t=t, inside=inside, land=sum(f["z"][k] >= 0 for k, c in enumerate(some) if inside[c]),
                           double=sum(f["double"][k] for k, c in enumerate(some) if inside[c])))
    if proof:
        stages[-1]["today"] = ball.scene(0.0, [frame.place(x, y) for x, y in zip(M["X"], M["Y"])])["z"]
    back = undo(turn)
    spot = lambda p: [round(v, 1) for v in frame.spot(put(back, p))]        # noqa: E731
    told = []
    for i, p in enumerate(shapes):
        g, q = ball.closed[i], min((S.places[c] for c in p.cells), key=lambda q: (max(-600.0, S.value(p.d, q)), far(q, p.mid), q))      # well inland
        a = put(g, p.mid)
        e, n = northing(p.mid)
        v = put(undo(g), northing(a)[1])            # where the north of then lies today
        told.append(dict(name=s["called"][i], share=round(len(p.cells) / float(sum(len(o.cells) for o in shapes)), 3), turned=round(math.degrees(math.atan2(dot(v, e), dot(v, n))), 1),
                         moved_km=round(far(a, p.mid) * grow), lat=[round(math.degrees(lonlat(o)[1]), 1) for o in (a, p.mid)], spot=[round(v, 1) for v in frame.spot(q)]))
    seas, coasts = [], []
    for e, age in zip(nodes, ages):
        rows, one = between(cracks, *e["parts"]), dict(parts=e["parts"], age=age, km=round(e["wide"] * grow))
        if rows:
            by, n = sorted(rows, key=lambda r: r["now"]), sum(r["run"] for r in rows)
            one.update(km=round(sum(r["run"] * r["now"] for r in rows) / n * grow), low=round(by[len(by) // 10]["now"] * grow), high=round(by[-1 - len(by) // 10]["now"] * grow))
            ends = [unit(tuple(sum(r["i"][a] + r["j"][a] for r in part) for a in range(3))) for part in (by[:len(by) // 5 + 1], by[-1 - len(by) // 5:])]
            one["widest"] = compass(*heading(ends[0], toward(*ends)))
        seas.append(one)
    for (i, j), rows in sorted(cracks.items()):
        n, free, spots = sum(r["run"] for r in rows), [r for r in rows if r["u"]], []
        side = [compass(*(sum(r["run"] * heading(r[a], r[b])[q] for r in free) for q in (0, 1))) for a, b in ("iu", "jv")] if free else ["", ""]
        for r in rows:                              # the middle of the crack, and a few other places on it
            p = put(ball.closed[j], r["j"])
            spots.append(step(p, put(ball.closed[j], r["v"]), 0.5 * max(0.0, r["then"])) if r["v"] else p)
        m = unit(tuple(sum(p[a] for p in spots) for a in range(3)))
        marks = [min(spots, key=lambda p: (far(p, m), p))]
        while len(marks) < min(5, len(spots)):
            marks.append(max(spots, key=lambda p: (min(far(p, q) for q in marks), p)))
        coasts.append(dict(pieces=[i, j], km=round(n * grow), off_km=round(sum(r["run"] * abs(r["then"] - gap) for r in rows) / n * grow), sides=side,
                           age=ball.when[(i, j)], marks=[spot(p) for p in marks]))
    lost, all_ = 0.0, 0.0                           # land that lay beyond the latitudes of the map
    for x, y, i in zip(M["X"], M["Y"], mesh):
        if i >= 0:
            p = frame.place(x, y)
            much, lat = math.sqrt(max(0.0, 1.0 - p[2] ** 2)), math.degrees(lonlat(put(ball.closed[i], p))[1])
            all_, lost = all_ + much, lost + much * (not min(frame.top, frame.low) - 1e-6 <= lat <= max(frame.top, frame.low) + 1e-6)
    thick = [SEA_T + RISE * h / 1000.0 if h >= 0 else SEA_T + WET * h / 1000.0 if t in (SEAM, SHELF) else 0.0 for h, t in zip(first["z"], first["what"])]
    drift = []
    for i, p in enumerate(shapes):                  # as a flat map shows it, for a run forward
        (x, y), (u, v) = frame.spot(put(back, put(ball.closed[i], p.mid))), frame.spot(p.mid)
        drift.append([round(((u - x + 0.5 * wide) % wide - 0.5 * wide) * s["km"] / sp / ages[-1], 4), round((v - y) * s["km"] / sp / ages[-1], 4)])
    end = dict(plate=first["who"], thick=[round(v, 3) for v in thick], age=[0.0 if v >= LIGHT else WAS for v in thick], home=first["home"], velocity=drift)
    dj = dict(version=VERSION, start=s, myr=ages[-1], speed=round(speed, 3), gap_km=round(gap * grow), middle=round(math.degrees(mid), 6), pieces=told, seas=seas, coasts=coasts,
              events=[], young=len(P.pieces([v == -3 for v in mesh], nx, ny)), beyond=round(100.0 * lost / max(1e-9, all_), 1),
              ways=[[[*e, age] for e, age in way] for way in path], ledger=[[round(f["t"], 3), f["land"], f["double"]] for f in stages], lab=mesh, end=end)
    if pins:
        dj["beside"] = []
        for e, (i, p, j, q) in zip(s["beside"], pins):
            km = far(put(ball.closed[i], p), put(ball.closed[j], q))
            dj["beside"].append(dict(at=e[:2], names=e[2:], pieces=[i, j], then_km=round(km * grow), now_km=round(far(p, q) * grow), met=km <= 2 * PIN_KM))
    return drained(M, first, s["lakes"]), dj, stages


# ------------------------------------------------------------------ pictures
OVAL = 150              # cells across a stage of the strip
BOARD = 540.0, 640.0    # width of the two views on the page
LINE = 30               # degrees between the lines of latitude and longitude
PLAIN, COVER = (222, 219, 211), 0.55    # the ground under the colours of the lands, and how much those cover it


def cap(places):
    """(middle, radius in radians) of about the smallest circle on the globe that holds all the places. Its middle lies opposite the place
    that is farthest from all of them, also when they reach round most of the globe."""
    S = rings(2.0)
    dist, _ = S.spread(sorted({S.at(p) for p in places}))
    m = unit(tuple(-v for v in S.places[max(range(S.n), key=lambda c: (dist[c], -c))]))
    some = places[::max(1, len(places) // 1500)]
    size, worst = math.radians(4.0), min(dot(m, p) for p in some)       # those distances are a little rough: on in ever smaller steps
    while size > math.radians(0.1):
        east, north = northing(m)
        tries = [unit(tuple(a + size * (math.cos(t) * e + math.sin(t) * n) for a, e, n in zip(m, east, north))) for t in (k * math.pi / 4 for k in range(8))]
        gain, k = max((min(dot(q, p) for p in some), -k) for k, q in enumerate(tries))
        if gain > worst + 1e-9:
            worst, m = gain, tries[-k]
        else:
            size *= 0.5
    return m, math.acos(max(-1.0, min(1.0, min(dot(m, p) for p in places))))


def relief(frame, M, z, lab, back, view, nx, late=False):
    """The heights of a view in metres on a grid nx across, of the lands alone. back: for each land the motion to its place of today.
    late: with the islands that the old map leaves out."""
    ground, out = Ground(frame, M, z), []
    places, _, ny = grid(view, nx)
    moves = [(g, [k for k, h in enumerate(back) if h == g] + [-3] * late) for g in sorted(set(back))]
    for p in places:
        top = 30.0
        for g, own in moves if p else ():
            some = [(w, max(30.0, z[c])) for c, w in ground.corners(put(g, p)) if lab[c] in own]
            if some:
                top = max(top, sum(w * h for w, h in some) / max(1e-9, sum(w for w, _ in some)))
        out.append(top)
    return nx, ny, out


def calm(ring, frame):
    """The coast [(point of the map, runs along the edge of the map)] without the teeth it gets near a pole, where the cells of a map are
    narrow: smoothed the more, the nearer it lies to one, to and fro so that no land shrinks (Taubin 1995)."""
    n, pts = len(ring), [p for p, _ in ring]
    much = [0.0 if any(abs(v - e) < 1e-6 for v, e in ((x, 0.0), (x, frame.w), (y, 0.0), (y, frame.h))) else
            1.0 - math.sqrt(max(0.0, 1.0 - frame.place(x, y)[2] ** 2)) for x, y in pts]
    for step_ in (0.5, -0.53) * 12 if n > 6 and max(much) > 0.1 else ():
        pts = [(x + step_ * m * (0.5 * (a[0] + b[0]) - x), y + step_ * m * (0.5 * (a[1] + b[1]) - y))
               for (x, y), m, a, b in zip(pts, much, pts[-1:] + pts[:-1], pts[1:] + pts[:1])]
    return [(p, on) for p, (_, on) in zip(pts, ring)]


def views(dj, title):
    """The page plates.svg: the lands of today as they lay, seen from above their middle, beside the globe of today."""
    import base64
    import html
    import mpw_import
    import mpw_render
    import mpw_strip
    s, before, count, gap = dj["start"], dj["from"]["before"], len(dj["pieces"]), 14.0
    M, frame = mpw_import.make_mesh(s["mesh"]["seed"], *s["mesh"]["frame"], s["mesh"]["cells"]), Frame(s["mesh"]["frame"], s["band"])
    closed = [where([(e[:3], e[3]) for e in way], dj["myr"]) for way in dj["ways"]]
    turn, still = spin((0.0, 0.0, 1.0), math.radians(dj["middle"])), [STILL] * count
    rim = lambda p: (abs(p[0]) < 1e-6, abs(p[0] - frame.w) < 1e-6, abs(p[1]) < 1e-6, abs(p[1] - frame.h) < 1e-6)       # noqa: E731
    late = min(dj["lab"]) == -3                     # islands that the old map leaves out: on the globe of today alone, and without colour
    shapes = []                                     # for each land its rings: [(point of the map, whether the way to the next one runs along the edge of the map)]
    for k in [*range(count)] + [-3] * late:
        shapes.append([calm([(p, any(a and b for a, b in zip(rim(p), rim(q)))) for p, q in zip(r, r[1:] + r[:1])], frame) for r in outline(M, s["z"], dj["lab"], k)])
    mid, reach = cap([put(closed[k], frame.place(x, y)) for x, y, k in zip(M["X"], M["Y"], dj["lab"]) if k >= 0]
                     + [put(g, frame.place(*p)) for g, q in zip(closed, shapes) for r in q for p, _ in r])       # zip leaves the late islands out
    grow, H = dj["gap_km"] / GAP, 48 + BOARD[0] + gap + 48
    o, taken = [], []
    for side, (view, moves, wide, x0) in enumerate(((Disc(mid, min(math.pi, reach + math.radians(5.0))), closed, BOARD[0], gap),
                                                    (Oval(), still, BOARD[1], 2 * gap + BOARD[0]))):
        high = wide * view.high / view.wide
        u = 0.5 * wide / view.wide                  # points for a radian
        page = lambda v: (0.5 * wide + u * v[0], 0.5 * high - u * v[1])      # noqa: B023, E731
        flat = lambda p: page(view.show(p))         # noqa: B023, E731
        mark = lambda pts, end="": "M" + "L".join("%.1f %.1f" % p for p in pts) + end      # noqa: E731
        full, coast = [], []
        for g, q in zip(moves + [STILL] * side, shapes):
            seen = [[(page(view.spot(2.0 * math.pi * (x / frame.w - 0.5), lonlat(frame.place(x, y))[1])) if side else flat(put(g, frame.place(x, y))), on)
                     for (x, y), on in r] for r in q]           # the map of today has its own left and right rim
            full.append("".join(mark([p for p, _ in r], "Z") for r in seen))
            d = ""
            for r in seen:                          # the coast alone: what runs along the edge of the map is none
                at = next((i for i, (_, on) in enumerate(r) if on), None)
                if at is None:
                    d += mark([p for p, _ in r], "Z")
                    continue
                line = []
                for p, on in r[at + 1:] + r[:at + 1]:
                    line.append(p)
                    if on:
                        d += mark(line) if len(line) > 1 else ""
                        line = []
            coast.append(d)
        some = range(len(full))
        nx, ny, z = relief(frame, M, s["z"], dj["lab"], [undo(g) for g in moves], view, 220 if side == 0 else 260, bool(late and side))
        png = base64.b64encode(mpw_strip.picture(nx, ny, [v / 1000.0 for v in z], 400, PLAIN)).decode("ascii")
        o.append('<svg class="%s" x="%.1f" y="48" width="%.1f" height="%.1f" viewBox="0 0 %.2f %.2f"><defs><clipPath id="rim%d"><ellipse cx="%.2f" cy="%.2f" rx="%.2f" ry="%.2f"/></clipPath>' % (
            "now" if side else "then", x0, wide, high, wide, high, side, wide / 2, high / 2, wide / 2, high / 2))
        o += ['<path id="land%d-%d" class="piece" fill-rule="evenodd" clip-rule="evenodd" d="%s"/><path id="coast%d-%d" fill="none" d="%s"/>' % (side, k, a, side, k, b) for k, (a, b) in enumerate(zip(full, coast))]
        o.append('<clipPath id="all%d">%s</clipPath></defs>' % (side, "".join('<use href="#land%d-%d"/>' % (side, k) for k in some)))
        o.append('<g clip-path="url(#rim%d)"><rect width="100%%" height="100%%" fill="#a9cbdf"/>' % side)
        lines = [[vec(math.radians(a), math.radians(b)) for b in range(-90 + LINE // 2, 91 - LINE // 2, 3)] for a in range(-180, 180, LINE)]
        lines += [[vec(math.radians(a), math.radians(b)) for a in range(-180, 181, 3)] for b in range(-90 + LINE, 90, LINE)]
        far_out = math.cos(min(math.pi, reach + math.radians(12.0))) if side == 0 else -2.0
        for q in lines:
            level, part = q[0][2] == q[1][2] == 0.0, []
            for a, b in zip(q, q[1:] + [None]):     # a line that leaves the view, or runs over the edge of the oval, starts again
                if side == 0 and dot(a, mid) <= far_out:
                    b = None
                else:
                    part.append(a)
                    if b and side and abs(flat(a)[0] - flat(b)[0]) > 0.5 * wide:
                        b = None
                if b is None:
                    if len(part) > 1:
                        o.append('<path d="%s" fill="none" stroke="#fff" stroke-width="%s" stroke-opacity="0.55"/>' % (mark([flat(p) for p in part]), "1.4" if level else "0.7"))
                    part = []
        o += ['<use href="#coast%d-%d" stroke="#cfe5ee" stroke-width="%.1f" stroke-linejoin="round"/>' % (side, k, dj["gap_km"] / grow / R * u) for k in some]
        o.append('<g clip-path="url(#all%d)"><image width="%.2f" height="%.2f" preserveAspectRatio="none" href="data:image/png;base64,%s"/></g>' % (side, wide, high, png))
        o += ['<use href="#land%d-%d" fill="%s" fill-opacity="%s"/>' % (side, k, TINT[k % len(TINT)], COVER) for k in range(count)]
        for i in range(count if side == 0 else 0):  # land over land
            o.append('<clipPath id="on%d"><use href="#land0-%d"/></clipPath>' % (i, i))
            o += ['<g clip-path="url(#on%d)"><use class="double" href="#land0-%d" fill="#e01b24" fill-opacity="0.75"/></g>' % (i, j) for j in range(i)]
        o += ['<use href="#coast%d-%d" stroke="#33424a" stroke-width="1"/>' % (side, k) for k in some]
        o.append("</g>")
        dots = [flat(put(moves[k], frame.place(*v))) for e in dj.get("beside", ()) for v, k in zip(e["at"], e["pieces"])]       # places that were said to lie side by side
        taken = [(x - 4.0, y - 4.0, x + 4.0, y + 4.0) for x, y in dots]

        def label(tries, text, size, look):
            """A label at the first of some places where it hides no other and stays in the view."""
            for x, y in tries:
                b = mpw_render.text_box(x, y, size, text, "middle", pad=1.0)
                if all(math.hypot(2 * p / wide - 1, 2 * q / high - 1) < 0.99 for p in (b[0], b[2]) for q in (b[1], b[3])) and not any(mpw_render.overlap(b, t) for t in taken):      # noqa: B023
                    taken.append(b)                 # noqa: B023
                    return ['<text %s x="%.1f" y="%.1f" font-size="%.1f" text-anchor="middle" stroke="#fff" stroke-width="%.1f" paint-order="stroke">%s</text>' % (look, x, y, size, 0.2 * size, html.escape(text))]
            return []
        for k, p in enumerate(dj["pieces"]):        # the largest first; a small land without room keeps its letter
            size = 16.0 if p["share"] >= 0.12 else 13.0
            x, y = flat(put(moves[k], frame.place(*p["spot"])))
            place = [(x + dx * size, y + (dy + 0.35) * size) for dx, dy in ((0, 0), (0, 1), (0, -1), (2, 0), (-2, 0), (0, 2), (0, -2), (3, 1), (-3, 1), (3, -1), (-3, -1))]
            o += label(place, p["name"], size, 'class="land" font-weight="bold"') or label(place[:1], P.letter(k), size, 'class="land" font-weight="bold"')
        for e in sorted(dj["coasts"], key=lambda e: -e["km"]) if side == 0 else ():
            if e["age"]:
                spots = [flat(put(turn, frame.place(*v))) for v in e["marks"]]
                o += label([(x, y + 4.5) for x, y in spots], years(e["age"]), 13.5, 'class="when" font-weight="bold" font-style="italic" fill="%s"' % TEAR)
        o += ['<circle class="pin" cx="%.1f" cy="%.1f" r="3.2" fill="#fff" stroke="#222" stroke-width="1.4"/>' % p for p in dots]
        o.append('<ellipse cx="%.2f" cy="%.2f" rx="%.2f" ry="%.2f" fill="none" stroke="#555"/></svg>' % (wide / 2, high / 2, wide / 2 - 0.5, high / 2 - 0.5))
    W, x, y = 3 * gap + sum(BOARD), 2 * gap + BOARD[0], 48 + 0.5 * BOARD[1] + 34
    num = lambda v: format(int(round(v / 50.0) * 50), ",")      # noqa: E731
    row = min(22.0, 178.0 / (count + late))         # up to twelve lands under the globe of today
    o.append('<text x="%.1f" y="%.1f" font-size="14" font-weight="bold">What each land has done since</text>' % (x, y))
    rows = ["%s: %s km%s" % (p["name"], num(p["moved_km"]), "" if abs(p["turned"]) < 1 else ", turned %d degrees %s" % (
        round(abs(p["turned"])), "clockwise" if p["turned"] > 0 else "anticlockwise")) for p in dj["pieces"]] + ["islands that the old map leaves out"] * late
    for k, way in enumerate(rows):
        b, much = y + 6 + (k + 0.8) * row, COVER * (k < count)
        o.append('<rect x="%.1f" y="%.1f" width="12" height="12" fill="rgb%s" stroke="#33424a"/><text x="%.1f" y="%.1f" font-size="13">%s</text>' % (
            x, b - 10.5, tuple(int(round(v + (int(TINT[k % len(TINT)][i:i + 2], 16) - v) * much)) for v, i in zip(PLAIN, (1, 3, 5))), x + 20, b, html.escape(way)))
    foot = ["red numbers: when the sea between opened, million years ago" if not before else "red numbers: million years from the break to the globe on the right"]
    foot += ["bright red: land over land"] * any(d for _, _, d in dj["ledger"][:1]) + ["dots: places said to lie side by side"] * bool(s.get("beside"))
    head = '<g font-family="sans-serif" fill="#222"><text x="%.1f" y="31" font-size="19">%s</text><text x="%.1f" y="31" font-size="19">%s</text>' % (
        gap, html.escape(mpw_strip.dated(title, before - dj["myr"])), x, mpw_strip.when(before))
    return "\n".join(['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d" width="%d" height="%d" role="img" aria-label="the lands of today put together">' % (W, H, W, H),
                      '<rect width="100%" height="100%" fill="#fff"/>', head] + o + ['<text x="%.1f" y="%.1f" font-size="13" fill="#555">%s</text><text x="%.1f" y="%.1f" font-size="13" fill="#555">%s</text></g></svg>' % (
                          gap, H - 39, "one guess among many: coasts that face each other across a sea, laid side by side on the globe", gap, H - 19, "; ".join(foot))]) + "\n"


def write(out, dj, stages, title):
    """history.svg and plates.svg of a run back on the globe."""
    for name, page in (("history.svg", strip(dj, stages, "How %s came about" % title, OVAL)), ("plates.svg", views(dj, title))):
        with open(os.path.join(out, name), "w", encoding="utf-8", newline="\n") as f:
            f.write(page)


# ------------------------------------------------------------------ check
def bars(d, determinism=True):
    """Bars of a map of the whole globe before its lands parted: (name, ok, detail)."""
    import shutil
    import tempfile
    import mpw_strip
    from mpw_drift import FILES
    dj, m = G.load(d, "drift.json"), G.load(d, "mesh.json")
    s, nx, ny, lab, home, dry = dj["start"], m["nx"], m["ny"], dj["lab"], dj["end"]["home"], [not v for v in m["ocean"]]
    frame, turn, net = Frame(s["mesh"]["frame"], s["band"]), spin((0.0, 0.0, 1.0), math.radians(dj["middle"])), G.Grid(m["x"], m["y"], m["sp"])
    now = [frame.place(x, y) for x, y in zip(m["x"], m["y"])]
    then, cell = [put(turn, p) for p in now], m["sp"] / frame.w * 2.0 * math.pi * R
    seen, held, off, n, size = 0, 0, 0.0, 0, [0.0, 0.0]
    for k, way in enumerate(dj["ways"]):            # the finished map must hold every land of today, moved but neither bent nor stretched
        g = where([(e[:3], e[3]) for e in way], dj["myr"])
        for c, v in enumerate(lab):
            if v == k and all(s["z"][o] >= 0 for o, _ in P.around(c, nx, ny)):
                x, y = frame.spot(put(undo(turn), put(g, now[c])))
                if 0 <= y <= frame.h:
                    seen += 1
                    held += dry[net.near(x, y, 1)[0][1]]
        pairs = [(now[h], then[c]) for c, h in enumerate(home) if h >= 0 and lab[h] == k and dry[c]]
        if len(pairs) >= 10:
            much = [math.sqrt(max(0.0, 1.0 - b[2] ** 2)) + 1e-6 for _, b in pairs]        # a point near a pole stands for less ground
            t = sum(much)
            off += sum(w * far(put(g, a), b) for w, (a, b) in zip(much, pairs)) / t * len(pairs) / cell
            n += len(pairs)
            for i in (0, 1):
                mean = [sum(w * p[i][q] for w, p in zip(much, pairs)) / t for q in range(3)]
                size[i] += sum(w * math.dist(p[i], mean) ** 2 for w, p in zip(much, pairs))
    off, size = off / max(1, n), 100.0 * (math.sqrt(size[1] / size[0]) - 1.0) if size[0] else 0.0
    out = [("back: every land of today lies in the old one with its shape and size", off <= 0.48 and abs(size) <= max(1.5, 1200.0 / max(1, n)) and held >= 0.99 * seen,
            "on the globe a cell lies %.2f cells on average from where one motion of its land puts it, all lands together keep their size within %.1f%%, %.1f%% of the "
            "ground behind today's coasts is land" % (off, abs(size), 100.0 * held / max(1, seen)))]
    worst = max((100.0 * b / max(1, a), t) for t, a, b in dj["ledger"]) if dj["ledger"] else (0.0, 0.0)
    out.append(("back: hardly any land lies over other land at any stage", worst[0] <= 5.0, "%.1f%% at most, %s" % (worst[0], mpw_strip.when(dj["from"]["before"] - worst[1]))))
    land = [set(p) for p in P.pieces(dry, nx, ny)]
    for j in range(ny):                             # the edge of the map cuts no land: what meets there is one
        a, b = ([p for p in land if c in p] for c in (j * nx, j * nx + nx - 1))
        if a and b and a[0] is not b[0]:
            land = [p for p in land if p is not a[0] and p is not b[0]] + [a[0] | b[0]]
    if s["plate"]:                                  # a sea within a plate never opened: the lands of one plate count as one
        for k in range(len(dj["pieces"])):
            on = [p for p in land if sum(dj["end"]["plate"][c] == k for c in p) >= 3]
            land = [p for p in land if p not in on] + [set().union(*on)]
    ground = [sum(math.sqrt(max(0.0, 1.0 - now[c][2] ** 2)) for c in p) for p in land]
    share = 100.0 * max(ground + [0.0]) / max(1e-9, sum(ground))
    out.append(("back: the lands lie together as one", share >= 90.0, "%.0f%% of all land in one piece%s" % (share, ", seas within a plate aside" if s["plate"] else "")))
    name = "back: the run made again ends with the map of today and gives the same files"
    if not determinism:
        return out + [(name, True, "skipped (--no-regen)")]
    tmp, data = tempfile.mkdtemp(prefix="mpw-back-"), G.load(d, "import.json")
    try:
        z, again, stages = result(s, mpw_strip.FRAMES, True)
        again["from"] = dj["from"]
        G.dump(os.path.join(tmp, "drift.json"), again)
        write(tmp, again, stages, dj["from"]["title"])
        diff = ([] if z == data["z"] else ["heights"]) + ([] if again_today(s, stages[-1]["today"]) else ["the last stage"])
        for fn in FILES:
            with open(os.path.join(d, fn), "rb") as a, open(os.path.join(tmp, fn), "rb") as b:
                if a.read() != b.read():
                    diff.append(fn)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return out + [(name, not diff, "heights, last stage, %s" % ", ".join(FILES) if not diff else "differ: " + ", ".join(diff))]
