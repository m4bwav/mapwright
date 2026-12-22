"""mapwright plate drift: the plates of a world run forward in time (wishlist W13). Standard library only.

The crust lies on the cells of the world, and a plate moves as a rigid block by whole cells, so land keeps its shape.
  height     from the crust: it floats, so 6 km more of it stand 1 km higher (Airy); sea floor sinks as it ages
  part       land is stretched and sinks before it breaks; then new sea floor of age 0 fills the gap, shared out so that
             both sides grow alike
  go under   sea floor goes under land, and older sea floor under younger; volcanoes add crust behind the trench
  collide    the crust that overlaps is stacked beside the front, none is lost; above 70 km the belt grows wider, not
             higher. Two continents slow each other down and join once a third of the smaller one is used up
  wear       high ground sinks back towards a low plain
Rules of thumb with published numbers, not a simulation of the Earth. Plates shift and do not turn. The map is flat and has
an edge: what drifts over it is gone, and what comes in is sea, or the land at the edge running out.
"""
import math

import mpw_gen as G
import mpw_plates as P

VERSION = "drift-1"
SEA_T = 35.0            # km of crust that stands at sea level
RISE = 6.0              # km of crust for 1 km of height: densities 2750 and 3300 kg/m3
WET = 4.2               # the same under water
FULL = 70.0             # km: Tibet's crust; a thicker belt grows wider
LIGHT = 20.0            # km: crust from here on does not go under
SHELF_KM, SHELF_M = 250.0, -1000.0      # sea this near to land and no deeper is flooded land, not sea floor
OLD = 140.0             # million years: the oldest sea floor at the start
ARC = 1.0               # km3 of new crust for each km2 of sea floor that goes under; measured arcs give 0.5 to 1.5
ARC_KM, ARC_WIDE = 200.0, 70.0          # how far behind the trench, and how wide
ARC_FULL = 38.0         # km: crust of an island arc; from there on it grows wider
BELT_KM = 200.0         # half width of a young belt
STRETCH_KM = 130.0      # land this near to a crack is thinned by it ...
BREAK = 24.0            # km: ... until its crust is thinner than this and sea floor forms
GIVE = 0.35             # share of the smaller continent stacked up before the two are one
WEAR = 80.0             # million years for high ground to lose 63 percent of its height above ...
PLAIN = 0.3             # ... km, the height of a worn plain
KM_MY = 10.0            # 1 cm a year is 10 km in a million years
TOP_SPEED = 15.0        # cm a year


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


def disc(r):
    """[(dx, dy, distance)] of the cells within r cells, nearest first."""
    k = int(r)
    return sorted(((dx, dy, math.hypot(dx, dy)) for dx in range(-k, k + 1) for dy in range(-k, k + 1) if math.hypot(dx, dy) <= r),
                  key=lambda t: (t[2], t[1], t[0]))


class Run:
    """The state of the crust and the plates, and the step that moves them on. Distances in cells, times in million years."""

    def __init__(self, nx, ny, km, plate, thick, age, vel, seed):
        """km: width of a cell. vel: km per million years for each plate."""
        self.nx, self.ny, self.km, self.seed = nx, ny, km, seed
        n = nx * ny
        self.who, self.thick, self.age = list(plate), [float(v) for v in thick], [float(v) for v in age]
        self.home, self.root = list(range(n)), list(plate)          # the cell and the plate it started on; -1: made since
        self.fold, self.arc, self.when, self.pair = [0.0] * n, [0.0] * n, [-1.0] * n, [-1] * n
        self.vel = [[u / km, v / km] for u, v in vel]
        self.at, self.off = [[0.0, 0.0] for _ in vel], [(0, 0) for _ in vel]
        self.t = 0.0
        self.flow = dict(arcs=0.0, came=0.0, worn=0.0, left=0.0)
        self.first = sum(self.thick)
        self.ledger = []
        self.top, self.meet, self.events, self.boss = {}, {}, [], list(range(len(vel)))
        self.discs = {}
        self.book()

    # -------------------------------------------------------------- small helpers
    def book(self):
        f = self.flow
        self.ledger.append([round(self.t, 4), sum(self.thick), f["arcs"], f["came"], f["worn"], f["left"]])

    def off_balance(self):
        """Largest share of the crust that the flows do not explain, over all steps."""
        return max(abs(s - (self.first + a + c - w - l)) for _, s, a, c, w, l in self.ledger) / max(1.0, self.first)

    def near(self, c, r):
        """Cells within r of c, with their distance."""
        if r not in self.discs:
            self.discs[r] = disc(r)
        i, j, nx, ny = c % self.nx, c // self.nx, self.nx, self.ny
        for dx, dy, d in self.discs[r]:
            if 0 <= i + dx < nx and 0 <= j + dy < ny:
                yield c + dx + dy * nx, d

    def event(self, kind, p, q):
        """The number of the event of that kind between two plates; a new one when there is none yet."""
        key = (kind, min(p, q), max(p, q))
        if key not in self.meet:
            self.meet[key] = len(self.events)
            self.events.append(dict(kind=kind, plates=[key[1], key[2]], start=round(self.t, 2), end=round(self.t, 2), cells=0))
        e = self.meet[key]
        self.events[e]["end"] = round(self.t, 2)
        self.events[e]["cells"] += 1
        return e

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
        for p, (u, v) in enumerate(self.vel):
            a = self.at[p]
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
        self.fold, self.arc, self.when, self.pair = pick(self.fold, 0.0), pick(self.arc, 0.0), pick(self.when, -1.0), pick(self.pair, -1)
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
                    self.who[t], self.age[t] = p, min(OLD, age[c]) if T[c] < LIGHT else OLD
                    if T[c] >= LIGHT:               # land at the edge runs out over a few hundred km
                        ox, oy = i - self.off[p][0], j - self.off[p][1]
                        v = T[c] - self.km * 0.012 * (0.2 + 1.6 * G.vnoise(self.seed + 31, ox * self.km / 300.0, oy * self.km / 300.0))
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
                self.stretch(t)
                for o, _ in P.around(t, nx, ny):
                    q = self.who[o]
                    if q not in (p, -1):
                        self.event("part", p, q)
                        opened[(min(p, q), max(p, q))] = opened.get((min(p, q), max(p, q)), 0) + 1
                        break
            left = todo
        return opened

    def stretch(self, t):
        """A crack in thick crust is filled from both sides, which get thinner."""
        T, ring = self.thick, [o for o, _ in P.around(t, self.nx, self.ny) if self.who[o] >= 0 and o != t]
        if sum(T[o] >= LIGHT for o in ring) < 0.7 * len(ring) or sum(T[o] for o in ring) < BREAK * len(ring):
            return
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

    def sink(self, under, old, opened):
        """What becomes of the cells that lie below another: stacked up beside the front, or gone with an arc behind it."""
        who, T, _ = old
        hits = {}
        for t, low in under:
            p, q = self.who[t], who[low]
            if p == q:
                continue
            if T[low] >= LIGHT:
                e = self.event("collide", p, q)
                self.stack(t, T[low], e)
                key = (min(p, q), max(p, q))
                hits[key] = hits.get(key, 0) + 1
                continue
            e = self.event("under", p, q)
            self.events[e]["over"] = p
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
                if add > 0.02:
                    self.when[c], self.pair[c] = self.t, e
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
            if add > 0.02:
                self.when[c], self.pair[c] = self.t, e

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
        self.events.append(dict(kind="join", plates=[p, q], start=round(self.t, 2), end=round(self.t, 2), cells=0))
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
        form.append(f)
    sea = sorted(form)[int(len(form) * (0.66 - 0.06 * u(21)))]       # 34 to 40 percent of the map is land
    for x, y, f in zip(X, Y, form):
        f -= sea
        if f >= 0:
            z = 0.04 + 0.45 * min(1.0, f / 0.4) + 0.7 * max(-0.3, G.fbm(seed + 520, x, y, 0.009, 4)) * min(1.0, f / 0.1)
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
    under = set()
    for e in r.events:
        if e["kind"] == "under" and e["end"] > r.t - 3.0 and r.boss[e["plates"][0]] != r.boss[e["plates"][1]]:
            under.add((e["over"], [p for p in e["plates"] if p != e["over"]][0]))
    H, upl = [], []
    for c in range(n):
        v = z[c] + left[c] * (0.55 * ridge[c])
        if r.thick[c] >= LIGHT:                     # coasts and lowlands: a little of the noise every world has
            v += 0.22 * G.fbm(seed + 620, M["X"][c], M["Y"][c], 0.012, 4) * math.exp(-(z[c] / 0.8) ** 2) * (r.t > 0)
        elif any((r.who[o], r.who[c]) in under for o, _ in P.around(c, nx, ny)):
            v -= 2.2                                # a trench
        if z[c] >= 0:
            v = max(v, 0.01)
        H.append(v * 1000.0 / (G.ELEV_LAND if v >= 0 else G.ELEV_SEA))
        upl.append(min(0.9, left[c] / 5.0) if r.when[c] > r.t - 10.0 else 0.0)
    for part in P.pieces([h < 0 for h in H], nx, ny):       # a scrap of sea caught between continents silts up
        if len(part) < 0.0012 * n and all(0 < c % nx < nx - 1 and 0 < c // nx < ny - 1 for c in part):
            for c in part:
                H[c] = 0.01
    if steps:
        sea = [h < 0 for h in H]
        H = [h if s else max(1e-4, h) for h, s in zip(G.erode(H, upl, M, steps), sea)]
        silt(H, M, seed)
    return [round(h * (G.ELEV_LAND if h >= 0 else G.ELEV_SEA), 1) for h in H]
