"""mapwright plate drift: the plates of a world run forward in time (wishlist W13). Standard library only.

The crust lies on the cells of the world, and a plate moves as a rigid block by whole cells, so land keeps its shape.
  height     from the crust: it floats, so 6 km more of it stand 1 km higher (Airy); sea floor sinks as it ages
  part       land is stretched and sinks before it breaks; then new sea floor of age 0 fills the gap, shared out so that
             both sides grow alike
  go under   sea floor goes under land, and older sea floor under younger; volcanoes add crust behind the trench
  collide    of the crust that overlaps half goes down for good and half is stacked beside the front; above 70 km the belt
             grows wider, not higher. Two continents slow each other down and join once half of the smaller one is used up
  wear       high ground sinks back towards a low plain
Rules of thumb with published numbers, not a simulation of the Earth. Plates shift and do not turn. The map is flat and has
an edge: what drifts over it is gone, and what comes in is sea, or the land at the edge running out.
"""
import math
import os

import mpw_gen as G
import mpw_human
import mpw_plates as P

VERSION = "drift-1"
SEA_T = 35.0            # km of crust that stands at sea level
RISE = 6.0              # km of crust for 1 km of height: densities 2750 and 3300 kg/m3
WET = 4.2               # the same under water
FULL = 70.0             # km: Tibet's crust is 60 to 80; a thicker belt grows wider
SINK = 0.5              # share of the continent pushed under another that is gone for good (Ingalls and others 2016)
LIGHT = 20.0            # km: crust from here on does not go under
SHELF_KM, SHELF_M = 250.0, -1000.0      # sea this near to land and no deeper is flooded land, not sea floor
OLD = 140.0             # million years: the oldest sea floor at the start
ARC = 1.0               # km3 of new crust for each km2 of sea floor that goes under; measured arcs give 0.5 to 1.5
ARC_KM, ARC_WIDE = 200.0, 70.0          # how far behind the trench, and how wide
ARC_FULL = 38.0         # km: crust of an island arc; from there on it grows wider
BELT_KM = 200.0         # half width of a young belt
STRETCH_KM = 130.0      # land this near to a crack is thinned by it ...
BREAK = 24.0            # km: ... until its crust is thinner than this and sea floor forms
GIVE = 0.5              # share of the smaller continent used up before the two are one
WEAR = 80.0             # million years for high ground to lose 63 percent of its height above ...
PLAIN = 0.3             # ... km, the height of a worn plain
KM_MY = 10.0            # 1 cm a year is 10 km in a million years
TOP_SPEED = 15.0        # cm a year
TOWNS = 80              # most towns on a new world or on one from a generated map
LEAST = 0.06            # share of the map a plate fitted to a drawn map needs; smaller ones would tear holes in the land
FLAT = -1000.0          # metres: a map whose sea is no deeper than this in the middle of all its depths does not know its sea floor


def depth(age):
    """Km below the sea of sea floor so many million years old (Parsons and Sclater 1977)."""
    return 2.5 + 0.35 * math.sqrt(age) if age < 40.0 else 6.4 - 3.2 * math.exp(-age / 62.8)


def height(thick, age):
    """Km above the sea of a cell with so much crust on sea floor of that age."""
    if thick >= SEA_T:
        return (thick - SEA_T) / RISE
    if thick >= LIGHT:
        return (thick - SEA_T) / WET
    base, top = -depth(age), (LIGHT - SEA_T) / WET          # crust building up on sea floor
    return base + (top - base) * thick / LIGHT


def metres(h):
    """Height units as metres to a decimal, with the sea kept below 0."""
    v = round(G.elev_m(h), 1)
    return v if h >= 0 else min(v, -0.1)


def disc(r):
    """[(dx, dy, distance)] of the cells within r cells, nearest first."""
    k = int(r)
    return sorted(((dx, dy, math.hypot(dx, dy)) for dx in range(-k, k + 1) for dy in range(-k, k + 1) if math.hypot(dx, dy) <= r),
                  key=lambda t: (t[2], t[1], t[0]))


def off_balance(ledger):
    """Largest share of the crust that the flows do not explain, over all steps of a run."""
    first = ledger[0][1]
    return max(abs(s - (first + a + c - w - l - k)) for _, s, a, c, w, l, k in ledger) / max(1.0, first)


class Run:
    """The state of the crust and the plates, and the step that moves them on. Distances in cells, times in million years."""

    def __init__(self, nx, ny, km, plate, thick, age, vel, seed):
        """km: width of a cell. vel: km per million years for each plate."""
        self.nx, self.ny, self.km, self.seed = nx, ny, km, seed
        n = nx * ny
        self.who, self.thick, self.age = list(plate), [float(v) for v in thick], [float(v) for v in age]
        self.home, self.root = list(range(n)), list(plate)          # the cell and the plate it started on; -1: made since
        self.fold, self.arc, self.when = [0.0] * n, [0.0] * n, [-1.0] * n
        self.pair, self.hold = [-1] * n, [0.0] * n                  # the event behind most of what stands in a cell, and by how much
        self.vel = [[u / km, v / km] for u, v in vel]
        self.at, self.off = [[0.0, 0.0] for _ in vel], [(0, 0) for _ in vel]
        self.t = 0.0
        self.flow = dict(arcs=0.0, came=0.0, worn=0.0, left=0.0, sunk=0.0)
        self.first = sum(self.thick)
        self.ledger = []
        self.top, self.meet, self.events, self.boss = {}, {}, [], list(range(len(vel)))
        self.discs = {}
        self.book()

    # -------------------------------------------------------------- small helpers
    def book(self):
        f = self.flow
        self.ledger.append([round(self.t, 4)] + [round(v, 3) for v in (sum(self.thick), f["arcs"], f["came"], f["worn"], f["left"], f["sunk"])])

    def off_balance(self):
        return off_balance(self.ledger)

    def near(self, c, r):
        """Cells within r of c, with their distance."""
        if r not in self.discs:
            self.discs[r] = disc(r)
        i, j, nx, ny = c % self.nx, c // self.nx, self.nx, self.ny
        for dx, dy, d in self.discs[r]:
            if 0 <= i + dx < nx and 0 <= j + dy < ny:
                yield c + dx + dy * nx, d

    def event(self, kind, p, q):
        """The number of the event of that kind between two plates; a new one when there is none yet. For "under" the first plate
        is the one on top."""
        key = (kind, p, q) if kind == "under" else (kind, min(p, q), max(p, q))
        if key not in self.meet:
            self.meet[key] = len(self.events)
            self.events.append(dict(kind=kind, plates=[key[1], key[2]], start=round(self.t, 2), end=round(self.t, 2), cells=0,
                                    at=self.apart(key[1], key[2])))
        e = self.meet[key]
        self.events[e]["end"] = round(self.t, 2)
        self.events[e]["cells"] += 1
        return e

    def credit(self, c, e, add):
        """Event e adds crust to cell c. The cell keeps the event behind most of what stands there now (a running majority, which
        wears down with the ground)."""
        if self.pair[c] == e:
            self.hold[c] += add
        elif self.hold[c] >= add:
            self.hold[c] -= add
        else:
            self.pair[c], self.hold[c] = e, add - self.hold[c]
        if add > 0.02:
            self.when[c] = self.t

    def apart(self, p, q):
        """How far plate q has moved against plate p since the start, in cells."""
        return [round(self.at[q][i] - self.at[p][i], 3) for i in (0, 1)]

    def upper(self, a, b):
        """Of two cells that now lie on one place, (the one that stays on top, the one that goes under)."""
        T, who = self.thick, self.who
        la, lb = T[a] >= LIGHT, T[b] >= LIGHT
        if la != lb:
            return (a, b) if la else (b, a)
        p, q = who[a], who[b]
        key = (min(p, q), max(p, q), la)
        if key not in self.top:
            size = [[0.0, 0], [0.0, 0]]
            for c, w in enumerate(who):
                if w in key[:2] and (T[c] >= LIGHT) == la:
                    k = size[key.index(w)]
                    k[0] += T[c] if la else self.age[c]
                    k[1] += 1
            if la:                              # the larger continent stays on top
                self.top[key] = key[0] if size[0][0] >= size[1][0] else key[1]
            else:                               # the younger sea floor is lighter and stays on top
                self.top[key] = key[0] if size[0][0] / max(1, size[0][1]) <= size[1][0] / max(1, size[1][1]) else key[1]
        return (a, b) if p == self.top[key] else (b, a)

    # -------------------------------------------------------------- one step
    def step(self, dt):
        self.t += dt
        shift = []
        for p in range(len(self.vel)):
            a, (u, v) = self.at[p], self.vel[self.boss[p]]
            a[0] += u * dt
            a[1] += v * dt
            new = (int(math.floor(a[0] + 0.5)), int(math.floor(a[1] + 0.5)))
            shift.append((new[0] - self.off[p][0], new[1] - self.off[p][1]))
            self.off[p] = new
        self.age = [a + dt for a in self.age]
        if any(s != (0, 0) for s in shift):
            self.move(shift)
        self.wear(dt)
        self.book()

    def move(self, shift):
        nx, ny, who, T = self.nx, self.ny, self.who, self.thick
        n = nx * ny
        src, under = [-1] * n, []
        jump = [dx + dy * nx for dx, dy in shift]
        for c in range(n):
            p = who[c]
            dx, dy = shift[p]
            if dx or dy:
                if not (0 <= c % nx + dx < nx and 0 <= c // nx + dy < ny):
                    self.flow["left"] += T[c]
                    continue
            t = c + jump[p]
            if src[t] < 0:
                src[t] = c
            else:
                up, low = self.upper(src[t], c)
                src[t] = up
                under.append((t, low))
        gaps = [t for t in range(n) if src[t] < 0]
        pick = lambda v, new: [v[c] if c >= 0 else new for c in src]             # noqa: E731
        old = self.who, self.thick, self.age
        self.who, self.thick, self.age = pick(who, -1), pick(T, 0.0), pick(self.age, 0.0)
        self.home, self.root = pick(self.home, -1), pick(self.root, -1)
        self.fold, self.arc, self.when = pick(self.fold, 0.0), pick(self.arc, 0.0), pick(self.when, -1.0)
        self.pair, self.hold = pick(self.pair, -1), pick(self.hold, 0.0)
        self.sink(under, old, self.fill(gaps, shift, old))

    def fill(self, gaps, shift, old):
        """Sea floor for the places no plate covers: new between plates, old at an edge a plate has moved away from.
        Returns how many cells opened between each two plates."""
        nx, ny = self.nx, self.ny
        who, T, age = old
        left, opened = [], {}
        for t in gaps:
            i, j = t % nx, t // nx
            for p, (dx, dy) in enumerate(shift):
                a, b = i - dx, j - dy
                if 0 <= a < nx and 0 <= b < ny:
                    continue
                c = min(nx - 1, max(0, a)) + min(ny - 1, max(0, b)) * nx
                if who[c] == p:                     # the plate goes on beyond the edge of the map
                    ox, oy = (i - self.off[p][0]) * self.km, (j - self.off[p][1]) * self.km
                    k = G.vnoise(self.seed + 33, ox / 350.0, oy / 350.0)
                    hop = nx if 0 <= b < ny else 1
                    row = [o if 0 <= o < nx * ny and (hop == nx or o // nx == c // nx) and who[o] == p else c for o in (c - hop, c, c + hop)]
                    c = row[0 if k < 0.4 else 2 if k > 0.6 else 1]          # what comes in wanders to one side, so no coast runs straight in
                    self.who[t], self.age[t] = p, min(OLD, age[c]) if T[c] < LIGHT else OLD
                    if T[c] >= LIGHT:               # land at the edge runs out over a few hundred km, high ground sooner
                        v = [T[o] for o in row if T[o] >= LIGHT]
                        v = sum(v) / len(v)
                        v -= self.km * 0.012 * (0.2 + 1.6 * G.vnoise(self.seed + 31, ox / 300.0, oy / 300.0)) * max(1.0, (v - 30.0) / 6.0)
                        if v >= SEA_T - 6.0:
                            self.thick[t] = v
                            self.flow["came"] += v
                    break
            else:
                left.append(t)
        while left:
            todo, done = [], []
            for t in left:
                best = None
                for o, _ in P.around(t, nx, ny):
                    if self.who[o] >= 0:            # the side with the older shore has had less of the new floor
                        k = (1e9 if self.thick[o] >= LIGHT else self.age[o], -self.who[o])
                        if best is None or k > best[0]:
                            best = (k, self.who[o])
                if best:
                    done.append((t, best[1]))
                else:
                    todo.append(t)
            if not done:
                break
            for t, p in done:
                self.who[t], self.age[t] = p, 0.0
                torn = self.stretch(t)
                for o, _ in P.around(t, nx, ny):
                    q = self.who[o]
                    if q not in (p, -1):
                        self.event("tear" if torn else "part", p, q)
                        opened[(min(p, q), max(p, q))] = opened.get((min(p, q), max(p, q)), 0) + 1
                        break
            left = todo
        return opened

    def stretch(self, t):
        """A crack in thick crust is filled from both sides, which get thinner. True if there was one."""
        T, ring = self.thick, [o for o, _ in P.around(t, self.nx, self.ny) if self.who[o] >= 0 and o != t]
        if sum(T[o] >= LIGHT for o in ring) < 0.7 * len(ring) or sum(T[o] for o in ring) < BREAK * len(ring):
            return False
        r, cells = max(1.5, STRETCH_KM / self.km), []
        for c, d in self.near(t, round(1.6 * r, 3)):
            if c != t and T[c] >= LIGHT:            # weak spots give more, so the new coast has gulfs and headlands
                ox, oy = self.off[self.who[c]]
                k = G.vnoise(self.seed + 41, (c % self.nx - ox) * self.km / 260.0, (c // self.nx - oy) * self.km / 260.0)
                cells.append((c, math.exp(-(d / r) ** 2) * (0.15 + 2.6 * k * k)))
        tot, want = sum(w for _, w in cells), sum(T[o] for o in ring) / len(ring) * 0.95
        for c, w in cells:
            cut = min(want * w / tot, 0.5 * T[c])
            T[c] -= cut
            T[t] += cut
        return True

    def sink(self, under, old, opened):
        """What becomes of the cells that lie below another: half stacked up beside the front, or gone with an arc behind it."""
        who, T, _ = old
        hits = {}
        for t, low in under:
            p, q = self.who[t], who[low]
            if p == q:
                continue
            if T[low] >= LIGHT:
                e = self.event("collide", p, q)
                self.flow["sunk"] += SINK * T[low]
                self.stack(t, (1.0 - SINK) * T[low], e)
                key = (min(p, q), max(p, q))
                hits[key] = hits.get(key, 0) + 1
                continue
            e = self.event("under", p, q)
            if T[low] > 0:                          # scraps of crust on the sea floor are scraped off
                self.stack(t, T[low], e)
            self.volcano(t, p, e)
        for key, k in sorted(hits.items()):         # plates that only slide past open as much as they close
            if k > opened.get(key, 0):
                self.brake(key[0], key[1], k - opened.get(key, 0))

    def stack(self, t, vol, e):
        """Spread vol (km of crust on one cell) over the thick crust around t, most of it near, none above FULL."""
        T, left, r = self.thick, vol, max(1.5, BELT_KM / self.km)
        for grow in (1.0, 1.5, 2.2, 3.3, 5.0):
            rr = round(r * grow, 3)
            cells = [(c, math.exp(-(d / rr) ** 2) * (FULL - T[c])) for c, d in self.near(t, 1.6 * rr) if LIGHT <= T[c] < FULL]
            tot = sum(w for _, w in cells)
            if tot <= 0:
                continue
            part = left
            for c, w in cells:
                add = min(FULL - T[c], part * w / tot)
                T[c] += add
                self.fold[c] += add
                left -= add
                self.credit(c, e, add)
            if left <= 1e-9 * vol:
                break
        T[t] += left                                # no room anywhere: it stays where it is
        self.fold[t] += left

    def volcano(self, t, p, e):
        """New crust on plate p behind the trench at t."""
        nx, T, who = self.nx, self.thick, self.who
        i, j, sx, sy = t % nx, t // nx, 0.0, 0.0
        for c, d in self.near(t, 3.0):
            if d and who[c] == p:
                sx += (c % nx - i) / d
                sy += (c // nx - j) / d
        s = math.hypot(sx, sy)
        mid = t
        for far in (1.0, 0.6, 0.3):
            if s > 0:
                a, b = int(round(i + sx / s * far * ARC_KM / self.km)), int(round(j + sy / s * far * ARC_KM / self.km))
                if 0 <= a < nx and 0 <= b < self.ny and who[b * nx + a] == p:
                    mid = b * nx + a
                    break
        ox, oy = self.off[p]
        r = max(1.0, ARC_WIDE / self.km)
        cells = []
        for c, d in self.near(mid, round(2 * r, 3)):
            full = ARC_FULL if self.arc[c] > 0.5 * T[c] else FULL
            if who[c] == p and T[c] < full:
                k = G.vnoise(self.seed + 37, (c % nx - ox) * self.km / 90.0, (c // nx - oy) * self.km / 90.0)     # single volcanoes
                cells.append((c, math.exp(-(d / r) ** 2) * (0.1 + 2.0 * k * k) * (1.0 - T[c] / full)))
        tot = sum(w for _, w in cells)
        if tot <= 0:
            return
        for c, w in cells:
            add = min(FULL - T[c], ARC * w / tot)
            T[c] += add
            self.arc[c] += add
            self.flow["arcs"] += add
            self.credit(c, e, add)

    def brake(self, p, q, k):
        """k more cells of continent stacked between two plates: they slow each other down, and join in the end."""
        who, T = self.who, self.thick
        size = {p: [0, 0], q: [0, 0]}
        for c, w in enumerate(who):
            if w in size:
                size[w][0] += T[c] >= LIGHT
                size[w][1] += 1
        key = (min(p, q), max(p, q))
        if not size[p][0] or not size[q][0]:
            return
        m = self.meet.setdefault(("slow",) + key, [0, max(4.0, GIVE * min(size[p][0], size[q][0]))])
        a, m[0] = m[0], m[0] + k
        small = p if size[p][0] <= size[q][0] else q
        grip = min(1.0, size[small][0] / (0.25 * max(1, size[small][1])))       # an island on a wide plate hardly slows it
        f = max(0.0, 1.0 - m[0] / m[1]) / max(1e-9, 1.0 - a / m[1]) if a < m[1] else 0.0
        f = 1.0 - (1.0 - f) * grip
        mp, mq = float(size[p][0]), float(size[q][0])
        rel = [self.vel[p][i] - self.vel[q][i] for i in (0, 1)]
        for i in (0, 1):
            self.vel[p][i] -= (1.0 - f) * rel[i] * mq / (mp + mq)
            self.vel[q][i] += (1.0 - f) * rel[i] * mp / (mp + mq)
        if grip >= 1.0 and m[0] >= 0.95 * m[1]:
            self.join(p, q)

    def join(self, p, q):
        """Plate q becomes part of p."""
        self.who = [p if w == q else w for w in self.who]
        self.boss = [p if b == q else b for b in self.boss]
        self.vel[q] = [0.0, 0.0]
        self.events.append(dict(kind="join", plates=[p, q], start=round(self.t, 2), end=round(self.t, 2), cells=0, at=self.apart(p, q)))
        self.top = {k: v for k, v in self.top.items() if q not in k[:2]}

    def wear(self, dt):
        """High ground sinks towards a plain; what is worn off is counted, and lost to the sea."""
        low = SEA_T + RISE * PLAIN
        k = 1.0 - math.exp(-dt / WEAR)
        worn = 0.0
        T = self.thick
        for c, v in enumerate(T):
            if v > low:
                cut = (v - low) * k
                T[c] = v - cut
                self.hold[c] *= 1.0 - k
                worn += cut
        self.flow["worn"] += worn


# ------------------------------------------------------------------ the start
def invent(seed, M):
    """A start for a new world: a large continent about to break up, one or two small ones in the way, worn ranges from an
    older time, plates and motions. (thickness, plate, motion of each plate against the fastest)."""
    X, Y, W = M["X"], M["Y"], G.WORLD
    u = lambda *k: G.u01(seed, 500, *k)                                      # noqa: E731
    cx, cy, R = W * (0.5 + 0.14 * (u(1) - 0.5)), W * (0.5 + 0.14 * (u(2) - 0.5)), W * (0.27 + 0.05 * u(3))
    corners = sorted(((x, y) for x in (0.17, 0.83) for y in (0.17, 0.83)), key=lambda p: -math.hypot(p[0] * W - cx, p[1] * W - cy))
    blobs = [(cx, cy, R)]
    for k in range(1 if u(4) < 0.35 else 2):
        blobs.append((W * (corners[k][0] + 0.10 * (u(5, k) - 0.5)), W * (corners[k][1] + 0.10 * (u(6, k) - 0.5)), W * (0.10 + 0.05 * u(7, k))))
    # plates: parts of the large continent, one for each small one, and the sea floor around
    seeds, vel = [], []
    turn = lambda a, wide, *k: a + (u(*k) - 0.5) * 2 * math.radians(wide)     # noqa: E731
    parts = 3 + int(3 * u(8))
    for k in range(parts):                          # well apart from each other: the best of ten tries
        spots = [(cx + R * 0.75 * math.sqrt(u(9, k, t)) * math.cos(6.2832 * u(10, k, t)),
                  cy + R * 0.75 * math.sqrt(u(9, k, t)) * math.sin(6.2832 * u(10, k, t))) for t in range(10)]
        seeds.append(max(spots, key=lambda p: min([math.hypot(p[0] - q[0], p[1] - q[1]) for q in seeds] or [0.0])))
    ax, ay = sum(p[0] for p in seeds) / parts, sum(p[1] for p in seeds) / parts
    for k, (x, y) in enumerate(seeds):
        a, s = turn(math.atan2(y - ay, x - ax), 50, 11, k), 0.24 + 0.22 * u(12, k)
        vel.append((s * math.cos(a), s * math.sin(a)))
    for k, (x, y, _) in enumerate(blobs[1:]):
        a, s = turn(math.atan2(cy - y, cx - x), 35, 13, k), 0.45 + 0.35 * u(14, k)
        seeds.append((x, y))
        vel.append((s * math.cos(a), s * math.sin(a)))
    ring = 7
    for k in range(ring):
        a = 6.2832 * (k + 0.7 * (u(15, k) - 0.5)) / ring
        x, y = cx + W * 0.56 * math.cos(a), cy + W * 0.56 * math.sin(a)
        if any(math.hypot(x - q[0], y - q[1]) < 0.24 * W for q in seeds[parts:parts + len(blobs) - 1]):
            continue
        along = u(16, k) < 0.45                     # some sea floor rides along with the land, so not every coast is a front
        b = turn(a if along else a + math.pi, 60, 17, k)
        s = 0.4 if along else 0.55 + 0.45 * u(18, k)
        seeds.append((x, y))
        vel.append((s * math.cos(b), s * math.sin(b)))
    thick, plate, form = [], [], []
    for x, y in zip(X, Y):
        f = -9.0
        for k, (a, b, r) in enumerate(blobs):       # ovals, their outline broken up by noise
            t = 3.1416 * u(19, k)
            p, q = (x - a) * math.cos(t) + (y - b) * math.sin(t), (y - b) * math.cos(t) - (x - a) * math.sin(t)
            w = 0.72 + 0.28 * u(20, k)
            f = max(f, 1.0 - math.hypot(p * math.sqrt(w), q / math.sqrt(w)) / r + (1.7 if k == 0 else 2.2) * G.fbm(seed + 510, x, y, 0.0042, 5))
        free = max(0.025, 0.08 + 0.3 * G.fbm(seed + 515, x, y, 0.006, 4))           # the land starts clear of the edge, by more or less
        form.append(f - 9.0 * max(0.0, free - min(x, y, W - x, W - y) / W))
    sea = sorted(form)[int(len(form) * (0.66 - 0.06 * u(21)))]       # 34 to 40 percent of the map is land
    for x, y, f in zip(X, Y, form):
        f -= sea
        if f >= 0:
            z = 0.04 + 0.55 * min(1.0, f / 0.4) + 0.7 * max(-0.3, G.fbm(seed + 520, x, y, 0.009, 4)) * min(1.0, f / 0.1)
            for k in (0, 1):                        # worn ranges along the zero lines of a slow noise, where a second one is high
                v, g = G.fbm(seed + 530 + k, x, y, 0.0024, 2), G.fbm(seed + 540 + k, x, y, 0.003, 2)
                z += min(1.0, max(0.0, g + 0.05) / 0.12) * math.exp(-(v / 0.035) ** 2) * (0.9 + 1.6 * G.fbm(seed + 550, x, y, 0.02, 3))
            thick.append(SEA_T + RISE * max(0.01, z))
        else:
            thick.append(SEA_T + 0.8 * f / 0.1 if f > -0.1 else SEA_T - 0.8 + 90.0 * (f + 0.1) if f > -0.2 else 0.0)
        a = x + 230 * G.fbm(seed + 560, x, y, 0.004, 5)
        b = y + 230 * G.fbm(seed + 570, x, y, 0.004, 5)
        plate.append(min(range(len(seeds)), key=lambda k: (a - seeds[k][0]) ** 2 + (b - seeds[k][1]) ** 2))
    return thick, *tidy(plate, vel, M["nx"], M["ny"])


def tidy(plate, vel, nx, ny):
    """Plates in one piece each, numbered without a gap, and their motions in the new order."""
    lab = P.whole(list(plate), nx, ny)
    votes = {}
    for new, old in zip(lab, plate):
        votes.setdefault(new, {})[old] = votes.get(new, {}).get(old, 0) + 1
    return lab, [list(vel[max(votes[k], key=lambda t: (votes[k][t], -t))]) for k in range(len(votes))]


# ------------------------------------------------------------------ from crust to ground
def strike(field, nx, ny, r):
    """Direction along the belts of a field, for every cell: (cos, sin). From the slopes around, squared and averaged."""
    f = P.blur(field, nx, ny, 1)
    xx, yy, xy = [], [], []
    for c in range(nx * ny):
        i, j = c % nx, c // nx
        a = f[c + (i < nx - 1)] - f[c - (i > 0)]
        b = f[c + nx * (j < ny - 1)] - f[c - nx * (j > 0)]
        xx.append(a * a)
        yy.append(b * b)
        xy.append(a * b)
    xx, yy, xy = (P.blur(v, nx, ny, r) for v in (xx, yy, xy))
    out = []
    for a, b, c in zip(xx, yy, xy):
        t = 0.5 * math.atan2(2 * c, a - b) + math.pi / 2                    # across the slope runs the belt
        out.append((math.cos(t), math.sin(t)))
    return out


def silt(H, M, seed):
    """Most hollows fill up in millions of years: two in three are gone, the others keep a smaller lake."""
    ocean = [h < 0 for h in H]
    full, _ = G.priority_flood(H, M["nb"], ocean)
    for k, part in enumerate(P.pieces([f > h + 1e-9 and not s for f, h, s in zip(full, H, ocean)], M["nx"], M["ny"])):
        deep = max(full[c] - H[c] for c in part)
        rise = deep if G.u01(seed, 630, k) < 0.67 else 0.6 * deep
        for c in part:
            H[c] = min(full[c], H[c] + rise)


def ground(r, M, seed, steps):
    """Metres above the sea for every cell at the end of a run: ridges along young belts, trenches, then valleys."""
    nx, ny, n = r.nx, r.ny, r.nx * r.ny
    z = [height(t, a) for t, a in zip(r.thick, r.age)]
    new = [f + a for f, a in zip(r.fold, r.arc)]
    # what stands now of the crust a belt has gained
    left = [min(v, max(0.0, t - SEA_T)) / RISE if t >= SEA_T else 0.0 for v, t in zip(new, r.thick)]
    soft = P.blur(new, nx, ny, 1)
    along = strike(new, nx, ny, max(2, int(round(160.0 / r.km))))
    grain = [G.vnoise(seed + 610, x / (1.9 * M["sp"]), y / (1.9 * M["sp"])) for x, y in zip(M["X"], M["Y"])]
    ridge = [0.0] * n
    for c in range(n):
        if soft[c] > 1.0:                           # noise drawn out along the belt gives ridges and valleys that run with it
            (u, v), s, k = along[c], 0.0, 0
            for q in range(-5, 6):
                i, j = int(round(c % nx + u * q)), int(round(c // nx + v * q))
                if 0 <= i < nx and 0 <= j < ny:
                    s += grain[j * nx + i]
                    k += 1
            ridge[c] = 2.6 * (s / k - 0.5)
    under = {tuple(r.boss[p] for p in e["plates"]) for e in r.events if e["kind"] == "under" and e["end"] > r.t - 3.0}
    H, upl = [], []
    for c in range(n):
        v = z[c] + left[c] * (0.55 * ridge[c])
        if r.thick[c] >= LIGHT:                     # coasts and lowlands: a little of the noise every world has
            v += 0.22 * G.fbm(seed + 620, M["X"][c], M["Y"][c], 0.012, 4) * math.exp(-(z[c] / 0.8) ** 2) * (r.t > 0)
        elif any(r.who[o] != r.who[c] and (r.who[o], r.who[c]) in under for o, _ in P.around(c, nx, ny)):
            v -= 2.2                                # a trench
        if z[c] >= 0:
            v = max(v, min(z[c], 0.01))
        H.append(v * 1000.0 / (G.ELEV_LAND if v >= 0 else G.ELEV_SEA))
        upl.append(min(0.9, left[c] / 5.0) if r.when[c] > r.t - 10.0 else 0.0)
    for part in P.pieces([h < 0 for h in H], nx, ny):       # a scrap of sea caught between continents silts up; an inland sea stays
        if len(part) < 0.0012 * n and all(0 < c % nx < nx - 1 and 0 < c // nx < ny - 1 for c in part) and any(
                r.home[c] < 0 or r.thick[c] < LIGHT for c in part):
            for c in part:
                H[c] = 0.01
    if steps:
        sea = [h < 0 for h in H]
        H = [h if s else max(1e-4, h) for h, s in zip(G.erode(H, upl, M, steps), sea)]
        silt(H, M, seed)
    return [metres(h) for h in H]


# ------------------------------------------------------------------ the start from a map
def crust(M, z, plate, vel, km, speed, age=None):
    """What lies under a map: (thickness, age of the sea floor, km in a million years for each plate). z: metres; km: of one
    map unit. Land floats, so its height gives its crust. Shallow sea beside it is flooded land, the rest is sea floor, older
    with every km from the nearest boundary where plates part. The land as a whole stays where it is on the map."""
    nx, ny, sp = M["nx"], M["ny"], M["sp"]
    n = nx * ny
    to_land, _ = P.spread([c for c in range(n) if z[c] >= 0], nx, ny, sp)
    thick = [SEA_T + RISE * h / 1000.0 if h >= 0 else SEA_T + WET * h / 1000.0 if h >= SHELF_M and to_land[c] * km <= SHELF_KM else 0.0
             for c, h in enumerate(z)]
    land = [c for c in range(n) if thick[c] >= LIGHT]
    mean = [sum(vel[plate[c]][i] for c in land) / max(1, len(land)) for i in (0, 1)]
    vel = [[u - mean[0], v - mean[1]] for u, v in vel]
    if speed:
        top = max(math.hypot(u, v) for u, v in vel) or 1.0
        vel = [[u / top * speed * KM_MY, v / top * speed * KM_MY] for u, v in vel]
    if age is None:
        edges = P.edges_of(plate, dict(nx=nx, ny=ny, x=M["X"], y=M["Y"]))
        half = {}
        for (a, b, (p, q), _, _), kind in zip(edges, P.kinds_of(edges, vel)[0]):
            if kind == "divergent":
                for c in (a, b):
                    half[c] = max(1.0, math.hypot(vel[p][0] - vel[q][0], vel[p][1] - vel[q][1]) / 2.0)
        far, near = P.spread(sorted(half), nx, ny, sp) if half else ([0.0] * n, [-1] * n)
        age = [min(OLD, far[c] * km / half[near[c]]) if near[c] >= 0 else 90.0 for c in range(n)]
    return thick, age, vel


def from_map(folder, seed=None, back=False):
    """The start of a run from a world, or from a plate map of one: what the map says about heights, plates and motions. back: for a
    run back in time, which asks for no plates but those of a plate map."""
    import mpw_import
    rc, plates, how = G.load(folder, "recipe.json"), None, ""
    if rc.get("kind") == "tectonic":
        plates, how = G.load(folder, "tectonic.json"), "taken from the plate map"
        folder = os.path.normpath(os.path.join(folder, plates["parent"]))
        rc = G.load(folder, "recipe.json")
    if rc.get("kind") != "world":
        raise ValueError("gen drift needs a world, or a plate map of one (gen tectonic), not a %s" % rc.get("kind"))
    m, p = G.load(folder, "mesh.json"), rc["params"]
    given = G.load(folder, "import.json") if rc.get("import") else None
    seed = rc["seed"] if seed is None else seed
    age = speed = None
    old = rc.get("drift") or {}
    end = G.load(folder, "drift.json")["end"] if old else None
    if end:
        age = end["age"]
    if plates:
        plate, vel = plates["plate"], [q["velocity"] for q in plates["plates"]]
    elif back:
        plate, vel, how = None, None, "the lands of the map"
    elif end:
        plate, vel, how, speed = end["plate"], end["velocity"], "as the last run left them", 0.0
    elif given:
        f = P.fit(m, seed, least=LEAST)
        plate, vel, how = f["plate"], f["velocity"], "fitted to the land"
    else:
        _, _, plate, _, info = G.plate_uplift(rc["seed"], m["x"], m["y"], p["plates"])
        vel, how = info["velocity"], "those the world grew from"
    w, h = given["frame"] if given else (1000.0, 1000.0)
    q = given["params"] if given else p
    M = mpw_import.make_mesh(rc["seed"], w, h, q["cells"])
    if len(M["X"]) == len(m["x"]) and M["nx"] == m["nx"]:
        near = list(range(len(m["x"])))
    else:                                           # a generated world has its points a little closer together
        grid = G.Grid(m["x"], m["y"], m["sp"])
        near = [grid.near(x, y, 1)[0][1] for x, y in zip(M["X"], M["Y"])]
    pick = lambda v: v and [v[c] for c in near]     # noqa: E731
    sea = sorted(metres(v) for v in m["h"] if v < 0)
    return dict(M=M, seed=seed, mesh=dict(seed=rc["seed"], frame=[w, h], cells=q["cells"]), plate=pick(plate), vel=vel,
                z=[metres(v) for v in pick(m["h"])], age=pick(age), speed=speed, how=how, drifted=bool(end) and "back" not in old, guessed="back" in old,
                km=G.climate_km_per_unit(p["lat_top"], p["lat_bottom"], m), scale=bool(m.get("kmu")) and not old.get("from_latitudes"),
                band=(q["lat_top"], q["lat_bottom"]), raster=q["raster_px"], places=q.get("max_places", TOWNS),
                lakes=[c for c, o in enumerate(near) if m["lake"][o] >= 0], bounds=plates["boundaries"] if plates else [], plates=q["plates"], language=rc.get("language"), title=old.get("title") or rc.get("title") or "World seed %d" % rc["seed"],
                before=old["before"] + old["myr"] if "before" in old else 0.0,
                shallow=bool(sea) and sea[len(sea) // 2] >= FLAT, sources=given["sources"] if given else [], names=_named(folder, m, near), marks=_marked(given, M), folder=folder)


def _marked(given, M):
    """Where the source of an imported map wrote the names of lands: [(cell, name)]. Two of them may stand on one land."""
    if not given:
        return []
    nx, ny, sp = M["nx"], M["ny"], M["sp"]
    spot = lambda p: min(ny - 1, int(p["y"] / sp)) * nx + min(nx - 1, int(p["x"] / sp))        # noqa: E731
    return [(c, v) for k, c, v in given["names"] if k == "land"] + [(spot(p), p["name"]) for p in given.get("pointed", []) if p["kind"] == "land"]


def _named(folder, m, near):
    """Lands and ranges of the map by name, each with its cells on the mesh of the run."""
    nb = G._neighbours(m)
    sets = dict(land=mpw_human.components(len(m["x"]), nb, mpw_human.passable(m))[1], range=mpw_human.range_components(m, nb)[1])
    back = {}
    for c, o in enumerate(near):
        back.setdefault(o, []).append(c)
    return [dict(kind=e["kind"], name=e["name"], cells=sorted(c for o in sets[e["kind"]][e["id"]] for c in back.get(o, ())))
            for e in G.load(folder, "names.json")["names"] if e["kind"] in sets and e["id"] < len(sets[e["kind"]])]


def _carried(names, home, z, nx, ny):
    """Names that go on: each to the piece of land that holds most of its old ground, one name for a piece: [[kind, cell, name]]."""
    now = {h: c for c, h in enumerate(home) if h >= 0}
    out = []
    for kind, floor in (("land", 0.0), ("range", mpw_human.RANGE_M)):
        piece = {}
        for k, part in enumerate(P.pieces([v >= floor for v in z], nx, ny)):
            for c in part:
                piece[c] = k
        votes = {}
        for i, e in enumerate(names):
            if e["kind"] == kind:
                for c in e["cells"]:
                    k = piece.get(now.get(c, -1))
                    if k is not None:
                        votes.setdefault((i, k), []).append(now[c])
        done = set()
        for (i, k), cells in sorted(votes.items(), key=lambda t: (-len(t[1]), t[0])):
            if ("name", i) not in done and ("piece", k) not in done and len(cells) >= 4:
                done |= {("name", i), ("piece", k)}
                out.append([kind, max(cells, key=lambda c: (z[c], -c)) if kind == "range" else cells[len(cells) // 2], names[i]["name"]])
    return out


# ------------------------------------------------------------------ the run
def play(s, frames=0):
    """Run the start s (as kept in drift.json) to its end: (the Run, the stages for the strip)."""
    r = Run(s["nx"], s["ny"], s["km"], s["plate"], s["thick"], s["age"], s["velocity"], s["seed"])
    show = lambda: dict(t=r.t, z=[height(t, a) for t, a in zip(r.thick, r.age)], who=r.who[:], root=r.root[:],      # noqa: E731
                        vel=[v[:] for v in r.vel])
    stages = [show()] if frames else []
    marks = [int(round(s["steps"] * k / float(frames - 1))) for k in range(1, frames)] if s["steps"] else []
    for k in range(1, s["steps"] + 1):
        r.step(s["myr"] / s["steps"])
        stages += [show()] * marks.count(k)
    return r, stages


def travel(vel):
    """The largest speed of one plate against another."""
    return max([math.hypot(a[0] - b[0], a[1] - b[1]) for a in vel for b in vel] + [0.0])


def carve(myr):
    """Steps of river erosion for a run: a long one gets as many as a new world."""
    return min(15, int(round(myr / 4.0)))


def result(s, frames=0):
    """All that follows from a start: (heights in metres, what drift.json holds, the stages)."""
    import mpw_import
    mesh = s["mesh"]
    M = mpw_import.make_mesh(mesh["seed"], *mesh["frame"], mesh["cells"])
    r, stages = play(s, frames)
    z = ground(r, M, s["seed"], carve(s["myr"]))
    if stages:                                      # the last picture shows the finished ground
        stages[-1]["z"] = [v / 1000.0 for v in z]
    for e in r.events:
        now = r.apart(*e["plates"])
        e["moved_km"] = round(math.hypot(now[0] - e["at"][0], now[1] - e["at"][1]) * r.km)
        del e["at"]
    end = dict(plate=r.who, thick=[round(v, 3) for v in r.thick], age=[round(v, 2) for v in r.age], home=r.home, root=r.root,
               fold=[round(v, 3) for v in r.fold], arc=[round(v, 3) for v in r.arc], event=r.pair, when=[round(v, 2) for v in r.when],
               velocity=[[round(u * r.km, 4), round(v * r.km, 4)] for u, v in r.vel])
    return z, dict(version=VERSION, start=s, end=end, events=r.events, ledger=r.ledger), stages


def start(seed, parent=None, myr=50.0, speed=None, cells=16000, lat_top=60.0, lat_bottom=0.0, raster=512):
    """(the start for `play`, all else the world folder needs)."""
    import mpw_import
    if not 0 <= myr <= 300:
        raise ValueError("--myr wants 0 to 300 million years")
    if speed is not None and not 0 < speed <= TOP_SPEED:
        raise ValueError("--speed wants more than 0 and at most %g cm a year; the fastest plates of the Earth do about 15" % TOP_SPEED)
    if parent:
        w = from_map(parent, seed)
    else:
        if not 100 <= cells <= 400000:
            raise ValueError("--cells wants 100 to 400000")
        if not (-90 <= lat_bottom <= 90 and -90 <= lat_top <= 90) or lat_top == lat_bottom:
            raise ValueError("latitudes run from 90 to -90 and must differ")
        seed = 1 if seed is None else seed
        M = mpw_import.make_mesh(seed, G.WORLD, G.WORLD, cells)
        thick, plate, vel = invent(seed, M)
        w = dict(M=M, seed=seed, mesh=dict(seed=seed, frame=[G.WORLD, G.WORLD], cells=cells), plate=plate, vel=vel, age=None, speed=None,
                 z=[height(t, 90.0) * 1000.0 for t in thick], km=G.climate_km_per_unit(lat_top, lat_bottom), scale=False,
                 band=(lat_top, lat_bottom), raster=raster, places=TOWNS, plates=len(vel), language=None, title="",
                 before=0.0, sources=[], names=[], folder=None, how="made up from the seed")
    M = w["M"]
    thick, age, vel = crust(M, w["z"], w["plate"], w["vel"], w["km"], speed or (5.0 if w["speed"] is None else 0.0), w["age"])
    km = M["sp"] * w["km"]
    fast = travel(vel)
    wide = min(w["mesh"]["frame"]) * w["km"]
    top = max(math.hypot(u, v) for u, v in vel)
    if top * myr > wide:
        raise ValueError("this map is %s km across, and its fastest plate would cross it %.1f times in %g million years. Up to --myr %d "
                         "it stays on the map" % (format(int(round(wide)), ","), top * myr / wide, myr, max(1, int(0.6 * wide / top))))
    steps = 5 * int(math.ceil(myr * fast / km / 5.0))       # at most one cell a step, and the stages of the strip on whole steps
    s = dict(seed=w["seed"], myr=float(myr), steps=max(steps, 5) if myr else 0, km=round(km, 6),
             nx=M["nx"], ny=M["ny"], mesh=w["mesh"], plate=w["plate"],
             thick=[round(v, 3) if v >= SEA_T else min(round(v, 3), SEA_T - 0.001) for v in thick], age=[round(v, 2) for v in age],
             velocity=[[round(u, 4), round(v, 4)] for u, v in vel])
    w.update(speed=round(top / KM_MY, 3), far=top * myr / wide)
    return s, w


def gen_drift(seed, out, parent=None, myr=50.0, speed=None, cells=16000, lat_top=60.0, lat_bottom=0.0, raster=512, version="0",
              style=None, pattern=None):
    """A world whose land was made by its plates moving, from nothing or from a map. Writes a world folder with drift.json,
    plates.svg, history.svg and history.txt."""
    import time
    import mpw_import
    import mpw_names
    import mpw_strip
    t0 = time.perf_counter()
    if parent and os.path.abspath(parent) == os.path.abspath(out):
        raise ValueError("--out must be another folder than --parent")
    s, w = start(seed, parent, myr, speed, cells, lat_top, lat_bottom, raster)
    z, dj, stages = result(s, mpw_strip.FRAMES)
    if not any(v >= 0 for v in z):
        raise ValueError("no land is left on the map after this run")
    since = w["before"] + myr
    dj["from"] = dict(parent=G.parent_ref(parent, out), plates=w["how"], title=w["title"], before=w["before"]) if parent else None
    keep = dict(file="drift.json", version=VERSION, myr=s["myr"], speed=w["speed"], start="map" if parent else "new", from_latitudes=not w["scale"])
    if parent:
        keep.update(title=w["title"], before=w["before"])
    lang = w["language"] or mpw_names.make_language(w["mesh"]["seed"], style, pattern)
    names = _carried(w["names"], dj["end"]["home"], z, s["nx"], s["ny"])
    data = dict(version=VERSION, seed=w["mesh"]["seed"], title=mpw_strip.dated(w["title"], since) if parent else "",
                frame=w["mesh"]["frame"], params=dict(cells=w["mesh"]["cells"], plates=len(s["velocity"]), lat_top=w["band"][0],
                                                      lat_bottom=w["band"][1], raster_px=w["raster"], max_places=w["places"]),
                sources=w["sources"], layers=dict(coast="made by the plates", heights="made by the plates", lakes="computed",
                                                  rivers="computed", names="carried on and computed" if names else "computed",
                                                  settlements="computed", latitude="stated", climate="computed", biomes="computed",
                                                  roads="computed", plates=w["how"], scale="stated" if w["scale"] else "from the latitudes"),
                sd=[1.0 if v >= 0 else -1.0 for v in z], lake=[0] * len(z), z=z, rivers=[], names=names, places=[],
                kmu=round(w["km"], 6), drift=keep)
    info = mpw_import.build(data, out, version, lang)
    G.dump(os.path.join(out, "drift.json"), dj)
    mpw_strip.write(out, dj, stages, data["title"] or "World seed %d" % s["seed"], z)
    told = tell(out)
    near = lambda v: sum(1 for t in v if t >= 0) / float(len(v))         # noqa: E731
    return dict(info, myr=s["myr"], since=since, steps=s["steps"], speed=w["speed"], plates=len(s["velocity"]), plates_from=w["how"],
                left=len(set(dj["end"]["plate"])), land_before=round(near(w["z"]), 3), km_across=round(w["mesh"]["frame"][0] * w["km"]),
                scale_given=w["scale"], far=round(w["far"], 2), story=told, balance=off_balance(dj["ledger"]),
                times=dict(total=round(time.perf_counter() - t0, 2)))


# ------------------------------------------------------------------ what happened, in words
def facts(d):
    """What happened to a drifted world, from its files: lands that tore apart, continents that met, sea floor that went under,
    what each land is made of and why each range stands. Times in million years since the start of the run."""
    dj, m = G.load(d, "drift.json"), G.load(d, "mesh.json")
    s, end = dj["start"], dj["end"]
    n, area, count = len(m["x"]), s["km"] ** 2 / 1e6, len(s["velocity"])
    name = {(e["kind"], e["id"]): e["name"] for e in G.load(d, "names.json")["names"]}
    nb = G._neighbours(m)
    dry = [0] * count
    for t, p in zip(s["thick"], s["plate"]):
        dry[p] += t >= SEA_T
    has_land = [v >= 0.004 * n for v in dry]
    by = {}
    for e in dj["events"]:
        by[(e["kind"],) + tuple(e["plates"])] = e
    lands, ranges, told = [], [], set()             # told: the meetings a range speaks of
    for i, cells in enumerate(mpw_human.components(n, nb, mpw_human.passable(m))[1]):
        votes = {}
        for c in cells:
            votes[end["root"][c]] = votes.get(end["root"][c], 0) + 1
        parts = sorted((p for p, k in votes.items() if p >= 0 and k >= max(12, 0.08 * len(cells))), key=lambda p: (-votes[p], p))
        if ("land", i) in name and parts:
            lands.append(dict(name=name[("land", i)], plates=parts, cells=len(cells)))
    was = [max(0.0, height(t, a)) * 1000.0 for t, a in zip(s["thick"], s["age"])]
    for i, cells in enumerate(mpw_human.range_components(m, nb)[1]):
        if ("range", i) not in name:
            continue
        top = max(m["h"][c] for c in cells)
        cells = [c for c in cells if m["h"][c] >= 0.6 * top]        # what made its high part: a long belt can have several causes
        old = [was[end["home"][c]] if end["home"][c] >= 0 else 0.0 for c in cells]
        fold, arc = (sum(end[k][c] for c in cells) / RISE * 1000.0 for k in ("fold", "arc"))
        votes = {}                                  # the event behind most of what stands there, by folding and by volcanoes
        for c in cells:
            a, b = end["fold"][c], end["arc"][c]
            if end["event"][c] >= 0 and a + b > 0:
                v = votes.setdefault(end["event"][c], [0.0, 0.0])
                v[0] += m["h"][c] * a / (a + b)
                v[1] += m["h"][c] * b / (a + b)
        new = votes and fold + arc >= 0.35 * sum(old)
        k = max(votes, key=lambda k: (sum(votes[k]), -k)) if new else -1
        e = dj["events"][k] if new else {}
        why = "old" if not new else "pushed up" if e["kind"] == "collide" else "volcanoes" if votes[k][1] >= votes[k][0] else "scraped off"
        ranges.append(dict(name=name[("range", i)], m=round(top * G.ELEV_LAND), before_m=round(max(old)),
                           why=why, old_ground=sum(old) > 0.5 * (fold + arc),
                           plates=e.get("plates", []), end=e.get("end", 0.0)))
        if new:
            told.add((e["kind"],) + tuple(e["plates"]))
    apart, met, under = [], [], []
    for p in range(count):
        for q in range(p + 1, count):
            tear, hit, join = (by.get((k, p, q)) for k in ("tear", "collide", "join"))
            join = join or by.get(("join", q, p))
            opened, closed, named = tear["cells"] if tear else 0, hit["cells"] if hit else 0, ("collide", p, q) in told
            if not named and (not (has_land[p] and has_land[q]) or max(opened, closed) < max(4, 0.001 * n)):
                continue                            # along a crooked boundary the same two plates part here and close there
            if opened > closed and not named:
                if tear["moved_km"] >= max(100.0, 2 * s["km"]):
                    apart.append(dict(plates=[p, q], start=tear["start"], km=tear["moved_km"]))
            else:
                met.append(dict(plates=[p, q], start=hit["start"], end=hit["end"], joined=join and join["start"], cells=hit["cells"], named=named))
    for e in dj["events"]:
        if e["kind"] == "under" and (e["cells"] >= 0.004 * n or ("under",) + tuple(e["plates"]) in told):
            under.append(dict(plates=e["plates"], start=e["start"], end=e["end"], mkm2=round(e["cells"] * area, 1), named=("under",) + tuple(e["plates"]) in told))
    return dict(apart=sorted(apart, key=lambda e: -e["km"]), met=sorted(met, key=lambda e: -e["cells"]), under=sorted(under, key=lambda e: -e["mkm2"]),
                lands=sorted(lands, key=lambda e: -e["cells"]), ranges=sorted(ranges, key=lambda e: -e["m"]))


def backward(d):
    """The module of a run back in time, if the folder comes from one."""
    if G.load(d, "recipe.json")["drift"]["version"].startswith("back"):
        import mpw_back
        return mpw_back


def tell(d):
    """The facts as lines of text. Kept in history.txt, which `names` and `edit` write again."""
    if backward(d):
        return backward(d).tell(d)
    dj, title, f = G.load(d, "drift.json"), G.load(d, "import.json")["title"], facts(d)
    myr, past = dj["start"]["myr"], not dj["from"]
    before = 0.0 if past else max(0.0, dj["from"]["before"])
    first = "the start" if not before else "the start of this run"
    early = lambda t: t <= max(1.5, 0.04 * myr)     # noqa: E731
    year = lambda t: "%d" % round(myr - t if past else before + t)          # noqa: E731
    pair = lambda e, w: ("%s " + w + " %s") % tuple(P.letter(p) for p in e["plates"])      # noqa: E731
    num = lambda v, k: format(int(round(v / k) * k), ",")                   # noqa: E731

    def begin(t):
        return "from " + first if early(t) else "since %s million years ago" % year(t) if past else "after %s million years" % year(t)

    def span(a, b, shut=False):
        if b > myr - 3 and not shut:
            return begin(a) + (", still going on" if past else ", still going on at the end")
        if early(a):
            return "from %s until %s million years %s" % (first, year(b), "ago" if past else "on")
        if year(a) == year(b):
            return "about %s million years %s" % (year(a), "ago" if past else "on")
        return ("%s to %s million years ago" if past else "%s to %s million years on") % (year(a), year(b))
    out, most = [], lambda rows: [e for k, e in enumerate(rows) if k < 6 or e["named"]]     # the largest, and all a range speaks of

    def part(head, rows):
        if rows:
            wide = max(len(a) for a, _ in rows)
            out.extend([head] + ["  %-*s  %s" % (wide, a, b) for a, b in rows])
    part("Lands that tore apart", [(pair(e, "and"), "%s km, %s" % (num(e["km"], 50), begin(e["start"])))
                                   for e in f["apart"]])
    part("Continents that met", [(pair(e, "and"), span(e["start"], e["end"]) if e["joined"] is None or e["joined"] > myr - 1 else
                                  span(e["start"], e["joined"], True) + ", then one plate") for e in most(f["met"])])
    part("Sea floor that went under", [(pair(dict(plates=e["plates"][::-1]), "under"), "%s million km2, %s" % (
        "%.1f" % e["mkm2"] if e["mkm2"] >= 0.1 else "under 0.1", span(e["start"], e["end"])))
                                       for e in most(f["under"])])
    part("Lands", [(e["name"], "land of " + " and ".join(", ".join(P.letter(p) for p in e["plates"]).rsplit(", ", 1))) for e in f["lands"]])
    rows = []
    for e in f["ranges"]:
        if e["why"] == "old":
            why = "old range, there from %s" % first + (", worn down from %s m" % num(e["before_m"], 100) if e["before_m"] > e["m"] + 100 else "")
        else:
            why = {"pushed up": "{0} and {1} pushed together", "volcanoes": "volcanoes, sea floor of {1} goes under {0}",
                   "scraped off": "islands scraped off the sea floor of {1} as it goes under {0}"}[e["why"]].format(*(P.letter(p) for p in e["plates"]))
            why += ("" if e["end"] > myr - 3 else ", until %s million years %s" % (year(e["end"]), "ago" if past else "on")) + (
                ", on an old range" if e["old_ground"] else "")
        rows.append((e["name"], "%s m, %s" % (num(e["m"], 10), why)))
    part("Ranges", rows)
    with open(os.path.join(d, "history.txt"), "w", encoding="utf-8", newline="\n") as h:
        h.write("\n".join(["How %s came about" % (title or "world seed %d" % dj["start"]["seed"]), "The letters are the plates in history.svg and "
                           "plates.svg. A rule of thumb, not a simulation of the Earth.", ""] + out) + "\n")
    return out


# ------------------------------------------------------------------ check
FILES = ("drift.json", "history.svg", "plates.svg")


def bars(d, determinism=True):
    """Bars of a drifted world: (name, ok, detail)."""
    import shutil
    import tempfile
    if backward(d):
        return backward(d).bars(d, determinism)
    dj = G.load(d, "drift.json")
    s, end, nx, ny = dj["start"], dj["end"], dj["start"]["nx"], dj["start"]["ny"]
    n = nx * ny
    off, flow = off_balance(dj["ledger"]), dj["ledger"][-1]
    share = lambda k: 100.0 * flow[k] / max(1.0, dj["ledger"][0][1])        # noqa: E731
    out = [("drift: the crust balances at every step", off < 1e-6 and abs(sum(end["thick"]) - flow[1]) < 1e-3 * max(1.0, flow[1]),
            "%d steps, largest gap %.0e of the crust; arcs added %.1f%%, %.1f%% came in, %.1f%% worn off, %.1f%% sank, %.1f%% left the map" % (
                len(dj["ledger"]) - 1, off, share(2), share(3), share(4), share(6), share(5)))]
    moved = {}
    for c, (h, p) in enumerate(zip(end["home"], end["root"])):
        if h >= 0:
            by = moved.setdefault(p, {})
            key = (c % nx - h % nx, c // nx - h // nx)
            by[key] = by.get(key, 0) + 1
    bent = sum(sum(by.values()) - max(by.values()) for by in moved.values())
    out.append(("drift: every plate moved as one block, so its land keeps its shape", bent == 0,
                "%d plates, %d cells out of place" % (len(moved), bent)))
    M = dict(nx=nx, ny=ny, x=[c % nx * s["km"] for c in range(n)], y=[c // nx * s["km"] for c in range(n)])
    edges = P.edges_of(end["plate"], M)
    beside = {c for (a, b, _, _, _), kind in zip(edges, P.kinds_of(edges, end["velocity"])[0]) if kind == "divergent" for c in (a, b)}
    young = [end["age"][c] for c in beside if end["thick"][c] < LIGHT]
    rest = [end["age"][c] for c in range(n) if end["thick"][c] < LIGHT and c not in beside]
    name = "drift: sea floor is youngest where plates part"
    if len(young) < 10 or not s["steps"]:
        out.append((name, True, "n/a (no parting boundary in the sea)" if s["steps"] else "n/a (a run of 0 years)"))
    else:
        a, b = sum(young) / len(young), sum(rest) / max(1, len(rest))
        out.append((name, a < 0.5 * b, "%.0f million years beside the boundary, %.0f elsewhere" % (a, b)))
    name = "drift: the run made again gives the same files"
    if not determinism:
        return out + [(name, True, "skipped (--no-regen)")]
    import mpw_strip
    data = G.load(d, "import.json")
    tmp = tempfile.mkdtemp(prefix="mpw-drift-")
    try:
        z, again, stages = result(s, mpw_strip.FRAMES)
        again["from"] = dj["from"]
        G.dump(os.path.join(tmp, "drift.json"), again)
        mpw_strip.write(tmp, again, stages, data["title"] or "World seed %d" % s["seed"], z)
        diff = [] if z == data["z"] else ["heights"]
        for fn in FILES:
            with open(os.path.join(d, fn), "rb") as a, open(os.path.join(tmp, fn), "rb") as b:
                if a.read() != b.read():
                    diff.append(fn)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return out + [(name, not diff, "heights, %s" % ", ".join(FILES) if not diff else "differ: " + ", ".join(diff))]
