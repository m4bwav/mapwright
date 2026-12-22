"""Find drawn mountain symbols on a map picture by their shape: a point with a stroke down each side, or a round hump.
hills() finds hill arcs: a single shallow curve, open below.

Rule based, standard library only. A stroke is a pixel darker than the paper around it. From each point
the outer edge of the ink is followed down to the left and to the right; the two sides have to be long,
steep and about as wide as they are high, which leaves out hill arcs, small trees and narrow letters.
Ranges come in groups, so a point with no other near it is dropped.
"""
import math

DARK = 38               # a stroke is this much darker than the mean of the paper around it, 0 to 255
AROUND = 12             # half width of that surrounding, px
LEAST = 6               # least height of a side, px
WIDE = (0.55, 1.9)      # half width over height of a mountain
FREE = (0.5, 2.4)       # half width over height of a hump that stands free
BROAD = 2.4             # width over height from which an arch is no letter
ARCH = 0.7              # how wide it is halfway up, against its foot
ROUND = (0.6, 0.75, 0.9, 1.1, 1.35)     # half width over height of a round hump, tried on each side by itself
ARC = [(math.sin(math.radians(a)), math.cos(math.radians(a))) for a in (20, 32, 44, 56, 66, 76, 84)]
OPEN = 0.5              # share of the arch with bare paper outside it, at least: the hump behind may touch it
CURL = 0.35             # share of its half width by which the ink below both feet turns inward
TALLEST = 40            # px, the highest hump looked for
LEAN = 2.6              # one side at most this many times as wide as the other
MOSTLY = 0.7            # round humps for each point, before the humps are the mountains
SPREAD = 1              # times the search goes on from the humps it has just added
GROUP = 4               # points in one group, at least
BESIDE, BARE = 0.12, 0.25  # share of ink beside a letter, and how much less there is above and below its line
ALIKE = 3.0             # two points of one group differ at most this much in height
REACH = 4.5             # two points belong together within this many of their heights

THIN = 26               # a hill arc is a fine stroke, so it may be paler than DARK
ARC_WIDE = (8, 60)      # px, foot to foot
ARC_FLAT = (0.17, 0.45)  # height over width
OFF = (0.75, 2.2)       # px, how far its upper edge strays from a parabola: on average, at most
STROKE = 2.6            # px of ink under each px of its left part; the right one may carry a shadow line
NEAR = 6                # hills of one group lie within this many of their widths


def ink_mask(img, dark=DARK, r=AROUND):
    """Rows of 0 and 1, 1 = clearly darker than its surroundings."""
    w, h = img.w, img.h
    lum = []
    for row in img.rows:
        lum.append([(row[i] * 77 + row[i + 1] * 150 + row[i + 2] * 29) >> 8 for i in range(0, 3 * w, 3)])
    # box mean from running sums: columns first, then along the row
    col = [0] * w
    for y in range(min(r, h)):
        for x, v in enumerate(lum[y]):
            col[x] += v
    out, top, low = [], 0, min(r, h)
    for y in range(h):
        if y + r < h:
            col = [a + b for a, b in zip(col, lum[y + r])]
            low = y + r + 1
        if y - r - 1 >= 0:
            col = [a - b for a, b in zip(col, lum[y - r - 1])]
            top = y - r
        run, acc = [0], 0
        for v in col:
            acc += v
            run.append(acc)
        rows, line, src = low - top, bytearray(w), lum[y]
        for x in range(w):
            a, b = max(0, x - r), min(w, x + r + 1)
            if src[x] + dark < (run[b] - run[a]) / float((b - a) * rows):
                line[x] = 1
        out.append(line)
    return out


def _side(ink, w, h, x, y, way):
    """Follow the outer edge of the ink downward from (x, y); (rows gone down, whether it turned upright, places passed)."""
    path, cx, cy, flat, upright = [x], x, y, 0, False
    while cy + 1 < h:
        row, found = ink[cy + 1], None
        for step in (4, 3, 2, 1, 0, -1):        # outermost first
            q = cx + way * step
            if 0 <= q < w and row[q]:
                between = ink[cy]
                if step < 2 or all(between[cx + way * t] or row[cx + way * t] for t in range(1, step)):
                    found = q
                    break
        if found is None:
            break
        flat = flat + 1 if (found - cx) * way <= 0 else 0
        cx, cy = found, cy + 1
        path.append(cx)
        if flat > 3:                            # the side has turned upright: a trunk, a letter, a coast
            path, upright = path[:-flat], True
            break
    return len(path) - 1, upright, path


def points(ink, w, h, least=LEAST):
    """Every point with two mountain sides: (x, y, left foot x, right foot x, height)."""
    out = []
    for y in range(2, h - least):
        row, up, up2 = ink[y], ink[y - 1], ink[y - 2]
        x = 1
        while x < w - 1:
            if not row[x]:
                x += 1
                continue
            a = x
            while x < w and row[x]:
                x += 1
            b = x - 1                           # a run of ink a..b with nothing above it is a point
            if b - a > 4 or any(up[max(0, a - 1):b + 2]) or any(up2[max(0, a - 1):b + 2]):
                continue
            lh, lu, lp = _side(ink, w, h, a, y, -1)
            rh, ru, rp = _side(ink, w, h, b, y, 1)
            ht = min(lh, rh)
            if ht < least or (lu and ru):        # both sides turn upright: the top of a letter
                continue
            lw, rw = (a - lp[ht]), (rp[ht] - b)  # both sides at the same height
            half = (lw + rw + (b - a)) / 2.0
            if not WIDE[0] <= half / ht <= WIDE[1] or max(lw, rw) > LEAN * max(1, min(lw, rw)):
                continue
            m = ht // 2                          # an arc is wide at the top, a point is not
            if (a - lp[m]) + (rp[m] - b) > 0.72 * (lw + rw):
                continue
            p = (x - 1 - (b - a) / 2.0, y, a - lw, b + rw, ht)
            if not any(abs(p[0] - q[0]) + abs(y - q[1]) < 0.7 * ht for q in out[-12:]):    # one point, found twice
                out.append(p)
    return out


def _closes(ink, w, h, x, y, way, ht):
    """Whether the edge that came down to (x, y) turns back inward below: a tree crown or a letter o, not a hump."""
    cx, gone = x, 0
    for j in range(y + 1, min(h, y + 2 + ht)):
        q = next((cx - way * t for t in (-1, 0, 1, 2) if 0 <= cx - way * t < w and ink[j][cx - way * t]), None)
        if q is None:
            break
        cx, gone = q, gone + 1
    return gone >= 2 and (x - cx) * way >= max(2, 0.3 * ht)


def domes(ink, w, h, least=LEAST):
    """Round humps that stand free at the top, as points() gives them: an arch, wide halfway up, that does not close below."""
    out = []
    for y in range(2, h - least):
        row, up = ink[y], ink[y - 1]
        x = 1
        while x < w - 1:
            if not row[x]:
                x += 1
                continue
            a = x
            while x < w and row[x]:
                x += 1
            b = x - 1
            if any(up[max(0, a - 1):b + 2]):
                continue
            lp, rp = _side(ink, w, h, a, y, -1)[2], _side(ink, w, h, b, y, 1)[2]
            ht = min(len(lp), len(rp)) - 1
            if ht < least or max(len(lp), len(rp)) - 1 > 2.5 * ht:
                continue
            full, mid = rp[ht] - lp[ht], (a + b) / 2.0
            if not FREE[0] <= full / 2.0 / ht <= FREE[1] or b - a > 0.6 * full:
                continue
            if max(mid - lp[ht], rp[ht] - mid) > LEAN * max(1.0, min(mid - lp[ht], rp[ht] - mid)):
                continue
            if rp[ht // 2] - lp[ht // 2] < ARCH * full:             # straight sides: a point, or a bend in a road
                continue
            if _closes(ink, w, h, lp[ht], y + ht, -1, ht) and _closes(ink, w, h, rp[ht], y + ht, 1, ht):
                continue
            if not any(abs(mid - q[0]) + abs(y - q[1]) < 0.7 * ht for q in out[-12:]):
                out.append((mid, y, lp[ht], rp[ht], ht))
    return out


def _quarter(ink, w, h, x, y, half, ht, way, miss=1):
    """How well a quarter of an arch, from its top (x, y) out to its foot, lies on ink with paper outside: 0 to 1, 0 when not."""
    lost = bare = 0
    for sn, cs in ARC:
        px, py = x + way * half * sn, y + ht * (1.0 - cs)
        i, j = int(px + 0.5), int(py + 0.5)
        if not (1 <= i < w - 1 and 1 <= j < h - 1):
            return 0.0
        if not (ink[j][i] or ink[j][i - way] or ink[j][i + way] or ink[j - 1][i] or ink[j + 1][i]):
            lost += 1
            if lost > miss:
                return 0.0
        i, j = int(px + way * 3.0 * sn + 0.5), int(py - 3.0 * cs + 0.5)
        bare += 0 <= i < w and 0 <= j < h and not ink[j][i]
    share = bare / float(len(ARC))
    return share * (1.0 - 0.5 * lost / len(ARC)) if share >= OPEN else 0.0


def _curls(ink, w, h, x, y, half, way):
    """Whether the ink goes on below the foot (x, y) of an arch and turns inward: a tree crown or a letter, not a hump."""
    cx, y, gone = int(x + 0.5), int(y + 0.5), 0
    for j in range(max(1, y - 2), min(h, y + int(2 * half) + 2)):
        q = next((cx - way * t for t in (-1, 0, 1, 2, 3, 4) if 0 <= cx - way * t < w and ink[j][cx - way * t]), None)
        if q is None:
            if j < y:
                continue
            break
        cx, gone = q, gone + 1
    return gone > 2 and (x - cx) * way >= CURL * half


def arches(ink, w, h, least=LEAST):
    """Everything that fits an arch of ink, open below, also where humps overlap. Many letters fit too: see find()."""
    got = []
    sizes = [v for v in range(least + 1, 13)] + list(range(14, TALLEST + 1, 2))
    for y in range(3, h - least):
        row, up = ink[y], ink[y - 1]
        x = 1
        while x < w - 1:
            if not row[x] or up[x]:
                x += 1
                continue
            a = x
            while x < w and row[x] and not up[x]:
                x += 1
            if x - a < 3:                       # a round top lies flat for a few pixels
                continue
            mid, best = (a + x - 1) / 2.0, None
            for ht in sizes:
                if y + ht >= h:
                    break
                sides = []
                for way in (-1, 1):
                    fit = max((_quarter(ink, w, h, mid, y, ht * r, ht, way), r) for r in ROUND)
                    if not fit[0]:
                        break
                    sides.append(fit)
                if len(sides) < 2:
                    continue
                score = min(sides)[0] + 0.02 * ht
                if best is None or score >= best[0]:
                    best = (score, ht, sides[0][1] * ht, sides[1][1] * ht)
            if not best:
                continue
            score, ht, lw, rw = best
            below = [(way * r * sn, ht * (1.0 + cs)) for way, r in ((-1, lw), (1, rw)) for sn, cs in ARC[1:-1]]
            shut = sum(any(0 <= int(mid + dx + 0.5) + k < w and y + dy < h - 1 and ink[int(y + dy + 0.5)][int(mid + dx + 0.5) + k]
                           for k in (-1, 0, 1)) for dx, dy in below)
            if shut >= 0.8 * len(below) or all(_curls(ink, w, h, mid + way * r, y + ht, r, way) for way, r in ((-1, lw), (1, rw))):        # a ring: a tree crown or a letter o
                continue
            got.append((score, (mid, y, mid - lw, mid + rw, ht)))
    out = []
    for _, p in sorted(got, key=lambda q: (-q[0], q[1])):
        if all(abs(p[0] - q[0]) + abs(p[1] - q[1]) > 0.6 * max(p[4], q[4]) for q in out):
            out.append(p)
    return sorted(out, key=lambda p: (p[1], p[0]))


def lettered(ink, w, h, p):
    """Whether the point stands in a line of lettering: ink beside it, bare paper above and below the line."""
    x, y, lf, rt, ht = p
    lf, rt, far = int(lf), int(rt), 3 * ht

    def share(x0, x1, y0, y1):
        x0, x1, y0, y1 = max(0, x0), min(w, x1), max(0, y0), min(h, y1)
        n = (x1 - x0) * (y1 - y0)
        return sum(sum(ink[j][x0:x1]) for j in range(y0, y1)) / float(n) if x1 > x0 and y1 > y0 else 0.0
    beside = max(share(lf - far, lf, y, y + ht), share(rt + 1, rt + 1 + far, y, y + ht))
    if beside < BESIDE:
        return False
    rim = max(2, ht // 3)
    clear = min(share(lf - far, rt + far, y - 1 - rim, y - 1),
                min(share(lf - far, rt + far, y + k, y + k + rim) for k in range(ht, 2 * ht + 1, max(1, rim // 2))))
    above = share(lf - far, rt + far, y - 1 - rim, y - 1)
    return max(clear, above) < BARE * beside


def grouped(pts, least=GROUP, reach=REACH):
    """The points that stand in a group of at least `least`."""
    n, seen, keep = len(pts), set(), []
    for i in range(n):
        if i in seen:
            continue
        todo, seen_here = [i], {i}
        for a in todo:
            for b in range(n):
                if b not in seen_here and max(pts[a][4], pts[b][4]) <= ALIKE * min(pts[a][4], pts[b][4]) and math.hypot(pts[a][0] - pts[b][0], pts[a][1] - pts[b][1]) <= reach * max(
                        pts[a][4], pts[b][4]):
                    seen_here.add(b)
                    todo.append(b)
        seen |= seen_here
        if len(todo) >= least:
            keep += todo
    return [pts[i] for i in sorted(keep)]


def hills(img, skip=()):
    """Hill arcs, as points() gives them: a separate stroke that rises and falls evenly like a parabola, wider than high."""
    from mpw_import import blobs
    ink, w, h = ink_mask(img, THIN), img.w, img.h
    for x0, y0, x1, y1 in skip:
        a, b = max(0, int(x0)), min(w, int(math.ceil(x1)))
        for y in range(max(0, int(y0)), min(h, int(math.ceil(y1)))):
            ink[y][a:b] = bytes(max(0, b - a))
    out = []
    for c in blobs(ink, w, h):
        if not ARC_WIDE[0] <= len(c) <= 5 * ARC_WIDE[1]:
            continue
        a, b = min(p[0] for p in c), max(p[0] for p in c)
        t, ht, full = min(p[1] for p in c), max(p[1] for p in c) - min(p[1] for p in c), b - a + 1
        if not ARC_WIDE[0] <= full <= ARC_WIDE[1] or len(c) > (STROKE + 0.8) * full:
            continue
        if not ARC_FLAT[0] * full <= ht + 1 <= ARC_FLAT[1] * full + 1.5:
            continue
        top = {}
        for x, y in c:
            top[x] = min(y, top.get(x, h))
        if len(top) < full or min(top[a], top[b]) - t < 0.6 * ht:
            continue
        off = [abs(top[x] - t - ht * ((2 * x - a - b) / float(full)) ** 2) for x in range(a, b + 1)]
        if sum(off) > OFF[0] * full or max(off) > OFF[1]:
            continue
        if sum(1 for x, y in c if x < a + 0.4 * full) > STROKE * 0.4 * full:
            continue
        out.append(((a + b) / 2.0, t, a, b, ht))
    wide = lambda p: p[3] - p[2]        # noqa: E731
    return [p for p in out if sum(math.hypot(p[0] - q[0], p[1] - q[1]) <= NEAR * max(wide(p), wide(q)) and max(wide(p), wide(q)) <= 2 * min(wide(p), wide(q))
                                  for q in out) >= GROUP]


def find(img, skip=(), humps=True):
    """Mountain symbols of a picture, as points() gives them. skip: pixel boxes to leave out.

    humps: also round ones, when they are the mountains of this map: there are MOSTLY or more of them for each point.
    Beside pointed mountains an arch is a hill."""
    ink = ink_mask(img)
    for x0, y0, x1, y1 in skip:
        for y in range(max(0, int(y0)), min(img.h, int(math.ceil(y1)))):
            for x in range(max(0, int(x0)), min(img.w, int(math.ceil(x1)))):
                ink[y][x] = 0
    free = lambda some: [p for p in some if not lettered(ink, img.w, img.h, p)]         # noqa: E731
    pts = grouped(free(points(ink, img.w, img.h)))
    if not humps:
        return pts
    # a neat row of humps looks like a word, but no letter is so wide for its height
    sure = grouped([p for p in domes(ink, img.w, img.h) if p[3] - p[2] >= BROAD * p[4] or not lettered(ink, img.w, img.h, p)])
    if len(sure) <= MOSTLY * len(pts):
        return pts
    out, last = sure + [p for p in pts if all(abs(p[0] - q[0]) + abs(p[1] - q[1]) > 0.6 * max(p[4], q[4]) for q in sure)], sure
    more = free(arches(ink, img.w, img.h))
    for _ in range(SPREAD):                     # then those that overlap, beside a known one and about as large
        new = []
        for p in more:
            if any(math.hypot(p[0] - q[0], p[1] - q[1]) <= REACH * q[4] and max(p[4], q[4]) <= 2 * min(p[4], q[4]) for q in last) and all(
                    abs(p[0] - q[0]) + abs(p[1] - q[1]) > 0.6 * max(p[4], q[4]) for q in out):
                out.append(p)
                new.append(p)
        last = new
    return out
