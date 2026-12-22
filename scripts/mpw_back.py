"""mapwright way back: the lands of a map put together again as one continent (wishlist W14). Standard library only.

  pieces   every land is one; two lands that hang together by a narrow neck are two. Islands ride with the land beside them
  fit      a piece shifts and turns until coasts that face each other across a sea lie side by side with small gaps and small
           overlaps (after Bullard, Everett and Smith 1965). Coasts with mountains behind them count less
  order    going back, the seas close one after the other, the narrowest first; the age of a sea is its width over the speed
  way      each part shifts and turns evenly, about one point as on a globe, from where it lay to where it lies today
  ground   the land keeps the heights of today; between two pieces lies low land that sinks once they part
A guess, not a finding: a made-up map has no past, and its coasts fit by chance. The map is flat. Motions are kept as
(turn, shift x, shift y) in map units from the corner of the first cell, y down.
"""
import math
import os

import mpw_gen as G
import mpw_human
import mpw_plates as P

VERSION = "back-1"
NECK = 0.65             # two lands are two pieces when the neck is thinner than this share of the smaller one's half width
LEAST = 0.03            # share of all land a piece needs; smaller lands ride with a neighbour
RIDE_KM = 250.0         # an island this near to a piece rides with it; one further out has come up since
TURN = 60.0             # most degrees a piece may turn against another
MOST = 12               # pieces at most; the smallest others ride too
GAP_KM, GAP = 150.0, 0.0225     # coasts that lay together are this far apart, or this share of a small map: the shelf, stretched since
TOL_KM, TOL = 107.0, 0.016      # give or take
STEEP = 0.5             # how much less a coast with mountains behind it counts
OVER = 0.5              # how much land over land counts against a fit
EASY = 60.0             # degrees of turn that halve the worth of a fit
FINAL = 2               # arrangements that are fine-tuned, the best of them wins
LONG = 0.4              # way, as a share of the width of the map, that halves it too


# ------------------------------------------------------------------ what the pieces are
def lobes(land, nx, ny, sp, least, neck=NECK):
    """Label of every land cell, -1 elsewhere: lands, cut where they hang together by a narrow neck. least: cells of a piece."""
    wet = [c for c in range(nx * ny) if not land[c]]
    deep, _ = P.spread(wet, nx, ny, sp) if wet else ([1e9] * (nx * ny), None)
    lab, boss, peak, size = [-1] * (nx * ny), [], [], []

    def root(k):
        while boss[k] != k:
            boss[k] = boss[boss[k]]
            k = boss[k]
        return k
    for c in sorted((c for c in range(nx * ny) if land[c]), key=lambda c: (-deep[c], c)):
        near, best = [], None
        for o, far in P.around(c, nx, ny):
            if lab[o] >= 0:
                if root(lab[o]) not in near:
                    near.append(root(lab[o]))
                if best is None or ((deep[o] - deep[c]) / far, -o) > best[0]:
                    best = ((deep[o] - deep[c]) / far, -o), lab[o]
        if not near:
            lab[c] = len(boss)
            boss.append(lab[c])
            peak.append(deep[c])
            size.append(1)
            continue
        near.sort(key=lambda k: (-peak[k], k))
        a = near[0]
        for b in near[1:]:
            if size[b] < least or size[a] < least or deep[c] >= neck * min(peak[a], peak[b]):
                a, b = (a, b) if peak[a] >= peak[b] else (b, a)
                boss[b] = a
                size[a] += size[b]
        lab[c] = root(best[1])                      # uphill, so a coast goes with the land behind it
        size[lab[c]] += 1
    return [root(k) if k >= 0 else -1 for k in lab]


def pieces(z, nx, ny, sp, km, plate=None, neck=NECK):
    """(piece of every land cell, how many): -1 is sea, -3 an island too far out to ride along. z: heights in metres. km: of one
    map unit. plate: the plate of every cell, when plates say what the pieces are. The largest piece is 0."""
    n = nx * ny
    land = [v >= 0 for v in z]
    least = max(12, LEAST * sum(land))
    lab = [p if v else -1 for p, v in zip(plate, land)] if plate else lobes(land, nx, ny, sp, least, neck)
    size = {}
    for k in lab:
        if k >= 0:
            size[k] = size.get(k, 0) + 1
    big = sorted((k for k, v in size.items() if v >= least), key=lambda k: (-size[k], k))[:MOST]
    new = {k: i for i, k in enumerate(big)}
    lab = [new.get(k, -2 if k >= 0 else -1) for k in lab]
    # what is too small: a lobe goes to the piece it touches, an island to the nearest one within reach
    far, near = P.spread([c for c in range(n) if lab[c] >= 0], nx, ny, sp) if big else ([0.0] * n, [-1] * n)
    for part in P.pieces([k == -2 for k in lab], nx, ny):
        c = min(part, key=lambda c: (far[c], c))
        k = lab[near[c]] if big and far[c] * km <= RIDE_KM else -1
        for o in part:
            lab[o] = k if k >= 0 else -3
    return lab, len(big)


# ------------------------------------------------------------------ rigid motions of the plane: (turn, shift x, shift y)
STILL = (0.0, 0.0, 0.0)


def put(g, x, y):
    c, s = math.cos(g[0]), math.sin(g[0])
    return c * x - s * y + g[1], s * x + c * y + g[2]


def after(g, h):
    """First h, then g."""
    return (g[0] + h[0],) + put(g, h[1], h[2])


def undo(g):
    c, s = math.cos(g[0]), math.sin(g[0])
    return (-g[0], -(c * g[1] + s * g[2]), s * g[1] - c * g[2])


def about(t, px, py, qx, qy):
    """Turn by t and bring the point p to q."""
    c, s = math.cos(t), math.sin(t)
    return (t, qx - c * px + s * py, qy - s * px - c * py)


def share(g, f):
    """The share f of a motion, gone evenly: a turn about the point it leaves in place, or a straight shift."""
    if f >= 1.0:
        return g
    if abs(g[0]) < 1e-3:
        return (g[0] * f, g[1] * f, g[2] * f)
    a, b = 1.0 - math.cos(g[0]), math.sin(g[0])
    px, py = (a * g[1] - b * g[2]) / (2 * a), (b * g[1] + a * g[2]) / (2 * a)
    return about(g[0] * f, px, py, px, py)


def nearest(pairs):
    """The motion that brings the first points of the pairs as near as possible to the second (least squares)."""
    n = float(len(pairs))
    ax, ay, bx, by = (sum(p[i][k] for p in pairs) / n for i, k in ((0, 0), (0, 1), (1, 0), (1, 1)))
    s = sum((a[0] - ax) * (b[1] - by) - (a[1] - ay) * (b[0] - bx) for a, b in pairs)
    c = sum((a[0] - ax) * (b[0] - bx) + (a[1] - ay) * (b[1] - by) for a, b in pairs)
    return about(math.atan2(s, c), ax, ay, bx, by)


# ------------------------------------------------------------------ the shape of a piece
class Shape:
    """One piece: its cells, its edge as points with outward normals, and how far every place is from that edge."""

    def __init__(self, k, lab, z, nx, ny, sp, km):
        self.k, self.nx, self.ny, self.sp = k, nx, ny, sp
        n = nx * ny
        self.cells = [c for c, v in enumerate(lab) if v == k]
        inside = [v == k for v in lab]
        out, _ = P.spread(self.cells, nx, ny, sp)
        inn, _ = P.spread([c for c in range(n) if not inside[c]], nx, ny, sp)
        self.d = [a - 0.5 * sp if a > 0 else 0.5 * sp - b for a, b in zip(out, inn)]
        soft = P.blur(self.d, nx, ny, 1)
        self.gx, self.gy = [0.0] * n, [0.0] * n
        for c in range(n):
            i, j = c % nx, c // nx
            a = soft[c + (i < nx - 1)] - soft[c - (i > 0)]
            b = soft[c + nx * (j < ny - 1)] - soft[c - nx * (j > 0)]
            t = math.hypot(a, b) or 1.0
            self.gx[c], self.gy[c] = a / t, b / t
        self.coast, spot = [], []           # (x, y, normal x, normal y, length, weight)
        reach = max(1, int(round(200.0 / km / sp)))
        for c in self.cells:
            i, j = c % nx, c // nx
            for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                if not (0 <= i + a < nx and 0 <= j + b < ny):
                    continue                # the land goes on beyond the map
                o = c + a + b * nx
                if lab[o] >= 0:
                    continue                # where two pieces hang together there is no coast
                u, v = self.gx[c] + self.gx[o], self.gy[c] + self.gy[o]
                t = math.hypot(u, v) or 1.0
                u, v = u / t, v / t
                run = max(0.0, u * a + v * b) * sp
                if run <= 0:
                    continue
                high = 0.0                  # the highest ground within 200 km behind the coast
                for q in range(reach + 1):
                    p, r = int(round(i - u * q)), int(round(j - v * q))
                    if 0 <= p < nx and 0 <= r < ny and inside[r * nx + p]:
                        high = max(high, z[r * nx + p])
                self.coast.append(((i + 0.5 * a + 0.5) * sp, (j + 0.5 * b + 0.5) * sp, u, v, run,
                                   1.0 - STEEP * min(1.0, max(0.0, (high - 800.0) / 1200.0))))
                spot.append(c)
        self.length = sum(p[4] for p in self.coast)
        self.area = len(self.cells) * sp * sp
        self.x = sum(c % nx + 0.5 for c in self.cells) / len(self.cells) * sp
        self.y = sum(c // nx + 0.5 for c in self.cells) / len(self.cells) * sp
        weight = {}
        for c, p in zip(spot, self.coast):
            weight[c] = max(weight.get(c, 0.0), p[5])
        _, near = P.spread(sorted(weight), nx, ny, sp) if weight else (None, [-1] * n)
        self.w = [weight.get(c, 1.0) for c in near]

    def at(self, x, y):
        """(distance from the edge, less than 0 inside; the nearest cell) at a place; far off the map (None, None)."""
        i, j = x / self.sp - 0.5, y / self.sp - 0.5
        a, b = int(i // 1), int(j // 1)
        nx, ny = self.nx, self.ny
        if a < 0 or b < 0 or a >= nx - 1 or b >= ny - 1:            # beyond the map: from the nearest cell on its rim
            p, q = min(nx - 1, max(0, int(round(i)))), min(ny - 1, max(0, int(round(j))))
            off = math.hypot(i - p, j - q) * self.sp
            return (None, None) if off > 0.6 * nx * self.sp else (max(self.d[q * nx + p], 0.0) + off, q * nx + p)
        u, v, d, c = i - a, j - b, self.d, b * nx + a
        return ((d[c] * (1 - u) + d[c + 1] * u) * (1 - v) + (d[c + nx] * (1 - u) + d[c + nx + 1] * u) * v,
                c + (u > 0.5) + (nx if v > 0.5 else 0))


# ------------------------------------------------------------------ the fit of two blocks
class Block:
    """Pieces that lie together: each with its motion from the map of today."""

    def __init__(self, parts):
        self.parts = parts                  # [(Shape, motion)]
        self.area = sum(p.area for p, _ in parts)
        self.back = [(p, undo(g), math.cos(g[0]), math.sin(g[0])) for p, g in parts]

    def at(self, x, y):
        """(distance, outward normal, weight of the coast nearest) at a place."""
        best = None
        for p, h, c, s in self.back:
            d, o = p.at(*put(h, x, y))
            if d is not None and (best is None or d < best[0]):
                best = d, p, o, c, s
        if best is None:
            return None
        d, p, o, c, s = best
        return d, c * p.gx[o] - s * p.gy[o], s * p.gx[o] + c * p.gy[o], p.w[o]

    def edge(self, gap):
        """The coast that is still free: not beside another piece of the block."""
        out = []
        for i, (p, g) in enumerate(self.parts):
            c, s = math.cos(g[0]), math.sin(g[0])
            others = Block([q for k, q in enumerate(self.parts) if k != i]) if len(self.parts) > 1 else None
            for x, y, u, v, run, w in p.coast:
                X, Y = put(g, x, y)
                if others:
                    t = others.at(X, Y)
                    if t and t[0] < gap:
                        continue
                out.append((X, Y, c * u - s * v, s * u + c * v, run, w))
        return out

    def middle(self):
        x = y = 0.0
        for p, g in self.parts:
            a, b = put(g, p.x, p.y)
            x += a * p.area
            y += b * p.area
        return x / self.area, y / self.area


def thin(coast, gap):
    """Points of a coast no closer than gap to each other."""
    out = []
    for p in coast:
        if all(abs(p[0] - q[0]) + abs(p[1] - q[1]) > gap for q in out):
            out.append(p)
    return out


def contact(A, coast, g, gap, tol):
    """Length of coast that lies beside block A when moved by g, at the distance gap (give or take tol) and facing it."""
    c, s = math.cos(g[0]), math.sin(g[0])
    tot = 0.0
    for x, y, u, v, run, w in coast:
        t = A.at(c * x - s * y + g[1], s * x + c * y + g[2])
        if t is None:
            continue
        e = (t[0] - gap) / tol
        if e > 2.5:
            continue
        if t[0] < -0.25 * tol:              # land over land
            tot -= run * min(3.0, -t[0] / tol) * OVER
            continue
        face = -(t[1] * (c * u - s * v) + t[2] * (s * u + c * v))
        if face > 0:
            tot += run * w * t[3] * face * math.exp(-e * e)
    return tot


def liking(v, g, a, b, wide):
    """The worth of a fit of b to a by the motion g (a, b: the middles of the two): a turn or a long way makes it less likely."""
    if v <= 0:
        return v
    p, q = put(g, *b), put(undo(g), *a)
    way = 0.5 * (math.hypot(p[0] - b[0], p[1] - b[1]) + math.hypot(q[0] - a[0], q[1] - a[1]))
    return v / (1.0 + (math.degrees(g[0]) / EASY) ** 2) / (1.0 + (way / (LONG * wide)) ** 2)


def fits(A, B, land, nx, sp, gap, tol, most=8):
    """The best ways to lay block B against block A: [(score, motion of B)], the best first. land: cells no line of sight may cross."""
    free = 2.5 * tol + gap
    ca, cb = A.edge(free), B.edge(free)
    step = max(2.0 * sp, (sum(p[4] for p in ca) + sum(p[4] for p in cb)) / 150.0)
    sa, sb, quick = thin(ca, step), thin(cb, step), cb[::max(1, len(cb) // 60)]
    mid, (mx, my), out = A.middle(), B.middle(), []
    worth = lambda coast, g, tol: liking(contact(A, coast, g, gap, tol), g, mid, (mx, my), nx * sp)      # noqa: E731
    for bx, by, bu, bv, _, bw in sb:
        for ax, ay, au, av, _, aw in sa:
            dx, dy = ax - bx, ay - by
            far = math.hypot(dx, dy)
            if far < 1e-9 or bu * dx + bv * dy < 0.2 * far or -(au * dx + av * dy) < 0.2 * far:
                continue                    # they do not face each other
            t = math.atan2(-av, -au) - math.atan2(bv, bu)
            t = (t + math.pi) % (2 * math.pi) - math.pi
            if abs(t) > math.radians(TURN):
                continue
            k, clear = int(far / sp / 1.5), True
            for q in range(1, k):
                f = q / float(k)
                if 1.6 * sp < f * far < far - 1.6 * sp and land[int((by + f * dy) / sp) * nx + int((bx + f * dx) / sp)]:
                    clear = False
                    break
            if clear:
                g = about(t, bx, by, ax + au * gap, ay + av * gap)
                out.append((worth(quick, g, 1.5 * tol), g))
    out.sort(key=lambda e: (-e[0], e[1]))
    keep = []
    for v, g in out:
        x, y = put(g, mx, my)
        if all(math.hypot(x - p, y - q) > 3 * sp or abs(g[0] - t) > 0.12 for _, t, p, q in keep):
            keep.append((v, g[0], x, y))
            if len(keep) >= most:
                break
    done = []
    for _, t, x, y in keep:
        best = [worth(cb, about(t, mx, my, x, y), tol), t, x, y]
        turn, move = 0.1, 2.0 * sp
        while move > 0.2 * sp:
            for a, b, c in ((turn, 0, 0), (-turn, 0, 0), (0, move, 0), (0, -move, 0), (0, 0, move), (0, 0, -move)):
                T = best[1] + a, best[2] + b, best[3] + c
                if abs(T[0]) <= math.radians(TURN):
                    v = worth(cb, about(T[0], mx, my, T[1], T[2]), tol)
                    if v > best[0] + 1e-9:
                        best = [v, *T]
                        break
            else:
                turn, move = turn / 2, move / 2
        done.append((best[0], about(best[1], mx, my, best[2], best[3])))
    return sorted(done, key=lambda e: (-e[0], e[1]))


# ------------------------------------------------------------------ all pieces together
def touching(lab, nx, ny, sp):
    """Where two pieces hang together on the map: {(i, j): [(x, y)]}, one point for each cell of the border."""
    out = {}
    for c, k in enumerate(lab):
        for o in ((c + 1,) if c % nx < nx - 1 else ()) + ((c + nx,) if c + nx < nx * ny else ()):
            if k >= 0 and lab[o] >= 0 and lab[o] != k:
                out.setdefault((min(k, lab[o]), max(k, lab[o])), []).append(
                    ((c % nx + o % nx + 1) * 0.5 * sp, (c // nx + o // nx + 1) * 0.5 * sp))
    return out


def slide(block, p, gap, sp):
    """A piece with no coast to match goes straight to the others until it is a gap away."""
    mx, my = block.middle()
    far = math.hypot(mx - p.x, my - p.y) or 1.0
    ux, uy, s = (mx - p.x) / far, (my - p.y) / far, 0.0
    while s < far:
        d = [t[0] for t in (block.at(q[0] + ux * s, q[1] + uy * s) for q in p.coast[::2]) if t]
        if d and min(d) <= gap:
            break
        s += max(0.25 * sp, 0.5 * (min(d) - gap)) if d else sp
    return (0.0, ux * s, uy * s)


def assemble(shapes, land, nx, sp, gap, tol, joined=None, beam=8, most=8):
    """Where every piece lies when all seas are closed: a motion for each from the map of today, in the frame of piece 0.
    joined: where pieces hang together today (touching)."""
    n, joined = len(shapes), joined or {}
    one = [Block([(p, STILL)]) for p in shapes]
    quick = [p.coast[::max(1, len(p.coast) // 60)] for p in shapes]
    for k, p in enumerate(shapes):              # the few points stand for the whole coast
        part = sum(q[4] for q in quick[k]) or 1.0
        quick[k] = [q[:4] + (q[4] * p.length / part, q[5]) for q in quick[k]]
    ways = {}
    for i in range(n):
        for j in range(i + 1, n):
            f = [g for _, g in fits(one[i], one[j], land, nx, sp, gap, tol, most)] + ([STILL] if (i, j) in joined else [])
            ways[(i, j)], ways[(j, i)] = f, [undo(g) for g in f]

    def worth(i, j, at, coasts):
        """How well two placed pieces lie together. A border they share today counts as long as it stays closed."""
        if i > j:
            i, j = j, i
        g = after(undo(at[i]), at[j])
        v = contact(one[i], coasts[j], g, gap, tol)
        for x, y in joined.get((i, j), ()):
            a, b = put(g, x, y)
            v += sp * math.exp(-((a - x) ** 2 + (b - y) ** 2) / tol ** 2)
        return liking(v, g, (shapes[i].x, shapes[i].y), (shapes[j].x, shapes[j].y), nx * sp)
    states = [(0.0, {0: STILL})]
    for _ in range(n - 1):
        new = []
        for v, at in states:
            for j in range(n):
                if j in at:
                    continue
                for i in sorted(at):
                    for g in ways[(i, j)]:
                        to = dict(at)
                        to[j] = after(at[i], g)
                        new.append((v + sum(worth(o, j, to, quick) for o in at), to))
        if not new:                             # no coast faces any that is placed: the nearest piece slides up
            v, at = states[0]
            block = Block([(shapes[i], at[i]) for i in sorted(at)])
            j = min((j for j in range(n) if j not in at), key=lambda j: (math.dist(block.middle(), (shapes[j].x, shapes[j].y)), j))
            new = [(v, {**at, j: slide(block, shapes[j], gap, sp)})]
        new.sort(key=lambda e: (-e[0], sorted(e[1].items())))
        states = []
        for v, at in new:                       # different ones only
            if all(set(at) != set(o) or any(math.hypot(at[k][1] - o[k][1], at[k][2] - o[k][2]) > 3 * sp or abs(at[k][0] - o[k][0]) > 0.1 for k in at)
                   for _, o in states):
                states.append((v, at))
                if len(states) >= beam:
                    break
    full = [p.coast for p in shapes]
    total = lambda at: sum(worth(i, j, at, full) for i in at for j in at if i < j)      # noqa: E731
    done = []
    for v, k in sorted(((total(at), -k) for k, (_, at) in enumerate(states)), reverse=True)[:FINAL]:
        at = settle(shapes, states[-k][1], worth, full, sp)
        done.append((total(at), k, at))
    return max(done, key=lambda t: t[:2])[2]


def settle(shapes, at, worth, coasts, sp):
    """Move and turn every piece but the largest a little until the whole lies best."""
    at, turn, move = dict(at), 0.06, 1.5 * sp
    while move > 0.3 * sp:
        still = True
        for j in sorted(at, reverse=True)[:-1]:
            p, mine = shapes[j], lambda g: sum(worth(o, j, {**at, j: g}, coasts) for o in at if o != j)      # noqa: B023, E731
            x, y = put(at[j], p.x, p.y)
            t, v = at[j][0], mine(at[j])
            for a, b, c in ((turn, 0, 0), (-turn, 0, 0), (0, move, 0), (0, -move, 0), (0, 0, move), (0, 0, -move)):
                g = about(t + a, p.x, p.y, x + b, y + c)
                if mine(g) > v + 1e-6:
                    at[j], still = g, False
                    break
        if still:
            turn, move = turn / 2, move / 2
    return at


# ------------------------------------------------------------------ which sea opened when, and the way of every piece
def seams(shapes, at, gap, tol, sp, joined):
    """Where two pieces lay side by side: for each pair the points of the crack, each (length, distance between the coasts then,
    distance today, place on the first piece, place on the second)."""
    out = {}
    for i in range(len(shapes)):
        for j in range(i + 1, len(shapes)):
            g, rows = after(undo(at[i]), at[j]), []
            c, s = math.cos(g[0]), math.sin(g[0])
            for x, y, u, v, run, _ in shapes[j].coast:
                X, Y = put(g, x, y)
                d, o = shapes[i].at(X, Y)
                if d is None or d > gap + 1.5 * tol or -(shapes[i].gx[o] * (c * u - s * v) + shapes[i].gy[o] * (s * u + c * v)) < 0.3:
                    continue
                rows.append((run, max(d, 0.0), math.hypot(X - x, Y - y), (X, Y), (x, y)))
            for x, y in joined.get((i, j), ()):
                X, Y = put(g, x, y)
                rows.append((sp, 0.0, math.hypot(X - x, Y - y), (X, Y), (x, y)))
            if sum(r[0] for r in rows) >= max(3 * sp, 0.02 * min(shapes[i].length, shapes[j].length)):
                out[(i, j)] = rows
    return out


def order(shapes, at, cracks):
    """The seas from the one that opened last to the one that opened first: [dict(kids, parts, wide)]. wide: how far apart the two
    sides lie today, in map units, and at least as far as the seas within them."""
    nodes, live = [], {k: ([k], 0.0) for k in range(len(shapes))}
    while len(live) > 1:
        best = None
        for a in sorted(live):
            for b in sorted(live):
                if a < b:
                    rows = [r for (i, j), q in cracks.items() if (i in live[a][0]) != (j in live[a][0]) and (i in live[b][0]) != (j in live[b][0]) for r in q]
                    if rows:
                        key = (0, sum(r[0] * r[2] for r in rows) / sum(r[0] for r in rows), a, b)
                    else:                       # they do not touch: how far their nearest pieces have come
                        key = (1, min(math.dist(put(at[i], shapes[j].x, shapes[j].y), put(at[j], shapes[j].x, shapes[j].y)) for i in live[a][0] for j in live[b][0]), a, b)
                    best = min(best or key, key)
        _, wide, a, b = best
        wide = max(wide, live[a][1], live[b][1])
        nodes.append(dict(kids=[a, b], parts=[sorted(live[a][0]), sorted(live[b][0])], wide=wide))
        live[len(shapes) + len(nodes) - 1] = (live.pop(a)[0] + live.pop(b)[0], wide)
    return nodes


def travels(shapes, at, nodes, ages, box):
    """For each piece the motions that carry it from today to where it lay, the outermost first: [(motion, age at which it is done)].
    Every group of pieces moves about its own middle, so nothing drifts away as a whole. box: width and height of the map."""
    n = len(shapes)
    spots = [[((c % p.nx + 0.5) * p.sp, (c // p.nx + 0.5) * p.sp) for c in p.cells[::max(1, len(p.cells) // 150)]] for p in shapes]
    weigh = [max(1, int(round(8.0 * p.area / shapes[0].area))) for p in shapes]     # few points stand for a small piece
    place = [undo(at[k]) for k in range(n)]
    for e in nodes:
        place.append(nearest([(put(at[k], *q), q) for k in sorted(e["parts"][0] + e["parts"][1]) for q in spots[k][::max(1, 8 // weigh[k])]]))
    far = [put(after(place[-1], at[k]), *q) for k in range(n) for q in spots[k]]
    move = []
    for i in (0, 1):                            # the continent as a whole stays on the map
        low, high = min(p[i] for p in far), max(p[i] for p in far)
        edge = 0.03 * box[i]
        move.append((box[i] - low - high) / 2 if high - low > box[i] - 2 * edge else max(0.0, edge - low) + min(0.0, box[i] - edge - high))
    place[-1] = after((0.0, *move), place[-1])
    out = {k: [] for k in range(n)}

    def down(node, way):
        if node < n:
            out[node] = way
            return
        e = nodes[node - n]
        for kid in e["kids"]:
            down(kid, way + [(after(place[node], undo(place[kid])), ages[node - n])])
    down(n + len(nodes) - 1, [])
    return [out[k] for k in range(n)]


def where(way, t):
    """The motion that brings a piece from today to where it lay t million years ago."""
    g = STILL
    if t > 0:
        for m, age in way:
            g = after(g, share(m, t / age if age > 0 else 1.0))
    return g


# ------------------------------------------------------------------ the ground at any time
LAND, SEAM, NEW, OLD, SHELF = range(5)
SHELF_KM = 100.0        # shallow sea beside a piece that travels with it
RIFT = 0.25             # share of its opening after which a crack has sunk under the sea
WAS = 80.0              # million years: the sea floor around the continent is this much older than the break


class Past:
    """The map of today, its pieces and their ways: gives the ground of any time in between."""

    def __init__(self, M, z, lab, shapes, ways, nodes, ages, km, gap, seed):
        self.M, self.z, self.lab, self.shapes, self.ways, self.nodes, self.ages = M, z, lab, shapes, ways, nodes, ages
        self.km, self.gap, self.seed, self.total = km, gap, seed, ages[-1]
        nx, ny, sp = M["nx"], M["ny"], M["sp"]
        self.nx, self.ny, self.sp = nx, ny, sp
        _, near = P.spread([c for c, k in enumerate(lab) if k >= 0], nx, ny, sp)
        self.own = [lab[c] for c in near]                       # the sea too goes with the nearest piece
        self.top = [-3000.0 if k == -3 else v for k, v in zip(lab, z)]      # islands far out are not there yet
        self.closed = [where(w, self.total) for w in ways]
        self.open = [undo(g) for g in self.closed]
        self.when = {}                                          # how long ago two pieces parted
        for e, age in zip(nodes, ages):
            for i in e["parts"][0]:
                for j in e["parts"][1]:
                    self.when[(i, j)] = self.when[(j, i)] = age

    def ground(self, k, x, y):
        """Metres of piece k at a place of today's map, its coast between land and sea points. Beyond the frame land runs out."""
        i, j, nx, ny = x / self.sp - 0.5, y / self.sp - 0.5, self.nx, self.ny
        a, b = int(i // 1), int(j // 1)
        if a < 0 or b < 0 or a >= nx - 1 or b >= ny - 1:
            p, q = min(nx - 1, max(0, int(round(i)))), min(ny - 1, max(0, int(round(j))))
            c, off = q * nx + p, math.hypot(i - p, j - q) * self.sp
            v = self.top[c] if self.own[c] == k else -200.0
            if v < 0 or off < 0.6 * self.sp:
                return v
            reach = nx * self.sp * (0.015 + 0.13 * G.vnoise(self.seed + 71, x / (0.05 * nx * self.sp), y / (0.05 * nx * self.sp)))
            return v * (1.0 - off / reach) if off < reach else -200.0
        u, v, s, own, top, c = i - a, j - b, 0.0, self.own, self.top, b * nx + a
        for o, w in ((c, (1 - u) * (1 - v)), (c + 1, u * (1 - v)), (c + nx, (1 - u) * v), (c + nx + 1, u * v)):
            s += w * (top[o] if own[o] == k else min(top[o], -200.0))
        return s

    def scene(self, t):
        """The map t million years ago: metres, piece, what it is (LAND, SEAM, NEW, OLD, SHELF) and whether it lay between two
        pieces, for every cell; and how many cells of land lie under other land."""
        from mpw_drift import depth
        M, sp, n, gap = self.M, self.sp, len(self.shapes), self.gap
        back = [undo(where(w, t)) for w in self.ways]
        ox, oy = M["gx0"] * sp, M["gy0"] * sp
        shelf, soft = SHELF_KM / self.km, 60.0 / self.km
        z, who, what, mid, double = [], [], [], [], 0
        for c in range(self.nx * self.ny):
            x, y = M["X"][c] - ox, M["Y"][c] - oy
            top, best, first, second = None, -1, (1e18, -1, 0.0, 0.0, 0), (1e18, -1)
            for k in range(n):
                X, Y = put(back[k], x, y)
                d, o = self.shapes[k].at(X, Y)
                if d is None:
                    continue
                if d < first[0]:
                    first, second = (d, k, X, Y, o), first[:2]
                elif d < second[0]:
                    second = (d, k)
                if d < 3 * sp or not (0 <= X < self.nx * sp and 0 <= Y < self.ny * sp):
                    h = self.ground(k, X, Y)
                    if h >= 0:
                        double += top is not None
                        if top is None or h > top:
                            top, best = h, k
            if top is not None:
                z.append(top)
                who.append(best)
                what.append(LAND)
                mid.append(True)
                continue
            d, k, X, Y, _ = first
            who.append(k)
            a, b = put(self.closed[k], X, Y)            # where this place lay before the break, and what lay beside it
            o, j = min((self.shapes[q].at(*put(self.open[q], a, b))[0] or 1e18, q) for q in range(n) if q != k)
            between = o < d or d + o <= 2.2 * gap
            mid.append(between)
            age = self.when[(k, j)]
            sunk = min(1.0, max(0.0, age - t) / (RIFT * age)) if age > 0 else 0.0
            if d + o <= 2.2 * gap and d <= 1.1 * gap and sunk < 1.0:
                rise = 40.0 + 260.0 * G.fbm(self.seed + 73, a * self.km / 900.0, b * self.km / 900.0, 1.0, 3) ** 2
                z.append(rise * (1 - sunk) - 250.0 * sunk)
                what.append(SEAM)
            elif d <= shelf and (between or self.at_shelf(X, Y)):
                z.append(-150.0 - 500.0 * max(0.0, d) / shelf)
                what.append(SHELF)
            elif o < d:                                 # the other side was here: the floor has come up since
                far = second[0] if second[1] >= 0 else d
                z.append(-1000.0 * depth(max(0.0, age - t) * max(0.0, far - d) / max(1e-9, far + d)))
                what.append(NEW)
            else:
                z.append(-1000.0 * depth(self.total - t + WAS) * min(1.0, 0.35 + 0.65 * d / (shelf + soft)))
                what.append(OLD)
        return dict(t=self.total - t, z=z, who=who, what=what, mid=mid, double=double)

    def at_shelf(self, x, y):
        """Whether the sea is shallow there on the map of today."""
        i, j = min(self.nx - 1, max(0, int(x / self.sp))), min(self.ny - 1, max(0, int(y / self.sp)))
        return self.z[j * self.nx + i] >= -1000.0

    def cracks(self, f):
        """Edges of the mesh along the cracks of a scene, those still closed and those that have opened."""
        m = dict(nx=self.nx, ny=self.ny, x=self.M["X"], y=self.M["Y"])
        out = {"closed": [], "open": []}
        for e in P.edges_of(f["who"], m):
            a, b = e[0], e[1]
            if f["mid"][a] and f["mid"][b]:
                age = self.when.get((f["who"][a], f["who"][b]), 0.0)
                if age > 0:
                    out["open" if self.total - f["t"] < age - 1e-6 else "closed"].append((a, b, 0))
        return out
