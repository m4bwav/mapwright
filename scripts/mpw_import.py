"""mapwright import: turn a map made elsewhere into a `world` recipe folder.

Readers (picture, heightmap, GeoJSON, Azgaar .map) fill one Layers object in a shared frame; `build` samples
it on the usual jittered mesh, fits the drawn rivers and lakes to the heights and writes the same files as
`gen world`, plus import.json (the sampled layers), from which `check` rebuilds the folder.

Frame: the longer side of the map is 1000 map units, x east, y south, top-left at 0,0. Standard library only.
"""
import csv
import hashlib
import heapq
import json
import math
import os
import re
import struct
import time
import zlib

import mpw_gen as G
import mpw_globe
import mpw_read as R

LONG = G.WORLD
FILL_PX = 700           # working raster for vector and point inputs, long side
MAX_PX = 1400           # pictures larger than this are thinned by whole steps
FRAME = 8               # a frame or margin takes at most this part of the longer side, on each side
RIM, RIM_INNER, RIM_OWN = 3.5, 3.0, 0.5       # the white rim of lettering, in pixels of a picture 1000 wide (T-20261222-22)
LAKE_SHARE = 0.02       # enclosed water under this share of the map is a lake, not a sea
STEP = 2e-5             # least drop per cell along a drawn river, height units (6 cm)
LAKE_DEPTH = 0.01       # depth given to a drawn lake, height units (30 m)
GAP = 3                 # a drawn river may be bridged over this many cells to the next water
MAX_PLACES = 150
IMPORT_VERSION = "import-4"     # import-1 had a placeholder where import-2 estimates heights; import-3 keeps lakes on low ground beside a river,
#                                 and the names of lakes and rivers that a town has too; import-4 measures the ground of a map of the
#                                 whole globe as it is when it estimates heights, and not on the page
STEEP = (300.0, 200.0, 1500.0)  # metres per km at 1 km2 drained: no marks on the map; off the marks; on them
HILLY = (500.0, 150.0)  # the same on hill symbols, and off all symbols on a map that has them
SPARSE = 0.08           # marks on less of the land than this (a few labels) say nothing about the rest
CONCAVE = 0.45          # how fast a river flattens as the land it drains grows
TOP_M = 6000.0          # estimated heights level off below this
MARK_LINE, MARK_POINT, MARK_INK = 20.0, 30.0, 6.0      # reach of a mountain mark, map units
MARK_FOUND = 12.0       # and of a symbol found by its shape, wider because about half of them are missed
MARK_HILL = 18.0        # and of a hill arc, beyond its own half width
MARK_TREE = 20.0        # a drawn tree stands for the wood around it as far as the next tree, at most so far
MOUNTAIN_WORDS = {"mountain", "mountains", "mountain_range", "range", "ridge", "peak", "volcano", "massif", "range/mtn"}
KM_DEG = 111.2          # km per degree of latitude
DISTANCE_UNITS = {"km": 1.0, "m": 0.001, "mi": 1.609344, "lg": 4.828032, "vr": 1.0668, "nmi": 1.852, "nlg": 5.556}


class Layers:
    """What a reader found. Rasters are lists of rows; vectors are in frame units."""

    def __init__(self, w, h, pw, ph):
        self.w, self.h = w, h          # frame size
        self.pw, self.ph = pw, ph      # raster size
        self.water = None              # rows, 1 = water
        self.lake = None               # rows, 1 = lake (split off water later when None)
        self.z = None                  # rows, metres
        self.mount = None              # rows, 1 = marked as mountains
        self.realm = None              # rows, 0 = no realm, else a number of realm_names
        self.realm_names = {}
        self.biome = None              # rows, number of a biome of mpw_gen on land
        self.hills = None              # rows, 1 = hill symbols found by shape
        self.arcs = 0                  # how many
        self.forest = None             # rows, 1 = outlined as forest
        self.trees = []                # x, y of drawn trees
        self.by_example = set()        # layers found by an example that somebody pointed at
        self.found = 0                 # mountain symbols found by shape; 0 when the marks were given
        self.rivers = None             # polylines
        self.places = None             # dicts x, y, name, size
        self.names = []                # (kind, x, y, name) of rivers, lakes, seas, land, ranges
        self.seats = []                # dicts x, y, name: where a realm is written on a map without borders
        self.pointed = []              # dicts kind, x, y, name: names written beside their feature
        self.band = None               # latitude at the top and the bottom of the frame
        self.title = None
        self.kmu = None                # km per frame unit, when the source states it
        self.px = None                 # width and height of the picture or heightmap, pixels
        self.to_frame = None           # georeference: world coordinates -> frame
        self.rough = set()             # layers to give way to a later input that states them
        self.notes = []


def frame_size(w, h):
    k = LONG / float(max(w, h))
    return w * k, h * k


# ------------------------------------------------------------------ raster helpers
def chamfer(src, w, h):
    """Distance in pixels to the nearest set pixel (two-pass 1 / sqrt 2 chamfer, within 8 percent)."""
    inf = 1e9
    s2 = math.sqrt(2.0)
    D = [[0.0 if v else inf for v in row] for row in src]
    for y in range(h):
        r, p = D[y], D[y - 1] if y else None
        for x in range(w):
            v = r[x]
            if v == 0.0:
                continue
            if x and r[x - 1] + 1 < v:
                v = r[x - 1] + 1
            if p:
                if p[x] + 1 < v:
                    v = p[x] + 1
                if x and p[x - 1] + s2 < v:
                    v = p[x - 1] + s2
                if x < w - 1 and p[x + 1] + s2 < v:
                    v = p[x + 1] + s2
            r[x] = v
    for y in range(h - 1, -1, -1):
        r, p = D[y], D[y + 1] if y < h - 1 else None
        for x in range(w - 1, -1, -1):
            v = r[x]
            if v == 0.0:
                continue
            if x < w - 1 and r[x + 1] + 1 < v:
                v = r[x + 1] + 1
            if p:
                if p[x] + 1 < v:
                    v = p[x] + 1
                if x and p[x - 1] + s2 < v:
                    v = p[x - 1] + s2
                if x < w - 1 and p[x + 1] + s2 < v:
                    v = p[x + 1] + s2
            r[x] = v
    return D


def blobs(mask, w, h, value=1, diagonal=True):
    """Connected groups of pixels equal to value: list of [(x, y), ...]."""
    step = [(1, 0), (-1, 0), (0, 1), (0, -1)] + ([(1, 1), (1, -1), (-1, 1), (-1, -1)] if diagonal else [])
    seen = [bytearray(w) for _ in range(h)]
    out = []
    for y in range(h):
        for x in range(w):
            if mask[y][x] != value or seen[y][x]:
                continue
            seen[y][x] = 1
            comp = [(x, y)]
            for cx, cy in comp:
                for dx, dy in step:
                    a, b = cx + dx, cy + dy
                    if 0 <= a < w and 0 <= b < h and not seen[b][a] and mask[b][a] == value:
                        seen[b][a] = 1
                        comp.append((a, b))
            out.append(comp)
    return out


def spans(rings, w, h, sx, sy):
    """Even-odd scanlines of rings (frame units; sx, sy pixels per unit): (row, first pixel, the one after the last)."""
    cross = {}
    for ring in rings:
        pts = [(p[0] * sx, p[1] * sy) for p in ring]
        if pts[0] != pts[-1]:
            pts.append(pts[0])
        for (ax, ay), (bx, by) in zip(pts, pts[1:]):
            if ay == by:
                continue
            if ay > by:
                ax, ay, bx, by = bx, by, ax, ay
            for y in range(max(0, int(math.ceil(ay - 0.5))), min(h - 1, int(math.ceil(by - 0.5)) - 1) + 1):
                cross.setdefault(y, []).append(ax + (bx - ax) * (y + 0.5 - ay) / (by - ay))
    for y, xs in cross.items():
        xs.sort()
        for a, b in zip(xs[::2], xs[1::2]):
            a, b = max(0, int(math.ceil(a - 0.5))), min(w, int(math.ceil(b - 0.5)))
            if a < b:
                yield y, a, b


def fill_rings(rings, w, h, sx, sy, mask=None):
    """Even-odd fill of rings into a mask."""
    mask = mask or [bytearray(w) for _ in range(h)]
    for y, a, b in spans(rings, w, h, sx, sy):
        for x in range(a, b):
            mask[y][x] = 1
    return mask


def spread(mask, w, h, px):
    """The mask grown by px pixels."""
    return [bytearray(1 if v <= px else 0 for v in r) for r in chamfer(mask, w, h)]


# ------------------------------------------------------------------ georeference
def _georef(co, w, h, units):
    """(world -> frame function, latitude band or None, km per frame unit) from affine pixel -> world coefficients."""
    a, b, c, d, e, f = co
    det = a * e - b * d
    if abs(det) < 1e-300:
        raise ValueError("the georeference is degenerate")
    k = LONG / float(max(w, h))

    def tf(X, Y):
        return ((e * (X - c) - b * (Y - f)) / det * k, (a * (Y - f) - d * (X - c)) / det * k)
    corners = [R.apply_affine(co, p) for p in ((0, 0), (w, 0), (0, h), (w, h))]
    deg = units == "deg" or (units is None and all(abs(x) <= 360.5 and abs(y) <= 90.5 for x, y in corners))
    band = None
    if deg and abs(d) * w < 1e-6 * abs(e) * h:
        band = (corners[0][1], corners[2][1])
    px_m = math.sqrt(abs(det)) if not deg else abs(corners[2][1] - corners[0][1]) / h * KM_DEG * 1000.0
    return tf, band, (px_m / k / 1000.0 or None) if deg or units == "m" else None


# ------------------------------------------------------------------ readers
def read_grey(path):
    """Rows of raw values of a non-interlaced 8 or 16-bit greyscale PNG, or None for any other picture."""
    with open(path, "rb") as f:
        data = f.read()
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        return None
    pos, idat, hdr = 8, [], None
    while pos + 8 <= len(data):
        ln, typ = struct.unpack(">I4s", data[pos:pos + 8])
        if typ == b"IHDR":
            hdr = struct.unpack(">IIBBBBB", data[pos + 8:pos + 8 + ln])
        elif typ == b"IDAT":
            idat.append(data[pos + 8:pos + 8 + ln])
        pos += 12 + ln
    w, h, depth, ctype, _, _, inter = hdr
    if ctype != 0 or inter or depth not in (8, 16):
        return None
    bpp = depth // 8
    rows = R._unfilter(zlib.decompress(b"".join(idat)), w, h, bpp, w * bpp)
    return depth, [list(struct.unpack(">%d%s" % (w, "H" if bpp == 2 else "B"), bytes(r))) for r in rows]


def read_heightmap(path, opts):
    got = read_grey(path)
    if got is None:
        raise ValueError("%s: a heightmap must be a non-interlaced 8 or 16-bit greyscale PNG" % os.path.basename(path))
    depth, rows = got
    lo, hi = min(min(r) for r in rows), max(max(r) for r in rows)
    sea, high = opts.get("sea_value"), opts.get("high_m")
    side = os.path.join(os.path.dirname(os.path.abspath(path)), "recipe.json")
    note = None
    if sea is None and high is None and os.path.isfile(side):
        with open(side, encoding="utf-8") as f:
            hd = json.load(f).get("heights") or {}
        if hd.get("file") == os.path.basename(path) and hd.get("value") == "metres + %d" % G.PNG_OFFSET:
            sea, per, note = G.PNG_OFFSET, 1.0, "height values read as metres + %d from the recipe beside it" % G.PNG_OFFSET
    if sea is None:
        raise ValueError("%s: say which grey value is sea level with --sea-value (values run %d to %d)"
                         % (os.path.basename(path), lo, hi))
    if note is None:
        if hi <= sea:
            raise ValueError("no value lies above --sea-value %g (values run %d to %d)" % (sea, lo, hi))
        per = float(high if high is not None else 3000.0) / (hi - sea)
        note = "heights scaled so the highest value is %g m%s" % (per * (hi - sea), "" if high is not None
                                                                  else " (a default; set --high-m)")
    w, h = len(rows[0]), len(rows)
    L = Layers(*frame_size(w, h), w, h)
    L.z = [[(v - sea) * per for v in r] for r in rows]
    L.water = [bytearray(1 if v < 0 else 0 for v in r) for r in L.z]
    L.lake = [bytearray(w) for _ in range(h)]     # below sea level is sea; lakes come from the hollows
    L.notes.append(note)
    return L, (w, h)


def read_picture(path, opts):
    img = whole = R.load_image(path)
    w0, h0 = img.w, img.h
    k = max(1, int(math.ceil(max(w0, h0) / float(MAX_PX))))
    outline = opts.get("outline")
    if outline and (opts.get("sea_colour") or opts.get("land_colour")):
        raise ValueError("--outline finds the sea by the coast line; leave out --sea-colour and --land-colour")
    if not outline and (opts.get("sea_at") or opts.get("gap") is not None):
        raise ValueError("--sea-at and --gap go with --outline")
    if k > 1 and outline:
        import mpw_outline
        img = mpw_outline.thinned(img, k)
    elif k > 1:
        rows = []
        for y in range(k // 2, h0, k):
            r = img.rows[y]
            out = bytearray()
            for x in range(k // 2, w0, k):
                out += r[3 * x:3 * x + 3]
            rows.append(out)
        img = R.Image(len(rows[0]) // 3, len(rows), rows, "thinned")
    w, h = img.w, img.h
    L = Layers(*frame_size(w0, h0), w, h)
    if k > 1:
        L.notes.append("picture read at every %dth pixel; thin rivers may be lost" % k)
    tol = opts.get("tol", 40.0)
    if outline:
        water = [bytearray(w) for _ in range(h)]
    elif opts.get("land_colour"):
        land = R.make_mask(img, colour=R.parse_hex(opts["land_colour"]), tol=tol)
        water = [bytearray(1 - v for v in r) for r in land]
    elif opts.get("sea_colour"):
        water = R.make_mask(img, colour=R.parse_hex(opts["sea_colour"]), tol=tol)
        blue = R.make_mask(img, cls="water")       # rivers are often a darker blue than the sea
        water = [bytearray(a | b for a, b in zip(r, q)) for r, q in zip(water, blue)]
    else:
        water = R.make_mask(img, cls="water")
    share = sum(map(sum, water)) / float(w * h)
    if not outline and not 0.0 < share < 1.0:
        raise ValueError("%s: no %s found by colour; name the sea with --sea-colour #rrggbb or the land with "
                         "--land-colour, or say --outline when the coast is a drawn line" % (os.path.basename(path), "water" if share == 0 else "land"))
    ink = [bytearray(w) for _ in range(h)] if outline else R.make_mask(img, cls="ink")
    light = R.make_mask(img, cls="light")
    if not outline and any(map(any, light)) and any(map(any, ink)):
        for _ in range(2):          # the second time from the letters with their rims, which closes the gaps between them
            _rims(light, ink, w, h)
    left, top, right, bottom = _frame(img)
    if left:
        if left * k > 2:
            L.notes.append("the frame or margin around the map (left %d, top %d, right %d, bottom %d pixels) is left out"
                           % tuple(v * k for v in (left, top, right, bottom)))
        for y in range(h):
            for x in range(w) if y < top or y >= h - bottom else list(range(left)) + list(range(w - right, w)):
                ink[y][x] = 1
    for x0, y0, x1, y1 in opts.get("ignore") or ():        # legend, title, scale bar: take the side around the box
        if not (0 <= x0 < x1 <= w0 and 0 <= y0 < y1 <= h0):
            raise ValueError("--ignore %g,%g,%g,%g lies outside the %d x %d picture" % (x0, y0, x1, y1, w0, h0))
        for y in range(int(y0 // k), min(h, int(math.ceil(y1 / float(k))))):
            for x in range(int(x0 // k), min(w, int(math.ceil(x1 / float(k))))):
                ink[y][x] = 1
    skip = [bytearray(r) for r in ink] if outline and opts.get("river_colour") else None
    if outline:
        import mpw_outline
        for x, y in opts.get("sea_at") or ():
            if not (0 <= x < w0 and 0 <= y < h0):
                raise ValueError("--sea-at %g,%g lies outside the %d x %d picture" % (x, y, w0, h0))
        gap = opts.get("gap")
        if gap is not None and not 0 <= gap <= max(w0, h0) / 10.0:
            raise ValueError("--gap wants 0 to %d pixels" % (max(w0, h0) // 10))
        try:
            water, ink, gap = mpw_outline.read(img, ink, [(x / k, y / k) for x, y in opts.get("sea_at") or ()],
                                               None if gap is None else gap / float(k))
        except ValueError as e:
            raise ValueError("%s: %s" % (os.path.basename(path), e))
        L.notes.append("land and sea told apart by the coast line, with gaps in it up to %.0f pixels closed (--gap); a lake "
                       "is land unless --sea-at points into it%s" % (gap * k, " or its shore has the colour of the rivers" if skip else
                                                                    ", and rivers drawn as lines want --river-colour"))
    _vote_ink(water, ink, w, h)
    marks = [bytearray(w) for _ in range(h)]
    if opts.get("mountain_colour"):
        marks = spread(R.make_mask(img, colour=R.parse_hex(opts["mountain_colour"]), tol=tol), w, h, MARK_INK * w / L.w)
        if not any(map(any, marks)):
            raise ValueError("%s: --mountain-colour matches no pixel" % os.path.basename(path))
    for x0, y0, x1, y1 in opts.get("mountain_box") or ():
        if not (0 <= x0 < x1 <= w0 and 0 <= y0 < y1 <= h0):
            raise ValueError("--mountain-box %g,%g,%g,%g lies outside the %d x %d picture" % (x0, y0, x1, y1, w0, h0))
        for y in range(int(y0 // k), min(h, int(math.ceil(y1 / float(k))))):
            for x in range(int(x0 // k), min(w, int(math.ceil(x1 / float(k))))):
                marks[y][x] = 1
    if any(map(any, marks)):
        L.mount = marks
    if opts.get("like"):
        read_like(whole, L, opts["like"], opts.get("ignore") or (), water)
    # thin water on land is a river
    r = float(opts.get("river_px", 3))
    land = [bytearray(1 - v for v in row) for row in water]
    d = chamfer(land, w, h)
    core = [bytearray(1 if v > r else 0 for v in row) for row in d]
    near = chamfer(core, w, h)
    thin = [bytearray(1 if water[y][x] and near[y][x] > r + 1.5 else 0 for x in range(w)) for y in range(h)]
    keep = [bytearray(w) for _ in range(h)]
    rivers = 0
    for comp in () if outline else blobs(thin, w, h):        # between two drawn lines it is a strait
        xs, ys = [p[0] for p in comp], [p[1] for p in comp]
        if max(max(xs) - min(xs), max(ys) - min(ys)) >= 4 * r:
            rivers += 1
            for x, y in comp:
                keep[y][x] = 1
                water[y][x] = 0
    if rivers:
        kx, ky = L.w / w, L.h / h
        L.rivers = [[(p[0] * kx, p[1] * ky) for p in ln]
                    for ln in R.skeleton_lines(R.thin(keep), 1.0, 2 * r)]
    # specks: letters over the sea, dots and halos on land
    least = opts.get("min_px") or max(12, int(w * h * 0.00005))
    isle = opts.get("min_px") or (max(12, int(w * h * mpw_outline.LETTER)) if outline else least)
    dropped = 0
    for value in (0, 1):
        for comp in blobs(water, w, h, value, diagonal=False):
            if len(comp) < (least if value else isle):
                dropped += 1
                for x, y in comp:
                    water[y][x] = 1 - value
    if dropped:
        L.notes.append("%d specks under %d pixels dropped (--min-px)" % (dropped, max(least, isle)))
    if opts.get("river_colour"):
        import mpw_lines
        if skip is None:
            skip = [bytearray(w) for _ in range(h)]
            for x0, y0, x1, y1 in opts.get("ignore") or ():
                for y in range(int(y0 // k), min(h, int(math.ceil(y1 / float(k))))):
                    for x in range(int(x0 // k), min(w, int(math.ceil(x1 / float(k))))):
                        skip[y][x] = 1
        lines, lakes = mpw_lines.rivers(img, R.parse_hex(opts["river_colour"]), mpw_lines.TOL if tol == 40.0 else tol, skip,
                                        water)
        n = 0
        for comp in blobs(lakes, w, h):
            if sum(water[y][x] for x, y in comp) < len(comp) // 2:
                n += 1
                for x, y in comp:
                    water[y][x] = 1
        if not lines and not n:
            raise ValueError("%s: --river-colour matches no line on the land" % os.path.basename(path))
        kx, ky = L.w / w, L.h / h
        L.rivers = (L.rivers or []) + [[(p[0] * kx, p[1] * ky) for p in ln] for ln in lines]
        L.notes.append("%d river lines and %d lake shores read by their colour; parts under roads and names are bridged" % (len(lines), n))
    L.water = water
    if opts.get("border_colour"):
        import mpw_regions
        mask = R.make_mask(img, colour=R.parse_hex(opts["border_colour"]), tol=opts.get("tol", 40.0))
        for x0, y0, x1, y1 in opts.get("ignore") or ():
            for y in range(int(y0 // k), min(h, int(math.ceil(y1 / float(k))))):
                for x in range(int(x0 // k), min(w, int(math.ceil(x1 / float(k))))):
                    mask[y][x] = 0
        L.realm, n = mpw_regions.split(mask, water, w, h)
        if not n:
            raise ValueError("%s: --border-colour matches no line on the land" % os.path.basename(path))
        L.realm_names = {i: "Realm %d" % i for i in range(1, n + 1)}
        L.notes.append("%d areas read from the border lines; look at them, a gap in a line can join two and a narrow neck "
                       "can split one" % n)
    if opts.get("height_colours"):
        import mpw_tints
        L.z, share = mpw_tints.read(img, water, mpw_tints.parse(opts["height_colours"]), opts.get("tol", 40.0),
                                    opts.get("height_bands"))
        if share < 0.2:
            raise ValueError("%s: only %.0f%% of the land has a colour of --height-colours" % (os.path.basename(path), 100 * share))
        _sea_floor(L, water)
        L.notes.append("heights read from the colours of %.0f%% of the land; the rest is filled in from around it" % (100 * share))
    if opts.get("shaded_relief"):
        import mpw_shading
        if L.z is not None:
            raise ValueError("--height-colours reads the heights already; leave out --shaded-relief")
        L.z, share, spread_ = mpw_shading.read(img, water, opts.get("high_m") or mpw_shading.HIGH, max(L.w, L.h), opts["shaded_relief"])
        if L.z is None or spread_ < mpw_shading.FAINT:
            raise ValueError("%s: no light and shadow found on the land; --shaded-relief wants a map with shaded relief"
                             % os.path.basename(path))
        _sea_floor(L, water)
        L.notes.append("heights estimated from the light and shadow on %.0f%% of the land, with %g m for the highest ground "
                       "(--high-m sets it)" % (100 * share, opts.get("high_m") or mpw_shading.HIGH))
    if opts.get("biome_colours"):
        import mpw_tints
        known = [b for b, _ in G.BIOMES if b not in ("ocean", "lake")]
        pal = mpw_tints.parse_kinds(opts["biome_colours"], known)
        L.biome, share = mpw_tints.read_kinds(img, water, pal, opts.get("tol", 40.0))
        if share < 0.2:
            raise ValueError("%s: only %.0f%% of the land has a colour of --biome-colours" % (os.path.basename(path), 100 * share))
        ids = [0] + [G.BIOME_ID[b] for b, _ in pal]
        L.biome = [[ids[v] for v in r] for r in L.biome]
        if L.mount is None and L.z is None and any(b == "alpine" for b, _ in pal):      # painted rock is high ground
            top = G.BIOME_ID["alpine"]
            rows = [bytearray(1 if v == top and not u else 0 for v, u in zip(r, q)) for r, q in zip(L.biome, water)]
            L.mount = rows if any(map(any, rows)) else None
        L.notes.append("biomes read from the colours of %.0f%% of the land; the rest takes the biome beside it" % (100 * share))
    if L.z is None and opts.get("find_mountains", True):
        boxes = [[v / float(k) for v in box] for box in opts.get("ignore") or ()]
        if L.hills is None:
            find_hills(img, L, boxes)
        if L.mount is None:
            find_mountains(img, L, boxes)
    return L, (w0, h0)


def read_like(img, L, examples, skip, water):
    """Trees, hills, mountains and towns found by an example of each, as layers of the map."""
    import mpw_like
    try:
        found, told = mpw_like.find(img, examples, skip)
    except ValueError as e:
        raise ValueError("--like %s" % e)
    fx, fy, w, h = L.w / img.w, L.h / img.h, L.pw, L.ph
    marks = {k: [bytearray(w) for _ in range(h)] for k in ("hill", "mountain") if any(p[0] == k for p in found)}
    for kind, x, y, size in found:
        at = round(x * fx, 2), round(y * fy, 2)
        if kind == "forest":
            L.trees.append(at)
        elif kind in marks:                         # the box of the symbol, on land
            a, b = int(x * w / img.w), int(y * h / img.h)
            r = max(1, int(size * w / img.w / 2.0))
            for j in range(max(0, b - r), min(h, b + r + 1)):
                for i in range(max(0, a - r), min(w, a + r + 1)):
                    marks[kind][j][i] = 1
        else:
            L.places = (L.places or []) + [dict(x=at[0], y=at[1], name="", size=LIST_SIZE[kind] + (CAPITAL if kind == "capital" else 0))]
            L.rough.add("places")
    L.by_example = {{"forest": "forests", "hill": "hills", "mountain": "mountains"}.get(p[0], "settlements") for p in found}
    if "mountain" in marks:
        L.mount = [bytearray(a | b for a, b in zip(p, q)) for p, q in zip(L.mount or marks["mountain"], spread(marks["mountain"], w, h, MARK_FOUND * w / L.w))]
    if "hill" in marks:
        L.hills, L.arcs = spread(marks["hill"], w, h, MARK_HILL * w / L.w), sum(1 for p in found if p[0] == "hill")
    for t in told:
        L.notes.append("--like %g,%g: %s" % (t["x"], t["y"], "%s; point at another one of its kind" % t["problem"] if t.get("problem") else
                                             "%d places with a %s of about %d pixels" % (t["found"], "tree" if t["kind"] == "forest" else t["kind"], t["size_px"])))


def _sea_floor(L, water):
    """Heights read from the land of a picture get a guessed sea floor, as a map without heights does."""
    h, w = len(water), len(water[0])
    deep = chamfer([bytearray(1 - v for v in r) for r in water], w, h)
    for y in range(h):
        for x in range(w):
            if water[y][x]:
                L.z[y][x] = -0.4 * G.ELEV_SEA * (1 - math.exp(-deep[y][x] * L.w / w / 285.0))
            else:
                L.z[y][x] = max(1.0, L.z[y][x])


def find_hills(img, L, skip=()):
    """Mark the hill arcs that stand on land."""
    import mpw_symbols as S
    w, h = img.w, img.h
    arcs = [p for p in S.hills(img, skip) if not L.water[min(h - 1, p[1] + p[4])][int(p[0])]]
    if len(arcs) < S.GROUP:
        return
    rows = [bytearray(w) for _ in range(h)]
    for x, y, a, b, ht in arcs:
        rows[min(h - 1, y + ht)][a:b + 1] = b"\1" * (b + 1 - a)
    L.hills, L.arcs = spread(rows, w, h, MARK_HILL * w / L.w), len(arcs)


def find_mountains(img, L, skip=()):
    """Mark the mountain symbols that can be told by their shape and stand on land."""
    import mpw_symbols as S
    w, h = img.w, img.h
    pts = [p for p in S.find(img, skip) if not L.water[min(h - 1, p[1] + p[4])][min(w - 1, max(0, int(p[0])))]]
    if len(pts) < S.GROUP:
        return
    marks = [bytearray(w) for _ in range(h)]
    for x, y, lf, rt, ht in pts:
        for j in range(min(ht + 1, h - y)):
            a, b = int(x + (lf - x) * j / ht), int(x + (rt - x) * j / ht)
            for q in range(max(0, a), min(w, b + 1)):
                marks[y + j][q] = 1
    L.mount, L.found = spread(marks, w, h, MARK_FOUND * w / L.w), len(pts)


def _frame(img, tol=40.0):
    """Width of the frame or page margin around the map on each side (left, top, right, bottom), in pixels. A frame is a band
    of one colour, not blue, along all four sides, and it ends at once on each; land that reaches the edge ends bit by bit."""
    w, h, most = img.w, img.h, max(img.w, img.h) // FRAME
    a = [0, 0, 0, 0]

    def share(side, i, c):
        """How much of the i-th line from that side has colour c, between the frame found so far."""
        if side % 2:
            row = img.rows[i if side == 1 else h - 1 - i]
            px = [row[3 * x:3 * x + 3] for x in range(a[0], w - a[2])]
        else:
            x = 3 * (i if side == 0 else w - 1 - i)
            px = [img.rows[y][x:x + 3] for y in range(a[1], h - a[3])]
        return sum(1 for p in px if (p[0] - c[0]) ** 2 + (p[1] - c[1]) ** 2 + (p[2] - c[2]) ** 2 <= tol * tol) / float(len(px))

    while True:
        x, y = a[0], (a[1] + h - a[3]) // 2
        c = tuple(img.rows[y][3 * x:3 * x + 3])
        if R.classify(*c) == "water":
            return a
        ends = []
        for side in range(4):
            i = a[side]
            while i < most and share(side, i, c) >= 0.98:
                i += 1
            if i == a[side] or i >= most or share(side, i + 2, c) > 0.5:
                return a
            ends.append(i)
        a = ends


def _rims(white, ink, w, h):
    """Add to the ink the white rim of lettering, and what lies between a letter and its rim (smoothed edges take any colour).
    White ground that a disc of RIM pixels fits into, such as snow or paper, stays, and dark ground is no lettering."""
    r, inner = (v * max(w, h) / 1000.0 for v in (RIM, RIM_INNER))
    deep = chamfer([bytearray(1 - v for v in row) for row in ink], w, h)       # dark ground is no lettering
    dark = [bytearray(1 if v > r else 0 for v in row) for row in deep]
    if any(map(any, dark)):
        dark = chamfer(dark, w, h)
        by = chamfer([bytearray(1 if v and q > r + 0.5 else 0 for v, q in zip(a, b)) for a, b in zip(ink, dark)], w, h)
    else:
        by = chamfer(ink, w, h)
    d = chamfer([bytearray(0 if a or v <= 1.5 else 1 for a, v in zip(p, q)) for p, q in zip(white, by)], w, h)
    own = chamfer([bytearray(1 - v for v in row) for row in white], w, h)
    core = [bytearray(1 if a > r and b > r * RIM_OWN else 0 for a, b in zip(p, q)) for p, q in zip(d, own)]
    wide = chamfer(core, w, h) if any(map(any, core)) else None
    rim = [bytearray(1 if white[y][x] and by[y][x] <= r + 1 and (wide is None or wide[y][x] > r + 0.5) else 0 for x in range(w))
           for y in range(h)]
    if not any(map(any, rim)):
        return
    to = chamfer(rim, w, h)
    for y in range(h):
        for x in range(w):
            if rim[y][x] or by[y][x] <= inner and to[y][x] <= inner:
                ink[y][x] = 1


def _vote_ink(water, ink, w, h):
    """Text, outlines and symbols take the side of the nearest pixel that is neither."""
    q = [(x, y) for y in range(h) for x in range(w) if not ink[y][x] and any(
        0 <= x + a < w and 0 <= y + b < h and ink[y + b][x + a] for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)))]
    for x, y in q:
        for a, b in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if 0 <= a < w and 0 <= b < h and ink[b][a]:
                ink[b][a] = 0
                water[b][a] = water[y][x]
                q.append((a, b))


WATERWAY = {"river", "stream", "canal", "waterway", "creek", "brook"}
LAKE_WORDS = {"lake", "water", "reservoir", "lagoon", "pond"}
PLACE_WORDS = {"settlement", "city", "town", "village", "hamlet", "burg", "capital", "place"}


FOREST_WORDS = {"forest", "wood", "woods", "woodland", "tree", "trees"}
REALM_WORDS = {"country", "admin-0 country", "state", "realm", "kingdom", "empire", "duchy", "nation", "principality",
               "republic"}
CAPITAL = 1e9           # added to the size of a town marked as a capital, so it comes first
NAME_KINDS = {"sea", "ocean", "land", "range"}


def _middle(ring):
    return [sum(p[0] for p in ring) / len(ring), sum(p[1] for p in ring) / len(ring)]


def _words(pr):
    out = set()
    for k in ("kind", "type", "class", "natural", "waterway", "water", "place", "featurecla", "layer", "group"):
        v = pr.get(k)
        if isinstance(v, str):
            out.add(v.lower())
            if k in ("waterway", "place"):
                out.add(k)
    return out


def _parts(g, what):
    t, c = g.get("type"), g.get("coordinates")
    if t == what:
        return [c]
    return list(c) if t == "Multi" + what else []


def read_geojson(path, opts, base=None):
    """Polygons are land unless tagged as a lake or water; closed lines tagged coast enclose land; lines tagged
    river are rivers; points with a name are settlements. base: the Layers whose georeference to use."""
    with open(path, encoding="utf-8-sig") as f:
        d = json.load(f)
    feats = d.get("features") if d.get("type") == "FeatureCollection" else [d] if d.get("type") == "Feature" else None
    if feats is None:
        raise ValueError("%s: not a GeoJSON Feature or FeatureCollection" % os.path.basename(path))
    land, lakes, coast, rivers, places, names, trees = [], [], [], [], [], [], []
    tiles, cells = [], []                       # rings of a cell export, filled in one go: its cells never overlap
    realms, called, claimed = {}, {}, []        # polygons by realm number, its name, polygons that are land only as realms
    peaks, woods = dict(Polygon=[], LineString=[], Point=[]), []
    for f in feats:
        g, pr = f.get("geometry") or {}, f.get("properties") or {}
        words = _words(pr)
        name = str(pr["name"]) if pr.get("name") else None
        if words & MOUNTAIN_WORDS:
            for what in peaks:
                peaks[what] += _parts(g, what)
            if not _parts(g, "Point"):
                continue
        if words & FOREST_WORDS and (_parts(g, "Polygon") or _parts(g, "Point")):
            woods += _parts(g, "Polygon")
            trees += _parts(g, "Point")
            continue
        who = pr.get("state")
        if isinstance(who, int) and not isinstance(who, bool) and _parts(g, "Polygon"):    # one cell of Azgaar's cell export
            high = pr.get("height")
            cells.append((_parts(g, "Polygon")[0][0], high if isinstance(high, (int, float)) else None, pr.get("biome"),
                          bool(words & (LAKE_WORDS | {"ocean", "sea"}))))
            if who > 0 and not words & (LAKE_WORDS | {"ocean", "sea"}):
                realms.setdefault(who, []).extend(_parts(g, "Polygon"))
            if not words & (LAKE_WORDS | {"ocean", "sea"}):
                tiles += [r for poly in _parts(g, "Polygon") for r in poly]
                continue
        elif words & REALM_WORDS and _parts(g, "Polygon"):
            label = name or next((str(pr[k]) for k in ("NAME", "ADMIN", "admin") if pr.get(k)), None)
            who = next((k for k, v in called.items() if label and v == label), len(realms) + 1)
            called[who] = label or "Realm %d" % who
            realms.setdefault(who, []).extend(_parts(g, "Polygon"))
            claimed += _parts(g, "Polygon")
            continue
        for poly in _parts(g, "Polygon"):
            if words & {"ocean", "sea"}:
                continue
            if name and words & LAKE_WORDS:
                names += [("lake", p, name) for p in poly[0]] + [("lake", _middle(poly[0]), name)]
            (lakes if words & LAKE_WORDS or opts.get("polygons") == "water" else land).append(poly)
        for ln in _parts(g, "LineString"):
            if words & {"coast", "coastline"}:
                coast.append(ln)
            elif words & WATERWAY or "discharge" in pr:     # the second is how Azgaar exports rivers
                rivers.append(ln)
                if name:
                    names += [("river", p, name) for p in ln]
        for pt in _parts(g, "Point"):
            if name and words & NAME_KINDS:
                names.append((next(iter(words & NAME_KINDS)), pt, name))
            elif name and (words & PLACE_WORDS or not words):
                size = pr.get("population", {"city": 3e5, "capital": 5e5, "town": 3e4, "village": 1e3}.get(
                    pr.get("rank") or next(iter(words & PLACE_WORDS), ""), 0))
                size = float(size) if isinstance(size, (int, float)) else 0.0
                if "population" not in pr and isinstance(pr.get("score"), (int, float)):
                    size += float(pr["score"])          # towns of one rank in a mapwright file keep their order
                if pr.get("capital") in (True, 1, "yes", "true", "primary") or "capital" in (words | {pr.get("rank")}):
                    size += CAPITAL
                places.append((pt, name, size))
    if tiles:
        land.append(tiles)
    if not land and not coast:
        land = claimed or woods
    size = d.get("mapwright") or {}
    if base is not None and base.px and size.get("coordinates") == "pixel":        # drawn over the picture itself
        pw, ph = float(size.get("width") or base.px[0]), float(size.get("height") or base.px[1])
        tf, L = (lambda X, Y: (X * base.w / pw, Y * base.h / ph)), Layers(base.w, base.h, base.pw, base.ph)
    elif base is not None:
        if base.to_frame is None:
            raise ValueError("%s: the first input has no georeference to place it on (world file or --gcp)"
                             % os.path.basename(path))
        tf, L = base.to_frame, Layers(base.w, base.h, base.pw, base.ph)
    else:
        if not land and not coast:
            raise ValueError("%s: no land polygons and no coast lines" % os.path.basename(path))
        pts = [p for poly in land + lakes for r in poly for p in r] + [p for ln in coast + rivers for p in ln]
        box = opts.get("bbox") or _sibling_box(path)
        if box is None:
            x0, y0, x1, y1 = min(p[0] for p in pts), min(p[1] for p in pts), max(p[0] for p in pts), max(p[1] for p in pts)
            m = 0.05 * max(x1 - x0, y1 - y0)
            box = (x0 - m, y0 - m, x1 + m, y1 + m)
        x0, y0, x1, y1 = box
        if x1 <= x0 or y1 <= y0:
            raise ValueError("the map box is empty (--bbox W,S,E,N)")
        deg = -360 <= x0 and x1 <= 360 and -90.001 <= min(p[1] for p in pts) and max(p[1] for p in pts) <= 90.001 \
            and opts.get("units") != "m"
        kx = 1.0
        if deg:
            y0, y1 = max(-90.0, y0), min(90.0, y1)
            if x1 - x0 > 360.0 and not opts.get("bbox"):            # once round the globe and no further
                x0, x1 = 0.5 * (x0 + x1) - 180.0, 0.5 * (x0 + x1) + 180.0
            kx = max(0.05, math.cos(math.radians((y0 + y1) / 2)))
        fw, fh = frame_size((x1 - x0) * kx, y1 - y0)
        k = FILL_PX / LONG
        L = Layers(fw, fh, max(8, int(round(fw * k))), max(8, int(round(fh * k))))
        if deg:
            L.band = (y1, y0)
            L.kmu = (y1 - y0) * KM_DEG / fh
            L.notes.append("coordinates read as degrees, drawn equirectangular true at %.1f" % ((y0 + y1) / 2))

        elif opts.get("units") == "m":
            L.kmu = (y1 - y0) / fh / 1000.0
        elif opts.get("bbox") is None:
            L.kmu = _sibling_scale(path)

        def tf(X, Y):
            return (X - x0) / (x1 - x0) * fw, (y1 - Y) / (y1 - y0) * fh
        L.to_frame = tf

    def ring(r):
        return [tf(p[0], p[1]) for p in r]
    sx, sy = L.pw / L.w, L.ph / L.h
    if land or coast:
        m = [bytearray(L.pw) for _ in range(L.ph)]
        for poly in land:
            part = fill_rings([ring(r) for r in poly], L.pw, L.ph, sx, sy)
            for y in range(L.ph):
                if any(part[y]):
                    m[y] = bytearray(a | b for a, b in zip(m[y], part[y]))
        closed = [ring(c) for c in coast]
        tol = 0.01 * LONG
        if any(math.hypot(c[0][0] - c[-1][0], c[0][1] - c[-1][1]) > tol for c in closed):
            raise ValueError("%s: a coast line does not close, so its land side is unknown; give land polygons"
                             % os.path.basename(path))
        if closed:
            part = fill_rings(closed, L.pw, L.ph, sx, sy)
            m = [bytearray(a | b for a, b in zip(p, q)) for p, q in zip(m, part)]
        L.water = [bytearray(1 - v for v in r) for r in m]
    if land or coast or lakes:
        L.lake = [bytearray(L.pw) for _ in range(L.ph)]
        for poly in lakes:
            part = fill_rings([ring(r) for r in poly], L.pw, L.ph, sx, sy)
            for y in range(L.ph):
                for x in range(L.pw):
                    if part[y][x] and (L.water is None or m[y][x] or tiles):       # in a cell export a lake is a gap in the land
                        L.lake[y][x] = 1
                        if L.water is not None:
                            L.water[y][x] = 1
    if tiles:
        import mpw_azgaar
        mpw_azgaar.cell_layers(L, [(ring(r), v, b, wet) for r, v, b, wet in cells])
    if realms:
        L.realm, L.realm_names = [[0] * L.pw for _ in range(L.ph)], called
        for who, polys in sorted(realms.items()):
            _claim(L.realm, fill_rings([ring(r) for poly in polys for r in poly], L.pw, L.ph, sx, sy), who)
    if any(peaks.values()):
        L.mount = [bytearray(L.pw) for _ in range(L.ph)]
        for poly in peaks["Polygon"]:
            part = fill_rings([ring(r) for r in poly], L.pw, L.ph, sx, sy)
            L.mount = [bytearray(a | b for a, b in zip(p, q)) for p, q in zip(L.mount, part)]
        for lines, reach in ((peaks["LineString"], MARK_LINE), ([[p, p] for p in peaks["Point"]], MARK_POINT)):
            dots = [bytearray(L.pw) for _ in range(L.ph)]
            for ln in map(ring, lines):
                for (ax, ay), (bx, by) in zip(ln, ln[1:]):
                    n = int(math.hypot((bx - ax) * sx, (by - ay) * sy)) + 1
                    for i in range(n + 1):
                        x, y = int((ax + (bx - ax) * i / n) * sx), int((ay + (by - ay) * i / n) * sy)
                        if 0 <= x < L.pw and 0 <= y < L.ph:
                            dots[y][x] = 1
            if any(map(any, dots)):
                L.mount = [bytearray(a | b for a, b in zip(p, q))
                           for p, q in zip(L.mount, spread(dots, L.pw, L.ph, reach * sx))]
    if woods:
        L.forest = [bytearray(L.pw) for _ in range(L.ph)]
        for poly in woods:
            part = fill_rings([ring(r) for r in poly], L.pw, L.ph, sx, sy)
            L.forest = [bytearray(a | b for a, b in zip(p, q)) for p, q in zip(L.forest, part)]
    L.trees = [tuple(round(v, 2) for v in tf(p[0], p[1])) for p in trees]
    if rivers:
        L.rivers = [ring(r) for r in rivers]
    L.names = [(k,) + tuple(tf(p[0], p[1])) + (n,) for k, p, n in names]
    if places:
        L.places = [dict(x=tf(*p[:2])[0], y=tf(*p[:2])[1], name=n, size=s) for p, n, s in places]
    return L, None


def _claim(rows, part, who):
    for y, r in enumerate(part):
        if any(r):
            row = rows[y]
            for x, v in enumerate(r):
                if v:
                    row[x] = who


def _sibling_box(path):
    """The full extent of a mapwright folder, so its features line up with the frame they came from."""
    side = os.path.join(os.path.dirname(os.path.abspath(path)), "recipe.json")
    if os.path.basename(path) != "features.geojson" or not os.path.isfile(side):
        return None
    with open(side, encoding="utf-8") as f:
        rc = json.load(f)
    if rc.get("kind") not in ("world", "region"):
        return None
    x0, y0, x1, y1 = rc["extent"]
    return x0 * 1000.0, (LONG - y1) * 1000.0, x1 * 1000.0, (LONG - y0) * 1000.0


def _sibling_scale(path):
    """The km per map unit a mapwright folder states."""
    if _sibling_box(path) is None:
        return None
    return G.load(os.path.dirname(os.path.abspath(path)), "recipe.json")["params"].get("km_per_unit")


def _svg_points(d, step=4):
    """Points along an SVG path of M, C and L commands (absolute); curves sampled at `step` places."""
    out, cur = [], None
    for cmd, body in re.findall(r"([MLCZ])([^MLCZ]*)", d):
        v = [float(t) for t in re.findall(r"-?\d*\.?\d+(?:e-?\d+)?", body)]
        if cmd in "ML":
            for i in range(0, len(v) - 1, 2):
                cur = (v[i], v[i + 1])
                out.append(cur)
        elif cmd == "C":
            for i in range(0, len(v) - 5, 6):
                p = [cur] + [(v[i + j], v[i + j + 1]) for j in (0, 2, 4)]
                for s in range(1, step + 1):
                    t = s / float(step)
                    b = ((1 - t) ** 3, 3 * t * (1 - t) ** 2, 3 * t * t * (1 - t), t ** 3)
                    out.append((sum(k * q[0] for k, q in zip(b, p)), sum(k * q[1] for k, q in zip(b, p))))
                cur = p[3]
    return out


def azgaar_metres(v, exp):
    """The generator's own height formula; 20 is sea level."""
    return (v - 18.0) ** exp if v >= 20 else max(-1000.0, (v - 20.0) / v * 50.0) if v > 0 else -1000.0


def azgaar_band(L, coords):
    """Latitudes of an Azgaar map, and where its GeoJSON exports belong."""
    if not coords or "latN" not in coords:
        return
    L.band = (float(coords["latN"]), float(coords["latS"]))
    if "lonW" in coords and coords["lonW"] != coords.get("lonE"):
        west, north = float(coords["lonW"]), float(coords["latN"])
        dx, dy = float(coords["lonE"]) - west, north - float(coords["latS"])
        L.to_frame = lambda X, Y: ((X - west) / dx * L.w, (north - Y) / dy * L.h)


def azgaar_places(L, k, burgs, states):
    """Towns, and the names of the realms."""
    burgs = [b for b in burgs or [] if isinstance(b, dict) and b.get("name") and not b.get("removed")]
    if burgs:
        L.places = [dict(x=b["x"] * k, y=b["y"] * k, name=b["name"],
                         size=float(b.get("population") or 0) * 1000.0 + (CAPITAL if b.get("capital") else 0)) for b in burgs]
    L.realm_names = {q["i"]: q.get("name") or "Realm %d" % q["i"] for q in states or []
                     if isinstance(q, dict) and q.get("i") and not q.get("removed")}


def read_azgaar(path, opts):
    """Azgaar's Fantasy Map Generator save: text records split by CRLF (record numbers from its save.ts, MIT)."""
    with open(path, encoding="utf-8", newline="") as f:
        rec = f.read().split("\r\n")
    try:
        head = rec[0].split("|")
        w, h = float(head[4]), float(head[5])
        grid = json.loads(rec[6])
        pts = grid["points"]
        hs = [int(float(v)) for v in rec[7].split(",")]
        if len(pts) != len(hs) or len(hs) < 16:
            raise ValueError
    except (IndexError, KeyError, ValueError):
        raise ValueError("%s: not an Azgaar .map save this reader knows (grid points and heights missing)"
                         % os.path.basename(path))
    exp, coords, title = 2.0, None, None
    if rec[1].startswith("{"):
        s = json.loads(rec[1])
        exp = float(s.get("units", {}).get("height", {}).get("exponent", 2))
        coords = s.get("geography", {}).get("coordinates")
        title = s.get("lore", {}).get("name")
    else:
        s = rec[1].split("|")
        if len(s) > 4 and s[4]:
            exp = float(s[4])
        if len(s) > 20 and s[20]:
            title = s[20]
        coords = json.loads(rec[2]) if rec[2] else None
    try:                                # the save states its distance per pixel
        un, per = (s["units"]["distance"]["unit"], s["units"]["distance"]["scale"]) if isinstance(s, dict) else s[:2]
        kmu = float(per) * DISTANCE_UNITS[un]
    except (KeyError, ValueError, TypeError):
        kmu = 0.0
    fw, fh = frame_size(w, h)
    k = fw / w
    L = Layers(fw, fh, max(8, int(round(fw * FILL_PX / LONG))), max(8, int(round(fh * FILL_PX / LONG))))
    L.title = title
    L.kmu = kmu / k or None
    azgaar_band(L, coords)
    gx, gy = [p[0] * k for p in pts], [p[1] * k for p in pts]
    near = G.Grid(gx, gy, float(grid.get("spacing") or math.sqrt(w * h / len(pts))) * k)
    fid = [int(v) for v in rec[9].split(",")] if rec[9] else None
    kind = {f["i"]: f.get("type") for f in grid.get("features") or [] if isinstance(f, dict)}
    cell = [[0] * L.pw for _ in range(L.ph)]
    for y in range(L.ph):
        for x in range(L.pw):
            hit = near.near((x + 0.5) * fw / L.pw, (y + 0.5) * fh / L.ph, 1)
            cell[y][x] = hit[0][1] if hit else 0
    L.water = [bytearray(1 if hs[c] < 20 else 0 for c in r) for r in cell]
    L.z = [[azgaar_metres(hs[c], exp) for c in r] for r in cell]
    if fid and kind:
        L.lake = [bytearray(1 if hs[c] < 20 and kind.get(fid[c]) == "lake" else 0 for c in r) for r in cell]
    g = re.search(r'<g id="rivers"[^>]*[^/]>(.*?)</g>', rec[5], re.S)
    lines = []
    streams = [r for r in json.loads(rec[32] or "[]") if isinstance(r, dict)] if len(rec) > 32 else []
    called = {r.get("i"): r.get("name") for r in streams}
    for tag in re.findall(r"<path[^>]*>", g.group(1)) if g else ():
        d, i = re.search(r'\bd="([^"]+)"', tag), re.search(r'\bid="river(\d+)"', tag)
        ln = _svg_points(d.group(1)) if d else []
        if len(ln) > 3:
            lines.append(ln)
            name = called.get(int(i.group(1))) if i else None
            if name:
                L.names += [("river", x * k, y * k, name) for x, y in _centre(ln)]
    if lines:
        L.rivers = [[(x * k, y * k) for x, y in _centre(ln)] for ln in lines]
    azgaar_places(L, k, json.loads(rec[15] or "[]"), json.loads(rec[14] or "[]"))
    shapes = {}
    for tag in re.findall(r'<path[^>]*\bid="state\d+"[^>]*>', rec[5]):
        d, i = re.search(r'\bd="([^"]+)"', tag), int(re.search(r'\bid="state(\d+)"', tag).group(1))
        if d and i in L.realm_names:
            shapes[i] = [[(x * k, y * k) for x, y in _svg_points(p)] for p in re.findall(r"M[^M]*", d.group(1))]
    if shapes:
        L.realm = [[0] * L.pw for _ in range(L.ph)]
        for i, rings in sorted(shapes.items()):
            _claim(L.realm, fill_rings([r for r in rings if len(r) > 2], L.pw, L.ph, L.pw / fw, L.ph / fh), i)
    pts = _packed_layers(L, k, rec, grid, hs, s, streams)
    if L.lake is not None and any(map(any, L.lake)):
        import mpw_azgaar
        try:
            told = json.loads(rec[12])
        except (IndexError, ValueError):
            told = []
        mpw_azgaar.lakes(L, k, pts, grid, hs, fid, told, exp, cell)
    if not L.rivers:
        L.notes.append("this save has no drawn river layer, so rivers are computed from the heights unless a later input "
                       "has them; to keep yours, export the rivers as GeoJSON and add that file")
    if L.realm_names and L.realm is None:
        L.notes.append("this save has no drawn states layer; to keep its borders, export the cells as GeoJSON and add that file")
    if coords is None:
        L.notes.append("no latitude in the save")
    return L, (w, h)


def _packed_layers(L, k, rec, grid, hs, settings, streams):
    """Rivers, borders and biomes by packed cell, for the layers the save does not hold as drawings. Gives the places of the cells."""
    import mpw_azgaar
    try:
        ints = lambda i: [int(float(v)) for v in rec[i].split(",")]     # noqa: E731
        state, biome = ints(25), ints(16)
        pts = mpw_azgaar.packed(grid, hs, ints(10), ints(9))
        listed = settings.get("biomes") if isinstance(settings, dict) else None         # three places over the years
        if not listed and rec[3].startswith("["):
            listed = json.loads(rec[3])
        names = [b.get("name") for b in listed] if listed else rec[3].split("|")[2].split(",")
    except (IndexError, KeyError, ValueError, TypeError, AttributeError):
        return None
    if len(pts) != len(state) or len(pts) != len(biome):        # another packing rule: leave it
        L.notes.append("the packed cells of this save could not be placed, so what it says about borders, biomes and rivers is left out")
        return None
    mpw_azgaar.add(L, k, pts, [hs[p[2]] >= 20 for p in pts], streams, state=state, biome=biome, biome_names=names)
    return pts


def _centre(outline):
    """Middle line of a river drawn as a closed outline (down one bank and back up the other)."""
    n = len(outline)
    a, b = outline[0], outline[-1]
    far = max(range(n), key=lambda i: math.hypot(outline[i][0] - a[0], outline[i][1] - a[1]))
    if far >= n - 2 or math.hypot(a[0] - b[0], a[1] - b[1]) > 0.25 * math.hypot(
            outline[far][0] - a[0], outline[far][1] - a[1]):
        return outline                  # an open line, not an outline
    half = n // 2
    return [((outline[i][0] + outline[n - 1 - i][0]) / 2, (outline[i][1] + outline[n - 1 - i][1]) / 2)
            for i in range(half)]


LIST_SIZE = {"capital": 5e5, "city": 3e5, "town": 3e4, "village": 1e3}
DRAWN = FOREST_WORDS | {"hill", "mountain"}     # symbols on the map that have no names


def read_list(path, base):
    """Names read off a picture by eye: a CSV with the columns kind, x, y, name and, if wanted, population. x and y are
    pixels of the first input, from its top left corner."""
    where = os.path.basename(path)
    if base is None or not base.px:
        raise ValueError("%s: a list of places goes after the picture or heightmap it was read from" % where)
    with open(path, encoding="utf-8-sig", newline="") as f:
        rows = list(csv.reader(f))
    head = [c.strip().lower() for c in rows[0]] if rows else []
    if not {"kind", "x", "y", "name"} <= set(head):
        raise ValueError("%s: the first line must name the columns kind,x,y,name (and population, if wanted)" % where)
    L, places, called, drawn = Layers(base.w, base.h, base.pw, base.ph), [], {}, dict(hill=[], mountain=[])
    for n, row in enumerate(rows[1:], 2):
        if not any(c.strip() for c in row):
            continue
        r = dict(zip(head, (c.strip() for c in row)))
        kind, name = r.get("kind", "").lower(), r.get("name", "")
        try:
            x, y, size = float(r["x"]), float(r["y"]), float(r.get("population") or LIST_SIZE.get(kind, 0))
        except (KeyError, ValueError):
            raise ValueError("%s line %d: x, y and population must be numbers" % (where, n))
        if not name and kind not in LIST_SIZE and kind not in DRAWN:
            raise ValueError("%s line %d: no name" % (where, n))
        if not (0 <= x <= base.px[0] and 0 <= y <= base.px[1]):
            raise ValueError("%s line %d: %g,%g lies outside the picture (%d x %d)" % ((where, n, x, y) + base.px))
        fx, fy = x * base.w / base.px[0], y * base.h / base.px[1]
        if kind in LIST_SIZE:
            places.append(dict(x=fx, y=fy, name=name, size=size + (CAPITAL if kind == "capital" else 0)))
        elif kind in REALM_WORDS:
            if base.realm is None:              # no borders on the map: `gen realms` grows them from here
                L.seats.append(dict(x=round(fx, 2), y=round(fy, 2), name=name))
                continue
            i = base.realm[min(base.ph - 1, int(fy * base.ph / base.h))][min(base.pw - 1, int(fx * base.pw / base.w))]
            if not i:
                raise ValueError("%s line %d: %s stands in no realm; put the point inside its borders" % (where, n, name))
            called.setdefault(i, []).append(name)
        elif kind in FOREST_WORDS:
            L.trees.append((round(fx, 2), round(fy, 2)))
        elif kind in DRAWN:
            drawn[kind].append((fx, fy))
        elif kind in NAME_KINDS | {"river", "lake"}:
            L.pointed.append(dict(kind=kind, x=round(fx, 2), y=round(fy, 2), name=name))
        else:
            raise ValueError("%s line %d: kind %r is not one of capital, city, town, village, realm, river, lake, sea, "
                             "ocean, land, range, forest, hill, mountain" % (where, n, kind))
    L.places = places or None
    tops = [(p["x"], p["y"]) for p in L.pointed if p["kind"] == "range"]
    for what, points, reach in (("mount", tops, MARK_POINT), ("mount", drawn["mountain"], MARK_LINE), ("hills", drawn["hill"], MARK_POINT)):
        if not points or base.z is not None:
            continue                            # a range is named where the map shows mountains
        dots = [bytearray(base.pw) for _ in range(base.ph)]
        for x, y in points:
            dots[min(base.ph - 1, int(y * base.ph / base.h))][min(base.pw - 1, int(x * base.pw / base.w))] = 1
        part, had = spread(dots, base.pw, base.ph, reach * base.pw / base.w), getattr(base, what)
        setattr(base, what, part if had is None else [bytearray(a | b for a, b in zip(p, q)) for p, q in zip(had, part)])
    if called:
        first, same = {}, {}
        for i, v in called.items():
            base.realm_names[i] = v[0]
            if first.setdefault(v[0], i) != i:          # one name in two areas: they are one realm
                same[i] = first[v[0]]
            if len(v) > 1:
                L.notes.append("%s fall in one realm, kept as %s: a gap in the border joined them" % (", ".join(v), v[0]))
        if same:
            base.realm = [[same.get(v, v) for v in row] for row in base.realm]
            for i in same:
                del base.realm_names[i]
            L.notes.append("%d areas joined to another of the same name" % len(same))
        bare = len(base.realm_names) - len(first)
        if bare:
            L.notes.append("%d realms have no name in %s and stay numbered" % (bare, where))
    return L


def kind_of(path, opts):
    ext = os.path.splitext(path)[1].lower()
    if ext == ".map":
        return "azgaar"
    if ext == ".json":
        import mpw_azgaar
        if mpw_azgaar.is_export(path):
            return "azgaar"
    if ext in (".geojson", ".json"):
        return "geojson"
    if ext == ".png":
        got = read_grey(path)
        if got and (got[0] == 16 or opts.get("sea_value") is not None):
            return "heightmap"
    if ext in (".png", ".jpg", ".jpeg", ".webp", ".gif", ".tif", ".tiff", ".bmp"):
        return "picture"
    if ext == ".csv":
        return "list"
    raise ValueError("%s: import reads a picture, a greyscale heightmap, GeoJSON, an Azgaar .map or a .csv of places"
                     % os.path.basename(path))


def read_input(path, opts, base=None):
    kind = kind_of(path, opts)
    if kind == "geojson":
        return kind, read_geojson(path, opts, base)[0]
    if kind == "azgaar":
        if path.lower().endswith(".json"):
            import mpw_azgaar
            return kind, mpw_azgaar.read_json(path, opts)[0]
        return kind, read_azgaar(path, opts)[0]
    if kind == "list":
        return kind, read_list(path, base)
    L, (w, h) = (read_heightmap if kind == "heightmap" else read_picture)(path, opts)
    co, units = None, opts.get("units")
    if opts.get("gcps") and base is None:
        fit = R.fit_affine(opts["gcps"], units or "deg")
        co, units = fit["coefficients"], units or "deg"
        L.notes.append("georeference from %d control points, rms %.3g m" % (fit["gcps"], fit["rms_m"]))
    elif os.path.isfile(R.world_file_path(path)):
        co = R.read_world_file(R.world_file_path(path))
    L.px = (w, h)
    if co:
        L.to_frame, L.band, L.kmu = _georef(co, w, h, units)
    return kind, L


# ------------------------------------------------------------------ sampling on the mesh
def mesh_shape(w, h, cells):
    """(cells across, cells down, size of one) of the mesh of a map."""
    sp = math.sqrt(w * h / float(cells))
    nx = max(4, int(round(w / sp)) + 1)
    sp = w / (nx - 1)
    return nx, max(4, int(round(h / sp)) + 1), sp


def make_mesh(seed, w, h, cells):
    """The usual jittered grid, with its border points pinned to the frame so the mesh covers the whole map."""
    nx, ny, sp = mesh_shape(w, h, cells)
    return G.build_mesh(seed, 0.0, 0.0, w, h, sp, shape=(nx, ny))


def bilinear(rows, w, h, fx, fy):
    x, y = min(max(fx - 0.5, 0.0), w - 1.0), min(max(fy - 0.5, 0.0), h - 1.0)
    i, j = min(int(x), max(0, w - 2)), min(int(y), max(0, h - 2))
    u, v = x - i, y - j
    i1, j1 = min(i + 1, w - 1), min(j + 1, h - 1)
    return (rows[j][i] * (1 - u) + rows[j][i1] * u) * (1 - v) + (rows[j1][i] * (1 - u) + rows[j1][i1] * u) * v


def split_lakes(L):
    """Water that touches the map edge, is the largest body or covers 2 percent of the map is sea; the rest lakes."""
    L.lake = [bytearray(L.pw) for _ in range(L.ph)]
    comps = blobs(L.water, L.pw, L.ph, diagonal=False)
    if not comps:
        return
    big = max(len(c) for c in comps)
    for c in comps:
        edge = any(x in (0, L.pw - 1) or y in (0, L.ph - 1) for x, y in c)
        if not edge and len(c) < big and len(c) < LAKE_SHARE * L.pw * L.ph:
            for x, y in c:
                L.lake[y][x] = 1


def _by_trees(trees, sp):
    """A test whether a point stands in the wood of the drawn trees: as near to one as the trees usually are to each other."""
    box = {}
    for x, y in trees:
        box.setdefault((int(x // MARK_TREE), int(y // MARK_TREE)), []).append((x, y))

    def least(x, y):
        a, b = int(x // MARK_TREE), int(y // MARK_TREE)
        return min([(x - u) ** 2 + (y - v) ** 2 for i in (-1, 0, 1) for j in (-1, 0, 1) for u, v in box.get((a + i, b + j), ())
                    if (u, v) != (x, y)] or [MARK_TREE ** 2])
    usual = sorted(least(x, y) for x, y in trees)
    reach = min(MARK_TREE ** 2, max(usual[len(usual) // 2], (0.75 * sp) ** 2)) if usual else -1.0
    return lambda x, y: least(x, y) <= reach or (x, y) in box.get((int(x // MARK_TREE), int(y // MARK_TREE)), ())


def sample(L, M):
    """Per cell: signed distance to the coast (frame units, land positive), lake flag and metres or None."""
    if L.lake is None:
        split_lakes(L)
    pw, ph = L.pw, L.ph
    sx, sy = pw / L.w, ph / L.h
    sea = [bytearray(1 if a and not b else 0 for a, b in zip(r, q)) for r, q in zip(L.water, L.lake)]
    dry = [bytearray(1 - v for v in r) for r in sea]
    to_sea, to_land = chamfer(sea, pw, ph), chamfer(dry, pw, ph)
    # distance is to a pixel centre; the coast runs half a pixel nearer
    sd = [[(a - 0.5 if a > 0 else 0.5 - b) for a, b in zip(r, q)] for r, q in zip(to_sea, to_land)]
    cap = 2.0 * LONG
    out = dict(sd=[], lake=[], z=[] if L.z is not None else None)
    for x, y in zip(M["X"], M["Y"]):
        fx, fy = x * sx, y * sy
        px, py = min(pw - 1, max(0, int(fx))), min(ph - 1, max(0, int(fy)))
        v = max(-cap, min(cap, bilinear(sd, pw, ph, fx, fy) / sx))
        if (v < 0) != bool(sea[py][px]):
            v = -0.01 if sea[py][px] else 0.01
        out["sd"].append(round(v, 3))
        out["lake"].append(1 if L.lake[py][px] else 0)
        if L.z is not None:
            out["z"].append(round(bilinear(L.z, pw, ph, fx, fy), 1))
    if L.mount is not None and L.z is None:
        out["mount"] = [c for c, (x, y) in enumerate(zip(M["X"], M["Y"])) if out["sd"][c] > 0
                        and L.mount[min(ph - 1, max(0, int(y * sy)))][min(pw - 1, max(0, int(x * sx)))]]
    if L.hills is not None and L.z is None:
        high = set(out.get("mount") or ())
        out["hills"] = [c for c, (x, y) in enumerate(zip(M["X"], M["Y"])) if out["sd"][c] > 0 and c not in high
                        and L.hills[min(ph - 1, max(0, int(y * sy)))][min(pw - 1, max(0, int(x * sx)))]]
    if L.realm is not None:
        out["realm"] = [L.realm[min(ph - 1, max(0, int(y * sy)))][min(pw - 1, max(0, int(x * sx)))]
                        if out["sd"][c] > 0 and not out["lake"][c] else 0 for c, (x, y) in enumerate(zip(M["X"], M["Y"]))]
        for c in [c for c, v in enumerate(out["realm"]) if not v and out["sd"][c] > 0 and not out["lake"][c]
                  and any(out["sd"][q] <= 0 for q in M["nb"][c])]:      # shore cells the shapes just miss
            by = sorted(((M["X"][q] - M["X"][c]) ** 2 + (M["Y"][q] - M["Y"][c]) ** 2, out["realm"][q])
                        for q in M["nb"][c] if out["realm"][q])
            if by:
                out["realm"][c] = by[0][1]
    if L.biome is not None:
        out["biome"] = [L.biome[min(ph - 1, max(0, int(y * sy)))][min(pw - 1, max(0, int(x * sx)))] if out["sd"][c] > 0 else -1
                        for c, (x, y) in enumerate(zip(M["X"], M["Y"]))]
    if L.forest is not None or L.trees:
        near = _by_trees(L.trees, M["sp"])
        out["forest"] = [c for c, (x, y) in enumerate(zip(M["X"], M["Y"])) if out["sd"][c] > 0 and (near(x, y) or L.forest is not None
                         and L.forest[min(ph - 1, max(0, int(y * sy)))][min(pw - 1, max(0, int(x * sx)))])]
    # a lake smaller than a cell keeps the nearest land cell, so it is not lost
    grid = None
    for comp in blobs(L.lake, pw, ph, diagonal=False):
        if grid is None:
            grid = G.Grid(M["X"], M["Y"], M["sp"])
            hit = {}
            for c, v in enumerate(out["lake"]):
                if v:
                    hit.setdefault((min(pw - 1, int(M["X"][c] * sx)), min(ph - 1, int(M["Y"][c] * sy))), []).append(c)
        own = sorted(c for p in comp for c in hit.get(p, ()))
        if not own:
            cx, cy = sum(p[0] for p in comp) / len(comp) + 0.5, sum(p[1] for p in comp) / len(comp) + 0.5
            c = grid.near(cx / sx, cy / sy, 1)[0][1]
            if out["sd"][c] > 0:
                out["lake"][c] = 1
        elif len(own) > 1:
            _join(M, out, own, [((x + 0.5) / sx, (y + 0.5) / sy) for x, y in comp])
    return out


def _join(M, out, own, drawn):
    """A drawn lake whose neck is narrower than a cell stays one lake: its parts are joined over at most GAP cells, as near to the
    drawn water as can be. own: its cells; drawn: its pixels."""
    nb, X, Y = M["nb"], M["X"], M["Y"]
    off = {}

    def cost(c):
        if c not in off:
            off[c] = 1.0 + min((X[c] - x) ** 2 + (Y[c] - y) ** 2 for x, y in drawn) / M["sp"] ** 2
        return off[c]
    left = set(own)
    first = [min(left)]
    left.discard(first[0])
    for a in first:
        for q in nb[a]:
            if q in left:
                left.discard(q)
                first.append(q)
    body = set(first)
    while left:
        best = {c: 0.0 for c in body}
        prev, pq, goal = {}, [(0.0, 0, c) for c in sorted(body)], None
        while pq:
            d, k, c = heapq.heappop(pq)
            if d > best[c]:
                continue
            if c in left:
                goal = c
                break
            for q in nb[c]:
                step = 0 if q in left else 1
                if q in body or out["sd"][q] <= 0 or k + step > GAP or out["lake"][q] and q not in left:
                    continue
                v = d + (cost(q) if step else 0.0)
                if v < best.get(q, 1e9):
                    best[q], prev[q] = v, c
                    heapq.heappush(pq, (v, k + step, q))
        if goal is None:                # too far apart: this part goes its own way
            goal = min(left)
        c = goal
        while c in prev:
            c = prev[c]
            if c not in body:
                out["lake"][c] = 1
                body.add(c)
        part = [goal]
        left.discard(goal)
        for a in part:
            for q in nb[a]:
                if q in left:
                    left.discard(q)
                    part.append(q)
        body.update(part)


def base_heights(seed, M, data):
    """Height units per cell. With metres, those; without, a first guess: land rises with distance from the
    coast plus noise. `estimate_heights` replaces the land part. The coast always follows the drawn one."""
    H = []
    for c, d in enumerate(data["sd"]):
        x, y = M["X"][c], M["Y"][c]
        if data["z"] is not None:
            z = data["z"][c]
            h = z / G.ELEV_LAND if z >= 0 else z / G.ELEV_SEA
        else:
            calm = min(1.0, abs(d) / 60.0)
            n = G.fbm(seed + 90, x, y, 0.006, 4)
            h = (0.3 * (1 - math.exp(-d / 215.0)) + 0.16 * n * calm) if d > 0 \
                else -(0.4 * (1 - math.exp(d / 285.0)) + 0.1 * abs(n) * calm)
        if d > 0:
            h = max(h, 1e-4)
        else:
            h = min(h, -1e-4)
        H.append(h)
    return H


def estimate_heights(seed, M, H0, data, band=None):
    """Land heights guessed from the coast, the drawn rivers and the mountain marks (H0 gives sea and first guess). band: the latitudes of
    a map of the whole globe, where a step to the east is shorter on the ground the nearer it lies to a pole.

    Every land cell drains to a drawn river or the coast by the shortest way; the ground then climbs upstream at
    a slope k * area ** -CONCAVE, the usual river profile, with a larger k inside a mountain mark and, on a map with hill symbols, a middle one on them."""
    X, Y, nb = M["X"], M["Y"], M["nb"]
    n, km = len(X), data.get("kmu") or 1.0
    ocean = [h < 0 for h in H0]
    down, _, outlets, _ = fit_water(M, H0[:], data["rivers"], data["lake"])
    much = [max(0.0, math.cos(math.radians(band[0] + (band[1] - band[0]) * y / data["frame"][1]))) for y in Y] if band else [1.0] * n
    dist = lambda a, b: math.hypot((X[a] - X[b]) * 0.5 * (much[a] + much[b]), Y[a] - Y[b])      # noqa: E731
    pq = [(0.0, c, t) for c, t in down.items()]
    for c in range(n):
        wet = [q for q in nb[c] if ocean[q]] if not ocean[c] and c not in down else ()
        if wet:
            q = min(wet, key=lambda q: (dist(q, c), q))
            pq.append((dist(q, c), c, q))
    heapq.heapify(pq)
    rcv, order = [-1] * n, []
    done = [False] * n
    while len(order) < n:
        if not pq:                      # land with no coast and no river in reach: it drains off the map edge
            left = [c for c in range(n) if not done[c] and not ocean[c]]
            if not left:
                break
            edge = [c for c in left if M["border"][c]]
            pq = [(0.0, c, -1) for c in edge or left[:1]]
        d, c, t = heapq.heappop(pq)
        if done[c]:
            continue
        done[c] = True
        rcv[c] = t
        order.append(c)
        for q in nb[c]:
            if not ocean[q] and not done[q] and q not in down:   # uneven steps keep the side valleys from being straight
                heapq.heappush(pq, (d + dist(c, q) * (0.6 + 0.8 * G.u01(seed, 77, q)), q, c))
    # downstream first (a river cell can be popped before the cell it runs to)
    kids = [[] for _ in range(n)]
    todo = []
    for c in order:
        (todo if rcv[c] < 0 or ocean[rcv[c]] else kids[rcv[c]]).append(c)
    for c in todo:
        todo += kids[c]
    area = [(M["sp"] * km) ** 2 * max(0.2, v) for v in much]
    for c in reversed(todo):
        if rcv[c] >= 0 and not ocean[rcv[c]]:
            area[rcv[c]] += area[c]
    marks, hills = set(data.get("mount") or ()), set(data.get("hills") or ())
    off = STEEP[0] if len(marks) < SPARSE * len(todo) else STEEP[1]
    z, out = [0.0] * n, H0[:]
    for c in todo:
        t = rcv[c]
        k = STEEP[2] if c in marks else HILLY[0] if c in hills else HILLY[1] if hills else off
        if not data["lake"][c]:
            z[c] = k * area[c] ** -CONCAVE * (dist(c, t) if t >= 0 else M["sp"]) * km
        if t >= 0:
            z[c] += z[t]
        out[c] = max(1e-4, TOP_M * (1.0 - math.exp(-z[c] / TOP_M)) / G.ELEV_LAND)
    if band:                            # near a pole the cells are narrow: no more detail from west to east than from north to south
        nx, wide = M["nx"], out[:]
        for c in range(n):
            reach = min(M["nx"] // 2, int(round(0.5 / max(1e-6, much[c]) - 0.5))) if not ocean[c] else 0
            some = [wide[c]]
            for way in (-1, 1) if reach else ():
                for k in range(1, reach + 1):
                    q = c - c % nx + (c % nx + way * k) % nx        # the map goes on at its other side
                    if ocean[q]:
                        break
                    some.append(wide[q])
            out[c] = sum(some) / len(some)
    return out


# ------------------------------------------------------------------ rivers and lakes on the mesh
def _line_cells(line, grid, X, Y, nb, sp):
    """Cells under a polyline, each a neighbour of the next."""
    seq = []
    for (ax, ay), (bx, by) in zip(line, line[1:]):
        k = max(1, int(math.hypot(bx - ax, by - ay) / (0.35 * sp)) + 1)
        for i in range(k + 1):
            hit = grid.near(ax + (bx - ax) * i / k, ay + (by - ay) * i / k, 1)
            if hit and (not seq or seq[-1] != hit[0][1]):
                c = hit[0][1]
                while len(seq) >= 2 and c in nb[seq[-2]]:     # cut the corner over a cell the line only grazed
                    seq.pop()
                if seq[-1:] != [c]:
                    seq.append(c)
    out = seq[:1]
    for b in seq[1:]:
        a = out[-1]
        guard = 0
        while a != b and b not in nb[a] and guard < 8:
            a = min(nb[a], key=lambda q: ((X[q] - X[b]) ** 2 + (Y[q] - Y[b]) ** 2, q))
            out.append(a)
            guard += 1
        if a != b and b in nb[a]:
            out.append(b)
    return out


def fit_water(M, H, lines, lake_flag, hold=True, lift=False):
    """Fit drawn rivers and lakes to the heights. Changes H in place. hold: a lake floor lies under every rim cell,
    also under a second river along the shore (import-1 folders were built without). lift: rivers beside a lake on low ground
    are lifted until it is deep enough to be one, and so is all that runs into it (since import-3).

    Returns (down: river cell -> next cell, river cells, outlets, report)."""
    X, Y, nb, sp, border = M["X"], M["Y"], M["nb"], M["sp"], M["border"]
    n = len(X)
    ocean = [h < 0 for h in H]
    lake = [bool(f) and not ocean[c] for c, f in enumerate(lake_flag)]
    grid = G.Grid(X, Y, sp)
    link, ends = {}, set()
    for ln in lines or []:
        cs = _line_cells(ln, grid, X, Y, nb, sp)
        # a stretch through the sea is not a river
        run = []
        for c in cs + [None]:
            if c is None or ocean[c]:
                if run:
                    ends.update((run[0], run[-1]))
                    for a in run:
                        link.setdefault(a, set())
                    for a, b in zip(run, run[1:]):
                        link[a].add(b)
                        link[b].add(a)
                run = []
            else:
                run.append(c)
    drawn = {c for c in link if not lake[c]}
    for c in list(link):                 # a lake a river touches is crossed whole
        if lake[c]:
            todo = [c]
            while todo:
                a = todo.pop()
                for q in nb[a]:
                    if lake[q] and q not in link.get(a, ()):
                        fresh = q not in link
                        link.setdefault(a, set()).add(q)
                        link.setdefault(q, set()).add(a)
                        if fresh:
                            todo.append(q)
    down, order, outlets = {}, [], set()
    level = {}

    def grow(seeds):
        pq = [(0.0, c, t) for c, t in seeds]
        heapq.heapify(pq)
        while pq:
            d, c, t = heapq.heappop(pq)
            if c in down:
                continue
            down[c] = t
            order.append(c)
            for q in link[c]:
                if q not in down:
                    heapq.heappush(pq, (d + math.hypot(X[c] - X[q], Y[c] - Y[q]), q, c))

    def sea_next(c):
        wet = [q for q in nb[c] if ocean[q]]
        return min(wet, key=lambda q: (H[q], q)) if wet else None
    seeds = []
    for c in sorted(ends & drawn):
        t = sea_next(c)
        if t is not None:
            seeds.append((c, t))
        elif border[c] and len(link[c]) <= 1:
            seeds.append((c, -1))
            outlets.add(c)
    grow(seeds)
    # what is left does not reach the sea as drawn: bridge a short gap, else follow the ground
    bridged = extended = 0
    if len(down) < len(link):
        F, up = G.priority_flood(H, nb, ocean, outlets=[c for c in range(n) if border[c] and not ocean[c]]
                                 if not any(ocean) else ())
        while len(down) < len(link):
            s = min(c for c in link if c not in down)
            comp, seen = [s], {s}
            for a in comp:
                for q in sorted(link[a]):
                    if q not in seen:
                        seen.add(q)
                        comp.append(q)
            prev, ring, goal = {c: None for c in comp}, comp, None
            for _ in range(GAP):
                nxt = []
                for a in ring:
                    for q in sorted(nb[a]):
                        if q in prev:
                            continue
                        prev[q] = a
                        nxt.append(q)
                        if goal is None and (ocean[q] or q in down):
                            goal = q
                if goal is not None:
                    break
                ring = nxt
            if goal is not None:
                bridged += 1
                path, c = [goal], prev[goal]
                while c is not None:
                    path.append(c)
                    c = prev[c]
                path.reverse()           # from the drawn river to the water
            else:
                extended += 1
                path = [min(comp, key=lambda c: (F[c], c))]
                while not ocean[path[-1]] and path[-1] not in down and up[path[-1]] >= 0:
                    path.append(up[path[-1]])
            t = path[-1]
            last = len(path) - 1
            if ocean[t] or t in down:
                last -= 1
            else:
                outlets.add(t)
            for a in path[:last + 1]:
                link.setdefault(a, set())
            for a, b in zip(path[:last + 1], path[1:last + 1]):
                link[a].add(b)
                link[b].add(a)
            grow([(path[last], t if t != path[last] else -1)])
    river = set(down)
    # lower each bed until it runs downhill, then keep every step at least STEP
    bed = {c: H[c] for c in down}
    for c in reversed(order):
        t = down[c]
        if t in bed:
            bed[t] = min(bed[t], bed[c] - STEP)
    cut, worst = 0, 0.0
    for c in order:
        t = down[c]
        level[c] = max(bed[c], (level[t] + STEP) if t in level else 1e-4)
        if not lake[c]:
            if H[c] - level[c] > 1e-3:
                cut += 1
                worst = max(worst, H[c] - level[c])
            H[c] = level[c]
    # drawn lakes: a hollow whose lowest rim is the drawn outlet, or the lowest land around it
    seen = set()
    lakes = 0
    shores = []                         # (cells, surface, land around it)
    for s in range(n):
        if not lake[s] or s in seen:
            continue
        comp = [s]
        seen.add(s)
        for a in comp:
            for q in nb[a]:
                if lake[q] and q not in seen:
                    seen.add(q)
                    comp.append(q)
        rim = sorted({q for a in comp for q in nb[a] if not lake[q]})
        top = 1e-4                       # stays when the rim is all sea at this cell size
        shut = []
        wet = [q for q in rim if ocean[q]] if hold else []
        if wet and len(wet) <= max(2, 0.1 * len(rim)):
            # the strip of land between this lake and the sea is thinner than a cell: make it land again
            cells = set(comp)
            if lift:                     # the river out of the lake may end in that very cell
                cells.update(down[a] for a in comp if down.get(a) in rim)
            for q in wet:
                feeds = [a for a, t in down.items() if t == q]
                sea = [t for t in nb[q] if ocean[t] and t not in wet]
                if any(a not in cells for a in feeds) or feeds and not sea:
                    continue             # another river ends here
                ocean[q] = False
                if feeds:                # the river out of the lake crosses the strip
                    H[q] = G.LAKE_MIN * 1.5
                    down[q] = min(sea, key=lambda t: (H[t], t))
                    river.add(q)
                else:
                    shut.append(q)
        outs = [down[a] for a in comp if a in down and down[a] in rim]
        inside = set(comp)
        flow_in = {q for q in rim if down.get(q) in inside}
        lakes += 1
        dry = [q for q in rim if not ocean[q]]
        if lift:
            for q in dry:
                if q in river:
                    H[q] = max(H[q], G.LAKE_MIN * (1.5 if q in wet else 2))
        if outs:
            top = max(H[q] for q in outs)
            for q in dry:
                if q not in river:
                    H[q] = max(H[q], top + 4 * STEP)
        elif dry:
            free = [q for q in dry if q not in flow_in] or dry
            top = min(H[q] for q in free)
        if hold and dry:
            top = min([top] + [H[q] for q in dry if q not in flow_in or q in outs])
            for q in shut:
                H[q] = max(top, G.LAKE_MIN * 2) + 4 * STEP
        for a in comp:
            H[a] = max(1e-7, top - LAKE_DEPTH) if top > LAKE_DEPTH else 1e-7
        if top <= LAKE_DEPTH:            # low ground: lift the rim so the hollow is deep enough to be a lake
            for q in dry:
                if q not in river:
                    H[q] = max(H[q], G.LAKE_MIN * 2)
        shores.append((inside, top, dry))
    if lift and shores:                 # rivers into a lake end above its water, and so does everything up them
        of = {a: i for i, (cells, _, _) in enumerate(shores) for a in cells}
        full = [top for _, top, _ in shores]
        for c in order:
            t = down[c]
            if t < 0 or ocean[t]:
                continue
            if c in of:
                if of.get(t) != of[c]:
                    full[of[c]] = max(full[of[c]], H[t])
            else:
                H[c] = max(H[c], (full[of[t]] if t in of else H[t]) + STEP)
        for (_, was, dry), top in zip(shores, full):
            for q in dry if top > was else ():
                if q not in river and q not in of:
                    H[q] = max(H[q], top + 4 * STEP)
    return down, river, outlets, dict(cells=len(drawn), bridged=bridged, extended=extended, lowered=cut,
                                      deepest_cut_m=round(worst * G.ELEV_LAND, 1), lakes=lakes)


def edge_outlets(M, H, ocean, extra=()):
    """Land on the map edge drains off the map at each low point along it."""
    nb, border = M["nb"], M["border"]
    out = set(extra)
    for c in range(len(H)):
        if border[c] and not ocean[c] and c not in out:
            if all(not ocean[q] and (H[q], q) > (H[c], c) for q in nb[c]):
                out.add(c)
    return out


def _name_cells(M, L):
    """Imported names tied to mesh cells: [kind, cell, name], each once."""
    grid = G.Grid(M["X"], M["Y"], M["sp"])
    out, seen = [], set()
    for kind, x, y, name in L.names:
        hit = grid.near(x, y, 1) if 0 <= x <= L.w and 0 <= y <= L.h else None
        if hit and (kind, hit[0][1], name) not in seen:
            seen.add((kind, hit[0][1], name))
            out.append([kind, hit[0][1], name])
    return out


def place_cells(M, places, ok, limit):
    """Imported settlements on dry cells, largest first: (sets for human_world, how many were left out)."""
    grid = G.Grid(M["X"], M["Y"], M["sp"])
    taken, names, out = set(), set(), []
    order = sorted(range(len(places)), key=lambda i: (-places[i]["size"], i))
    for i in order:
        p = places[i]
        hit = [c for d, c in grid.near(p["x"], p["y"], 12) if ok[c] and c not in taken
               and d <= (2.5 * M["sp"]) ** 2]
        if not hit or len(out) >= limit:
            continue
        name, k = p["name"], 2
        while name and name.lower() in names:
            name = "%s %d" % (p["name"], k)
            k += 1
        names.add(name.lower())
        taken.add(hit[0])
        out.append(dict(cell=hit[0], name=name))
    return out, len(places) - len(out)


# ------------------------------------------------------------------ build
def build(data, out, version, language=None, keep=None):
    """Write the recipe folder from an import.json dict. Same dict, same bytes. keep: as in gen_world."""
    import mpw_names
    G._LAT.clear()
    seed, p = data["seed"], data["params"]
    w, h = data["frame"]
    M = make_mesh(seed, w, h, p["cells"])
    n = len(M["X"])
    kmu = data.get("kmu")
    if kmu:
        M["kmu"] = kmu
    if len(data["sd"]) != n:
        raise ValueError("import.json holds %d cells, the mesh has %d" % (len(data["sd"]), n))
    H = base_heights(seed, M, data)
    if data["z"] is None and data["version"] != "import-1":
        band = (p["lat_top"], p["lat_bottom"])
        H = estimate_heights(seed, M, H, data, band if data["version"] == "import-4" and mpw_globe.whole(data["frame"], band) else None)
    drawn_lakes = data["layers"]["lakes"] == "imported"
    since3 = data["version"].startswith("import-") and data["version"] not in ("import-1", "import-2")
    down, river, outl, rep = fit_water(M, H, data["rivers"], data["lake"], data["version"] != "import-1", since3)
    ocean = [v < 0 for v in H]
    outl = edge_outlets(M, H, ocean, outl)
    if drawn_lakes or data["z"] is None:     # the only hollows wanted are the drawn lakes
        F, _ = G.priority_flood(H, M["nb"], ocean, outlets=outl)
        H = [H[c] if data["lake"][c] or ocean[c] else F[c] for c in range(n)]
    thr = max(20, n // 400)
    hyd = G.hydrology(H, M["nb"], thr, outlets=outl, forced=down, open_edge=True)
    if data["rivers"]:
        flag = [False] * n
        for c in sorted(river):
            while c >= 0 and not ocean[c] and not flag[c]:
                flag[c] = True
                c = hyd["rcv"][c]
        hyd["river"] = flag
    top, bottom = p["lat_top"], p["lat_bottom"]
    # the recipe states latitude over a full 1000-unit square; a wide map covers part of it
    low = top + (bottom - top) * LONG / h
    ex = {}
    climate = dict(G.CLIMATE_DEFAULT)
    temp, prec, biome = G.climate(seed, M, H, hyd, top, low, climate, extra=ex)
    drawn_biomes(data, biome, ocean, hyd["lake"], temp, prec)
    lang = language or mpw_names.make_language(seed)
    recipe = dict(kind="world", seed=seed, generator=data["version"], tool="mapwright", tool_version=version,
                  title=data["title"],
                  params=dict(cells=p["cells"], cells_actual=n, spacing_km=M["sp"], plates=p["plates"],
                              erosion_steps=0, lat_top=top, lat_bottom=low, river_threshold=thr,
                              raster_px=p["raster_px"], eps_flood=G.EPS_FLOOD, lake_min=G.LAKE_MIN,
                              climate=climate),
                  projection=dict(kind="local", units="m", axes="x east, y north",
                                  extent_m=[0, round((LONG - h) * 1000.0, 2), round(w * 1000.0, 2), LONG * 1000.0],
                                  latitude="linear in y: %g at the north edge, %g at the south edge" % (top, bottom)),
                  heights=dict(file="heights.png", value="metres + %d" % G.PNG_OFFSET,
                               land_m_per_unit=G.ELEV_LAND, sea_m_per_unit=G.ELEV_SEA),
                  extent=[0, 0, w, h], parent=None, deltas=[], language=lang)
    if kmu:
        recipe["params"].update(km_per_unit=kmu, max_places=p["max_places"])
        recipe["projection"].update(units="1/1000 map unit", scale="one map unit is %.6g km" % kmu)
    recipe["import"] = dict(file="import.json", sources=data["sources"], layers=data["layers"], rivers=rep)
    if data.get("drift"):
        recipe["drift"] = data["drift"]
    fixed = None
    if data.get("biome") or data.get("forest"):
        recipe["params"]["biomes"] = "drawn"
    if data["places"]:
        ok = [not ocean[c] and hyd["lake"][c] < 0 for c in range(n)]
        fixed, left = place_cells(M, data["places"], ok, p["max_places"])
        recipe["import"]["places_left_out"] = left
        if any(not q["name"] for q in fixed):           # a dot that nobody named
            namer = mpw_names.Namer(lang, [q["name"] for q in fixed if q["name"]])
            for q in fixed:
                q["name"] = q["name"] or namer.name("settlement", (seed, q["cell"]))
    if keep is not None:
        keep.update(M=M, H=H, hyd=hyd, thr=thr, forced=down, outlets=outl, open_edge=True, drawn=bool(data["rivers"]),
                    window=(0.0, 0.0, w, h))
    info = G.write_folder(out, recipe, M, H, hyd, temp, prec, biome, (0.0, 0.0, w, h), p["raster_px"],
                          trange=ex.get("trange"), places=fixed,
                          given=[dict(kind=k, cell=c, name=v, votes=since3) for k, c, v in data["names"]] + data.get("pointed", []))
    if data["sources"] or not data.get("drift"):
        G.dump(os.path.join(out, "sources.json"), {"files": data["sources"], "note": "imported; the licence of the "
                                                   "source map applies"})
    G.dump(os.path.join(out, "import.json"), data)
    return dict(out=out, cells=n, land_fraction=round(sum(1 for o in ocean if not o) / float(n), 3), fit=rep,
                places_left_out=recipe["import"].get("places_left_out", 0), **info)


def drawn_biomes(data, biome, ocean, lake, temp, prec):
    """Put the biomes of the picture over the computed ones, on dry land. Where the picture draws trees there is forest, of the
    kind that fits the climate, and where it draws none the land is open, unless its colours say otherwise."""
    for c, v in enumerate(data.get("biome") or ()):
        if v >= 0 and not ocean[c] and lake[c] < 0:
            biome[c] = v
    if data.get("forest"):
        wood = set(data["forest"])
        for c in range(len(biome)):
            if not ocean[c] and lake[c] < 0 and (c in wood) != (biome[c] in G.FORESTS) and (c in wood or not data.get("biome")):
                biome[c] = G.BIOME_ID[G.wooded(temp[c], prec[c]) if c in wood else G.open_land(temp[c], prec[c])]


def rebuild(d, tmp, language=None, keep=None):
    """The folder again from its own import.json (for check and for renaming)."""
    rc = G.load(d, "recipe.json")
    return build(G.load(d, "import.json"), tmp, rc["tool_version"], language or rc.get("language"), keep)


def _band(top, bottom, span):
    """Latitudes (top, bottom) when the source has none: 60 to 0, or as many degrees as the stated size covers."""
    if not span or span >= 180:
        return (90.0, -90.0) if span else (60.0, 0.0)
    if top is None and bottom is None:
        top = min(90.0, 40.0 + span / 2)
    if top is not None:
        return top, max(-90.0, round(top - span, 4))
    return min(90.0, round(bottom + span, 4)), bottom


def run_import(paths, out, seed=1, cells=16000, lat_top=None, lat_bottom=None, raster_px=512, version="0",
               title=None, plates=12, max_places=MAX_PLACES, km=None, **opts):
    t0 = time.perf_counter()
    if not 100 <= cells <= 400000:
        raise ValueError("--cells wants 100 to 400000")
    base, src, notes = None, [], []
    where = {}
    for path in paths:
        kind, L = read_input(path, opts, base)
        with open(path, "rb") as f:
            src.append(dict(file=os.path.basename(path), kind=kind, sha256=hashlib.sha256(f.read()).hexdigest()))
        notes += L.notes
        if base is None:
            base = L
            found = L.found
            where = {k: k for k in ("water", "z", "mount", "realm", "rivers", "places") if getattr(L, k) is not None}
            continue
        if abs(L.w / L.h - base.w / base.h) > 0.02 * base.w / base.h:
            raise ValueError("%s has another shape than %s; crop both to the same frame"
                             % (os.path.basename(path), os.path.basename(paths[0])))
        if found and L.mount is not None and not L.found:       # marks that were given beat marks that were found
            base.mount, found = None, 0
        for k in [k for k in sorted(base.rough) if getattr(L, k) is not None]:
            base.rough.discard(k)
            setattr(base, k, None)
            if k == "realm":
                base.realm_names = {}
            else:
                base.names = [q for q in base.names if q[0] != "river"]
        base.realm_names = {**L.realm_names, **base.realm_names} if base.realm is None else base.realm_names
        for k in ("water", "z", "mount", "hills", "realm", "forest", "rivers", "places"):
            if getattr(base, k) is None and getattr(L, k) is not None:
                if k in ("water", "z", "mount", "hills", "realm", "forest") and (L.pw, L.ph) != (base.pw, base.ph):
                    rows = getattr(L, k)
                    setattr(base, k, [[rows[min(L.ph - 1, (2 * y + 1) * L.ph // (2 * base.ph))]
                                       [min(L.pw - 1, (2 * x + 1) * L.pw // (2 * base.pw))]
                                       for x in range(base.pw)] for y in range(base.ph)])
                else:
                    setattr(base, k, getattr(L, k))
                where[k] = k
        base.arcs = base.arcs or L.arcs
        base.trees += L.trees
        base.by_example |= L.by_example if L.places is None else L.by_example - {"settlements"}
        base.names += L.names
        base.pointed += L.pointed
        base.seats += L.seats
        if L.lake is not None and any(map(any, L.lake)):
            # lakes from a later input lie on what the first one shows as land
            if base.lake is None:
                split_lakes(base)
            if not any(map(any, base.lake)):
                for y in range(base.ph):
                    row = L.lake[min(L.ph - 1, (2 * y + 1) * L.ph // (2 * base.ph))]
                    for x in range(base.pw):
                        if row[min(L.pw - 1, (2 * x + 1) * L.pw // (2 * base.pw))] and not base.water[y][x]:
                            base.water[y][x] = base.lake[y][x] = 1
    if base.water is None:
        raise ValueError("the first input holds no coast")
    from_z = src[0]["kind"] == "heightmap"
    size, kept = (base.w, base.h), (round(base.w, 6), round(base.h, 6))      # import.json keeps the second, which can give another count of rows
    M = make_mesh(seed, *(size if mesh_shape(*size, cells)[:2] == mesh_shape(*kept, cells)[:2] else kept), cells)
    s = sample(base, M)
    if not any(v > 0 for v in s["sd"]):
        raise ValueError("no land on the map at this cell size")
    if km is not None and not 1 <= km <= 41000:
        raise ValueError("--km wants the width of the map in km, 1 to 41000")
    kmu = km / base.w if km else base.kmu
    band = "stated"
    if not base.places:
        base.by_example.discard("settlements")
    if lat_top is None or lat_bottom is None:
        band = "imported" if base.band else "filled in"
        dt, db = base.band or _band(lat_top, lat_bottom, kmu and base.h * kmu / KM_DEG)
        if kmu and not base.band:
            notes.append("latitudes %.1f to %.1f follow from the scale; --lat-top moves them" % (dt, db))
        lat_top, lat_bottom = dt if lat_top is None else lat_top, db if lat_bottom is None else lat_bottom
    if not (-90 <= lat_bottom <= 90 and -90 <= lat_top <= 90) or lat_top == lat_bottom:
        raise ValueError("latitudes run from 90 to -90 and must differ")
    lakes = any(s["lake"])
    layers = dict(coast="imported", heights="estimated" if s["z"] is None else "read from the picture"
                  if opts.get("height_colours") else "estimated from the shading" if opts.get("shaded_relief") else "imported",
                  lakes="imported" if lakes else "computed" if s["z"] is not None else "none",
                  rivers="imported" if base.rivers else "computed",
                  names="imported" if base.names or base.pointed else "computed",
                  settlements="found by example" if "settlements" in base.by_example else "imported" if base.places else "computed", latitude=band,
                  climate="computed", biomes="computed", roads="computed", plates="filled in",
                  scale="stated" if km else "imported" if kmu else "filled in")
    rnd = lambda ln: [[round(x, 2), round(y, 2)] for x, y in ln]   # noqa: E731
    data = dict(version=IMPORT_VERSION, seed=seed, title=title or base.title or os.path.splitext(
                os.path.basename(paths[0]))[0], frame=[round(base.w, 6), round(base.h, 6)],
                params=dict(cells=cells, plates=plates, lat_top=lat_top, lat_bottom=lat_bottom, raster_px=raster_px,
                            max_places=max_places),
                sources=src, layers=layers, sd=s["sd"], lake=s["lake"], z=s["z"],
                rivers=[rnd(ln) for ln in base.rivers or []], names=_name_cells(M, base),
                places=[dict(x=round(p["x"], 2), y=round(p["y"], 2), name=p["name"], size=p["size"])
                        for p in base.places or [] if 0 <= p["x"] <= base.w and 0 <= p["y"] <= base.h])
    bare = sum(1 for q in data["places"] if not q["name"])
    if bare:
        notes.append("%d towns on the map have no name in the list and got a new one" % bare if "settlements" not in base.by_example else
                     "%d towns got new names; `read PICTURE --towns LIST.csv --like ...` lists them with close-ups to read their names from" % bare)
    if base.pointed:
        data["pointed"] = base.pointed
    if base.seats and not base.realm:
        data["seats"], layers["borders"] = base.seats, "grown from the names"
        notes.append("%d realms by name and no borders; `gen realms --parent %s` grows them from their names"
                     % (len({p["name"] for p in base.seats}), out))
    if s.get("mount"):
        data["mount"] = s["mount"]
        layers["mountains"] = "found by shape" if found else "found by example" if "mountains" in base.by_example else "imported"
        if found:
            notes.append("%d mountain symbols found by their shape, used to estimate the heights "
                         "(--no-find-mountains leaves them out)" % found)
    if s.get("hills"):
        data["hills"], layers["hills"] = s["hills"], "found by example" if "hills" in base.by_example else "found by shape" if base.arcs else "imported"
        if layers["hills"] == "found by shape":
            notes.append("%d hill symbols found by their shape, used to estimate the heights (--no-find-mountains leaves them out)"
                         % base.arcs)
    if any(s.get("realm") or ()):
        ids = sorted(set(s["realm"]) - {0})
        data["realms"] = [base.realm_names.get(i) or "Realm %d" % i for i in ids]
        data["realm"] = [ids.index(v) if v else -1 for v in s["realm"]]
        layers["borders"] = "read from the picture" if opts.get("border_colour") else "imported"
        notes.append("%d realms with their borders kept; `gen realms --parent %s` draws them" % (len(ids), out))
    if s.get("biome"):
        data["biome"], layers["biomes"] = s["biome"], "read from the picture" if opts.get("biome_colours") else "imported"
    if s.get("forest"):
        data["forest"] = s["forest"]
        layers["forests"] = "found by example" if "forests" in base.by_example else "imported"
        notes.append("%.0f%% of the land is forest, %s; its kind follows the climate" % (
            100.0 * len(s["forest"]) / max(1, sum(1 for v, q in zip(s["sd"], s["lake"]) if v > 0 and not q)),
            "where the map draws trees" if base.trees else "as outlined"))
    if kmu:
        data["kmu"] = round(kmu, 9)
    r = build(data, out, version)
    if base.pointed:
        used = {e["name"] for e in G.load(out, "names.json")["names"]}
        lost = [p["name"] for p in base.pointed if p["name"] not in used]
        if lost:
            notes.append("no feature of their kind near these names: %s" % ", ".join(lost))
    r.update(km=round(base.w * (kmu or 1.0), 1), layers=layers, notes=notes, from_heights=from_z, seconds=round(time.perf_counter() - t0, 2))
    return r
