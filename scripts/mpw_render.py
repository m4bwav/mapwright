"""mapwright render: recipe folder to a print map (SVG, then PNG or PDF through a headless browser).

Standard library only. Labels are placed with collision avoidance using a shipped,
deliberately wide width table (or a TTF's hmtx table with --font). Same recipe and
style give byte-identical SVG.
Fantasy hand-inked lettering (_inked_attrs): harvest spritefusion-atlas, technique from https://www.spritefusion.com/blog/making-a-fantasy-map-like-a-16th-century-atlas, written fresh.
Stray trees (stray_tree): harvest tree-jitter gap, written fresh.
Fields clear of roads (near_line): harvest fields-roads gap, written fresh.
Poplar avenues (poplar_avenues): harvest poplar-avenues, idea from https://github.com/alanvillalobos/lord-of-the-maps, written fresh.
Furrowed fields (farm_fields): harvest furrowed-fields, idea from https://github.com/alanvillalobos/lord-of-the-maps, written fresh.
Context tree species (tree_species, near_river): harvest tree-species, idea from https://github.com/alanvillalobos/lord-of-the-maps, written fresh.
Arced region names (arc_sweep, arc_offsets, ARC_TILTS): harvest arced-names, idea from https://github.com/alanvillalobos/lord-of-the-maps, written fresh.
Hand tremor (tremor_def): harvest tremor-filter, idea from https://github.com/alanvillalobos/lord-of-the-maps, written fresh.
Red title initial (INITIAL_K, INITIAL_RED): harvest red-initial, idea from https://github.com/alanvillalobos/lord-of-the-maps, written fresh.
Peak shapes and solid east faces (peak_shape, peak_sides): harvest east-face-peaks, idea from https://github.com/alanvillalobos/lord-of-the-maps, written fresh.
Limned colour (style limned, coast_distance): harvest limned-colour, idea from https://github.com/alanvillalobos/lord-of-the-maps, written fresh.
"""
import base64
import http.server
import json
import math
import os
import shutil
import struct
import subprocess
import sys
import tempfile
import threading
import time
import xml.etree.ElementTree as ET
from xml.sax.saxutils import escape

import mpw_gen as G

W = 1000.0          # SVG width in px
MARGIN = 10.0
SVGNS = "{http://www.w3.org/2000/svg}"

# ------------------------------------------------------------------ styles
SERIF = "Georgia, 'Times New Roman', serif"
SANS = "'Helvetica Neue', Arial, sans-serif"
OLD = "'Palatino Linotype', 'Book Antiqua', Palatino, Georgia, serif"
MONO = "'Courier New', Courier, monospace"

STYLES = {
    "topographic": dict(desc="hypsometric tints, hillshade, depth-tinted sea", land="hypso", sea=("#d4ebf7", "#7fb0d4"),
                        shade=0.6, coast="#3a5a70", river="#3d7cc0", lake="#a8d0ea", roads=("#b03a2e", "#c0703a", "#8a5a3a"),
                        dot="#222222", ink="#1e1e1e", halo="#ffffff", font=SANS, paper="#ffffff"),
    "atlas": dict(desc="biome colours, soft hillshade, flat sea, serif labels", land="biome", sea=("#b6d6ec", "#b6d6ec"),
                  shade=0.45, coast="#24343c", river="#2f6fa8", lake="#9cc6e4", roads=("#7a3b1d", "#8a5a3a", "#8a5a3a"),
                  dot="#222222", ink="#222222", halo="#ffffff", font=SERIF, paper="#ffffff"),
    "satellite": dict(desc="dark natural colour with strong relief, white labels", land="sat", sea=("#24507a", "#0e2740"),
                      shade=0.85, coast="#0e2232", river="#2a5d8a", lake="#1f4a70", roads=("#d8c8a8", "#c8b898", "#a89878"),
                      dot="#ffffff", ink="#ffffff", halo="#101820", font=SANS, paper="#0e2740"),
    "ink-and-parchment": dict(desc="parchment land, ink lines, old serif", land="flat", landc="#ecdcb0", sea=("#d9c896", "#cbb680"),
                              shade=0.35, coast="#3b2a1a", river="#3b2a1a", lake="#d9c896", roads=("#5a3b22", "#5a3b22", "#7a5a3a"),
                              dot="#3b2a1a", ink="#2b1d10", halo="#ecdcb0", font=OLD, paper="#e2d0a0",
                              period=1600),  # early-modern look: check lints conventions younger than 1600
    "blueprint": dict(desc="white line work on blueprint blue, monospace", land="flat", landc="#2c66aa", sea=("#1d4e89", "#1d4e89"),
                      shade=0.15, coast="#e8f1fb", river="#cfe2f8", lake="#1d4e89", roads=("#ffffff", "#e0ecfa", "#c0d4ee"),
                      dot="#ffffff", ink="#ffffff", halo="#1d4e89", font=MONO, mono=True, grid="#5d8cc4", paper="#1d4e89"),
    "star-chart": dict(desc="night palette with a decorative star field (real stars: mpw.py sky)", land="flat", landc="#1b2348", sea=("#0b1026", "#0b1026"),
                       shade=0.25, coast="#c9d4ff", river="#8fa2e8", lake="#0b1026", roads=("#c9d4ff", "#a8b6ee", "#8090c8"),
                       dot="#ffe9a8", ink="#e9ecff", halo="#0b1026", font=SANS, stars=True, paper="#0b1026"),
    "fantasy": dict(desc="hand-drawn fantasy map: drawn peaks, hills and trees, shore ripples, aged parchment, compass rose",
                    land="parch", landc="#f0e2bd", sea=("#e2d2a6", "#e2d2a6"), shade=0.0, coast="#2b1d10",
                    river="#46607a", lake="#d9d2ac", roads=("#8a3a24", "#8a3a24", "#9a5a3a"), dot="#2b1d10",
                    ink="#2b1d10", halo="#f0e2bd", font=OLD, paper="#e2d2a6", fantasy=True),
}
# limned: the fantasy look with limned colour, a wash laid only in a band along the coast and fading inland,
# as on hand-coloured printed atlases (technique harvest, blog 2026-12, lord-of-the-maps; idea only).
STYLES["limned"] = dict(STYLES["fantasy"], desc="fantasy map with limned colour: a green wash only along the coasts, "
                       "fading inland, as on hand-coloured atlases", limn="#9fb87a", limn_px=14)

# koppen: land coloured by Koppen-Geiger class (climate model 2, seasonal rain), the usual Peel et al. 2007 colours
STYLES["koppen"] = dict(STYLES["atlas"], desc="land by Koppen-Geiger climate class (climate model 2 worlds)",
                        land="koppen", font=SANS)
KOPPEN_COL = {"Af": "#0000ff", "Am": "#0078ff", "Aw": "#46aafa", "BWh": "#ff0000", "BWk": "#ff9696",
              "BSh": "#f5a500", "BSk": "#ffdc64", "Csa": "#ffff00", "Csb": "#c8c800", "Csc": "#969600",
              "Cwa": "#96ff96", "Cwb": "#64c864", "Cwc": "#329632", "Cfa": "#c8ff50", "Cfb": "#64ff50",
              "Cfc": "#32c800", "Dsa": "#ff00ff", "Dsb": "#c800c8", "Dsc": "#963296", "Dsd": "#966496",
              "Dwa": "#aaafff", "Dwb": "#5a78dc", "Dwc": "#4b50b4", "Dwd": "#320087", "Dfa": "#00ffff",
              "Dfb": "#37c8ff", "Dfc": "#007d7d", "Dfd": "#00465f", "ET": "#b2b2b2", "EF": "#666666"}
KOPPEN_KEYS = sorted(KOPPEN_COL)


def koppen_cells(rc, m):
    """Koppen class per mesh cell (None on sea and lakes); needs a climate model 2 world (trange)."""
    if not m.get("trange"):
        raise ValueError("--style koppen needs a climate model 2 world (made with 0.25 or later, not --climate-model 1)")
    lt, lb = rc["params"]["lat_top"], rc["params"]["lat_bottom"]
    dw, de = G.coast_distances(m, G.climate_km_per_unit(lt, lb, m))
    out = []
    for c in range(len(m["x"])):
        if m["ocean"][c] or m["lake"][c] >= 0:
            out.append(None)
            continue
        lat = G.lat_of(m["y"][c], lt, lb)
        out.append(G.koppen(*G.monthly(m["temp"][c], m["trange"][c], m["prec"][c], lat,
                                       math.exp(-dw[c] / G.MARINE_KM), math.exp(-de[c] / G.MARINE_KM)), lat=lat))
    return out


DEFAULT_STYLE = "topographic"

HYPSO = [(0, "#8fbf7f"), (200, "#b5d38f"), (500, "#e3e2a0"), (1000, "#d9b77a"), (2000, "#b88a5a"),
         (3000, "#a07860"), (4500, "#f2f0ee")]
SAT = {"ocean": "#24507a", "lake": "#1f4a70", "ice": "#e8eef2", "tundra": "#7d7a68", "boreal forest": "#2f4a32",
       "temperate forest": "#36572f", "temperate rainforest": "#2b4d2c", "grassland": "#7d8a4c",
       "shrubland": "#8a7f56", "desert": "#b8a27a", "savanna": "#8f8a4e", "tropical forest": "#2e5228",
       "tropical rainforest": "#24461f"}


def style(name):
    if name not in STYLES:
        raise ValueError("unknown style %r; styles: %s" % (name, ", ".join(sorted(STYLES))))
    return STYLES[name]


# ------------------------------------------------------------------ period lint
# First-use years ("not before") from references/cartography-design.md 1.6 and projections.md 3.14.
# Book facts, not cross-checked; where two sources differ the earlier year is used.
# (convention, year, level, label, period kinds it applies to; None = every kind)
PERIOD_RULES = [
    ("square-grid", 200, "fail", "square scale grid (3rd century, China)", None),
    ("bar-scale", 1275, "fail", "bar scale (Pisan chart, c. 1275)", ("map", "chart")),
    ("bar-scale", 1400, "fail", "bar scale on a mappa mundi (15th century)", ("mappa",)),
    ("rhumb-lines", 1300, "fail", "rhumb-line network (late 13th century)", None),
    ("compass-rose", 1375, "fail", "drawn compass rose (1375)", None),
    ("graticule", 1400, "fail", "graticule (15th century, Ptolemy in Latin)", ("map", "mappa")),
    ("graticule", 1500, "fail", "graticule on a sea chart (16th century)", ("chart",)),
    ("latitude-scale", 1500, "fail", "latitude scale on a sea chart (16th century)", None),
    ("mercator", 1569, "fail", "Mercator projection (1569)", None),
    ("land-contours", 1791, "fail", "land contours (1791)", None),
    ("hachures", 1799, "fail", "hachures as a system (1799)", None),
    ("elevation-tints", 1804, "fail", "elevation by tone or tint (1804)", None),
    ("mollweide", 1805, "fail", "Mollweide projection (1805)", None),
    ("albers", 1805, "fail", "Albers equal-area conic (about 1805)", None),
    ("ratio-scale", 1806, "fail", "ratio scale 1:N (1806)", None),
    ("dot-map", 1830, "fail", "dot map (1830)", None),
    ("shaded-area", 1831, "fail", "shaded-area map (1831)", None),
    ("flow-lines", 1837, "fail", "flow lines (1837)", None),
    ("greenwich", 1884, "warn", "Greenwich as prime meridian (1884)", None),
    ("robinson", 1963, "fail", "Robinson projection (1963)", None),
    # Sky charts (kind "sky"): Kanas, Star Maps (3rd ed., 2019), cross-checked where noted in RESEARCH.md.
    # A year that is "first major atlas" rather than first use, or that sources dispute, is warn only.
    ("magnitude-scale", -150, "fail", "magnitude classes 1-6 (Hipparchus, c. 150 BC at the earliest)", ("sky",)),
    ("magnitude-scale", 150, "warn", "magnitude classes 1-6 (Ptolemy, c. 150 AD; the Hipparchus date is disputed)", ("sky",)),
    ("ecliptic-grid", -150, "fail", "ecliptic coordinates (Hipparchus, c. 150 BC at the earliest)", ("sky",)),
    ("ecliptic-grid", 150, "warn", "ecliptic coordinates (Ptolemy's catalogue, c. 150 AD)", ("sky",)),
    ("stereographic", 1515, "warn", "stereographic star hemispheres (printed by 1515; older on astrolabes)", ("sky",)),
    ("bayer-letters", 1603, "fail", "Bayer Greek letters (Uranometria, 1603)", ("sky",)),
    ("trapezoidal", 1603, "warn", "trapezoidal star-map projection (Bayer, 1603)", ("sky",)),
    ("equatorial-grid", 1729, "warn", "equatorial grid as the main grid (Flamsteed's atlas, 1729; earlier atlases exist)", ("sky",)),
    ("sinusoidal", 1729, "warn", "sinusoidal star-map projection (Flamsteed, 1729)", ("sky",)),
    ("flamsteed-numbers", 1712, "fail", "Flamsteed numbers (an early numbering in Halley's unauthorised 1712 edition)", ("sky",)),
    ("flamsteed-numbers", 1765, "warn", "Flamsteed numbers as used today (in print by 1765; absent from Flamsteed's own 1725/1729 works)", ("sky",)),
    ("flamsteed-numbers", 1783, "warn", "Flamsteed numbers (often dated to Lalande's 1783 edition)", ("sky",)),
    ("constellation-boundaries", 1801, "warn", "drawn constellation boundaries (Bode, 1801)", ("sky",)),
    ("conic", 1801, "warn", "conic star-map projection (Bode, 1801)", ("sky",)),
    ("stick-figures", 1831, "warn", "stick-figure constellation lines (1831)", ("sky",)),
    ("bd-numbers", 1859, "fail", "Bonner Durchmusterung numbers (published 1859-1862)", ("sky",)),
    ("ngc", 1888, "fail", "NGC numbers (Dreyer, 1888)", ("sky",)),
    ("ic", 1895, "fail", "IC numbers (1895)", ("sky",)),
    ("hd-numbers", 1918, "fail", "Henry Draper numbers (1918-1924)", ("sky",)),
    ("iau-88", 1922, "fail", "the IAU list of 88 constellations (1922)", ("sky",)),
    ("iau-boundaries", 1930, "fail", "IAU constellation boundaries (Delporte, 1930)", ("sky",)),
    ("epoch-2000", 1981, "warn", "a chart plotted for epoch 2000.0 (Tirion, 1981)", ("sky",)),
]
PERIOD_KINDS = ("map", "chart", "mappa", "sky")
PERIOD_CONVENTIONS = sorted({r[0] for r in PERIOD_RULES})


def map_conventions(style_name=DEFAULT_STYLE, rc=None):
    """Conventions the renderer draws on a world or region map in this style."""
    st = style(style_name)
    used = {"bar-scale", "compass-rose"}  # render_parts always draws a scale bar and a north arrow
    if st.get("land") == "hypso":
        used.add("elevation-tints")
    if st.get("grid"):
        used.add("square-grid")
    proj = ((rc or {}).get("projection") or {})
    name = str(proj.get("name") or proj.get("kind") or "").lower()
    if name in PERIOD_CONVENTIONS:
        used.add(name)
    return used


def style_bars(style_name):
    """Bars about the style itself: the star-chart dots come from no catalogue."""
    if style(style_name).get("stars"):
        return [("style %s: decorative stars" % style_name, True,
                 "WARN decorative star field, not a sky chart; for real stars use `mpw.py sky`")]
    return []


def period_lint(conventions, year, kind="map"):
    """List every convention younger than YEAR. Returns check bars (name, ok, detail)."""
    if kind not in PERIOD_KINDS:
        raise ValueError("unknown period kind %r; kinds: %s" % (kind, ", ".join(PERIOD_KINDS)))
    bad = sorted(set(conventions) - set(PERIOD_CONVENTIONS))
    if bad:
        raise ValueError("unknown convention(s) %s; known: %s" % (", ".join(bad), ", ".join(PERIOD_CONVENTIONS)))
    fails, warns = [], []
    for conv, since, level, label, kinds in PERIOD_RULES:
        if conv in conventions and (kinds is None or kind in kinds) and year < since:
            (fails if level == "fail" else warns).append(label)
    bars = [("period %d (%s): nothing younger than the year" % (year, kind), not fails,
             "; ".join(fails) if fails else "%d conventions checked" % len(set(conventions)))]
    if warns:
        bars.append(("period %d: warnings" % year, True, "WARN " + "; ".join(warns)))
    return bars


# ------------------------------------------------------------------ text metrics
# Advance widths in em. Deliberately on the wide side of common serif and sans faces,
# so a label measured here is never shorter than it draws. Not copied from any font.
_NARROW = set("il.,;:'|!`")
_SEMI = set("fjrtI()[]-\" ")
_WIDE = set("mwMW@")
_CAPS_WIDE = set("ABCDGHKNOQRUVXY&")


def em_width(ch):
    if ch in _NARROW:
        return 0.37
    if ch in _SEMI:
        return 0.48
    if ch in _WIDE:
        return 1.0
    if ch.isupper():
        return 0.84 if ch in _CAPS_WIDE else 0.74
    if ch.isdigit():
        return 0.64
    return 0.64


class TTFMetrics:
    """Advance widths from a TrueType file's cmap (format 4) and hmtx tables."""

    def __init__(self, path):
        with open(path, "rb") as f:
            data = f.read()
        num = struct.unpack(">H", data[4:6])[0]
        tabs = {}
        for i in range(num):
            tag, _, off, ln = struct.unpack(">4sIII", data[12 + 16 * i:28 + 16 * i])
            tabs[tag.decode("latin-1")] = (off, ln)
        for t in ("head", "hhea", "hmtx", "cmap"):
            if t not in tabs:
                raise ValueError("%s: no %s table (not a TrueType font?)" % (path, t))
        self.upem = struct.unpack(">H", data[tabs["head"][0] + 18:tabs["head"][0] + 20])[0]
        nh = struct.unpack(">H", data[tabs["hhea"][0] + 34:tabs["hhea"][0] + 36])[0]
        ho = tabs["hmtx"][0]
        self.adv = [struct.unpack(">H", data[ho + 4 * i:ho + 4 * i + 2])[0] for i in range(nh)]
        co = tabs["cmap"][0]
        sub = None
        for i in range(struct.unpack(">H", data[co + 2:co + 4])[0]):
            pid, eid, off = struct.unpack(">HHI", data[co + 4 + 8 * i:co + 12 + 8 * i])
            if pid == 3 and eid in (1, 0) and struct.unpack(">H", data[co + off:co + off + 2])[0] == 4:
                sub = co + off
                break
        if sub is None:
            raise ValueError("%s: no Windows Unicode cmap format 4" % path)
        segx2 = struct.unpack(">H", data[sub + 6:sub + 8])[0]
        n = segx2 // 2
        ends = struct.unpack(">%dH" % n, data[sub + 14:sub + 14 + segx2])
        p = sub + 16 + segx2
        starts = struct.unpack(">%dH" % n, data[p:p + segx2])
        deltas = struct.unpack(">%dh" % n, data[p + segx2:p + 2 * segx2])
        ro = p + 2 * segx2
        ranges = struct.unpack(">%dH" % n, data[ro:ro + segx2])
        self.cmap = {}
        for k in range(n):
            for c in range(starts[k], min(ends[k], 0x2FF) + 1):
                if ranges[k] == 0:
                    g = (c + deltas[k]) & 0xFFFF
                else:
                    a = ro + 2 * k + ranges[k] + 2 * (c - starts[k])
                    g = struct.unpack(">H", data[a:a + 2])[0]
                    if g:
                        g = (g + deltas[k]) & 0xFFFF
                self.cmap[c] = g

    def em(self, ch):
        g = self.cmap.get(ord(ch), 0)
        return self.adv[min(g, len(self.adv) - 1)] / self.upem


def text_width(text, size, ls=0.0, mono=False, metrics=None):
    if mono:
        em = 0.62 * len(text)
    elif metrics is not None:
        em = sum(metrics.em(c) for c in text)
    else:
        em = sum(em_width(c) for c in text)
    return em * size + ls * max(0, len(text) - 1)


ASC, DESC = 0.80, 0.26   # of font size, above and below the baseline


def text_box(x, y, size, text, anchor="start", angle=0.0, ls=0.0, pad=0.0, mono=False, metrics=None):
    """Axis-aligned box (x0, y0, x1, y1) of a label, rotated about (x, y) when angle != 0."""
    w = text_width(text, size, ls, mono, metrics)
    dx0 = {"start": 0.0, "middle": -w / 2, "end": -w}[anchor]
    pts = [(dx0 - pad, -ASC * size - pad), (dx0 + w + pad, -ASC * size - pad),
           (dx0 + w + pad, DESC * size + pad), (dx0 - pad, DESC * size + pad)]
    if angle:
        ca, sa = math.cos(math.radians(angle)), math.sin(math.radians(angle))
        pts = [(px * ca - py * sa, px * sa + py * ca) for px, py in pts]
    xs = [x + p[0] for p in pts]
    ys = [y + p[1] for p in pts]
    return (min(xs), min(ys), max(xs), max(ys))


def overlap(a, b):
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


# ------------------------------------------------------------------ loading
def load(d):
    rc = G.load(d, "recipe.json")
    m = G.load(d, "mesh.json")
    fc = G.load(d, "features.geojson")
    return rc, m, fc["features"]


def _frame(rc):
    x0, y0, x1, y1 = rc["extent"]
    s = W / (x1 - x0)
    return x0, y0, s, (y1 - y0) * s


def _to_px(c, x0, y0, s):
    return ((c[0] / 1000.0 - x0) * s, (G.WORLD - c[1] / 1000.0 - y0) * s)


# ------------------------------------------------------------------ land raster
def _ramp(stops, v):
    if v <= stops[0][0]:
        return G.hex_rgb(stops[0][1])
    for (a, ca), (b, cb) in zip(stops, stops[1:]):
        if v <= b:
            t = (v - a) / (b - a)
            p, q = G.hex_rgb(ca), G.hex_rgb(cb)
            return tuple(int(round(p[i] + (q[i] - p[i]) * t)) for i in range(3))
    return G.hex_rgb(stops[-1][1])


def _parch_field(seed, Hh, Wd):
    """Aged-paper brightness per pixel: soft mottling, a few stains, grain and a vignette. Seeded."""
    import random
    rng = random.Random(seed * 7919 + 17)
    n = 12
    grid = [[rng.uniform(-1.0, 1.0) for _ in range(n + 1)] for _ in range(n + 1)]
    stains = [(rng.random(), rng.random(), rng.uniform(0.04, 0.12), rng.uniform(0.04, 0.09)) for _ in range(5)]
    out = []
    for r in range(Hh):
        v = r / max(1, Hh - 1)
        gy = v * n
        iy = min(int(gy), n - 1)
        fy = gy - iy
        fy = fy * fy * (3 - 2 * fy)
        row = []
        for c in range(Wd):
            u = c / max(1, Wd - 1)
            gx = u * n
            ix = min(int(gx), n - 1)
            fx = gx - ix
            fx = fx * fx * (3 - 2 * fx)
            g0, g1 = grid[iy], grid[iy + 1]
            a = g0[ix] + (g0[ix + 1] - g0[ix]) * fx
            b = g1[ix] + (g1[ix + 1] - g1[ix]) * fx
            k = 1.0 + 0.035 * (a + (b - a) * fy)
            for sx, sy, sr, sk in stains:
                d2 = ((u - sx) ** 2 + (v - sy) ** 2) / (sr * sr)
                if d2 < 1.0:
                    k -= sk * (1.0 - d2) ** 2
            e = max(abs(u - 0.5), abs(v - 0.5)) * 2.0
            if e > 0.55:
                k -= 0.22 * ((e - 0.55) / 0.45) ** 2
            k += rng.uniform(-0.025, 0.025)
            row.append(k)
        out.append(row)
    return out


def coast_distance(Z, cap):
    """Chessboard distance in raster cells from each land cell to the nearest sea cell, capped at cap."""
    Hh, Wd = len(Z), len(Z[0])
    D = [[0 if Z[r][c] < 0 else cap for c in range(Wd)] for r in range(Hh)]
    front = [(r, c) for r in range(Hh) for c in range(Wd) if Z[r][c] < 0]
    k = 0
    while front and k < cap - 1:
        k += 1
        nxt = []
        for r, c in front:
            for rr in (r - 1, r, r + 1):
                if 0 <= rr < Hh:
                    row = D[rr]
                    for cc in (c - 1, c, c + 1):
                        if 0 <= cc < Wd and row[cc] > k:
                            row[cc] = k
                            nxt.append((rr, cc))
        front = nxt
    return D


def _limned_rows(Z, P, lc, sc, limn, band):
    """Parchment rows with limned colour: full wash at the coast, fading to bare paper `band` cells inland."""
    band = max(2, band)
    D = coast_distance(Z, band)
    rows = []
    for r in range(len(Z)):
        out = bytearray()
        for c in range(len(Z[0])):
            if Z[r][c] < 0:
                col = sc
            else:
                t = max(0.0, 1.0 - D[r][c] / float(band)) ** 1.5 * 0.85
                col = tuple(a + (b - a) * t for a, b in zip(lc, limn))
            out += bytes(max(0, min(255, int(ch * P[r][c]))) for ch in col)
        rows.append(out)
    return rows


def land_rows(rc, m, st, keep=None):
    """RGB rows of the land and sea raster for a style, with Horn hillshade.

    keep: optional dict that receives the height grid Z and pixel size px.
    """
    x0, y0, x1, y1 = rc["extent"]
    M = dict(X=m["x"], Y=m["y"], tris=G._tris(m))
    R = int(rc["params"].get("raster_px", 512))
    if st["land"] == "parch":
        R = max(R, 768)
    kop = None
    if st["land"] == "koppen":
        kc = koppen_cells(rc, m)
        n, nx = len(kc), m["nx"]
        # a land pixel next to the coast may take its nearest corner from a sea cell: give sea cells the class
        # of a land neighbour so the coast does not fringe in the first class's colour
        fill = [k or next((kc[j] for j in (c - 1, c + 1, c - nx, c + nx) if 0 <= j < n and kc[j]), "EF")
                for c, k in enumerate(kc)]
        kop = [KOPPEN_KEYS.index(k) for k in fill]
    Z, B, px = G.raster(M, m["h"], kop or m["biome"], x0, y0, x1, y1, R)
    Hh, Wd = len(Z), len(Z[0])
    if keep is not None:
        keep.update(Z=Z, px=px)
    if st["land"] == "parch":
        P = _parch_field(rc["seed"], Hh, Wd)
        lc, sc = G.hex_rgb(st["landc"]), G.hex_rgb(st["sea"][0])
        if st.get("limn"):
            return _limned_rows(Z, P, lc, sc, G.hex_rgb(st["limn"]), int(st.get("limn_px", 14) * Wd / 768.0))
        return [bytearray(b for c in range(Wd) for b in
                          (max(0, min(255, int(ch * P[r][c]))) for ch in (lc if Z[r][c] >= 0 else sc)))
                for r in range(Hh)]
    biome_rgb = [G.hex_rgb(b[1]) for b in G.BIOMES]
    kop_rgb = [G.hex_rgb(KOPPEN_COL[k]) for k in KOPPEN_KEYS]
    sat_rgb = [G.hex_rgb(SAT.get(b[0], b[1])) for b in G.BIOMES]
    sea_hi, sea_lo = st["sea"]
    flat = G.hex_rgb(st.get("landc", "#cccccc"))
    shade = st["shade"]
    zf = G.ELEV_LAND / 1000.0 * 6.0
    zen, az = math.radians(45), math.radians(135)
    hyp = {}
    rows = []
    for r in range(Hh):
        r0, r1, r2 = Z[max(r - 1, 0)], Z[r], Z[min(r + 1, Hh - 1)]
        out = bytearray()
        for c in range(Wd):
            z = r1[c]
            if z < 0:
                out += bytes(_ramp([(-1.0, sea_lo), (0.0, sea_hi)], max(-1.0, z * 1.5)))
                continue
            mode = st["land"]
            if mode == "hypso":
                k = int(G.elev_m(z) // 25)
                col = hyp.get(k)
                if col is None:
                    col = hyp[k] = _ramp(HYPSO, k * 25)
            elif mode == "biome":
                col = biome_rgb[B[r][c]]
            elif mode == "koppen":
                col = kop_rgb[B[r][c]]
            elif mode == "sat":
                col = sat_rgb[B[r][c]]
            else:
                col = flat
            cl, cr = max(c - 1, 0), min(c + 1, Wd - 1)
            dzdx = ((r0[cr] + 2 * r1[cr] + r2[cr]) - (r0[cl] + 2 * r1[cl] + r2[cl])) / (8 * px) * zf
            dzdy = ((r2[cl] + 2 * r2[c] + r2[cr]) - (r0[cl] + 2 * r0[c] + r0[cr])) / (8 * px) * zf
            slope = math.atan(math.hypot(dzdx, dzdy))
            aspect = math.atan2(dzdy, -dzdx)
            v = math.cos(zen) * math.cos(slope) + math.sin(zen) * math.sin(slope) * math.cos(az - aspect)
            k = 1.0 - shade + shade * (0.45 + 0.75 * max(0.0, v))
            out += bytes(max(0, min(255, int(ch * k))) for ch in col)
        rows.append(out)
    return rows


# ------------------------------------------------------------------ labels
LABEL_SPEC = {  # kind: size, letter-spacing, upper, italic, priority
    "realm": (22, 4.0, True, False, -1),
    "ocean": (22, 4.0, False, True, 1), "sea": (16, 2.0, False, True, 3), "land": (20, 4.0, True, False, 2),
    "range": (12, 2.5, True, False, 5), "city": (15, 0.0, False, False, 0), "town": (12, 0.0, False, False, 4),
    "village": (9.5, 0.0, False, False, 7), "river": (10.5, 0.5, False, True, 6),
}
BORDER_COL = "#7b2d62"  # realm borders: a plum no road, river or coast uses
INITIAL_K, INITIAL_RED = 1.55, "#9a2418"  # fantasy title initial: size factor and vermilion ink
DOT = {"city": 4.5, "town": 3.2, "village": 2.0}


def _river_spots(pts, need, maxdev=3.5):
    """Straight-enough stretches of a polyline at least `need` px long, middle first."""
    out = []
    n = len(pts)
    for i in range(n - 1):
        for j in range(i + 1, n):
            ax, ay = pts[i]
            bx, by = pts[j]
            L = math.hypot(bx - ax, by - ay)
            if L < need:
                continue
            dev = 0.0
            for k in range(i + 1, j):
                px, py = pts[k]
                dev = max(dev, abs((bx - ax) * (ay - py) - (ax - px) * (by - ay)) / L)
            if dev <= maxdev:
                out.append((abs((i + j) / 2 - (n - 1) / 2), i, j))
            break
    out.sort()
    return [(pts[i], pts[j]) for _, i, j in out]


ARC_MAX, TILT_MAX = 60.0, 45.0  # region names: arc sweep and tilt limits in degrees
ARC_TILTS = (0.0, -15.0, 15.0, -30.0, 30.0, -45.0, 45.0)


def arc_sweep(text, size, ls=0.0, mono=False, metrics=None):
    """Arc sweep in degrees for a spaced region name: grows with its length, never past ARC_MAX."""
    w = text_width(text, size, ls, mono, metrics)
    return min(ARC_MAX, 3.0 * w / size)


def arc_offsets(text, size, sweep, ls=0.0, mono=False, metrics=None):
    """Per-letter (y drop, rotation) that bend a middle-anchored line onto a circular arc of `sweep` degrees.

    The middle stays on the baseline, the ends drop, so the name bows up like a ridge. Returns (dys, rots, sag):
    absolute drops in px, rotations in degrees, and the sagitta (largest drop)."""
    w = text_width(text, size, ls, mono, metrics)
    if sweep <= 0 or w <= 0 or not text:
        return [0.0] * len(text), [0.0] * len(text), 0.0
    R = w / math.radians(sweep)
    dys, rots, u = [], [], -w / 2.0
    for ch in text:
        cw = text_width(ch, size, 0.0, mono, metrics)
        th = (u + cw / 2.0) / R
        dys.append(R * (1.0 - math.cos(th)))
        rots.append(math.degrees(th))
        u += cw + ls
    return dys, rots, R * (1.0 - math.cos(math.radians(sweep) / 2.0))


def _inked_attrs(seed, text, size, arc=None):
    """Hand-inked lettering for the fantasy style: each letter sits a little off the baseline and leans a little.
    Technique from 'Making a fantasy map like a 16th-century atlas' (Sprite Fusion blog, 2026), written fresh.
    Seeded by map seed and text, so the same map gives the same SVG. Shifts stay inside the label halo pad:
    dy per letter within +-4% of the font size (relative steps, so the line wanders back), tilt within +-3 deg."""
    import hashlib
    import random
    h = int(hashlib.sha1(("%d|%s" % (seed, text)).encode("utf-8")).hexdigest()[:12], 16)
    rng = random.Random(h)
    amp = 0.04 * size
    ady, arot = arc if arc else ([0.0] * len(text), [0.0] * len(text))
    pos, prev, dys, rots = 0.0, 0.0, [], []
    for j, _ in enumerate(text):
        nxt = max(-amp, min(amp, pos + rng.uniform(-0.6, 0.6) * amp))
        y = nxt + ady[j]
        dys.append("%.2f" % (y - prev))
        pos, prev = nxt, y
        rots.append("%.1f" % (rng.uniform(-3.0, 3.0) + arot[j]))
    return ['dy="%s"' % " ".join(dys), 'rotate="%s"' % " ".join(rots)]


def place_labels(features, frame, st, reserved=(), metrics=None):
    """Greedy placement in priority order. Returns (placed, dropped).

    Each placed label: dict(text, x, y, size, anchor, angle, ls, italic, box, kind).
    """
    x0, y0, s, Hs = frame
    mono = st.get("mono", False)
    pad = 1.5
    lim = (MARGIN, MARGIN, W - MARGIN, Hs - MARGIN)
    obstacles = list(reserved)
    cands = []
    rivers = {}
    for f in features:
        pr = f["properties"]
        k = pr["kind"]
        if k == "settlement":
            p = _to_px(f["geometry"]["coordinates"], x0, y0, s)
            r = DOT[pr["rank"]]
            obstacles.append((p[0] - r - 1, p[1] - r - 1, p[0] + r + 1, p[1] + r + 1))
            cands.append((LABEL_SPEC[pr["rank"]][4], -pr.get("score", 0), pr["name"], pr["rank"], p, r))
        elif k == "realm":
            cands.append((LABEL_SPEC[k][4], -pr["cells"], pr["name"], k, _to_px(f["geometry"]["coordinates"], x0, y0, s), 0))
        elif k in ("ocean", "sea", "land", "range") and pr.get("name"):
            cands.append((LABEL_SPEC[k][4], 0, pr["name"], k, _to_px(f["geometry"]["coordinates"], x0, y0, s), 0))
        elif k == "river" and pr.get("name"):
            pts = [_to_px(c, x0, y0, s) for c in f["geometry"]["coordinates"]]
            L = sum(math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(pts, pts[1:]))
            if L > rivers.get(pr["name"], (0,))[0]:
                rivers[pr["name"]] = (L, pts)
    for name in sorted(rivers):
        cands.append((LABEL_SPEC["river"][4], -rivers[name][0], name, "river", rivers[name][1], 0))
    cands.sort(key=lambda c: (c[0], c[1], c[2]))
    placed, dropped = [], []

    def free(box):
        if box[0] < lim[0] or box[1] < lim[1] or box[2] > lim[2] or box[3] > lim[3]:
            return False
        for b in obstacles:
            if overlap(box, b):
                return False
        return True

    arced = bool(st.get("fantasy"))
    for _, _, name, kind, p, r in cands:
        size, ls, upper, italic, _ = LABEL_SPEC[kind]
        text = name.upper() if upper else name
        opts = []
        sweep = sag = 0.0
        if arced and kind in ("land", "range"):
            sweep = arc_sweep(text, size, ls, mono, metrics)
            sag = arc_offsets(text, size, sweep, ls, mono, metrics)[2]
        if kind in DOT:
            g = r + 2.5
            cy = size * (ASC - DESC) / 2
            opts = [(p[0] + g, p[1] + cy, "start", 0), (p[0] - g, p[1] + cy, "end", 0),
                    (p[0], p[1] - g - DESC * size, "middle", 0), (p[0], p[1] + g + ASC * size, "middle", 0),
                    (p[0] + g * 0.8, p[1] - g * 0.8, "start", 0), (p[0] - g * 0.8, p[1] - g * 0.8, "end", 0),
                    (p[0] + g * 0.8, p[1] + g * 0.8 + ASC * size, "start", 0),
                    (p[0] - g * 0.8, p[1] + g * 0.8 + ASC * size, "end", 0)]
        elif kind == "river":
            need = text_width(text, size, ls, mono, metrics) + 12
            for a, b in _river_spots(p, need)[:12]:
                ang = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
                if ang > 90:
                    ang -= 180
                elif ang < -90:
                    ang += 180
                mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
                nxp, nyp = math.sin(math.radians(ang)), -math.cos(math.radians(ang))
                off = size * 0.45
                opts.append((mx + nxp * off, my + nyp * off, "middle", round(ang, 1)))
        else:
            hgt = size * 1.6
            ww = text_width(text, size, ls, mono, metrics)
            base = (p[0], p[1] + size * 0.3)
            opts = [base] + [(base[0] + dx * ww * 0.35, base[1] + dy * hgt)
                             for dx, dy in ((0, -1), (0, 1), (-1, 0), (1, 0), (-1, -1), (1, -1), (-1, 1), (1, 1),
                                            (0, -2), (0, 2))]
            opts = [(o[0], o[1], "middle", 0) for o in opts]
            if sweep:  # arced names try tilts at the anchor point first, the straight shifts after
                opts = [(opts[0][0], opts[0][1], "middle", t) for t in ARC_TILTS] + opts[1:]
        for x, y, anchor, ang in opts:
            x, y = round(x, 1), round(y, 1)
            box = text_box(x, y, size, text, anchor, ang, ls, pad + sag, mono, metrics)
            if free(box):
                obstacles.append(box)
                placed.append(dict(text=text, x=x, y=y, size=size, anchor=anchor, angle=ang, ls=ls, italic=italic,
                                   box=box, kind=kind, arc=round(sweep, 1)))
                break
        else:
            dropped.append(dict(text=text, kind=kind))
    return placed, dropped


# ------------------------------------------------------------------ furniture
def _nice(target):
    e = 10 ** math.floor(math.log10(target))
    for k in (5, 2, 1):
        if k * e <= target:
            return k * e
    return e


def scale_bar(frame, rc, st):
    x0, y0, s, Hs = frame
    ku = rc["params"].get("km_per_unit") or 1.0      # an imported map can state its real scale
    kmpx = ku / s
    km = _nice(180 * kmpx)
    L = km * s / ku
    bx, by = W - MARGIN - 12 - L, Hs - MARGIN - 16
    box = (bx - 8, by - 22, W - MARGIN, Hs - MARGIN)
    ink, halo = st["ink"], st["halo"]
    o = ['<g class="scalebar" font-family="%s" font-size="11" fill="%s">' % (escape(st["font"], {"'": "&apos;"}), ink),
         '<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="%s" fill-opacity="0.75"/>'
         % (box[0], box[1], box[2] - box[0], box[3] - box[1], halo)]
    for i in range(4):
        o.append('<rect x="%.1f" y="%.1f" width="%.1f" height="5" fill="%s" stroke="%s" stroke-width="0.8"/>'
                 % (bx + i * L / 4, by, L / 4, ink if i % 2 == 0 else halo, ink))
    o.append('<text x="%.1f" y="%.1f">0</text>' % (bx - 3, by - 4))
    o.append('<text x="%.1f" y="%.1f" text-anchor="end">%g km</text>' % (bx + L + 6, by - 4, km))
    o.append("</g>")
    return o, box, km


def north_arrow(frame, st):
    x = W - MARGIN - 18
    y = MARGIN + 10
    box = (x - 14, y - 4, x + 14, y + 44)
    o = ['<g class="north">',
         '<rect x="%.1f" y="%.1f" width="28" height="48" fill="%s" fill-opacity="0.75"/>' % (box[0], box[1], st["halo"]),
         '<path d="M%.1f %.1fL%.1f %.1fL%.1f %.1fZ" fill="%s"/>' % (x, y + 14, x - 7, y + 38, x, y + 32, st["ink"]),
         '<path d="M%.1f %.1fL%.1f %.1fL%.1f %.1fZ" fill="none" stroke="%s" stroke-width="0.8"/>'
         % (x, y + 14, x + 7, y + 38, x, y + 32, st["ink"]),
         '<text x="%.1f" y="%.1f" text-anchor="middle" font-family="%s" font-size="12" font-weight="bold" fill="%s">N</text>'
         % (x, y + 10, escape(st["font"], {"'": "&apos;"}), st["ink"]),
         "</g>"]
    return o, box


def legend_entries(features, m, st, rc):
    """The symbols actually drawn on this map, in drawing order."""
    kinds = {}
    for f in features:
        pr = f["properties"]
        k = pr["kind"]
        if k in ("road", "track"):
            kinds.setdefault("road:" + pr.get("rank", "minor"), True)
        elif k == "settlement":
            kinds.setdefault("settlement:" + pr["rank"], True)
        elif k == "lake" and f["geometry"]["coordinates"]:
            kinds["lake"] = True
        elif k in ("river", "coast"):
            kinds[k] = True
    ent = []
    if st["land"] in ("biome", "sat"):
        land = [h for h, o in zip(m["h"], m["ocean"]) if not o]
        seen = sorted(set(b for b, o, l in zip(m["biome"], m["ocean"], m["lake"]) if not o and l < 0))
        pal = SAT if st["land"] == "sat" else {}
        for b in seen:
            nm, col = G.BIOMES[b]
            ent.append(dict(kind="swatch", label=nm, fill=pal.get(nm, col)))
    elif st["land"] == "koppen":
        for k in sorted(set(k for k in koppen_cells(rc, m) if k)):
            ent.append(dict(kind="swatch", label=k, fill=KOPPEN_COL[k]))
    elif st["land"] == "hypso":
        top = max([G.elev_m(h) for h, o in zip(m["h"], m["ocean"]) if not o] or [0])
        for (a, c), nxt in zip(HYPSO, HYPSO[1:] + [(None, None)]):
            if a <= top:
                ent.append(dict(kind="swatch", label="%d m+" % a if nxt[0] is None or nxt[0] > top
                                else "%d-%d m" % (a, nxt[0]), fill=c))
    else:
        ent.append(dict(kind="swatch", label="land", fill=st["landc"]))
    ent.append(dict(kind="swatch", label="sea", fill=st["sea"][0]))
    if kinds.get("coast"):
        ent.append(dict(kind="line", label="coast", stroke=st["coast"], width=1.1))
    if kinds.get("river"):
        ent.append(dict(kind="line", label="river", stroke=st["river"], width=1.6))
    if kinds.get("lake"):
        ent.append(dict(kind="swatch", label="lake", fill=st["lake"], stroke=st["river"]))
    for rank, i, lab in (("major", 0, "major road"), ("minor", 1, "minor road"), ("track", 2, "track")):
        if kinds.get("road:" + rank):
            ent.append(dict(kind="line", label=lab, stroke=st["roads"][i], width=(1.6, 1.0, 0.7)[i],
                            dash="3 2" if rank == "track" else ""))
    for rank in ("city", "town", "village"):
        if kinds.get("settlement:" + rank):
            if st.get("fantasy") and rank == "city":
                ent.append(dict(kind="glyph", label=rank, d=castle_d(11, 5, 0.9), fill=st["dot"]))
            else:
                ent.append(dict(kind="dot", label=rank, r=DOT[rank], fill=st["dot"]))
    return ent


def legend_svg(entries, frame, st):
    x0, y0, s, Hs = frame
    row = 15
    h = 22 + row * len(entries)
    w = 12 + 30 + max([text_width(e["label"], 10.5, 0, st.get("mono")) for e in entries] or [0]) + 10
    bx, by = MARGIN, Hs - MARGIN - h
    box = (bx, by, bx + w, by + h)
    f = escape(st["font"], {"'": "&apos;"})
    o = ['<g class="legend" font-family="%s" font-size="10.5" fill="%s">' % (f, st["ink"]),
         '<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="%s" fill-opacity="0.85" stroke="%s" stroke-width="0.6"/>'
         % (bx, by, w, h, st["halo"], st["ink"]),
         '<text x="%.1f" y="%.1f" font-weight="bold">Legend</text>' % (bx + 8, by + 14)]
    for i, e in enumerate(entries):
        y = by + 22 + i * row
        sx = bx + 10
        if e["kind"] == "swatch":
            o.append('<rect x="%.1f" y="%.1f" width="22" height="10" fill="%s" stroke="%s" stroke-width="0.5"/>'
                     % (sx, y, e["fill"], e.get("stroke", st["ink"])))
        elif e["kind"] == "glyph":
            o.append('<path transform="translate(%.1f %.1f)" d="%s" fill="%s" stroke="%s" stroke-width="0.8"/>'
                     % (sx, y, e["d"], e.get("fill", st["halo"]), st["ink"]))
        elif e["kind"] == "line":
            o.append('<path d="M%.1f %.1fh22" stroke="%s" stroke-width="%.1f" fill="none"%s/>'
                     % (sx, y + 5, e["stroke"], e["width"], ' stroke-dasharray="%s"' % e["dash"] if e.get("dash") else ""))
        else:
            o.append('<circle cx="%.1f" cy="%.1f" r="%.1f" fill="%s" stroke="%s" stroke-width="0.8"/>'
                     % (sx + 11, y + 5, e["r"], e["fill"], st["halo"]))
        o.append('<text x="%.1f" y="%.1f">%s</text>' % (sx + 30, y + 9, escape(e["label"])))
    o.append("</g>")
    return o, box


# ------------------------------------------------------------------ fantasy style furniture
FOREST_BIOMES = ("boreal forest", "temperate seasonal forest", "temperate rainforest", "tropical seasonal forest",
                 "tropical rainforest")


def _spaced(cands, gap):
    """Greedy blue-noise pick: keep (x, y, ...) tuples in order, none closer than gap px."""
    cell = {}
    kept = []
    g2 = gap * gap
    for c in cands:
        x, y = c[0], c[1]
        gx, gy = int(x // gap), int(y // gap)
        if any((q[0] - x) ** 2 + (q[1] - y) ** 2 < g2
               for i in (gx - 1, gx, gx + 1) for j in (gy - 1, gy, gy + 1) for q in cell.get((i, j), ())):
            continue
        cell.setdefault((gx, gy), []).append(c)
        kept.append(c)
    return kept


def symbol_scale(s):
    """Symbol size factor from map scale s (px per km): 1 on a world map, up to 2.4 on a close region."""
    return max(1.0, min(2.4, math.sqrt(max(s, 1e-9))))


def _pick(cands, size_of, k=0.62):
    """Variable-gap blue-noise pick: two marks keep at least k * (size_a + size_b) apart."""
    cell = {}
    big = max([size_of(c) for c in cands] or [1.0])
    gs = max(1.0, 2 * k * big)
    kept = []
    for c in cands:
        x, y, r = c[0], c[1], size_of(c)
        gx, gy = int(x // gs), int(y // gs)
        if any((q[0] - x) ** 2 + (q[1] - y) ** 2 < (k * (r + size_of(q))) ** 2
               for i in (gx - 1, gx, gx + 1) for j in (gy - 1, gy, gy + 1) for q in cell.get((i, j), ())):
            continue
        cell.setdefault((gx, gy), []).append(c)
        kept.append(c)
    return kept


PEAK_SHAPES = ("pointed", "notched", "twin", "rounded", "spire")
HUMP = 5        # a plain arch, as many old maps draw their mountains; only when asked for with --peaks


def peak_list(text):
    """'rounded,spire' to the numbers of those outlines, None for the usual mix."""
    if not text:
        return None
    names, out = PEAK_SHAPES + ("hump",), []
    for t in text.split(","):
        if t.strip().lower() not in names:
            raise ValueError("--peaks: no outline %r; there are %s" % (t.strip(), ", ".join(names)))
        out.append(names.index(t.strip().lower()))
    return out


def peak_shape(seed, i):
    """Seeded pick among the five peak outlines for a main peak (foothills stay pointed)."""
    return int(G.u01(seed, 938, i) * len(PEAK_SHAPES)) % len(PEAK_SHAPES)


def peak_sides(shape, lx, rx, y, tx, top, hw):
    """Open outline of a peak from its left foot over the summit to its right foot."""
    ht = y - top
    if shape == HUMP:
        return "M%.1f %.1fC%.1f %.1f %.1f %.1f %.1f %.1fC%.1f %.1f %.1f %.1f %.1f %.1f" % (
            lx, y, lx, y - ht * 0.55, tx - (tx - lx) * 0.55, top, tx, top, tx + (rx - tx) * 0.55, top, rx, y - ht * 0.55, rx, y)
    if shape == 1:  # notched: a step on the west slope
        nx, ny = lx + (tx - lx) * 0.55, top + ht * 0.42
        return "M%.1f %.1fL%.1f %.1fL%.1f %.1fL%.1f %.1fQ%.1f %.1f %.1f %.1f" % (
            lx, y, nx, ny, nx + hw * 0.12, ny + ht * 0.08, tx, top, (tx + rx) / 2 - hw * 0.08, (y + top) / 2, rx, y)
    if shape == 2:  # twin: a lower second summit to the east
        sx, sy = tx + (rx - tx) * 0.5, top + ht * 0.28
        vx, vy = tx + (rx - tx) * 0.25, top + ht * 0.38
        return "M%.1f %.1fQ%.1f %.1f %.1f %.1fL%.1f %.1fL%.1f %.1fL%.1f %.1f" % (
            lx, y, (lx + tx) / 2 + hw * 0.08, (y + top) / 2, tx, top, vx, vy, sx, sy, rx, y)
    if shape == 3:  # rounded: a dome summit
        return "M%.1f %.1fC%.1f %.1f %.1f %.1f %.1f %.1fC%.1f %.1f %.1f %.1f %.1f %.1f" % (
            lx, y, lx + hw * 0.45, top + ht * 0.45, tx - hw * 0.22, top + ht * 0.02, tx, top,
            tx + hw * 0.22, top + ht * 0.02, rx - hw * 0.45, top + ht * 0.45, rx, y)
    return "M%.1f %.1fQ%.1f %.1f %.1f %.1fQ%.1f %.1f %.1f %.1f" % (
        lx, y, (lx + tx) / 2 + hw * 0.08, (y + top) / 2, tx, top, (tx + rx) / 2 - hw * 0.08, (y + top) / 2, rx, y)


WILLOW_BANK, PINE_FRAC = 1.2, 0.8  # willow within 1.2 cell spacings of a river; pine above 0.8 of the hill line


def near_river(rgrid, x, y, sp, dist):
    gx, gy = int(x // sp), int(y // sp)
    return any((qx - x) ** 2 + (qy - y) ** 2 <= dist * dist
               for i in (gx - 1, gx, gx + 1) for j in (gy - 1, gy, gy + 1) for qx, qy in rgrid.get((i, j), ()))


def cell_finder(X, Y, x0, y0, s, sp):
    """Nearest mesh cell to a px point, by a coarse grid of cell centres."""
    grid = {}
    for i in range(len(X)):
        grid.setdefault((int((X[i] - x0) * s // sp), int((Y[i] - y0) * s // sp)), []).append(i)

    def cell_at(px_, py_):
        gx, gy = int(px_ // sp), int(py_ // sp)
        best, bd = None, None
        for a in (gx - 1, gx, gx + 1):
            for b in (gy - 1, gy, gy + 1):
                for i in grid.get((a, b), ()):
                    d = ((X[i] - x0) * s - px_) ** 2 + ((Y[i] - y0) * s - py_) ** 2
                    if bd is None or d < bd:
                        best, bd = i, d
        return best
    return cell_at


def stray_tree(i, oc, lk, H, t_hill):
    """True when a tree glyph's ground cell is missing, sea, lake or hill."""
    return i is None or bool(oc[i]) or lk[i] >= 0 or H[i] >= t_hill


def tree_species(h, t_hill, by_river):
    """Context species: pines toward the peaks, willows on river banks, broadleaf elsewhere."""
    if h >= t_hill * PINE_FRAC:
        return "pine"
    return "willow" if by_river else "broadleaf"


FIELDS_PER = {"city": 7, "town": 5, "village": 3}  # furrowed fields around each settlement
FIELD_RING = (7.0, 18.0)  # px from the settlement, before symbol scale


FIELD_TRIES = 4  # spots tried per field
FIELD_CLEAR = 1.5  # px kept between a field's corners and a road or river line


def seg_dist(px_, py_, a, b):
    """Distance from a point to the segment a-b, in px."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    L = dx * dx + dy * dy
    t = 0.0 if L == 0 else max(0.0, min(1.0, ((px_ - a[0]) * dx + (py_ - a[1]) * dy) / L))
    return math.hypot(px_ - a[0] - t * dx, py_ - a[1] - t * dy)


def line_grid(lines, cell):
    """Segments of px polylines by coarse grid cell, for fast nearness tests."""
    g = {}
    for line in lines:
        for a, b in zip(line, line[1:]):
            for gx in range(int(min(a[0], b[0]) // cell), int(max(a[0], b[0]) // cell) + 1):
                for gy in range(int(min(a[1], b[1]) // cell), int(max(a[1], b[1]) // cell) + 1):
                    g.setdefault((gx, gy), []).append((a, b))
    return g


def near_line(g, cell, x, y, r):
    """True when a segment in line_grid g passes within r px of (x, y)."""
    n = int(r // cell) + 1
    gx, gy = int(x // cell), int(y // cell)
    return any(seg_dist(x, y, a, b) < r for i in range(gx - n, gx + n + 1) for j in range(gy - n, gy + n + 1)
               for a, b in g.get((i, j), ()))


def farm_fields(rc, m, frame, st, sets, lines=(), kept_out=None):
    """Furrowed fields on open lowland around settlements, each ploughed in its own direction.

    Returns (svg lines, count). A field is a small seeded parallelogram with 3 to 5 furrows; it is kept only
    where the nearest mesh cell is land, not forest, below the hill line, and clear of other fields and of
    `lines` (px polylines of roads and rivers)."""
    x0, y0, s, Hs = frame
    seed = rc["seed"]
    X, Y, H, oc, lk, bi = m["x"], m["y"], m["h"], m["ocean"], m["lake"], m["biome"]
    k = symbol_scale(s)
    sp = float(m.get("sp") or 5.0) * s
    land = sorted(h for h, o, l in zip(H, oc, lk) if not o and l < 0)
    if not land or not sets:
        return [], 0
    t_h = max(land[int(len(land) * 0.72)], 350.0 / G.ELEV_LAND)
    forest = {G.BIOME_ID[b] for b in FOREST_BIOMES if b in G.BIOME_ID}
    cell_at = cell_finder(X, Y, x0, y0, s, sp)

    lcell = max(8.0, sp)
    lg = line_grid(lines, lcell)
    kept, o = [], ['<g class="fields" fill="none" stroke="%s" stroke-linecap="round" stroke-opacity="0.7">' % st["ink"]]
    for n, f in enumerate(sets):
        cx, cy = _to_px(f["geometry"]["coordinates"], x0, y0, s)
        for q in range(FIELDS_PER.get(f["properties"]["rank"], 3)):
            for tr in range(FIELD_TRIES):  # a blocked spot retries elsewhere on the ring
                u = n * 16 + q if tr == 0 else 100000 + (n * 16 + q) * FIELD_TRIES + tr
                ang = G.u01(seed, 971, u) * 2 * math.pi
                dist = k * (FIELD_RING[0] + (FIELD_RING[1] - FIELD_RING[0]) * G.u01(seed, 972, u))
                fx, fy = cx + math.cos(ang) * dist, cy + math.sin(ang) * dist
                hw = k * (2.6 + 1.6 * G.u01(seed, 973, u))
                if not (MARGIN + hw < fx < W - MARGIN - hw and MARGIN + hw < fy < Hs - MARGIN - hw):
                    continue
                i = cell_at(fx, fy)
                if i is None or oc[i] or lk[i] >= 0 or H[i] >= t_h or bi[i] in forest:
                    continue
                if any((fx - a) ** 2 + (fy - b) ** 2 < (r + hw + 1.0) ** 2 for a, b, r in kept):
                    continue
                if lg and near_line(lg, lcell, fx, fy, hw * 1.32 + FIELD_CLEAR):  # corner reach of the sheared square
                    continue
                break
            else:
                continue
            kept.append((fx, fy, hw))
            rot = G.u01(seed, 974, u) * math.pi  # each field its own furrow direction
            ux, uy = math.cos(rot), math.sin(rot)
            vx, vy = -uy * 0.8 + ux * 0.25, ux * 0.8 + uy * 0.25  # slight shear: a parallelogram
            pts = [(fx + sx * hw * ux + sy * hw * vx, fy + sx * hw * uy + sy * hw * vy)
                   for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
            o.append('<path stroke-width="0.55" d="M%s Z"/>' % " L".join("%.1f %.1f" % p for p in pts))
            nf = 3 + int(G.u01(seed, 975, u) * 3)
            fur = []
            for j in range(nf):
                t = -1 + 2.0 * (j + 1) / (nf + 1)
                ax, ay = fx - hw * ux + t * hw * vx, fy - hw * uy + t * hw * vy
                bx, by = fx + hw * ux + t * hw * vx, fy + hw * uy + t * hw * vy
                fur.append("M%.1f %.1fL%.1f %.1f" % (ax, ay, bx, by))
            o.append('<path stroke-width="0.35" d="%s"/>' % "".join(fur))
    o.append("</g>")
    if kept_out is not None:
        kept_out.extend(kept)
    return (o if kept else []), len(kept)


POPLAR_REACH, POPLAR_STEP, POPLAR_OFF = 34.0, 5.5, 2.6  # px before symbol scale: avenue length, spacing, offset


def poplar_avenues(rc, m, frame, st, sets, road_px, fields=(), lines=()):
    """Rows of tall narrow poplars on both sides of each road as it leaves a settlement.

    Returns (svg lines, count). A poplar sits POPLAR_OFF off the road, every POPLAR_STEP along it, up to
    POPLAR_REACH from the settlement; it is kept only on open land below the hill line, clear of the
    settlement dot, of fields, of other drawn lines and of other poplars."""
    x0, y0, s, Hs = frame
    X, Y, H, oc, lk = m["x"], m["y"], m["h"], m["ocean"], m["lake"]
    k = symbol_scale(s)
    sp = float(m.get("sp") or 5.0) * s
    land = sorted(h for h, o_, l in zip(H, oc, lk) if not o_ and l < 0)
    if not land or not sets or not road_px:
        return [], 0
    t_h = max(land[int(len(land) * 0.72)], 350.0 / G.ELEV_LAND)
    cell_at = cell_finder(X, Y, x0, y0, s, sp)
    lcell = max(8.0, sp)
    lg = line_grid(list(road_px) + list(lines), lcell)
    towns = [(_to_px(f["geometry"]["coordinates"], x0, y0, s), DOT[f["properties"]["rank"]]) for f in sets
             if f["properties"]["rank"] in ("city", "town")]
    reach, step, off = POPLAR_REACH * k, POPLAR_STEP * k, POPLAR_OFF * k
    trees = []
    for (cx, cy), r in towns:
        for line in road_px:
            for a, b in zip(line, line[1:]):
                L = math.hypot(b[0] - a[0], b[1] - a[1])
                if L < 1e-6:
                    continue
                ux, uy = (b[0] - a[0]) / L, (b[1] - a[1]) / L
                for q in range(int(L // step) + 1):
                    px_, py_ = a[0] + ux * q * step, a[1] + uy * q * step
                    d = math.hypot(px_ - cx, py_ - cy)
                    if not (r + 5.0 < d < reach):
                        continue
                    for side in (-1, 1):
                        tx, ty = px_ - uy * off * side, py_ + ux * off * side
                        trees.append((tx, ty))
    kept = []
    for tx, ty in trees:
        if not (MARGIN < tx < W - MARGIN and MARGIN + 6 < ty < Hs - MARGIN):
            continue
        if any((tx - a) ** 2 + (ty - b) ** 2 < (rr + 2.0) ** 2 for (a, b), rr in ((t[0], t[1] + 3.0) for t in towns)):
            continue
        i = cell_at(tx, ty)
        if stray_tree(i, oc, lk, H, t_h):
            continue
        if any((tx - a) ** 2 + (ty - b) ** 2 < (hw * 1.32 + 1.0) ** 2 for a, b, hw in fields):
            continue
        if near_line(lg, lcell, tx, ty, off * 0.7):
            continue
        if any((tx - a) ** 2 + (ty - b) ** 2 < (step * 0.7) ** 2 for a, b in kept):
            continue
        kept.append((tx, ty))
    if not kept:
        return [], 0
    ink, paper = st["ink"], st["landc"]
    w, h = 0.9 * k, 4.2 * k
    o = ['<g class="poplars" fill="%s" stroke="%s" stroke-width="0.5">' % (paper, ink)]
    for tx, ty in sorted(kept, key=lambda c: (c[1], c[0])):
        o.append('<path class="poplar" d="M%.1f %.1fQ%.1f %.1f %.1f %.1fQ%.1f %.1f %.1f %.1fZ"/>'
                 % (tx, ty, tx - w * 1.6, ty - h * 0.45, tx, ty - h, tx + w * 1.6, ty - h * 0.45, tx, ty))
    o.append("</g>")
    return o, len(kept)


def relief_symbols(rc, m, frame, st, avoid=(), river_lines=(), area=None):
    """Pictorial peaks, foothills, hill arcs and forest clumps for the fantasy style, drawn back to front.

    Returns (svg lines, counts). Peaks go on the highest land and grow with height and map scale; foothills
    ring the ranges; arcs mark the remaining hills; trees gather in clumps on forest biomes, dense at the core.
    avoid: (x, y, r) circles in px kept clear (settlements).
    area: levels, size and placing rule for symbols over a picture (mpw_texture.Area) in place of the recipe's.
    """
    x0, y0, s, Hs = frame
    seed = rc["seed"]
    X, Y, H, oc, lk, bi = m["x"], m["y"], m["h"], m["ocean"], m["lake"], m["biome"]
    riv = m.get("river") or [0] * len(X)
    k = symbol_scale(s)
    sp = float(m.get("sp") or 5.0) * s
    land = sorted(h for h, o, l in zip(H, oc, lk) if not o and l < 0)
    if not land:
        return [], dict(peaks=0, hills=0, trees=0)
    hmax = land[-1]
    t_m = max(land[int(len(land) * 0.90)], 900.0 / G.ELEV_LAND)
    t_h = max(land[int(len(land) * 0.72)], 350.0 / G.ELEV_LAND)
    t_top = land[int(len(land) * 0.985)]
    if area:
        k, t_m, t_h, t_top = area.k, area.t_m, area.t_h, area.t_top
    fits = area.ok if area else lambda kind, x, y, r: True      # noqa: E731
    ground = area.paper if area else lambda x, y: st["landc"]   # noqa: E731
    forest = {G.BIOME_ID[b] for b in FOREST_BIOMES if b in G.BIOME_ID}
    pk, hl, tr = [], [], []
    rgrid = {}  # points along the drawn rivers by coarse px grid, for willows on banks
    for line in river_lines:
        for a, b in zip(line, line[1:]):
            n = max(1, int(math.hypot(b[0] - a[0], b[1] - a[1]) / max(1.0, sp * 0.4)))
            for q in range(n + 1):
                px_, py_ = a[0] + (b[0] - a[0]) * q / n, a[1] + (b[1] - a[1]) * q / n
                rgrid.setdefault((int(px_ // sp), int(py_ // sp)), []).append((px_, py_))
    for i in range(len(X)):
        if oc[i] or lk[i] >= 0:
            continue
        cx, cy = (X[i] - x0) * s, (Y[i] - y0) * s
        if not (16 < cx < W - 16 and 20 < cy < Hs - 10):
            continue
        if any((cx - ax) ** 2 + (cy - ay) ** 2 < ar * ar for ax, ay, ar in avoid):
            continue
        h = H[i]
        x, y = cx + (G.u01(seed, 931, i) - 0.5) * sp * 1.4, cy + (G.u01(seed, 932, i) - 0.5) * sp * 1.4
        if h >= t_m:
            t = min(1.0, (h - t_m) / max(1e-9, hmax - t_m))
            hw = k * (5.5 + 9.0 * t ** 0.8 + 2.5 * G.u01(seed, 935, i)) * (1.35 if h >= t_top else 1.0)
            if fits(1, x, y, hw):
                pk.append((x, y, hw, i, h))
        elif h >= t_h:
            hw = k * (3.5 + 2.5 * G.u01(seed, 934, i))
            if fits(2, x, y, hw):
                hl.append((x, y, hw, i, h))
        elif bi[i] in forest:
            for j in range(3):
                tx = cx + (G.u01(seed, 940 + j, i) - 0.5) * sp * 1.2
                ty = cy + (G.u01(seed, 950 + j, i) - 0.5) * sp * 1.2
                hw = k * (1.6 + 1.3 * G.u01(seed, 960 + j, i) ** 2)
                if fits(3, tx, ty, hw):
                    tr.append((tx, ty, hw, i * 3 + j, h))
    # peaks: tallest first, a little noise in the order so ranges are not a lattice
    span = max(1e-9, hmax - t_m)
    pk = _pick(sorted(pk, key=lambda c: (-(c[4] + 0.6 * span * G.u01(seed, 939, c[3])), c[3])),
               lambda c: c[2], 0.55)
    # foothills: hill-band cells near a peak become small peaks, the rest stay arcs
    near = 3.2 * max([p[2] for p in pk] or [0])
    grid = {}
    for p in pk:
        grid.setdefault((int(p[0] // max(near, 1)), int(p[1] // max(near, 1))), []).append(p)

    def by_peak(c):
        gx, gy = int(c[0] // max(near, 1)), int(c[1] // max(near, 1))
        return any((q[0] - c[0]) ** 2 + (q[1] - c[1]) ** 2 < (q[2] * 2.6) ** 2
                   for i in (gx - 1, gx, gx + 1) for j in (gy - 1, gy, gy + 1) for q in grid.get((i, j), ()))
    foot = [(c[0], c[1], c[2] * 1.15, c[3], c[4], True) for c in hl if by_peak(c)]
    arcs = [c for c in hl if not by_peak(c)]
    peaks = _pick([p + (False,) for p in pk] + sorted(foot, key=lambda c: (-c[4], c[3])), lambda c: c[2], 0.55)
    arcs = _pick(sorted(arcs, key=lambda c: (G.u01(seed, 941, c[3]), c[3])), lambda c: c[2] * 1.6, 0.7)
    arcs = [c for c in arcs if all((c[0] - p[0]) ** 2 + (c[1] - p[1]) ** 2 > (p[2] + c[2]) ** 2 for p in peaks)]
    # forests: clump centres, then keep trees by distance to the nearest centre
    R = 26.0 * k
    centres = _spaced(sorted(tr, key=lambda c: (G.u01(seed, 942, c[3]), c[3])), R * 0.9)
    cg = {}
    for c in centres:
        cg.setdefault((int(c[0] // R), int(c[1] // R)), []).append(c)
    keep = []
    for c in tr:
        gx, gy = int(c[0] // R), int(c[1] // R)
        d = min([math.hypot(q[0] - c[0], q[1] - c[1])
                 for i in (gx - 1, gx, gx + 1) for j in (gy - 1, gy, gy + 1) for q in cg.get((i, j), ())] or [R * 9])
        if G.u01(seed, 943, c[3]) < max(0.0, 1.0 - d / (R * 1.15)) ** 0.7:
            keep.append(c)
    trees = _pick(sorted(keep, key=lambda c: (G.u01(seed, 933, c[3]), c[3])), lambda c: c[2], 0.85)
    trees = [c for c in trees if all((c[0] - p[0]) ** 2 + (c[1] - p[1]) ** 2 > (p[2] * 0.9) ** 2 for p in peaks)]
    # jitter can carry a glyph off its forest cell: drop it where the ground under it is water or hill
    cell_at = cell_finder(X, Y, x0, y0, s, sp)
    n_before = len(trees)
    trees = [c for c in trees if not stray_tree(cell_at(c[0], c[1]), oc, lk, H, t_h)]
    strays = n_before - len(trees)
    ink = st["ink"]
    o = ['<g class="relief-symbols" fill="none" stroke="%s" stroke-linejoin="round" stroke-linecap="round">' % ink]
    for x, y, w, i, h in sorted(arcs, key=lambda c: (c[1], c[3])):
        o.append('<path stroke-width="%.2f" d="M%.1f %.1fQ%.1f %.1f %.1f %.1f"/>'
                 % (0.75 * k ** 0.5, x - w, y, x, y - w * 1.1, x + w, y))
        o.append('<path stroke-width="0.5" d="M%.1f %.1fQ%.1f %.1f %.1f %.1f"/>'
                 % (x + w * 0.2, y - w * 0.4, x + w * 0.6, y - w * 0.3, x + w * 0.8, y - 0.3))
    for x, y, hw, i, h, ft in sorted(peaks, key=lambda c: (c[1], c[3])):
        paper = ground(x, y)
        ht = hw * ((0.75 if ft else 1.0) + 0.45 * G.u01(seed, 936, i))
        tx = x + (G.u01(seed, 937, i) - 0.5) * hw * 0.6
        top = y - ht
        lx, rx = x - hw, x + hw
        shape = 0 if ft else peak_shape(seed, i)
        if st.get("peaks"):
            only = st["peaks"]
            shape = only[int(G.u01(seed, 938, i) * len(only)) % len(only)] if not ft or HUMP in only else 0
        if shape == 4:  # spire: taller and narrower at the top
            top = y - ht * 1.2
            ht = y - top
        sides = peak_sides(shape, lx, rx, y, tx, top, hw)
        o.append('<path fill="%s" stroke="none" d="%sZ"/>' % (paper, sides))
        solid = not ft and h >= t_top  # the highest summits get a solid east face
        if shape == HUMP:
            o.append('<path class="east-face" fill="%s" fill-opacity="%.2f" stroke="none" '
                     'd="M%.1f %.1fC%.1f %.1f %.1f %.1f %.1f %.1fL%.1f %.1fZ"/>'
                     % (ink, 0.5 if solid else 0.13, tx, top, tx + (rx - tx) * 0.55, top, rx, y - ht * 0.55, rx, y, x + hw * 0.1, y))
        else:
            o.append('<path class="east-face" fill="%s" fill-opacity="%.2f" stroke="none" '
                     'd="M%.1f %.1fQ%.1f %.1f %.1f %.1fL%.1f %.1fZ"/>'
                     % (ink, 0.5 if solid else 0.13, tx, top, (tx + rx) / 2 - hw * 0.08, (y + top) / 2, rx, y,
                        x + hw * 0.1, y))
        n = 3 if ft else 4 + int(hw / (4.0 * k))
        hatch = []
        for q in range(n):
            f = 0.18 + 0.72 * q / max(1, n - 1)
            hx, hy = tx + (rx - tx) * f, top + ht * f
            hatch.append("M%.1f %.1fL%.1f %.1f" % (hx - 0.6, hy + 0.8, hx - hw * 0.3 * (1 - f) - 0.8, y - 0.5))
        for f in (0.45, 0.75):
            if not ft and G.u01(seed, 944, i) > 0.3:
                hx, hy = tx + (lx - tx) * f, top + ht * f
                hatch.append("M%.1f %.1fL%.1f %.1f" % (hx + 0.8, hy + 0.6, hx + hw * 0.12, hy + ht * 0.18))
        o.append('<path stroke-width="%.2f" d="%s"/>' % (0.45 * k ** 0.4, "".join(hatch)))
        o.append('<path stroke-width="%.2f" d="%s"/>' % ((0.8 if ft else 1.05) * k ** 0.5, sides))
    counts_sp = dict(pine=0, willow=0, broadleaf=0)
    for x, y, r, i, h in sorted(trees, key=lambda c: (c[1], c[3])):
        cy = y - 0.9 * k - r
        paper = ground(x, y)
        kind = tree_species(h, t_h, near_river(rgrid, x, y, sp, WILLOW_BANK * sp))
        counts_sp[kind] += 1
        if kind == "pine":  # narrow cone on a short trunk, toward the peaks
            o.append('<path class="pine" fill="%s" stroke-width="0.6" d="M%.1f %.1fv%.1fM%.1f %.1fL%.1f %.1fL%.1f %.1fZ"/>'
                     % (paper, x, y, -1.0 * k, x - r * 0.7, y - 0.9 * k, x, y - 0.9 * k - r * 2.6, x + r * 0.7, y - 0.9 * k))
            continue
        if kind == "willow":  # drooping crown with hanging strands, on river banks
            o.append('<path class="willow" fill="%s" stroke-width="0.6" d="M%.1f %.1fQ%.1f %.1f %.1f %.1fZ"/>'
                     '<path stroke-width="0.45" d="M%.1f %.1fv%.1fM%.1f %.1fv%.1fM%.1f %.1fv%.1f"/>'
                     % (paper, x - r * 1.1, cy + r * 0.6, x, cy - r * 1.6, x + r * 1.1, cy + r * 0.6,
                        x - r * 0.6, cy + r * 0.2, r * 0.9, x, cy, r * 1.1, x + r * 0.6, cy + r * 0.2, r * 0.9))
            continue
        if G.u01(seed, 945, i) < 0.55:  # lollipop
            o.append('<path stroke-width="0.6" d="M%.1f %.1fv%.1f"/><circle cx="%.1f" cy="%.1f" r="%.2f" fill="%s" '
                     'stroke-width="0.6"/>' % (x, y, -1.1 * k, x, cy, r, paper))
        else:  # cloud top: three bumps over a flat base
            a = r * 0.62
            o.append('<path fill="%s" stroke-width="0.6" d="M%.1f %.1fa%.2f %.2f 0 0 1 %.2f %.2fa%.2f %.2f 0 0 1 %.2f 0'
                     'a%.2f %.2f 0 0 1 %.2f %.2fZ"/>'
                     % (paper, x - r, y - 0.6 * k, a, a, a * 0.9, -a * 1.2, a, a * 1.1, a * 1.4, a, a, a * 0.9, a * 1.2))
        o.append('<path stroke-width="0.45" d="M%.1f %.1fa%.2f %.2f 0 0 0 %.2f %.2f"/>'
                 % (x + r * 0.2, cy + r * 0.75, r * 0.8, r * 0.8, r * 0.6, -r * 0.9))
    o.append("</g>")
    out = dict(peaks=len(peaks), hills=len(arcs), trees=len(trees), strays=strays)
    out.update(counts_sp)
    return o, out


def ripple_svg(Z, frame, st, coast_d, rings=(3.0, 6.5, 10.5, 15.0)):
    """Shore ripple lines: rings offset from the coast, kept to the sea by a raster mask."""
    x0, y0, s, Hs = frame
    Hh, Wd = len(Z), len(Z[0])
    rows = [bytes(255 if v < 0 else 0 for v in row) for row in Z]
    mimg = base64.b64encode(G.png_bytes(Wd, Hh, rows, 8, 0)).decode()
    ring = []
    rs = sorted(rings, reverse=True)
    for k, d in enumerate(rs):
        g = int(255 * (0.3 + 0.7 * k / max(1, len(rs) - 1)))
        ring.append('<path stroke="#%02x%02x%02x" stroke-width="%.1f" d="%s"/>' % (g, g, g, 2 * d, coast_d))
        ring.append('<path stroke="#000000" stroke-width="%.1f" d="%s"/>' % (2 * d - 1.1, coast_d))
    head = ['<defs><mask id="sea-mask" maskUnits="userSpaceOnUse" x="0" y="0" width="%d" height="%.1f">'
            '<image href="data:image/png;base64,%s" width="%d" height="%.1f" preserveAspectRatio="none"/></mask>'
            % (W, Hs, mimg, W, Hs),
            '<mask id="ripple-mask" maskUnits="userSpaceOnUse" x="0" y="0" width="%d" height="%.1f">'
            '<g fill="none" stroke-linejoin="round" stroke-linecap="round">' % (W, Hs)]
    tail = ['</g></mask></defs>',
            '<g class="ripples" mask="url(#sea-mask)"><rect width="%d" height="%.1f" fill="%s" fill-opacity="0.8" '
            'mask="url(#ripple-mask)"/></g>' % (W, Hs, st["coast"])]
    return head + ring + tail


# Hand tremor: fractal noise displaces water and road strokes by up to TREMOR_PX, as if drawn freehand.
TREMOR_FREQ, TREMOR_PX = 0.045, 1.6


def tremor_def(seed):
    return ('<defs><filter id="tremor" x="-2%%" y="-2%%" width="104%%" height="104%%" filterUnits="objectBoundingBox">'
            '<feTurbulence type="fractalNoise" baseFrequency="%g" numOctaves="2" seed="%d" result="n"/>'
            '<feDisplacementMap in="SourceGraphic" in2="n" scale="%g" xChannelSelector="R" yChannelSelector="G"/>'
            '</filter></defs>' % (TREMOR_FREQ, seed % 10000, 2 * TREMOR_PX))


def castle_d(x, y, k=1.0):
    """A small walled town with two towers, base centred on (x, y)."""
    pts = [(-5, 3), (-5, -4), (-4, -4), (-4, -3), (-3, -3), (-3, -4), (-2, -4), (-2, -1), (2, -1), (2, -4), (3, -4),
           (3, -3), (4, -3), (4, -4), (5, -4), (5, 3)]
    return "M" + "L".join("%.1f %.1f" % (x + a * k, y + b * k) for a, b in pts) + "Z"


def compass_rose(frame, st):
    """An eight-point compass rose with a ring, top right. Returns (lines, box)."""
    x0, y0, s, Hs = frame
    R = 30.0
    cx, cy = W - MARGIN - 16 - R, MARGIN + 22 + R
    box = (cx - R - 4, cy - R - 18, cx + R + 4, cy + R + 4)
    ink, paper = st["ink"], st["landc"]
    f = escape(st["font"], {"'": "&apos;"})
    o = ['<g class="north">',
         '<circle cx="%.1f" cy="%.1f" r="%.1f" fill="%s" fill-opacity="0.6" stroke="%s" stroke-width="0.8"/>'
         % (cx, cy, R * 0.72, paper, ink),
         '<circle cx="%.1f" cy="%.1f" r="%.1f" fill="none" stroke="%s" stroke-width="0.5"/>' % (cx, cy, R * 0.62, ink)]
    for k in (1, 3, 5, 7, 0, 2, 4, 6):
        a = math.radians(45 * k - 90)
        L = R if k % 2 == 0 else R * 0.55
        wd = R * (0.16 if k % 2 == 0 else 0.12)
        tx, ty = cx + L * math.cos(a), cy + L * math.sin(a)
        lx, ly = cx + wd * math.cos(a - math.pi / 2), cy + wd * math.sin(a - math.pi / 2)
        rx, ry = cx + wd * math.cos(a + math.pi / 2), cy + wd * math.sin(a + math.pi / 2)
        o.append('<path d="M%.1f %.1fL%.1f %.1fL%.1f %.1fZ" fill="%s" stroke="%s" stroke-width="0.6"/>'
                 % (cx, cy, tx, ty, lx, ly, ink, ink))
        o.append('<path d="M%.1f %.1fL%.1f %.1fL%.1f %.1fZ" fill="%s" stroke="%s" stroke-width="0.6"/>'
                 % (cx, cy, tx, ty, rx, ry, paper, ink))
    o.append('<circle cx="%.1f" cy="%.1f" r="1.6" fill="%s"/>' % (cx, cy, ink))
    o.append('<text x="%.1f" y="%.1f" text-anchor="middle" font-family="%s" font-size="13" font-weight="bold" '
             'fill="%s">N</text>' % (cx, cy - R - 4, f, ink))
    o.append("</g>")
    return o, box


def ornate_frame(Hs, st):
    """Double neatline with a chequered band between, like an old printed map."""
    ink, paper = st["ink"], st["landc"]
    o = ['<g class="frame">',
         '<rect x="3" y="3" width="%.1f" height="%.1f" fill="none" stroke="%s" stroke-width="6"/>' % (W - 6, Hs - 6, paper),
         '<rect x="1" y="1" width="%.1f" height="%.1f" fill="none" stroke="%s" stroke-width="2"/>' % (W - 2, Hs - 2, ink)]
    seg = 25.0
    d = []
    x = 2.0
    while x < W - 2:
        d.append("M%.1f 4H%.1fM%.1f %.1fH%.1f" % (x, min(x + seg, W - 2), x, Hs - 4, min(x + seg, W - 2)))
        x += 2 * seg
    y = 2.0
    while y < Hs - 2:
        d.append("M4 %.1fV%.1fM%.1f %.1fV%.1f" % (y, min(y + seg, Hs - 2), W - 4, y, min(y + seg, Hs - 2)))
        y += 2 * seg
    o.append('<path d="%s" stroke="%s" stroke-width="2.5" fill="none"/>' % ("".join(d), ink))
    o.append('<rect x="6" y="6" width="%.1f" height="%.1f" fill="none" stroke="%s" stroke-width="0.8"/>'
             % (W - 12, Hs - 12, ink))
    o.append("</g>")
    return o


# ------------------------------------------------------------------ render
def _P(c, x0, y0, s):
    p = _to_px(c, x0, y0, s)
    return "%.1f %.1f" % p


CURRENT_COL = {"warm": "#c8442f", "cold": "#2f6fc8"}


def current_arrows(rc, m, frame, rows=14, steps=200):
    """Arrows for the currents climate model 2 applies: cold and equatorward off west coasts and warm and
    poleward off east coasts at 15-35 degrees; warm and poleward off west coasts poleward of 30 degrees.
    Returns [(kind, (x, y) tail px, (x, y) head px)], each wholly at sea."""
    p = rc.get("params", {})
    if (p.get("climate") or {}).get("model") != 2:
        return []
    x0, y0, x1, y1 = rc["extent"]
    s = frame[2]
    grid = G.Grid(m["x"], m["y"], max(1.0, (x1 - x0) / 60.0))

    def sea(x, y):
        return bool(m["ocean"][grid.near(x, y, 1)[0][1]])
    lt, lb = p["lat_top"], p["lat_bottom"]
    dx = (x1 - x0) / steps
    off, ln = 8 * dx, 0.05 * (x1 - x0)
    out = []
    for i in range(rows):
        y = y0 + (y1 - y0) * (i + 0.5) / rows
        lat = G.lat_of(y, lt, lb)
        a = abs(lat)
        band, warm_w = G.current_band(a) > 0, G.marine_bonus(a) > 0
        if not (band or warm_w):
            continue
        pole = (1 if lat >= 0 else -1) * (1 if lb > lt else -1)   # +1: poleward is down the map
        xs = [x0 + dx * (k + 0.5) for k in range(steps)]
        wet = [sea(x, y) for x in xs]
        for k in range(1, steps):
            if wet[k - 1] == wet[k]:
                continue
            if wet[k - 1]:                                 # sea then land: a west coast
                kind, xa = ("cold" if band else "warm"), xs[k] - off
                dy = -pole if band else pole
            else:                                          # land then sea: an east coast
                if not band:
                    continue
                kind, xa, dy = "warm", xs[k] + off, pole
            ya, yb = y - dy * ln / 2, y + dy * ln / 2
            if x0 <= xa <= x1 and all(sea(xa, yy) for yy in (ya, y, yb)):
                out.append((kind, ((xa - x0) * s, (ya - y0) * s), ((xa - x0) * s, (yb - y0) * s)))
    return out


def currents_svg(arrows):
    o = ['<g class="currents" fill="none" stroke-width="1.6" stroke-linecap="round">']
    for kind, (ax, ay), (bx, by) in arrows:
        d = 1 if by > ay else -1
        o.append('<path stroke="%s" d="M%.1f %.1fL%.1f %.1fM%.1f %.1fL%.1f %.1fL%.1f %.1f"/>'
                 % (CURRENT_COL[kind], ax, ay, bx, by, bx - 4, by - 6 * d, bx, by, bx + 4, by - 6 * d))
    o.append("</g>")
    return o


LETTERS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"


def grid_ref(px, py, cols):
    """Letter-number reference of a map pixel on a grid of square cells, cols across (A1 top left)."""
    c = W / cols
    return "%s%d" % (LETTERS[min(cols - 1, max(0, int(px // c)))], max(0, int(py // c)) + 1)


def ref_grid_svg(Hs, cols, st):
    """Index grid on the map frame: thin lines, letters along the top, numbers down the left."""
    c = W / cols
    rows = int(math.ceil(Hs / c - 1e-9))
    d = "".join("M%.1f 0V%.1f" % (i * c, Hs) for i in range(1, cols))
    d += "".join("M0 %.1fH%d" % (j * c, W) for j in range(1, rows))
    f = escape(st["font"], {"'": "&apos;"})
    o = ['<g class="refgrid" font-family="%s" font-size="10" fill="%s">' % (f, st["ink"]),
         '<path d="%s" stroke="%s" stroke-width="0.5" stroke-opacity="0.5" fill="none"/>' % (d, st["ink"])]
    for i in range(cols):
        o.append('<text x="%.1f" y="11" text-anchor="middle">%s</text>' % ((i + 0.5) * c, LETTERS[i]))
    for j in range(rows):
        o.append('<text x="3" y="%.1f">%d</text>' % (min(Hs - 2, (j + 0.5) * c + 4), j + 1))
    o.append("</g>")
    return o


def gazetteer(d, cols):
    """Index rows (name, kind, grid ref) for every named feature, sorted by name; the grid matches --grid."""
    if not 1 <= cols <= 26:
        raise ValueError("--grid wants 1 to 26 columns")
    rc, m, feats = load(d)
    x0, y0, s, Hs = _frame(rc)
    rows = []
    for f in feats:
        pr, g = f["properties"], f["geometry"]
        if not pr.get("name") or not g or not g.get("coordinates"):
            continue
        cs = g["coordinates"]
        if g["type"] == "LineString":
            cs = cs[len(cs) // 2]
        elif g["type"] != "Point":
            continue
        px, py = _to_px(cs, x0, y0, s)
        if 0 <= px <= W and 0 <= py <= Hs:
            rows.append((pr["name"], pr["kind"], grid_ref(px, py, cols)))
    return sorted(set(rows), key=lambda r: (r[0].lower(), r[1], r[2]))


def render_svg(d, style_name=DEFAULT_STYLE, font=None, title=None, currents=False, grid=0, realms=None, gyres=False, peaks=None):
    """Return (svg_text, info). info: placed, dropped, legend, times, style."""
    p, info = render_parts(d, style_name, font, title, currents, grid, realms, gyres, peaks)
    return "\n".join(p["head"] + p["ground"] + p["water"] + p["coast"] + p["over"] + ["</svg>"]) + "\n", info


def render_parts(d, style_name=DEFAULT_STYLE, font=None, title=None, currents=False, grid=0, realms=None, gyres=False, peaks=None):
    """Return (parts, info). parts holds the SVG lines of the map in drawing order:

    head: the opening tag. ground: sea, land raster, star field, grid. water: lakes and rivers.
    coast: the coast line. over: roads, settlement dots, labels, title, legend, scale bar, north arrow, frame.
    head + ground + water + coast + over + ["</svg>"] is the full map, byte for byte what render_svg returns.
    A style pass may repaint ground and coast; water and over are always set in code.
    """
    t0 = time.perf_counter()
    st = style(style_name)
    if peaks:
        if not (bool(st.get("fantasy"))):
            raise ValueError("--peaks goes with a style that draws mountains, such as fantasy")
        st = dict(st, peaks=peak_list(peaks))
    rc, m, feats = load(d)
    metrics = TTFMetrics(font) if font else None
    frame = _frame(rc)
    x0, y0, s, Hs = frame
    times = {}
    keep = {}
    rows = land_rows(rc, m, st, keep=keep)
    fan = bool(st.get("fantasy"))
    times["raster"] = time.perf_counter() - t0
    img = base64.b64encode(G.png_bytes(len(rows[0]) // 3, len(rows), rows, 8, 2)).decode()
    fam = escape(st["font"], {"'": "&apos;"})
    o = ['<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d">' % (W, Hs, W, Hs),
         '<rect width="100%%" height="100%%" fill="%s"/>' % st["sea"][1],
         '<image href="data:image/png;base64,%s" width="%d" height="%d" preserveAspectRatio="none"/>' % (img, W, Hs)]
    if st.get("stars"):
        o.append('<g fill="#ffffff">')
        for i in range(400):
            sx, sy = G.u01(rc["seed"], 911, i) * W, G.u01(rc["seed"], 912, i) * Hs
            o.append('<circle cx="%.1f" cy="%.1f" r="%.2f" fill-opacity="%.2f"/>'
                     % (sx, sy, 0.3 + 0.9 * G.u01(rc["seed"], 913, i) ** 3, 0.3 + 0.6 * G.u01(rc["seed"], 914, i)))
        o.append("</g>")
    if st.get("grid"):
        gd = "".join("M%d 0V%.1f" % (x, Hs) for x in range(50, int(W), 50))
        gd += "".join("M0 %dH%d" % (y, W) for y in range(50, int(Hs), 50))
        o.append('<path d="%s" stroke="%s" stroke-width="0.4" fill="none" stroke-opacity="0.6"/>' % (gd, st["grid"]))
    lakes, rivers, coast, roads, sets = [], [], [], [], []
    for f in feats:
        k = f["properties"]["kind"]
        {"lake": lakes, "river": rivers, "coast": coast, "road": roads, "track": roads,
         "settlement": sets}.get(k, []).append(f)
    cd = ["M" + "L".join(_P(c, x0, y0, s) for c in f["geometry"]["coordinates"]) for f in coast]
    sym_counts = None
    if fan:
        o += ripple_svg(keep["Z"], frame, st, "".join(cd))
        avoid = [_to_px(f["geometry"]["coordinates"], x0, y0, s) + (DOT[f["properties"]["rank"]] + 6,) for f in sets]
        rl = [[_to_px(c, x0, y0, s) for c in f["geometry"]["coordinates"]]
              for f in feats if f["properties"]["kind"] == "river"]
        road_px = [[_to_px(c, x0, y0, s) for c in f["geometry"]["coordinates"]] for f in roads]
        kept_fields = []
        fl, n_fields = farm_fields(rc, m, frame, st, sets, lines=road_px + rl, kept_out=kept_fields)
        o += fl  # under the relief symbols, so trees and peaks cover a field edge, never the reverse
        pl, n_pop = poplar_avenues(rc, m, frame, st, sets, road_px, fields=kept_fields, lines=rl)
        o += pl
        sym, sym_counts = relief_symbols(rc, m, frame, st, avoid=avoid, river_lines=rl)
        sym_counts["fields"] = n_fields
        sym_counts["poplars"] = n_pop
        o += sym
    n_ground = len(o)
    tremor = ""
    if fan:  # hand tremor on water and roads (TREMOR_* below)
        o.append(tremor_def(rc["seed"]))
        tremor = ' filter="url(#tremor)"'
    d_l = []
    for f in lakes:
        for poly in f["geometry"]["coordinates"]:
            for ring in poly:
                d_l.append("M" + "L".join(_P(c, x0, y0, s) for c in ring) + "Z")
    if d_l:
        o.append('<path class="lakes" fill="%s" stroke="%s" stroke-width="0.6"%s d="%s"/>'
                 % (st["lake"], st["river"], tremor, "".join(d_l)))
    thr = rc["params"]["river_threshold"]
    o.append('<g class="rivers" fill="none" stroke="%s" stroke-linecap="round" stroke-linejoin="round"%s>'
             % (st["river"], tremor))
    for f in rivers:
        w = min(3.5, 0.5 + 0.35 * math.sqrt(f["properties"]["acc"] / thr))
        o.append('<path stroke-width="%.2f" d="M%s"/>' % (w, "L".join(_P(c, x0, y0, s) for c in f["geometry"]["coordinates"])))
    o.append("</g>")
    n_water = len(o)
    o.append('<path class="coast" fill="none" stroke="%s" stroke-width="%s" d="%s"/>'
             % (st["coast"], "1.5" if fan else "1.1", "".join(cd)))
    parts = dict(head=o[:1], ground=o[1:n_ground], water=o[n_ground:n_water], coast=o[n_water:])
    o = []
    arrows = current_arrows(rc, m, frame) if currents else []
    if arrows:
        o += currents_svg(arrows)
    if gyres:
        import mpw_gyres
        if currents:
            raise ValueError("give --currents or --gyres, not both")
        cells = G.Grid(m["x"], m["y"], max(1.0, (rc["extent"][2] - x0) / 60.0))
        arrows = mpw_gyres.streamlines(
            mpw_gyres.under(rc, m, cells), W, Hs, lambda px, py: m["ocean"][cells.near(x0 + px / s, y0 + py / s, 1)[0][1]],
            lambda py: G.lat_of(y0 + py / s, rc["params"]["lat_top"], rc["params"]["lat_bottom"]))
        o += mpw_gyres.svg(arrows)
    if realms:
        import mpw_borders
        lines, called = mpw_borders.over(d, realms)
        bd = "".join("M" + "L".join("%.1f %.1f" % ((p[0] - x0) * s, (p[1] - y0) * s) for p in ln if p)
                     + ("Z" if ln[-1] is None else "") for ln in lines)
        dark = int(st["ink"][1:3], 16) > 128                # light ink: a dark map, so light borders
        col = st["roads"][0] if dark else BORDER_COL
        o.append('<g class="borders" fill="none" stroke="%s" stroke-linejoin="round">' % col)
        o.append('<path stroke-width="7" stroke-opacity="0.18" d="%s"/>' % bd)
        o.append('<path stroke-width="1.8" stroke-linecap="round" stroke-dasharray="7 3.5 0.1 3.5" d="%s"/></g>' % bd)
        feats = feats + [dict(properties=dict(kind="realm", name=n, cells=k), geometry=dict(coordinates=(
            x * 1000.0, (G.WORLD - y) * 1000.0))) for n, x, y, k in called]
    rk = {"major": (0, 1.6, ""), "minor": (1, 1.0, ""), "track": (2, 0.7, "3 2")}
    if fan and roads:
        o.append('<g class="roads"%s>' % tremor)
    for f in roads:
        i, w, dash = rk.get(f["properties"].get("rank"), rk["minor"])
        o.append('<path fill="none" stroke="%s" stroke-width="%.1f"%s d="M%s"/>'
                 % (st["roads"][i], w, ' stroke-dasharray="%s"' % dash if dash else "",
                    "L".join(_P(c, x0, y0, s) for c in f["geometry"]["coordinates"])))
    if fan and roads:
        o.append("</g>")
    for f in sets:
        p = _to_px(f["geometry"]["coordinates"], x0, y0, s)
        if fan and f["properties"]["rank"] == "city":
            o.append('<path class="castle" d="%s" fill="%s" stroke="%s" stroke-width="0.8"/>'
                     % (castle_d(p[0], p[1]), st["dot"], st["halo"]))
            continue
        o.append('<circle cx="%.1f" cy="%.1f" r="%.1f" fill="%s" stroke="%s" stroke-width="0.8"/>'
                 % (p[0], p[1], DOT[f["properties"]["rank"]], st["dot"], st["halo"]))
    times["features"] = time.perf_counter() - t0 - times["raster"]
    # furniture first, so labels keep clear of it
    title = title if title is not None else rc.get("title") or "%s seed %d" % (rc["kind"], rc["seed"])
    tsize, tx_, ty_ = (26, MARGIN + 20, MARGIN + 38) if fan else (20, MARGIN + 6, MARGIN + 24)
    tb = text_box(tx_, ty_, tsize, title, pad=10 if fan else 4, mono=st.get("mono"), metrics=metrics)
    # red illuminated initial on a fantasy title (technique harvest, blog 2026-12, lord-of-the-maps; idea only)
    isize = round(tsize * INITIAL_K) if fan and title[:1].isalpha() else 0
    if isize:
        grow = text_width(title[0], isize, metrics=metrics) - text_width(title[0], tsize, metrics=metrics)
        tb = (tb[0], tb[1] - (isize - tsize) * 0.72, tb[2] + grow, tb[3])
    sb, sbox, km = scale_bar(frame, rc, st)
    na, nbox = compass_rose(frame, st) if fan else north_arrow(frame, st)
    ents = legend_entries(feats, m, st, rc)
    if realms:
        ents.append(dict(kind="line", label="realm border", stroke=col, width=1.8, dash="7 3.5 0.1 3.5"))
    for kind in ("warm", "cold") if currents else ():
        if any(a[0] == kind for a in arrows):
            ents.append(dict(kind="line", label="%s current" % kind, stroke=CURRENT_COL[kind], width=1.6))
    if gyres:
        ents += [dict(kind="line", label=mpw_gyres.LABEL[k], stroke=mpw_gyres.COL[k], width=2.0)
                 for k in mpw_gyres.LABEL if any(a[0] == k for a in arrows)]
    if fan and sym_counts:
        for key, lab, d in (("peaks", "mountains", "M2 9L11 0L20 9"), ("hills", "hills", "M4 9Q11 2 18 9"),
                            ("trees", "forest", "M6 8a3 3.3 0 1 1 6 0ZM14 9a3 3.3 0 1 1 6 0Z")):
            if sym_counts[key]:
                ents.append(dict(kind="glyph", label=lab, d=d))
    lg, lbox = legend_svg(ents, frame, st)
    placed, dropped = place_labels(feats, frame, st, reserved=[tb, sbox, nbox, lbox], metrics=metrics)
    times["labels"] = time.perf_counter() - t0 - times["raster"] - times["features"]
    o.append('<g class="labels" font-family="%s" fill="%s" stroke="%s" stroke-width="2.5" paint-order="stroke" '
             'stroke-linejoin="round">' % (fam, st["ink"], st["halo"]))
    for lb in placed:
        attrs = ['class="lbl"', 'x="%.1f"' % lb["x"], 'y="%.1f"' % lb["y"], 'font-size="%g"' % lb["size"]]
        if lb["anchor"] != "start":
            attrs.append('text-anchor="%s"' % lb["anchor"])
        if lb["ls"]:
            attrs.append('letter-spacing="%g"' % lb["ls"])
        if lb["italic"]:
            attrs.append('font-style="italic"')
        if lb["angle"]:
            attrs.append('transform="rotate(%g %.1f %.1f)"' % (lb["angle"], lb["x"], lb["y"]))
        if fan:
            arc = None
            if lb.get("arc"):
                a = arc_offsets(lb["text"], lb["size"], lb["arc"], lb["ls"], st.get("mono"), metrics)
                arc = a[:2]
            attrs.extend(_inked_attrs(rc["seed"], lb["text"], lb["size"], arc))
        o.append("<text %s>%s</text>" % (" ".join(attrs), escape(lb["text"])))
    o.append("</g>")
    if fan:
        o.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="%s" fill-opacity="0.92" stroke="%s" '
                 'stroke-width="1.6"/>' % (tb[0], tb[1], tb[2] - tb[0], tb[3] - tb[1], st["halo"], st["ink"]))
        o.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="none" stroke="%s" stroke-width="0.6"/>'
                 % (tb[0] + 3.5, tb[1] + 3.5, tb[2] - tb[0] - 7, tb[3] - tb[1] - 7, st["ink"]))
    else:
        o.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="%s" fill-opacity="0.75"/>'
                 % (tb[0], tb[1], tb[2] - tb[0], tb[3] - tb[1], st["halo"]))
    if isize:
        o.append('<text class="title" x="%.1f" y="%.1f" font-family="%s" font-size="%d" fill="%s"><tspan class="initial" '
                 'font-size="%d" fill="%s">%s</tspan>%s</text>'
                 % (tx_, ty_, fam, tsize, st["ink"], isize, INITIAL_RED, escape(title[0]), escape(title[1:])))
    else:
        o.append('<text class="title" x="%.1f" y="%.1f" font-family="%s" font-size="%d" fill="%s">%s</text>'
                 % (tx_, ty_, fam, tsize, st["ink"], escape(title)))
    o += lg + sb + na
    if grid:
        if not 1 <= grid <= 26:
            raise ValueError("--grid wants 1 to 26 columns")
        o += ref_grid_svg(Hs, grid, st)
    if fan:
        o += ornate_frame(Hs, st)
    else:
        o.append('<rect width="%d" height="%.1f" fill="none" stroke="%s" stroke-width="2"/>' % (W, Hs, st["ink"]))
    times["total"] = time.perf_counter() - t0
    info = dict(style=style_name, placed=len(placed), dropped=[x["text"] for x in dropped],
                legend=[e["label"] for e in ents], scale_km=km, width=int(W), height=round(Hs, 1), times=times,
                labels=placed)
    if sym_counts:
        info["symbols"] = sym_counts
    if currents or gyres:
        info["currents"] = dict(warm=sum(a[0] == "warm" for a in arrows), cold=sum(a[0] == "cold" for a in arrows))
    parts["over"] = o
    return parts, info


# ------------------------------------------------------------------ browser export
def find_browser():
    import mpw
    return mpw.find_browser()


def svg_to(svg_path, out, browser=None, timeout=120, clear=False):
    """SVG to PNG or PDF with headless Chrome or Edge."""
    browser = browser or find_browser()
    if not browser:
        raise RuntimeError("PNG and PDF need Chrome or Edge (headless); none found. Install one, or write .svg")
    with open(svg_path, encoding="utf-8") as f:
        svg = f.read()
    root = ET.fromstring(svg.encode("utf-8"))
    w = int(float(root.get("width")))
    h = int(math.ceil(float(root.get("height"))))
    tmp = tempfile.mkdtemp(prefix="mpw-")
    try:
        html = os.path.join(tmp, "page.html")
        with open(html, "w", encoding="utf-8", newline="\n") as f:
            f.write('<!doctype html><html><head><meta charset="utf-8"><style>@page{size:%dpx %dpx;margin:0}'
                    'html,body{margin:0;padding:0;overflow:hidden}svg{display:block}</style></head><body>%s</body></html>'
                    % (w, h, svg))
        url = "file:///" + html.replace("\\", "/").lstrip("/")
        out_abs = os.path.abspath(out)
        args = [browser, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--no-first-run",
                "--no-default-browser-check", "--user-data-dir=" + os.path.join(tmp, "prof")]
        if out.lower().endswith(".pdf"):
            args += ["--no-pdf-header-footer", "--print-to-pdf=" + out_abs, url]
        else:
            scale = float(os.environ.get("MAPWRIGHT_PNG_SCALE", "1") or 1)
            if scale != 1:
                args.append("--force-device-scale-factor=%g" % scale)
            if clear:                    # keep the ground transparent
                args.append("--default-background-color=00000000")
            args += ["--window-size=%d,%d" % (w, h), "--screenshot=" + out_abs, url]
        if os.path.exists(out_abs):
            os.remove(out_abs)
        subprocess.run(args, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=timeout)
        if not os.path.isfile(out_abs):
            raise RuntimeError("browser did not write " + out)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return out


def write_out(svg, out, clear=False):
    ext = os.path.splitext(out)[1].lower()
    if ext not in (".svg", ".png", ".pdf"):
        raise ValueError("-o wants .svg, .png or .pdf")
    if ext == ".svg":
        with open(out, "w", encoding="utf-8", newline="\n") as f:
            f.write(svg)
        return out
    tmp = tempfile.mkdtemp(prefix="mpw-")
    try:
        p = os.path.join(tmp, "map.svg")
        with open(p, "w", encoding="utf-8", newline="\n") as f:
            f.write(svg)
        return svg_to(p, out, clear=True) if clear else svg_to(p, out)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


# ------------------------------------------------------------------ label bars
def labels_from_svg(svg, metrics=None):
    """Label boxes measured back from a rendered SVG's attributes (independent of the placer's state)."""
    root = ET.fromstring(svg.encode("utf-8"))
    w = float(root.get("width"))
    h = float(root.get("height"))
    vb = (root.get("viewBox") or "").split()
    if len(vb) == 4:        # label coordinates are in viewBox units (a styled composite is drawn at another pixel size)
        w, h = float(vb[2]), float(vb[3])
    fam = ""
    out = []
    for g in root.iter(SVGNS + "g"):
        if g.get("class") != "labels":
            continue
        fam = g.get("font-family", "")
        for t in g.iter(SVGNS + "text"):
            ang = 0.0
            tr = t.get("transform")
            if tr and tr.startswith("rotate("):
                ang = float(tr[7:-1].split()[0])
            box = text_box(float(t.get("x")), float(t.get("y")), float(t.get("font-size")), t.text or "",
                           t.get("text-anchor", "start"), ang, float(t.get("letter-spacing", 0)), 0.0,
                           "monospace" in fam, metrics)
            out.append((t.text or "", box))
    return out, w, h


def label_bars(svg, png_path=None):
    """Label proof bars: overlaps, edge cuts, OCR read-back. Returns [(name, ok, detail)] with ok None = skipped."""
    labs, w, h = labels_from_svg(svg)
    over = 0
    pairs = []
    for i in range(len(labs)):
        for j in range(i + 1, len(labs)):
            if overlap(labs[i][1], labs[j][1]):
                over += 1
                if len(pairs) < 3:
                    pairs.append("%s/%s" % (labs[i][0], labs[j][0]))
    cut = [t for t, b in labs if b[0] < 0 or b[1] < 0 or b[2] > w or b[3] > h]
    bars = [("labels: none overlap", over == 0, "%d labels, %d overlapping pairs%s"
             % (len(labs), over, (" e.g. " + ", ".join(pairs)) if pairs else "")),
            ("labels: none cut by the edge", not cut, "%d cut%s" % (len(cut), (": " + ", ".join(cut[:3])) if cut else ""))]
    tess = shutil.which("tesseract")
    if not tess:
        bars.append(("labels: read back by OCR", None, "skipped: tesseract not found (install it to run this bar)"))
    elif not png_path:
        bars.append(("labels: read back by OCR", None, "skipped: no PNG (needs Chrome or Edge to rasterise)"))
    else:
        r = subprocess.run([tess, png_path, "stdout"], capture_output=True, text=True, timeout=300)
        txt = "".join(ch for ch in r.stdout.lower() if ch.isalnum())
        words = [t for t, _ in labs]
        hit = [t for t in words if "".join(ch for ch in t.lower() if ch.isalnum()) in txt]
        bars.append(("labels: read back by OCR", len(hit) == len(words),
                     "%d of %d labels read back (bar unmeasured: every label must be read)" % (len(hit), len(words))))
    return bars


def check_labels(d, style_name=DEFAULT_STYLE):
    svg, info = render_svg(d, style_name)
    png = None
    if shutil.which("tesseract") and find_browser():
        tmp = tempfile.mkdtemp(prefix="mpw-")
        png = write_out(svg, os.path.join(tmp, "map.png"))
    return label_bars(svg, png)


# ------------------------------------------------------------------ serve
PAGE = """<!doctype html><html><head><meta charset="utf-8"><title>%s</title>
<meta name="viewport" content="width=device-width,initial-scale=1">
<style>html,body{margin:0;height:100%%;background:#222;overflow:hidden}#m{width:100%%;height:100%%;cursor:grab}
#m svg{width:100%%;height:100%%}#h{position:fixed;left:8px;bottom:8px;color:#ddd;font:12px sans-serif}</style></head>
<body><div id="m">%s</div><div id="h">drag to pan, wheel to zoom, double-click to reset</div><script>
const s=document.querySelector('#m svg');s.removeAttribute('width');s.removeAttribute('height');
const v0=s.getAttribute('viewBox').split(' ').map(Number);let v=v0.slice();
function set(){s.setAttribute('viewBox',v.join(' '))}
s.addEventListener('wheel',e=>{e.preventDefault();const r=s.getBoundingClientRect();
const k=e.deltaY>0?1.2:1/1.2;const sc=Math.max(v[2]/r.width,v[3]/r.height);
const ox=v[0]+(e.clientX-r.left-(r.width-v[2]/sc)/2)*sc,oy=v[1]+(e.clientY-r.top-(r.height-v[3]/sc)/2)*sc;
v=[ox-(ox-v[0])*k,oy-(oy-v[1])*k,v[2]*k,v[3]*k];set()},{passive:false});
let d=null;s.addEventListener('mousedown',e=>{d=[e.clientX,e.clientY,v[0],v[1]]});
addEventListener('mouseup',()=>d=null);addEventListener('mousemove',e=>{if(!d)return;const r=s.getBoundingClientRect();
const sc=Math.max(v[2]/r.width,v[3]/r.height);v[0]=d[2]-(e.clientX-d[0])*sc;v[1]=d[3]-(e.clientY-d[1])*sc;set()});
s.addEventListener('dblclick',()=>{v=v0.slice();set()});
</script></body></html>
"""
LOOPBACK = "127.0.0.1"


def make_server(svg, title="mapwright", port=0):
    """HTTP server for the pan/zoom page, bound to 127.0.0.1 only."""
    body = (PAGE % (escape(title), svg)).encode("utf-8")

    class H(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            if self.path.split("?")[0] not in ("/", "/index.html", "/map.svg"):
                self.send_error(404)
                return
            data = svg.encode("utf-8") if self.path.startswith("/map.svg") else body
            self.send_response(200)
            self.send_header("Content-Type", "image/svg+xml" if self.path.startswith("/map.svg")
                             else "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def log_message(self, *a):
            pass
    return http.server.ThreadingHTTPServer((LOOPBACK, port), H)


# ------------------------------------------------------------------ sheet
def sheet_svg(items, cols=None, cell=480.0):
    """items: [(caption, svg_text)]. Nests each map in one SVG grid."""
    n = len(items)
    cols = cols or min(n, 3)
    rows_n = int(math.ceil(n / float(cols)))
    parts = []
    hs = []
    for cap, svg in items:
        root_open = svg.index(">", svg.index("<svg")) + 1
        close = svg.rindex("</svg>")
        tag = svg[:root_open]
        vb = tag.split('viewBox="')[1].split('"')[0].split()
        hs.append(float(vb[3]) / float(vb[2]) * cell)
        parts.append((cap, vb, svg[root_open:close]))
    ch = max(hs) + 28
    gap = 12
    tw = cols * cell + (cols + 1) * gap
    th = rows_n * ch + (rows_n + 1) * gap
    o = ['<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d">' % (tw, th, tw, th),
         '<rect width="100%" height="100%" fill="#f4f4f2"/>']
    for i, (cap, vb, inner) in enumerate(parts):
        cx = gap + (i % cols) * (cell + gap)
        cy = gap + (i // cols) * (ch + gap)
        o.append('<text x="%.1f" y="%.1f" font-family="%s" font-size="15" fill="#222">%s</text>'
                 % (cx, cy + 16, SANS.replace("'", "&apos;"), escape(cap)))
        o.append('<svg x="%.1f" y="%.1f" width="%.1f" height="%.1f" viewBox="%s">' % (cx, cy + 24, cell, hs[i], " ".join(vb)))
        o.append(inner)
        o.append("</svg>")
    o.append("</svg>")
    return "\n".join(o) + "\n"
