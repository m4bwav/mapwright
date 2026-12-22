"""Heights from the light and shadow of a shaded map.

A hillshade makes a colour lighter on slopes that face the light and darker on the others, and keeps its tint. So each
pixel is divided by the usual lightness of its own tint, and what is left is the shading. Three readings make the
estimate: the shading added up along the light from the coast inland, the strength of light and dark around a place, and
the distance to the coast. The order of the land from low to high comes from the picture; the metres are a scale put on it.
"""
import math

import mpw_tints as T
from mpw_import import chamfer

HIGH = 3000.0          # metres of the highest ground, unless given
SQUARE = 5             # pixels to a square of the working grid, for a picture 1000 pixels long
FINE = 128             # steps of a tint in red and in green
COMMON = 0.004         # share of the land a tint needs before its lightness is trusted
WIDE = 25              # squares around a place whose mean shading counts as flat ground
SIDE = 0.3             # pull of the neighbours across the light, against those along it
LOW = 0.005            # pull of every place back to the sea
AROUND, OVER = 8, 6    # squares around a place for the strength of the shading, and to smooth it
INLAND = 215.0         # map units from the coast at which the rise with distance levels off
WEIGH = (1.0, 1.5, 0.5)        # along the light, strength, distance to the coast
CURVE = 3.0            # share of the land that lies lower, to this power, times the highest ground
DARK = -1.1            # log lightness under which a pixel is ink and not a shadow
FAINT = 0.02           # spread of the shading below which a picture counts as flat


def _box(rows, r):
    out = []
    for row in rows:
        c = [0.0]
        for v in row:
            c.append(c[-1] + v)
        n = len(row)
        out.append([c[min(n, i + r + 1)] - c[max(0, i - r)] for i in range(n)])
    return out


def blur(rows, ok, r):
    """The mean over the good squares within r, taken twice so that it has no corners."""
    a = [[v if o else 0.0 for v, o in zip(p, q)] for p, q in zip(rows, ok)]
    n = [[1.0 if o else 0.0 for o in q] for q in ok]
    for _ in range(4):
        a, n = ([list(c) for c in zip(*_box(g, r))] for g in (a, n))
    return [[u / v if v > 1e-9 else 0.0 for u, v in zip(p, q)] for p, q in zip(a, n)]


def _light(r, g, b):
    return math.log(max(8.0, 0.3 * r + 0.59 * g + 0.11 * b))


def _tint(r, g, b):
    s = float(r + g + b + 1)
    return int(FINE * r / s + 0.5), int(FINE * g / s + 0.5)


def shading(img, water):
    """Squares of log lightness against the usual lightness of the same tint; None where the picture does not say."""
    bag, n = {}, 0
    for y in range(0, img.h, 2):
        row, wet = img.rows[y], water[y]
        for x in range(0, img.w, 2):
            if not wet[x]:
                c = row[3 * x:3 * x + 3]
                bag.setdefault(_tint(*c), []).append(_light(*c))
                n += 1
    usual = {}
    for a, b in bag:
        near = sorted(v for i in (-1, 0, 1) for j in (-1, 0, 1) for v in bag.get((a + i, b + j), ()))
        if len(near) > COMMON * n:
            usual[a, b] = near[len(near) // 2]

    def f(r, g, b):
        m = usual.get(_tint(r, g, b))
        return None if m is None else _light(r, g, b) - m
    B, w, h = T.BLOCK, img.w, img.h
    W, H = (w + B - 1) // B, (h + B - 1) // B
    off, rows, land, hit = chamfer(water, w, h), [], 0, 0
    for j in range(H):
        line = []
        for i in range(W):
            vals, n = [], 0
            for y in range(j * B, min(h, (j + 1) * B)):
                src, far = img.rows[y], off[y]
                for x in range(i * B, min(w, (i + 1) * B)):
                    if far[x] > 0:
                        n += 1
                        v = f(src[3 * x], src[3 * x + 1], src[3 * x + 2]) if far[x] > T.SHORE else None
                        if v is not None and v > DARK:
                            vals.append(v)
            land, hit = land + n, hit + len(vals)
            vals.sort()
            line.append(vals[len(vals) // 2] if len(vals) * 3 >= max(1, n) and vals else None)
        rows.append(line)
    return rows, W, H, hit / float(land or 1)


def climb(g, wet, steps, h=None):
    """Heights whose rise towards the light is g, held at 0 on the water. The light comes from the upper left."""
    H, W = len(g), len(g[0])
    if h is None:
        if min(H, W) >= 24:                    # a coarse answer first, or the middle of a wide land never rises
            half = lambda rows, f: [[f([rows[j][i] for j in range(y, min(H, y + 2)) for i in range(x, min(W, x + 2))])    # noqa: E731
                                     for x in range(0, W, 2)] for y in range(0, H, 2)]
            c = climb(half(g, lambda v: 2.0 * sum(v) / len(v)), half(wet, min), steps)
            h = [[c[y // 2][x // 2] for x in range(W)] for y in range(H)]
        else:
            h = [[0.0] * W for _ in range(H)]
    land = [(x, y) for y in range(H) for x in range(W) if not wet[y][x]]
    for _ in range(steps):
        for x, y in land:
            num, den = 0.0, LOW
            if x and y:
                num += (0.0 if wet[y - 1][x - 1] else h[y - 1][x - 1]) + g[y][x]
                den += 1.0
            if x < W - 1 and y < H - 1:
                num += (0.0 if wet[y + 1][x + 1] else h[y + 1][x + 1]) - g[y + 1][x + 1]
                den += 1.0
            if x < W - 1 and y:
                num += SIDE * (0.0 if wet[y - 1][x + 1] else h[y - 1][x + 1])
                den += SIDE
            if x and y < H - 1:
                num += SIDE * (0.0 if wet[y + 1][x - 1] else h[y + 1][x - 1])
                den += SIDE
            h[y][x] = num / den
    return h


def _even(rows, land):
    v = [rows[y][x] for x, y in land]
    m = sum(v) / len(v)
    d = math.sqrt(sum((a - m) ** 2 for a in v) / len(v)) or 1.0
    return [(a - m) / d for a in v]


def _turned(rows, light):
    """The rows flipped so that light from this corner comes from the upper left; the same call turns them back."""
    rows = rows[::-1] if "s" in light else rows
    return [r[::-1] for r in rows] if "e" in light else rows


def read(img, water, high, units=1000.0, light="nw", parts=None):
    """(rows of metres at full size, share of the land with shading, spread of the shading).

    high: metres of the highest ground. units: map units across the longer side.
    light: the corner it comes from, nw, ne, sw or se."""
    size, T.BLOCK = T.BLOCK, max(3, int(round(SQUARE * max(img.w, img.h) / 1000.0)))
    try:
        rows, W, H, share = shading(img, water)
        B = T.BLOCK
        wet = [[water[min(img.h - 1, y * B + B // 2)][min(img.w - 1, x * B + B // 2)] for x in range(W)] for y in range(H)]
        ok = [[v is not None for v in r] for r in rows]
        land = [(x, y) for y in range(H) for x in range(W) if not wet[y][x]]
        if not land or not any(map(any, ok)):
            return None, 0.0, 0.0
        flat = blur(rows, ok, WIDE)
        g = [[(v - m) if o else 0.0 for v, m, o in zip(p, q, r)] for p, q, r in zip(rows, flat, ok)]
        spread = math.sqrt(sum(v * v for r in g for v in r) / max(1, sum(map(sum, ok))))
        near = blur(rows, ok, AROUND)
        rough = blur([[abs(v - m) if o else 0.0 for v, m, o in zip(p, q, r)] for p, q, r in zip(rows, near, ok)], ok, OVER)
        far = chamfer(wet, W, H)
        k = units * B / max(img.w, img.h)
        far = [[1.0 - math.exp(-v * k / INLAND) for v in r] for r in far]
        three = [_even(f, land) for f in (_turned(climb(_turned(g, light), _turned(wet, light), 40), light), rough, far)]
        if parts is not None:
            parts.update(land=land, three=three, B=B)
        s = [sum(a * b for a, b in zip(WEIGH, v)) for v in zip(*three)]
        out = [[0.0] * W for _ in range(H)]
        for i, c in enumerate(sorted(range(len(land)), key=lambda c: (s[c], c))):
            out[land[c][1]][land[c][0]] = high * ((i + 1.0) / len(land)) ** CURVE
        return T.stretch(out, W, H, img.w, img.h), share, spread
    finally:
        T.BLOCK = size
