"""mapwright beyond the frame: the lands of a region map completed where the frame cuts them, so that the way back lays whole lands
together and not sections of them (wishlist W14). Standard library only.

  first    mpw_back lays the lands together by the coasts that the map shows
  then     the old continent is completed as one. How far a place lies inside the coast (less than 0 at sea) is known up to the frame.
           Beyond it that number is carried on from the places at the rim, each weighted by the inverse square of its distance, with
           its slope close by (Shepard 1968; along a straight rim these weights are Poisson's kernel, so a land that is cut along a
           line closes in about a half circle). It falls the further out. The gulfs that stay between the lands are closed where one of
           them can fill them, so that one outer coast runs around all lands; then noise gives that coast its bends and teeth
  last     each part of what was made up goes with the land it grew from, so two lands that tore apart fit each other there too
What lies beyond the frame is made up. The pictures and the story say which part that is.
"""
import math

import mpw_gen as G
import mpw_plates as P

REACH = 0.38            # land ends this far beyond the frame, as a share of the longer side of the map
DEEP = 0.12             # further inland than this share the distance from the coast counts no more
SLOPE = 0.12            # as far as this share beyond the rim a coast keeps its direction,
LEAN = 0.055            # which is read off the map as far as this share around the place where it meets the rim
CLOSE = 0.14            # gulfs narrower than twice this share are closed: one outer coast around all lands, not a rounded end for each
CLOSER = 0.3            # as far as this share from where the frame cuts it a land may fill such a gulf
SWING = 0.05            # how far noise moves the made-up coast in its longest bends, as a share of the longer side,
BENDS = 0.3             # how long these are,
FINER = 0.6             # and how much less it moves it in bends half as long, and so on down to the finest,
TYPICAL = 0.006         # beside a coast of the map that wanders by this share of the longer side: more beside a ragged one, less beside a calm one
FOLLOW = 0.4            # how closely
FINEST = 2.5            # the shortest of these bends, in cells
SET_IN = 1.5            # a bend has its full strength at its length divided by this from the frame
SMOOTHED = 0.03         # a coast wanders as far as it lies from the same coast with everything smaller than this share taken out,
NEARBY = 0.12           # looked at as far as this share from where it meets the rim,
CALM = 0.0012, 0.009    # and no less or more than these shares count
WAVE = 0.17             # the longest waves of the crack between two lands,
WIDER = 1.5             # and how much wider it is there than the gap that the fit leaves: real coasts never touch all along
BESIDE = 0.18           # as far as this share from where the frame cuts it a land may go on along the coast of another,
AS_WIDE = 1.0           # and no further than so many times the length of that cut
SHORT = 0.55            # here a land ends this much of REACH earlier and there it does not: no even ring around a map with land on all sides
BROAD = 0.35            # how long the waves of that are
THIN = 0.05             # an arm of made-up ground is at least twice this share wide; where it gets thinner it goes on
STUB = 0.02             # no further than this share,
CAP = 0.03              # or this share from where the frame cuts its land: a narrow land gets a short end, not none
CHAIN_KM = 600.0        # a range that the frame cuts goes on about so far
HILLS_KM = 160.0        # hills of its own come up in the made-up land over this distance from the frame
RISE_M = 300.0          # how high they rise far inland, more or less
SHORE_M = 40.0          # how high the ground is one cell inside a made-up coast, and how deep the sea one cell outside
EDGE = 0.05             # sea around the lands of the wider map, as a share of its longer side
LITTLE = 0.01           # a wider map is made only when at least this share of the land is new
PATH = 1.09             # a way along the grid is at most so much longer than the straight one
POND = 40               # places of the grid that a sea made up inside a land must have to stay
MOST_CELLS = 60000      # a wider map has cells of the size of the map it shows, unless that gives more than so many
BORDER = 0.015          # a strip of sea along the frame that no map meant is at most this share of the longer side wide
BARE = 0.12             # it is there when land begins right behind it along more than this share of the rim, more often than at the frame itself,
AFTER = 0.35            # and when next to none begins in as many cells after that: a coast that comes near by its own bend does so step by step


def rim(nx, ny):
    """The cells along the frame, in order."""
    return [*range(nx), *(j * nx + nx - 1 for j in range(1, ny)), *(nx * ny - 2 - i for i in range(nx - 1)), *((ny - 2 - j) * nx for j in range(ny - 2))]


def bared(z, nx, ny):
    """(heights, None or the width of the strip in cells: left, top, right, bottom). A picture with a border, or a raster whose map ends a
    little inside it, gives a strip of sea along the frame, and the lands behind it end as if cut with a ruler. The sea of such a strip
    takes the ground of the nearest place behind it, so that the lands run off the map again."""
    deep = max(2, int(round(BORDER * max(nx, ny))))
    rows = []                                       # for each side: at how many places land begins 0, 1, 2 ... cells from the frame
    for n, at in ((ny, lambda d, p: p * nx + d), (nx, lambda d, p: d * nx + p), (ny, lambda d, p: p * nx + nx - 1 - d), (nx, lambda d, p: (ny - 1 - d) * nx + p)):
        first = [next((d for d in range(2 * deep + 1) if z[at(d, p)] >= 0), None) for p in range(n)]
        rows.append([first.count(d) for d in range(2 * deep + 1)])
    behind = [sum(r[1:deep + 1]) for r in rows]
    on = [k for k, n in enumerate((ny, nx, ny, nx)) if behind[k] >= 0.15 * n]
    if sum(behind) <= BARE * 2 * (nx + ny) or sum(behind) < sum(r[0] for r in rows) or sum(sum(rows[k][deep + 1:]) for k in on) > AFTER * sum(behind[k] for k in on):
        return z, None
    wide = [next(d for d in range(deep + 1) if sum(r[:d + 1]) >= 0.9 * sum(r[:deep + 1])) for r in rows]
    out = z[:]
    for c, v in enumerate(z):
        if v < 0:
            i, j = min(nx - 1 - wide[2], max(wide[0], c % nx)), min(ny - 1 - wide[3], max(wide[1], c // nx))
            out[c] = z[j * nx + i]
    return out, wide


def cut(lab, nx, ny):
    """The lands that the frame cuts: {piece: cells of it along the frame}."""
    out = {}
    for c in rim(nx, ny):
        if lab[c] >= 0:
            out[lab[c]] = out.get(lab[c], 0) + 1
    return {k: v for k, v in out.items() if v >= 2}


class Grown:
    """The old continent with what lies beyond the frames of its parts. Places are those of the arrangement `at`: today's map, from the
    corner of its first cell, as piece 0 lies on it. poles: from where to where land can lie on today's map, top and bottom."""

    def __init__(self, lab, z, nx, ny, sp, box, bond, at, gap, seed, poles=(-1e9, 1e9)):
        from mpw_back import put, undo
        self.sp, self.box, self.bond, self.at, self.gap, self.seed, self.poles = sp, box, bond, at, gap, seed, poles
        self.count = n = max(lab) + 1
        self.long = long = max(box[2] - box[0], box[3] - box[1])
        self.far, self.deep, self.back = REACH * long, DEEP * long, [undo(at[k]) for k in range(n)]
        cells = [[] for _ in range(n)]
        for c, k in enumerate(lab):
            if k >= 0:
                cells[k].append(c)
        moved = [[put(at[k], (c % nx + 0.5) * sp, (c // nx + 0.5) * sp) for c in cells[k]] for k in range(n)]
        pad = self.far + 4 * sp
        self.x0, self.y0 = (min(p[i] for q in moved for p in q) - pad for i in (0, 1))
        self.nx, self.ny = (int((max(p[i] for q in moved for p in q) + pad - o) / sp) + 1 for i, o in ((0, self.x0), (1, self.y0)))
        N = self.nx * self.ny
        own = [-1] * N
        for k in range(n):                          # the lands that are known, where they lay
            i0, i1 = (int((f(p[0] for p in moved[k]) - self.x0) / sp) + o for f, o in ((min, -2), (max, 3)))
            j0, j1 = (int((f(p[1] for p in moved[k]) - self.y0) / sp) + o for f, o in ((min, -2), (max, 3)))
            (c, s, gx, gy) = math.cos(self.back[k][0]), math.sin(self.back[k][0]), self.back[k][1], self.back[k][2]
            for j in range(j0, j1):
                y = self.y0 + (j + 0.5) * sp
                for i in range(i0, i1):
                    x = self.x0 + (i + 0.5) * sp
                    a, b = int((c * x - s * y + gx) // sp), int((s * x + c * y + gy) // sp)
                    if 0 <= a < nx and 0 <= b < ny and lab[b * nx + a] == k and own[j * self.nx + i] < 0:
                        own[j * self.nx + i] = k
        self.own = own
        far, near = P.spread([c for c in range(N) if own[c] >= 0], self.nx, self.ny, sp, PATH * pad)
        X, Y = (lambda c: self.x0 + (c % self.nx + 0.5) * sp), (lambda c: self.y0 + (c // self.nx + 0.5) * sp)
        # sea of today beside a land tells nothing of another land that ran on there: near the place where the frame cuts that one it is open
        loose, ends = [False] * N, [False] * N
        for k in range(n):
            size = {c: len(part) * sp for part in P.pieces([own[c] == k and not self.inside(k, X(c), Y(c), sp) for c in range(N)], self.nx, self.ny) for c in part}
            way, by = P.spread(sorted(size), self.nx, self.ny, sp, PATH * BESIDE * long) if size else ((), ())
            for c in size:
                ends[c] = True
            for c, d in enumerate(way):
                if d <= BESIDE * long and own[c] < 0 and d <= AS_WIDE * size[by[c]] and not self.inside(k, X(c), Y(c)):
                    loose[c] = True
        known = [own[c] >= 0 or not loose[c] and far[c] < pad and self.inside(own[near[c]], X(c), Y(c)) for c in range(N)]
        # a crack between two lands is no coast: what lies beyond the frame grows from both sides of it
        wide, two = 2.2 * gap, {}
        r = int(wide / sp) + 1
        disc = [(i + j * self.nx, math.hypot(i, j) * sp) for i in range(-r, r + 1) for j in range(-r, r + 1) if 0 < math.hypot(i, j) * sp < wide]
        for c in range(N):
            if own[c] >= 0 and any(own[o] != own[c] for o in (c - 1, c + 1, c - self.nx, c + self.nx)):
                b = bond[own[c]]
                for o, d in disc:
                    if own[c + o] < 0:
                        t = two.setdefault(c + o, {})
                        if d < t.get(b, 1e9):
                            t[b] = d
        for c, t in two.items():
            t = sorted(t.values())
            two[c] = len(t) > 1 and t[0] + t[1] <= wide
        dry = [own[c] >= 0 or two.get(c, False) for c in range(N)]
        to_sea, _ = P.spread([c for c in range(N) if known[c] and not dry[c]], self.nx, self.ny, sp, PATH * (self.deep + sp))
        to_land, _ = P.spread([c for c in range(N) if known[c] and dry[c]], self.nx, self.ny, sp, PATH * (self.deep + sp))
        s = [max(-self.deep, min(self.deep, to_sea[c] - 0.5 * sp if dry[c] else 0.5 * sp - to_land[c])) if known[c] else None for c in range(N)]
        self.known, self.ends = known, ends
        # the rim: known places beside one that is not, with how far inside the coast they lie and which way that grows
        lean = max(2.0, LEAN * long / sp)
        self.rim, r = [], range(-int(lean), int(lean) + 1)
        about = [(i, j) for i in r for j in r if 0 < math.hypot(i, j) <= lean]
        for c in range(N):
            if known[c] and any(0 <= o < N and not known[o] for o in (c - 1, c + 1, c - self.nx, c + self.nx)):
                xx = xy = yy = xv = yv = 0.0            # the plane through the place that fits those around it best
                for i, j in about:
                    if 0 <= c % self.nx + i < self.nx and 0 <= c + j * self.nx < N and known[c + i + j * self.nx]:
                        v = s[c + i + j * self.nx] - s[c]
                        xx, xy, yy, xv, yv = xx + i * i, xy + i * j, yy + j * j, xv + i * v, yv + j * v
                t = xx * yy - xy * xy
                g = ((xv * yy - yv * xy) / t / sp, (yv * xx - xv * xy) / t / sp) if t > 1e-6 else (0.0, 0.0)
                self.rim.append((X(c), Y(c), s[c], g[0], g[1], own[near[c]], ends[near[c]]))      # a land goes on only from where the frame cuts it
        self.off, _ = P.spread([c for c in range(N) if known[c]], self.nx, self.ny, sp, PATH * pad)
        self.teeth = self._teeth(dry)
        self._fields()
        self._shape(dry)

    def _teeth(self, dry):
        """How far the coasts of the map wander near each place where one meets the rim: [(x, y, units)]."""
        N, nx, ny, sp, known = self.nx * self.ny, self.nx, self.ny, self.sp, self.known
        r = max(1, int(round(SMOOTHED * self.long / sp)))

        def soft(v):
            for _ in range(2):
                for n, m, a, b in ((nx, ny, 1, nx), (ny, nx, nx, 1)):       # along the rows, then along the columns
                    out = [0.0] * N
                    for q in range(m):
                        t, line = 0.0, v[q * b:q * b + a * n:a]
                        for i, w in enumerate(line[:r]):
                            t += w
                        for i in range(n):
                            t += (line[i + r] if i + r < n else 0.0) - (line[i - r - 1] if i > r else 0.0)
                            out[q * b + i * a] = t
                    v = out
            return v
        low = soft([1.0 if k else 0.0 for k in known])
        top = soft([1.0 if k and d else 0.0 for k, d in zip(known, dry)])
        even = [k and t > 0.5 * w for k, t, w in zip(known, top, low)]                         # the map with its coasts smoothed
        far, near = NEARBY * self.long, []
        odd = [(c % nx, c // nx) for c in range(N) if known[c] and even[c] != dry[c]]
        line = [(c % nx, c // nx) for c in range(N) if known[c] for o in (c + 1, c + nx) if o < N and known[o] and even[o] != even[c]]
        for x, y, v, _, _, _, _ in self.rim:
            i, j = (x - self.x0) / sp - 0.5, (y - self.y0) / sp - 0.5
            if abs(v) <= 0.75 * sp:
                a, b = (sum(1 for p, q in some if math.hypot(p - i, q - j) * sp <= far) for some in (odd, line))
                if b:
                    near.append((x, y, sp * a / (0.8 * b)))
        return near or [(self.x0, self.y0, sp * len(odd) / (0.8 * len(line)) if line else CALM[0] * self.long)]

    def ragged(self, x, y):
        """How far a coast that is made up at a place wanders: as those of the map do near the places where they meet the rim."""
        top = low = 0.0
        for a, b, v in self.teeth:
            w = 1.0 / ((x - a) ** 2 + (y - b) ** 2 + (0.05 * self.long) ** 2)
            top += w * v
            low += w
        return min(CALM[1] * self.long, max(CALM[0] * self.long, top / low))

    def wander(self, x, y, off):
        """How far noise moves the coast at a place: bends of all lengths, each half as long as the one before and FINER times as strong. The
        longer a bend, the further from the frame it sets in, so that a coast first goes on as it left the map."""
        out, a, f, less = 0.0, 2 * SWING * self.long, 1.0 / (BENDS * self.long), FINER * (self.ragged(x, y) / (TYPICAL * self.long)) ** FOLLOW
        for o in range(8):
            if 1.0 / f < FINEST * self.sp:          # finer ones would cut notches of one cell, and the cells give the coast teeth of that size anyway
                break
            t = min(1.0, SET_IN * off * f)
            out += a * t * t * (3 - 2 * t) * (G.vnoise(self.seed + 211 + o * 7919, x * f, y * f) - 0.5)
            a, f = a * less, 2 * f
        return out

    def half(self, x, y):
        """Half the width of the crack between two lands: here it is a narrow one and there a wide one, and never less than one cell."""
        wave = WAVE * self.long
        return max(self.sp, 0.5 * self.gap * min(2.4, max(0.9, WIDER + 2.4 * G.fbm(self.seed + 269, x / wave, y / wave, 1.2, 2))))

    def _shape(self, dry):
        """The outer coast before noise moves it: self.depth, how far inside it (less than 0 outside) each place of the grid lies. The
        lands with what is carried on beyond the frame, and the gulfs between them closed where a land that the frame cuts can fill them."""
        N, nx, ny, sp, long, known = self.nx * self.ny, self.nx, self.ny, self.sp, self.long, self.known
        X, Y = (lambda c: self.x0 + (c % nx + 0.5) * sp), (lambda c: self.y0 + (c // nx + 0.5) * sp)
        full = dry[:]
        for c in range(N):
            if not known[c] and self.off[c] <= self.far:
                full[c] = self.first(X(c), Y(c), self.off[c]) > 0
        wide = CLOSE * long
        out, _ = P.spread([c for c in range(N) if full[c]], nx, ny, sp, PATH * (wide + sp))
        back, _ = P.spread([c for c in range(N) if out[c] > wide], nx, ny, sp, PATH * (wide + sp))
        gulf = [not full[c] and out[c] <= wide and back[c] > wide for c in range(N)]
        fill = [False] * N
        for k in range(self.count):
            mine = [c for c in range(N) if self.ends[c] and self.own[c] == k]
            if mine:
                way, _ = P.spread(mine, nx, ny, sp, PATH * CLOSER * long)
                for c in range(N):
                    if gulf[c] and not fill[c] and way[c] <= CLOSER * long and not self.inside(k, X(c), Y(c)):
                        fill[c] = True
        more = [c for c in range(N) if fill[c]]
        for c in more:
            full[c], known[c] = True, False
        if more:
            self.off, _ = P.spread([c for c in range(N) if known[c]], nx, ny, sp, PATH * (self.far + 4 * sp))
            self._fields()
        to_sea, _ = P.spread([c for c in range(N) if not full[c]], nx, ny, sp)
        to_land, _ = P.spread([c for c in range(N) if full[c]], nx, ny, sp, PATH * (self.deep + sp))
        self.depth = [min(self.deep, to_sea[c] - 0.5 * sp) if full[c] else max(-self.deep, 0.5 * sp - to_land[c]) for c in range(N)]

    def first(self, x, y, off):
        """How far inside the coast a place beyond the rim lies, by what is known up to there alone: 0 or less from REACH on."""
        got = self.carried(x, y) if off <= 2 * self.sp else self.smooth(x, y)
        if got is None:
            return -self.deep
        broad = BROAD * self.long
        return got[0] - self.deep * (off / self.far / (1.0 - SHORT * min(1.0, max(0.0, 0.5 + 2.2 * G.fbm(self.seed + 233, x / broad, y / broad, 1.0, 2))))) ** 2

    def inside(self, k, x, y, edge=0.0):
        """Whether today's map shows the place where the ground of piece k at (x, y) lies today, at least `edge` off its frame."""
        from mpw_back import put
        x, y = put(self.back[k], x, y)
        return self.box[0] + edge <= x <= self.box[2] - edge and self.box[1] + edge <= y <= self.box[3] - edge

    def carried(self, x, y):
        """(how far inside the coast, share of the rim's pull that each piece has) at a place beyond the rim."""
        top = low = 0.0
        pull = [0.0] * self.count
        near = SLOPE * self.long
        for a, b, s, u, v, k, end in self.rim:
            dx, dy = x - a, y - b
            d = dx * dx + dy * dy + 1e-6
            w = 1.0 / d
            top += w * (s + (u * dx + v * dy) * math.exp(-math.sqrt(d) / near))
            low += w
            if end:
                pull[k] += w
        return top / low, [p / low for p in pull]

    def _fields(self, step=3):
        """`carried` at every third place of the grid; what lies between follows from these."""
        self.step = step
        self.mx, self.my = -(-self.nx // step) + 1, -(-self.ny // step) + 1
        want = set()
        for c in range(self.nx * self.ny):
            if not self.known[c] and self.off[c] <= self.far + 2 * step * self.sp:
                i, j = c % self.nx // step, c // self.nx // step
                want.update((j * self.mx + i, j * self.mx + i + 1, (j + 1) * self.mx + i, (j + 1) * self.mx + i + 1))
        self.lattice = {}
        for c in sorted(want):
            self.lattice[c] = self.carried(self.x0 + (c % self.mx * step + 0.5) * self.sp, self.y0 + (c // self.mx * step + 0.5) * self.sp)

    def smooth(self, x, y):
        """`carried` from the lattice, or None where no land can be."""
        i, j = ((x - self.x0) / self.sp - 0.5) / self.step, ((y - self.y0) / self.sp - 0.5) / self.step
        a, b = int(i // 1), int(j // 1)
        f = [self.lattice.get(o) if 0 <= a < self.mx - 1 else None for o in (b * self.mx + a, b * self.mx + a + 1, (b + 1) * self.mx + a, (b + 1) * self.mx + a + 1)]
        if None in f:
            return None
        u, v = i - a, j - b
        w = (1 - u) * (1 - v), u * (1 - v), (1 - u) * v, u * v
        return sum(p * q[0] for p, q in zip(w, f)), [sum(p * q[1][k] for p, q in zip(w, f)) for k in range(self.count)]

    def beyond(self, x, y):
        """How far a place lies from the known part of the old map."""
        i, j = min(self.nx - 1, max(0, int((x - self.x0) // self.sp))), min(self.ny - 1, max(0, int((y - self.y0) // self.sp)))
        return self.off[j * self.nx + i]

    def land(self, x, y):
        """(how far inside the coast that is made up, the piece whose ground it is) at a place of the old map."""
        off = self.beyond(x, y)
        if off > self.far:
            return -self.deep, -1
        near = off <= 2 * self.sp
        got = self.carried(x, y) if near else self.smooth(x, y)
        if got is None:
            return -self.deep, -1
        from mpw_back import put
        pull = got[1]
        long, wave = self.long, WAVE * self.long
        i, j = (x - self.x0) / self.sp - 0.5, (y - self.y0) / self.sp - 0.5
        a, b = min(self.nx - 2, max(0, int(i // 1))), min(self.ny - 2, max(0, int(j // 1)))
        u, v, c, d = min(1.0, max(0.0, i - a)), min(1.0, max(0.0, j - b)), b * self.nx + a, self.depth
        f = (1 - v) * ((1 - u) * d[c] + u * d[c + 1]) + v * ((1 - u) * d[c + self.nx] + u * d[c + self.nx + 1])
        f += self.wander(x, y, off)
        if f <= 0:
            return f, -1
        way = []                                    # a crack goes on beyond the rim with bends of its own
        for q in (223, 227):
            way.append(0.24 * wave * min(1.0, off / (4 * self.sp)) * G.fbm(self.seed + q, x / wave, y / wave, 3.0, 3)
                       + 2.4 * min(off, 0.1 * long) * G.fbm(self.seed + q + 14, x / wave, y / wave, 0.8, 3))
        got = pull if near else (self.smooth(x + way[0], y + way[1]) or got)[1]
        k = max((k for k in range(self.count) if not self.inside(k, x, y)), key=lambda k: (got[k], -k), default=-1)
        if k >= 0:                                  # a land ends in the sea before the pole
            v = put(self.back[k], x, y)[1]
            f = min(f, min(v - self.poles[0], self.poles[1] - v) - EDGE * long * (0.6 + 1.2 * G.fbm(self.seed + 251, x / wave, y / wave, 1.0, 4)))
        return (f, k) if f > 0 else (f, -1)

    def sown(self):
        """What is made up, on the grid: self.who, the piece at each place beyond the rim (-1 sea). A crack stays open between two lands, a
        crumb that hangs on nothing is left out, and a pond that the noise left is filled."""
        N, nx, sp, own = self.nx * self.ny, self.nx, self.sp, self.own
        who = [-1] * N
        for c in range(N):
            if not self.known[c] and self.off[c] <= self.far:
                f, k = self.land(self.x0 + (c % nx + 0.5) * sp, self.y0 + (c // nx + 0.5) * sp)
                if f > 0:
                    who[c] = k
        all_ = [a if a >= 0 else b for a, b in zip(own, who)]
        # how near the ground of another land comes: each of two that are made up gives half of the gap, beside a known one it gives all
        half = 0.5 * self.gap
        r = int(1.5 * self.gap / sp) + 2
        disc = [(i + j * nx, math.hypot(i, j) * sp) for i in range(-r, r + 1) for j in range(-r, r + 1) if 0 < math.hypot(i, j) <= r]
        other = {}
        for c in range(N):
            if all_[c] >= 0 and any(all_[o] >= 0 and self.bond[all_[o]] != self.bond[all_[c]] or all_[o] < 0 for o in (c - 1, c + 1, c - nx, c + nx) if 0 <= o < N):
                b, more = self.bond[all_[c]], half if own[c] >= 0 else 0.0
                for o, d in disc:
                    if 0 <= c + o < N and who[c + o] >= 0 and self.bond[who[c + o]] != b and d - more < other.get(c + o, 1e9):
                        other[c + o] = d - more
        self.other = other
        for c, d in other.items():
            if d <= self.half(self.x0 + (c % nx + 0.5) * sp, self.y0 + (c // nx + 0.5) * sp) + 1e-9:
                who[c] = -1
        for part in P.pieces([v < 0 and own[c] < 0 and not self.known[c] for c, v in enumerate(who)], nx, self.ny):
            by = [who[o] for c in part for o, _ in P.around(c, nx, self.ny) if who[o] >= 0] if len(part) <= POND else ()
            if by and not any(self.known[o] and own[o] < 0 or o in other for c in part for o, _ in P.around(c, nx, self.ny)):
                for c in part:
                    who[c] = max(sorted(set(by)), key=by.count)
        was = who[:]
        self._trim(who)
        self.who, self.gone = who, {c for c, k in enumerate(was) if k >= 0 > who[c]}
        return who

    def _trim(self, who):
        """Take back what no coast looks like: an arm that is thin all along, beside the coast of a neighbour or out at sea, and islands."""
        N, nx, ny, sp, own, thin = len(who), self.nx, self.ny, self.sp, self.own, THIN * self.long
        for b in sorted({self.bond[k] for k in who if k >= 0}):
            has = [max(a, k) >= 0 and self.bond[max(a, k)] == b for a, k in zip(own, who)]
            deep, _ = P.spread([c for c in range(N) if not has[c]], nx, ny, sp, PATH * thin)
            wide, _ = P.spread([c for c in range(N) if has[c] and deep[c] > thin], nx, ny, sp)
            by, _ = P.spread([c for c in range(N) if self.ends[c] and self.bond[own[c]] == b], nx, ny, sp)
            for c, k in enumerate(who):
                if k >= 0 and self.bond[k] == b and wide[c] > thin + STUB * self.long and by[c] > CAP * self.long:
                    who[c] = -1
        for k in range(self.count):
            for part in P.pieces([a == k or b == k for a, b in zip(own, who)], nx, ny):
                if not any(own[c] == k for c in part):
                    for c in part:
                        who[c] = -1

    def spots(self):
        """{piece: places of today, from the corner of the first cell, that the made-up ground of it takes}."""
        from mpw_back import put
        out = {}
        for c, k in enumerate(self.who):
            if k >= 0:
                out.setdefault(k, []).append(put(self.back[k], self.x0 + (c % self.nx + 0.5) * self.sp, self.y0 + (c // self.nx + 0.5) * self.sp))
        return out

    def grows(self, k, x, y):
        """How far inside its made-up coast a place of today lies, for piece k: 0 or less beside its ground, None further off."""
        from mpw_back import put
        x, y = put(self.at[k], x, y)
        i, j = int((x - self.x0) // self.sp), int((y - self.y0) // self.sp)
        if not (0 < i < self.nx - 1 and 0 < j < self.ny - 1):
            return None
        c, has = j * self.nx + i, 0
        for o in (c, c - 1, c + 1, c - self.nx, c + self.nx):       # near a place of the grid that is its ground
            has += self.who[o] == k or self.own[o] == k
        if not has:
            return None
        f, on = self.land(x, y)
        if self.who[c] == k and f <= 0:                             # a pond that was filled
            return 0.5 * self.sp if has == 5 else f
        if f > 0 and self.gone:                                     # beside ground that was taken back the coast runs halfway between two places of the grid
            u, v = (x - self.x0) / self.sp - 0.5, (y - self.y0) / self.sp - 0.5
            a, b = int(u // 1), int(v // 1)
            u, v, four = u - a, v - b, [b * self.nx + a, b * self.nx + a + 1, (b + 1) * self.nx + a, (b + 1) * self.nx + a + 1]
            if self.gone.intersection(four):
                mine = [max(self.who[o], self.own[o]) for o in four]
                f = min(f, self.sp * (sum(q for o, q in zip(mine, ((1 - u) * (1 - v), u * (1 - v), (1 - u) * v, u * v)) if o >= 0 and self.bond[o] == self.bond[k]) - 0.5))
        if on >= 0 and on != k and not (self.bond[on] == self.bond[k] and self.who[c] == k):
            return -self.half(x, y) - self.other.get(c, 0.0)        # over there lies another land
        return min(f, self.other[c] - self.half(x, y) + 0.25 * self.sp) if c in self.other else f


def around(s, M, lab, at, bond, gap, km):
    """The wider map: that of today with the lands completed. None when the frame cuts
    no land, or so little of one that next to nothing is new. A dict: M, z, lab, lakes, near (the cell of
    the map that each place inside the frame has, else -1), inner (its frame on the wider map), mesh, band, km (of a cell), to (places from
    the corner of the first cell, on the wider map) and size (how much longer a unit was)."""
    import mpw_import
    from mpw_back import Net, nearest, put
    nx, ny, sp, z, (w, h) = M["nx"], M["ny"], M["sp"], s["z"], s["mesh"]["frame"]
    if not cut(lab, nx, ny):
        return None
    ox, oy = (M["gx0"] - 0.5) * sp, (M["gy0"] - 0.5) * sp
    (top, low), poles = s["band"], (-1e9, 1e9)
    a = (low - top) / h                             # degrees a unit down the map
    if abs(a) > 1e-9:
        poles = tuple(sorted((v - top) / a for v in (90.0, -90.0)))
    lie = (-ox, -oy, w - ox, h - oy), poles[0] - oy, poles[1] - oy
    g = Grown(lab, z, nx, ny, sp, lie[0], bond, at, gap, s["seed"], lie[1:])
    g.sown()
    grown = g.spots()
    if sum(len(q) for q in grown.values()) < LITTLE * sum(v >= 0 for v in lab):
        return None
    alone, few = None, [0 if v == -3 else -1 for v in lab]
    if cut(few, nx, ny):                            # islands that the old map leaves out go on where they lie today
        alone = Grown(few, z, nx, ny, sp, lie[0], [0], {0: (0.0, 0.0, 0.0)}, gap, s["seed"] + 6, lie[1:])
        alone.sown()
    # the frame: all lands as they lie today and as they lay together, and some sea around them
    pairs, then = [], []
    for c, (a, b) in enumerate(zip(g.own, g.who)):
        if max(a, b) >= 0:
            p = g.x0 + (c % g.nx + 0.5) * sp, g.y0 + (c // g.nx + 0.5) * sp
            then.append(p)
            if c % 7 == 0:
                pairs.append((p, put(g.back[max(a, b)], *p)))
    place = nearest(pairs)
    then = [put(place, *p) for p in then]
    new = [p for q in grown.values() for p in q]
    pad = EDGE * max(w, h)
    more = []                                       # left, top, right, bottom, in units of the map
    for i, (o, size) in enumerate(((ox, w), (oy, h))):
        more.append((max(0.0, pad - o - min(p[i] for p in new), pad - o - min(p[i] for p in then)),
                     max(0.0, max(p[i] for p in new) + o + pad - size, max(p[i] for p in then) + o + pad - size)))
    (left, right), (up, down) = more
    up, down = min(up, max(0.0, -poles[0])), min(down, max(0.0, poles[1] - h))      # no place lies beyond a pole
    W, H = w + left + right, h + up + down
    size = max(w, h) / max(W, H)
    cells = min(max(MOST_CELLS, nx * ny), int(round(W * H / sp / sp)))
    frame = [round(W * size, 3), round(H * size, 3)]
    m = mpw_import.make_mesh(s["mesh"]["seed"], *frame, cells)
    X, Y, sq = m["X"], m["Y"], m["sp"]
    inner = [round(v * size, 3) for v in (left, up, left + w, up + h)]
    net, lakes = Net(M), set(s["lakes"])
    Z, L, near = [], [], []
    rims = {}                                       # ground along the frame, which goes on beyond it
    for c in rim(nx, ny):
        rims.setdefault(lab[c], []).append((M["X"][c], M["Y"][c], z[c]))
    few, reach = {k: q[::-(-len(q) // 120)] for k, q in rims.items()}, {}          # enough of them for a place further out
    for k, q in grown.items():
        reach[k] = min(p[0] for p in q) - 2 * sp, min(p[1] for p in q) - 2 * sp, max(p[0] for p in q) + 2 * sp, max(p[1] for p in q) + 2 * sp

    def mean(k, x, y, off):
        t = b = 0.0
        for p, q, v in (rims if off <= 6 * sp else few).get(k, ()):
            d = 1.0 / ((x - p) ** 2 + (y - q) ** 2 + 1e-6)
            t += d * v
            b += d
        return t / b if b else None
    ring, step = rim(nx, ny), (w / (nx - 1.0), h / (ny - 1.0))

    def chain(k, x, y, off):
        """The ground at the frame where a place beyond it looks onto it, with bends: a range that is cut goes on."""
        i, j = min(nx - 1, max(0, int(round(x / step[0])))), min(ny - 1, max(0, int(round(y / step[1]))))
        p = i if j == 0 else nx - 1 + j if i == nx - 1 else 2 * (nx - 1) + ny - 1 - i if j == ny - 1 else 2 * (nx + ny - 2) - j
        p += int(round(1.3 * off / sp * G.fbm(s["seed"] + 241, x * km, y * km, 1 / 700.0, 3)))
        n = 1 + int(0.4 * off / sp)                 # further out it looks onto a longer part of the frame, so a range widens and gets lower
        got = [z[c] for c in (ring[(p + int(round(q * n / 4.0))) % len(ring)] for q in range(-4, 5)) if lab[c] == k]
        return sum(got) / len(got) if got else None
    out = []                                        # places beyond the frame
    for c, (x, y) in enumerate(zip(X, Y)):
        x, y = x / size - left, y / size - up
        if 0 <= x <= w and 0 <= y <= h:
            on = net.corners(x, y) or [(min(range(nx * ny), key=lambda o: (math.hypot(M["X"][o] - x, M["Y"][o] - y), o)), 1.0)]
            dry = sum(q for o, q in on if z[o] >= 0) >= 0.5        # the coast lies halfway, however steep the ground is on one side of it
            part = [(q, -o) for o, q in on if (z[o] >= 0) == dry]
            v = sum(q * z[-o] for q, o in part) / sum(q for q, _ in part)
            near.append(-max((q, -o) for o, q in on)[1])
            Z.append(round(v, 1) if dry else min(round(v, 1), -0.1))
            L.append(lab[-max(part)[1]] if dry else -1)
            continue
        px, py = x - ox, y - oy
        best = max(((f, -k) for f, k in ((g.grows(k, px, py), k) for k, r in reach.items() if r[0] <= px <= r[2] and r[1] <= py <= r[3]) if f is not None), default=(None, 0))
        rest = alone.grows(0, px, py) if alone and not (best[0] or 0) > 0 else None
        out.append((c, x, y, math.hypot(x - min(w, max(0.0, x)), y - min(h, max(0.0, y))), max((f for f in (best[0], rest) if f is not None), default=None)))
        near.append(-1)
        Z.append(0.0)
        L.append(-best[1] if (best[0] or 0) > 0 else -3 if (rest or 0) > 0 else -1)
    mx, my = m["nx"], m["ny"]
    if alone:
        off, _ = P.spread([c for c, v in enumerate(L) if v >= 0], mx, my, sq, PATH * gap * size)
        L = [-1 if v == -3 and near[c] < 0 and off[c] < gap * size else v for c, v in enumerate(L)]
    for part in [part for k in [*grown, -3] for part in P.pieces([v == k for v in L], mx, my) if not any(near[c] >= 0 for c in part)]:
        for c in part:                              # what hangs on nothing is no part of its land
            L[c] = -1
    to_land, _ = P.spread([c for c, v in enumerate(L) if v != -1], mx, my, sq, 300.0 * size / km)
    to_sea, _ = P.spread([c for c, v in enumerate(L) if v == -1], mx, my, sq)
    km2 = km / size                                 # km of a unit of the wider map
    deep = sorted(v for v in z if v < 0)
    deep = min(deep[len(deep) // 3], -4000.0 if deep[0] < -2500.0 else -650.0) if deep else -4000.0
    for c, x, y, off, f in out:
        v, off = mean(L[c], x, y, off), off * km
        if L[c] != -1:                              # the ground along the frame goes on and comes down to the coast; hills grow on it
            d, new = to_sea[c] * km2, 1.0 - math.exp(-off / HILLS_KM)
            own = RISE_M * (1.0 - math.exp(-d / 400.0)) * (1.0 + 1.6 * G.fbm(s["seed"] + 229, x * km, y * km, 1 / 700.0, 4))
            far, high = math.exp(-off / CHAIN_KM), chain(L[c], x, y, off / km)
            v = 0.0 if v is None else v + (high - v) * far if high is not None else v
            v *= 1.0 + 1.8 * min(1.0, off / (2 * sp * km)) * G.fbm(s["seed"] + 239, x * km, y * km, 1 / 260.0, 4)        # peaks and passes
            Z[c] = round(max(5.0, v * d / (d + 0.3 * off) + own * new * min(1.0, 0.3 + d / 150.0)), 1)
        else:                                       # a shelf, its slope and the deep sea
            d = to_land[c] * km2
            own = -150.0 - 500.0 * d / 100.0 if d < 100.0 else max(deep, -650.0 + (deep + 650.0) * (d - 100.0) / 150.0)
            near_by = math.exp(-off / HILLS_KM)
            Z[c] = min(-0.1, round(own if v is None else v * near_by + own * (1.0 - near_by), 1))
        if f is not None and (f > 0) == (L[c] != -1) and any(near[o] < 0 and (L[o] == -1) != (L[c] == -1) for o, _ in P.around(c, mx, my)):
            Z[c] = round(math.copysign(max(0.5, SHORE_M * abs(f) / sp), f), 1)      # the coast is drawn where the ground crosses the sea level: there, between two cells
    tx, ty = size * (ox + left) - (m["gx0"] - 0.5) * sq, size * (oy + up) - (m["gy0"] - 0.5) * sq
    lat = lambda y: round(min(90.0, max(-90.0, top + (low - top) * y / h)), 3)      # noqa: E731
    return dict(M=m, z=Z, lab=L, lakes=[c for c, o in enumerate(near) if o in lakes and Z[c] >= 0], near=near, inner=inner, size=size,
                mesh=dict(seed=s["mesh"]["seed"], frame=frame, cells=cells), band=[lat(-up), lat(h + down)], km=round(sq * km2, 6),
                to=lambda x, y: (size * x + tx, size * y + ty))


def moved(g, W):
    """A motion between places of the map, as one between places of the wider map."""
    c, s = math.cos(g[0]), math.sin(g[0])
    (tx, ty), f = W["to"](0.0, 0.0), W["size"]
    return g[0], f * g[1] + tx - c * tx + s * ty, f * g[2] + ty - s * tx - c * ty


def _inside(dj):
    """(cell of the map, cell of the wider map) for every place of the wider map inside the frame of the map."""
    s, t = dj["start"], dj["wide"]
    x0, y0, x1, y1 = t["inner"]
    (W, H), nx, ny = t["mesh"]["frame"], t["nx"], t["ny"]
    out = []
    for c in range(nx * ny):
        x, y = c % nx * W / (nx - 1.0), c // nx * H / (ny - 1.0)
        if x0 <= x <= x1 and y0 <= y <= y1:
            i, j = round((x - x0) / (x1 - x0) * (s["nx"] - 1)), round((y - y0) / (y1 - y0) * (s["ny"] - 1))
            out.append((j * s["nx"] + i, c))
    return out


def named(names, dj):
    """Names of the map with their cells on the wider map."""
    at = {}
    for o, c in _inside(dj):
        at.setdefault(o, []).append(c)
    return [dict(e, cells=sorted(c for o in e["cells"] for c in at.get(o, ()))) for e in names]


def kept(dj):
    """Percent of the cells of the map, those at its frame and at a coast aside, that are land, or sea, on the wider map as well. A coast
    moves by less than a cell when it is read off onto other cells, so all of them should be."""
    import mpw_import
    s, t = dj["start"], dj["wide"]
    M, m = (mpw_import.make_mesh(q["mesh"]["seed"], *q["mesh"]["frame"], q["mesh"]["cells"]) for q in (s, t))
    grid, size, z, hit, all_ = G.Grid(m["X"], m["Y"], m["sp"]), (t["inner"][2] - t["inner"][0]) / s["mesh"]["frame"][0], s["z"], 0, 0
    for c, (x, y) in enumerate(zip(M["X"], M["Y"])):
        ring = list(P.around(c, s["nx"], s["ny"]))
        if len(ring) == 8 and all((z[o] >= 0) == (z[c] >= 0) for o, _ in ring):
            all_ += 1
            hit += (z[c] >= 0) == (t["z"][grid.near(t["inner"][0] + x * size, t["inner"][1] + y * size, 1)[0][1]] >= 0)
    return 100.0 * hit / max(1, all_)
