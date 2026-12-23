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
SPAN, ROUND = 120.0, (345.0, 375.0)         # degrees of latitude and of longitude that a map of the whole globe holds


def whole(frame, band):
    """Whether a map holds the whole globe: 360 degrees round, as far as its shape and its latitudes say."""
    high = abs(band[0] - band[1])
    return high >= SPAN and ROUND[0] <= high * frame[0] / frame[1] <= ROUND[1]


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

    def way(self, a, b):
        """The cells that the shortest way between two cells goes over, with no gap at a corner."""
        p, q, out = self.places[a], self.places[b], [a]
        if a != b:
            d, u = far(p, q), toward(p, q)
            n = max(1, int(8 * d / self.km))
            for c in [self.at(step(p, u, d * k / n)) for k in range(1, n)] + [b]:
                if c != out[-1]:
                    mine, its = ({e[0] for e in self.beside[v]} for v in (out[-1], c))
                    out += [] if c in mine else sorted(mine & its)
                    out.append(c)
        return out

    def spread(self, start, most=1e8):
        """(km to the nearest start cell, that cell). Cells much farther than `most` stay at 1e9 with no cell."""
        dist, near, beside, most = [1e9] * self.n, [-1] * self.n, self.beside, 1.1 * most
        for c in start:
            dist[c], near[c] = 0.0, c
        q = [(0.0, c) for c in start if any(dist[e[0]] for e in beside[c])]         # only the rim of the start can spread
        heapq.heapify(q)
        while q:
            d, c = heapq.heappop(q)
            if d > dist[c]:
                continue
            for o, k, _, _ in beside[c]:
                e = d + k
                if e < dist[o] - 1e-9 and e <= most:
                    dist[o], near[o] = e, near[c]
                    heapq.heappush(q, (e, o))
        P = self.places
        for c, k in enumerate(near):                    # straight to that cell, not along the rings
            if k >= 0 and k != c:
                dist[c] = far(P[c], P[k])
        return dist, near

    def value(self, d, p):
        """The value of a field (one number for each cell) at a place, between the four cells around it."""
        t = math.acos(max(-1.0, min(1.0, p[2]))) / self.high - 0.5
        a = math.atan2(p[1], p[0]) / (2.0 * math.pi) % 1.0
        j = max(0, min(self.rows - 2, int(t)))
        f = max(0.0, min(1.0, t - j))
        n, m, o, e = self.count[j], self.count[j + 1], self.first[j], self.first[j + 1]
        u, v = a * n - 0.5, a * m - 0.5
        i, k = math.floor(u), math.floor(v)
        u, v = u - i, v - k
        return (d[o + i % n] * (1 - u) + d[o + (i + 1) % n] * u) * (1 - f) + (d[e + k % m] * (1 - v) + d[e + (k + 1) % m] * v) * f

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
BAY_KM, HORN_KM = 100.0, 200.0      # the main line of a coast: bays and straits narrower than twice the first are filled, horns and
#                                     islands narrower than twice the second are left out


def core(cells, S, bay=BAY_KM, horn=HORN_KM):
    """The cells of a land without its small bays, straits, horns and islands. A land that is narrow everywhere keeps its horns."""
    def wider(on, km):                          # what lies within so many km of the cells that are set
        return [v <= km for v in S.spread([c for c in range(S.n) if on[c]], km)[0]]

    def less(on, km):
        return [v > km for v in S.spread([c for c in range(S.n) if not on[c]], km)[0]]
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
        out, _ = S.spread(solid, NEAR_KM + 4 * S.km)
        inn, _ = S.spread([c for c in range(S.n) if not inside[c]], NEAR_KM)
        self.d = d = [a - 0.5 * S.km if a > 0 else 0.5 * S.km - min(b, NEAR_KM) for a, b in zip(out, inn)]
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
        self.radius = max(far(self.mid, p[:3]) for p in self.coast) if self.coast else 0.0
        self.brink = math.cos(min(math.pi, (self.radius + NEAR_KM) / R))
        weight = {}
        for c, p in zip(spot, self.coast):
            weight[c] = max(weight.get(c, 0.0), p[7])
        _, near = S.spread(sorted(weight), NEAR_KM) if weight else (None, [-1] * S.n)
        self.w = [weight.get(c, 1.0) for c in near]

    def at(self, p):
        """Km from the coast at a place, less than 0 inside. Far out it is only roughly right."""
        v = self.S.value(self.d, p)
        return v if v < 1e6 else max(NEAR_KM, far(p, self.mid) - self.radius)


# ------------------------------------------------------------------ the fit of two lands
OVER = 0.5              # how much land over land counts against a fit
MISS = 1.0              # how much coasts that face each other but stay apart count against a fit
EASY = 60.0             # degrees of turn that halve the worth of a fit
TURN = 70.0             # most degrees a land may turn against another; North America came 59 degrees round Africa
WAY_KM = 12000.0        # a way this long halves the worth of a fit; the continents of the Earth have come 4,500 to 6,400
FEW = (80, 160, 160, 10 ** 6)   # points of a coast at the four levels of the search
WIDE = (1.5, 2.0, 1.0, 1.0)     # and how much more than the tolerance passes: a right place that is a little off must not look wrong
FIRST = 60              # so many places of two lands climb in the first stage
TURNS = (0.0, 0.2, -0.2)


def contact(A, coast, g, gap, tol):
    """Km of coast that lie beside land A when moved by g, at the distance gap (give or take tol) and facing it. Land over land
    counts against it, and so do coasts that face each other but stay apart: two coasts laid together by chance must come out
    below nothing, or many short touches beat one true fit."""
    S, d, side, W, over, miss = A.S, A.d, A.side, A.w, OVER, MISS
    count, first, rows, high = S.count, S.first, S.rows - 2, S.high
    a, b, c, e, f, h, i, j, k = g
    acos, atan2, exp, turn, tot, brink, edge = math.acos, math.atan2, math.exp, 1.0 / (2.0 * math.pi), 0.0, A.brink, -0.25 * tol
    p, q, r = A.mid                             # the middle of A as the coast sees it: most of a coast is too far away
    mx, my, mz = a * p + e * q + i * r, b * p + f * q + j * r, c * p + h * q + k * r
    for x, y, z, u, v, w, run, much, thick in coast:
        if x * mx + y * my + z * mz < brink:
            continue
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
        if d[near] > NEAR_KM + 150.0:
            continue
        N = first[p + 1]
        B0, D0 = o + (A0 + 1 if A0 + 1 < n else 0), N + (C0 + 1 if C0 + 1 < m else 0)
        C0 = N + (C0 if C0 >= 0 else m - 1)
        D = (d[near] * (1 - s) + d[B0] * s) * (1 - t) + (d[C0] * (1 - r) + d[D0] * r) * t
        if D > NEAR_KM:
            continue
        if D < edge:                            # land over land, by its area
            tot -= run * min(3.0, -D / tol, thick / tol) * over
            continue
        o = (D0 if r > 0.5 else C0) if t > 0.5 else (B0 if s > 0.5 else near)
        n = side[o]
        if n:
            face = -(n[0] * (a * u + b * v + c * w) + n[1] * (e * u + f * v + h * w) + n[2] * (i * u + j * v + k * w))
            if face > 0:
                q = (D - gap) / tol
                if q < 2.5:
                    tot += run * much * W[o] * face * exp(-q * q)
                if q > 1.5:
                    tot -= run * face * miss * (0.5 * q - 0.75 if q < 3.5 else 1.0)
    return tot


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


# ------------------------------------------------------------------ how all of them lay
MOST = 8                # ways to lay two lands together that are kept
BEAM = 8                # arrangements kept at each step of the search
UNITE = 5               # ways to lay two groups together that settle
PIN, PIN_KM = 15000.0, 400.0    # what it is worth when two places come to lie side by side as asked, in km of coast: more than any fit by
#                                 chance; so many km apart still count in full, and twice as many half


class Globe:
    """Lands on a globe and how well they lie together. pins: [(land, place, other land, its place)] that lay side by side. likely:
    {(i, j): how much more a fit of these two counts}. hold: {(i, j): [places]} where two pieces hang together and count so."""

    still, after, undo = STILL, staticmethod(after), staticmethod(undo)

    def __init__(self, shapes, land, S, gap, tol, pins=(), likely=None, hold=None):
        self.shapes, self.land, self.S, self.gap, self.tol = shapes, land, S, gap, tol
        self.pins, self.likely, self.hold, self.barred = {}, likely or {}, hold or {}, {}
        for i, p, j, q in pins:
            self.pins.setdefault((min(i, j), max(i, j)), []).append((p, q) if i < j else (q, p))
        self.few = [[sample(p.coast + p.border, k) for p in shapes] for k in FEW]
        self.known = {}

    def liking(self, v, g, i, j):
        """The worth of a fit: a turn or a long way makes it less likely."""
        if v <= 0:
            return v
        a, b = self.shapes[i].mid, self.shapes[j].mid
        t, q = turned(g, b)
        way = 0.5 * (far(q, b) + far(put(undo(g), a), a))
        return v * self.likely.get((i, j), 1.0) / (1.0 + (math.degrees(t) / EASY) ** 2) / (1.0 + (way / WAY_KM) ** 2)

    def asked(self, i, j, g):
        """What it is worth how near the places that lay side by side come."""
        return sum(PIN / (1.0 + (max(0.0, far(p, put(g, q)) - PIN_KM) / PIN_KM) ** 2) for p, q in self.pins.get((i, j), ()))

    def worth(self, i, j, g, fine=3):
        """How well land j lies beside land i (i < j) when moved by g. fine: 3 for all points of the coasts, 0 to 2 for few."""
        A, B, few, tol = self.shapes[i], self.shapes[j], self.few[fine], self.tol * WIDE[fine]
        v, away = 0.0, far(A.mid, put(g, B.mid)) - A.radius - B.radius
        if away < NEAR_KM:
            v = 0.5 * (contact(A, few[j], g, self.gap, tol) + contact(B, few[i], undo(g), self.gap, tol))
            for p in self.hold.get((i, j), ()):
                v += self.S.km * math.exp(-(far(put(g, p), p) / self.tol) ** 2)
            v = self.liking(v, g, i, j)
        v += self.asked(i, j, g)
        if self.barred and any(self.alike(i, j, h, g) for h in self.barred.get((i, j), ())):
            return -1e9
        return v

    def beside(self, p, g, turn, move):
        """Six motions that differ a little from g, for lands about the place p."""
        t, q = turned(g, p)
        e = toward(q, (0.0, 0.0, 1.0) if abs(q[2]) < 0.9 else (1.0, 0.0, 0.0))
        f = cross(q, e)
        for a, way, km in ((turn, e, 0.0), (-turn, e, 0.0), (0.0, e, move), (0.0, e, -move), (0.0, f, move), (0.0, f, -move)):
            yield about(t + a, p, step(q, way, km))

    def climb(self, worth, p, g, turn, move, end):
        """(worth, motion) at the top of the hill that g lies on. p: the middle of what moves."""
        best = worth(g)
        while move > end:
            for h in self.beside(p, g, turn, move):
                v = worth(h)
                if v > best + 1e-9:
                    best, g = v, h
                    break
            else:
                turn, move = turn / 2, move / 2
        return best, g

    def starts(self, i, j):
        """Motions of land j that lay a place of its coast beside one of land i that it faces today, or beside the pinned one."""
        A, B, gap, pins = self.shapes[i], self.shapes[j], self.gap, self.pins.get((i, j), ())
        apart = max(2.0 * self.S.km, (A.length + B.length) / 150.0)
        sa, sb, turns = thin(A.coast, apart), thin(B.coast, apart), TURNS
        if pins:
            by = lambda coast, q: sorted(coast, key=lambda e: far(e[:3], q))[:6]        # noqa: E731
            sa, sb, turns = [e for p, _ in pins for e in by(sa, p)], [e for _, q in pins for e in by(sb, q)], [0.2 * k for k in range(-6, 7)]
        c, s = math.cos(gap / R), math.sin(gap / R)
        for x, y, z, u, v, w, *_ in sa:                 # the frame of a coast of i: a place a gap away from it, looking at it
            p, n = (x, y, z), (u, v, w)
            q, m = step(p, n, gap), (s * x - c * u, s * y - c * v, s * z - c * w)
            f = cross(q, m)
            for x, y, z, u, v, w, *_ in sb:
                b, k = (x, y, z), (u, v, w)
                if not pins and (dot(k, toward(b, p)) < 0.2 or dot(n, toward(p, b)) < 0.2):
                    continue                            # they do not face each other
                e = cross(b, k)
                h = tuple(q[r] * b[t] + m[r] * k[t] + f[r] * e[t] for r in range(3) for t in range(3))
                for turn in turns:
                    yield after(spin(q, turn), h) if turn else h

    def fits(self, i, j):
        """The best ways to lay land j against land i: [(worth, motion of j)], the best first. All starts are weighed with few points of
        one coast, the best of them climb a little with few points of both, and the best of those to the end with more."""
        A, mid, tol, sp, bar = self.shapes[i], self.shapes[j].mid, self.tol, self.S.km, self.barred.get((i, j), ())
        level = lambda g: abs(math.degrees(turned(g, mid)[0])) <= TURN or bool(self.pins.get((i, j)))      # noqa: E731
        few, out = self.few[0][j], []
        for g in self.starts(i, j):
            if level(g) and not any(self.alike(i, j, h, g) for h in bar):
                v = self.liking(contact(A, few, g, self.gap, WIDE[0] * tol), g, i, j)
                out.append((v + self.asked(i, j, g), g))
        for fine, count, turn, move, end in ((0, FIRST, 0.1, 2.0 * sp, 0.8 * sp), (2, (3 if bar else 1) * MOST, 0.05, sp, 0.2 * sp)):
            out = [self.climb(lambda h: self.worth(i, j, h, fine) if level(h) else -1e9, mid, g, turn, move, end) for _, g in self.unlike(j, out, count)]      # noqa: B023
        return [e for e in self.unlike(j, out, MOST) if e[0] > -1e8]

    def unlike(self, j, some, most):
        """The best of some motions of land j [(worth, motion)], none much like a better one."""
        out, seen = [], []
        for v, g in sorted(some, key=lambda e: (-e[0], e[1])):
            t, q = turned(g, self.shapes[j].mid)
            if all(far(q, o) > 2.5 * self.S.km or abs(t - s) > 0.1 for s, o in seen):
                out.append((v, g))
                seen.append((t, q))
                if len(out) >= most:
                    break
        return out

    def alike(self, i, j, g, h, other=0.6, spun=40.0):
        """Whether land j lies to land i by the motion h much as by g: the smaller of the two not clearly elsewhere, nor turned."""
        if self.shapes[i].area < self.shapes[j].area:
            j, g, h = i, undo(g), undo(h)
        p = self.shapes[j]
        return far(put(g, p.mid), put(h, p.mid)) <= other * math.sqrt(p.area) and abs(math.degrees(turned(after(undo(h), g), p.mid)[0])) <= spun

    def pair(self, i, j, at, fine):
        """How well two of the lands that lie at `at` lie together."""
        return self.worth(i, j, after(undo(at[i]), at[j]), fine) if i < j else self.worth(j, i, after(undo(at[j]), at[i]), fine)

    def total(self, at, fine=3):
        return sum(self.pair(i, j, at, fine) for i in at for j in at if i < j)

    def middle(self, at):
        return unit(tuple(sum(self.shapes[k].area * put(g, self.shapes[k].mid)[r] for k, g in at.items()) for r in range(3)))

    def unite(self, A, C, ways):
        """The best ways to lay two groups of lands together: [(worth, both)]."""
        key = id(A), id(C)
        if key in self.known:
            return self.known[key][0]
        some, mid, back = [], self.middle(C), {k: undo(g) for k, g in C.items()}

        def cross_(h, fine):
            to = {k: after(h, g) for k, g in C.items()}
            return sum(self.worth(i, k, after(undo(A[i]), to[k]), fine) if i < k else self.worth(k, i, after(undo(to[k]), A[i]), fine) for i in A for k in C)
        for i in A:
            for j in C:
                some += [after(after(A[i], g), back[j]) for g in ways[(i, j)]]
        if len(A) == len(C) == 1:
            some = [(cross_(h, 2), h) for h in some]
        else:
            tops, some = [], sorted(((cross_(h, 1), h) for h in some), key=lambda e: (-e[0], e[1]))
            for v, h in some:                   # different ones only
                p = put(h, mid)
                if all(far(p, q) > 3 * self.S.km or abs(turned(after(undo(o), h), mid)[0]) > 0.1 for q, o in tops):
                    tops.append((p, h))
                    if len(tops) >= UNITE:
                        break
            some = [self.climb(lambda h: cross_(h, 2), mid, h, 0.05, self.S.km, 0.3 * self.S.km) for _, h in tops]
        out = [(v, {**A, **{k: after(h, g) for k, g in C.items()}}) for v, h in sorted(some, key=lambda e: (-e[0], e[1])) if v > 0][:MOST if len(A) == len(C) == 1 else 3]
        self.known[key] = out, A, C             # the groups are kept, so no other gets the same id
        return out

    def slide(self, at):
        """The nearest land that lies nowhere yet goes to the others: (which, its motion)."""
        placed, mid = [(self.shapes[i], undo(at[i])) for i in sorted(at)], self.middle(at)
        j = min((j for j in range(len(self.shapes)) if j not in at), key=lambda j: (far(mid, self.shapes[j].mid), j))
        p, way = self.shapes[j], 0.0
        total, pole = far(p.mid, mid), unit(cross(p.mid, mid))
        while way < total:
            g = spin(pole, way / R)
            d = min(q.at(put(h, put(g, c[:3]))) for c in p.coast[::3] for q, h in placed)
            if d <= self.gap:
                break
            way += max(0.25 * self.S.km, 0.5 * (d - self.gap))
        return j, spin(pole, way / R)

    def search(self, ways):
        """The best arrangements: the surest lands are joined first, then groups with groups, the best few kept at each step."""
        n = len(self.shapes)
        states = [(0.0, [{k: STILL} for k in range(n)])]
        for _ in range(n - 1):
            new, kept, seen = [], [], []
            for v, groups in states:
                for b in range(1, len(groups)):
                    for a in range(b):
                        new += [(v + w, len(new), a, b, to, groups) for w, to in self.unite(groups[a], groups[b], ways)]
            for v, _, a, b, to, groups in sorted(new, key=lambda e: (-e[0], e[1])):
                look = {(i, j): after(undo(q[i]), q[j]) for k, q in enumerate(groups + [to]) if k not in (a, b) for i in q for j in q if i < j}
                if all(look.keys() != o.keys() or any(self.other(p[1], look[p], o[p]) for p in look) for o in seen):        # different ones only
                    kept.append((v, groups[:a] + [to] + groups[a + 1:b] + groups[b + 1:]))
                    seen.append(look)
                    if len(kept) >= BEAM:
                        break
            if not kept:                        # no coast fits any more: the rest slides up, land by land
                break
            states = kept
        out = []
        for _, groups in states:
            at = max(groups, key=lambda q: (sum(self.shapes[k].area for k in q), -min(q)))
            while len(at) < n:
                j, g = self.slide(at)
                at = {**at, j: g}
            out.append((self.total(at, 2), -len(out), at))
        return [at for _, _, at in sorted(out, key=lambda e: e[:2], reverse=True)]

    def other(self, k, g, h):
        """Whether two places of land k are different ones."""
        p = self.shapes[k].mid
        return far(put(g, p), put(h, p)) > 3 * self.S.km or abs(turned(after(undo(h), g), p)[0]) > 0.1

    def mended(self, at, ways):
        """Every land in turn is taken out and laid where it fits best among the others."""
        for _ in range(3):
            done = True
            for j in sorted(at, key=lambda k: (self.shapes[k].area, k)):
                rest, mid = [i for i in at if i != j], self.shapes[j].mid
                mine = lambda g, fine=2: sum(self.pair(i, j, {**at, j: g}, fine) for i in rest)      # noqa: B023, E731
                here, some = mine(at[j]), [(mine(h, 1), h) for i in rest for h in (after(at[i], g) for g in ways[(i, j)])]
                best = max([self.climb(mine, mid, h, 0.05, self.S.km, 0.3 * self.S.km) for _, h in self.unlike(j, some, UNITE)], default=(here, at[j]))
                if best[0] > here + 1.0:
                    at, done = {**at, j: best[1]}, False
            if done:
                break
        return at

    def settle(self, at):
        """Move and turn every land but the largest a little until the whole lies best."""
        at, turn, move = dict(at), 0.06, 1.5 * self.S.km
        while move > 0.2 * self.S.km:
            still = True
            for j in sorted(at, reverse=True)[:-1]:
                mine = lambda g: sum(self.pair(i, j, {**at, j: g}, 3) for i in at if i != j)      # noqa: B023, E731
                v = mine(at[j])
                for g in self.beside(self.shapes[j].mid, at[j], turn, move):
                    if mine(g) > v + 1e-6:
                        at[j], still = g, False
                        break
            if still:
                turn, move = turn / 2, move / 2
        return at

    def arrangements(self, tries=4, rounds=12):
        """Where every land lies when all seas are closed: a motion for each from the map of today. The best arrangement, then others
        much like it, then None, then one after the other in which some pair lies clearly otherwise."""
        n = len(self.shapes)
        fits = {(i, j): [g for _, g in self.fits(i, j)] for i in range(n) for j in range(i + 1, n)}
        for p in self.hold:
            fits[p] = [STILL] + fits[p]

        def found(fits):
            ways = {**fits, **{(j, i): [undo(g) for g in f] for (i, j), f in fits.items()}}
            some = [self.mended(at, ways) for at in self.search(ways)[:3]]
            self.known = {}
            some = [(self.total(at), -k, at) for k, at in enumerate(some)]
            return [at for _, _, at in sorted(some, key=lambda e: e[:2], reverse=True)]
        some = [self.settle(at) for at in found(fits)]
        yield from (at for _, _, at in sorted(((self.total(at), -k, at) for k, at in enumerate(some)), key=lambda e: e[:2], reverse=True))
        yield None
        here, pool = (some[0], {}, fits), []
        for _ in range(rounds):                 # part one pair that lies well together, and put all together again without it
            at, bans, old = here
            for v, i, j in sorted(((self.pair(i, j, at, 3), i, j) for i in at for j in at if i < j), key=lambda t: (-t[0], t[1:]))[:tries]:
                if v > 0 and (i, j) not in self.pins:
                    self.barred = {**bans, (i, j): bans.get((i, j), []) + [after(undo(at[i]), at[j])]}
                    new = {**old, (i, j): [g for _, g in self.fits(i, j)]}
                    to = found(new)[0]
                    pool.append((self.total(to), -len(pool), to, self.barred, new))
                    self.barred = {}
            pool.sort(key=lambda t: t[:2], reverse=True)
            if not pool or pool[0][0] <= 0:
                return
            here = pool.pop(0)[2:]
            yield self.settle(here[0])          # free to slide back: then it was no guess of its own
