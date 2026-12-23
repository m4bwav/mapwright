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
BEYOND = "back-3"       # with the lands completed beyond the frame, and islands that are left out drawn without a colour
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
ELSE, SPUN = 0.6, 40.0  # another guess: a land lies elsewhere by this share of its width, or turned by so many degrees more
BESIDE = 0.15           # ... seen from a land that it shares this much of its coast with
TRIES, ROUNDS = 8, 12   # pairs of lands, those that fit best first, that are parted to find another guess; and how often
GUESSES = 5             # guesses that can be asked for
PIN = 2.7               # two places that lay side by side came at least this near to each other: gaps between coasts, 400 km on a large map
KEPT = 99.9             # percent of the cells of the map, off its coasts, that must be land or sea as before on the wider one
CROSS = 0.04            # share of the land that may lie over other land at any time; an arrangement with more is passed over


# ------------------------------------------------------------------ what the pieces are
def lobes(land, on, least, neck=NECK):
    """Label of every land cell, -1 elsewhere: lands, cut where they hang together by a narrow neck. least: cells of a piece."""
    n = len(land)
    wet = [c for c in range(n) if not land[c]]
    deep, _ = on.spread(wet) if wet else ([1e9] * n, None)
    lab, boss, peak, size = [-1] * n, [], [], []

    def root(k):
        while boss[k] != k:
            boss[k] = boss[boss[k]]
            k = boss[k]
        return k
    for c in sorted((c for c in range(n) if land[c]), key=lambda c: (-deep[c], c)):
        near, best = [], None
        for o, far in on.around(c):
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


class Cells:
    """The cells of a flat map: which lie beside which, and how far they are from others."""

    def __init__(self, nx, ny, sp):
        self.nx, self.ny, self.sp = nx, ny, sp

    def around(self, c):
        return P.around(c, self.nx, self.ny)

    def spread(self, start):
        return P.spread(start, self.nx, self.ny, self.sp)

    def parts(self, on):
        return P.pieces(on, self.nx, self.ny)

    def way(self, a, b):
        """The cells that the straight way between two cells goes over."""
        x, y, u, v = a % self.nx, a // self.nx, b % self.nx, b // self.nx
        n = max(1, int(8 * math.hypot(u - x, v - y)))
        return [int(y + (v - y) * q / n + 0.5) * self.nx + int(x + (u - x) * q / n + 0.5) for q in range(n + 1)]


def pieces(z, nx, ny, sp, km, plate=None, neck=NECK, on=None, cut=(), ride=None, scraps=False):
    """(piece of every land cell, how many): -1 is sea, -3 an island too far out to ride along. z: heights in metres. km: of one
    map unit. plate: the plate of every cell, when plates say what the pieces are. The largest piece is 0. on: other cells than those
    of a flat map. cut: the set of cells along which a land comes apart. ride: how many km out an island of so many cells may lie to ride along.
    scraps: a border of a plate that runs through a land may leave a small strip of it on the other plate; it stays with its land."""
    n, on = len(z), on or Cells(nx, ny, sp)
    land = [v >= 0 for v in z]
    least = max(12, LEAST * sum(land))
    lab = [p if v else -1 for p, v in zip(plate, land)] if plate else lobes([v and c not in cut for c, v in enumerate(land)] if cut else land, on, least, neck)
    free = {lab[o] for c in cut if land[c] for o, _ in on.around(c)}        # what a person cuts free counts at any size
    if cut:                                         # the ground under the line goes to the land on its side
        _, near = on.spread([c for c in range(n) if lab[c] >= 0])
        lab = [lab[near[c]] if land[c] and k < 0 <= near[c] else k for c, k in enumerate(lab)]
    for k in sorted(set(lab)) if scraps else ():
        for part in on.parts([v == k for v in lab]) if k >= 0 else ():
            by = [lab[o] for c in part for o, _ in on.around(c) if lab[o] not in (-1, k)] if len(part) < least else ()
            for c in part if by else ():
                lab[c] = max(sorted(set(by)), key=by.count)
    size = {}
    for k in lab:
        if k >= 0:
            size[k] = size.get(k, 0) + 1
    main = {k for k, v in size.items() if v >= least or k in free and v >= 12}
    if cut and main:                                # so does an island, when the line runs between it and the nearest land
        far, near = on.spread([c for c in range(n) if lab[c] in main])
        for part in on.parts([k >= 0 and k not in main for k in lab]):
            c = min(part, key=lambda c: (far[c], c))
            if len(part) >= 12 and near[c] >= 0 and not cut.isdisjoint(on.way(c, near[c])[1:-1]):
                k = max(lab) + 1
                free.add(k)
                for o in part:
                    size[lab[o]] -= 1
                    lab[o] = k
                size[k] = len(part)
    big = sorted((k for k, v in size.items() if v >= least or k in free and v >= 12), key=lambda k: (k not in free, -size[k], k))[:MOST]
    big.sort(key=lambda k: (-size[k], k))
    new = {k: i for i, k in enumerate(big)}
    lab = [new.get(k, -2 if k >= 0 else -1) for k in lab]
    # what is too small: a lobe goes to the piece it touches, an island to the nearest one within reach
    far, near = on.spread([c for c in range(n) if lab[c] >= 0]) if big else ([0.0] * n, [-1] * n)
    for part in on.parts([k == -2 for k in lab]):
        c = min(part, key=lambda c: (far[c], c))
        k = lab[near[c]] if big and far[c] * km <= (ride(len(part)) if ride else RIDE_KM) else -1
        for o in part:
            lab[o] = k if k >= 0 else -3
    return lab, len(big)


def along(lines, M):
    """The cells of a flat map that lines in map units go through, with no gap between two that meet at a corner."""
    nx, ny, sp, out = M["nx"], M["ny"], M["sp"], set()
    for line in lines:
        last = None
        for (x, y), (u, v) in zip(line, line[1:]):
            n = max(1, int(math.hypot(u - x, v - y) / sp * 8))
            for q in range(n + 1):
                i, j = (int(math.floor((a + (b - a) * q / n) / sp - M[g] + 0.5)) for a, b, g in ((x, u, "gx0"), (y, v, "gy0")))
                if last and last[0] != i and last[1] != j:
                    out.add((last[0], j))
                last = i, j
                out.add(last)
    return {j * nx + i for i, j in out if 0 <= i < nx and 0 <= j < ny}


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
    """One piece: its cells, its edge as points with outward normals, and how far every place is from that edge. cut: where it hangs
    together with another piece is an edge too, that nothing fits but that must not slide under other land (pieces of a plate map)."""

    def __init__(self, k, lab, z, nx, ny, sp, km, cut=False):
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
        self.coast, self.border, spot = [], [], []      # (x, y, normal x, normal y, length, weight)
        reach = max(1, int(round(200.0 / km / sp)))
        for c in self.cells:
            i, j = c % nx, c // nx
            for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                if not (0 <= i + a < nx and 0 <= j + b < ny):
                    continue                # the land goes on beyond the map
                o = c + a + b * nx
                if lab[o] == k:
                    continue
                u, v = self.gx[c] + self.gx[o], self.gy[c] + self.gy[o]
                t = math.hypot(u, v) or 1.0
                u, v = u / t, v / t
                run = max(0.0, u * a + v * b) * sp
                if run <= 0:
                    continue
                if lab[o] >= 0:             # where two pieces hang together there is no coast
                    if cut:
                        self.border.append(((i + 0.5 * a + 0.5) * sp, (j + 0.5 * b + 0.5) * sp, u, v, run, 0.0))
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
        """The coast that is still free: not beside another piece of the block. Borders come with it, with a weight of 0."""
        out = []
        for i, (p, g) in enumerate(self.parts):
            c, s = math.cos(g[0]), math.sin(g[0])
            others = Block([q for k, q in enumerate(self.parts) if k != i]) if len(self.parts) > 1 else None
            for x, y, u, v, run, w in p.coast + p.border:
                X, Y = put(g, x, y)
                if others and w:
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
    (_, gx, gy), c, s = g, math.cos(g[0]), math.sin(g[0])
    tot = 0.0
    if len(A.parts) == 1 and A.parts[0][1] == STILL:        # the same sum for one piece at rest, written out: most of all time goes here
        p = A.parts[0][0]
        d, nx, last, low, sp = p.d, p.nx, p.nx - 1, p.ny - 1, p.sp
        for x, y, u, v, run, w in coast:
            X, Y = c * x - s * y + gx, s * x + c * y + gy
            i, j = X / sp - 0.5, Y / sp - 0.5
            a, b = int(i // 1), int(j // 1)
            if a < 0 or b < 0 or a >= last or b >= low:
                t, o = p.at(X, Y)
                if t is None:
                    continue
            else:
                i, j, o = i - a, j - b, b * nx + a
                t = (d[o] * (1 - i) + d[o + 1] * i) * (1 - j) + (d[o + nx] * (1 - i) + d[o + nx + 1] * i) * j
                o += (i > 0.5) + (nx if j > 0.5 else 0)
            e = (t - gap) / tol
            if e > 2.5:
                continue
            if t < -0.25 * tol:             # land over land
                tot -= run * min(3.0, -t / tol) * OVER
            elif w:
                face = -(p.gx[o] * (c * u - s * v) + p.gy[o] * (s * u + c * v))
                if face > 0:
                    tot += run * w * p.w[o] * face * math.exp(-e * e)
        return tot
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
        face = -(t[1] * (c * u - s * v) + t[2] * (s * u + c * v)) if w else 0.0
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


def fits(A, B, land, nx, sp, gap, tol, most=8, bar=None):
    """The best ways to lay block B against block A: [(score, motion of B)], the best first. land: cells no line of sight may cross.
    bar: motions that do not count, nor those that slide into one."""
    free = 2.5 * tol + gap
    ca, cb = [p for p in A.edge(free) if p[5]], B.edge(free)
    own = [p for p in cb if p[5]]
    step = max(2.0 * sp, (sum(p[4] for p in ca) + sum(p[4] for p in own)) / 150.0)
    sa, sb, quick = thin(ca, step), thin(own, step), cb[::max(1, len(cb) // 60)]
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
                if not (bar and bar(g)):
                    out.append((worth(quick, g, 1.5 * tol), g))
    out.sort(key=lambda e: (-e[0], e[1]))
    keep = []
    for v, g in out:
        x, y = put(g, mx, my)
        if all(math.hypot(x - p, y - q) > 3 * sp or abs(g[0] - t) > 0.12 for _, t, p, q in keep):
            keep.append((v, g[0], x, y))
            if len(keep) >= (3 * most if bar else most):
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
        g = about(best[1], mx, my, best[2], best[3])
        if not (bar and bar(g)):
            done.append((best[0], g))
    return sorted(done, key=lambda e: (-e[0], e[1]))[:most]


# ------------------------------------------------------------------ all pieces together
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


class Sheet:
    """Lands on a flat map: what `assemble` has to know about how they lie and move. pins: [(land, place, other land, its place)] that lay
    side by side."""

    still, after, undo = STILL, staticmethod(after), staticmethod(undo)

    def __init__(self, shapes, land, nx, sp, gap, tol, pins=()):
        self.shapes, self.land, self.nx, self.sp, self.gap, self.tol = shapes, land, nx, sp, gap, tol
        self.pins, self.near, self.pin = {}, PIN * gap, 0.5 * sum(p.length for p in shapes)        # a pair of places counts more than any fit by chance
        for i, p, j, q in pins:
            self.pins.setdefault((min(i, j), max(i, j)), []).append((p, q) if i < j else (q, p))
        self.one = [Block([(p, STILL)]) for p in shapes]
        full = [p.coast + p.border for p in shapes]
        quick = [q[::max(1, len(q) // 60)] for q in full]
        for k, q in enumerate(full):            # the few points stand for the whole edge; length and weight come last
            part = sum(p[-2] for p in q) / (sum(p[-2] for p in quick[k]) or 1.0)
            quick[k] = [p[:-2] + (p[-2] * part, p[-1]) for p in quick[k]]
        self.points = quick, full

    def fits(self, i, j, most, bar=None):
        if (i, j) not in self.pins:
            return fits(self.one[i], self.one[j], self.land, self.nx, self.sp, self.gap, self.tol, most, bar)
        some = []                               # one place beside the other, at every turn; then the best of these climb
        for p, q in self.pins[(i, j)]:
            at = [sorted(self.shapes[k].coast, key=lambda e: (math.dist(e[:2], v), e))[:6] for k, v in ((i, p), (j, q))]      # noqa: B023
            for ax, ay, au, av, *_ in at[0]:
                for bx, by, bu, bv, *_ in at[1]:
                    for t in range(-6, 7):
                        g = about(math.atan2(-av, -au) - math.atan2(bv, bu) + 0.2 * t, bx, by, ax + au * self.gap, ay + av * self.gap)
                        some.append((self.worth(i, j, g, False), ((g[0] + math.pi) % (2.0 * math.pi) - math.pi,) + g[1:]))
        done, kept = [], []
        for v, g in sorted(some, key=lambda e: (-e[0], e[1])):
            if len(kept) < most and all(self.other(j, g, h) for h in kept):
                kept.append(g)
        for g in kept:
            v, turn, move = self.worth(i, j, g), 0.1, 2.0 * self.sp
            while move > 0.2 * self.sp:
                for h in self.beside(j, g, turn, move):
                    w = self.worth(i, j, h)
                    if w > v + 1e-9:
                        v, g = w, h
                        break
                else:
                    turn, move = turn / 2, move / 2
            done.append((v, g))
        return sorted(done, key=lambda e: (-e[0], e[1]))

    def worth(self, i, j, g, fine=True, held=()):
        """How well land j lies beside land i when moved by g, by all the points of its coast or by a few. held: borders that count
        when they stay together."""
        v, a, b = contact(self.one[i], self.points[fine][j], g, self.gap, self.tol), self.shapes[i], self.shapes[j]
        for x, y in held:
            v += self.sp * math.exp(-math.dist(put(g, x, y), (x, y)) ** 2 / self.tol ** 2)
        v = liking(v, g, (a.x, a.y), (b.x, b.y), self.nx * self.sp)
        for p, q in self.pins.get((i, j), ()):
            v += self.pin / (1.0 + (max(0.0, math.dist(p, put(g, *q)) - self.near) / self.near) ** 2)
        return v

    def alike(self, i, j, g, h):
        return alike(self.shapes, i, j, g, h)

    def other(self, k, g, h):
        """Whether two places of land k are different ones."""
        return math.hypot(g[1] - h[1], g[2] - h[2]) > 3 * self.sp or abs(g[0] - h[0]) > 0.1

    def key(self, g):
        return round(g[0], 8), round(g[1], 6), round(g[2], 6)

    def slide(self, at):
        """The nearest land that lies nowhere yet goes to the others: (which, its motion)."""
        shapes = self.shapes
        block = Block([(shapes[i], at[i]) for i in sorted(at)])
        j = min((j for j in range(len(shapes)) if j not in at), key=lambda j: (math.dist(block.middle(), (shapes[j].x, shapes[j].y)), j))
        return j, slide(block, shapes[j], self.gap, self.sp)

    def beside(self, k, g, turn, move):
        """Six motions of land k that differ a little from g."""
        p = self.shapes[k]
        (x, y), t = put(g, p.x, p.y), g[0]
        for a, b, c in ((turn, 0, 0), (-turn, 0, 0), (0, move, 0), (0, -move, 0), (0, 0, move), (0, 0, -move)):
            yield about(t + a, p.x, p.y, x + b, y + c)


def assemble(on, hold=None, beam=8, most=8):
    """Where every piece lies when all seas are closed: a motion for each from the map of today, in the frame of piece 0. Gives the
    best arrangement, then others much like it, then None, then one after the other in which some pair lies clearly otherwise.
    That two lands hang together today counts for nothing: Panama is younger than the Atlantic. on: a Sheet. hold: borders
    {(i, j): [places]} that count all the same, because a plate map says that nothing came together there."""
    shapes, after, undo = on.shapes, on.after, on.undo
    n, hold, ways = len(shapes), hold or {}, {}
    for i in range(n):
        for j in range(i + 1, n):
            f = [on.still] * ((i, j) in hold) + [g for _, g in on.fits(i, j, most)]
            ways[(i, j)], ways[(j, i)] = f, [undo(g) for g in f]

    barred, known = {}, {}                      # how a pair must not lie: {(i, j): [motions of j]}; sums done before

    def worth(i, j, at, fine):
        """How well two placed pieces lie together."""
        if i > j:
            i, j = j, i
        g = after(undo(at[i]), at[j])
        if any(on.alike(i, j, h, g) for h in barred.get((i, j), ())):
            return -1e9
        key = not fine and (i, j, *on.key(g))
        if key in known:
            return known[key]
        v = on.worth(i, j, g, fine, hold.get((i, j), ()))
        if key:
            known[key] = v
        return v

    def search():
        """Piece by piece, the best few arrangements kept at each step: the finished ones, the best first."""
        states = [(0.0, {0: on.still})]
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
                            new.append((v + sum(worth(o, j, to, False) for o in at), to))
            if not new:                         # no coast faces any that is placed: the nearest piece slides up
                v, at = states[0]
                j, g = on.slide(at)
                new = [(v, {**at, j: g})]
            new.sort(key=lambda e: (-e[0], sorted(e[1].items())))
            states = []
            for v, at in new:                   # different ones only
                if all(set(at) != set(o) or any(on.other(k, at[k], o[k]) for k in at) for _, o in states):
                    states.append((v, at))
                    if len(states) >= beam:
                        break
        return tuned([at for _, at in states])
    total = lambda at: sum(worth(i, j, at, True) for i in at for j in at if i < j)      # noqa: E731
    tuned = lambda some: [at for _, _, at in sorted(((total(at), -k, at) for k, at in enumerate(some)), key=lambda t: t[:2], reverse=True)]     # noqa: E731
    left = search()
    some = tuned([settle(on, at, worth) for at in left[:FINAL]])
    yield some[0]
    yield from tuned(some[1:] + [settle(on, at, worth) for at in left[FINAL:]])
    yield None
    here, pool = (some[0], {}, {}), []
    for _ in range(ROUNDS):                     # part one pair that lies well together, and put all together again without it
        at, bans, old = here
        for v, i, j in sorted(((worth(i, j, at, True), i, j) for i in at for j in at if i < j), key=lambda t: (-t[0], t[1:]))[:TRIES]:
            if v > 0 and (i, j) not in on.pins:
                bar = {**bans, (i, j): bans.get((i, j), []) + [after(undo(at[i]), at[j])]}
                f = [g for _, g in on.fits(i, j, most, lambda g: any(on.alike(i, j, h, g) for h in bar[(i, j)]))]     # noqa: B023
                new = {**old, (i, j): f, (j, i): [undo(g) for g in f]}
                barred, kept, ways = bar, ways, {**ways, **new}
                pool += [(total(to), -len(pool), to, bar, new) for to in search()[:1]]
                barred, ways = {}, kept
        pool.sort(key=lambda t: t[:2], reverse=True)
        if not pool or pool[0][0] <= 0:
            return
        here = pool.pop(0)[2:]
        yield settle(on, here[0], worth)        # free to slide back: then it was no guess of its own


def alike(shapes, i, j, g, h):
    """Whether piece j lies to piece i by the motion h much as by g: the smaller of the two not clearly elsewhere, nor turned."""
    if shapes[i].area < shapes[j].area:
        j, g, h = i, undo(g), undo(h)
    p = shapes[j]
    return math.dist(put(g, p.x, p.y), put(h, p.x, p.y)) <= ELSE * math.sqrt(p.area) and abs(math.degrees(g[0] - h[0])) <= SPUN


def settle(on, at, worth):
    """Move and turn every piece but the largest a little until the whole lies best."""
    at, turn, move = dict(at), 0.06, 1.5 * on.sp
    while move > 0.3 * on.sp:
        still = True
        for j in sorted(at, reverse=True)[:-1]:
            mine = lambda g: sum(worth(o, j, {**at, j: g}, True) for o in at if o != j)      # noqa: B023, E731
            v = mine(at[j])
            for g in on.beside(j, at[j], turn, move):
                if mine(g) > v + 1e-6:
                    at[j], still = g, False
                    break
        if still:
            turn, move = turn / 2, move / 2
    return at


# ------------------------------------------------------------------ which sea opened when, and the way of every piece
def touching(lab, nx, ny, sp):
    """Where two pieces hang together on the map: {(i, j): [(x, y)]}, one point for each cell of the border."""
    out = {}
    for c, k in enumerate(lab):
        for o in ((c + 1,) if c % nx < nx - 1 else ()) + ((c + nx,) if c + nx < nx * ny else ()):
            if k >= 0 and lab[o] >= 0 and lab[o] != k:
                out.setdefault((min(k, lab[o]), max(k, lab[o])), []).append(
                    ((c % nx + o % nx + 1) * 0.5 * sp, (c // nx + o // nx + 1) * 0.5 * sp))
    return out


def seams(shapes, at, gap, tol, sp, joined):
    """Where two pieces lay side by side: for each pair (i, j) the points of the crack, each a dict(run: length, then: distance
    between the coasts, now: distance today, i, j: its place on either piece today, u, v: which way the coast of i and of j looks)."""
    out = {}
    for i in range(len(shapes)):
        for j in range(i + 1, len(shapes)):
            a, g, rows = shapes[i], after(undo(at[i]), at[j]), []
            c, s = math.cos(g[0]), math.sin(g[0])
            for x, y, u, v, run, _ in shapes[j].coast:
                X, Y = put(g, x, y)
                d, o = a.at(X, Y)
                if d is None or d > gap + 1.5 * tol or -(a.gx[o] * (c * u - s * v) + a.gy[o] * (s * u + c * v)) < 0.3:
                    continue
                rows.append(dict(run=run, then=d, now=math.hypot(X - x, Y - y), i=(X, Y), j=(x, y), u=(a.gx[o], a.gy[o]), v=(u, v)))
            for x, y in joined.get((i, j), ()):
                X, Y = put(g, x, y)
                d = a.at(X, Y)[0]
                if d is not None and d <= gap + 1.5 * tol:
                    rows.append(dict(run=sp, then=d, now=math.hypot(X - x, Y - y), i=(X, Y), j=(x, y), u=None, v=None))
            if sum(r["run"] for r in rows) >= max(3 * sp, 0.02 * min(a.length, shapes[j].length)):
                out[(i, j)] = rows
    return out


def between(cracks, a, b):
    """The points of all cracks between two groups of pieces."""
    return [r for (i, j), rows in sorted(cracks.items()) if (i in a and j in b) or (i in b and j in a) for r in rows]


def order(shapes, at, cracks):
    """The seas from the one that opened last to the one that opened first: [dict(kids, parts, wide)]. wide: how far apart the two
    sides lie today, in map units, and no less than the seas within them."""
    nodes, live = [], {k: ([k], 0.0) for k in range(len(shapes))}
    while len(live) > 1:
        best = None
        for a in sorted(live):
            for b in sorted(live):
                if a < b:
                    rows = between(cracks, live[a][0], live[b][0])
                    if rows:
                        key = (0, sum(r["run"] * r["now"] for r in rows) / sum(r["run"] for r in rows), a, b)
                    else:                       # they do not touch: how far their nearest pieces have come
                        key = (1, min(math.dist(put(after(undo(at[i]), at[j]), shapes[j].x, shapes[j].y), (shapes[j].x, shapes[j].y))
                                      for i in live[a][0] for j in live[b][0]), a, b)
                    best = min(best or key, key)
        _, wide, a, b = best
        wide = max(wide, live[a][1], live[b][1])
        nodes.append(dict(kids=[a, b], parts=[sorted(live[a][0]), sorted(live[b][0])], wide=wide))
        live[len(shapes) + len(nodes) - 1] = (live.pop(a)[0] + live.pop(b)[0], wide)
    return nodes


def travels(shapes, at, nodes, ages, box):
    """For each piece the motions that carry it from today to where it lay, the outermost first: [(motion, age at which it is done)].
    Every group of pieces moves about its own middle, so nothing drifts away as a whole. box: width and height of the map; a continent
    that is too long for it lies aslant."""
    n = len(shapes)
    spots = [[((c % p.nx + 0.5) * p.sp, (c // p.nx + 0.5) * p.sp) for c in p.cells[::max(1, len(p.cells) // 150)]] for p in shapes]
    share_of = [max(1, int(round(8.0 * p.area / shapes[0].area))) for p in shapes]      # few points stand for a small piece
    place = [undo(at[k]) for k in range(n)]
    for e in nodes:
        place.append(nearest([(put(at[k], *q), q) for k in sorted(e["parts"][0] + e["parts"][1]) for q in spots[k][::max(1, 8 // share_of[k])]]))
    far, best = [put(after(place[-1], at[k]), *q) for k in range(n) for q in spots[k]], None
    mx, my = (sum(p[i] for p in far) / len(far) for i in (0, 1))
    for t in sorted(range(-60, 61, 5), key=lambda t: (abs(t), t)):              # the continent as a whole stays on the map
        turn, move, out = about(math.radians(t), mx, my, mx, my), [], 0.0
        for i in (0, 1):
            low, high, edge = min(put(turn, *p)[i] for p in far), max(put(turn, *p)[i] for p in far), 0.03 * box[i]
            out += max(0.0, high - low - box[i] + 2 * edge)
            move.append((box[i] - low - high) / 2 if high - low > box[i] - 2 * edge else max(0.0, edge - low) + min(0.0, box[i] - edge - high))
        if best is None or out < best[0] - 1e-9:
            best = out, after((0.0, *move), turn)
        if not best[0]:
            break
    place[-1] = after(best[1], place[-1])
    out = {k: [] for k in range(n)}

    def down(node, way):
        if node < n:
            out[node] = way
            return
        for kid in nodes[node - n]["kids"]:
            down(kid, way + [(after(place[node], undo(place[kid])), ages[node - n])])
    down(n + len(nodes) - 1, [])
    return [out[k] for k in range(n)]


def crossed(shapes, ways, total):
    """The largest share of the land that lies over other land at eleven times from the break to today."""
    worst, sp = 0.0, shapes[0].sp
    for q in range(11):
        put_in = [where(w, total * (1.0 - q / 10.0)) for w in ways]
        back, hit, n = [undo(g) for g in put_in], 0, 0
        for i, p in enumerate(shapes):
            for c in p.cells[::3]:
                x, y = put(put_in[i], (c % p.nx + 0.5) * sp, (c // p.nx + 0.5) * sp)
                n += 1
                hit += any((shapes[j].at(*put(back[j], x, y))[0] or 0.0) < 0 for j in range(len(shapes)) if j != i)
        worst = max(worst, 0.5 * hit / n)           # both lands count the same place
    return worst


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


class Net:
    """The triangles of a mesh by the square they lie in."""

    def __init__(self, M):
        self.M, self.sp, self.net, sp, X, Y = M, M["sp"], {}, M["sp"], M["X"], M["Y"]
        for t in M["tris"]:
            xs, ys = [X[c] for c in t], [Y[c] for c in t]
            for i in range(int(min(xs) // sp), int(max(xs) // sp) + 1):
                for j in range(int(min(ys) // sp), int(max(ys) // sp) + 1):
                    self.net.setdefault((i, j), []).append(t)

    def corners(self, x, y):
        """[(mesh point, its weight)] for a place on the map: the triangle it lies in."""
        X, Y = self.M["X"], self.M["Y"]
        for a, b, c in self.net.get((int(x // self.sp), int(y // self.sp)), ()):
            ux, uy, vx, vy, px, py = X[b] - X[a], Y[b] - Y[a], X[c] - X[a], Y[c] - Y[a], x - X[a], y - Y[a]
            t = ux * vy - uy * vx
            v, w = (px * vy - py * vx) / t, (ux * py - uy * px) / t
            if v >= -1e-9 and w >= -1e-9 and v + w <= 1 + 1e-9:
                return (a, 1.0 - v - w), (b, v), (c, w)
        return ()


class Past(Net):
    """The map of today, its pieces and their ways: gives the ground of any time in between."""

    def __init__(self, M, z, lab, shapes, ways, nodes, ages, km, gap, seed, shallow=False):
        """shallow: the map does not know the depths of its sea, so the floor of the run stays to the end."""
        super().__init__(M)
        self.shallow = shallow
        self.M, self.z, self.lab, self.shapes, self.ways, self.nodes = M, z, lab, shapes, ways, nodes
        self.km, self.gap, self.seed, self.total = km, gap, seed, ages[-1]
        nx, ny, sp = M["nx"], M["ny"], M["sp"]
        self.nx, self.ny, self.sp = nx, ny, sp
        self.ox, self.oy = (M["gx0"] - 0.5) * sp, (M["gy0"] - 0.5) * sp         # the corner that motions count from
        self.box = min(M["X"]), min(M["Y"]), max(M["X"]), max(M["Y"])
        self.top = [-3000.0 if k == -3 else v for k, v in zip(lab, z)]      # islands far out are not there yet
        self.closed = [where(w, self.total) for w in ways]
        self.open = [undo(g) for g in self.closed]
        self.when, self.bond = {}, list(range(len(shapes)))     # how long ago two pieces parted; pieces that never did are one land
        for e, age in zip(nodes, ages):
            if not age:
                one = [self.bond[p[0]] for p in e["parts"]]
                self.bond = [min(one) if v in one else v for v in self.bond]
            for i in e["parts"][0]:
                for j in e["parts"][1]:
                    self.when[(i, j)] = self.when[(j, i)] = age

    def ground(self, k, x, y):
        """(metres of piece k, and of those it hangs together with, at a place of today's map, whether today's map shows it). Beyond
        the frame its land runs out."""
        x0, y0, x1, y1 = self.box
        px, py = min(x1, max(x0, x)), min(y1, max(y0, y))
        v, lab, top, bond = 0.0, self.lab, self.top, self.bond
        for c, w in self.corners(px, py):
            v += w * (top[c] if lab[c] < 0 or bond[lab[c]] == bond[k] else -200.0)
        off = math.hypot(x - px, y - py)
        if off < 1e-6 or v < 0:
            return v, off < 1e-6
        wide = x1 - x0
        reach = wide * (0.015 + 0.13 * G.vnoise(self.seed + 71, x / (0.05 * wide), y / (0.05 * wide)))
        return v * (1.0 - off / reach) if off < reach else -200.0, False

    def trail(self, k, j, t):
        """Motions from today's place of piece k to today's place of piece j at eight times since the two parted: where j passed by."""
        times = [t + (self.when[(k, j)] - t) * q / 8.0 for q in range(1, 9)]
        return [after(undo(where(self.ways[j], s)), where(self.ways[k], s)) for s in times]

    def scene(self, t, X=None, Y=None):
        """The map t million years ago at given places (the mesh points if none): dict of metres, piece, what it is (LAND, SEAM, NEW,
        OLD, SHELF), whether it lay between two pieces and the cell of today each piece of land came from; and how many places have
        land under other land."""
        from mpw_drift import depth
        M, sp, n, gap, ox, oy = self.M, self.sp, len(self.shapes), self.gap, self.ox, self.oy
        X, Y, real, lab, bond = X or M["X"], Y or M["Y"], self.z, self.lab, self.bond
        back = [undo(where(w, t)) for w in self.ways]
        turn = [(math.cos(g[0]), math.sin(g[0]), g[1], g[2]) for g in back]
        shelf, soft, near = SHELF_KM / self.km, 60.0 / self.km, 3 * self.shapes[0].sp
        x0, y0, x1, y1 = self.box
        now = max(0.0, 1.0 - t / self.total) ** 3 if self.total else 1.0        # how much of today's sea floor shows
        z, who, what, mid, home, double, trails = [], [], [], [], [], 0, {}
        for px, py in zip(X, Y):
            px, py = px - ox, py - oy
            top, best, first, second, over = None, -1, (1e18, -1, 0.0, 0.0), 1e18, set()
            for k, (c, s, gx, gy) in enumerate(turn):
                x, y = c * px - s * py + gx, s * px + c * py + gy
                d = self.shapes[k].at(x, y)[0]
                if d is None:
                    continue
                if d < first[0]:
                    first, second = (d, k, x, y), first[0]
                elif d < second:
                    second = d
                if d < near or not (x0 < x + ox < x1 and y0 < y + oy < y1):
                    h, seen = self.ground(k, x + ox, y + oy)
                    if h >= 0:
                        if seen:
                            over.add(bond[k])
                        if top is None or (seen, h) > top:      # land the map shows goes before land made up beyond its frame
                            top, best, at = (seen, h), k, (x, y)
            if top is not None:
                double += len(over) > 1
                mine = [(w, c) for c, w in self.corners(at[0] + ox, at[1] + oy) if lab[c] >= 0 and bond[lab[c]] == bond[best]] if top[0] else []
                z.append(top[1])
                who.append(lab[max(mine)[1]] if mine else best)
                what.append(LAND)
                mid.append(True)
                home.append(max(mine)[1] if mine else -1)
                continue
            d, k, x, y = first
            who.append(k)
            home.append(-1)
            a, b = put(self.closed[k], x, y)            # where this place lay before the break, and what lay beside it
            o, j = min((self.shapes[q].at(*put(self.open[q], a, b))[0] or 1e18, q) for q in range(n) if bond[q] != bond[k])
            inner, age = d + o <= 2.2 * gap, self.when[(k, j)]
            sunk = 1.0 if t <= 0 else min(1.0, max(0.0, age - t) / (RIFT * age))
            if d + o <= 2.2 * gap and d <= 1.1 * gap and sunk < 1.0:
                rise = 40.0 + 260.0 * G.fbm(self.seed + 73, a * self.km / 900.0, b * self.km / 900.0, 1.0, 3) ** 2
                v = rise * (1 - sunk) - 250.0 * sunk
                what.append(SEAM)
                mid.append(True)
            else:
                was = 0.0                               # the sea floor of today there, beyond the frame that of its edge
                for c, w in self.corners(min(x1, max(x0, x + ox)), min(y1, max(y0, y + oy))):
                    was += w * (real[c] if lab[c] < 0 or bond[lab[c]] == bond[k] else -200.0)
                fresh = 0.0
                if o < d and age > t:                   # the other side was here: if its land passed by, the floor has come up since
                    if (k, j) not in trails:
                        trails[(k, j)] = self.trail(k, j, t)
                    near_by = min([o] + [self.shapes[j].at(*put(g, x, y))[0] or 1e18 for g in trails[(k, j)]])
                    fresh = 1.0 - min(1.0, max(0.0, near_by - gap) / (2.0 * gap))
                mid.append(inner or fresh >= 0.5)
                if d <= shelf and (inner or fresh > 0 or was >= -1000.0):
                    v = -150.0 - 500.0 * max(0.0, d) / shelf
                    what.append(SHELF)
                else:
                    v = -1000.0 * depth(self.total - t + WAS) * min(1.0, 0.35 + 0.65 * max(0.0, d) / (shelf + soft))
                    if fresh:
                        far = second if second < 1e17 else d
                        v += (-1000.0 * depth(max(0.0, age - t) * max(0.0, far - d) / max(1e-9, far + d)) - v) * fresh
                    what.append(NEW if fresh >= 0.5 else OLD)
                if was >= 0 or not self.shallow:
                    v += (was - v) * now
            z.append(v)
        return dict(t=t, z=[round(v, 1) if v >= 0 else min(round(v, 1), -0.1) for v in z], who=who, what=what, mid=mid, home=home, double=double)


# ------------------------------------------------------------------ a whole run
FIT_CELLS = 20000       # the pieces of a larger map are fitted on a coarser grid; motions are in map units and hold on both
SPEED = 4.0             # cm a year at which two lands part when nothing is said; then the South Atlantic comes out 140 million years old
OLDEST = 500.0          # million years: a supercontinent comes about every 300 to 500
EIGHT = ("north", "north-east", "east", "south-east", "south", "south-west", "west", "north-west")


def compass(u, v):
    """The nearest of eight directions; v runs down the map."""
    return EIGHT[int(round(math.degrees(math.atan2(u, -v)) / 45.0)) % 8]


def coarser(z, lab, nx, ny, k):
    """k by k cells as one, with the piece most of them belong to: (heights, pieces, nx, ny)."""
    if k == 1:
        return z, lab, nx, ny
    mx, my, Z, L = -(-nx // k), -(-ny // k), [], []
    for j in range(my):
        for i in range(mx):
            cells = [b * nx + a for b in range(j * k, min(ny, j * k + k)) for a in range(i * k, min(nx, i * k + k))]
            votes = {}
            for c in cells:
                votes[lab[c]] = votes.get(lab[c], 0) + 1
            best = max(sorted(votes), key=lambda v: votes[v])
            same = [z[c] for c in cells if lab[c] == best]
            Z.append(sum(same) / len(same))
            L.append(best)
    return Z, L, mx, my


def drained(M, f, lakes):
    """The heights of a scene without the small hollows that moving the ground leaves. A lake stays where today's map has one and in
    the low ground of a crack, if it has six cells."""
    z = f["z"][:]
    H, wet = [v / (G.ELEV_LAND if v >= 0 else G.ELEV_SEA) for v in z], [v < 0 for v in z]
    n, nx = len(z), M["nx"]
    F, _ = G.priority_flood(H, M["nb"], wet, outlets=[c for c in range(n) if not wet[c] and (c % nx in (0, nx - 1) or c < nx or c >= n - nx)])
    low, seen, lakes = [not o and a > b + 1e-12 for o, a, b in zip(wet, F, H)], [False] * n, set(lakes)
    for s in range(n):
        if low[s] and not seen[s]:
            part, seen[s] = [s], True
            for c in part:
                for o in M["nb"][c]:
                    if low[o] and not seen[o]:
                        seen[o] = True
                        part.append(o)
            if len(part) < 6 or sum(f["what"][c] == SEAM or f["home"][c] in lakes for c in part) < 0.5 * len(part):
                for c in part:
                    z[c] = round(F[c] * G.ELEV_LAND, 1)
    return z


def called(names, lab, count, nx, marks=()):
    """What to call each piece: the name of the land most of it belongs to, with its side when several pieces share the name.
    marks: [(cell, name)] as the source of the map wrote them; where one land carries two names, each piece has its own."""
    votes, spot, own = {}, [[0, 0.0, 0.0] for _ in range(count)], {}
    for c, k in enumerate(lab):
        if k >= 0:
            spot[k] = [spot[k][0] + 1, spot[k][1] + c % nx, spot[k][2] + c // nx]
    for i, e in enumerate(names):
        for c in e["cells"] if e["kind"] == "land" else ():
            if lab[c] >= 0:
                votes[(lab[c], i)] = votes.get((lab[c], i), 0) + 1
        if e["kind"] == "land" and marks:
            on = set(e["cells"])
            here = [(c, v) for c, v in marks if c in on]
            for c, v in here if e["name"] in [v for _, v in here] else ():
                own.setdefault(lab[c], v)
    out = []
    for k in range(count):
        n, i = max(((v, -i) for (p, i), v in votes.items() if p == k), default=(0, 0))
        out.append(own[k] if k in own else names[-i]["name"] if n >= 0.3 * spot[k][0] else "")
    for name in sorted(set(v for v in out if v and out.count(v) > 1)):
        same = [k for k, v in enumerate(out) if v == name]
        x, y = (sum(spot[k][i] for k in same) / sum(spot[k][0] for k in same) for i in (1, 2))
        side = [compass(spot[k][1] / spot[k][0] - x, spot[k][2] / spot[k][0] - y) for k in same]
        for k, t in zip(same, side):
            out[k] = "%s (%s)" % (name, t if side.count(t) == 1 else "%s, land %s" % (t, P.letter(k)))
    return [v or "land " + P.letter(k) for k, v in enumerate(out)]


def said(folder, beside, cut):
    """What a person knows of the past: ([[[x, y], [x, y], name, name]] of places that lay side by side, [[[x, y], ...]] lines along which
    a land comes apart), from 'A+B' and 'X,Y X,Y ...'. One text may hold several, with ; between them."""
    import mpw_bounds
    import mpw_edit
    pairs, lines = [], []
    each = lambda texts: [t.strip() for text in texts for t in text.split(";") if t.strip() or ";" not in text]      # noqa: E731
    for text in each(beside):
        a, plus, b = (t.strip() for t in text.partition("+"))
        if not (a and plus and b):
            raise ValueError("--beside wants two places, by name or as x,y in map units: 'Recife+Douala', got %r" % text)
        pairs.append([[round(v, 3) for v in mpw_edit.place(folder, t, ("land", "sea", "ocean"))] for t in (a, b)] + [a, b])
    for text in each(cut):
        try:
            kind, line = mpw_bounds.parse(text)
        except ValueError:
            kind = True
        if kind:
            raise ValueError("--cut wants two points or more, x,y in map units: '620,110 640,190', got %r" % text)
        lines.append([[round(v, 3) for v in p] for p in line])
    return pairs, lines


def start(parent, seed=None, myr=None, speed=None, guess=1, beside=(), cut=(), beyond=True):
    """(all a run follows from, as kept in drift.json; what else the folder needs). beside, cut: as `said` reads them. beyond: whether the
    lands of a region map are completed where its frame cuts them."""
    import mpw_beyond
    import mpw_pangaea
    from mpw_drift import TOP_SPEED, from_map
    if myr is not None and speed is not None:
        raise ValueError("--back takes --myr or --speed: the sea is as wide as it is, so one gives the other")
    if myr is not None and not 0 < myr <= OLDEST:
        raise ValueError("--back wants more than 0 and at most %g million years" % OLDEST)
    if speed is not None and not 0 < speed <= TOP_SPEED:
        raise ValueError("--speed wants more than 0 and at most %g cm a year; the fastest plates of the Earth do about 15" % TOP_SPEED)
    if not 1 <= guess <= GUESSES:
        raise ValueError("--guess wants 1 to %d" % GUESSES)
    w = from_map(parent, seed, back=True)
    M, z, boss = w["M"], w["z"], None
    beside, cut = said(w["folder"], beside, cut)
    if cut and w["plate"]:
        raise ValueError("--cut goes with a map; of a plate map the plates say what the pieces are")
    more = dict([("beside", beside)] * bool(beside) + [("cut", cut)] * bool(cut) + [("shallow", True)] * w["shallow"] + [("scraps", True)] * bool(w["plate"]))
    globe = mpw_pangaea.whole(w["mesh"]["frame"], w["band"])
    if globe:                                       # the whole globe: its lands move on the ball
        got = mpw_pangaea.lands(dict(mesh=w["mesh"], band=w["band"], z=z, plate=w["plate"], globe=mpw_pangaea.DEGREES, **more))
        lab, count, split, boss = got["mesh"], got["count"], got["split"], w["plate"] and mpw_pangaea.welded(w["plate"], M["nx"], M["ny"])
    else:
        z, bare = mpw_beyond.bared(z, M["nx"], M["ny"])
        more.update(dict(bare=bare) if bare else {})
        split = lambda lines: pieces(z, M["nx"], M["ny"], M["sp"], w["km"], w["plate"], cut=along(lines, M), scraps=bool(w["plate"]))        # noqa: E731
        lab, count = split(cut)
    for i, line in enumerate(cut):
        both = {}                                   # what goes with which land without this line, and with it
        for p, q in zip(split(cut[:i] + cut[i + 1:])[0], split(cut)[0]):
            if max(p, q) >= 0:
                both[p, q] = both.get((p, q), 0) + 1
        if sum(both.values()) - sum(max(v for (a, _), v in both.items() if a == p) for p in {p for p, _ in both}) < 12:
            raise ValueError("the line of --cut from %g,%g to %g,%g parts no land: it has to run through a land from sea to sea" % (*line[0], *line[-1]))
    if count < 2:
        raise ValueError("this map has %s, so there is nothing to put together%s" % (("one land in one piece", ". If parts of it moved on their own, a plate map "
                         "says so: draw the borders with `gen tectonic --boundary` and give that folder as --parent") if count else ("no land", "")))
    hold = []
    if w["plate"]:                                  # lands of two plates that close came together; those of two that part or slide did not
        mine = [{} for _ in range(count)]
        for k, p in zip(lab, w["plate"]):
            if k >= 0:
                p = boss[p] if boss else p
                mine[k][p] = mine[k].get(p, 0) + 1
        of = [max(sorted(v), key=lambda p: v[p]) for v in mine]
        close = {}
        for e in w["bounds"]:
            pair = tuple(sorted(boss[p] if boss else p for p in e["plates"]))
            close[pair] = close.get(pair, 0) + (e["edges"] if e["type"] == "convergent" else -e["edges"])
        hold = [[i, j] for i in range(count) for j in range(i + 1, count) if close.get(tuple(sorted((of[i], of[j]))), 1) <= 0]
    s = dict(seed=w["seed"], myr=myr, speed=speed, guess=guess, hold=hold, km=round(M["sp"] * w["km"], 6), nx=M["nx"], ny=M["ny"], mesh=w["mesh"], band=list(w["band"]),
             called=called(w["names"], lab, count, M["nx"], w["marks"]), lakes=w["lakes"], plate=w["plate"], z=z, **more)
    s.update(dict(globe=mpw_pangaea.DEGREES) if globe else dict(beyond=bool(beyond)))
    for (i, _, j, _), e in zip(mpw_pangaea.pinned(s, got) if globe else pinned(s, lab, M, w["km"]), beside):
        if min(i, j) < 0:
            raise ValueError("--beside %s+%s: no land that moves lies at %s" % (e[2], e[3], e[2] if i < 0 else e[3]))
        if i == j:
            raise ValueError("--beside %s+%s: both lie on %s; if it came apart between them, --cut says where" % (e[2], e[3], s["called"][i]))
    return s, w


def pinned(s, lab, M, km):
    """The pairs of places that lay side by side, as [(piece, place, other piece, its place)], places from the corner of the first cell."""
    nx, ny, sp, out = M["nx"], M["ny"], M["sp"], []
    dist, near = P.spread([c for c, k in enumerate(lab) if k >= 0], nx, ny, sp) if s.get("beside") else (None, None)
    for e in s.get("beside", ()):
        row = []
        for x, y in e[:2]:
            i, j = (min(n - 1, max(0, int(math.floor(v / sp - g + 0.5)))) for v, g, n in ((x, M["gx0"], nx), (y, M["gy0"], ny)))
            c = j * nx + i
            row += [lab[near[c]] if dist[c] * km <= RIDE_KM else -1, (x - (M["gx0"] - 0.5) * sp, y - (M["gy0"] - 0.5) * sp)]
        out.append(tuple(row))
    return out


def today(dj):
    """The map of today as the run sees it: the wider one when lands were completed beyond the frame."""
    return dj.get("wide") or dj["start"]


def result(s, frames=0):
    """All that follows from a start: (heights in metres before the break, what drift.json holds, the stages for the strip)."""
    if "globe" in s:
        import mpw_pangaea
        return mpw_pangaea.result(s, frames)
    import mpw_import
    from mpw_drift import LIGHT, RISE, SEA_T, TOP_SPEED, WET
    M = mpw_import.make_mesh(s["mesh"]["seed"], *s["mesh"]["frame"], s["mesh"]["cells"])
    nx, ny, sp, z = M["nx"], M["ny"], M["sp"], s["z"]
    km, wide = s["km"] / sp, nx * sp
    lab, count = pieces(z, nx, ny, sp, km, s["plate"], cut=along(s.get("cut", ()), M), scraps=s.get("scraps", False))
    got = lab
    k = int(math.ceil(math.sqrt(nx * ny / float(FIT_CELLS))))
    Z, L, mx, my = coarser(z, lab, nx, ny, k)
    shapes = [Shape(i, L, Z, mx, my, sp * k, km, bool(s["plate"])) for i in range(count)]
    gap, tol = min(GAP_KM / km, GAP * wide), max(min(TOL_KM / km, TOL * wide), 1.2 * sp * k)
    joined, good, rest, box = touching(L, mx, my, sp * k), [], [], (wide, ny * sp)
    pins = pinned(s, lab, M, km)
    hold, on = {p: v for p, v in joined.items() if list(p) in s["hold"]}, Sheet(shapes, [v >= 0 for v in Z], mx, sp * k, gap, tol, pins)

    def same(a, b, *cracks):
        """Whether two arrangements are one guess: every pair with a good length of coast side by side in either of them lies alike."""
        far = {p for c in cracks for p, rows in c.items() if sum(r["run"] for r in rows) >= BESIDE * min(shapes[k].length for k in p)}
        return all(alike(shapes, i, j, after(undo(a[i]), a[j]), after(undo(b[i]), b[j])) for i, j in far)

    def ways():                                     # if land goes through land in all of them, lands that hang together stay so
        for tie in (hold, joined)[:1 + (len(joined) > len(hold))]:
            for at in assemble(on, tie):
                if at:
                    yield at
                elif not good:
                    break
            if good:
                return
    for at in ways():
        for _ in range(2):
            cracks = seams(shapes, at, gap, tol, sp * k, joined)
            nodes = order(shapes, at, cracks)
            for e in nodes:
                if e["wide"] <= sp * k:             # less than a cell is no sea: the two hang together, and did so then
                    g = after(at[e["parts"][0][0]], undo(at[e["parts"][1][0]]))
                    e["wide"], at = 0.0, {p: after(g, v) if p in e["parts"][1] else v for p, v in at.items()}
        far = nodes[-1]["wide"] * km                # km that the sea which opened first is wide
        if far < 2 * s["km"]:                       # nothing moves
            if good or rest:
                continue
            raise ValueError("the lands of this map lie together already")
        if any(same(at, o[2], cracks, o[3]) for o in good):
            continue
        over = crossed(shapes, travels(shapes, at, nodes, [e["wide"] for e in nodes], box), nodes[-1]["wide"])
        (good if over <= CROSS else rest).append((over, len(rest), at, cracks, nodes, far))         # no land goes through another
        if len(good) == s["guess"]:
            break
    good += sorted(rest, key=lambda t: t[:2])
    if len(good) < s["guess"]:
        raise ValueError("this map gives only %d clearly different way%s to put its lands together" % (len(good), "" if len(good) == 1 else "s"))
    _, _, at, cracks, nodes, far = good[s["guess"] - 1]
    age = s["myr"] or far / (s["speed"] or SPEED) / 10.0
    if not s["myr"]:                                # a round number, so that a run forward by the time in the title ends today
        age = max(0.1, round(age, 0 if age >= 10 else 1))
    speed = far / age / 10.0
    if s["myr"] and speed > TOP_SPEED:
        raise ValueError("the widest sea is %s km across; to open in %g million years it would need %.0f cm a year, and the fastest plates of the "
                         "Earth do about %g. --myr %d is the least" % (format(int(round(far)), ","), s["myr"], speed, TOP_SPEED, math.ceil(far / TOP_SPEED / 10.0)))
    ages = [round(e["wide"] * km / speed / 10.0, 3) for e in nodes]
    frame, band, lakes, rim, wide = s["mesh"]["frame"], s["band"], s["lakes"], lambda c: 1e9, None
    if s.get("beyond"):                             # the lands that run off the map, whole: all that follows is about the wider map
        import mpw_beyond
        bond = list(range(count))
        for e, age in zip(nodes, ages):
            one = [bond[p[0]] for p in e["parts"]]
            bond = [min(one) if v in one and not age else v for v in bond]
        wide = mpw_beyond.around(s, M, lab, at, bond, gap, km)
    if wide:
        M, z, lab, frame, band, lakes, to, size = wide["M"], wide["z"], wide["lab"], wide["mesh"]["frame"], wide["band"], wide["lakes"], wide["to"], wide["size"]
        nx, ny, sp = M["nx"], M["ny"], M["sp"]
        km, gap, box, k = wide["km"] / sp, gap * size, (nx * sp, ny * sp), int(math.ceil(math.sqrt(nx * ny / float(FIT_CELLS))))
        Z, L, mx, my = coarser(z, lab, nx, ny, k)
        shapes = [Shape(i, L, Z, mx, my, sp * k, km, bool(s["plate"])) for i in range(count)]
        at = {p: mpw_beyond.moved(g, wide) for p, g in at.items()}
        nodes = [dict(e, wide=e["wide"] * size) for e in nodes]
        cracks = {p: [dict(r, run=r["run"] * size, then=r["then"] * size, now=r["now"] * size, i=to(*r["i"]), j=to(*r["j"])) for r in rows] for p, rows in cracks.items()}
        pins = [(i, to(*p), j, to(*q)) for i, p, j, q in pins]
        x0, y0, x1, y1 = wide["inner"]
        spots = [((c % mx + 0.5) * k * sp - 0.5 * sp, (c // mx + 0.5) * k * sp - 0.5 * sp) for c in range(mx * my)]
        rim = lambda c: min(spots[c][0] - x0, x1 - spots[c][0], spots[c][1] - y0, y1 - spots[c][1])      # noqa: E731, how far inside the frame of the map
    path = [[(tuple(round(v, 9) for v in g), age) for g, age in w] for w in travels(shapes, at, nodes, ages, box)]
    past = Past(M, z, lab, shapes, path, nodes, ages, km, gap, s["seed"], bool(s.get("shallow")))
    first = past.scene(ages[-1])
    X, Y = None, None
    if k > 1:                                       # the pictures of a large map need no more points than they show
        X, Y = ([(o + i + 0.5) * sp * k for j in range(my) for i in range(mx)] if a else [(o + j + 0.5) * sp * k for j in range(my) for i in range(mx)]
                for a, o in ((1, past.ox / sp / k), (0, past.oy / sp / k)))
    stages = [first if k == 1 and not q else past.scene(ages[-1] * (1.0 - q / (frames - 1.0)), X, Y) for q in range(frames)]
    top, low = band
    lat = lambda y: round(top + (low - top) * min(1.0, max(0.0, (y + past.oy) / frame[1])), 1)       # noqa: E731
    told = []
    for i, p in enumerate(shapes):
        g, spot = past.closed[i], min(p.cells, key=lambda c: (max(p.d[c], -rim(c)), c))
        x, y = put(g, p.x, p.y)
        told.append(dict(name=s["called"][i], share=round(len(p.cells) / float(sum(len(q.cells) for q in shapes)), 3), turned=round(-math.degrees(g[0]), 1),
                         moved_km=round(math.hypot(x - p.x, y - p.y) * km), lat=[lat(y), lat(p.y)],
                         spot=[round((spot % mx + 0.5) * p.sp + past.ox, 1), round((spot // mx + 0.5) * p.sp + past.oy, 1)]))
    seas, coasts = [], []
    for e, age in zip(nodes, ages):
        rows, sea = between(cracks, *e["parts"]), dict(parts=e["parts"], age=age, km=round(e["wide"] * km))
        if rows:
            by, n = sorted(rows, key=lambda r: r["now"]), sum(r["run"] for r in rows)
            sea.update(km=round(sum(r["run"] * r["now"] for r in rows) / n * km), low=round(by[len(by) // 10]["now"] * km), high=round(by[-1 - len(by) // 10]["now"] * km))
            ends = [[sum((r["i"][a] + r["j"][a]) / 2 for r in part) / len(part) for a in (0, 1)] for part in (by[:len(by) // 5 + 1], by[-1 - len(by) // 5:])]
            sea["widest"] = compass(ends[1][0] - ends[0][0], ends[1][1] - ends[0][1])
        seas.append(sea)
    for (i, j), rows in sorted(cracks.items()):
        n = sum(r["run"] for r in rows)
        free = [r for r in rows if r["u"]]
        side = [compass(*(sum(r["run"] * r[q][a] for r in free) for a in (0, 1))) for q in "uv"] if free else ["", ""]
        c, v, spots = math.cos(past.closed[j][0]), math.sin(past.closed[j][0]), []
        for r in rows:                              # the middle of the crack, and a few other places on it
            (x, y), (a, b), half = put(past.closed[j], *r["j"]), r["v"] or (0.0, 0.0), 0.5 * max(0.0, r["then"])
            spots.append((x + half * (c * a - v * b), y + half * (v * a + c * b)))
        x, y = (sum(p[a] for p in spots) / len(spots) for a in (0, 1))
        marks = [min(spots, key=lambda p: (math.dist(p, (x, y)), p))]
        while len(marks) < min(5, len(spots)):
            marks.append(max(spots, key=lambda p: (min(math.dist(p, q) for q in marks), p)))
        coasts.append(dict(pieces=[i, j], km=round(n * km), off_km=round(sum(r["run"] * abs(r["then"] - gap) for r in rows) / n * km), sides=side,
                           age=past.when[(i, j)], marks=[[round(x + past.ox, 1), round(y + past.oy, 1)] for x, y in marks]))
    gone, (w, h) = 0, frame                         # land that lay beyond the frame of the map
    for c, i in enumerate(lab):
        if i >= 0:
            x, y = put(past.closed[i], M["X"][c] - past.ox, M["Y"][c] - past.oy)
            gone += not (0 <= x + past.ox <= w and 0 <= y + past.oy <= h)
    thick = [SEA_T + RISE * h / 1000.0 if h >= 0 else SEA_T + WET * h / 1000.0 if t in (SEAM, SHELF) else 0.0 for h, t in zip(first["z"], first["what"])]
    end = dict(plate=first["who"], thick=[round(v, 3) for v in thick], age=[0.0 if v >= LIGHT else WAS for v in thick], home=first["home"],
               velocity=[[round((p.x - x) * km / ages[-1], 4), round((p.y - y) * km / ages[-1], 4)] for p, (x, y) in
                         ((p, put(past.closed[i], p.x, p.y)) for i, p in enumerate(shapes))])
    dj = dict(version=BEYOND if "beyond" in s else VERSION, start=s, myr=ages[-1], speed=round(speed, 3), gap_km=round(gap * km), pieces=told, seas=seas, coasts=coasts,
              events=[], young=len(P.pieces([v == -3 for v in lab], nx, ny)), beyond=round(100.0 * gone / sum(v >= 0 for v in lab), 1), ways=[[[*g, age] for g, age in w] for w in path],
              ledger=[[round(f["t"], 3), sum(1 for v in f["z"] if v >= 0), f["double"]] for f in stages], lab=lab, end=end)
    if wide:
        dj["wide"] = dict(mesh=wide["mesh"], band=band, km=wide["km"], nx=nx, ny=ny, z=z, lakes=lakes, inner=wide["inner"],
                          made=round(100.0 * sum(v >= 0 and o < 0 for v, o in zip(lab, wide["near"])) / sum(v >= 0 for v in lab), 1),
                          cut=sorted(mpw_beyond.cut(got, s["nx"], s["ny"])))
    if pins:
        dj["beside"] = []
        for e, (i, p, j, q) in zip(s["beside"], pins):
            v = math.dist(put(past.closed[i], *p), put(past.closed[j], *q))
            dj["beside"].append(dict(at=e[:2], names=e[2:], pieces=[i, j], then_km=round(v * km), now_km=round(math.dist(p, q) * km), met=v <= 2 * PIN * gap))
    return drained(M, first, lakes), dj, stages


def gen_back(out, parent, seed=None, myr=None, speed=None, guess=1, version="0", beside=(), cut=(), beyond=True):
    """The world as it may have lain before its lands parted. Writes a world folder with drift.json, plates.svg, history.svg and
    history.txt, like a run forward."""
    import time
    import mpw_import
    import mpw_names
    import mpw_strip
    from mpw_drift import _carried
    t0 = time.perf_counter()
    if os.path.abspath(parent) == os.path.abspath(out):
        raise ValueError("--out must be another folder than --parent")
    s, w = start(parent, seed, myr, speed, guess, beside, cut, beyond)
    z, dj, stages = result(s, mpw_strip.FRAMES)
    now, names = today(dj), [e for e in w["names"] if e["kind"] == "range"]
    if "wide" in dj:
        import mpw_beyond
        names = mpw_beyond.named(names, dj)
    dj["from"] = dict(parent=G.parent_ref(parent, out), title=w["title"], before=w["before"])
    count, total = len(dj["pieces"]), dj["myr"]
    keep = dict(file="drift.json", version=dj["version"], myr=0.0, back=total, speed=dj["speed"], start="map", from_latitudes=not w["scale"], title=w["title"],
                before=round(w["before"] - total, 3))
    data = dict(version=dj["version"], seed=w["mesh"]["seed"], title=mpw_strip.dated(w["title"], w["before"] - total), frame=now["mesh"]["frame"],
                params=dict(cells=now["mesh"]["cells"], plates=count, lat_top=now["band"][0], lat_bottom=now["band"][1], raster_px=w["raster"], max_places=-1),
                sources=w["sources"], layers=dict(coast="the lands of today put together" + ", made up beyond the frame" * ("wide" in dj), heights="those of today", lakes="computed", rivers="computed",
                                                  names="ranges carried on, the rest computed", settlements="none yet", latitude="stated", climate="computed",
                                                  biomes="computed", roads="none yet", plates="the lands of today", scale="stated" if w["scale"] else "from the latitudes"),
                sd=[1.0 if v >= 0 else -1.0 for v in z], lake=[0] * len(z), z=z, rivers=[], places=[],
                kmu=round(w["km"] if now is s else now["km"] * (now["nx"] - 1) / now["mesh"]["frame"][0], 6), drift=keep,
                names=_carried(names, dj["end"]["home"], z, now["nx"], now["ny"]))
    info = mpw_import.build(data, out, version, w["language"] or mpw_names.make_language(w["mesh"]["seed"]))
    G.dump(os.path.join(out, "drift.json"), dj)
    write(out, dj, stages, w["title"])
    told = tell(out)
    return dict(info, myr=total, speed=dj["speed"], pieces=count, called=[p["name"] for p in dj["pieces"]], seas=dj["seas"], coasts=dj["coasts"],
                when=mpw_strip.when(w["before"] - total), km_across=round(w["mesh"]["frame"][0] * w["km"]), made=dj.get("wide", {}).get("made", 0.0), scale_given=w["scale"], drifted=w["drifted"],
                guessed=w["guessed"], by_plates=bool(w["plate"]), globe="globe" in s,
                double=max(d / float(max(1, n)) for _, n, d in dj["ledger"]), beyond=dj["beyond"], story=told, times=dict(total=round(time.perf_counter() - t0, 2)))


# ------------------------------------------------------------------ in words
def years(v):
    return "%g" % (round(v) if v >= 10 else round(v, 1))


def listed(names):
    return " and ".join(", ".join(names).rsplit(", ", 1))


def tell(d):
    """What the run says, as lines of text. Kept in history.txt, which `names` and `edit` write again."""
    from mpw_strip import when
    dj = G.load(d, "drift.json")
    before = dj["from"]["before"]                   # the map it starts from need not be the one of today
    now, since = ("now", "since") if not before else ("later", "until then")
    cells, names = {}, {e["id"]: e["name"] for e in G.load(d, "names.json")["names"] if e["kind"] == "land"}
    m = G.load(d, "mesh.json")
    for i, part in enumerate(mpw_human.components(len(m["x"]), G._neighbours(m), mpw_human.passable(m))[1]):
        cells[i] = len(part)
    whole = max(sorted(names), key=lambda i: cells.get(i, 0)) if names else None
    call = [p["name"] for p in dj["pieces"]]
    num = lambda v: format(int(round(v / 50.0) * 50 if v >= 500 else round(v / 10.0) * 10), ",")      # noqa: E731
    out = []

    def part(head, rows):
        if rows:
            wide = max(len(a) for a, _ in rows)
            out.extend([head] + ["  %-*s  %s" % (wide, a, b) for a, b in rows])

    def width(e):
        if "low" not in e or e["high"] <= max(1.6 * e["low"], e["low"] + 3 * dj["start"]["km"]):
            return "%s km wide %s" % (num(e["km"]), now)
        if e["low"] < 3 * dj["start"]["km"]:
            return "%s closed at one end and up to %s km wide in the %s" % (now, num(e["high"]), e["widest"])
        return "%s to %s km wide %s, widest in the %s" % (num(e["low"]), num(e["high"]), now, e["widest"])
    part("Seas that opened", [("%s from %s" % tuple(listed([call[k] for k in p]) for p in sorted(e["parts"], key=lambda p: -sum(dj["pieces"][k]["share"] for k in p))),
                               "%s, %s" % (when(before - e["age"]), width(e)) if e["age"] else "not yet: they hang together") for e in dj["seas"][::-1]])
    part("Coasts that fit", [("%s and %s" % tuple("%s, %s coast" % (call[k], side) if side else call[k] for k, side in zip(e["pieces"], e["sides"])),
                              "%s km side by side, %s km off on average" % (num(e["km"]), num(e["off_km"]))) for e in sorted(dj["coasts"], key=lambda e: -e["km"])])
    lat = lambda v: "%d %s" % (abs(round(v)), "north" if round(v) > 0 else "south") if round(v) else "on the equator"       # noqa: E731
    part("Where the lands lay", [(p["name"], "%s, %s %s; moved %s km %s%s" % (lat(p["lat"][0]), now, lat(p["lat"][1]), num(p["moved_km"]), since, "" if abs(p["turned"]) < 1 else
                                 " and turned %d degrees %s" % (round(abs(p["turned"])), "clockwise" if p["turned"] > 0 else "anticlockwise"))) for p in dj["pieces"]])
    if dj.get("beside"):
        part("Side by side as you said", [("%s and %s" % tuple(e["names"]), ("%s km apart then, %s km %s" if e["met"] else "not to be had with the rest: %s km apart then, %s km %s") % (num(e["then_km"]), num(e["now_km"]), now)) for e in dj["beside"]])
    if dj["young"]:
        out.append(("Left out of it: %d island%s far from any land or in the way of another" if "globe" in dj["start"] else "Left out of it: %d island%s far from any land"
                    if "beyond" in dj["start"] else "Not there yet: %d island%s far from any land") % (dj["young"], "" if dj["young"] == 1 else "s"))
    if "wide" in dj:
        cut = [call[k] for k in dj["wide"]["cut"]]
        out.append("Beyond the map: %s run%s off it. What lies beyond its frame is made up, %.0f percent of all land" % (
            listed(cut) if len(cut) < 4 else "all %d lands" % len(cut) if len(cut) == len(call) else "%d of the %d lands" % (len(cut), len(call)), "s" * (len(cut) == 1), dj["wide"]["made"]))
    if dj["start"].get("bare"):
        out.append("Along its frame the map shows a strip of sea, as a picture with a border does. It is taken for no coast")
    nx, ny, lab = dj["start"]["nx"], dj["start"]["ny"], dj["lab"]
    cut = len({k for c, k in enumerate(lab) if k >= 0 and (c < nx or c >= nx * (ny - 1) or c % nx in (0, nx - 1))}) if "globe" not in dj["start"] and "wide" not in dj else 0
    if cut:
        out.append("Cut off: %d of the %d lands %s at the edge of the map. A map of the whole globe shows its lands in full" % (cut, len(call), "ends" if cut == 1 else "end"))
    with open(os.path.join(d, "history.txt"), "w", encoding="utf-8", newline="\n") as h:
        h.write("\n".join(["How %s broke up" % names[whole] if names else "How one land broke up", "One guess among many: the lands of %s moved and turned until coasts that face "
                           "each other lay side by side." % (dj["from"]["title"] or "the map"), "A made-up map has no past of its own, and coasts fit by chance too.", ""] + out) + "\n")
    return out


# ------------------------------------------------------------------ pictures
TINT = ("#c8553d", "#2f6f9f", "#5f8f3e", "#a05a9c", "#d99a1c", "#5b5ea6", "#2a9d8f", "#9c6644", "#d1495b", "#7a8b2f", "#577590", "#8d6a9f")
TEAR = "#a8201a"


def outline(M, z, lab, k):
    """Closed rings around the land of a piece on the map of today; the frame closes what it cuts."""
    n, nx, ny = len(z), M["nx"], M["ny"]
    rim = [*range(nx), *(j * nx + nx - 1 for j in range(1, ny)), *(n - 2 - i for i in range(nx - 1)), *((ny - 2 - j) * nx for j in range(ny - 2))]
    twin = {c: n + i for i, c in enumerate(rim)}
    H = [v if lab[c] == k else -max(v, 0.1) if lab[c] >= 0 else min(v, -0.1) for c, v in enumerate(z)] + [-200.0] * len(rim)     # two pieces share their border
    tris = list(M["tris"])
    for a, b in zip(rim, rim[1:] + rim[:1]):
        tris += [(a, b, twin[a]), (b, twin[b], twin[a])]
    return G.coast_lines(M["X"] + [M["X"][c] for c in rim], M["Y"] + [M["Y"][c] for c in rim], H, tris)


def cutouts(dj, title):
    """The page plates.svg: the map of today cut along its coasts and laid together again, beside the map as it is."""
    import base64
    import html
    import mpw_import
    import mpw_render
    import mpw_strip
    s, before = today(dj), dj["from"]["before"]
    M = mpw_import.make_mesh(s["mesh"]["seed"], *s["mesh"]["frame"], s["mesh"]["cells"])
    nx, ny, sp, (w, h), inner = M["nx"], M["ny"], M["sp"], s["mesh"]["frame"], s.get("inner")
    ox, oy, u, wide, gap = (M["gx0"] - 0.5) * sp, (M["gy0"] - 0.5) * sp, w / 1000.0, 520.0, 14.0
    high, count, km = wide * h / w, len(dj["pieces"]), s["km"] / sp
    rings = [outline(M, s["z"], dj["lab"], k) for k in range(count)]
    drawn = lambda q: "".join("M" + "L".join("%.1f %.1f" % p for p in r) + "Z" for r in q)      # noqa: E731
    path = [drawn(q) for q in rings]
    alone = drawn(outline(M, s["z"], dj["lab"], -3)) if "beyond" in dj["start"] and -3 in dj["lab"] else ""         # islands that the old map leaves out
    box = "M%.1f %.1fH%.1fV%.1fH%.1fZ" % (inner[0], inner[1], inner[2], inner[3], inner[0]) if inner else ""
    png = base64.b64encode(mpw_strip.picture(nx, ny, [max(v, 30.0) / 1000.0 for v in s["z"]], 400)).decode("ascii")
    o = ['<defs><image id="relief" x="%.2f" y="%.2f" width="%.2f" height="%.2f" preserveAspectRatio="none" href="data:image/png;base64,%s"/>' % (ox, oy, nx * sp, ny * sp, png)]
    o += ['<clipPath id="land%d"><path clip-rule="evenodd" d="%s"/></clipPath>' % (k, d) for k, d in enumerate(path)] + ["</defs>"]
    then = []
    for k in range(count):                          # today to then, about the corner that motions count from
        t, x, y = where([(g[:3], g[3]) for g in dj["ways"][k]], dj["myr"])
        c, v = math.cos(t), math.sin(t)
        then.append((c, v, x + ox - c * ox + v * oy, y + oy - v * ox - c * oy))
    move = ["matrix(%.6f %.6f %.6f %.6f %.3f %.3f)" % (c, v, -v, c, x, y) for c, v, x, y in then]
    lines = [48, 48 + high + gap]
    cuts = []                                       # where the frame of today cuts a land
    for q in rings if not inner else ():
        on = [[tuple(abs(v - e) < 1e-6 for v, e in ((x, 0.0), (y, 0.0), (x, w), (y, h))) for x, y in r] for r in q]
        cuts.append("".join("M%.1f %.1fL%.1f %.1f" % (*r[i], *r[i + 1]) for r, f in zip(q, on) for i in range(len(r) - 1) if any(a and b for a, b in zip(f[i], f[i + 1]))))
    cuts, cut = cuts or [""] * count, False

    def label(taken, tries, text, size, look):
        """A label at the first of some places where it hides no other."""
        for x, y in tries:
            b = mpw_render.text_box(x, y, size, text, "middle", pad=2 * u)
            if b[0] > 0 and b[2] < w and b[1] > 0 and b[3] < h and not any(mpw_render.overlap(b, t) for t in taken):
                taken.append(b)
                return ['<text %s x="%.1f" y="%.1f" font-size="%.1f" text-anchor="middle" stroke="#fff" stroke-width="%.1f" paint-order="stroke">%s</text>' % (
                    look, x, y, size, 0.2 * size, html.escape(text))]
        return []
    for side, (x0, now) in enumerate(((gap, False), (2 * gap + wide, True))):
        o.append('<svg class="%s" x="%.1f" y="%.1f" width="%.1f" height="%.1f" viewBox="0 0 %.2f %.2f"><rect width="100%%" height="100%%" fill="#a9cbdf"/>' % (
            "now" if now else "then", x0, lines[0], wide, high, w, h))
        turn = ["" if now else ' transform="%s"' % move[k] for k in range(count)]
        o += ['<path d="%s"%s fill="none" stroke="#cfe5ee" stroke-width="%.1f" stroke-linejoin="round"/>' % (path[k], turn[k], dj["gap_km"] / km) for k in range(count)]
        dots = [(x, y) if now else (then[k][0] * x - then[k][1] * y + then[k][2], then[k][1] * x + then[k][0] * y + then[k][3])
                for e in dj.get("beside", ()) for (x, y), k in zip(e["at"], e["pieces"])]       # places that were said to lie side by side
        taken = [(x - 7 * u, y - 7 * u, x + 7 * u, y + 7 * u) for x, y in dots]
        for k in range(count):
            o.append('<g class="piece"%s><g clip-path="url(#land%d)"><use href="#relief"/><path d="%s" fill="%s" fill-opacity="0.42" fill-rule="evenodd"/></g>'
                     '<path d="%s" fill="none" stroke="#33424a" stroke-width="%.2f"/></g>' % (turn[k], k, path[k], TINT[k % len(TINT)], path[k], 1.3 * u))
            if inner:                               # paler where it is made up, and a line where the frame of the map runs
                o.append('<g class="made"%s><g clip-path="url(#land%d)"><path d="M0 0H%.1fV%.1fH0Z%s" fill="#fff" fill-opacity="0.4" fill-rule="evenodd"/>%s</g></g>' % (
                    turn[k], k, w, h, box, "" if now else '<path class="cut" d="%s" fill="none" stroke="#fff" stroke-width="%.1f" stroke-dasharray="%.0f %.0f"/>' % (box, 2.0 * u, 7 * u, 6 * u)))
        if now and alone:
            o.append('<g class="alone"><path d="%s" fill="#d9d6cc" fill-rule="evenodd" stroke="#33424a" stroke-width="%.2f"/></g>' % (alone, 1.3 * u))
        if now and inner:
            o.append('<path class="frame" d="%s" fill="none" stroke="#33424a" stroke-width="%.1f" stroke-dasharray="%.0f %.0f"/>' % (box, 2.0 * u, 9 * u, 7 * u))
        for i in range(count if not now else 0):    # land over land
            for j in range(i):
                o.append('<g%s><g clip-path="url(#land%d)"><path class="double" transform="%s" d="%s" fill="#e01b24" fill-opacity="0.75" fill-rule="evenodd"/></g></g>' % (
                    turn[i], i, "matrix(%.6f %.6f %.6f %.6f %.3f %.3f)" % _within(then[i], then[j]), path[j]))
        for k in range(count if not now else 0):
            if cuts[k]:
                cut = True
                o.append('<path class="cut" d="%s"%s fill="none" stroke="#fff" stroke-width="%.1f" stroke-dasharray="%.0f %.0f"/>' % (cuts[k], turn[k], 2.4 * u, 7 * u, 6 * u))
        for k, p in enumerate(dj["pieces"]):        # the largest first; a small land without room keeps its letter
            (c, v, a, b), (x, y) = (1.0, 0.0, 0.0, 0.0) if now else then[k], p["spot"]
            size = (30.0 if p["share"] >= 0.12 else 24.0) * u
            x, y = c * x - v * y + a, v * x + c * y + b + 0.35 * size
            place = [(x + dx * size, y + dy * size) for dx, dy in ((0, 0), (0, 1), (0, -1), (2, 0), (-2, 0), (0, 2), (0, -2), (3, 1), (-3, 1), (3, -1), (-3, -1))]
            o += label(taken, place, p["name"], size, 'class="land" font-weight="bold"') or label(taken, place[:1], P.letter(k), size, 'class="land" font-weight="bold"')
        for e in sorted(dj["coasts"], key=lambda e: -e["km"]) if not now else ():
            if e["age"]:
                o += label(taken, [(x, y + 8 * u) for x, y in e["marks"]], years(e["age"]), 25 * u, 'class="when" font-weight="bold" font-style="italic" fill="%s"' % TEAR)
        o += ['<circle class="pin" cx="%.1f" cy="%.1f" r="%.1f" fill="#fff" stroke="#222" stroke-width="%.1f"/>' % (x, y, 6 * u, 2.6 * u) for x, y in dots]
        o.append('<rect width="100%%" height="100%%" fill="none" stroke="#555" stroke-width="%.1f"/></svg>' % (2 * u))
    W, H = 2 * wide + 3 * gap, lines[1] + 48
    foot = ["red numbers: when the sea between opened, million years ago" if not before else "red numbers: million years from the break to the map on the right"]
    foot += ["bright red: land over land"] * any(d for _, _, d in dj["ledger"][:1]) + ["dashed: the map on the right ends there"] * cut + ["dashed: the frame of the map, paler: made up"] * bool(inner) + ["grey: islands left out"] * bool(alone) + ["dots: places said to lie side by side"] * ("beside" in dj)
    head = '<g font-family="sans-serif" fill="#222"><text x="%.1f" y="31" font-size="19">%s</text><text x="%.1f" y="31" font-size="19">%s</text>' % (
        gap, html.escape(mpw_strip.dated(title, before - dj["myr"])), 2 * gap + wide, mpw_strip.when(before))
    return "\n".join(['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d" width="%d" height="%d" role="img" aria-label="the lands of today put together">' % (W, H, W, H),
                      '<rect width="100%" height="100%" fill="#fff"/>', head] + o + ['<text x="%.1f" y="%.1f" font-size="13" fill="#555">%s</text><text x="%.1f" y="%.1f" font-size="13" fill="#555">%s</text></g></svg>' % (
                          gap, lines[1] + 9, "one guess among many: coasts that face each other across a sea, laid side by side", gap, lines[1] + 29, "; ".join(foot))]) + "\n"


def _within(a, b):
    """Motion b as seen from inside a group that motion a has moved: first b, then a turned back."""
    c, v = a[0], -a[1]
    x, y = b[2] - a[2], b[3] - a[3]
    p, q = c * b[0] - v * b[1], v * b[0] + c * b[1]
    return p, q, -q, p, c * x - v * y, v * x + c * y


def strip(dj, stages, title, across=0):
    """The page history.svg: the map at even steps from the break to today. across: cells across a stage that shows the whole globe."""
    import mpw_strip
    s = today(dj)
    when = {}
    for e in dj["seas"]:
        for i in e["parts"][0]:
            for j in e["parts"][1]:
                when[(min(i, j), max(i, j))] = e["age"]
    n = len(stages[0]["z"])
    k = 1 if n == s["nx"] * s["ny"] else int(round(math.sqrt(s["nx"] * s["ny"] / float(n))))
    nx, ny = (across, n // across) if across else (-(-s["nx"] // k), -(-s["ny"] // k))
    m = dict(nx=nx, ny=ny, sp=1.0, gx0=0, gy0=0, x=[c % nx + 0.5 for c in range(n)], y=[c // nx + 0.5 for c in range(n)])

    def lines(f):
        got = {}
        for a, b, pair, _, _ in P.edges_of(f["who"], dict(m, x=[40.0 * v for v in m["x"]], y=[40.0 * v for v in m["y"]])):
            if f["mid"][a] and f["mid"][b] and when[pair]:
                if f["t"] >= when[pair] - 1e-6:
                    got.setdefault("tear", []).append((a, b, 0))
                elif f["z"][a] < 0 and f["z"][b] < 0:
                    got.setdefault("ridge", []).append((a, b, 0))
        return [(kind, TEAR if kind == "tear" else "#fff", "1.5", "5 3" if kind == "tear" else "", got[kind]) for kind in sorted(got)]
    show = [dict(f, z=[v / 1000.0 for v in f["z"]], root=[p if t == LAND else -1 for p, t in zip(f["who"], f["what"])]) for f in stages]
    return mpw_strip.page(show, m, title, lines, lambda f: mpw_strip.when(dj["from"]["before"] - f["t"]),
                          [(TEAR, "5 3", "will tear here"), ("#fff", "", "new sea floor comes up here")] + [("#222", "6 4", "the frame of the map; beyond it all is made up")] * ("inner" in s),
                          "letters: the lands of today",
                          ", ".join("%s %s" % (P.letter(i), p["name"]) if p["name"] != "land " + P.letter(i) else p["name"] for i, p in enumerate(dj["pieces"])), True,
                          [v / s["mesh"]["frame"][i % 2] for i, v in enumerate(s["inner"])] if "inner" in s else None)


def write(out, dj, stages, title):
    """history.svg and plates.svg of a run back."""
    if "globe" in dj["start"]:
        import mpw_pangaea
        return mpw_pangaea.write(out, dj, stages, title)
    for name, page in (("history.svg", strip(dj, stages, "How %s came about" % title)), ("plates.svg", cutouts(dj, title))):
        with open(os.path.join(out, name), "w", encoding="utf-8", newline="\n") as f:
            f.write(page)


# ------------------------------------------------------------------ check
def again_today(s, z):
    """Whether the last stage is the map the run started from; where that map only guesses at depths, its sea need only be sea."""
    return all(a == b or b < 0 > a and s.get("shallow", False) for a, b in zip(z, s["z"]))


def bars(d, determinism=True):
    """Bars of a world put together from the lands of another: (name, ok, detail)."""
    import shutil
    import tempfile
    import mpw_strip
    from mpw_drift import FILES
    dj, m = G.load(d, "drift.json"), G.load(d, "mesh.json")
    if "globe" in dj["start"]:
        import mpw_pangaea
        return mpw_pangaea.bars(d, determinism)
    s, today_z, nx, ny, sp, X, Y, lab, home = dj["start"], today(dj)["z"], m["nx"], m["ny"], m["sp"], m["x"], m["y"], dj["lab"], dj["end"]["home"]
    ox, oy, grid = (m["gx0"] - 0.5) * sp, (m["gy0"] - 0.5) * sp, G.Grid(X, Y, sp)
    x0, x1, y0, y1, seen, dry, off, size = min(X), max(X), min(Y), max(Y), 0, 0, [], [0.0, 0.0]
    for k in range(len(dj["pieces"])):              # the finished map must hold every land of today, moved but neither bent nor stretched
        g = where([(e[:3], e[3]) for e in dj["ways"][k]], dj["myr"])
        for c, v in enumerate(lab):
            if v == k and all(today_z[o] >= 0 for o, _ in P.around(c, nx, ny)):
                x, y = put(g, X[c] - ox, Y[c] - oy)
                if x0 <= x + ox <= x1 and y0 <= y + oy <= y1:
                    seen += 1
                    dry += not m["ocean"][grid.near(x + ox, y + oy, 1)[0][1]]
        pairs = [((X[h], Y[h]), (X[c], Y[c])) for c, h in enumerate(home) if h >= 0 and lab[h] == k and not m["ocean"][c]]
        if len(pairs) >= 10:
            g, n = nearest(pairs), len(pairs)
            off += [math.dist(put(g, *a), b) / sp for a, b in pairs]
            for i in (0, 1):
                mean = [sum(p[i][q] for p in pairs) / n for q in (0, 1)]
                size[i] += sum(math.dist(p[i], mean) ** 2 for p in pairs)
    n = max(1, len(off))
    off, size = sum(off) / n, 100.0 * (math.sqrt(size[1] / size[0]) - 1.0) if size[0] else 0.0
    out = [("back: every land of today lies in the old one with its shape and size", off <= 0.48 and abs(size) <= max(1.5, 900.0 / n) and dry >= 0.99 * seen,
            "a cell lies %.2f cells on average from where one motion of its land puts it, all lands together keep their size within %.1f%%, %.1f%% of the "
            "ground behind today's coasts is land" % (off, abs(size), 100.0 * dry / max(1, seen)))]
    worst = max((100.0 * b / max(1, a), t) for t, a, b in dj["ledger"]) if dj["ledger"] else (0.0, 0.0)
    out.append(("back: hardly any land lies over other land at any stage", worst[0] <= 5.0, "%.1f%% at most, %s" % (worst[0], mpw_strip.when(dj["from"]["before"] - worst[1]))))
    land = P.pieces([not v for v in m["ocean"]], nx, ny)
    if s["plate"]:                                  # a sea within a plate never opened: the lands of one plate count as one
        for k in range(len(dj["pieces"])):
            on = [p for p in land if sum(dj["end"]["plate"][c] == k for c in p) >= 3]
            land = [p for p in land if p not in on] + [[c for p in on for c in p]]
    share = 100.0 * max([len(p) for p in land] + [0]) / max(1, sum(len(p) for p in land))
    out.append(("back: the lands lie together as one", share >= 90.0, "%.0f%% of all land in one piece%s" % (share, ", seas within a plate aside" if s["plate"] else "")))
    if "wide" in dj:
        import mpw_beyond
        same = mpw_beyond.kept(dj)
        out.append(("back: inside its frame the wider map is the map of today", same >= KEPT, "land and sea agree on %.2f%% of its cells off the coasts" % same))
    name = "back: the run made again ends with the map of today and gives the same files"
    if not determinism:
        return out + [(name, True, "skipped (--no-regen)")]
    tmp, data = tempfile.mkdtemp(prefix="mpw-back-"), G.load(d, "import.json")
    try:
        z, again, stages = result(s, mpw_strip.FRAMES)
        again["from"] = dj["from"]
        G.dump(os.path.join(tmp, "drift.json"), again)
        write(tmp, again, stages, dj["from"]["title"])
        diff = [] if z == data["z"] else ["heights"]
        if len(stages[-1]["z"]) == len(today_z) and not again_today(dict(s, z=today_z), stages[-1]["z"]):
            diff.append("the last stage")
        for fn in FILES:
            with open(os.path.join(d, fn), "rb") as a, open(os.path.join(tmp, fn), "rb") as b:
                if a.read() != b.read():
                    diff.append(fn)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return out + [(name, not diff, "heights, last stage, %s" % ", ".join(FILES) if not diff else "differ: " + ", ".join(diff))]
