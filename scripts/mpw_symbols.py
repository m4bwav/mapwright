"""Find drawn mountain symbols on a map picture by their shape: a point with a stroke down each side.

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
LEAN = 2.6              # one side at most this many times as wide as the other
GROUP = 4               # points in one group, at least
BESIDE, BARE = 0.12, 0.25  # share of ink beside a letter, and how much less there is above and below its line
ALIKE = 3.0             # two points of one group differ at most this much in height
REACH = 4.5             # two points belong together within this many of their heights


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


def find(img, skip=()):
    """Mountain symbols of a picture, as points() gives them. skip: pixel boxes to leave out."""
    ink = ink_mask(img)
    for x0, y0, x1, y1 in skip:
        for y in range(max(0, int(y0)), min(img.h, int(math.ceil(y1)))):
            for x in range(max(0, int(x0)), min(img.w, int(math.ceil(x1)))):
                ink[y][x] = 0
    return grouped([p for p in points(ink, img.w, img.h) if not lettered(ink, img.w, img.h, p)])
