"""Find the dots of towns on a map picture, and write them down for somebody to name (`read PICTURE --towns FILE.csv`).

Towns drawn as rings, squares, houses or castles are found by an example of each kind (`--like X,Y=KIND`, mpw_like.py). Without
one, dots are looked for. A dot is a small round spot of the darkest ink with open ground around it. Roads may run into it: they are thinner than the
dot, while the stroke of a letter leaves at full width. The smallest dots look like bits of lettering, so they also need a
line of lettering beside them and may not belong to anything the size of a letter.
"""
import csv
import math
import os

import mpw_import as I
import mpw_read as R
import mpw_symbols as S

DARK, AROUND = 60, 16       # as in mpw_symbols: how much darker than the ground, and how far that is looked at
LEVEL = 25                  # and at most this much lighter than the darkest ink of the picture
RADII = [1.5 + 0.25 * i for i in range(26)]
SOLID = 0.97                # part of the disc that is ink
RING, ARC = 0.45, 5         # part of the ring around it that may be ink, and how many of its 24 places in a row
THINNER = 0.75              # and how wide a road that runs into the dot may be, against the dot: a corner of a thick line has arms as wide as itself
CLEAR = 0.3                 # part of the wider ring that may be ink
SMALL = 2.4                 # px, below this radius a dot must not be a piece of a letter
APART = 4                   # px between two dots, at least
LETTER = 25                 # px, the size of what a small dot may not belong to
KINDS = ((0.8, "city"), (0.6, "town"), (0.0, "village"))       # by radius, against the largest dot
TILE, ZOOM, COLUMNS, ROWS = (190, 44), 2, 4, 20                 # the sheet: px of the picture in a tile
SEEN = 1600                 # px, about the longer side of the picture that shows where the finds are
COLOURS = {"forest": (0, 140, 40), "hill": (150, 90, 0), "mountain": (110, 60, 160)}
GLYPHS = ["111101101101111", "010110010010111", "111001111100111", "111001111001111", "101101111001001",
          "111100111001111", "111100111101111", "111001001010010", "111101111101111", "111101111001111"]
_DISC = {r: [(i, j) for i in range(-9, 10) for j in range(-9, 10) if math.hypot(i, j) <= r - 0.5] for r in RADII}
_RING = {r: [(int(round((r + 1.6) * math.cos(t * math.pi / 12))), int(round((r + 1.6) * math.sin(t * math.pi / 12))))
             for t in range(24)] for r in RADII}
_WIDE = {r: [(i, j) for i in range(-14, 15) for j in range(-14, 15) if r + 1.0 < math.hypot(i, j) <= r + 4.5] for r in RADII}
EDGE = 14


def _named(ink, w, h, x, y, r):
    """Whether lettering stands left or right of the dot: ink that comes and goes, with bare ground above or below the line."""
    k = int(r + 2)
    for x0, x1 in ((x + k, x + k + 26), (x - k - 26, x - k)):
        if x0 < 1 or x1 > w - 1:
            continue
        for dy in (-3, 0, 3):
            y0, y1 = y + dy - 4, y + dy + 5
            if y0 < 6 or y1 > h - 6:
                continue
            cols = [sum(ink[j][i] for j in range(y0, y1)) for i in range(x0, x1)]
            turns = sum(1 for a, b in zip(cols, cols[1:]) if (a > 0) != (b > 0) or abs(a - b) >= 3)
            bare = min(sum(ink[y0 - 3][x0:x1]) + sum(ink[y0 - 4][x0:x1]), sum(ink[y1 + 2][x0:x1]) + sum(ink[y1 + 3][x0:x1]))
            if turns >= 8 and bare <= 6:
                return True
    return False


def find(img, skip=()):
    """The dots of a picture: [(x, y, radius)] from top to bottom. skip: pixel boxes to leave out."""
    w, h = img.w, img.h
    ink = S.ink_mask(img, DARK, AROUND)
    for x0, y0, x1, y1 in skip:
        a, b = max(0, int(x0)), min(w, int(math.ceil(x1)))
        for y in range(max(0, int(y0)), min(h, int(math.ceil(y1)))):
            ink[y][a:b] = bytes(max(0, b - a))
    lum = [[(3 * r[i] + 6 * r[i + 1] + r[i + 2]) // 10 for i in range(0, 3 * w, 3)] for r in img.rows]
    some = sorted(v for r in lum[::3] for v in r[::3])
    level, size = some[len(some) // 200] + LEVEL, [[0] * w for _ in range(h)]
    for c in I.blobs(ink, w, h):
        xs, ys = [p[0] for p in c], [p[1] for p in c]
        far = max(max(xs) - min(xs), max(ys) - min(ys)) + 1
        for x, y in c:
            size[y][x] = far
    got = []
    for y in range(EDGE, h - EDGE):
        row = ink[y]
        x = row.find(1, EDGE)
        while 0 <= x < w - EDGE:
            if lum[y][x] <= level and row[x - 1] and row[x + 1] and ink[y - 1][x] and ink[y + 1][x]:
                for r in RADII:
                    disc = _DISC[r]
                    if sum(ink[y + j][x + i] for i, j in disc) < SOLID * len(disc):
                        break
                    ring = [ink[y + j][x + i] for i, j in _RING[r]]
                    if sum(ring) > RING * 24:
                        continue
                    run = most = 0
                    for v in ring + ring:
                        run = run + 1 if v else 0
                        most = max(most, run)
                    if most > ARC or most * math.pi * (r + 1.6) / 12 > THINNER * 2 * r:
                        continue
                    r = next((q for q in reversed(RADII) if q > r and sum(ink[y + j][x + i] for i, j in _DISC[q]) >= SOLID * len(_DISC[q])), r)
                    wide = _WIDE[r]
                    if sum(ink[y + j][x + i] for i, j in wide) <= CLEAR * len(wide) and (
                            r >= SMALL or not 2 * r + 3 < size[y][x] < LETTER and _named(ink, w, h, x, y, r)):
                        got.append((r - 0.05 * sum(ring), x, y, r))
                    break
            x = row.find(1, x + 1)
    out = []
    for _, x, y, r in sorted(got, key=lambda p: (-p[0], p[2], p[1])):
        if all(math.hypot(x - a, y - b) > r + q + APART for a, b, q in out):
            out.append((x, y, r))
    return sorted(out, key=lambda p: (p[1], p[0]))


def towns(img, skip=()):
    """[(kind, x, y)] in pixels; the kind is a guess from the size of the dot."""
    k = max(1, int(math.ceil(max(img.w, img.h) / 2000.0)))
    if k > 1:                                       # a large scan is read at half or a third of its size
        import mpw_outline
        img, skip = mpw_outline.thinned(img, k), [[v / float(k) for v in b] for b in skip]
    dots = find(img, skip)
    top = sorted(r for _, _, r in dots)[-1 - len(dots) // 20] if dots else 1.0
    return [(next(n for v, n in KINDS if r >= v * top), x * k + k // 2, y * k + k // 2) for x, y, r in dots]


def _number(rows, n, x, y):
    """Print a number with its top left corner at (x, y), on white."""
    text = str(n)
    for j in range(-2, 12):
        rows[y + j][3 * (x - 2):3 * (x + 8 * len(text))] = b"\xff" * (3 * (8 * len(text) + 2))
    for d, ch in enumerate(text):
        for q, v in enumerate(GLYPHS[int(ch)]):
            if v == "1":
                for a in (0, 1):
                    p = 3 * (x + 8 * d + 2 * (q % 3))
                    rows[y + 2 * (q // 3) + a][p:p + 6] = b"\xb0\x10\x10" * 2


def sheets(img, found):
    """Pictures with a numbered close-up of each town, for reading its name: a list of (w, h, rows)."""
    k = max(1, int(round(max(img.w, img.h) / 1000.0)))              # a finer scan shows as much ground in a tile
    tw, th = TILE[0] * ZOOM, TILE[1] * ZOOM
    out = []
    for at in range(0, len(found), COLUMNS * ROWS):
        part = found[at:at + COLUMNS * ROWS]
        w, h = COLUMNS * (tw + 4), -(-len(part) // COLUMNS) * (th + 4)
        rows = [bytearray(b"\x50" * (3 * w)) for _ in range(h)]
        for i, (_, x, y) in enumerate(part):
            left, top = (i % COLUMNS) * (tw + 4) + 2, (i // COLUMNS) * (th + 4) + 2
            for j in range(th):
                sy = int(y + (j / float(ZOOM) - TILE[1] / 2.0) * k)
                if not 0 <= sy < img.h:
                    continue
                src, dst = img.rows[sy], rows[top + j]
                for q in range(tw):
                    sx = int(x + (q / float(ZOOM) - TILE[0] / 2.0) * k)
                    if 0 <= sx < img.w:
                        dst[3 * (left + q):3 * (left + q) + 3] = src[3 * sx:3 * sx + 3]
            for j in list(range(6)) + list(range(th - 6, th)):       # the town stands between these two marks
                p = 3 * (left + tw // 2)
                rows[top + j][p:p + 6] = b"\xb0\x10\x10" * 2
            _number(rows, at + i + 1, left + 3, top + 3)
        out.append((w, h, rows))
    return out


def overview(img, found, named):
    """The picture with a box around each find, and the number of each town: (w, h, rows)."""
    k = max(1, int(round(max(img.w, img.h) / float(SEEN))))
    w, h = img.w // k, img.h // k
    rows = [bytearray(b"".join(bytes(img.rows[y * k][3 * x * k:3 * x * k + 3]) for x in range(w))) if k > 1 else bytearray(img.rows[y])
            for y in range(h)]
    for n, (kind, x, y, size) in enumerate(found):
        r = max(5, int(size / 2.0 / k) + 3)
        for a, c in ((r + 1, (255, 255, 255)), (r, COLOURS.get(kind, (200, 16, 16))), (r - 1, COLOURS.get(kind, (200, 16, 16)))):
            for j in range(-a, a + 1):
                for i in (range(-a, a + 1) if abs(j) == a else (-a, a)):
                    u, v = x // k + i, y // k + j
                    if 0 <= u < w and 0 <= v < h:
                        rows[v][3 * u:3 * u + 3] = bytes(c)
        if n < named:
            _number(rows, n + 1, min(max(2, x // k + r + 5), w - 32), min(max(2, y // k - r - 8), h - 13))
    return w, h, rows


def write(picture, out, skip=(), like=()):
    """Write the list, its close-ups and the picture with the finds boxed: (what the list holds, close-ups, that picture, what
    became of the examples). like: examples of symbols (mpw_like); without them the dots are looked for."""
    img, told = R.load_image(picture), None
    if like:
        import mpw_like
        found, told = mpw_like.find(img, like, skip)
        found.sort(key=lambda p: p[0] in mpw_like.GROWN)            # what wants a name comes first
    else:
        found = [(kind, x, y, 0) for kind, x, y in towns(img, skip)]
    if not found:
        raise ValueError("%s: %s" % (os.path.basename(picture), "nothing like the examples outside the boxes" if like else
                                     "no dots of towns found; they must be round, dark and filled. Point at one town of each kind with --like X,Y=KIND"))
    named = sum(1 for p in found if p[0] not in COLOURS)
    with open(out, "w", encoding="utf-8", newline="") as f:
        csv.writer(f, lineterminator="\n").writerows([["kind", "x", "y", "name"]] + [[k, x, y, ""] for k, x, y, _ in found])
    files, base = [], os.path.splitext(out)[0]
    for i, (w, h, rows) in enumerate(sheets(img, [p[:3] for p in found[:named]])):
        files.append("%s%s.png" % (base, "-%d" % (i + 1) if i else ""))
        with open(files[-1], "wb") as f:
            f.write(R.png_rgb_bytes(w, h, rows))
    with open(base + "-finds.png", "wb") as f:
        f.write(R.png_rgb_bytes(*overview(img, found, named)))
    return found, files, base + "-finds.png", told
