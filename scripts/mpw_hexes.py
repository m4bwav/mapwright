"""A numbered hex grid of a stated size over a map picture or a recipe's map (wishlist W10). Standard library only.

Numbers and layout are those of `gen hexcrawl`: column then row as four digits, 0101 top left, flat-topped hexes with
the odd columns half a hex lower. The size of a hex is the distance between the middles of two neighbours.
"""
import csv
import math
import re

SQ3 = math.sqrt(3.0)
UNITS = {"km": 1.0, "mi": 1.609344, "m": 0.001}
MOST = 99               # columns or rows a four-digit number can hold


def parse_size(text):
    """'10km' -> (10.0, 'km')."""
    m = re.match(r"^\s*(\d+(?:\.\d+)?)\s*(km|mi|m|px)\s*$", text)
    if not m or float(m.group(1)) <= 0:
        raise ValueError("--hexes wants a size with its unit, such as 10km, 6mi, 500m or 40px")
    return float(m.group(1)), m.group(2)


class HexGrid:
    """Hexes over a w x h rectangle. sx, sy: rectangle units per size unit along x and y; `size` in size units."""

    def __init__(self, w, h, size, sx=1.0, sy=None, point=False, origin=None):
        self.w, self.h, self.size, self.sx, self.sy, self.point = w, h, size, sx, sy or sx, point
        self.r = size / SQ3                         # middle to corner
        if origin:
            self.ox, self.oy = origin[0] / self.sx, origin[1] / self.sy
        else:                                       # 0101 stands whole in the corner
            self.ox, self.oy = (size / 2, self.r) if point else (self.r, size / 2)
        across, down = w / self.sx, h / self.sy
        if max(across, down) / size > 4 * MOST:
            raise ValueError("hexes this small need more than %d columns or rows; make them larger" % MOST)
        self.cols = self.rows = 0
        for i in range(5 * MOST):
            for j in (0, 1):
                if self._mid(i, j)[0] < across:
                    self.cols = max(self.cols, i + 1)
                if self._mid(j, i)[1] < down:
                    self.rows = max(self.rows, i + 1)
        if max(self.cols, self.rows) > MOST:
            raise ValueError("%d x %d hexes: a four-digit number holds %d columns and rows; make the hexes larger"
                             % (self.cols, self.rows, MOST))
        if not self.cells():
            raise ValueError("not one hex of this size has its middle on the map")

    def _mid(self, c, q):
        if self.point:
            return self.ox + self.size * (c + 0.5 * (q & 1)), self.oy + 1.5 * self.r * q
        return self.ox + 1.5 * self.r * c, self.oy + self.size * (q + 0.5 * (c & 1))

    def middle(self, c, q):
        x, y = self._mid(c, q)
        return x * self.sx, y * self.sy

    def cells(self):
        """Numbered hexes: those with their middle on the map."""
        out = []
        for c in range(self.cols):
            for q in range(self.rows):
                x, y = self.middle(c, q)
                if 0 <= x < self.w and 0 <= y < self.h:
                    out.append((c, q))
        return out

    def at(self, x, y):
        """(column, row) of the hex that holds a point; at the edge it can be one without a number."""
        x, y = x / self.sx, y / self.sy
        if self.point:
            q0 = int(round((y - self.oy) / (1.5 * self.r)))
            near = [(int(round((x - self.ox) / self.size - 0.5 * (q & 1))) + d, q) for q in (q0 - 1, q0, q0 + 1)
                    for d in (-1, 0, 1)]
        else:
            c0 = int(round((x - self.ox) / (1.5 * self.r)))
            near = [(c, int(round((y - self.oy) / self.size - 0.5 * (c & 1))) + d) for c in (c0 - 1, c0, c0 + 1)
                    for d in (-1, 0, 1)]
        return min(near, key=lambda t: ((self._mid(*t)[0] - x) ** 2 + (self._mid(*t)[1] - y) ** 2, t))

    def corners(self, c, q):
        x, y = self._mid(c, q)
        a0 = 30 if self.point else 0
        return [((x + self.r * math.cos(math.radians(a0 + 60 * k))) * self.sx,
                 (y + self.r * math.sin(math.radians(a0 + 60 * k))) * self.sy) for k in range(6)]


def number(c, q):
    return "%02d%02d" % (c + 1, q + 1)


def svg(grid, ink="#2b2118", halo="#ffffff", label=None, font="Arial, Helvetica, sans-serif"):
    """(SVG lines, are the numbers drawn). Each side is drawn once; hexes cut by the edge may have no number."""
    seen, d = set(), []
    c0, q0 = grid.at(0, 0)
    for c in range(min(c0, 0) - 1, grid.cols + 1):
        for q in range(min(q0, 0) - 1, grid.rows + 1):
            k = grid.corners(c, q)
            for a, b in zip(k, k[1:] + k[:1]):
                if max(a[0], b[0]) < 0 or min(a[0], b[0]) > grid.w or max(a[1], b[1]) < 0 or min(a[1], b[1]) > grid.h:
                    continue
                a, b = ("%.1f" % (a[0] + 0.0), "%.1f" % a[1]), ("%.1f" % b[0], "%.1f" % b[1])
                key = (round((float(a[0]) + float(b[0])) * 2), round((float(a[1]) + float(b[1])) * 2))
                if not any((key[0] + i, key[1] + j) in seen for i in (-1, 0, 1) for j in (-1, 0, 1)):
                    seen.add(key)
                    d.append("M%s %sL%s %s" % (a + b))
    tall = grid.size * min(grid.sx, grid.sy)        # px from side to side
    o = ['<g class="hexes" fill="none" stroke="%s" stroke-width="%.2f" stroke-opacity="0.7">'
         % (ink, max(0.5, min(1.2, tall / 40))), '<path d="%s"/>' % "".join(d), "</g>"]
    fs = min(12.0, 0.2 * tall)
    named = fs >= 5.0
    if named:
        o.append('<g class="hex-numbers" font-family="%s" font-size="%.1f" fill="%s" stroke="%s" stroke-width="%.1f" '
                 'stroke-opacity="0.7" paint-order="stroke" text-anchor="middle">' % (font, fs, ink, halo, fs / 5))
        up = 0.34 * grid.size * grid.sy
        for c, q in grid.cells():
            x, y = grid.middle(c, q)
            o.append('<text x="%.1f" y="%.1f">%s</text>' % (x, y - up + fs * 0.7, number(c, q)))
        o.append("</g>")
    if label:
        w = 6.2 * len(label) + 14
        x, y = (grid.w - w) / 2, grid.h - 26
        o.append('<g class="hex-scale" font-family="%s" font-size="11"><rect x="%.1f" y="%.1f" width="%.1f" height="18" '
                 'fill="%s" fill-opacity="0.85" stroke="%s" stroke-width="0.6"/><text x="%.1f" y="%.1f" '
                 'text-anchor="middle" fill="%s">%s</text></g>'
                 % (font, x, y, w, halo, ink, grid.w / 2, y + 12.5, ink, label))
    return o, named


def overlay(text, lines):
    """The hex lines put into a finished SVG: under its labels when it has them, else on top."""
    at = text.find('<g class="labels"')
    if at < 0:
        at = text.rindex("</svg>")
    return text[:at] + "\n".join(lines) + "\n" + text[at:]


def scale_text(size, unit):
    return None if unit == "px" else "1 hex = %g %s" % (size, unit)


# ------------------------------------------------------------------ pictures
def picture_scale(co, units, w, h, metres):
    """((px per km along x, along y), note) in the middle of a georeferenced picture.

    co: affine pixel -> world; metres(lat1, lon1, lat2, lon2) measures on the ellipsoid."""
    a, b, c, d, e, f = co
    at = lambda x, y: (a * x + b * y + c, d * x + e * y + f)       # noqa: E731
    ends = [at(0, 0), at(w, 0), at(0, h), at(w, h)]
    if units == "m" or units is None and any(abs(x) > 360.5 or abs(y) > 90.5 for x, y in ends):
        return (1000.0 / math.hypot(a, d), 1000.0 / math.hypot(b, e)), None
    if any(abs(y) > 89.9 for _, y in ends):
        raise ValueError("this map reaches a pole, where a scale in the middle says nothing about the edges")
    mx, my, t = w / 2.0, h / 2.0, 0.0005
    got = []
    for dx, dy in ((t * w, 0), (0, t * h)):
        p, q = at(mx - dx, my - dy), at(mx + dx, my + dy)
        got.append(2 * (dx or dy) / (metres(p[1], p[0], q[1], q[0]) / 1000.0))
    lat = at(mx, my)[1]
    top, low = (100 * (math.cos(math.radians(at(mx, y)[1])) / math.cos(math.radians(lat)) - 1) for y in (0, h))
    return tuple(got), ("hexes are true to size at latitude %.1f; measured east to west a hex covers %+.1f percent at "
                        "the top edge and %+.1f percent at the bottom edge" % (lat, top, low))


# ------------------------------------------------------------------ table
def world_rows(grid, rc, m, feats):
    """One row per numbered hex of a world or region: middle in map units, main land, share, mean height, places."""
    import mpw_gen as G
    x0, y0, x1, _ = rc["extent"]
    s = grid.w / (x1 - x0)
    got, towns = {}, {}
    for i in range(len(m["x"])):
        t = "sea" if m["ocean"][i] else "lake" if m["lake"][i] >= 0 else G.BIOMES[m["biome"][i]][0]
        got.setdefault(grid.at((m["x"][i] - x0) * s, (m["y"][i] - y0) * s), []).append((t, m["h"][i]))
    for f in feats:
        if f["properties"].get("kind") == "settlement" and f["properties"].get("name"):
            X, Y = f["geometry"]["coordinates"][:2]
            at = grid.at((X / 1000.0 - x0) * s, (G.WORLD - Y / 1000.0 - y0) * s)
            towns.setdefault(at, []).append(f["properties"]["name"])
    rows = [("hex", "x", "y", "land", "share", "height_m", "places")]
    for c, q in grid.cells():
        x, y = grid.middle(c, q)
        inside = got.get((c, q), [])
        names = [t for t, _ in inside]
        top = min(set(names), key=lambda t: (-names.count(t), t)) if names else ""
        dry = [h * G.ELEV_LAND for t, h in inside if t != "sea"]
        rows.append((number(c, q), "%.2f" % (x / s + x0), "%.2f" % (y / s + y0), top,
                     "%.2f" % (names.count(top) / float(len(names))) if names else "",
                     "%.0f" % (sum(dry) / len(dry)) if dry else "", "; ".join(sorted(towns.get((c, q), [])))))
    return rows


def picture_rows(grid, f, co=None):
    """One row per numbered hex of a picture: middle in pixels, and in map coordinates when it is georeferenced."""
    rows = [("hex", "px", "py") + (("x", "y") if co else ())]
    for c, q in grid.cells():
        x, y = (v / f for v in grid.middle(c, q))
        rows.append((number(c, q), "%.1f" % x, "%.1f" % y) + (
            ("%.7g" % (co[0] * x + co[1] * y + co[2]), "%.7g" % (co[3] * x + co[4] * y + co[5])) if co else ()))
    return rows


def write_table(path, rows):
    with open(path, "w", encoding="utf-8", newline="") as f:
        csv.writer(f, lineterminator="\n").writerows(rows)
