"""Find every symbol on a map picture that looks like one somebody points at (`--like X,Y=KIND` of `read` and `import`).

A symbol is read by its ink, the pixels darker than the mean of the square around them, or by its light parts. A disc around the
place pointed at is laid over every place of the picture at once. Its marks have to meet marks, one pixel off at most, and the
rest of it places without. Lines and names that run into a symbol cost a few of them, so a part may miss. (A partial Hausdorff
distance, Huttenlocher, Klanderman and Rucklidge 1993, both ways round.) The picture is one long whole number with a bit for each
pixel, so a step over all places is a shift and an addition. The places left are judged by two shares: how many pixels have the
grey they should have, and how well the slightly blurred greys go up and down together (normalised cross-correlation, Lewis
1995). A name over a part of a symbol hurts the second more, a plain spot of ground passes the first, so the product decides.

The symbol is what these places have in common: roads, names and coasts beside it differ from one place to the next. So its
outline need not be given, and the search is done again with the whole symbol, clean of what stood around the example. Where the
right symbol was learned, the scores leave a wide gap between the finds and all the rest, and the limit lies in that gap. Discs
of several sizes are tried. The one kept has many finds, a wide gap, and tells more about the picture than the places where it
stands: so a part of a symbol does not win over the whole, nor a symbol with a road beside it over the symbol.
"""
import itertools
import math
import operator

FIRST = (7, 10, 14, 5, 19, 26)          # px, radii of the disc the search begins with, the most useful first
MARK, ROUND = 22, 12    # grey levels from the mean of the square, and half its side in px
LEAST = 34              # grey levels between the darkest and the lightest of a disc, at least
SAME = 24               # grey levels by which one place may differ from the others
AGREE = 0.7             # share of the places that have to agree on a pixel of the symbol; more when there are few, by FEW over their number
FEW = 1.2
STANDS = 0.6            # share of the places at which a pixel of the symbol stands out from what lies around it
REACH = 46              # px, how far from the middle a symbol is looked for
MANY = 24               # places a symbol is learned from, at most
MARKS_HIT, REST_HIT = 0.7, 0.5    # share of the marks of a symbol and of the rest of it that have to agree
DISC_HIT = (0.95, 0.85), (0.8, 0.6)       # and of a disc: a strict look first, a wide one when that finds less than THREE
THREE = 3
POINTS = (90, 60)       # marks and other pixels tried, at most
CROWD = 8000           # places looked at closely, at most: when more fit, those that fit best
ALIKE = 0.6             # least product of the two shares for a disc
LOW = 0.42              # places are kept down to here, to see how far the finds stand above all the rest
GAP = 0.5, 0.85         # the limit lies in the widest gap of the scores between these two
GAP_LEAST = 0.05        # a narrower gap is none: the template fits a bit of everything
CLEAR = (0.2, 5), (0.3, 3)        # width of the gap and number of finds with which no other disc needs to be tried
DIP = 0.62, 0.85        # trees come in many sizes and leave no gap: there the limit lies in the dip between these two
BAND = 0.04             # scores so near each other are counted together
SURE, DEEP = 2.0, 0.45  # the hump above the dip: how sure it is no accident (standard errors), and how deep the dip is against it, at least
CLEARLY = 3.0, 0.8      # and no other disc needs to be tried
FIRST_LOOK = 0.12       # a third of the rows is looked at first; so much less than the least may come out
ROUNDS = 4
APART = 0.4             # of the size: two symbols stand at least so far apart
APIECE = 4.0            # neighbouring pixels say much the same: so many of them count as one
ONE, SIZES = (1.0,), (0.8, 0.89, 1.0, 1.12, 1.25)     # of the example: one, and for symbols that come in many sizes, as trees do
FLOCK = 5               # finds of a symbol that comes in many sizes, at least: three trees are no wood
TOP = 12                # with many sizes no gap parts the like from the others while it learns: so many of the best are taken
INK, LIGHT = 1, 2
LONGEST = 2000          # px, about the longer side of the picture that is searched: a larger one is thinned by a whole number
GROWN = "forest", "hill", "mountain"            # kinds whose symbols come in many sizes on one map
SAME_AS = {"tree": "forest", "trees": "forest", "wood": "forest", "woods": "forest", "hills": "hill", "mountains": "mountain"}
RING = [(a, b) for a in (-1, 0, 1) for b in (-1, 0, 1)]


class Missing(ValueError):
    """Nothing else looks like what stands at the place."""


def grey(img, channel=3):
    """One channel (0 red, 1 green, 2 blue, 3 brightness) as rows of bytes."""
    if channel < 3:
        return [bytes(r[channel::3]) for r in img.rows]
    return [bytes((a * 77 + b * 150 + c * 29) >> 8 for a, b, c in zip(r[::3], r[1::3], r[2::3])) for r in img.rows]


def sorts(g, least, r):
    """Rows of INK, LIGHT and 0: a pixel so much darker or lighter than the mean of the square around it, or neither."""
    w, h = len(g[0]), len(g)
    col = [0] * w
    for y in range(min(r, h)):
        col = list(map(operator.add, col, g[y]))
    out, top, low = [], 0, min(r, h)
    lo, hi = [max(0, x - r) for x in range(w)], [min(w, x + r + 1) for x in range(w)]
    wide = [b - a for a, b in zip(lo, hi)]
    for y in range(h):
        if y + r < h:
            col = list(map(operator.add, col, g[y + r]))
            low = y + r + 1
        if y - r - 1 >= 0:
            col = list(map(operator.sub, col, g[y - r - 1]))
            top = y - r
        run = [0]
        run.extend(itertools.accumulate(col))
        n = low - top
        out.append(bytes(0 if -least < v - (run[b] - run[a]) / (k * n) < least else 1 if v * k * n < run[b] - run[a] else 2
                         for v, a, b, k in zip(g[y], lo, hi, wide)))
    return out


def blurred(g):
    """The rows with each pixel mixed with its eight neighbours, so that half a pixel more or less does not matter."""
    a = [bytes((p + 2 * q + r + 2) >> 2 for p, q, r in zip(b[:1] + b[:-1], b, b[1:] + b[-1:])) for b in g]
    return [bytes((p + 2 * q + r + 2) >> 2 for p, q, r in zip(a[max(0, y - 1)], a[y], a[min(len(a) - 1, y + 1)])) for y in range(len(a))]


def _count(mask, points, wide):
    """How many of the points are set in the mask, for every place at once: the count as a list of bit planes."""
    planes = []
    for x, y in points:
        s = y * wide + x
        v = mask >> s if s >= 0 else mask << -s
        for i, p in enumerate(planes):
            planes[i], v = p ^ v, p & v
        if v:
            planes.append(v)
    return planes


def _least(planes, need):
    """The places whose count is at least so high."""
    if need >> len(planes):
        return 0
    more, same = 0, -1
    for i in range(len(planes) - 1, -1, -1):
        if need >> i & 1:
            same &= planes[i]
        else:
            more |= same & planes[i]
            same &= ~planes[i]
    return more | same


def _thin(points, most):
    """At most so many of the points, spread evenly over them."""
    points = sorted(points)
    return points if len(points) <= most else [points[i * len(points) // most] for i in range(most)]


def _runs(points, w):
    """The points as stretches of the flat picture."""
    out = []
    for i, j in points:
        q = j * w + i
        if out and out[-1][1] == q:
            out[-1][1] = q + 1
        else:
            out.append([q, q + 1])
    return out


def _unit(v):
    m = sum(v) / len(v)
    n = math.sqrt(sum((q - m) ** 2 for q in v)) or 1.0
    return [(q - m) / n for q in v]


class Template:
    """A symbol as points round its middle. val: {(x, y): (grey, is it a mark)}; beside: the same with some of what lies round it.
    sort: INK or LIGHT, what its marks are."""

    def __init__(self, val, sort, size, w, beside=None):
        self.val, self.beside, self.sort, self.size, self.w = val, beside or val, sort, size, w
        self.off = sorted(val, key=lambda p: (p[1], p[0]))
        marks = {p for p in self.off if val[p][1]}
        self.many = len(marks), len(val) - len(marks)
        self.marks = _thin(marks, POINTS[0])
        self.rest = _thin([(x, y) for x, y in self.off if not any((x + a, y + b) in marks for a, b in RING)], POINTS[1])
        soft, self.lo, self.hi = [], [], []
        for x, y in self.off:
            near = [(self.beside[q][0], (2 - abs(a)) * (2 - abs(b))) for a, b, q in ((a, b, (x + a, y + b)) for a, b in RING) if q in self.beside]
            soft.append(sum(q * k for q, k in near) / float(sum(k for _, k in near)))
            self.lo.append(min(q for q, _ in near) - SAME)
            self.hi.append(max(q for q, _ in near) + SAME)
        self.unit, self.runs = _unit(soft), _runs(self.off, w)
        few = [k for k, p in enumerate(self.off) if p[1] % 3 == 0] if len(self.off) >= 240 else []       # for a first look
        self.few = (_runs([self.off[k] for k in few], w), _unit([soft[k] for k in few])) if len(few) >= 60 else None
        xs = [p[0] for p in self.off]
        self.box = min(xs), max(xs), self.off[0][1], self.off[-1][1]

    def scaled(self, f):
        """The same symbol, so many times as large."""
        if f == 1:
            return self
        x0, x1, y0, y1 = (int(math.floor(v * f)) + d for v, d in zip(self.box, (-2, 3, -2, 3)))
        val, beside = {}, {}
        for j in range(y0, y1 + 1):
            for i in range(x0, x1 + 1):
                u, v = i / f, j / f
                a, b = int(math.floor(u)), int(math.floor(v))
                part = [(self.beside.get((a + p, b + q)), (u - a if p else 1 - u + a) * (v - b if q else 1 - v + b)) for p in (0, 1) for q in (0, 1)]
                part = [(c[0], k) for c, k in part if c and k]
                if not part:
                    continue
                p = int(round(u)), int(round(v))
                k = self.beside.get(p)
                beside[i, j] = int(round(sum(c * q for c, q in part) / sum(q for _, q in part))), bool(k and k[1])
                if p in self.val:
                    val[i, j] = beside[i, j]
        return Template(val, self.sort, self.size * f, self.w, beside)


class Page:
    """A picture made ready for the search. g: rows of grey."""

    def __init__(self, g):
        self.g, self.w, self.h = g, len(g[0]), len(g)
        self.wide = self.w + 2 * REACH + 4
        rows, pad = sorts(g, MARK, ROUND), b"\0" * (self.wide - self.w)
        self.flat, self.soft, self.sort = b"".join(g), b"".join(blurred(g)), b"".join(rows)
        long = b"".join(r + pad for r in rows)[::-1]
        full = (1 << self.w) - 1
        for _ in range(self.h.bit_length()):        # the rows one below the other, twice as many each time
            full |= full << self.wide * ((full.bit_length() + self.wide - 1) // self.wide)
        full &= (1 << self.wide * self.h) - 1
        self.near, self.off, self.says = [0], [0], [(0, 0)]
        for k in (INK, LIGHT):
            m = int(long.translate(bytes(49 if i == k else 48 for i in range(256))), 2) & full
            part = min(0.5, max(0.005, bin(m).count("1") / float(self.w * self.h)))
            self.says.append((-math.log(part, 2) / APIECE, -math.log(1 - part, 2) / APIECE))      # what a mark and any other pixel tell, in bits
            self.off.append(full & ~m)
            m |= m << 1 | m >> 1                    # one pixel off is near enough
            self.near.append(m | m << self.wide | m >> self.wide)

    def places(self, t, marks, rest):
        """Pixels where so much of the template meets its like. Where that is too many, those where more does."""
        a, b = _count(self.near[t.sort], t.marks, self.wide), _count(self.off[t.sort], t.rest, self.wide)
        for k in range(6):
            more = k / 6.0                          # of the way from the least that will do to all of it
            v = _least(a, int(math.ceil((marks + (1 - marks) * more) * len(t.marks))))
            if t.rest:
                v &= _least(b, int(math.ceil((rest + (1 - rest) * more) * len(t.rest))))
            s = bin(v & (1 << self.wide * self.h) - 1)[:1:-1]
            if s.count("1") <= CROWD:
                break
        i = s.find("1")
        while i >= 0:
            y, x = divmod(i, self.wide)
            if x < self.w:
                yield x, y
            i = s.find("1", i + 1)

    def _along(self, unit, runs, p):
        """The correlation of the blurred greys there."""
        v = b"".join([self.soft[p + a:p + b] for a, b in runs])
        m, n = sum(v), float(len(v))
        return sum(map(operator.mul, unit, v)) / math.sqrt(max(1e-9, sum(map(operator.mul, v, v)) - m * m / n))

    def score(self, t, x, y, least=0.0):
        """How much the place looks like the template, 0 to 1. Not worked out to the end where it is less than the least."""
        x0, x1, y0, y1 = t.box
        if x + x0 < 0 or y + y0 < 0 or x + x1 >= self.w or y + y1 >= self.h:
            return 0.0
        p = y * self.w + x
        if t.few and self._along(t.few[1], t.few[0], p) < least - FIRST_LOOK:
            return 0.0
        like = self._along(t.unit, t.runs, p)
        if like < least or like <= 0:
            return 0.0
        v = b"".join([self.flat[p + a:p + b] for a, b in t.runs])
        return like * ((sum(map(operator.le, t.lo, v)) + sum(map(operator.ge, t.hi, v))) / float(len(v)) - 1)

    def search(self, t, least, marks=MARKS_HIT, rest=REST_HIT, sizes=ONE):
        """[(score, x, y, size in px)] of the places that look like the template, the best first."""
        got = []
        for f in sizes:
            u = t.scaled(f)
            for x, y in self.places(u, marks, rest):
                s = self.score(u, x, y, least)
                if s >= least:
                    got.append((s, x, y, u.size))
        out, at, cell = [], {}, APART * max([t.size] + [p[3] for p in got])
        for s, x, y, size in sorted(got, key=lambda p: (-p[0], p[2], p[1])):
            i, j = int(x / cell), int(y / cell)
            if all(max(abs(x - a), abs(y - b)) > APART * max(size, c) for p, q in RING for a, b, c in at.get((i + p, j + q), ())):
                out.append((s, x, y, size))
                at.setdefault((i, j), []).append((x, y, size))
        return out

    def worth(self, t, n):
        """What n finds of a template tell about the picture beyond their places, in bits. The example itself does not count."""
        return (n - 1) * (sum(map(operator.mul, t.many, self.says[t.sort])) - math.log(self.w * self.h, 2))


def disc(page, x, y, r, sort):
    """The disc around the place, or None when no such marks are in it."""
    w = page.w
    beside = {(i, j): (page.flat[(y + j) * w + x + i], page.sort[(y + j) * w + x + i] == sort)
              for j in range(-r - 1, r + 2) for i in range(-r - 1, r + 2) if 0 <= x + i < w and 0 <= y + j < page.h}
    val = {p: v for p, v in beside.items() if math.hypot(*p) <= r + 0.3}
    v = sorted(q for q, _ in val.values())
    t = Template(val, sort, 2 * r + 1, w, beside)
    return t if v[-1 - len(v) // 20] - v[len(v) // 25] >= LEAST and t.many[0] >= 5 and t.rest else None


def common(page, places, reach):
    """What the places have in common, so many px round their middles: {(x, y): (median grey, share with ink there, share with a
    light mark, share that agrees with the median)}."""
    w, h, mid, vals = page.w, page.h, {}, {}
    for j in range(-reach, reach + 1):
        for i in range(-reach, reach + 1):
            at = [(y + j) * w + x + i for x, y in places if 0 <= x + i < w and 0 <= y + j < h]
            if at and 2 * len(at) >= len(places):
                v = sorted(page.flat[p] for p in at)
                k = [page.sort[p] for p in at]
                mid[i, j], vals[i, j] = v[len(v) // 2], (v, k.count(INK) / float(len(k)), k.count(LIGHT) / float(len(k)))
    out = {}
    for (i, j), (v, a, b) in vals.items():          # the places lie up to a pixel off each other, so an edge may shift by one
        by = [mid[q] for q in ((i + p, j + q) for p, q in RING) if q in mid]
        lo, hi = min(by) - SAME, max(by) + SAME
        out[i, j] = mid[i, j], a, b, sum(1 for q in v if lo <= q <= hi) / float(len(v))
    return out


def _filled(own):
    """The points with all they shut in."""
    xs, ys = [p[0] for p in own], [p[1] for p in own]
    x0, x1, y0, y1 = min(xs) - 1, max(xs) + 1, min(ys) - 1, max(ys) + 1
    out, todo = {(x0, y0)}, [(x0, y0)]
    while todo:
        i, j = todo.pop()
        for q in ((i + 1, j), (i - 1, j), (i, j + 1), (i, j - 1)):
            if x0 <= q[0] <= x1 and y0 <= q[1] <= y1 and q not in own and q not in out:
                out.add(q)
                todo.append(q)
    return {(i, j) for i in range(x0, x1 + 1) for j in range(y0, y1 + 1)} - out


def _grown(points):
    return {(i + a, j + b) for i, j in points for a, b in RING}


def learned(page, places, r, sort, at=(0, 0)):
    """The template of what these places have in common, or None. It is what stands out as ink or as a light mark at nearly all of
    them, the piece nearest to the point at (from their middles), and all that shuts in. Two or three places may have a part of a name in common, so
    the symbol may grow beyond the disc only with their number."""
    reach = min(REACH, r + 4 + int(2 * r * min(1.0, max(0, len(places) - 3) / 3.0)))
    both, need = common(page, places, reach), min(1.0, AGREE + FEW / len(places))
    plain = sorted(v[0] for v in both.values() if max(v[1:3]) < 1 - STANDS) or [v[0] for v in both.values()]
    ground = plain[len(plain) // 2]                 # beside a dark line plain ground looks light, so a mark differs from the ground too
    mark = {p for p, v in both.items() if v[3] >= need and (v[1] >= STANDS and v[0] <= ground - SAME or v[2] >= STANDS and v[0] >= ground + SAME)}
    near = min(mark, key=lambda p: ((p[0] - at[0]) ** 2 + (p[1] - at[1]) ** 2, p)) if mark else None
    own = {near} if near and math.hypot(near[0] - at[0], near[1] - at[1]) <= r else set()
    todo = list(own)
    while todo:
        i, j = todo.pop()
        for q in ((i + a, j + b) for a, b in RING):
            if q in mark and q not in own:
                own.add(q)
                todo.append(q)
    own = _filled(own) if own else own
    if len(own) < 9 or not any(both[p][sort] > 0.5 for p in own if p in both):
        return None
    xs, ys = [p[0] for p in own], [p[1] for p in own]
    mx, my = int(round((min(xs) + max(xs)) / 2.0)), int(round((min(ys) + max(ys)) / 2.0))
    wide = _grown(own)
    beside = {(i - mx, j - my): (both[i, j][0], both[i, j][sort] > 0.5) for i, j in _grown(_grown(wide)) if (i, j) in both}
    val = {(i - mx, j - my): beside[i - mx, j - my] for i, j in wide if (i, j) in both and ((i, j) in own or both[i, j][3] >= need)}
    return Template(val, sort, max(max(xs) - min(xs), max(ys) - min(ys)) + 1, page.w, beside)


def limit(scores, least=2):
    """(limit, width): the middle of the widest gap in the scores, best first, and how wide it is. At least so many stay above."""
    lo, hi = GAP
    best, t = (0.0, lo), [min(1.0, v) for v in scores] + [LOW]
    for k in range(min(least, len(scores)), len(t)):
        a, b = min(t[k - 1], hi), max(t[k], lo)
        if a - b > best[0]:
            best = a - b, (a + b) / 2.0
    above = [v for v in scores if v >= best[1]]
    below = [v for v in scores if v < best[1]]
    return best[1], (above[-1] if above else 0.0) - (below[0] if below else LOW)


def hump(scores):
    """(limit, how sure, how deep) for symbols of many sizes, whose scores leave no gap. The finds make a hump of their own above a
    dip, while the scores of a wrong template only grow in number towards the bottom. The limit lies in the dip."""
    at = [0.5 + k / 100.0 for k in range(51)]
    n = [sum(1 for v in scores if a - BAND <= v < a + BAND) for a in at]
    best = DIP[1], 0.0, 0.0
    for k, a in enumerate(at):
        if DIP[0] - 1e-9 <= a <= DIP[1] + 1e-9:
            top = max(n[k + 1 + int(round(100 * BAND)) - 1:])
            sure = (top - n[k]) / math.sqrt(top + n[k] + 1.0)
            if sure > best[1] + 1e-9:
                best = a, sure, 1 - n[k] / float(top)
    return best


def candidates(page, x, y, first=FIRST, sizes=ONE):
    """Every reading of the place, one for each first disc, sort of marks and way of looking: (template, [(score, x, y, size)] down
    to LOW, limit, width of the gap, did it settle, (radius, sort, share of marks))."""
    for r0 in first:
        both = [t for t in (disc(page, x, y, r0, k) for k in (INK, LIGHT)) if t]
        for t0 in sorted(both, key=lambda t: -t.many[0]):
            for hit in DISC_HIT:
                r, seen, last, same = r0, None, None, False
                found = page.search(t0, ALIKE, *hit)
                many = len(found)
                if sizes != ONE:
                    found = found[:TOP]
                at = 0, 0
                for _ in range(ROUNDS if many > 1 else 0):
                    t = learned(page, [p[1:3] for p in found[:MANY]], r, t0.sort, at)
                    got = page.search(t, LOW) if t else []
                    lim, width = limit([p[0] for p in got], min(THREE, len(found)))
                    found = [p for p in got if p[0] >= lim] if sizes == ONE else [p for p in got if p[0] >= ALIKE][:TOP]
                    me = min((found if sizes == ONE else got) or [(0, -999, -999, 0)], key=lambda p: math.hypot(p[1] - x, p[2] - y))
                    at = x - me[1], y - me[2]
                    if math.hypot(*at) > max(4, me[3] / 2.0):
                        break                       # it lost the place pointed at
                    same = bool(seen) and abs(seen[0] - t.size) <= 1 and seen[1] == len(found)
                    last = t, got, lim, width, same, (r0, t.sort, hit[0])
                    seen, r = (t.size, len(found)), max(4, int(t.size / 2.0))
                    if len(found) < 2 or same:
                        break
                if last and sizes != ONE:
                    t, _, _, _, same, how = last
                    got = page.search(t, LOW, sizes=sizes)
                    last = (t, got) + hump([p[0] for p in got])[:2] + (same, how)
                if last:
                    yield last
                if many >= THREE:
                    break


def alike(page, x, y, r=None, sizes=ONE):
    """Every place that looks like the one at x, y: ([(score, x, y, size)], the symbol learned from them)."""
    if not (0 <= x < page.w and 0 <= y < page.h):
        raise Missing("%d,%d lies outside the picture" % (x, y))
    best = None
    for t, got, lim, part, settled, _ in candidates(page, x, y, (r,) if r else FIRST, sizes):
        found = [p for p in got if p[0] >= lim]
        n = len(found)
        if sizes == ONE:
            good = n > 1 and part >= GAP_LEAST
            v = (n - 1.5) * max(0.0, page.worth(t, 2)) ** (1 / 3.0) * part * part
            enough = settled and any(part >= a and n >= b for a, b in CLEAR)
        else:
            deep = hump([p[0] for p in got])[2]
            good, v, enough = n >= FLOCK and part >= SURE and deep >= DEEP, part, part >= CLEARLY[0] and deep >= CLEARLY[1]
        if good and (best is None or v > best[0]):
            best = v, found, t
            if enough:
                break
    if best is None:
        raise Missing("nothing else on the picture looks like what stands at %d,%d" % (x, y))
    return best[1], best[2]


def _own(page, t, x, y):
    """The template with the greys of one place instead of those that all have in common."""
    w = page.w
    at = {(i, j): (y + j) * w + x + i for i, j in t.beside if 0 <= x + i < w and 0 <= y + j < page.h}
    beside = {p: (page.flat[q], page.sort[q] == t.sort) for p, q in at.items()}
    return Template({p: beside[p] for p in t.val if p in beside}, t.sort, t.size, w, beside)


def parted(page, examples, own):
    """The finds of several examples, each place given to the example it looks like most: a list of finds for each. examples:
    [(x, y)], own: what alike() found for each. Two symbols that differ a little, a ring and a ring with a dot, are at first taken
    for one and learned from the places of both. So shared places are first told apart by the pixels of the examples themselves,
    and then each symbol is learned again from its own."""
    symbols = [t for _, t in own]
    pool = []                                       # [x, y, {example: where it found the place}]
    for k, (found, t) in enumerate(own):
        for s, x, y, size in found:
            by = [p for p in pool if k not in p[2] and max(abs(x - p[0]), abs(y - p[1])) <= APART * max(size, symbols[min(p[2])].size)]
            if by:
                min(by, key=lambda p: math.hypot(x - p[0], y - p[1]))[2][k] = x, y
            else:
                pool.append([x, y, {k: (x, y)}])
    rival = [{j for p in pool if k in p[2] for j in p[2]} for k in range(len(own))]
    now, last = [], None
    for k, (x, y) in enumerate(examples):
        me = min(own[k][0], key=lambda p: math.hypot(p[1] - x, p[2] - y))
        now.append(_own(page, symbols[k], me[1], me[2]) if len(rival[k]) > 1 else symbols[k])
    fits = {}
    for turn in range(ROUNDS):
        side = []
        for i, (x, y, by) in enumerate(pool):
            fits[i] = {}
            for k in by if len(by) > 1 else ():
                a, b = by[k]
                fits[i][k] = max((page.score(now[k], a + p, b + q), a + p, b + q) for p, q in RING)
            side.append(max(fits[i], key=lambda k: (fits[i][k][0], -k)) if fits[i] else min(by))
        if side == last:
            break
        last = side
        for k in range(len(own)):
            mine = [pool[i][2][k] for i, v in enumerate(side) if v == k]
            if len(rival[k]) > 1 and mine:
                now[k] = learned(page, mine[:MANY], max(4, int(symbols[k].size / 2.0) + 1), symbols[k].sort) if len(mine) > 1 else now[k]
                now[k] = now[k] or symbols[k]
    out = [[] for _ in own]
    for i, k in enumerate(last):
        a, b = pool[i][2][k]
        out[k].append((next((s for s, x, y, _ in own[k][0] if (x, y) == (a, b)), 0.0), a, b, symbols[k].size))
    return out


def thinned(g, k):
    """Rows of grey at a k-th of the size, each pixel the mean of its block."""
    w, h, n = len(g[0]) // k, len(g) // k, k * k
    out = []
    for y in range(h):
        rows = g[y * k:y * k + k]
        out.append(bytes(sum(v) // n for v in zip(*[r[i:w * k:k] for r in rows for i in range(k)])))
    return out


def parse(text, kinds, usual=None):
    """X,Y[,R][=KIND] as (kind, x, y, r or None)."""
    at, _, kind = str(text).partition("=")
    kind = SAME_AS.get(kind.strip().lower(), kind.strip().lower()) or usual
    try:
        v = [float(p) for p in at.split(",")]
    except ValueError:
        v = []
    if len(v) not in (2, 3) or len(v) == 3 and not v[2] > 0 or not all(map(math.isfinite, v)):
        raise ValueError("--like wants X,Y=KIND or X,Y,R=KIND in pixels of the picture, not %r" % text)
    if kind not in kinds:
        raise ValueError("--like %s: the kind is one of %s" % (text, ", ".join(kinds)))
    return kind, v[0], v[1], v[2] if len(v) == 3 else None


class Search:
    """A picture and what examples on it have shown so far, so that one more example costs only its own search."""

    def __init__(self, img):
        self.w, self.h, self.g = img.w, img.h, grey(img)
        self.first = max(1, int(round(max(img.w, img.h) / float(LONGEST))))
        self.pages, self.known = {}, {}

    def reading(self, x, y, r, sizes):
        """(thinning, place on the thinned page, what alike() found there) of one example, or None."""
        key = x, y, r, sizes
        if key not in self.known:
            self.known[key] = None
            f = self.first                          # then half as fine, for a large symbol; then finer, for a small one
            for k in [max(f, int(math.ceil(r / float(FIRST[-1]))))] if r else [f, 2 * f] + ([f // 2] if f > 1 else []):
                if min(self.w, self.h) // k < 4 * FIRST[-1]:
                    continue
                if k not in self.pages:
                    self.pages[k] = Page(self.g if k == 1 else thinned(self.g, k))
                p = self.pages[k]
                at = min(p.w - 1, int(x) // k), min(p.h - 1, int(y) // k)
                try:
                    self.known[key] = k, at, alike(p, at[0], at[1], max(4, int(round(r / k))) if r else None, sizes)
                    break
                except Missing:
                    continue
        return self.known[key]

    def find(self, examples, skip=()):
        """Every place that looks like one of the examples, (kind, x, y, r or None) in pixels: ([(kind, x, y, size, number of the
        example)] from top to bottom, what became of each example). skip: boxes to leave out; an example may lie in one, such as
        the legend. Missing when no example has its like."""
        got, told, groups = [], [], {}
        for n, (kind, x, y, r) in enumerate(examples):
            if not (0 <= x < self.w and 0 <= y < self.h):
                raise ValueError("%g,%g lies outside the %d x %d picture" % (x, y, self.w, self.h))
            sizes = SIZES if kind in GROWN else ONE
            hit = self.reading(x, y, r, sizes)
            if hit:
                groups.setdefault((hit[0], sizes), []).append((n,) + hit[1:])
            told.append(dict(kind=kind, x=x, y=y, found=0))
            if not hit:
                told[-1]["problem"] = "nothing else looks like it"
        for (k, sizes), v in groups.items():
            found = [f for _, _, (f, _) in v]
            if sizes == ONE and len(v) > 1:
                found = parted(self.pages[k], [at for _, at, _ in v], [f for _, _, f in v])
            for (n, _, (_, t)), f in zip(v, found):
                told[n]["size_px"] = int(round(t.size * k))
                got += [(s, x * k + k // 2, y * k + k // 2, size * k, n) for s, x, y, size in f]
        if not got:
            raise Missing("%g,%g: %s; point at another one of its kind, or give the radius of the symbol too"
                          % (examples[0][1], examples[0][2], told[0].get("problem")))
        out = []
        for s, x, y, size, n in sorted(got, key=lambda p: (-p[0], p[2], p[1])):
            if any(a <= x <= c and b <= y <= d for a, b, c, d in skip):
                continue
            if all(max(abs(x - a), abs(y - b)) > APART * max(size, c) for _, a, b, c, _ in out):
                out.append((examples[n][0], x, y, size, n))
                told[n]["found"] += 1
        return sorted(out, key=lambda p: (p[2], p[1])), told


def find(img, examples, skip=()):
    """The same for one time: ([(kind, x, y, size)], what became of each example)."""
    found, told = Search(img).find(examples, skip)
    return [p[:4] for p in found], told
