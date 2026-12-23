"""Find every symbol on a map picture that looks like one somebody points at (`--like X,Y=KIND` of `read` and `import`).

A disc around the place is laid over every place of the picture at once. The dark places of the disc have to meet dark
places of the picture, one pixel off at most, and its bare places bare ones. Lines and names that run into a symbol cost a few
of them, so a part may miss. (A partial Hausdorff distance, Huttenlocher, Klanderman and Rucklidge 1993, both ways round.) The
picture is one long whole number with a bit for each pixel, so a step over all places is a shift and an addition. The places
left are judged by two shares: how many pixels have the grey they should have, and how well the slightly blurred greys go up
and down together (normalised cross-correlation, Lewis 1995). A name over a part of a symbol hurts the second more, a plain
spot of ground passes the first, so the product decides.

The symbol is what these places have in common: roads, names and coasts beside it differ from one place to the next. So its
outline need not be given, and the search is done again with the whole symbol, clean of what stood around the example. Discs
of several sizes are tried. The one kept says most about the picture for its length: the number of finds times what the symbol
tells beyond the place where it stands (the shortest description, Rissanen 1978).
"""
import itertools
import math
import operator

import mpw_read as R

FIRST = (5, 7, 10, 14, 19, 26)          # px, radii of the disc the search begins with
LEAST = 34              # grey levels between its ink and its ground, at least
SAME = 24               # grey levels by which one place may differ from the others
AGREE = 0.7             # share of the places that have to agree on a pixel of the symbol; more when there are few, by FEW over their number
FEW = 1.2
BRIDGE = 2              # px, half the width of a neck that holds nothing: a name that touches the symbol is cut off there
REACH = 46              # px, how far from the middle a symbol is looked for
MANY = 24               # places a symbol is learned from, at most
DARK_HIT, BARE_HIT = 0.8, 0.6     # share of the dark and of the bare places that have to agree
POINTS = (90, 60)       # dark and bare places tried, at most
ALIKE = 0.6             # least product of the two shares
DISC_HIT = 0.95, 0.85   # and of the disc, which need not find all of them
CROWD = 60000           # a disc that fits so many places tells nothing
GOES_ON, STOPS = 0.9, 0.5         # a piece of a line has ink beyond its ends nearly always, and beside them seldom
APIECE = 4.0            # neighbouring pixels say much the same: so many of them count as one


class Missing(ValueError):
    """No symbol stands at the place."""


def grey(img, channel=3):
    """One channel (0 red, 1 green, 2 blue, 3 brightness) as rows of bytes."""
    if channel < 3:
        return [bytes(r[channel::3]) for r in img.rows]
    return [bytes((a * 77 + b * 150 + c * 29) >> 8 for a, b, c in zip(r[::3], r[1::3], r[2::3])) for r in img.rows]


def ink(g, dark, r):
    """Rows of 0 and 1, 1 = darker by so much than the mean of the square around it."""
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
        out.append(bytes(1 if (v + dark) * k * n < run[b] - run[a] else 0 for v, a, b, k in zip(g[y], lo, hi, wide)))
    return out


def bits(rows, w, wide):
    """Rows of 0 and 1 as one whole number: the pixel x, y is the bit y * wide + x."""
    pad = b"\0" * (wide - w)
    return int((b"".join(bytes(r) + pad for r in rows)).translate(b"01" + bytes(254))[::-1], 2)


def _count(mask, at, wide):
    """How many of these places are set in the mask, for every place at once: the count as a list of bit planes."""
    planes = []
    for x, y in at:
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


def blurred(g):
    """The rows with each pixel mixed with its eight neighbours, so that half a pixel more or less does not matter."""
    a = [bytes((p + 2 * q + r + 2) >> 2 for p, q, r in zip(b[:1] + b[:-1], b, b[1:] + b[-1:])) for b in g]
    return [bytes((p + 2 * q + r + 2) >> 2 for p, q, r in zip(a[max(0, y - 1)], a[y], a[min(len(a) - 1, y + 1)])) for y in range(len(a))]


class Template:
    """A symbol as places relative to its middle. val: {(x, y): grey}, ink dark; round: the same with the pixels beside it."""

    def __init__(self, val, size, round_=None):
        self.size, self.off, all_ = size, sorted(val, key=lambda p: (p[1], p[0])), round_ or val
        v = sorted(val.values())
        deep, high = v[len(v) // 25], v[-1 - len(v) // 5]
        self.contrast = c = float(high - deep)
        dark = {p for p, q in val.items() if q <= high - 0.5 * c}
        bare = [p for p, q in val.items() if q > high - 0.25 * c and not any(
            (p[0] + a, p[1] + b) in dark for a in (-1, 0, 1) for b in (-1, 0, 1))]
        self.dark, self.bare, self.inked, self.plain = _thin(dark, POINTS[0]), _thin(bare, POINTS[1]), len(dark), len(val) - len(dark)
        soft, self.lo, self.hi = [], [], []
        for x, y in self.off:
            by = [(all_[q], (2 - abs(a)) * (2 - abs(b))) for a, b, q in ((a, b, (x + a, y + b)) for a in (-1, 0, 1) for b in (-1, 0, 1)) if q in all_]
            soft.append(sum(q * k for q, k in by) / float(sum(k for _, k in by)))
            self.lo.append(min(q for q, _ in by) - SAME)
            self.hi.append(max(q for q, _ in by) + SAME)
        m = sum(soft) / len(soft)
        n = math.sqrt(sum((q - m) ** 2 for q in soft)) or 1.0
        self.unit, xs = [(q - m) / n for q in soft], [p[0] for p in self.off]
        self.box = min(xs), max(xs), self.off[0][1], self.off[-1][1]


def _thin(points, most):
    """At most so many of the places, spread evenly over them."""
    points = sorted(points)
    return points if len(points) <= most else [points[i * len(points) // most] for i in range(most)]


class Page:
    """A picture made ready for the search: grey rows, and the dark places as one number."""

    def __init__(self, g, dark, r):
        self.g, self.w, self.h = g, len(g[0]), len(g)
        self.wide = self.w + 96
        full = bits([b"\1" * self.w] * self.h, self.w, self.wide)
        self.dark = bits(ink(g, dark, r), self.w, self.wide)
        d = self.dark | self.dark << 1 | self.dark >> 1
        self.near = (d | d << self.wide | d >> self.wide) & full
        self.bare = full & ~self.dark
        self.flat, self.soft = b"".join(g), b"".join(blurred(g))
        part = min(0.5, max(0.005, bin(self.dark).count("1") / float(self.w * self.h)))
        self.says = -math.log(part, 2) / APIECE, -math.log(1 - part, 2) / APIECE       # what a dark and a bare pixel tell, in bits

    def places(self, t, dark=DARK_HIT, bare=BARE_HIT):
        """Pixels where so much of the template meets its like."""
        v = _least(_count(self.near, t.dark, self.wide), int(math.ceil(dark * len(t.dark))))
        if v and t.bare:
            v &= _least(_count(self.bare, t.bare, self.wide), int(math.ceil(bare * len(t.bare))))
        if v <= 0:
            return
        s = bin(v & (1 << self.wide * self.h) - 1)[:1:-1]
        i = s.find("1")
        while i >= 0:
            y, x = divmod(i, self.wide)
            if x < self.w:
                yield x, y
            i = s.find("1", i + 1)

    def search(self, t, alike, dark=DARK_HIT, bare=BARE_HIT):
        """[(score, x, y)] of the places that look like the template, the best first, each half a symbol from a better one.
        None when the template fits everywhere."""
        w, h = self.w, self.h
        x0, x1, y0, y1 = t.box
        runs = []                                   # the template as stretches of the flat picture
        for i, j in t.off:
            q = j * w + i
            if runs and runs[-1][1] == q:
                runs[-1][1] = q + 1
            else:
                runs.append([q, q + 1])
        n, got = len(t.off), []
        for k, (x, y) in enumerate(self.places(t, dark, bare)):
            if k >= CROWD:
                return None
            if x + x0 < 0 or y + y0 < 0 or x + x1 >= w or y + y1 >= h:
                continue
            p = y * w + x
            v = b"".join([self.soft[p + a:p + b] for a, b in runs])
            m = sum(v) / float(n)
            like = sum(map(operator.mul, t.unit, v)) / math.sqrt(max(1e-9, sum(map(operator.mul, v, v)) - n * m * m))
            if like >= alike:
                v = b"".join([self.flat[p + a:p + b] for a, b in runs])
                like *= sum(map(operator.le, t.lo, v)) / float(n) + sum(map(operator.ge, t.hi, v)) / float(n) - 1
                if like >= alike:
                    got.append((like, x, y))
        out, near = [], 0.55 * t.size
        for s, x, y in sorted(got, key=lambda p: (-p[0], p[2], p[1])):
            if all(abs(x - a) > near or abs(y - b) > near for _, a, b in out):
                out.append((s, x, y))
        return out

    def worth(self, t, n):
        """What n finds of a template tell about the picture beyond their places, in bits. The example itself does not count."""
        return (n - 1) * (t.inked * self.says[0] + t.plain * self.says[1] - math.log(self.w * self.h, 2))


def disc(page, x, y, r):
    """The disc around the place, or None when there is no ink or no ground in it."""
    g, w, h = page.g, page.w, page.h
    wide = {(i, j): g[y + j][x + i] for j in range(-r - 1, r + 2) for i in range(-r - 1, r + 2) if 0 <= x + i < w and 0 <= y + j < h}
    t = Template({p: v for p, v in wide.items() if math.hypot(*p) <= r + 0.3}, 2 * r + 1, wide)
    return t if t.contrast >= LEAST and t.inked and t.bare else None


def common(page, places, reach):
    """What the places have in common, so many px round their middles: {(x, y): (median grey, share of places that agree)}."""
    g, w, h, mid, vals = page.g, page.w, page.h, {}, {}
    for j in range(-reach, reach + 1):
        for i in range(-reach, reach + 1):
            v = sorted(g[y + j][x + i] for x, y in places if 0 <= x + i < w and 0 <= y + j < h)
            if v and 2 * len(v) >= len(places):
                mid[i, j], vals[i, j] = v[len(v) // 2], v
    out = {}
    for (i, j), v in vals.items():                  # the places lie up to a pixel off each other, so an edge may shift by one
        by = [mid[q] for q in ((i + a, j + b) for a in (-1, 0, 1) for b in (-1, 0, 1)) if q in mid]
        lo, hi = min(by) - SAME, max(by) + SAME
        out[i, j] = mid[i, j], sum(1 for q in v if lo <= q <= hi) / float(len(v))
    return out


def _joined(todo, inside):
    """The places that hang together with these."""
    seen = set(todo)
    todo = list(seen)
    while todo:
        i, j = todo.pop()
        for q in ((i + a, j + b) for a in (-1, 0, 1) for b in (-1, 0, 1)):
            if q in inside and q not in seen:
                seen.add(q)
                todo.append(q)
    return seen


def _grown(points, d):
    ball = [(a, b) for a in range(-d, d + 1) for b in range(-d, d + 1) if math.hypot(a, b) <= d + 0.3]
    return {(i + a, j + b) for i, j in points for a, b in ball}


def _filled(own):
    """The places with all they shut in."""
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


def shape(both, reach, r, need):
    """The symbol in what its places have in common: what is no ground and hangs together with the middle, and all it shuts in."""
    rim = sorted(m for (i, j), (m, _) in both.items() if max(abs(i), abs(j)) == reach)
    ground = rim[len(rim) // 2]
    mark = {p for p, (m, a) in both.items() if a >= need and abs(m - ground) >= SAME}
    own = {p for p in mark if math.hypot(*p) <= r}
    if not own:
        return own
    own = _filled(_joined(own, mark))
    out = _grown(_grown(own, 1) - own, BRIDGE - 1)
    core = own - out                                # what lies deeper than the bridge is wide
    if len(core) < 6:
        return own                                  # a symbol of thin strokes
    near = min(core, key=lambda p: (p[0] ** 2 + p[1] ** 2, p))
    return _grown(_joined([near], core), BRIDGE + 1) & own


def learned(page, places, r):
    """(template of what these places have in common, how far its middle lies from theirs)."""
    reach = min(REACH, 3 * r + 4)
    both, need = common(page, places, reach), min(1.0, AGREE + FEW / len(places))
    own = shape(both, reach, r, need)
    if len(own) < 9:
        return None, (0, 0)
    xs, ys = [p[0] for p in own], [p[1] for p in own]
    mx, my = int(round((min(xs) + max(xs)) / 2.0)), int(round((min(ys) + max(ys)) / 2.0))
    wide = _grown(own, 1)
    val = {(i - mx, j - my): both[i, j][0] for i, j in wide if (i, j) in both and ((i, j) in own or both[i, j][1] >= need)}
    return Template(val, max(max(xs) - min(xs), max(ys) - min(ys)) + 1, {(i - mx, j - my): m for (i, j), (m, _) in both.items()}), (mx, my)


def goes_on(page, t, places):
    """Whether the ink goes on beyond the ends of the shape at nearly every place, as it does when it is a piece of a road."""
    own = set(t.off)
    rim = sorted(_grown(own, 2) - _grown(own, 1), key=lambda p: math.atan2(p[1], p[0]))
    if len(places) < 6 or len(rim) < 12:
        return False
    rows, w, h, n = [], page.wide, page.h, len(rim)
    for x, y in places:
        rows.append([0 <= x + i < page.w and 0 <= y + j < h and page.dark >> (y + j) * w + x + i & 1 for i, j in rim])
    k = max(3, min(7, n // 5))
    part = sorted(sum(1 for v in rows if any(v[(a + b) % n] for b in range(k))) / float(len(rows)) for a in range(n))
    return part[-1] >= GOES_ON and part[n // 2] <= STOPS


def alike(page, x, y, least=None, rounds=2):
    """Every place that looks like the one at x, y: ([(score, x, y)], the symbol learned from them)."""
    if not (0 <= x < page.w and 0 <= y < page.h):
        raise Missing("%d,%d lies outside the picture" % (x, y))
    best, least = None, least or ALIKE
    for r in FIRST:
        t = disc(page, x, y, r)
        found = t and page.search(t, least, *DISC_HIT)
        if not found or len(found) < 2:
            continue
        for _ in range(rounds):
            t2, (mx, my) = learned(page, [(a, b) for _, a, b in found[:MANY]], r)
            got = t2 and page.search(t2, least)
            if not got or not any(math.hypot(a - x, b - y) <= max(4, t2.size / 2.0) for _, a, b in got):
                break
            t, r, found = t2, max(4, int(t2.size / 2.0)), got
        else:
            v = page.worth(t, len(found))
            if (best is None or v > best[0]) and not goes_on(page, t, [(a, b) for _, a, b in found[:MANY]]):
                best = v, found, t
    if best is None:
        raise Missing("nothing else on the picture looks like what stands at %d,%d" % (x, y))
    return best[1], best[2]
