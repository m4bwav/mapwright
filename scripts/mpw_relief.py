"""Shaded relief maps of real places from open elevation tiles.

`mpw.py relief --bbox W,S,E,N -o map.png` downloads Terrain Tiles (Terrarium PNG, AWS Open Data,
public), joins them, crops the box in Web Mercator, and draws hypsometric tints or a mono
relief with a multi-direction hillshade, optional contour lines, place labels from a CSV
(name,lat,lon[,kind]), a scale bar true at the map's centre latitude, a north arrow and the
credit line. Standard library only; tiles are cached in the --cache folder.

Terrarium decoding: metres = R*256 + G + B/256 - 32768.
"""
import csv
import math
import os
import time
import urllib.request
from xml.sax.saxutils import escape

import mpw_gen as G
import mpw_read as RD

TILE_URL = "https://elevation-tiles-prod.s3.amazonaws.com/terrarium/{z}/{x}/{y}.png"
CREDIT = "Elevation: Terrain Tiles (Mapzen, AWS Open Data; SRTM, GMTED, ETOPO1 and others)"
UA = "mapwright-relief/1 (+https://github.com/m4bwav/mapwright)"

# land ramps by elevation (m); sea ramps from deep to shore
RAMPS = {
    "hypso": [(0, "#7fae73"), (150, "#a6c98a"), (400, "#d8dca0"), (800, "#e6cf98"), (1400, "#c9a275"),
              (2200, "#a98262"), (3200, "#9b8a80"), (4200, "#e8e6e4"), (6000, "#ffffff")],
    "arid": [(0, "#c9b98f"), (300, "#d9c69a"), (900, "#c7a676"), (1800, "#a9805a"), (3000, "#8c6e5a"), (5000, "#f2eee8")],
    "mono": [(0, "#e4e6dc"), (600, "#eeeee6"), (2000, "#f7f6f2"), (6000, "#ffffff")],
    "parchment": [(0, "#efdfb4"), (800, "#e6d09c"), (3000, "#d8bc86"), (6000, "#f4ead0")],
    "night": [(0, "#1a2240"), (3000, "#2c3866"), (5000, "#6f7fb8"), (7000, "#dfe6ff")],
}
SEAS = {
    "hypso": [(-6000, "#4f7fae"), (-200, "#9cc4e4"), (0, "#c6e0f2")],
    "arid": [(-6000, "#3f6f98"), (-200, "#8ab8d8"), (0, "#bcd9ec")],
    "mono": [(-6000, "#8fa9bd"), (-200, "#b4c8d6"), (0, "#cbdae4")],
    "parchment": [(-6000, "#7f9a92"), (0, "#b8c4a8")],
    "night": [(-6000, "#070b1c"), (0, "#111a38")],
}
LOOKS = {  # ramp, shade strength, contour colour, ink, halo, font, water label colour
    "relief": ("hypso", 0.75, None, "#1e1e1e", "#ffffff", "'Helvetica Neue', Arial, sans-serif", "#1f4f80"),
    "desert": ("arid", 0.8, None, "#2a1c10", "#f6efe0", "Georgia, serif", "#1f4f80"),
    "swiss": ("mono", 1.0, None, "#222222", "#ffffff", "'Helvetica Neue', Arial, sans-serif", "#2f5f8a"),
    "contour": ("mono", 0.55, "#a0703f", "#3a2a1a", "#ffffff", "Georgia, serif", "#2f5f8a"),
    "antique": ("parchment", 0.6, None, "#2b1d10", "#ecdcb0", "'Palatino Linotype', Palatino, Georgia, serif", "#2b1d10"),
    "night": ("night", 0.9, "#5d6aa0", "#e9ecff", "#0b1026", "'Helvetica Neue', Arial, sans-serif", "#9fb4ff"),
}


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


def get_tile(z, x, y, cache, fetch=None):
    path = os.path.join(cache, "%d_%d_%d.png" % (z, x, y))
    if not os.path.exists(path):
        if fetch is None:
            req = urllib.request.Request(TILE_URL.format(z=z, x=x, y=y), headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=60) as f:
                data = f.read()
            time.sleep(0.05)
        else:
            data = fetch(z, x, y)
        os.makedirs(cache, exist_ok=True)
        with open(path, "wb") as f:
            f.write(data)
    with open(path, "rb") as f:
        img = RD.decode_png(f.read())
    return decode_terrarium(img.rows)


def elevation_grid(bbox, width, cache, fetch=None, zoom=None):
    """Metre rows covering bbox, about `width` px across, plus the zoom and pixel origin."""
    w, s, e, n = bbox
    if not (w < e and s < n):
        raise ValueError("--bbox wants W,S,E,N with W < E and S < N")
    z = zoom or pick_zoom(bbox, width)
    fx0, fy0 = lonlat_to_tile(w, n, z)
    fx1, fy1 = lonlat_to_tile(e, s, z)
    tx0, ty0, tx1, ty1 = int(fx0), int(fy0), int(fx1), int(fy1)
    if (tx1 - tx0 + 1) * (ty1 - ty0 + 1) > 400:
        raise ValueError("box needs over 400 tiles at zoom %d; use a smaller box or --width" % z)
    big = {}
    for ty in range(ty0, ty1 + 1):
        for tx in range(tx0, tx1 + 1):
            big[(tx, ty)] = get_tile(z, tx % (2 ** z), ty, cache, fetch)
    px0, py0 = int(fx0 * 256), int(fy0 * 256)
    px1, py1 = int(math.ceil(fx1 * 256)), int(math.ceil(fy1 * 256))
    rows = []
    for py in range(py0, py1):
        ty, iy = divmod(py, 256)
        row = []
        for px in range(px0, px1):
            tx, ix = divmod(px, 256)
            row.append(big[(tx, ty)][iy][ix])
        rows.append(row)
    return rows, z, px0, py0


def resample(Z, width):
    """Bilinear resize to `width` columns, keeping the aspect."""
    h, w = len(Z), len(Z[0])
    if w == width:
        return Z
    k = (w - 1) / float(width - 1)
    H = max(2, int(round((h - 1) / k)) + 1)
    out = []
    for j in range(H):
        y = min(j * k, h - 1.000001)
        y0 = int(y)
        fy = y - y0
        a, b = Z[y0], Z[min(y0 + 1, h - 1)]
        row = []
        for i in range(width):
            x = min(i * k, w - 1.000001)
            x0 = int(x)
            fx = x - x0
            row.append((a[x0] * (1 - fx) + a[x0 + 1] * fx) * (1 - fy) + (b[x0] * (1 - fx) + b[x0 + 1] * fx) * fy)
        out.append(row)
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


def flat_water(Z, min_share=0.0004, tol=0.05):
    """Mask of lakes: connected areas of dead-flat pixels (all four neighbours within tol m) larger than
    min_share of the map. Elevation models store lake surfaces as one flat height."""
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


def shade_rows(Z, metres_per_px, look, exaggerate=None, contour=0, sea_level=0.0, lakes=None):
    """RGB rows: tint by elevation times a multi-direction hillshade, with optional contour lines."""
    ramp_name, strength, ccol, *_ = LOOKS[look]
    land, sea = RAMPS[ramp_name], SEAS[ramp_name]
    h, w = len(Z), len(Z[0])
    ex = exaggerate or max(1.0, min(10.0, (metres_per_px / 40.0) ** 0.6))
    lights = [(315, 0.6), (270, 0.2), (360, 0.2)]
    lights = [(math.radians(a), wt) for a, wt in lights]
    zen = math.radians(45)
    cz, sz = math.cos(zen), math.sin(zen)
    cc = G.hex_rgb(ccol) if ccol else None
    out = []
    cache = {}
    for j in range(h):
        r0, r1, r2 = Z[max(j - 1, 0)], Z[j], Z[min(j + 1, h - 1)]
        line = bytearray()
        for i in range(w):
            z = r1[i]
            if lakes is not None and lakes[j][i] and z > sea_level:
                col = cache.get("lake") or cache.setdefault("lake", _ramp(sea, -150))
                line += bytes(int(c) for c in col)
                continue
            if z <= sea_level:
                key = ("s", int(z // 20))
                col = cache.get(key) or cache.setdefault(key, _ramp(sea, z))
                line += bytes(int(c) for c in col)
                continue
            il, ir = max(i - 1, 0), min(i + 1, w - 1)
            dzdx = ((r0[ir] + 2 * r1[ir] + r2[ir]) - (r0[il] + 2 * r1[il] + r2[il])) / (8.0 * metres_per_px) * ex
            dzdy = ((r2[il] + 2 * r2[i] + r2[ir]) - (r0[il] + 2 * r0[i] + r0[ir])) / (8.0 * metres_per_px) * ex
            slope = math.atan(math.hypot(dzdx, dzdy))
            aspect = math.atan2(dzdy, -dzdx)
            cs, ss = math.cos(slope), math.sin(slope)
            v = sum(wt * max(0.0, cz * cs + sz * ss * math.cos(az - aspect)) for az, wt in lights)
            key = ("l", int(z // 10))
            col = cache.get(key) or cache.setdefault(key, _ramp(land, z))
            k = 1.0 - strength + strength * (0.25 + 0.95 * v)
            px = [min(255.0, c * k) for c in col]
            if cc and contour:
                band = z // contour
                if any(nb > sea_level and nb // contour != band for nb in (r1[ir], r2[i])):
                    t = 0.85 if band % 5 == 4 else 0.55
                    px = [p * (1 - t) + q * t for p, q in zip(px, cc)]
            line += bytes(int(p) for p in px)
        out.append(line)
    return out, ex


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
    "city": (17, 0.3, False, False, "bold", 4.0), "town": (13, 0.2, False, False, "normal", 2.6),
    "peak": (12, 0.3, False, True, "normal", 0), "water": (15, 2.5, False, True, "normal", 0),
    "region": (19, 6.0, True, False, "normal", 0),
}


def relief_svg(bbox, places=(), look="relief", width=1600, title=None, cache=".mpw-tiles", fetch=None,
               contour=0, exaggerate=None, zoom=None, sea_level=0.0, lakes=True):
    """Return (svg, info)."""
    if look not in LOOKS:
        raise ValueError("unknown look %r; looks: %s" % (look, ", ".join(sorted(LOOKS))))
    t0 = time.perf_counter()
    Zraw, z, px0, py0 = elevation_grid(bbox, width, cache, fetch, zoom)
    # crop to the exact box in tile pixels
    w, s, e, n = bbox
    fx0, fy0 = lonlat_to_tile(w, n, z)
    fx1, fy1 = lonlat_to_tile(e, s, z)
    c0, r0 = int(fx0 * 256) - px0, int(fy0 * 256) - py0
    c1, r1 = int(fx1 * 256) - px0, int(fy1 * 256) - py0
    Zc = [row[c0:c1] for row in Zraw[r0:r1]]
    Z = resample(Zc, width)
    H = len(Z)
    lat_c = (s + n) / 2.0
    m_per_px = 40075016.686 * math.cos(math.radians(lat_c)) / (2 ** z * 256) * (len(Zc[0]) / float(width))
    if contour == 0 and LOOKS[look][2]:
        rng = max(max(r) for r in Z) - max(sea_level, min(min(r) for r in Z))
        contour = _nice(rng / 30.0)
    lake_mask = flat_water(Z) if lakes else None
    rows, ex = shade_rows(Z, m_per_px, look, exaggerate, contour, sea_level, lake_mask)
    img = G.png_bytes(width, H, rows, 8, 2)
    import base64
    b64 = base64.b64encode(img).decode()
    _, _, _, ink, halo, font, wcol = LOOKS[look]

    def to_px(lon, lat):
        x, y = lonlat_to_tile(lon, lat, z)
        return (x - fx0) / (fx1 - fx0) * width, (y - fy0) / (fy1 - fy0) * H

    o = ['<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d">' % (width, H, width, H),
         '<image href="data:image/png;base64,%s" width="%d" height="%d" preserveAspectRatio="none"/>' % (b64, width, H)]
    boxes = []
    sc = width / 1400.0
    fam = escape(font, {"'": "&apos;"})
    # title
    if title:
        ts = 34 * sc
        o.append('<text x="%.1f" y="%.1f" font-family="%s" font-size="%.1f" fill="%s" stroke="%s" stroke-width="%.1f" '
                 'paint-order="stroke" letter-spacing="%.1f">%s</text>'
                 % (28 * sc, 54 * sc, fam, ts, ink, halo, 5 * sc, 1.5 * sc, escape(title)))
        boxes.append((0, 0, 28 * sc + len(title) * ts * 0.62, 70 * sc))
    # scale bar and north arrow, bottom right
    km = _nice(m_per_px * width * 0.18 / 1000.0)
    bar = km * 1000.0 / m_per_px
    bx, by = width - 40 * sc - bar, H - 40 * sc
    o.append('<g font-family="%s" font-size="%.1f" fill="%s">' % (fam, 13 * sc, ink))
    o.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="%s" fill-opacity="0.7"/>'
             % (bx - 12 * sc, by - 46 * sc, bar + 24 * sc, 60 * sc, halo))
    o.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="%s"/>' % (bx, by - 8 * sc, bar / 2, 5 * sc, ink))
    o.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="none" stroke="%s"/>' % (bx, by - 8 * sc, bar, 5 * sc, ink))
    o.append('<text x="%.1f" y="%.1f">0</text><text x="%.1f" y="%.1f" text-anchor="end">%g km</text>'
             % (bx, by - 16 * sc, bx + bar, by - 16 * sc, km))
    nx, ny = bx + bar / 2, by - 24 * sc
    o.append('<path d="M%.1f %.1fL%.1f %.1fL%.1f %.1fZ" fill="%s"/>' % (nx, ny - 14 * sc, nx - 5 * sc, ny, nx + 5 * sc, ny, ink))
    o.append('<text x="%.1f" y="%.1f" text-anchor="middle" font-size="%.1f">N</text>' % (nx, ny - 16 * sc, 11 * sc))
    o.append("</g>")
    boxes.append((bx - 12 * sc, by - 46 * sc, bx + bar + 12 * sc, by + 14 * sc))
    # credit, bottom left
    o.append('<text x="%.1f" y="%.1f" font-family="%s" font-size="%.1f" fill="%s" fill-opacity="0.8" stroke="%s" '
             'stroke-width="%.1f" paint-order="stroke">%s</text>'
             % (12 * sc, H - 12 * sc, fam, 10 * sc, ink, halo, 2.5 * sc, escape(CREDIT)))
    boxes.append((0, H - 26 * sc, len(CREDIT) * 10 * sc * 0.55 + 12 * sc, H))
    placed, dropped = [], []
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
            o.append('<circle cx="%.1f" cy="%.1f" r="%.1f" fill="%s" stroke="%s" stroke-width="%.1f"/>'
                     % (x, y, dot * sc, ink, halo, 1.2 * sc))
            boxes.append((x - dot * sc, y - dot * sc, x + dot * sc, y + dot * sc))
        if p["kind"] == "peak":
            o.append('<path d="M%.1f %.1fL%.1f %.1fL%.1f %.1fZ" fill="%s" stroke="%s" stroke-width="%.1f"/>'
                     % (x, y - 5 * sc, x - 5 * sc, y + 4 * sc, x + 5 * sc, y + 4 * sc, ink, halo, 1 * sc))
        attrs = 'x="%.1f" y="%.1f" font-size="%.1f" fill="%s"' % (lx, ly, size, fill)
        if ls:
            attrs += ' letter-spacing="%.1f"' % (ls * sc)
        if it:
            attrs += ' font-style="italic"'
        if wt != "normal":
            attrs += ' font-weight="%s"' % wt
        if p["kind"] == "region":
            attrs += ' fill-opacity="0.75"'
        o.append('<text class="lbl" font-family="%s" stroke="%s" stroke-width="%.1f" paint-order="stroke" '
                 'stroke-linejoin="round" %s>%s</text>' % (fam, halo, 3 * sc, attrs, escape(text)))
        placed.append(p["name"])
    o.append('<rect width="%d" height="%d" fill="none" stroke="%s" stroke-width="%.1f"/>' % (width, H, ink, 3 * sc))
    o.append("</svg>")
    info = dict(look=look, zoom=z, width=width, height=H, metres_per_px=round(m_per_px, 2),
                exaggeration=round(ex, 2), contour_m=contour, scale_km=km, placed=placed, dropped=dropped,
                credit=CREDIT, projection="Web Mercator (EPSG:3857); scale bar true at %.3f deg latitude" % lat_c,
                seconds=round(time.perf_counter() - t0, 2))
    return "\n".join(o), info
