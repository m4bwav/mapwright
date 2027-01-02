"""Site maps: land parcels (or any polygons) outlined over an aerial photo, and a topographic sheet.

`mpw.py site --geojson lots.geojson --base aerial -o aerial.png` fetches aerial photo tiles for the
polygons' box (padded), draws every polygon as an outline with its label, and adds a scale bar in
feet and metres, a north arrow and the credit line. `--base topo` draws the same outlines over a
locally stretched elevation tint with hillshade and vector contour lines (index contours labelled
in feet), plus an elevation key. `--contours` on the aerial base lays the contour lines over the
photo too.

Polygons come from GeoJSON (Polygon or MultiPolygon, lon/lat, EPSG:4326). Feature properties read:
  label  text drawn at the polygon's centre (also: name, title)
  role   "subject" draws a thick yellow outline; "context" a thin white one (default subject)
  color  outline colour, overrides role

Imagery sources (--imagery):
  esri  Esri World Imagery, to zoom 19 (about 0.3 m per px in US cities); credit Esri, Maxar,
        Earthstar Geographics; free to view with attribution, check Esri's terms before
        commercial print runs.
  usgs  USGS National Map imagery, public domain, but only to zoom 16 (about 2 m per px):
        coarse for one lot.
Elevation: Terrain Tiles (Terrarium) at zoom 15, about 4 m per px; in the US they come from USGS
3DEP 1/3 arc-second data, so contours under 1 m are interpolation, not survey. Never a substitute
for a boundary or topographic survey.
"""
import base64
import json
import math
import os
import time
import urllib.request
from xml.sax.saxutils import escape

import mpw_relief as RL
import mpw_gen as G

IMAGERY = {
    "esri": ("https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",
             19, "Imagery: Esri, Maxar, Earthstar Geographics"),
    "usgs": ("https://basemap.nationalmap.gov/arcgis/rest/services/USGSImageryOnly/MapServer/tile/{z}/{y}/{x}",
             16, "Imagery: USGS The National Map (public domain)"),
}
# A street map for the street base: roads, street and place names, water, county lines. United States only.
STREET = ("https://basemap.nationalmap.gov/arcgis/rest/services/USGSTopo/MapServer/tile/{z}/{y}/{x}",
          16, "Map: USGS The National Map (public domain)")
TILES = dict(IMAGERY, street=STREET)
ROLE = {"subject": ("#ffd400", 4.0), "context": ("#ffffff", 1.6)}
TOPO_ROLE = {"subject": ("#c4161c", 3.2), "context": ("#3a3a3a", 1.2)}
SANS = RL.SANS
FT = 3.28084
TOPO_RAMP = [(0.0, "#6f9e6a"), (0.25, "#a9c88c"), (0.5, "#e6e1a8"), (0.75, "#d9b27c"), (1.0, "#a8755a")]


# ---------- geometry ----------

def read_geojson(path):
    """Features as dicts: rings (list of [(lon, lat)]), label, role, color."""
    with open(path, encoding="utf-8") as f:
        d = json.load(f)
    feats = d["features"] if d.get("type") == "FeatureCollection" else [d]
    out = []
    for ft in feats:
        g = ft.get("geometry") or {}
        p = ft.get("properties") or {}
        if g.get("type") == "Polygon":
            polys = [g["coordinates"]]
        elif g.get("type") == "MultiPolygon":
            polys = g["coordinates"]
        else:
            continue
        rings = [[(float(x), float(y)) for x, y, *_ in ring] for poly in polys for ring in poly]
        out.append({"rings": rings, "label": p.get("label") or p.get("name") or p.get("title") or "",
                    "role": p.get("role") or "subject", "color": p.get("color")})
    if not out:
        raise ValueError("%s has no Polygon or MultiPolygon features" % path)
    return out


def feats_bbox(feats, pad=0.25, min_m=120.0):
    subj = [f for f in feats if f["role"] == "subject"]
    feats = subj or feats
    xs = [x for f in feats for r in f["rings"] for x, _ in r]
    ys = [y for f in feats for r in f["rings"] for _, y in r]
    w, s, e, n = min(xs), min(ys), max(xs), max(ys)
    lat = (s + n) / 2
    kx = 111320.0 * math.cos(math.radians(lat))
    # pad by a share of the larger side, at least min_m around
    side = max((e - w) * kx, (n - s) * 111320.0)
    m = max(side * pad, min_m)
    return [w - m / kx, s - m / 111320.0, e + m / kx, n + m / 111320.0]


def ring_centroid(ring):
    a = cx = cy = 0.0
    for (x0, y0), (x1, y1) in zip(ring, ring[1:] + ring[:1]):
        c = x0 * y1 - x1 * y0
        a += c
        cx += (x0 + x1) * c
        cy += (y0 + y1) * c
    if abs(a) < 1e-18:
        return sum(p[0] for p in ring) / len(ring), sum(p[1] for p in ring) / len(ring)
    return cx / (3 * a), cy / (3 * a)


def ring_area_m2(ring):
    lat = sum(p[1] for p in ring) / len(ring)
    kx = 111320.0 * math.cos(math.radians(lat))
    a = 0.0
    for (x0, y0), (x1, y1) in zip(ring, ring[1:] + ring[:1]):
        a += (x0 * kx) * (y1 * 111320.0) - (x1 * kx) * (y0 * 111320.0)
    return abs(a) / 2


# ---------- imagery ----------

def imagery_zoom(bbox, width, maxz):
    w, s, e, n = bbox
    for z in range(1, maxz + 1):
        x0, _ = RL.lonlat_to_tile(w, n, z)
        x1, _ = RL.lonlat_to_tile(e, s, z)
        if (x1 - x0) * 256 >= width:
            return z
    return maxz


def get_imagery_tile(src, z, x, y, cache, fetch=None):
    url, _, _ = TILES[src]
    path = os.path.join(cache, "img-%s" % src, "%d_%d_%d.jpg" % (z, x, y))
    if os.path.exists(path):
        with open(path, "rb") as f:
            return f.read()
    if fetch is not None:
        data = fetch(src, z, x, y)
    else:
        req = urllib.request.Request(url.format(z=z, x=x, y=y), headers={"User-Agent": RL.UA})
        with urllib.request.urlopen(req, timeout=60) as f:
            data = f.read()
        time.sleep(0.03)
    if not data[:3] == b"\xff\xd8\xff" and not data[:8] == b"\x89PNG\r\n\x1a\n":
        raise RuntimeError("imagery tile %d/%d/%d from %s is not an image" % (z, x, y, src))
    RL.cache_dir(cache)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(data)
    return data


# ---------- elevation ----------

def elevation_patch(bbox, cache, fetch=None, zoom=15):
    """Native-resolution metre grid (rows of floats) cropped to bbox, and its zoom."""
    Z, z, px0, py0 = RL.elevation_grid(bbox, 64, cache, fetch, zoom)
    w, s, e, n = bbox
    fx0, fy0 = RL.lonlat_to_tile(w, n, z)
    fx1, fy1 = RL.lonlat_to_tile(e, s, z)
    c0, r0 = int(fx0 * 256) - px0, int(fy0 * 256) - py0
    c1, r1 = max(c0 + 3, int(math.ceil(fx1 * 256)) - px0), max(r0 + 3, int(math.ceil(fy1 * 256)) - py0)
    rows = [list(map(float, r[c0:c1])) for r in Z[r0:r1]]
    return rows, z, (c0 + px0, r0 + py0)


def smooth(rows, passes=1):
    h, w = len(rows), len(rows[0])
    for _ in range(passes):
        out = []
        for j in range(h):
            row = []
            for i in range(w):
                acc = n = 0
                for dj in (-1, 0, 1):
                    for di in (-1, 0, 1):
                        jj, ii = j + dj, i + di
                        if 0 <= jj < h and 0 <= ii < w:
                            acc += rows[jj][ii]
                            n += 1
                row.append(acc / n)
            out.append(row)
        rows = out
    return rows


def upsample(rows, k):
    """Bilinear upsample by an integer factor (smooth contours on a coarse grid)."""
    h, w = len(rows), len(rows[0])
    H, W = (h - 1) * k + 1, (w - 1) * k + 1
    out = []
    for J in range(H):
        j, fj = divmod(J, k)
        fj /= k
        j1 = min(j + 1, h - 1)
        row = []
        for I in range(W):
            i, fi = divmod(I, k)
            fi /= k
            i1 = min(i + 1, w - 1)
            a = rows[j][i] * (1 - fi) + rows[j][i1] * fi
            b = rows[j1][i] * (1 - fi) + rows[j1][i1] * fi
            row.append(a * (1 - fj) + b * fj)
        out.append(row)
    return out


def contour_segments(rows, level):
    """Marching squares: segments in grid coordinates (x = column, y = row)."""
    segs = []
    h, w = len(rows), len(rows[0])
    for j in range(h - 1):
        r0, r1 = rows[j], rows[j + 1]
        for i in range(w - 1):
            a, b, c, d = r0[i], r0[i + 1], r1[i + 1], r1[i]  # tl, tr, br, bl
            idx = (a > level) | ((b > level) << 1) | ((c > level) << 2) | ((d > level) << 3)
            if idx in (0, 15):
                continue

            def t(p, q):
                return 0.5 if p == q else (level - p) / (q - p)
            top = (i + t(a, b), j)
            right = (i + 1, j + t(b, c))
            bottom = (i + t(d, c), j + 1)
            left = (i, j + t(a, d))
            table = {1: [(left, top)], 2: [(top, right)], 3: [(left, right)], 4: [(right, bottom)],
                     5: [(left, top), (right, bottom)], 6: [(top, bottom)], 7: [(left, bottom)],
                     8: [(bottom, left)], 9: [(bottom, top)], 10: [(top, right), (bottom, left)],
                     11: [(bottom, right)], 12: [(right, left)], 13: [(right, top)], 14: [(top, left)]}
            segs.extend(table[idx])
    return segs


def chain(segs, nd=4):
    """Join segments into polylines by shared end points."""
    key = lambda p: (round(p[0], nd), round(p[1], nd))
    ends = {}
    for k, (p, q) in enumerate(segs):
        ends.setdefault(key(p), []).append(k)
        ends.setdefault(key(q), []).append(k)
    used = [False] * len(segs)
    lines = []
    for k in range(len(segs)):
        if used[k]:
            continue
        used[k] = True
        line = [segs[k][0], segs[k][1]]
        for forward in (True, False):
            while True:
                tip = line[-1] if forward else line[0]
                nxt = None
                for m in ends.get(key(tip), []):
                    if not used[m]:
                        nxt = m
                        break
                if nxt is None:
                    break
                used[nxt] = True
                p, q = segs[nxt]
                other = q if key(p) == key(tip) else p
                if forward:
                    line.append(other)
                else:
                    line.insert(0, other)
        lines.append(line)
    return lines


def nice_interval_ft(relief_ft):
    for step in (1, 2, 5, 10, 20, 25, 50, 100, 200):
        if relief_ft / step <= 25:
            return step
    return 500


def topo_raster(rows, m_per_px, lo, hi):
    """RGB byte rows: stretched tint times a NW hillshade."""
    h, w = len(rows), len(rows[0])
    stops = [(v, tuple(int(c[k:k + 2], 16) for k in (1, 3, 5))) for v, c in TOPO_RAMP]
    rng = max(hi - lo, 0.5)
    az, alt = math.radians(315), math.radians(45)
    out = []
    for j in range(h):
        row = bytearray()
        for i in range(w):
            zl = rows[j][max(i - 1, 0)]
            zr = rows[j][min(i + 1, w - 1)]
            zu = rows[max(j - 1, 0)][i]
            zd = rows[min(j + 1, h - 1)][i]
            ex = 3.0
            dzdx = (zr - zl) * ex / (2 * m_per_px)
            dzdy = (zd - zu) * ex / (2 * m_per_px)
            slope = math.atan(math.hypot(dzdx, dzdy))
            aspect = math.atan2(dzdy, -dzdx)
            sh = math.cos(alt) * math.cos(slope) + math.sin(alt) * math.sin(slope) * math.cos(az - aspect)
            sh = 0.55 + 0.45 * max(0.0, min(1.0, sh))
            v = (rows[j][i] - lo) / rng
            v = max(0.0, min(1.0, v))
            for k in range(len(stops) - 1):
                if v <= stops[k + 1][0]:
                    (v0, c0), (v1, c1) = stops[k], stops[k + 1]
                    f = (v - v0) / (v1 - v0) if v1 > v0 else 0
                    col = [c0[q] + (c1[q] - c0[q]) * f for q in range(3)]
                    break
            row.extend(int(max(0, min(255, c * sh))) for c in col)
        out.append(bytes(row))
    return out


# ---------- the map ----------

def site_svg(feats, bbox=None, base="aerial", width=1600, title=None, subtitle=None, imagery="esri",
             contours=None, interval_ft=None, cache=".mpw-tiles", fetch=None, img_fetch=None,
             outlines=None):
    """Return (svg, info). base is 'aerial', 'topo' or 'street'; contours defaults on for topo, off for the others."""
    if base not in ("aerial", "topo", "street"):
        raise ValueError("--base wants aerial, topo or street")
    if imagery not in IMAGERY:
        raise ValueError("--imagery wants %s" % " or ".join(IMAGERY))
    t0 = time.perf_counter()
    bbox = bbox or feats_bbox(feats)
    w, s, e, n = bbox
    lat_c = (s + n) / 2.0
    # map frame in Web Mercator at a fixed reference zoom (pixel size from width)
    zr = 20
    fx0, fy0 = RL.lonlat_to_tile(w, n, zr)
    fx1, fy1 = RL.lonlat_to_tile(e, s, zr)
    W = width
    H = int(round(W * (fy1 - fy0) / (fx1 - fx0)))
    m_per_px = 40075016.686 * math.cos(math.radians(lat_c)) / (2 ** zr * 256) * ((fx1 - fx0) * 256 / W)

    def to_px(lon, lat):
        x, y = RL.lonlat_to_tile(lon, lat, zr)
        return (x - fx0) / (fx1 - fx0) * W, (y - fy0) / (fy1 - fy0) * H

    sc = W / 1400.0
    o = ['<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d">' % (W, H, W, H),
         '<defs><clipPath id="mc"><rect width="%d" height="%d"/></clipPath></defs>' % (W, H),
         '<g clip-path="url(#mc)">']
    credits, warnings = [], []
    info = {"base": base, "width": W, "height": H, "metres_per_px": round(m_per_px, 3), "bbox": [round(v, 6) for v in bbox]}
    want_contours = (base == "topo") if contours is None else contours
    elev = None
    if base == "topo" or want_contours:
        try:
            rows, ez, (epx0, epy0) = elevation_patch(bbox, cache, fetch)
            elev = (rows, ez, epx0, epy0)
            credits.append("Elevation: Terrain Tiles (AWS Open Data; USGS 3DEP in the US)")
        except (OSError, RuntimeError, ValueError) as ex:
            warnings.append("elevation unavailable: %s" % ex)
            if base == "topo":
                raise
    if base in ("aerial", "street"):
        src = imagery if base == "aerial" else "street"
        url, maxz, credit = TILES[src]
        z = imagery_zoom(bbox, W, maxz)
        if z == maxz and src == "usgs" and m_per_px < 1.5:
            warnings.append("USGS imagery stops at zoom 16 (about 2 m per px); the photo is soft at this scale")
        if z == maxz and src == "street" and m_per_px < 1.5:
            warnings.append("the USGS street map stops at zoom 16 (about 2 m per px); names are soft at this scale, "
                            "so frame a wider --bbox or use --base aerial for the lot itself")
        tx0, ty0 = RL.lonlat_to_tile(w, n, z)
        tx1, ty1 = RL.lonlat_to_tile(e, s, z)
        k = 2 ** (zr - z)
        tiles = 0
        for ty in range(int(ty0), int(ty1) + 1):
            for tx in range(int(tx0), int(tx1) + 1):
                data = get_imagery_tile(src, z, tx, ty, cache, img_fetch)
                mime = "image/png" if data[:4] == b"\x89PNG" else "image/jpeg"
                x = (tx * k - fx0) / (fx1 - fx0) * W
                y = (ty * k - fy0) / (fy1 - fy0) * H
                size = k / (fx1 - fx0) * W
                o.append('<image href="data:%s;base64,%s" x="%.2f" y="%.2f" width="%.2f" height="%.2f" '
                         'preserveAspectRatio="none"/>' % (mime, base64.b64encode(data).decode(), x, y, size + 0.6, size + 0.6))
                tiles += 1
        credits.insert(0, credit)
        info.update(imagery=src, imagery_zoom=z, tiles=tiles)
    lo = hi = None
    if elev:
        rows, ez, epx0, epy0 = elev
        flat = [v for r in rows for v in r]
        lo, hi = min(flat), max(flat)
        info.update(elev_min_ft=round(lo * FT, 1), elev_max_ft=round(hi * FT, 1), elev_zoom=ez)
        ke = 2 ** (zr - ez)
        # grid cell (i, j) centre -> map px
        ex0 = ((epx0 + 0.5) * ke / 256.0 - fx0) / (fx1 - fx0) * W
        ey0 = ((epy0 + 0.5) * ke / 256.0 - fy0) / (fy1 - fy0) * H
        cell = ke / 256.0 / (fx1 - fx0) * W
        e_m_per_px = m_per_px * cell
        sm = smooth(rows, 1)
        if base == "topo":
            up = max(1, min(8, int(400 / max(len(sm[0]), 1))))
            fine = upsample(sm, up) if up > 1 else sm
            img = topo_raster(fine, e_m_per_px / up, lo, hi)
            png = G.png_bytes(len(fine[0]), len(fine), img, 8, 2)
            gw = (len(sm[0]) - 1) * cell
            gh = (len(sm) - 1) * cell
            o.append('<rect width="%d" height="%d" fill="#e6e1a8"/>' % (W, H))
            o.append('<image href="data:image/png;base64,%s" x="%.2f" y="%.2f" width="%.2f" height="%.2f" '
                     'preserveAspectRatio="none" style="image-rendering:auto"/>'
                     % (base64.b64encode(png).decode(), ex0, ey0, gw, gh))
        if want_contours:
            step_ft = interval_ft or nice_interval_ft((hi - lo) * FT)
            index_every = 5
            up = 4
            fine = upsample(sm, up)
            col = "#7a4a1e" if base == "topo" else "#ffb347"
            lines_out, labels = [], []
            lvl_ft = math.ceil(lo * FT / step_ft) * step_ft
            n_lv = 0
            while lvl_ft <= hi * FT:
                lines = chain(contour_segments(fine, lvl_ft / FT))
                index = round(lvl_ft / step_ft) % index_every == 0
                for ln in lines:
                    pts = [(ex0 + x / up * cell, ey0 + y / up * cell) for x, y in ln]
                    if len(pts) < 2:
                        continue
                    d = "M" + "L".join("%.1f %.1f" % p for p in pts)
                    lines_out.append('<path d="%s" fill="none" stroke="%s" stroke-width="%.2f" stroke-opacity="%.2f"/>'
                                     % (d, col, (1.6 if index else 0.7) * sc, 0.95 if index else 0.75))
                    if index and len(pts) > 12:
                        mx, my = pts[len(pts) // 2]
                        if 30 * sc < mx < W - 30 * sc and 30 * sc < my < H - 30 * sc:
                            labels.append((mx, my, "%d" % lvl_ft))
                lvl_ft += step_ft
                n_lv += 1
            o.extend(lines_out)
            halo = "#f4f0d8" if base == "topo" else "#222222"
            for mx, my, t in labels[:40]:
                o.append('<text x="%.1f" y="%.1f" text-anchor="middle" font-family="%s" font-size="%.1f" fill="%s" '
                         'stroke="%s" stroke-width="%.1f" paint-order="stroke">%s</text>'
                         % (mx, my + 4 * sc, SANS, 11 * sc, col, halo, 3 * sc, t))
            info.update(contour_ft=step_ft, contour_levels=n_lv)
    # outlines
    roles = ROLE if base == "aerial" else TOPO_ROLE
    lab = []
    total = []
    for f in feats:
        colr, sw = roles.get(f["role"], roles["subject"])
        colr = f["color"] or colr
        d = ""
        for ring in f["rings"]:
            pts = [to_px(x, y) for x, y in ring]
            d += "M" + "L".join("%.1f %.1f" % p for p in pts) + "Z"
        if base == "aerial":
            o.append('<path d="%s" fill="none" stroke="#000" stroke-opacity="0.55" stroke-width="%.1f" '
                     'stroke-linejoin="round"/>' % (d, (sw + 2.4) * sc))
        fo = 0.08 if f["role"] == "subject" else 0
        if f["color"]:
            # an own colour sits inside its own lot: shared edges show both lots' colours side by side
            cid = "lot%d" % len(total)
            o.append('<clipPath id="%s"><path d="%s" clip-rule="evenodd"/></clipPath>' % (cid, d))
            o.append('<path d="%s" fill="%s" fill-opacity="%.2f" fill-rule="evenodd" stroke="%s" stroke-width="%.1f" '
                     'stroke-linejoin="round" clip-path="url(#%s)"/>' % (d, colr, fo, colr, 2 * sw * sc, cid))
        else:
            o.append('<path d="%s" fill="%s" fill-opacity="%.2f" fill-rule="evenodd" stroke="%s" stroke-width="%.1f" '
                     'stroke-linejoin="round"/>' % (d, colr, fo, colr, sw * sc))
        big = max(f["rings"], key=ring_area_m2)
        acres = sum(ring_area_m2(r) for r in f["rings"][:1]) / 4046.86
        total.append(acres)
        if f["label"]:
            cx, cy = to_px(*ring_centroid(big))
            lab.append((cx, cy, f["label"], f["role"]))
    for cx, cy, t, role in lab:
        fs = (17 if role == "subject" else 12) * sc
        fill, halo = ("#ffffff", "#000000") if base == "aerial" else ("#1a1a1a", "#ffffff")
        for li, line in enumerate(t.split("\n")):
            o.append('<text x="%.1f" y="%.1f" text-anchor="middle" font-family="%s" font-size="%.1f" '
                     'font-weight="%s" fill="%s" stroke="%s" stroke-width="%.1f" stroke-opacity="0.8" '
                     'paint-order="stroke" stroke-linejoin="round">%s</text>'
                     % (cx, cy + li * fs * 1.15, SANS, fs, "bold" if role == "subject" else "normal",
                        fill, halo, 3.5 * sc, escape(line)))
    o.append("</g>")
    ink, panel = "#1a1a1a", "#ffffff"
    # title box, top left
    if title:
        ts = 26 * sc
        tw = max(len(title) * ts * 0.55, len(subtitle or "") * 13 * sc * 0.52)
        hh = ts + (22 * sc if subtitle else 0) + 22 * sc
        o.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" rx="%.1f" fill="%s" fill-opacity="0.88"/>'
                 % (14 * sc, 14 * sc, tw + 28 * sc, hh, 3 * sc, panel))
        o.append('<text x="%.1f" y="%.1f" font-family="%s" font-size="%.1f" font-weight="bold" fill="%s">%s</text>'
                 % (28 * sc, 14 * sc + ts + 4 * sc, SANS, ts, ink, escape(title)))
        if subtitle:
            o.append('<text x="%.1f" y="%.1f" font-family="%s" font-size="%.1f" fill="%s" fill-opacity="0.75">%s</text>'
                     % (28 * sc, 14 * sc + ts + 26 * sc, SANS, 13 * sc, ink, escape(subtitle)))
    # scale bar (feet) and north arrow, bottom right
    ft_bar = RL._nice(m_per_px * W * 0.2 * FT)
    bar = ft_bar / FT / m_per_px
    bx, by = W - 36 * sc - bar, H - 34 * sc
    o.append('<g font-family="%s" font-size="%.1f" fill="%s">' % (SANS, 12 * sc, ink))
    o.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" rx="%.1f" fill="%s" fill-opacity="0.85"/>'
             % (bx - 14 * sc, by - 62 * sc, bar + 28 * sc, 76 * sc, 3 * sc, panel))
    for q in range(4):
        o.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="%s" stroke="%s" stroke-width="%.1f"/>'
                 % (bx + q * bar / 4, by - 8 * sc, bar / 4, 5 * sc, ink if q % 2 == 0 else panel, ink, 0.6 * sc))
    o.append('<text x="%.1f" y="%.1f">0</text><text x="%.1f" y="%.1f" text-anchor="end">%g ft (%g m)</text>'
             % (bx, by - 14 * sc, bx + bar, by - 14 * sc, ft_bar, round(ft_bar / FT)))
    nx, ny = bx + bar / 2, by - 30 * sc
    o.append('<path d="M%.1f %.1fL%.1f %.1fL%.1f %.1fZ" fill="%s"/>' % (nx, ny - 14 * sc, nx - 6 * sc, ny, nx + 6 * sc, ny, ink))
    o.append('<text x="%.1f" y="%.1f" text-anchor="middle" font-weight="bold">N</text>' % (nx, ny - 17 * sc))
    o.append("</g>")
    # elevation key, bottom left above credit
    if base == "topo" and lo is not None:
        kw, kh = 220 * sc, 12 * sc
        kx, ky = 16 * sc, H - 72 * sc
        o.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" rx="%.1f" fill="%s" fill-opacity="0.88"/>'
                 % (kx - 8 * sc, ky - 26 * sc, kw + 16 * sc, 66 * sc, 3 * sc, panel))
        o.append('<defs><linearGradient id="eg">%s</linearGradient></defs>'
                 % "".join('<stop offset="%g" stop-color="%s"/>' % (v, c) for v, c in TOPO_RAMP))
        o.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="url(#eg)" stroke="%s" stroke-width="0.6"/>'
                 % (kx, ky, kw, kh, ink))
        o.append('<g font-family="%s" font-size="%.1f" fill="%s"><text x="%.1f" y="%.1f">Elevation, ft '
                 '(contours every %s ft)</text><text x="%.1f" y="%.1f">%d</text>'
                 '<text x="%.1f" y="%.1f" text-anchor="end">%d</text></g>'
                 % (SANS, 11 * sc, ink, kx, ky - 8 * sc, info.get("contour_ft", "-"), kx, ky + kh + 14 * sc,
                    lo * FT, kx + kw, ky + kh + 14 * sc, hi * FT))
    credit = ". ".join(credits) + ". Outlines: %s; not a survey." % (outlines or "county parcel GIS")
    o.append('<text x="%.1f" y="%.1f" font-family="%s" font-size="%.1f" fill="#ffffff" stroke="#000" '
             'stroke-width="%.1f" stroke-opacity="0.7" paint-order="stroke">%s</text>'
             % (12 * sc, H - 10 * sc, SANS, 10 * sc, 2.5 * sc, escape(credit)))
    o.append('<rect width="%d" height="%d" fill="none" stroke="%s" stroke-width="%.1f"/>' % (W, H, ink, 2 * sc))
    o.append("</svg>")
    info.update(credit=credit, warnings=warnings, features=len(feats),
                acres=[round(a, 2) for a in total], scale_ft=ft_bar, seconds=round(time.perf_counter() - t0, 2))
    return "\n".join(o), info


# The three sheets a site pack usually carries, in the order they are written.
# Each row: tag (also the file suffix), base, contours, words for the subtitle.
VIEWS = (("aerial", "aerial", False, "aerial"),
         ("topo", "topo", None, "topo"),
         ("aerial-contours", "aerial", True, "aerial + contours"),
         ("street", "street", False, "street map"))
ALL_VIEWS = ("aerial", "topo", "aerial-contours")   # what --views all writes; street is asked for by name


def parse_views(spec):
    """'all' or a comma list of view tags -> list of tags, in the order given, no repeats."""
    known = [v[0] for v in VIEWS]
    if spec is None or spec.strip().lower() == "all":
        return list(ALL_VIEWS)
    out = []
    for tag in (t.strip().lower() for t in spec.split(",")):
        if not tag:
            continue
        if tag not in known:
            raise ValueError("--views wants all, or a comma list of %s" % ", ".join(known))
        if tag not in out:
            out.append(tag)
    if not out:
        raise ValueError("--views wants all, or a comma list of %s" % ", ".join(known))
    return out


def view_path(out, tag):
    """out/lots.png + aerial-contours -> out/lots-aerial-contours.png."""
    stem, ext = os.path.splitext(out)
    return "%s-%s%s" % (stem, tag, ext)


def site_views(feats, views=None, bbox=None, width=1600, title=None, subtitle=None, imagery="esri",
               interval_ft=None, cache=".mpw-tiles", fetch=None, img_fetch=None, outlines=None):
    """Draw several views of one site on one frame. Return [(tag, svg, info), ...].

    Every view shares the bounding box, so the sheets overlay each other exactly. With a title,
    each sheet's subtitle ends in the view's name, so a loose print still says what it is."""
    tags = parse_views(None) if views is None else list(views)
    rows = dict((v[0], v) for v in VIEWS)
    for tag in tags:
        if tag not in rows:
            raise ValueError("unknown view %r" % (tag,))
    box = list(bbox) if bbox else list(feats_bbox(feats))
    out = []
    for tag in tags:
        _, base, contours, words = rows[tag]
        sub = None
        if title:
            sub = (subtitle + "  |  " if subtitle else "") + words
        svg, info = site_svg(feats, box, base, width, title, sub, imagery, contours, interval_ft,
                             cache, fetch, img_fetch, outlines)
        info["view"] = tag
        out.append((tag, svg, info))
    return out
