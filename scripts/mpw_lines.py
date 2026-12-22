"""Rivers and lake shores of a picture by the colour their lines are drawn in (`import --river-colour`)."""
import mpw_import as I
import mpw_read as R

BLOCK = 24          # side of the blocks the ground colour is taken from, in pixels of a picture 1000 wide
PART = 0.4          # a pixel holds at least this part of the line's colour; the rest is the ground beside it
FAINT = 0.2         # or this part, where it carries on a line
TOL = 25            # colours this far from the line's are still its own (--tol widens it)
JOIN = 2.5          # ends this close belong to one line, in the same pixels
SURE = 0.3          # a line has this part of sure pixels
FRINGE = 0.4        # more of it than this beside darker ink, and it is the coloured edge of a letter
SHORT = 14          # and lines shorter than this are no rivers
LAKE = 40           # square pixels inside a closed line that make a lake
SHORE = 1.5         # its shore is not a river: lines within this many of their own widths are dropped


def grounds(img, unit):
    """(block, rows of colours): the light, common colour of the ground in each block of the picture."""
    b = max(6, int(BLOCK * unit))
    out = []
    for y0 in range(0, img.h, b):
        row = []
        for x0 in range(0, img.w, b):
            v = sorted((3 * r[i] + 6 * r[i + 1] + r[i + 2], tuple(r[i:i + 3])) for r in img.rows[y0:y0 + b:2]
                       for i in range(3 * x0, 3 * min(img.w, x0 + b), 6))
            row.append(v[len(v) * 2 // 3][1])
        out.append(row)
    return b, out


def mask(img, colour, tol, unit):
    """Pixels that are the colour, or a mix of it and the ground: a thin line has hardly a pixel of its own colour. 2 is a
    sure pixel, 1 a faint one."""
    b, ground = grounds(img, unit)
    out = []
    for y in range(img.h):
        r, g, row = img.rows[y], ground[y // b], bytearray(img.w)
        for x in range(img.w):
            c = g[x // b]
            d = [colour[i] - c[i] for i in range(3)]
            e = [r[3 * x + i] - c[i] for i in range(3)]
            n = float(sum(v * v for v in d)) or 1.0
            t = sum(p * q for p, q in zip(d, e)) / n
            if t >= FAINT:
                t = min(t, 1.0)
                if sum((p - t * q) ** 2 for p, q in zip(e, d)) <= (tol * (0.35 + 0.65 * t)) ** 2:
                    row[x] = 2 if t >= PART else 1
        out.append(row)
    return out


def rivers(img, colour, tol, skip, water):
    """(lines, lakes): lines of that colour on the land in pixels, and rows of the ground that such a line closes in."""
    w, h = img.w, img.h
    unit = max(w, h) / 1000.0
    m = mask(img, colour, tol, unit)
    for y in range(h):
        for x in range(w):
            if m[y][x] and skip[y][x]:
                m[y][x] = 0
    lakes = [bytearray(w) for _ in range(h)]
    if not any(map(any, m)):
        return [], lakes
    sure = [bytearray(v == 2 for v in r) for r in m]
    m = [bytearray(1 if v else 0 for v in r) for r in m]
    dark = (3 * colour[0] + 6 * colour[1] + colour[2]) / 10.0

    def by_ink(x, y):
        return any((3 * r[i] + 6 * r[i + 1] + r[i + 2]) / 10.0 < dark for r in img.rows[max(0, y - 1):y + 2]
                   for i in range(max(0, 3 * x - 3), min(3 * w, 3 * x + 6), 3))
    for c in I.blobs(m, w, h):
        if sum(sure[y][x] for x, y in c) < SURE * len(c) or sum(by_ink(x, y) for x, y in c) > FRINGE * len(c):
            for x, y in c:
                m[y][x] = 0
    if not any(map(any, m)):
        return [], lakes
    wide = I.spread(m, w, h, JOIN * unit / 2)
    keep = [bytearray(w) for _ in range(h)]
    for c in I.blobs(wide, w, h):
        xs, ys = [p[0] for p in c], [p[1] for p in c]
        if max(max(xs) - min(xs), max(ys) - min(ys)) >= SHORT * unit and sum(1 for x, y in c if water[y][x]) < 0.5 * len(c):
            for x, y in c:
                keep[y][x] = 1
    ring = [bytearray(1 - v for v in r) for r in keep]
    for c in I.blobs(ring, w, h, diagonal=False):
        if len(c) >= LAKE * unit * unit and not any(x in (0, w - 1) or y in (0, h - 1) for x, y in c):
            for x, y in c:
                lakes[y][x] = 1
    if any(map(any, lakes)):
        half = sorted(v for q, a in zip(I.chamfer(ring, w, h), keep) for v, b in zip(q, a) if b)
        near = I.spread(lakes, w, h, 2 * SHORE * half[len(half) * 9 // 10])
        keep = [bytearray(a & (1 - b) for a, b in zip(r, q)) for r, q in zip(keep, near)]
        lakes = I.spread(lakes, w, h, JOIN * unit / 2)
    return R.skeleton_lines(R.thin(keep), 1.0, 4 * unit), lakes
