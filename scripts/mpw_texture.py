"""Hills, mountains and trees drawn over a map picture (wishlist W8). Standard library only.

The areas come from the user: a colour in the picture, a pixel box, or outlines such as `trace` writes. The symbols
are the ones of the fantasy style (mpw_render.relief_symbols), fed with a grid of points instead of a recipe's mesh.
"""
import base64
import json
import math
import os

import mpw_gen as G
import mpw_import as I
import mpw_read as R
import mpw_render as D

KINDS = ("mountains", "hills", "forest")
WORK_PX = 1000          # working raster, long side
STEP = 6.0              # spacing of candidate points, map px at symbol size 1
LEAST = 30              # an area smaller than this many working pixels is a speck
COVERED = 0.05          # share of a symbol's box that may be ink or water
HILL, PEAK = 0.4, 0.6   # grid heights that make a point a hill or a mountain


class Area:
    """What relief_symbols needs to know when there is no recipe: levels, symbol size, and where symbols may stand."""

    def __init__(self, k, top, ok, paper):
        self.k, self.t_h, self.t_m, self.t_top, self.ok, self.paper = k, HILL, PEAK, top, ok, paper


def _mask(src, img, w0, h0, k, tol, to_px):
    """One --mountains, --hills or --forest source as a mask on the working raster."""
    w, h = img.w, img.h
    if src.startswith("#"):
        m = R.clean_mask(R.make_mask(img, colour=R.parse_hex(src), tol=tol))
        for comp in I.blobs(m, w, h):
            if len(comp) < LEAST:
                for x, y in comp:
                    m[y][x] = 0
        if not any(map(any, m)):
            raise ValueError("no area of colour %s in the picture (--tol widens the match)" % src)
        return m
    parts = src.split(",")
    if len(parts) == 4:
        try:
            x0, y0, x1, y1 = map(float, parts)
        except ValueError:
            raise ValueError("%s: a box wants x0,y0,x1,y1 in pixels" % src)
        if not (0 <= x0 < x1 <= w0 and 0 <= y0 < y1 <= h0):
            raise ValueError("box %s lies outside the %d x %d picture" % (src, w0, h0))
        rings = [[(x0, y0), (x1, y0), (x1, y1), (x0, y1)]]
        return I.fill_rings(rings, w, h, 1.0 / k, 1.0 / k)
    if not os.path.isfile(src):
        raise ValueError("%s: want a colour #rrggbb, a box x0,y0,x1,y1 or a GeoJSON file" % src)
    with open(src, encoding="utf-8-sig") as f:
        d = json.load(f)
    size = d.get("mapwright") or {}
    if size.get("coordinates", "pixel") != "pixel" and to_px is None:
        raise ValueError("%s is in map coordinates and the picture has no world file to place it" % os.path.basename(src))
    if size.get("coordinates") == "pixel":
        fx, fy = w0 / float(size["width"]), h0 / float(size["height"])     # traced from a copy of another size
        to_px = lambda x, y: (x * fx, y * fy)       # noqa: E731
    m = [bytearray(w) for _ in range(h)]
    for f in d.get("features", [d]):
        for poly in I._parts(f.get("geometry") or {}, "Polygon"):
            part = I.fill_rings([[to_px(p[0], p[1]) if to_px else (p[0], p[1]) for p in r] for r in poly], w, h,
                                1.0 / k, 1.0 / k)
            m = [bytearray(a | b for a, b in zip(p, q)) for p, q in zip(m, part)]
    if not any(map(any, m)):
        raise ValueError("%s: no polygon lies on the picture" % os.path.basename(src))
    return m


def _sheet(path, w0, h0, layer, lines):
    """The picture, or a clear ground, with SVG lines over it."""
    Hs = h0 * D.W / w0
    o = ['<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="%d" height="%d" '
         'viewBox="0 0 %g %s">' % (w0, h0, D.W, repr(round(Hs, 4)))]
    if not layer:
        with open(path, "rb") as fh:
            raw = fh.read()
        mime = "image/png" if raw[:4] == b"\x89PNG" else "image/jpeg" if raw[:2] == b"\xff\xd8" else \
            "image/webp" if raw[8:12] == b"WEBP" else "image/gif" if raw[:3] == b"GIF" else None
        if mime is None:
            raise ValueError("%s: save the picture as PNG, JPEG or WebP first" % os.path.basename(path))
        o.append('<image width="%g" height="%s" preserveAspectRatio="none" href="data:%s;base64,%s"/>'
                 % (D.W, repr(round(Hs, 4)), mime, base64.b64encode(raw).decode("ascii")))
    return "\n".join(o + lines + ["</svg>"]) + "\n"


def draw(path, sources, seed=1, size=1.0, ink=None, layer=False, ignore=(), cover=False, tol=40.0, over=(), avoid=(), peaks=None):
    """SVG of the picture at `path` with symbols in the areas of `sources` (kind -> list). over: SVG lines laid on top, such as
    a hex grid, on a sheet 1000 wide. avoid: colours of roads or borders that symbols keep clear of. Returns (svg, info)."""
    if not any(sources.values()) and not over:
        raise ValueError("say where symbols go: --mountains, --hills or --forest with a colour, a box or a GeoJSON file")
    if not 0.3 <= size <= 5:
        raise ValueError("--symbol-size wants 0.3 to 5")
    img = R.load_image(path)
    w0, h0 = img.w, img.h
    if not any(sources.values()):
        return _sheet(path, w0, h0, layer, list(over)), dict(peaks=0, hills=0, trees=0, width=w0, height=h0,
                                                             layer=layer, kept_clear=0)
    k = max(1, int(math.ceil(max(w0, h0) / float(WORK_PX))))
    if k > 1:
        rows = []
        for y in range(k // 2, h0, k):
            r = img.rows[y]
            rows.append(bytearray(b"".join(bytes(r[3 * x:3 * x + 3]) for x in range(k // 2, w0, k))))
        img = R.Image(len(rows[0]) // 3, len(rows), rows, "thinned")
    w, h = img.w, img.h
    to_px = None
    if os.path.isfile(R.world_file_path(path)):
        a, b, c, d, e, f = R.read_world_file(R.world_file_path(path))
        det = a * e - b * d
        to_px = lambda x, y: ((e * (x - c) - b * (y - f)) / det, (a * (y - f) - d * (x - c)) / det)     # noqa: E731
    area = {}
    for kind in KINDS:
        for src in sources.get(kind) or ():
            m = _mask(src, img, w0, h0, k, tol, to_px)
            area[kind] = [bytearray(p | q for p, q in zip(r, s)) for r, s in zip(area[kind], m)] if kind in area else m
    kind_at = [[0] * w for _ in range(h)]           # a mountain wins over a hill, a hill over a forest
    for code, kind in ((3, "forest"), (2, "hills"), (1, "mountains")):
        for y, row in enumerate(area.get(kind) or ()):
            for x, v in enumerate(row):
                if v:
                    kind_at[y][x] = code
    # what a symbol must not cover, as a summed table
    shut = [[0] * (w + 1) for _ in range(h + 1)]
    boxes = [tuple(v / float(k) for v in b) for b in ignore]
    lines = [R.make_mask(img, colour=R.parse_hex(c), tol=tol) for c in avoid]
    for c, m in zip(avoid, lines):
        if not any(map(any, m)):
            raise ValueError("nothing of colour %s in the picture to avoid (--tol widens the match)" % c)
    known, any_ink = {}, not cover
    for y in range(h):
        r, run = img.rows[y], 0
        for x in range(w):
            c = (r[3 * x], r[3 * x + 1], r[3 * x + 2])
            v = known.get(c)
            if v is None:
                v = known[c] = 1 if any_ink and R.classify(*c) in ("ink", "water") else 0
            if not v and (any(m[y][x] for m in lines) or any(p <= x < q and s <= y < t for p, s, q, t in boxes)):
                v = 1
            run += v
            shut[y + 1][x + 1] = shut[y][x + 1] + run
    f = D.W / w0                                    # frame px per picture px
    sx = w / D.W                                    # working px per frame px
    Hs = h0 * f
    left_out = [0]

    def under(x, y):
        return min(w - 1, max(0, int(x * sx))), min(h - 1, max(0, int(y * sx)))

    def ok(kind, x, y, r):
        """Foot inside the area, and next to nothing drawn on the picture beneath the symbol."""
        px, py = under(x, y)
        if kind_at[py][px] != kind:
            return False
        up, side = (1.9, 1.0) if kind == 1 else (1.0, 1.0) if kind == 2 else (3.2, 1.1)
        a, b = under(x - side * r, y - up * r)
        c, d = under(x + side * r, y)
        c, d = c + 1, d + 1
        n = shut[d][c] - shut[b][c] - shut[d][a] + shut[b][a]
        if n > COVERED * (c - a) * (d - b):
            left_out[0] += 1
            return False
        return True

    def paper(x, y):
        px, py = under(x, y)
        return R.hexc(img.rows[py][3 * px:3 * px + 3])
    # candidate points on a grid; a mountain rises toward the middle of its area
    deep = I.chamfer([bytearray(0 if v == 1 else 1 for v in r) for r in kind_at], w, h) if "mountains" in area else None
    step = STEP * size
    X, Y, H, sea, bio = [], [], [], [], []
    forest = G.BIOME_ID[D.FOREST_BIOMES[0]]
    most = max([max(r) for r in deep]) if deep else 1.0
    for j in range(int(Hs / step) + 1):
        for i in range(int(D.W / step) + 1):
            x, y = (i + 0.5) * step, (j + 0.5) * step
            if x >= D.W or y >= Hs:
                continue
            px, py = under(x, y)
            v = kind_at[py][px]
            X.append(x)
            Y.append(y)
            t = 0.7 * min(1.0, deep[py][px] / most) + 0.3 * G.u01(seed, 981, i, j) if v == 1 else 0.0
            H.append(PEAK + 0.4 * t if v == 1 else 0.5 if v == 2 else 0.1)
            sea.append(0 if v else 1)
            bio.append(forest)
    high = sorted(v for v in H if v >= PEAK)
    st = dict(D.STYLES["fantasy"])
    st["ink"] = ink or st["ink"]
    if peaks:
        st["peaks"] = D.peak_list(peaks)
    top = high[int(len(high) * 0.85)] if high else 1.0
    mesh = dict(x=X, y=Y, h=H, ocean=sea, lake=[-1] * len(X), biome=bio, sp=step)
    sym, counts = D.relief_symbols(dict(seed=seed), mesh, (0.0, 0.0, 1.0, Hs), st, area=Area(size, top, ok, paper))
    svg = _sheet(path, w0, h0, layer, sym + list(over))
    info = {n: counts.get(n, 0) for n in ("peaks", "hills", "trees")}
    info.update(width=w0, height=h0, layer=layer, kept_clear=left_out[0])
    return svg, info
