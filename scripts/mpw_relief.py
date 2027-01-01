"""Shaded relief maps of real places from open elevation tiles.
Engraved hatching (engrave_rows, antique look): harvest engraved-relief, idea from https://github.com/alanvillalobos/lord-of-the-maps, written fresh.

`mpw.py relief --bbox W,S,E,N -o map.png` downloads Terrain Tiles (Terrarium PNG, AWS Open Data,
public), joins them, crops the box in Web Mercator, and draws hypsometric tints or a mono
relief with a multi-direction hillshade, local-relief texture and aerial perspective, optional
contour lines, Natural Earth rivers, lakes and coast as vector lines, place labels from a CSV
(name,lat,lon[,kind]), a scale bar true at the map's centre latitude, a north arrow, an optional
graticule, frame and title cartouche, and the credit line. Standard library only; numpy is used
when present (never imported at the top level). Tiles and Natural Earth files are cached in the
--cache folder.

Terrarium decoding: metres = R*256 + G + B/256 - 32768.
"""
import csv
import io
import math
import os
import struct
import time
import urllib.request
import zipfile
from xml.sax.saxutils import escape

import mpw_gen as G
import mpw_read as RD

TILE_URL = "https://elevation-tiles-prod.s3.amazonaws.com/terrarium/{z}/{x}/{y}.png"
CREDIT = "Elevation: Terrain Tiles (Mapzen, AWS Open Data; SRTM, GMTED, ETOPO1 and others)"
NE_CREDIT = "Made with Natural Earth"
NE_URL = "https://naciscdn.org/naturalearth/{scale}/physical/{name}.zip"
UA = "mapwright-relief/1 (+https://github.com/m4bwav/mapwright)"

# land ramps by elevation (m); sea ramps from deep to shore. The hypso ramp follows the light,
# cross-blended tints of Tom Patterson's Natural Earth rasters: pale greens, straw, buff, warm grey, snow.
RAMPS = {
    "hypso": [(0, "#a3c495"), (200, "#bfd4a0"), (500, "#dcdeae"), (900, "#ece0b8"), (1400, "#e6cfa6"),
              (2000, "#d4bb9a"), (2700, "#c4b4a5"), (3300, "#d9d4cf"), (4000, "#f2f0ed"), (6000, "#ffffff")],
    "arid": [(0, "#d6c8a0"), (300, "#e2cfa4"), (900, "#d5b689"), (1800, "#c09670"), (3000, "#a5836c"), (5000, "#f2eee8")],
    "mono": [(0, "#e6e8de"), (600, "#efefe8"), (2000, "#f7f6f2"), (6000, "#ffffff")],
    "parchment": [(0, "#efdfb4"), (800, "#e8d3a2"), (3000, "#dcc28e"), (6000, "#f4ead0")],
    "night": [(0, "#1a2240"), (3000, "#2c3866"), (5000, "#6f7fb8"), (7000, "#dfe6ff")],
}
SEAS = {
    "hypso": [(-6000, "#5d8bb8"), (-1000, "#8db6da"), (-200, "#acd0ea"), (0, "#cfe5f3")],
    "arid": [(-6000, "#4a7aa2"), (-200, "#94bedc"), (0, "#c4def0")],
    "mono": [(-6000, "#94adc0"), (-200, "#b8cbd8"), (0, "#d0dde6")],
    "parchment": [(-6000, "#7f9a92"), (0, "#b8c4a8")],
    "night": [(-6000, "#070b1c"), (0, "#111a38")],
}
SANS = "'Source Sans 3', 'Source Sans Pro', 'Segoe UI', 'Helvetica Neue', Arial, sans-serif"
SERIF = "'Source Serif 4', Georgia, 'Times New Roman', serif"
LOOKS = {  # ramp, shade strength, contour colour, ink, halo, font, water label colour
    "relief": ("hypso", 0.8, None, "#26231f", "#ffffff", SANS, "#1d5288"),
    "desert": ("arid", 0.85, None, "#2a1c10", "#f6efe0", SERIF, "#1d5288"),
    "swiss": ("mono", 1.0, None, "#222222", "#ffffff", SANS, "#2f5f8a"),
    "contour": ("mono", 0.6, "#a0703f", "#3a2a1a", "#ffffff", SERIF, "#2f5f8a"),
    "antique": ("parchment", 0.65, None, "#2b1d10", "#ecdcb0", "'Palatino Linotype', Palatino, Georgia, serif", "#2b1d10"),
    "night": ("night", 0.9, "#5d6aa0", "#e9ecff", "#0b1026", SANS, "#9fb4ff"),
}
# river line, coast line, paper (frame margin), shadow tint, haze tint
STYLE = {
    "relief": ("#4f86bb", "#5b7fa3", "#f6f4ee", "#38455c", "#dfe8ee"),
    "desert": ("#4a7fb0", "#5b7fa3", "#f6efe0", "#4a3b3a", "#efe6da"),
    "swiss": ("#5b8ab3", "#6d8aa3", "#f7f7f4", "#3a4658", "#e6ebef"),
    "contour": ("#5b8ab3", "#6d8aa3", "#f7f7f4", "#3a4658", "#e6ebef"),
    "antique": ("#5e7f86", "#5e7470", "#ecdcb0", "#4a3a28", "#efe4c4"),
    "night": ("#6f8ad8", "#4d5d9a", "#0b1026", "#000000", "#1a2240"),
}


def _np():
    """numpy if installed and not switched off with MAPWRIGHT_NO_NUMPY=1."""
    if os.environ.get("MAPWRIGHT_NO_NUMPY") == "1":
        return None
    try:
        import numpy
        return numpy
    except ImportError:
        return None


def lonlat_to_tile(lon, lat, z):
    """Fractional tile x, y in Web Mercator at zoom z."""
    n = 2 ** z
    lat = max(-85.0511, min(85.0511, lat))
    x = (lon + 180.0) / 360.0 * n
    r = math.radians(lat)
    y = (1.0 - math.log(math.tan(r) + 1.0 / math.cos(r)) / math.pi) / 2.0 * n
    return x, y


def tile_to_lonlat(x, y, z):
    n = 2 ** z
    lon = x / n * 360.0 - 180.0
    lat = math.degrees(math.atan(math.sinh(math.pi * (1 - 2 * y / n))))
    return lon, lat


def pick_zoom(bbox, width):
    """Smallest zoom whose 256 px tiles cover the box at least `width` px across."""
    w, s, e, n = bbox
    for z in range(1, 15):
        x0, _ = lonlat_to_tile(w, n, z)
        x1, _ = lonlat_to_tile(e, s, z)
        if (x1 - x0) * 256 >= width:
            return z
    return 14


def decode_terrarium(rows):
    """RGB byte rows to metre rows."""
    out = []
    for r in rows:
        out.append([r[i] * 256 + r[i + 1] + r[i + 2] / 256.0 - 32768.0 for i in range(0, len(r), 3)])
    return out


def cache_dir(cache):
    """Make the cache folder. A new one keeps itself out of git: 200 MB of tiles once went into this repository with
    a commit. A folder that was there already is the user's, so nothing is written into it."""
    if not os.path.isdir(cache):
        os.makedirs(cache)
        with open(os.path.join(cache, ".gitignore"), "w", encoding="utf-8", newline="\n") as f:
            f.write("*\n")


def _tile_rgb(z, x, y, cache, fetch=None):
    """Raw RGB bytes (256 x 256 x 3) of one tile. The decoded pixels are kept next to the PNG as
    zlib-compressed .rgb so a second run skips the slow pure-Python PNG unfilter."""
    import zlib
    path = os.path.join(cache, "%d_%d_%d.png" % (z, x, y))
    raw_path = path[:-4] + ".rgb"
    if os.path.exists(raw_path):
        with open(raw_path, "rb") as f:
            raw = zlib.decompress(f.read())
        if len(raw) == 256 * 256 * 3:
            return raw
    if not os.path.exists(path):
        if fetch is None:
            req = urllib.request.Request(TILE_URL.format(z=z, x=x, y=y), headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=60) as f:
                data = f.read()
            time.sleep(0.05)
        else:
            data = fetch(z, x, y)
        cache_dir(cache)
        with open(path, "wb") as f:
            f.write(data)
    with open(path, "rb") as f:
        img = RD.decode_png(f.read())
    raw = b"".join(bytes(r) for r in img.rows)
    with open(raw_path, "wb") as f:
        f.write(zlib.compress(raw, 1))
    return raw


def get_tile(z, x, y, cache, fetch=None):
    raw = _tile_rgb(z, x, y, cache, fetch)
    return decode_terrarium([raw[i:i + 768] for i in range(0, len(raw), 768)])


def elevation_grid(bbox, width, cache, fetch=None, zoom=None):
    """Metre rows covering bbox, about `width` px across, plus the zoom and pixel origin.
    Rows are lists, or a float32 array when numpy is present."""
    w, s, e, n = bbox
    if not (w < e and s < n):
        raise ValueError("--bbox wants W,S,E,N with W < E and S < N")
    z = zoom or pick_zoom(bbox, width)
    fx0, fy0 = lonlat_to_tile(w, n, z)
    fx1, fy1 = lonlat_to_tile(e, s, z)
    tx0, ty0, tx1, ty1 = int(fx0), int(fy0), int(fx1), int(fy1)
    if (tx1 - tx0 + 1) * (ty1 - ty0 + 1) > 400:
        raise ValueError("box needs over 400 tiles at zoom %d; use a smaller box or --width" % z)
    np = _np()
    px0, py0 = int(fx0 * 256), int(fy0 * 256)
    px1, py1 = int(math.ceil(fx1 * 256)), int(math.ceil(fy1 * 256))
    if np is not None:
        rows_t = []
        for ty in range(ty0, ty1 + 1):
            row_t = []
            for tx in range(tx0, tx1 + 1):
                a = np.frombuffer(_tile_rgb(z, tx % (2 ** z), ty, cache, fetch), dtype=np.uint8).reshape(256, 256, 3)
                a = a.astype(np.float32)
                row_t.append(a[:, :, 0] * 256.0 + a[:, :, 1] + a[:, :, 2] / 256.0 - 32768.0)
            rows_t.append(np.hstack(row_t))
        big = np.vstack(rows_t)
        return big[py0 - ty0 * 256:py1 - ty0 * 256, px0 - tx0 * 256:px1 - tx0 * 256], z, px0, py0
    big = {}
    for ty in range(ty0, ty1 + 1):
        for tx in range(tx0, tx1 + 1):
            big[(tx, ty)] = get_tile(z, tx % (2 ** z), ty, cache, fetch)
    rows = []
    for py in range(py0, py1):
        ty, iy = divmod(py, 256)
        row = []
        px = px0
        while px < px1:
            tx, ix = divmod(px, 256)
            take = min(256 - ix, px1 - px)
            row.extend(big[(tx, ty)][iy][ix:ix + take])
            px += take
        rows.append(row)
    return rows, z, px0, py0


def resample(Z, width):
    """Bilinear resize to `width` columns, keeping the aspect."""
    np = _np()
    if np is not None and hasattr(Z, "shape"):
        h, w = Z.shape
        if w == width:
            return Z
        k = (w - 1) / float(width - 1)
        H = max(2, int(round((h - 1) / k)) + 1)
        ys = np.minimum(np.arange(H) * k, h - 1.000001)
        xs = np.minimum(np.arange(width) * k, w - 1.000001)
        y0 = ys.astype(int)
        x0 = xs.astype(int)
        fy = (ys - y0)[:, None].astype(np.float32)
        fx = (xs - x0)[None, :].astype(np.float32)
        a = Z[y0][:, x0] * (1 - fx) + Z[y0][:, x0 + 1] * fx
        b = Z[y0 + 1][:, x0] * (1 - fx) + Z[y0 + 1][:, x0 + 1] * fx
        return (a * (1 - fy) + b * fy).astype(np.float32)
    h, w = len(Z), len(Z[0])
    if w == width:
        return Z
    k = (w - 1) / float(width - 1)
    H = max(2, int(round((h - 1) / k)) + 1)
    xi = []
    for i in range(width):
        x = min(i * k, w - 1.000001)
        x0 = int(x)
        xi.append((x0, x - x0))
    out = []
    for j in range(H):
        y = min(j * k, h - 1.000001)
        y0 = int(y)
        fy = y - y0
        a, b = Z[y0], Z[min(y0 + 1, h - 1)]
        out.append([(a[x0] + (a[x0 + 1] - a[x0]) * fx) * (1 - fy) + (b[x0] + (b[x0 + 1] - b[x0]) * fx) * fy
                    for x0, fx in xi])
    return out


def _ramp(stops, v):
    if v <= stops[0][0]:
        return G.hex_rgb(stops[0][1])
    for (a, ca), (b, cb) in zip(stops, stops[1:]):
        if v <= b:
            t = (v - a) / float(b - a)
            p, q = G.hex_rgb(ca), G.hex_rgb(cb)
            return tuple(p[i] + (q[i] - p[i]) * t for i in range(3))
    return G.hex_rgb(stops[-1][1])


def _hex(c):
    return "#%02x%02x%02x" % tuple(int(round(v)) for v in c)


LAND_STEP, LAND_MAX, SEA_STEP, SEA_MIN = 10.0, 9000.0, 20.0, -11000.0


def _luts(look):
    ramp_name = LOOKS[look][0]
    land = [_ramp(RAMPS[ramp_name], i * LAND_STEP) for i in range(int(LAND_MAX / LAND_STEP) + 1)]
    sea = [_ramp(SEAS[ramp_name], SEA_MIN + i * SEA_STEP) for i in range(int(-SEA_MIN / SEA_STEP) + 1)]
    return land, sea


def flat_water(Z, min_share=0.0004, tol=0.05):
    """Mask of lakes: connected areas of dead-flat pixels (all four neighbours within tol m) larger than
    min_share of the map. Elevation models store lake surfaces as one flat height."""
    np = _np()
    if np is not None and hasattr(Z, "shape"):
        h, w = Z.shape
        flat = np.zeros((h, w), bool)
        c = Z[1:-1, 1:-1]
        flat[1:-1, 1:-1] = ((np.abs(Z[1:-1, :-2] - c) <= tol) & (np.abs(Z[1:-1, 2:] - c) <= tol)
                            & (np.abs(Z[:-2, 1:-1] - c) <= tol) & (np.abs(Z[2:, 1:-1] - c) <= tol))
        idx = np.flatnonzero(flat)
        need = max(30, int(min_share * w * h))
        if len(idx) < need:
            return np.zeros((h, w), bool)
        todo = set(idx.tolist())
        keep = []
        while todo:
            start = todo.pop()
            comp, stack = [start], [start]
            while stack:
                p = stack.pop()
                for q in (p - w, p + w, p - 1 if p % w else -1, p + 1 if (p + 1) % w else -1):
                    if q in todo:
                        todo.discard(q)
                        comp.append(q)
                        stack.append(q)
            if len(comp) >= need:
                keep.extend(comp)
        mask = np.zeros(h * w, bool)
        if keep:
            mask[np.array(keep)] = True
        mask = mask.reshape(h, w)
        grown = mask.copy()
        grown[1:] |= mask[:-1]
        grown[:-1] |= mask[1:]
        grown[:, 1:] |= mask[:, :-1]
        grown[:, :-1] |= mask[:, 1:]
        return grown
    h, w = len(Z), len(Z[0])
    flat = [[False] * w for _ in range(h)]
    for j in range(1, h - 1):
        a, b, c = Z[j - 1], Z[j], Z[j + 1]
        fr = flat[j]
        for i in range(1, w - 1):
            z = b[i]
            if abs(b[i - 1] - z) <= tol and abs(b[i + 1] - z) <= tol and abs(a[i] - z) <= tol and abs(c[i] - z) <= tol:
                fr[i] = True
    mask = [[False] * w for _ in range(h)]
    seen = [[False] * w for _ in range(h)]
    need = max(30, int(min_share * w * h))
    for j in range(h):
        for i in range(w):
            if not flat[j][i] or seen[j][i]:
                continue
            comp, stack = [], [(j, i)]
            seen[j][i] = True
            while stack:
                y, x = stack.pop()
                comp.append((y, x))
                for yy, xx in ((y - 1, x), (y + 1, x), (y, x - 1), (y, x + 1)):
                    if 0 <= yy < h and 0 <= xx < w and flat[yy][xx] and not seen[yy][xx]:
                        seen[yy][xx] = True
                        stack.append((yy, xx))
            if len(comp) >= need:
                for y, x in comp:
                    mask[y][x] = True
    # grow one pixel so the shore is water, not a shaded rim
    grown = [row[:] for row in mask]
    for j in range(h):
        for i in range(w):
            if mask[j][i]:
                for yy, xx in ((j - 1, i), (j + 1, i), (j, i - 1), (j, i + 1)):
                    if 0 <= yy < h and 0 <= xx < w:
                        grown[yy][xx] = True
    return grown


def box_blur(Z, r):
    """Mean over a (2r+1) square window, edges clamped (pure-Python separable running sums)."""
    def blur1(row):
        n = len(row)
        pad = [row[0]] * r + list(row) + [row[-1]] * r
        acc = sum(pad[:2 * r + 1])
        out = [acc]
        for i in range(1, n):
            acc += pad[i + 2 * r] - pad[i - 1]
            out.append(acc)
        d = 2 * r + 1.0
        return [v / d for v in out]
    tmp = [blur1(row) for row in Z]
    cols = [blur1(list(c)) for c in zip(*tmp)]
    return [list(r_) for r_ in zip(*cols)]


def _box_blur_np(np, Z, r):
    P = np.pad(Z.astype(np.float64), r + 1, mode="edge")
    S = P.cumsum(0).cumsum(1)
    d = 2 * r + 1
    h, w = Z.shape
    tot = (S[d:d + h, d:d + w] - S[0:h, d:d + w] - S[d:d + h, 0:w] + S[0:h, 0:w])
    return (tot / (d * d)).astype(np.float32)


LIGHTS = [(315, 0.6), (270, 0.2), (360, 0.2)]
ZEN = 45
TEXTURE = 0.18   # weight of the local-relief term (ridges lighter, valley floors darker)
HAZE = 0.12      # aerial perspective: low ground fades toward the haze tint by up to this share
BATHY = 0.35     # sea-floor hillshade strength


def _stats(vals):
    """Low and high land heights (2nd and 98th percentile of a sample) and the 95th |texture|."""
    vals = sorted(vals)
    if not vals:
        return 0.0, 1.0
    return vals[int(len(vals) * 0.02)], vals[min(len(vals) - 1, int(len(vals) * 0.98))]


# Engraved hatching for the antique look: lines one way on the steepest quarter of land, crossed on the
# steepest 8%, laid over the shaded wash (harvest engraved-relief, idea from
# https://github.com/alanvillalobos/lord-of-the-maps, written fresh).
ENGRAVE_PERIOD, ENGRAVE_ONE, ENGRAVE_CROSS, ENGRAVE_INK = 6, 0.75, 0.92, 0.55
ENGRAVE_FLOOR = (0.20, 0.45)  # slope tangents below these never hatch / cross, so plains stay bare


def land_slopes(Z, metres_per_px, ex, sea_level=0.0):
    """Slope tangent per pixel (None on sea), Sobel as in the shading."""
    h, w = len(Z), len(Z[0])
    S = []
    for j in range(h):
        r0, r1, r2 = Z[max(j - 1, 0)], Z[j], Z[min(j + 1, h - 1)]
        row = []
        for i in range(w):
            if r1[i] <= sea_level:
                row.append(None)
                continue
            il, ir = max(i - 1, 0), min(i + 1, w - 1)
            dzdx = ((r0[ir] + 2 * r1[ir] + r2[ir]) - (r0[il] + 2 * r1[il] + r2[il])) / (8.0 * metres_per_px) * ex
            dzdy = ((r2[il] + 2 * r2[i] + r2[ir]) - (r0[il] + 2 * r0[i] + r0[ir])) / (8.0 * metres_per_px) * ex
            row.append(math.hypot(dzdx, dzdy))
        S.append(row)
    return S


def engrave_rows(rows, Z, metres_per_px, ex, ink, sea_level=0.0, lakes=None):
    """Darken hatch lines toward ink: '/' lines where slope is in the top quarter of land, '\\' too in the
    top 8%. Returns (rows, counts) with counts of single and crossed pixels on the lines."""
    if hasattr(Z, "tolist"):
        Z = Z.tolist()
    Zc = [[max(v, sea_level) for v in row] for row in Z]  # sea depth would make every shore look steep
    Zs = box_blur(Zc, max(1, len(Z[0]) // 300))  # smooth first, so hatch patches have clean edges
    S = land_slopes(Zs, metres_per_px, ex, sea_level)
    S = [[None if Z[j][i] <= sea_level else v for i, v in enumerate(row)] for j, row in enumerate(S)]
    vals = sorted(v for row in S for v in row if v is not None)
    if not vals:
        return rows, dict(one=0, cross=0)
    t1 = max(ENGRAVE_FLOOR[0], vals[min(len(vals) - 1, int(len(vals) * ENGRAVE_ONE))])
    t2 = max(ENGRAVE_FLOOR[1], vals[min(len(vals) - 1, int(len(vals) * ENGRAVE_CROSS))])
    if t2 <= t1:  # one slope everywhere: hatch, never cross all of it
        t2 = float("inf")
    P, k = ENGRAVE_PERIOD, ENGRAVE_INK
    counts = dict(one=0, cross=0)
    out = []
    for j, row in enumerate(rows):
        line = bytearray(row)
        for i, v in enumerate(S[j]):
            if v is None or v < t1 or (lakes is not None and lakes[j][i]):
                continue
            on = (i + j) % P == 0
            if v > t2:
                on = on or (i - j) % P == 0
                counts["cross"] += on
            else:
                counts["one"] += on
            if on:
                for c in range(3):
                    line[3 * i + c] = int(line[3 * i + c] * (1 - k) + ink[c] * k)
        out.append(bytes(line))
    return out, counts


def shade_rows(Z, metres_per_px, look, exaggerate=None, contour=0, sea_level=0.0, lakes=None):
    """RGB rows: tint by elevation, aerial perspective, a multi-direction hillshade with a cool shadow
    tint and light highlights, a local-relief texture term, a faint sea-floor shade and optional
    contour lines. Returns (rows of bytes, exaggeration)."""
    ex = exaggerate or max(1.0, min(10.0, (metres_per_px / 40.0) ** 0.6))
    rows, ex = _shade_rows(Z, metres_per_px, look, ex, contour, sea_level, lakes)
    if look == "antique":
        lk = lakes.tolist() if hasattr(lakes, "tolist") else lakes
        rows, _ = engrave_rows(rows, Z, metres_per_px, ex, G.hex_rgb(LOOKS[look][3]), sea_level, lk)
    return rows, ex


def _shade_rows(Z, metres_per_px, look, ex, contour, sea_level, lakes):
    np = _np()
    if np is not None and hasattr(Z, "shape"):
        return _shade_np(np, Z, metres_per_px, look, ex, contour, sea_level, lakes), ex
    _, strength, ccol, *_ = LOOKS[look]
    shadow, haze = G.hex_rgb(STYLE[look][3]), G.hex_rgb(STYLE[look][4])
    land_lut, sea_lut = _luts(look)
    lake_col = _ramp(SEAS[LOOKS[look][0]], -150)
    h, w = len(Z), len(Z[0])
    lights = [(math.radians(a), wt) for a, wt in LIGHTS]
    zen = math.radians(ZEN)
    cz, sz = math.cos(zen), math.sin(zen)
    cc = G.hex_rgb(ccol) if ccol else None
    r = max(2, w // 120)
    B = box_blur(Z, r)
    step = max(1, (h * w) // 40000)
    land_vals = [v for row in Z[::max(1, int(step ** 0.5))] for v in row[::max(1, int(step ** 0.5))] if v > sea_level]
    lo, hi = _stats(land_vals)
    lo = max(lo, sea_level)
    span = max(1.0, hi - lo)
    tex = sorted(abs(Z[j][i] - B[j][i]) for j in range(0, h, max(1, h // 100)) for i in range(0, w, max(1, w // 100)))
    tscale = max(10.0, tex[int(len(tex) * 0.95)] if tex else 10.0)
    out = []
    nl = len(land_lut) - 1
    ns = len(sea_lut) - 1
    for j in range(h):
        r0, r1, r2 = Z[max(j - 1, 0)], Z[j], Z[min(j + 1, h - 1)]
        bj = B[j]
        line = bytearray()
        for i in range(w):
            z = r1[i]
            if lakes is not None and lakes[j][i] and z > sea_level:
                line += bytes(int(c) for c in lake_col)
                continue
            il, ir = max(i - 1, 0), min(i + 1, w - 1)
            dzdx = ((r0[ir] + 2 * r1[ir] + r2[ir]) - (r0[il] + 2 * r1[il] + r2[il])) / (8.0 * metres_per_px) * ex
            dzdy = ((r2[il] + 2 * r2[i] + r2[ir]) - (r0[il] + 2 * r0[i] + r0[ir])) / (8.0 * metres_per_px) * ex
            slope = math.atan(math.hypot(dzdx, dzdy))
            aspect = math.atan2(dzdy, -dzdx)
            cs, ss = math.cos(slope), math.sin(slope)
            v = sum(wt * max(0.0, cz * cs + sz * ss * math.cos(az - aspect)) for az, wt in lights)
            s = v - cz
            if z <= sea_level:
                col = sea_lut[max(0, min(ns, int((z - SEA_MIN) / SEA_STEP)))]
                k = 1.0 + BATHY * s
                line += bytes(int(min(255.0, max(0.0, c * k))) for c in col)
                continue
            col = land_lut[max(0, min(nl, int(z / LAND_STEP)))]
            zn = max(0.0, min(1.0, (z - lo) / span))
            t = max(-1.0, min(1.0, (z - bj[i]) / tscale))
            a = HAZE * (1.0 - zn)
            st = strength * (0.65 + 0.35 * zn)
            s2 = s + TEXTURE * t * 0.5
            px = []
            for c, hz, sh in zip(col, haze, shadow):
                c = c * (1 - a) + hz * a
                if s2 < 0:
                    kk = max(0.3, 1.0 + st * 1.3 * s2)
                    c = c * kk + sh * (1 - kk) * 0.3
                else:
                    c = c + (255.0 - c) * min(1.0, st * 1.1 * s2)
                px.append(c)
            if cc and contour:
                band = z // contour
                if any(nb > sea_level and nb // contour != band for nb in (r1[ir], r2[i])):
                    tt = 0.85 if band % 5 == 4 else 0.55
                    px = [p * (1 - tt) + q * tt for p, q in zip(px, cc)]
            line += bytes(int(min(255.0, max(0.0, p))) for p in px)
        out.append(line)
    return out, ex


def _shade_np(np, Z, metres_per_px, look, ex, contour, sea_level, lakes):
    _, strength, ccol, *_ = LOOKS[look]
    shadow = np.array(G.hex_rgb(STYLE[look][3]), np.float32)
    haze = np.array(G.hex_rgb(STYLE[look][4]), np.float32)
    land_lut, sea_lut = (np.array(t, np.float32) for t in _luts(look))
    h, w = Z.shape
    P = np.pad(Z, 1, mode="edge")
    a, b, c = P[:-2, :-2], P[:-2, 1:-1], P[:-2, 2:]
    d, f = P[1:-1, :-2], P[1:-1, 2:]
    g, hh, i = P[2:, :-2], P[2:, 1:-1], P[2:, 2:]
    dzdx = ((c + 2 * f + i) - (a + 2 * d + g)) / (8.0 * metres_per_px) * ex
    dzdy = ((g + 2 * hh + i) - (a + 2 * b + c)) / (8.0 * metres_per_px) * ex
    slope = np.arctan(np.hypot(dzdx, dzdy))
    aspect = np.arctan2(dzdy, -dzdx)
    zen = math.radians(ZEN)
    cz, sz = math.cos(zen), math.sin(zen)
    cs, ss = np.cos(slope), np.sin(slope)
    v = np.zeros_like(Z)
    for az, wt in LIGHTS:
        v += wt * np.maximum(0.0, cz * cs + sz * ss * np.cos(math.radians(az) - aspect))
    s = v - cz
    sea = Z <= sea_level
    out = np.empty((h, w, 3), np.float32)
    si = np.clip(((Z - SEA_MIN) / SEA_STEP).astype(int), 0, len(sea_lut) - 1)
    out[sea] = sea_lut[si[sea]] * (1.0 + BATHY * s[sea])[:, None]
    land = ~sea
    if land.any():
        r = max(2, w // 120)
        B = _box_blur_np(np, Z, r)
        lv = Z[land]
        lo, hi = np.percentile(lv, 2), np.percentile(lv, 98)
        lo = max(float(lo), sea_level)
        span = max(1.0, float(hi) - lo)
        T = Z - B
        tscale = max(10.0, float(np.percentile(np.abs(T[::4, ::4]), 95)))
        zl = lv
        col = land_lut[np.clip((zl / LAND_STEP).astype(int), 0, len(land_lut) - 1)]
        zn = np.clip((zl - lo) / span, 0, 1)
        t = np.clip(T[land] / tscale, -1, 1)
        al = (HAZE * (1 - zn))[:, None]
        col = col * (1 - al) + haze * al
        st = strength * (0.65 + 0.35 * zn)
        s2 = s[land] + TEXTURE * t * 0.5
        kk = np.maximum(0.3, 1.0 + st * 1.3 * np.minimum(s2, 0))[:, None]
        dark = col * kk + shadow * (1 - kk) * 0.3
        L = np.minimum(1.0, st * 1.1 * np.maximum(s2, 0))[:, None]
        light = col + (255.0 - col) * L
        col = np.where((s2 < 0)[:, None], dark, light)
        out[land] = col
        if ccol and contour:
            cc = np.array(G.hex_rgb(ccol), np.float32)
            band = np.floor(Z / contour)
            edge = np.zeros((h, w), bool)
            edge[:, :-1] |= (band[:, :-1] != band[:, 1:]) & (Z[:, 1:] > sea_level)
            edge[:-1, :] |= (band[:-1, :] != band[1:, :]) & (Z[1:, :] > sea_level)
            edge &= land
            tt = np.where(np.mod(band, 5) == 4, 0.85, 0.55)[..., None]
            out = np.where(edge[..., None], out * (1 - tt) + cc * tt, out)
    if lakes is not None:
        lk = np.asarray(lakes, bool) & ~sea
        out[lk] = np.array(_ramp(SEAS[LOOKS[look][0]], -150), np.float32)
    o8 = np.clip(out, 0, 255).astype(np.uint8)
    return [o8[j].tobytes() for j in range(h)]


# ------------------------------------------------------------------ Natural Earth
NE_LAYERS = {
    "10m": {"rivers": ["ne_10m_rivers_lake_centerlines", "ne_10m_rivers_europe", "ne_10m_rivers_north_america"],
            "lakes": ["ne_10m_lakes", "ne_10m_lakes_europe", "ne_10m_lakes_north_america"],
            "coast": ["ne_10m_coastline"]},
    "50m": {"rivers": ["ne_50m_rivers_lake_centerlines"], "lakes": ["ne_50m_lakes"], "coast": ["ne_50m_coastline"]},
}
NE_REGIONS = {"europe": (-32.0, 34.0, 70.0, 82.0), "north_america": (-180.0, 5.0, -50.0, 84.0)}


def _ne_wanted(name, bbox):
    for reg, (w, s, e, n) in NE_REGIONS.items():
        if name.endswith(reg):
            return bbox[0] < e and w < bbox[2] and bbox[1] < n and s < bbox[3]
    return True


def ne_files(name, scale, cache, ne_fetch=None):
    """Path of the .shp for a Natural Earth layer, downloaded once into cache/naturalearth."""
    d = os.path.join(cache, "naturalearth")
    shp = os.path.join(d, name + ".shp")
    if os.path.exists(shp) and os.path.exists(shp[:-4] + ".dbf"):
        return shp
    zpath = os.path.join(d, name + ".zip")
    if os.path.exists(zpath):
        with open(zpath, "rb") as f:
            data = f.read()
    else:
        if ne_fetch is None:
            req = urllib.request.Request(NE_URL.format(scale=scale, name=name), headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=120) as f:
                data = f.read()
        else:
            data = ne_fetch(name)
        cache_dir(cache)
        os.makedirs(d, exist_ok=True)
        with open(zpath, "wb") as f:
            f.write(data)
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        for m in z.namelist():
            base = os.path.basename(m)
            if base.lower().endswith((".shp", ".dbf", ".cpg")):
                with open(os.path.join(d, base), "wb") as f:
                    f.write(z.read(m))
    if not os.path.exists(shp):
        raise RuntimeError("Natural Earth zip %s has no %s.shp" % (name, name))
    return shp


def _dbf_rows(path):
    """Attribute rows of a .dbf; text fields stripped of NUL padding."""
    with open(path, "rb") as f:
        data = f.read()
    nrec, hlen, rlen = struct.unpack("<IHH", data[4:12])
    fields, pos = [], 32
    while pos < hlen and data[pos] != 0x0D:
        fd = data[pos:pos + 32]
        fields.append((fd[:11].split(b"\0")[0].decode("ascii", "replace").lower(), chr(fd[11]), fd[16]))
        pos += 32
    rows = []
    for k in range(nrec):
        rec = data[hlen + k * rlen:hlen + (k + 1) * rlen]
        p, row = 1, {}
        for name, typ, size in fields:
            raw = rec[p:p + size].replace(b"\0", b" ").decode("utf-8", "replace").strip()
            p += size
            if typ in "NF":
                try:
                    row[name] = float(raw) if raw else None
                except ValueError:
                    row[name] = None
            else:
                row[name] = raw
        rows.append(row)
    return rows


def read_shp_clip(path, bbox):
    """(parts, attributes) for each polyline or polygon record whose box meets bbox (W,S,E,N).
    Parts are lists of (lon, lat). Records outside the box are skipped without unpacking points."""
    rows = _dbf_rows(path[:-4] + ".dbf") if os.path.exists(path[:-4] + ".dbf") else None
    W, S, E, N = bbox
    out = []
    with open(path, "rb") as f:
        data = f.read()
    if struct.unpack(">i", data[:4])[0] != 9994:
        raise RuntimeError("not a shapefile: " + path)
    pos, k = 100, 0
    while pos + 8 <= len(data):
        clen = struct.unpack(">i", data[pos + 4:pos + 8])[0] * 2
        body = data[pos + 8:pos + 8 + clen]
        pos += 8 + clen
        rec = k
        k += 1
        if len(body) < 44:
            continue
        t = struct.unpack("<i", body[:4])[0] % 10
        if t not in (3, 5):
            continue
        x0, y0, x1, y1 = struct.unpack("<4d", body[4:36])
        if x1 < W or x0 > E or y1 < S or y0 > N:
            continue
        nparts, npts = struct.unpack("<2i", body[36:44])
        starts = list(struct.unpack("<%di" % nparts, body[44:44 + 4 * nparts])) + [npts]
        o = 44 + 4 * nparts
        flat = struct.unpack("<%dd" % (2 * npts), body[o:o + 16 * npts])
        parts = [list(zip(flat[2 * starts[q]:2 * starts[q + 1]:2], flat[2 * starts[q] + 1:2 * starts[q + 1]:2]))
                 for q in range(nparts)]
        out.append((parts, rows[rec] if rows and rec < len(rows) else {}))
    return out


def _px_runs(pts, to_px, W, H, pad, closed=False, min_step=0.7):
    """Project (lon, lat) points to pixels, drop points under min_step px apart, and (for lines) split
    into runs that stay near the map so far-away coast is not written to the SVG."""
    runs, cur, last = [], [], None
    lo_x, lo_y, hi_x, hi_y = -pad, -pad, W + pad, H + pad
    for lon, lat in pts:
        x, y = to_px(lon, lat)
        inside = lo_x <= x <= hi_x and lo_y <= y <= hi_y
        if not inside and not closed:
            if cur:
                cur.append((x, y))
                if len(cur) > 1:
                    runs.append(cur)
                cur, last = [], None
            else:
                last = (x, y)
            continue
        if not cur and last is not None and not closed:
            cur.append(last)
        if cur and abs(x - cur[-1][0]) < min_step and abs(y - cur[-1][1]) < min_step:
            continue
        cur.append((x, y))
    if len(cur) > 1:
        runs.append(cur)
    return runs


def _path_d(runs, closed=False):
    o = []
    for r in runs:
        o.append("M" + " ".join("%.1f %.1f" % p for p in r) + ("Z" if closed else ""))
    return "".join(o)


def river_width(row, sc):
    """Stroke width in px from Natural Earth scalerank (0 big to 12 small), wider for main rivers."""
    rank = row.get("scalerank")
    rank = 10.0 if rank is None else float(rank)
    return sc * (0.7 + 0.24 * max(0.0, 12.0 - rank))


def water_layers(bbox, z, to_px, W, H, sc, look, cache, ne_scale="10m", ne_fetch=None, coast=True):
    """SVG pieces for Natural Earth lakes, rivers and coast, plus counts and warnings."""
    riv_col, coast_col = STYLE[look][0], STYLE[look][1]
    lake_fill = _hex(_ramp(SEAS[LOOKS[look][0]], -150))
    w, s, e, n = bbox
    dx, dy = (e - w) * 0.05, (n - s) * 0.05
    qbox = (w - dx, s - dy, e + dx, n + dy)
    layers = NE_LAYERS[ne_scale]
    warn, counts, o = [], {"rivers": 0, "lakes": 0, "coast": 0}, []

    def load(kind):
        res = []
        for name in layers[kind]:
            if not _ne_wanted(name, bbox):
                continue
            try:
                res.extend(read_shp_clip(ne_files(name, ne_scale, cache, ne_fetch), qbox))
            except Exception as err:  # a missing supplement must not stop the map
                warn.append("%s: %s" % (name, err))
        return res
    lakes = load("lakes")
    if lakes:
        d = []
        for parts, row in lakes:
            runs = []
            for p in parts:
                runs.extend(_px_runs(p, to_px, W, H, 1e9, closed=True))
            if runs:
                d.append(_path_d(runs, closed=True))
                counts["lakes"] += 1
        if d:
            o.append('<path d="%s" fill="%s" fill-rule="evenodd" stroke="%s" stroke-width="%.2f" '
                     'stroke-opacity="0.8"/>' % ("".join(d), lake_fill, riv_col, 0.5 * sc))
    rivers = load("rivers")
    if rivers:
        groups = {}
        for parts, row in rivers:
            if "lake" in str(row.get("featurecla", "")).lower():
                continue
            mz = row.get("min_zoom")
            if mz is not None and mz > z + 1.5:
                continue
            runs = []
            for p in parts:
                runs.extend(_px_runs(p, to_px, W, H, 20 * sc))
            if runs:
                wd = round(river_width(row, sc), 1)
                groups.setdefault(wd, []).append(_path_d(runs))
                counts["rivers"] += 1
        if groups:
            o.append('<g fill="none" stroke="%s" stroke-linecap="round" stroke-linejoin="round">' % riv_col)
            for wd in sorted(groups):
                o.append('<path stroke-width="%.1f" d="%s"/>' % (wd, "".join(groups[wd])))
            o.append("</g>")
    if coast:
        lines = load("coast")
        d = []
        for parts, row in lines:
            for p in parts:
                runs = _px_runs(p, to_px, W, H, 20 * sc)
                if runs:
                    d.append(_path_d(runs))
        if d:
            counts["coast"] = len(d)
            o.append('<path d="%s" fill="none" stroke="%s" stroke-width="%.2f" stroke-opacity="0.85" '
                     'stroke-linejoin="round"/>' % ("".join(d), coast_col, 0.7 * sc))
    return o, counts, warn


# ------------------------------------------------------------------ labels and layout
def read_places(path):
    """name,lat,lon[,kind] rows; kind is city, town, peak, water or region (default town)."""
    out = []
    with open(path, encoding="utf-8", newline="") as f:
        for row in csv.reader(f):
            if not row or row[0].startswith("#") or row[0].strip().lower() == "name":
                continue
            kind = row[3].strip() if len(row) > 3 and row[3].strip() else "town"
            out.append(dict(name=row[0].strip(), lat=float(row[1]), lon=float(row[2]), kind=kind))
    return out


def _nice(x):
    p = 10 ** math.floor(math.log10(x))
    for m in (1, 2, 5, 10):
        if m * p >= x:
            return m * p
    return 10 * p


SPEC = {  # size, letter-spacing, upper, italic, weight, dot radius
    "city": (18, 0.3, False, False, "bold", 4.0), "town": (13.5, 0.2, False, False, "normal", 2.6),
    "peak": (12.5, 0.3, False, True, "normal", 0), "water": (15, 2.5, False, True, "normal", 0),
    "region": (19, 6.0, True, False, "normal", 0),
}


def _deg(v, pos, neg):
    a = abs(v)
    txt = ("%d" % round(a)) if abs(a - round(a)) < 1e-9 else ("%g" % round(a, 2))
    return "%s°%s" % (txt, pos if v > 0 else neg if v < 0 else "")


def graticule(bbox, step, to_px, W, H, sc, ink, halo, fam, margin, top_labels=True):
    """Lines every `step` degrees (straight in Web Mercator) and degree labels at the edges."""
    w, s, e, n = bbox
    o = ['<g fill="none" stroke="%s" stroke-opacity="0.28" stroke-width="%.2f">' % (ink, 0.7 * sc)]
    lab = []
    fs = 10 * sc
    lon = math.ceil(w / step) * step
    while lon <= e + 1e-9:
        x, _ = to_px(lon, (s + n) / 2)
        o.append('<path d="M%.1f 0V%.1f"/>' % (x, H))
        txt = _deg(lon, "E", "W")
        if margin:
            if top_labels:
                lab.append('<text x="%.1f" y="%.1f" text-anchor="middle">%s</text>' % (x, -margin * 0.3, txt))
            lab.append('<text x="%.1f" y="%.1f" text-anchor="middle">%s</text>' % (x, H + margin * 0.4, txt))
        else:
            lab.append('<text x="%.1f" y="%.1f" text-anchor="middle" class="gl">%s</text>' % (x, fs * 1.3, txt))
        lon += step
    lat = math.ceil(s / step) * step
    while lat <= n + 1e-9:
        _, y = to_px((w + e) / 2, lat)
        o.append('<path d="M0 %.1fH%.1f"/>' % (y, W))
        txt = _deg(lat, "N", "S")
        if margin:
            lab.append('<text x="%.1f" y="%.1f" text-anchor="end">%s</text>' % (-margin * 0.15, y + fs * 0.35, txt))
            lab.append('<text x="%.1f" y="%.1f">%s</text>' % (W + margin * 0.15, y + fs * 0.35, txt))
        else:
            lab.append('<text x="%.1f" y="%.1f" class="gl">%s</text>' % (fs * 0.5, y - fs * 0.4, txt))
        lat += step
    o.append("</g>")
    o.append('<g font-family="%s" font-size="%.1f" fill="%s" fill-opacity="0.8" stroke="%s" stroke-width="%.1f" '
             'paint-order="stroke">' % (fam, fs, ink, halo if not margin else "none", 2.5 * sc))
    o.extend(lab)
    o.append("</g>")
    return o


def relief_svg(bbox, places=(), look="relief", width=2000, title=None, cache=".mpw-tiles", fetch=None,
               contour=0, exaggerate=None, zoom=None, sea_level=0.0, lakes=True, rivers=False,
               ne_scale="10m", ne_fetch=None, coast=True, graticule_deg=0, frame=False, subtitle=None):
    """Return (svg, info). rivers=True overlays Natural Earth rivers, lakes and (with coast) the
    coastline; the CLI turns it on by default."""
    if look not in LOOKS:
        raise ValueError("unknown look %r; looks: %s" % (look, ", ".join(sorted(LOOKS))))
    if ne_scale not in NE_LAYERS:
        raise ValueError("--ne-scale wants 10m or 50m")
    t0 = time.perf_counter()
    Zraw, z, px0, py0 = elevation_grid(bbox, width, cache, fetch, zoom)
    # crop to the exact box in tile pixels
    w, s, e, n = bbox
    fx0, fy0 = lonlat_to_tile(w, n, z)
    fx1, fy1 = lonlat_to_tile(e, s, z)
    c0, r0 = int(fx0 * 256) - px0, int(fy0 * 256) - py0
    c1, r1 = int(fx1 * 256) - px0, int(fy1 * 256) - py0
    if hasattr(Zraw, "shape"):
        Zc = Zraw[r0:r1, c0:c1]
        zc_w = Zc.shape[1]
    else:
        Zc = [row[c0:c1] for row in Zraw[r0:r1]]
        zc_w = len(Zc[0])
    Z = resample(Zc, width)
    H = len(Z)
    lat_c = (s + n) / 2.0
    m_per_px = 40075016.686 * math.cos(math.radians(lat_c)) / (2 ** z * 256) * (zc_w / float(width))
    if contour == 0 and LOOKS[look][2]:
        if hasattr(Z, "shape"):
            zmax, zmin = float(Z.max()), float(Z.min())
        else:
            zmax, zmin = max(max(r) for r in Z), min(min(r) for r in Z)
        contour = _nice((zmax - max(sea_level, zmin)) / 30.0)
    lake_mask = flat_water(Z) if lakes else None
    ex = exaggerate or max(1.0, min(10.0, (m_per_px / 40.0) ** 0.6))
    rows = shade_rows(Z, m_per_px, look, ex, contour, sea_level, lake_mask)
    if isinstance(rows, tuple):
        rows = rows[0]
    t_raster = time.perf_counter() - t0
    img = G.png_bytes(width, H, rows, 8, 2)
    import base64
    b64 = base64.b64encode(img).decode()
    _, _, _, ink, halo, font, wcol = LOOKS[look]
    paper = STYLE[look][2]

    def to_px(lon, lat):
        x, y = lonlat_to_tile(lon, lat, z)
        return (x - fx0) / (fx1 - fx0) * width, (y - fy0) / (fy1 - fy0) * H

    sc = width / 1400.0
    margin = round(46 * sc) if frame else 0
    top = margin + (round(64 * sc) if frame and title else 0)
    TW, TH = width + 2 * margin, H + top + margin
    fam = escape(font, {"'": "&apos;"})
    wfam = escape(SERIF if font == SANS else font, {"'": "&apos;"})
    o = ['<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d">' % (TW, TH, TW, TH),
         '<defs><filter id="soft" x="-20%%" y="-40%%" width="140%%" height="180%%">'
         '<feGaussianBlur stdDeviation="%.2f"/></filter>'
         '<clipPath id="mapclip"><rect width="%d" height="%d"/></clipPath></defs>' % (1.6 * sc, width, H),
         '<style>.lblh text{fill:%s;stroke:%s}</style>' % (halo, halo)]
    if frame:
        o.append('<rect width="%d" height="%d" fill="%s"/>' % (TW, TH, paper))
    o.append('<g transform="translate(%d %d)">' % (margin, top))
    o.append('<image href="data:image/png;base64,%s" width="%d" height="%d" preserveAspectRatio="none"/>'
             % (b64, width, H))
    credit = CREDIT
    winfo, wwarn = {"rivers": 0, "lakes": 0, "coast": 0}, []
    if rivers:
        parts, winfo, wwarn = water_layers(bbox, z, to_px, width, H, sc, look, cache, ne_scale, ne_fetch, coast)
        if parts:
            o.append('<g clip-path="url(#mapclip)">')
            o.extend(parts)
            o.append("</g>")
            credit = CREDIT + ". " + NE_CREDIT
    if graticule_deg:
        o.extend(graticule(bbox, graticule_deg, to_px, width, H, sc, ink, halo, fam, margin, top_labels=not title))
    boxes = []
    # title: a cartouche in the top margin when framed, else top left over the map
    if title and frame:
        ts = 30 * sc
        o.append('<text x="%.1f" y="%.1f" font-family="%s" font-size="%.1f" fill="%s" letter-spacing="%.1f">%s</text>'
                 % (0, -top + margin + ts * 0.9, fam, ts, ink, 1.2 * sc, escape(title)))
        sub = subtitle or "Shaded relief, Web Mercator"
        o.append('<text x="%.1f" y="%.1f" font-family="%s" font-size="%.1f" fill="%s" fill-opacity="0.7" '
                 'letter-spacing="%.1f">%s</text>'
                 % (0, -top + margin + ts * 0.9 + 22 * sc, fam, 13 * sc, ink, 1.5 * sc, escape(sub.upper())))
    elif title:
        ts = 34 * sc
        tw_ = len(title) * ts * 0.55
        o.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" rx="%.1f" fill="%s" fill-opacity="0.82" '
                 'stroke="%s" stroke-opacity="0.35" stroke-width="%.1f"/>'
                 % (18 * sc, 18 * sc, tw_ + 28 * sc, ts + 26 * sc, 3 * sc, halo, ink, 1 * sc))
        o.append('<text x="%.1f" y="%.1f" font-family="%s" font-size="%.1f" fill="%s" letter-spacing="%.1f">%s</text>'
                 % (32 * sc, 18 * sc + ts + 6 * sc, fam, ts, ink, 1.0 * sc, escape(title)))
        boxes.append((0, 0, tw_ + 60 * sc, ts + 60 * sc))
    # scale bar and north arrow, bottom right
    km = _nice(m_per_px * width * 0.18 / 1000.0)
    bar = km * 1000.0 / m_per_px
    bx, by = width - 40 * sc - bar, H - 40 * sc
    o.append('<g font-family="%s" font-size="%.1f" fill="%s">' % (fam, 13 * sc, ink))
    o.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" rx="%.1f" fill="%s" fill-opacity="0.78"/>'
             % (bx - 14 * sc, by - 50 * sc, bar + 28 * sc, 64 * sc, 3 * sc, halo))
    for q in range(4):
        o.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="%s"/>'
                 % (bx + q * bar / 4, by - 8 * sc, bar / 4, 5 * sc, ink if q % 2 == 0 else halo))
    o.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="none" stroke="%s" stroke-width="%.1f"/>'
             % (bx, by - 8 * sc, bar, 5 * sc, ink, 0.8 * sc))
    o.append('<text x="%.1f" y="%.1f">0</text><text x="%.1f" y="%.1f" text-anchor="end">%g km</text>'
             % (bx, by - 16 * sc, bx + bar, by - 16 * sc, km))
    nx, ny = bx + bar / 2, by - 24 * sc
    o.append('<path d="M%.1f %.1fL%.1f %.1fL%.1f %.1fZ" fill="%s"/>' % (nx, ny - 14 * sc, nx - 5 * sc, ny, nx + 5 * sc, ny, ink))
    o.append('<text x="%.1f" y="%.1f" text-anchor="middle" font-size="%.1f">N</text>' % (nx, ny - 16 * sc, 11 * sc))
    o.append("</g>")
    boxes.append((bx - 14 * sc, by - 50 * sc, bx + bar + 14 * sc, by + 14 * sc))
    # credit, bottom left (in the bottom margin when framed)
    if frame:
        o.append('<text x="%.1f" y="%.1f" font-family="%s" font-size="%.1f" fill="%s" fill-opacity="0.75">%s</text>'
                 % (0, H + margin * 0.85, fam, 10 * sc, ink, escape(credit)))
    else:
        o.append('<text x="%.1f" y="%.1f" font-family="%s" font-size="%.1f" fill="%s" fill-opacity="0.8" stroke="%s" '
                 'stroke-width="%.1f" paint-order="stroke">%s</text>'
                 % (12 * sc, H - 12 * sc, fam, 10 * sc, ink, halo, 2.5 * sc, escape(credit)))
        boxes.append((0, H - 26 * sc, len(credit) * 10 * sc * 0.55 + 12 * sc, H))
    placed, dropped, marks, texts = [], [], [], []
    order = {"region": 0, "water": 1, "city": 2, "peak": 3, "town": 4}
    for p in sorted(places, key=lambda q: order.get(q["kind"], 5)):
        size, ls, up, it, wt, dot = SPEC.get(p["kind"], SPEC["town"])
        size *= sc
        text = p["name"].upper() if up else p["name"]
        x, y = to_px(p["lon"], p["lat"])
        if not (0 <= x <= width and 0 <= y <= H):
            dropped.append(p["name"])
            continue
        tw = len(text) * (size * 0.56 + ls * sc)
        cands = [(x - tw / 2, y + size * 0.35, "middle")] if dot == 0 and p["kind"] != "peak" else \
            [(x + 6 * sc, y + size * 0.35, "start"), (x - 6 * sc - tw, y + size * 0.35, "start"),
             (x - tw / 2, y - 8 * sc, "start"), (x - tw / 2, y + size + 6 * sc, "start")]
        if p["kind"] == "peak":
            cands = [(x - tw / 2, y - 10 * sc, "start"), (x - tw / 2, y + size + 8 * sc, "start"),
                     (x + 8 * sc, y + size * 0.35, "start")]
        ok = None
        for lx, ly, anc in cands:
            b = (lx - 2, ly - size, lx + tw + 2, ly + size * 0.3)
            if b[0] >= 0 and b[2] <= width and b[1] >= 0 and b[3] <= H and \
                    not any(b[0] < q[2] and q[0] < b[2] and b[1] < q[3] and q[1] < b[3] for q in boxes):
                ok = (lx, ly, b)
                break
        if not ok:
            dropped.append(p["name"])
            continue
        lx, ly, b = ok
        boxes.append(b)
        fill = wcol if p["kind"] == "water" else ink
        if dot:
            marks.append('<circle cx="%.1f" cy="%.1f" r="%.1f" fill="%s" stroke="%s" stroke-width="%.1f"/>'
                         % (x, y, dot * sc, ink, halo, 1.4 * sc))
            boxes.append((x - dot * sc, y - dot * sc, x + dot * sc, y + dot * sc))
        if p["kind"] == "peak":
            marks.append('<path d="M%.1f %.1fL%.1f %.1fL%.1f %.1fZ" fill="%s" stroke="%s" stroke-width="%.1f"/>'
                         % (x, y - 5 * sc, x - 5 * sc, y + 4 * sc, x + 5 * sc, y + 4 * sc, ink, halo, 1 * sc))
        attrs = 'x="%.1f" y="%.1f" font-size="%.1f" fill="%s"' % (lx, ly, size, fill)
        attrs += ' font-family="%s"' % (wfam if p["kind"] == "water" else fam)
        if ls:
            attrs += ' letter-spacing="%.1f"' % (ls * sc)
        if it:
            attrs += ' font-style="italic"'
        if wt != "normal":
            attrs += ' font-weight="%s"' % wt
        if p["kind"] == "region":
            attrs += ' fill-opacity="0.72"'
        texts.append((attrs, escape(text)))
        placed.append(p["name"])
    o.extend(marks)
    if texts:
        # soft halo: a blurred wide copy under a crisp thin one
        o.append('<g class="lblh" filter="url(#soft)" stroke-width="%.1f" stroke-linejoin="round" opacity="0.85">'
                 % (5 * sc))
        o.extend('<text %s>%s</text>' % t for t in texts)
        o.append("</g>")
        for attrs, txt in texts:
            o.append('<text class="lbl" stroke="%s" stroke-width="%.1f" stroke-opacity="0.9" paint-order="stroke" '
                     'stroke-linejoin="round" %s>%s</text>' % (halo, 1.8 * sc, attrs, txt))
    if frame:
        o.append('<rect width="%d" height="%d" fill="none" stroke="%s" stroke-width="%.1f"/>' % (width, H, ink, 1.4 * sc))
        g = 6 * sc
        o.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="none" stroke="%s" stroke-width="%.1f"/>'
                 % (-g, -g, width + 2 * g, H + 2 * g, ink, 0.6 * sc))
    else:
        o.append('<rect width="%d" height="%d" fill="none" stroke="%s" stroke-width="%.1f"/>' % (width, H, ink, 2 * sc))
    o.append("</g></svg>")
    info = dict(look=look, zoom=z, width=TW, height=TH, map_width=width, map_height=H,
                metres_per_px=round(m_per_px, 2), exaggeration=round(ex, 2), contour_m=contour, scale_km=km,
                placed=placed, dropped=dropped, credit=credit, rivers=winfo["rivers"], lakes=winfo["lakes"],
                coast=winfo["coast"], warnings=wwarn, numpy=_np() is not None,
                projection="Web Mercator (EPSG:3857); scale bar true at %.3f deg latitude" % lat_c,
                raster_seconds=round(t_raster, 2), seconds=round(time.perf_counter() - t0, 2))
    return "\n".join(o), info
