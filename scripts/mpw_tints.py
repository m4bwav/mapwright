"""Heights or biomes read off a map that paints them: green lowland and brown upland, or whatever its legend says.

Each pixel is matched to the scale of colours, allowing for a hillshade that makes it lighter or darker. Pixels that
fit no colour of the scale (lettering, roads, rivers) take the heights around them.
"""
import math

SHADE = (0.6, 1.25)     # a hillshade multiplies a colour by this much at most
FAIR = 20.0             # what a pixel pays, in colour distance, for a shade of one half
STEPS = 96              # samples along the scale
BLOCK = 4               # pixels to a side of the squares the heights are read in
INK = 4.5               # pixels beside lettering and lines that are not read: letters often stand in a pale halo
SHORE = 4.0             # pixels beside water that are not read: a coast line and its glow look like high ground


def parse(text):
    """'#a7c78b=0,#d8c98f=800,#8a6a4a=3000' to [(0.0, (167, 199, 139)), ...], lowest first."""
    out = []
    for part in text.split(","):
        c, _, m = part.strip().partition("=")
        c = c.strip().lstrip("#")
        try:
            out.append((float(m), tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))))
        except ValueError:
            raise ValueError("--height-colours wants #rrggbb=metres,#rrggbb=metres,...; %r is not that" % part.strip())
        if len(c) != 6:
            raise ValueError("--height-colours: %r is not #rrggbb" % part.strip())
    out.sort()
    if len(out) < 2 or len({m for m, _ in out}) < len(out):
        raise ValueError("--height-colours wants two or more colours, each with a height of its own")
    return out


ALIAS = {"desert": "subtropical desert", "forest": "temperate seasonal forest", "woods": "temperate seasonal forest",
         "grassland": "temperate grassland", "grass": "temperate grassland", "steppe": "temperate grassland",
         "jungle": "tropical rainforest", "rainforest": "tropical rainforest", "taiga": "boreal forest",
         "pine forest": "boreal forest", "snow": "ice", "mountains": "alpine", "rock": "alpine"}


def parse_kinds(text, known):
    """'#e6d29a=desert,#5f7f5a=taiga' to [(biome, colour), ...]; two colours may name one biome."""
    out = []
    for part in text.split(","):
        c, _, name = part.strip().partition("=")
        c, name = c.strip().lstrip("#"), name.strip().lower()
        name = ALIAS.get(name, name)
        try:
            rgb = tuple(int(c[i:i + 2], 16) for i in (0, 2, 4)) if len(c) == 6 else None
        except ValueError:
            rgb = None
        if rgb is None or not name:
            raise ValueError("--biome-colours wants #rrggbb=biome,#rrggbb=biome,...; %r is not that" % part.strip())
        if name not in known:
            raise ValueError("--biome-colours: no biome %r; there are %s; also %s" % (
                name, ", ".join(known), ", ".join(sorted(ALIAS))))
        out.append((name, rgb))
    return out


def _scale(stops, bands):
    if bands:
        return [(float(i), c) for i, (_, c) in enumerate(stops)]
    out, lo, hi = [], stops[0][0], stops[-1][0]
    path = [0.0]                                # even steps in colour, so that no part of the scale is thin
    for (_, a), (_, b) in zip(stops, stops[1:]):
        path.append(path[-1] + math.dist(a, b))
    for k in range(STEPS):
        d = path[-1] * k / (STEPS - 1.0)
        i = next(i for i in range(len(stops) - 1) if d <= path[i + 1] or i == len(stops) - 2)
        t = (d - path[i]) / ((path[i + 1] - path[i]) or 1.0)
        (za, a), (zb, b) = stops[i], stops[i + 1]
        out.append((max(lo, min(hi, za + (zb - za) * t)), tuple(p + (q - p) * t for p, q in zip(a, b))))
    return out


def matcher(stops, tol, bands=False):
    """f(r, g, b) -> height (or number of the band), None when the colour is not on the scale."""
    scale = [(z, c, float(sum(v * v for v in c)) or 1.0) for z, c in _scale(stops, bands)]
    seen = {}

    def f(r, g, b):
        key = (r >> 2, g >> 2, b >> 2)
        if key in seen:
            return seen[key]
        best = None
        for z, (cr, cg, cb), cc in scale:
            s = max(SHADE[0], min(SHADE[1], (r * cr + g * cg + b * cb) / cc))
            d = math.sqrt((r - s * cr) ** 2 + (g - s * cg) ** 2 + (b - s * cb) ** 2)
            if d <= tol:
                d += abs(s - 1) * 2 * FAIR
                if best is None or d < best[0]:
                    best = (d, z)
        seen[key] = best and best[1]
        return seen[key]
    return f


def _fill(rows, W, H):
    """Empty squares take the mean of the filled ones beside them, from the edges inward."""
    todo = [(x, y) for y in range(H) for x in range(W) if rows[y][x] is None]
    if len(todo) == W * H:
        return False
    while todo:
        got, left = [], []
        for x, y in todo:
            near = [rows[b][a] for b in range(max(0, y - 1), min(H, y + 2)) for a in range(max(0, x - 1), min(W, x + 2))
                    if rows[b][a] is not None]
            if near:
                got.append((x, y, sum(near) / len(near)))
            else:
                left.append((x, y))
        for x, y, v in got:
            rows[y][x] = v
        todo = left
    return True


def _blocks(img, water, f, pick):
    """Squares of BLOCK pixels: pick(values) of the land pixels that match, None where too few do; and the share."""
    w, h = img.w, img.h
    W, H = (w + BLOCK - 1) // BLOCK, (h + BLOCK - 1) // BLOCK
    from mpw_import import chamfer
    from mpw_symbols import ink_mask
    off, pen = chamfer(water, w, h), chamfer(ink_mask(img), w, h)
    rows, land, hit = [], 0, 0
    for j in range(H):
        line = []
        for i in range(W):
            vals, n = [], 0
            for y in range(j * BLOCK, min(h, (j + 1) * BLOCK)):
                src, wet, far, ink = img.rows[y], water[y], off[y], pen[y]
                for x in range(i * BLOCK, min(w, (i + 1) * BLOCK)):
                    if not wet[x]:
                        n += 1
                        v = far[x] > SHORE and ink[x] > INK and f(src[3 * x], src[3 * x + 1], src[3 * x + 2])
                        if v is not None and v is not False:
                            vals.append(v)
            land, hit = land + n, hit + len(vals)
            line.append(pick(vals) if len(vals) * 3 >= max(1, n) and vals else None)
        rows.append(line)
    return rows, W, H, hit / float(land or 1)


def read_kinds(img, water, palette, tol):
    """(rows of 1 and up, a number in palette, and share of the land that matched). palette: [(name, colour), ...]."""
    f = matcher([(float(i), c) for i, (_, c) in enumerate(palette)], tol, True)
    rows, W, H, share = _blocks(img, water, f, lambda v: max(sorted(set(v)), key=v.count))
    todo = [(x, y) for y in range(H) for x in range(W) if rows[y][x] is not None]
    if not todo:
        return None, 0.0
    for x, y in todo:                           # empty squares take the kind of the nearest filled one
        for a, b in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if 0 <= a < W and 0 <= b < H and rows[b][a] is None:
                rows[b][a] = rows[y][x]
                todo.append((a, b))
    return [[int(rows[y // BLOCK][x // BLOCK]) + 1 for x in range(img.w)] for y in range(img.h)], share


def stretch(rows, W, H, w, h):
    """Values of the squares at every pixel, blended between the middles of the squares."""
    out = []
    for y in range(h):
        v = (y + 0.5) / BLOCK - 0.5
        a = max(0, min(H - 1, int(math.floor(v))))
        b, t = min(H - 1, a + 1), max(0.0, min(1.0, v - a))
        line = [p + (q - p) * t for p, q in zip(rows[a], rows[b])]
        row = []
        for x in range(w):
            u = (x + 0.5) / BLOCK - 0.5
            c = max(0, min(W - 1, int(math.floor(u))))
            d, s = min(W - 1, c + 1), max(0.0, min(1.0, u - c))
            row.append(line[c] + (line[d] - line[c]) * s)
        out.append(row)
    return out


def read(img, water, stops, tol, bands=False):
    """(rows of metres at full size, share of the land that matched). water: rows, 1 = water; its heights are filled in."""
    w, h = img.w, img.h
    rows, W, H, share = _blocks(img, water, matcher(stops, tol, bands), lambda v: sorted(v)[len(v) // 2])
    if not _fill(rows, W, H):
        return None, 0.0

    def smooth(rows):                           # the middle one of nine: a letter or a shaded slope stands alone
        out = []
        for y in range(H):
            line = []
            for x in range(W):
                v = sorted(rows[b][a] for b in range(max(0, y - 1), min(H, y + 2)) for a in range(max(0, x - 1), min(W, x + 2)))
                line.append(v[len(v) // 2])
            out.append(line)
        return out
    rows = smooth(smooth(rows))
    if bands:
        rows = _between(rows, W, H, [m for m, _ in stops])
    return stretch(rows, W, H, w, h), share


def _between(rows, W, H, marks):
    """A band runs from its own height to the next one. Inside it, height follows the way between its two edges."""
    from mpw_import import chamfer
    band = [[int(round(v)) for v in r] for r in rows]
    out = [[float(marks[b]) for b in r] for r in band]
    for k in sorted({b for r in band for b in r}):
        here = [(x, y) for y in range(H) for x in range(W) if band[y][x] == k]
        lo, hi = marks[k], marks[k + 1] if k + 1 < len(marks) else marks[k] + (marks[k] - marks[k - 1])
        low = chamfer([[1 if b < k else 0 for b in r] for r in band], W, H)
        up = chamfer([[1 if b > k else 0 for b in r] for r in band], W, H)
        deep = max([min(low[y][x], 1e6) for x, y in here if low[y][x] < 1e6] or [1.0])
        for x, y in here:
            a, b = low[y][x], up[y][x]
            if a > 1e6 and b > 1e6:
                t = 0.5
            elif b > 1e6:                       # the top of a hill: no higher band to climb to
                t = 0.5 * a / deep
            elif a > 1e6:
                t = max(0.0, 1.0 - b / 20.0)
            else:
                t = (a - 0.5) / (a + b - 1.0) if a + b > 1 else 0.5
            out[y][x] = lo + (hi - lo) * max(0.0, min(1.0, t))
    return out
