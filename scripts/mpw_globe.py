"""mapwright way back on the globe: the lands of a map of the whole world put together again (wishlist W14). Standard library only.

The way is that of mpw_back, on a ball instead of a sheet. A land moves by a turn about a pole through the middle of the globe
(Euler), so it keeps its shape and its size wherever it goes, and none is cut by the edge of the map. Places are unit vectors
(x, y, z), z to the north; a motion is a rotation of nine numbers, row by row; distances are km on the ground.
"""
import heapq
import math

R = 6371.0
DEGREE = math.pi * R / 180.0                # km
STILL = (1.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 1.0)


# ------------------------------------------------------------------ places and rotations
def vec(lon, lat):
    """The place at a longitude and latitude in radians."""
    c = math.cos(lat)
    return c * math.cos(lon), c * math.sin(lon), math.sin(lat)


def lonlat(p):
    return math.atan2(p[1], p[0]), math.asin(max(-1.0, min(1.0, p[2])))


def dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def cross(a, b):
    return a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]


def unit(a):
    t = math.sqrt(dot(a, a))
    return (a[0] / t, a[1] / t, a[2] / t) if t else (0.0, 0.0, 0.0)


def far(a, b):
    """Km between two places."""
    return 2.0 * R * math.asin(min(1.0, 0.5 * math.sqrt((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2 + (a[2] - b[2]) ** 2)))


def toward(a, b):
    """The direction at a in which b lies: a unit vector along the ground."""
    t = dot(a, b)
    return unit((b[0] - t * a[0], b[1] - t * a[1], b[2] - t * a[2]))


def step(a, way, km):
    """The place km from a in a direction."""
    c, s = math.cos(km / R), math.sin(km / R)
    return a[0] * c + way[0] * s, a[1] * c + way[1] * s, a[2] * c + way[2] * s


def put(g, p):
    x, y, z = p
    return g[0] * x + g[1] * y + g[2] * z, g[3] * x + g[4] * y + g[5] * z, g[6] * x + g[7] * y + g[8] * z


def after(g, h):
    """First h, then g."""
    a, b, c, d, e, f, i, j, k = h
    return (g[0] * a + g[1] * d + g[2] * i, g[0] * b + g[1] * e + g[2] * j, g[0] * c + g[1] * f + g[2] * k,
            g[3] * a + g[4] * d + g[5] * i, g[3] * b + g[4] * e + g[5] * j, g[3] * c + g[4] * f + g[5] * k,
            g[6] * a + g[7] * d + g[8] * i, g[6] * b + g[7] * e + g[8] * j, g[6] * c + g[7] * f + g[8] * k)


def undo(g):
    return g[0], g[3], g[6], g[1], g[4], g[7], g[2], g[5], g[8]


def spin(p, t):
    """The turn by t about a pole p, anticlockwise seen from outside."""
    x, y, z = p
    c, s = math.cos(t), math.sin(t)
    u = 1.0 - c
    return (u * x * x + c, u * x * y - s * z, u * x * z + s * y, u * x * y + s * z, u * y * y + c, u * y * z - s * x,
            u * x * z - s * y, u * y * z + s * x, u * z * z + c)


def bring(p, q):
    """The shortest way from p to q, as a rotation."""
    n = cross(p, q)
    s, c = math.sqrt(dot(n, n)), dot(p, q)
    if s < 1e-12:
        return STILL if c > 0 else spin(unit(cross(p, (1.0, 0.0, 0.0) if abs(p[0]) < 0.9 else (0.0, 1.0, 0.0))), math.pi)
    return spin((n[0] / s, n[1] / s, n[2] / s), math.atan2(s, c))


def about(t, p, q):
    """Bring p to q on the shortest way and turn by t there."""
    return after(spin(q, t), bring(p, q))


def turned(g, p):
    """(t, q) of a motion seen from the place p: it goes to q, and turns by t on the way."""
    q = put(g, p)
    h = after(g, undo(bring(p, q)))             # what is left is a turn about q
    a = toward(q, (0.0, 0.0, 1.0) if abs(q[2]) < 0.9 else (1.0, 0.0, 0.0))
    b = put(h, a)
    return math.atan2(dot(q, cross(a, b)), dot(a, b)), q


def axis(g):
    """(pole, angle) of a rotation, the angle from 0 to pi."""
    v = (g[7] - g[5], g[2] - g[6], g[3] - g[1])
    s, c = 0.5 * math.sqrt(dot(v, v)), 0.5 * (g[0] + g[4] + g[8] - 1.0)
    if s < 1e-9:
        if c > 0:
            return (0.0, 0.0, 1.0), 0.0
        k = max(range(3), key=lambda i: g[4 * i])                                   # half a turn: a column of g + 1 is the pole
        return unit(tuple(g[3 * i + k] + (i == k) for i in range(3))), math.pi
    return unit(v), math.atan2(s, c)


def share(g, f):
    """The share f of a motion, gone evenly about its pole."""
    p, t = axis(g)
    return g if f >= 1.0 else spin(p, t * f)


def nearest(pairs, weights=None):
    """The rotation that brings the first places of the pairs as near as possible to the second (least squares; Davenport's
    way: the largest eigenvector of a matrix of four by four, found by Jacobi turns)."""
    B = [[0.0] * 3 for _ in range(3)]
    for k, (a, b) in enumerate(pairs):
        w = weights[k] if weights else 1.0
        for i in range(3):
            for j in range(3):
                B[i][j] += w * b[i] * a[j]
    t, z = B[0][0] + B[1][1] + B[2][2], (B[2][1] - B[1][2], B[0][2] - B[2][0], B[1][0] - B[0][1])
    K = [[t, *z]] + [[z[i]] + [B[i][j] + B[j][i] - (t if i == j else 0.0) for j in range(3)] for i in range(3)]
    V = [[float(i == j) for j in range(4)] for i in range(4)]
    for _ in range(30):
        if sum(K[i][j] ** 2 for i in range(4) for j in range(i)) < 1e-24 * (sum(K[i][i] ** 2 for i in range(4)) + 1e-300):
            break
        for p in range(3):
            for q in range(p + 1, 4):
                if abs(K[p][q]) < 1e-300:
                    continue
                h = 0.5 * math.atan2(2.0 * K[p][q], K[q][q] - K[p][p])
                c, s = math.cos(h), math.sin(h)
                for i in range(4):
                    a, b = K[i][p], K[i][q]
                    K[i][p], K[i][q] = c * a - s * b, s * a + c * b
                for i in range(4):
                    a, b = K[p][i], K[q][i]
                    K[p][i], K[q][i] = c * a - s * b, s * a + c * b
                for i in range(4):
                    a, b = V[i][p], V[i][q]
                    V[i][p], V[i][q] = c * a - s * b, s * a + c * b
    k = max(range(4), key=lambda i: K[i][i])
    w, x, y, z = (V[i][k] for i in range(4))
    return (1 - 2 * (y * y + z * z), 2 * (x * y - w * z), 2 * (x * z + w * y), 2 * (x * y + w * z), 1 - 2 * (x * x + z * z),
            2 * (y * z - w * x), 2 * (x * z - w * y), 2 * (y * z + w * x), 1 - 2 * (x * x + y * y))


# ------------------------------------------------------------------ cells of the same size all over the globe
class Rings:
    """The globe in rings of latitude, each cut into cells of about the same size."""

    def __init__(self, degrees):
        self.rows = max(12, int(round(180.0 / degrees)))
        self.high = math.pi / self.rows                 # of a ring, in radians
        self.km = self.high * R
        self.count, self.first, self.places = [], [], []
        for j in range(self.rows):
            lat = 0.5 * math.pi - (j + 0.5) * self.high
            n = max(3, int(round(2.0 * math.pi * math.cos(lat) / self.high)))
            self.count.append(n)
            self.first.append(len(self.places))
            self.places += [vec((i + 0.5) * 2.0 * math.pi / n, lat) for i in range(n)]
        self.first.append(len(self.places))
        self.n = len(self.places)
        self.beside = [[] for _ in range(self.n)]       # for each cell [(cell, km from middle to middle, km of common edge, direction)]
        for j, n in enumerate(self.count):
            o, tall = self.first[j], self.km
            for i in range(n):
                a, b = o + i, o + (i + 1) % n
                p, q = self.places[a], self.places[b]
                d = far(p, q)
                self.beside[a].append((b, d, tall, toward(p, q)))
                self.beside[b].append((a, d, tall, toward(q, p)))
            if j + 1 < self.rows:
                m, u = self.count[j + 1], self.first[j + 1]
                edge = 2.0 * math.pi * math.cos(0.5 * math.pi - (j + 1) * self.high) * R          # the whole circle between the two rings
                i = k = 0
                while i < n and k < m:
                    lo, hi = max(i / n, k / m), min((i + 1) / n, (k + 1) / m)
                    if hi - lo > 1e-9:
                        a, b = o + i, u + k
                        p, q = self.places[a], self.places[b]
                        d = far(p, q)
                        self.beside[a].append((b, d, (hi - lo) * edge, toward(p, q)))
                        self.beside[b].append((a, d, (hi - lo) * edge, toward(q, p)))
                    if (i + 1) * m <= (k + 1) * n:
                        i += 1
                    else:
                        k += 1

    def at(self, p):
        """The cell of a place."""
        j = min(self.rows - 1, int(math.acos(max(-1.0, min(1.0, p[2]))) / self.high))
        n = self.count[j]
        return self.first[j] + int(math.atan2(p[1], p[0]) % (2.0 * math.pi) / (2.0 * math.pi) * n) % n

    def around(self, c):
        """The cells beside a cell, with their distance in cells."""
        for e in self.beside[c]:
            yield e[0], e[1] / self.km

    def spread(self, start):
        """(km to the nearest start cell, that cell)."""
        dist, near, q = [1e9] * self.n, [-1] * self.n, [(0.0, c) for c in start]
        for c in start:
            dist[c], near[c] = 0.0, c
        heapq.heapify(q)
        beside = self.beside
        while q:
            d, c = heapq.heappop(q)
            if d > dist[c]:
                continue
            for o, k, _, _ in beside[c]:
                e = d + k
                if e < dist[o] - 1e-9:
                    dist[o], near[o] = e, near[c]
                    heapq.heappush(q, (e, o))
        P = self.places
        for c, k in enumerate(near):                    # straight to that cell, not along the rings
            if k >= 0:
                dist[c] = far(P[c], P[k])
        return dist, near

    def parts(self, on):
        """Connected parts of the cells that are set."""
        out, seen = [], [False] * self.n
        for s in range(self.n):
            if on[s] and not seen[s]:
                part, seen[s] = [s], True
                for c in part:
                    for o, _, _, _ in self.beside[c]:
                        if on[o] and not seen[o]:
                            seen[o] = True
                            part.append(o)
                out.append(part)
        return out


# ------------------------------------------------------------------ the shape of a land
NEAR_KM = 900.0         # directions to a coast are known this near to it
THICK_KM = 1000.0       # no land counts as thicker than this
BAY_KM, HORN_KM = 150.0, 150.0      # the main line of a coast: bays and straits narrower than twice the first are filled, horns and
#                                     islands narrower than twice the second are left out


def core(cells, S, bay=BAY_KM, horn=HORN_KM):
    """The cells of a land without its small bays, straits, horns and islands. A land that is narrow everywhere keeps its horns."""
    def wider(on, km):                          # what lies within so many km of the cells that are set
        return [v <= km for v in S.spread([c for c in range(S.n) if on[c]])[0]]

    def less(on, km):
        return [v > km for v in S.spread([c for c in range(S.n) if not on[c]])[0]]
    on = [False] * S.n
    for c in cells:
        on[c] = True
    full = less(wider(on, bay), bay) if bay else on
    slim = less(full, horn) if horn else full
    if sum(slim) < 0.2 * len(cells):
        return full
    return [a and b for a, b in zip(wider(slim, horn), full)] if horn else full


class Land:
    """One piece: its cells, its coast as places with outward directions, and how far every place is from that coast."""

    def __init__(self, k, lab, z, S, steep, cut=False, main=False):
        self.k, self.S = k, S
        self.cells = [c for c, v in enumerate(lab) if v == k]
        inside = core(self.cells, S) if main else [v == k for v in lab]
        solid = [c for c in range(S.n) if inside[c]]
        out, _ = S.spread(solid)
        inn, _ = S.spread([c for c in range(S.n) if not inside[c]])
        self.d = d = [a - 0.5 * S.km if a > 0 else 0.5 * S.km - b for a, b in zip(out, inn)]
        soft = d
        for _ in range(2):
            soft = [(v + sum(soft[e[0]] for e in S.beside[c])) / (1 + len(S.beside[c])) if abs(v) < NEAR_KM + 2 * S.km else v for c, v in enumerate(soft)]
        self.side = [None] * S.n                        # the direction away from the land
        for c, v in enumerate(d):
            if abs(v) <= NEAR_KM:
                x = y = w = 0.0
                for o, far_, edge, way in S.beside[c]:
                    t = (soft[o] - soft[c]) / far_ * edge
                    x, y, w = x + t * way[0], y + t * way[1], w + t * way[2]
                self.side[c] = unit((x, y, w))
        self.coast, self.border, spot = [], [], []      # (place, direction, km of coast, weight, half the land behind it in km):
        #                                                 x, y, z, u, v, w, run, weight, thick
        for c in solid:
            for o, far_, edge, way in S.beside[c]:
                if inside[o]:
                    continue
                a, b = self.side[c] or way, self.side[o] or way
                n = unit((a[0] + b[0], a[1] + b[1], a[2] + b[2]))
                run = max(0.0, dot(n, way)) * edge
                if run <= 0:
                    continue
                p, q = S.places[c], S.places[o]
                m = unit((p[0] + q[0], p[1] + q[1], p[2] + q[2]))
                t = dot(n, m)
                n = unit((n[0] - t * m[0], n[1] - t * m[1], n[2] - t * m[2]))
                if lab[o] >= 0 and lab[o] != k:         # where two pieces hang together there is no coast
                    if cut:
                        self.border.append((*m, *n, run, 0.0, 0.0))
                    continue
                high, back, i = 0.0, (-n[0], -n[1], -n[2]), 0
                while i < THICK_KM / S.km:              # the highest ground within 200 km behind the coast, and the next coast
                    e = S.at(step(p, back, i * S.km))
                    if inside[e] and i * S.km < 200.0 + 2 * S.km:
                        high = max(high, z[e])
                    if not inside[e] and i:
                        break
                    i += 1
                self.coast.append((*m, *n, run, 1.0 - steep * min(1.0, max(0.0, (high - 800.0) / 1200.0)), 0.5 * i * S.km))
                spot.append(c)
        self.length = sum(p[6] for p in self.coast)
        self.area = len(self.cells) * S.km ** 2
        self.mid = unit(tuple(sum(S.places[c][i] for c in self.cells) for i in range(3)))
        weight = {}
        for c, p in zip(spot, self.coast):
            weight[c] = max(weight.get(c, 0.0), p[7])
        _, near = S.spread(sorted(weight)) if weight else (None, [-1] * S.n)
        self.w = [weight.get(c, 1.0) for c in near]

    def at(self, p):
        """(km from the coast, less than 0 inside; the nearest cell) at a place."""
        S, d = self.S, self.d
        t = math.acos(max(-1.0, min(1.0, p[2]))) / S.high - 0.5
        a = math.atan2(p[1], p[0]) / (2.0 * math.pi) % 1.0
        j = max(0, min(S.rows - 2, int(t)))
        f = max(0.0, min(1.0, t - j))
        n, m = S.count[j], S.count[j + 1]
        u, v = a * n - 0.5, a * m - 0.5
        i, k = math.floor(u), math.floor(v)
        u, v, o, e = u - i, v - k, S.first[j], S.first[j + 1]
        A, B, C, D = o + i % n, o + (i + 1) % n, e + k % m, e + (k + 1) % m
        return ((d[A] * (1 - u) + d[B] * u) * (1 - f) + (d[C] * (1 - v) + d[D] * v) * f,
                (D if v > 0.5 else C) if f > 0.5 else (B if u > 0.5 else A))


# ------------------------------------------------------------------ the fit of two lands
MISS = 1.0              # how much coasts that face each other but stay apart count against a fit
TODAY = 0.5             # the cosine of the angle at which two coasts still face each other across the sea of today


def contact(A, coast, g, gap, tol, over):
    """Km of coast that lie beside land A when moved by g, at the distance gap (give or take tol) and facing it. Land over land
    counts against it, and so do coasts that face each other but stay apart: two coasts laid together by chance must come out
    below nothing, or many short touches beat one true fit."""
    S, d, side, W, miss = A.S, A.d, A.side, A.w, MISS
    count, first, rows, high, last = S.count, S.first, S.rows - 2, S.high, NEAR_KM if miss else 2.5 * tol + gap
    a, b, c, e, f, h, i, j, k = g
    acos, atan2, exp, turn, tot = math.acos, math.atan2, math.exp, 1.0 / (2.0 * math.pi), 0.0
    for x, y, z, u, v, w, run, much, thick in coast:
        Z = i * x + j * y + k * z
        t = acos(Z if -1.0 < Z < 1.0 else 1.0 if Z > 0 else -1.0) / high - 0.5
        p = int(t) if t > 0 else 0
        if p > rows:
            p = rows
        q = atan2(e * x + f * y + h * z, a * x + b * y + c * z) * turn % 1.0
        n, m = count[p], count[p + 1]
        s, r = q * n - 0.5, q * m - 0.5
        A0, C0 = int(s) if s > 0 else -1, int(r) if r > 0 else -1
        s, r, o = s - A0, r - C0, first[p]
        t -= p
        t = 0.0 if t < 0 else 1.0 if t > 1 else t
        near = o + (A0 if A0 >= 0 else n - 1)
        if d[near] > last + 150.0:
            continue
        N = first[p + 1]
        B0, D0 = o + (A0 + 1 if A0 + 1 < n else 0), N + (C0 + 1 if C0 + 1 < m else 0)
        C0 = N + (C0 if C0 >= 0 else m - 1)
        D = (d[near] * (1 - s) + d[B0] * s) * (1 - t) + (d[C0] * (1 - r) + d[D0] * r) * t
        if D > last:
            continue
        if D < -0.25 * tol:                     # land over land, by its area
            tot -= run * min(3.0, -D / tol, thick / tol) * over
        else:
            o = (D0 if r > 0.5 else C0) if t > 0.5 else (B0 if s > 0.5 else near)
            n = side[o]
            if n:
                face = -(n[0] * (a * u + b * v + c * w) + n[1] * (e * u + f * v + h * w) + n[2] * (i * u + j * v + k * w))
                if face > 0:
                    q = (D - gap) / tol
                    if q < 2.5:
                        t = run * much * W[o] * face * exp(-q * q)
                        if TODAY:               # torn coasts go on facing each other across the sea that opened between them
                            X, Y = a * x + b * y + c * z, e * x + f * y + h * z
                            s = x * X + y * Y + z * Z
                            s = 0.05 + (1.0 - s * s if s * s < 1.0 else 0.0) ** 0.5
                            r = (min(n[0] * x + n[1] * y + n[2] * z, u * X + v * Y + w * Z) + 0.05) / s
                            t *= 0.0 if r < 0 else r / TODAY if r < TODAY else 1.0
                        tot += t
                    if q > 1.5:
                        tot -= run * face * miss * (0.5 * q - 0.75 if q < 3.5 else 1.0)
    return tot


TURN = 70.0             # most degrees a land may turn against another; North America came 59 degrees round Africa
WAY_KM = 6000.0         # a way this long halves the worth of a fit; the continents of the Earth have come 4,500 to 6,400


FEW = (50, 160)         # points of a coast in the two stages of the search
FIRST = 60              # so many places of two lands climb in the first stage
LEVEL = 1
TURNS = (0.0, 0.2, -0.2)
FACE, FACE_COS, CLEAR, WIDE = 1, 0.2, 1, 1.5


def sample(coast, k):
    """About k points that stand for the whole of a coast."""
    some = coast[::max(1, len(coast) // k)]
    part = sum(p[6] for p in coast) / (sum(p[6] for p in some) or 1.0)
    return [p[:6] + (p[6] * part,) + p[7:] for p in some]


def thin(coast, km):
    """Points of a coast no closer than so many km to each other."""
    out, near = [], (km / R) ** 2
    for p in coast:
        if all((p[0] - q[0]) ** 2 + (p[1] - q[1]) ** 2 + (p[2] - q[2]) ** 2 > near for q in out):
            out.append(p)
    return out


class Globe:
    """Lands on a globe: what mpw_back.assemble has to know about how they lie and move."""

    still, after, undo, mend = STILL, staticmethod(after), staticmethod(undo), True

    def __init__(self, shapes, land, S, gap, tol, over, easy):
        self.shapes, self.land, self.S, self.sp, self.gap, self.tol, self.over, self.easy = shapes, land, S, S.km, gap, tol, over, easy
        self.few = [[sample(p.coast + p.border, k) for p in shapes] for k in FEW + (100000,)]

    def liking(self, v, g, i, j):
        """The worth of a fit: a turn or a long way makes it less likely."""
        if v <= 0:
            return v
        a, b = self.shapes[i].mid, self.shapes[j].mid
        t, q = turned(g, b)
        way = 0.5 * (far(q, b) + far(put(undo(g), a), a))
        return v / (1.0 + (math.degrees(t) / self.easy) ** 2) / (1.0 + (way / WAY_KM) ** 2)

    def worth(self, i, j, g, fine=True, held=()):
        """How well land j lies beside land i when moved by g, by all the points of both coasts or by a few. held: borders that
        count when they stay together."""
        few = self.few[2 if fine else LEVEL]
        v = 0.5 * (contact(self.shapes[i], few[j], g, self.gap, self.tol, self.over) + contact(self.shapes[j], few[i], undo(g), self.gap, self.tol, self.over))
        for p in held:
            v += self.sp * math.exp(-(far(put(g, p), p) / self.tol) ** 2)
        return self.liking(v, g, i, j)

    def clear(self, a, b):
        """Whether only sea lies between two coasts."""
        S, land, d = self.S, self.land, far(a, b)
        way, k = toward(a, b), int(d / S.km / 1.5)
        for q in range(1, k):
            f = d * q / k
            if 1.6 * S.km < f < d - 1.6 * S.km and land[S.at(step(a, way, f))]:
                return False
        return True

    def fits(self, i, j, most, bar=None):
        """The best ways to lay land j against land i: [(score, motion of j)], the best first. bar: motions that do not count, nor
        those that slide into one. Every place of one coast is tried on every place of the other that it faces; the best of them
        climb a little with few points of the coasts, and the best of those to the end with more."""
        A, B, sp, gap, tol = self.shapes[i], self.shapes[j], self.sp, self.gap, self.tol
        apart = max(2.0 * sp, (A.length + B.length) / 150.0)
        ends, out = [], []                              # the frame of a coast of i: a place a gap away from it, looking at it
        for x, y, z, u, v, w, *_ in thin(A.coast, apart):
            p, n = (x, y, z), (u, v, w)
            c, s = math.cos(gap / R), math.sin(gap / R)
            q, m = step(p, n, gap), (s * x - c * u, s * y - c * v, s * z - c * w)
            ends.append((p, n, q, m, cross(q, m)))
        few = self.few[0][j]
        for x, y, z, u, v, w, *_ in thin(B.coast, apart):
            b, n = (x, y, z), (u, v, w)
            k = cross(b, n)
            for p, m, q, e, f in ends:
                if FACE and (dot(n, toward(b, p)) < FACE_COS or dot(m, toward(p, b)) < FACE_COS):
                    continue                            # they do not face each other
                h = tuple(q[r] * b[t] + e[r] * n[t] + f[r] * k[t] for r in range(3) for t in range(3))
                if CLEAR and not self.clear(b, p):
                    continue
                for turn in TURNS:
                    g = after(spin(q, turn), h) if turn else h
                    if abs(math.degrees(turned(g, B.mid)[0])) > TURN or bar and bar(g):
                        continue
                    out.append((self.liking(contact(A, few, g, gap, WIDE * tol, self.over), g, i, j), g))
        for size, count, turn, move, end in ((0, FIRST, 0.1, 2.0 * sp, 0.8 * sp), (1, 3 * most if bar else most, 0.05, sp, 0.2 * sp)):
            out.sort(key=lambda e: (-e[0], e[1]))
            keep, done, ca, cb = [], [], self.few[size][i], self.few[size][j]
            for v, g in out:
                t, q = turned(g, B.mid)
                if all(far(q, o) > 3 * sp or abs(t - s) > 0.12 for _, s, o in keep):
                    keep.append((g, t, q))
                    if len(keep) >= count:
                        break
            for g, _, _ in keep:
                worth = lambda h: self.liking(0.5 * (contact(A, cb, h, gap, tol, self.over) + contact(B, ca, undo(h), gap, tol, self.over)), h, i, j)      # noqa: E731
                best, a, m = worth(g), turn, move
                while m > end:
                    for h in self.beside(j, g, a, m):
                        v = worth(h)
                        if v > best + 1e-9 and abs(math.degrees(turned(h, B.mid)[0])) <= TURN:
                            best, g = v, h
                            break
                    else:
                        a, m = a / 2, m / 2
                if not (bar and bar(g)):
                    done.append((best, g))
            out = done
        return sorted(out, key=lambda e: (-e[0], e[1]))[:most]

    def alike(self, i, j, g, h, other=0.6, spun=40.0):
        """Whether land j lies to land i by the motion h much as by g: the smaller of the two not clearly elsewhere, nor turned."""
        if self.shapes[i].area < self.shapes[j].area:
            j, g, h = i, undo(g), undo(h)
        p = self.shapes[j]
        return far(put(g, p.mid), put(h, p.mid)) <= other * math.sqrt(p.area) and abs(math.degrees(turned(after(undo(h), g), p.mid)[0])) <= spun

    def other(self, k, g, h):
        """Whether two places of land k are different ones."""
        p = self.shapes[k].mid
        return far(put(g, p), put(h, p)) > 3 * self.sp or abs(turned(after(undo(h), g), p)[0]) > 0.1

    def key(self, g):
        return tuple(round(v, 8) for v in g)

    def slide(self, at):
        """The nearest land that lies nowhere yet goes to the others: (which, its motion)."""
        placed = [(self.shapes[i], at[i]) for i in sorted(at)]
        mid = unit(tuple(sum(p.area * put(g, p.mid)[r] for p, g in placed) for r in range(3)))
        j = min((j for j in range(len(self.shapes)) if j not in at), key=lambda j: (far(mid, self.shapes[j].mid), j))
        p, way, back = self.shapes[j], 0.0, [(q, undo(g)) for q, g in placed]
        total, pole = far(p.mid, mid), unit(cross(p.mid, mid))
        while way < total:
            g = spin(pole, way / R)
            d = min(q.at(put(h, put(g, c[:3])))[0] for c in p.coast[::2] for q, h in back)
            if d <= self.gap:
                break
            way += max(0.25 * self.sp, 0.5 * (d - self.gap))
        return j, spin(pole, way / R)

    def beside(self, k, g, turn, move):
        """Six motions of land k that differ a little from g."""
        p = self.shapes[k].mid
        t, q = turned(g, p)
        e = toward(q, (0.0, 0.0, 1.0) if abs(q[2]) < 0.9 else (1.0, 0.0, 0.0))
        f = cross(q, e)
        for a, way, km in ((turn, e, 0.0), (-turn, e, 0.0), (0.0, e, move), (0.0, e, -move), (0.0, f, move), (0.0, f, -move)):
            yield about(t + a, p, step(q, way, km))
