"""mapwright sub-hex maps: one hex of a larger map in small hexes (wishlist W11). Standard library only.

The parent is a `gen hexcrawl` folder, or a world or region under a hex grid of a stated size (the grid of
`render --hexes`). RATIO small hexes span one large hex from side to side, on a lattice shared by the whole parent map.
On that lattice every small hex lies whole inside a large one or has its middle on a side, so the hexes on a side
belong to both child maps. Each has one owner, and only the owner's rule sets its land: two neighbouring child maps
made apart from each other agree on their common side.

Hexcrawl parent: KEEP of the hexes a large hex owns keep its terrain, to the nearest whole hex. The others take the
terrain of the neighbour they face, or one that goes with the parent's. World parent: the land is read off the world.
"""
import math
import os
import time
from xml.sax.saxutils import escape

import mpw_gen as G
import mpw_hexcrawl as C
import mpw_hexes as X
import mpw_names
import mpw_places as P

VERSION = "subhex-1"
KEEP = 0.8
RATIOS = (2, 12)
SITE_PER = 18           # small hexes for each minor site on a hexcrawl child
GOES_WITH = {"grassland": "forest", "forest": "grassland", "hills": "forest", "mountains": "hills", "marsh": "grassland",
             "heath": "hills", "lake": "marsh"}
SIDES = ((1, 0), (0, 1), (-1, 1), (-1, 0), (0, -1), (1, -1))        # neighbours on the slanted axes u, v
WOODS = ("boreal forest", "temperate seasonal forest", "temperate rainforest", "tropical seasonal forest",
         "tropical rainforest")


# ------------------------------------------------------------------ lattice
def to_uv(num, point):
    """Slanted coordinates of a numbered hex: whole numbers, and n of them make n^2 small hexes per large one."""
    c, q = C.parse_hex(num)
    if point:
        c, q = q, c
    return c, q - (c - (c & 1)) // 2


def to_num(u, v, point):
    q = v + (u - (u & 1)) // 2
    c, q = (q, u) if point else (u, q)
    return X.number(c, q) if 0 <= c < X.MOST and 0 <= q < X.MOST else None


def reach(du, dv):
    """How far a small hex lies from the middle of a large one: under n inside, n on a side, above n outside."""
    return max(abs(2 * du + dv), abs(du + 2 * dv), abs(du - dv))


def plane(u, v, point):
    """Middle of a hex in sizes of that hex, x east and y south, from hex 0101."""
    a, b = u * X.SQ3 / 2, v + u / 2.0
    return (b, a) if point else (a, b)


def ring(n):
    """Offsets of every small hex that touches a large one."""
    m = 2 * n // 3 + 1
    return [(i, j) for i in range(-m, m + 1) for j in range(-n, n + 1) if reach(i, j) <= n]


def local_number(du, dv, n, point):
    """Number of a small hex inside its owner: column then row, 0101 top left, odd columns lower."""
    k = 2 * n // 3
    c = du + k
    b2 = n if (n + k) % 2 == 0 else n + 1           # twice the row of the middle
    q = (2 * dv + du + b2 - (c & 1)) // 2
    return X.number(q, c) if point else X.number(c, q)


class Lattice:
    """The parent's hexes that exist around one of them, and who owns which small hex."""

    def __init__(self, nums, n, point):
        self.n, self.point = n, point
        self.at = {to_uv(h, point): h for h in nums}

    def near(self, h):
        u, v = to_uv(h, self.point)
        return [(self.at.get((u + a, v + b)), (a, b)) for a, b in SIDES]

    def owner(self, s):
        """The large hex a small one belongs to; on a side the first of those it touches."""
        n = self.n
        u, v = s[0] // n, s[1] // n
        got = [p for p in ((u + a, v + b) for a in (-1, 0, 1, 2) for b in (-1, 0, 1, 2))
               if p in self.at and reach(s[0] - n * p[0], s[1] - n * p[1]) <= n]
        return self.at[min(got)] if got else None

    def touching(self, h):
        u, v = to_uv(h, self.point)
        return [(self.n * u + i, self.n * v + j) for i, j in ring(self.n)]

    def owned(self, h):
        return [s for s in self.touching(h) if self.owner(s) == h]

    def name(self, s, h):
        u, v = to_uv(h, self.point)
        return "%s.%s" % (h, local_number(s[0] - self.n * u, s[1] - self.n * v, self.n, self.point))

    def reach(self, s, h):
        u, v = to_uv(h, self.point)
        return reach(s[0] - self.n * u, s[1] - self.n * v)


# ------------------------------------------------------------------ land
def hexcrawl_land(lat, data, h, seen):
    """{small hex: terrain} for all a large hex owns. Depends on that hex and its six neighbours only."""
    if h in seen:
        return seen[h]
    n, seed, land = lat.n, data["seed"], data["hexes"]
    mine = land[h]
    own = lat.owned(h)
    score = []
    for s in own:
        e = lat.reach(s, h) / float(n)
        x, y = plane(s[0], s[1], lat.point)
        facing = min(((lat.reach(s, o), o) for o, _ in lat.near(h) if o), default=(9 * n, None))[1]
        other = facing is not None and land[facing] != mine
        rank = 0.55 * G.fbm(seed + 1101, x / n, y / n, 1.7, 3) + (e ** 3 if other else 0.15 * e)
        score.append((-rank, s, land[facing] if other and e > 0.5 else GOES_WITH[mine]))
    score.sort()
    turn = int(round((1.0 - KEEP) * len(own)))
    seen[h] = {s: (t if i < turn else mine) for i, (_, s, t) in enumerate(score)}
    return seen[h]


def land_of(lat, data, s, seen):
    if data["kind"] == "world":
        return data["land"]["%d,%d" % s]
    return hexcrawl_land(lat, data, lat.owner(s), seen)[s]


def colour(t):
    if t in C.TERRAIN:
        return C.TERRAIN[t][1]
    return {"sea": "#9cc3dc", "lake": "#7fb2d6"}.get(t) or dict((b[0], b[1]) for b in G.BIOMES)[t]


# ------------------------------------------------------------------ parents
def _around(num, point, exists, far=2):
    u, v = to_uv(num, point)
    out = []
    for a in range(-far, far + 1):
        for b in range(-far, far + 1):
            if max(abs(a), abs(b), abs(a + b)) <= far:
                h = to_num(u + a, v + b, point)
                if h in exists:
                    out.append(h)
    return sorted(out)


def read_hexcrawl(d, num):
    hc, sb = P.load(d, "hexcrawl.json"), P.load(d, "sandbox.json")
    land = {x["hex"]: x["terrain"] for x in hc["hexes"]}
    if num not in land:
        raise ValueError("hex %s is not on %s" % (num, hc["name"]))
    feats = {x["hex"]: x["feature"] for x in hc["hexes"]}
    called = {f["letter"]: f["name"] for f in sb["geography"]}
    key = next((dict(title=k["title"], kind=k["kind"]) for k in sb["keys"] if k["hex"] == num), None)
    rc = P.load(d, "recipe.json")
    return dict(kind="hexcrawl", name=hc["name"], seed=rc["seed"], language=rc["language"], point=False,
                size=sb["overview"]["miles_per_hex"], unit="mi", hexes={h: land[h] for h in _around(num, False, land)},
                key=key, feature=called.get(feats[num]))


def _clip(line, mid, r):
    """Runs of a polyline within r of a point (one vertex beyond is kept, so a line meets the edge)."""
    near = [math.hypot(p[0] - mid[0], p[1] - mid[1]) <= r for p in line]
    keep = [near[i] or (i and near[i - 1]) or (i + 1 < len(line) and near[i + 1]) for i in range(len(line))]
    runs, run = [], []
    for p, k in zip(line, keep):
        if k:
            run.append(p)
        elif run:
            runs.append(run)
            run = []
    return [r_ for r_ in runs + [run] if len(r_) > 1]


def read_world(d, num, n, size_text, point, origin):
    """What the child needs of a world or region: land at each small hex, lines and places, and shares by its cells."""
    if not size_text:
        raise ValueError("a world has no hexes of its own: give the --hex-size used with `render --hexes`, such as 50km")
    size, unit = X.parse_size(size_text)
    if unit == "px":
        raise ValueError("--hex-size wants km, mi or m")
    rc, m = P.load(d, "recipe.json"), P.load(d, "mesh.json")
    x0, y0, x1, y1 = rc["extent"]
    s = 1000.0 / (x1 - x0)
    ku = rc["params"].get("km_per_unit") or 1.0
    grid = X.HexGrid(1000.0, (y1 - y0) * s, size, s / ku * X.UNITS[unit], point=point, origin=origin)
    nums = {X.number(*t) for t in grid.cells()}
    if num not in nums:
        raise ValueError("hex %s is not on this map (%d columns by %d rows)" % (num, grid.cols, grid.rows))
    hexes = _around(num, point, nums)
    lat = Lattice(hexes, n, point)
    step = size * X.UNITS[unit] / ku                # map units from middle to middle
    ox, oy = grid.ox * step / size + x0, grid.oy * step / size + y0
    find = G.Grid(m["x"], m["y"], m["sp"])

    def there(t):
        x, y = plane(t[0], t[1], point)
        return ox + x * step / n, oy + y * step / n

    def land_at(i):
        return "sea" if m["ocean"][i] else "lake" if m["lake"][i] >= 0 else G.BIOMES[m["biome"][i]][0]
    land, high = {}, {}
    for h in [num] + [o for o, _ in lat.near(num) if o]:
        for t in lat.touching(h):
            x, y = there(t)
            inside = x0 <= x <= x1 and y0 <= y <= y1
            i = find.near(min(x1, max(x0, x)), min(y1, max(y0, y)), 1)[0][1]
            land["%d,%d" % t] = land_at(i) if inside else "off the map"
            high["%d,%d" % t] = int(round(m["h"][i] * (G.ELEV_SEA if m["ocean"][i] else G.ELEV_LAND)))
    u, v = to_uv(num, point)
    mid = there((n * u, n * v))
    cells = [land_at(i) for i in range(len(m["x"]))
             if X.number(*_safe(grid.at((m["x"][i] - x0) * s, (m["y"][i] - y0) * s))) == num]
    rel = lambda p: [round((p[0] / 1000.0 - mid[0]) / step, 5),       # noqa: E731
                     round((G.WORLD - p[1] / 1000.0 - mid[1]) / step, 5)]
    lines, places = [], []
    for f in P.load(d, "features.geojson")["features"]:
        k, g = f["properties"].get("kind"), f["geometry"]
        if k in ("river", "road") and g["type"] == "LineString":
            for run in _clip([rel(p) for p in g["coordinates"]], (0.0, 0.0), 0.72):
                lines.append(dict(kind=k, name=f["properties"].get("name"), line=run))
        elif k == "settlement":
            p = rel(g["coordinates"])
            if math.hypot(*p) < 0.6:
                t = min(lat.touching(num), key=lambda t: (math.dist(plane(t[0] - n * u, t[1] - n * v, point),
                                                                    (p[0] * n, p[1] * n)), t))
                places.append(dict(name=f["properties"].get("name") or "", rank=f["properties"]["rank"], at=p, hex=list(t)))
    return dict(kind="world", name=rc.get("title") or rc.get("name") or "world seed %s" % rc["seed"], seed=rc["seed"],
                point=point, size=size, unit=unit, hexes={h: None for h in hexes}, land=land, height=high,
                cells=len(cells), shares={t: round(cells.count(t) / float(len(cells)), 4) for t in sorted(set(cells))},
                lines=lines, places=places)


def _safe(t):
    return (t if t[0] >= 0 and t[1] >= 0 else (98, 98))


# ------------------------------------------------------------------ child
def build(data, num, n, out, version):
    t0 = time.perf_counter()
    lat = Lattice(data["hexes"], n, data["point"])
    seen, rows, own = {}, [], []
    for s in lat.touching(num):
        o = lat.owner(s)
        row = dict(hex=lat.name(s, o), of=o, at=list(s), terrain=land_of(lat, data, s, seen))
        if lat.reach(s, num) == n:
            row["shared"] = sorted(h for h in lat.at.values() if lat.reach(s, h) == n)
        if data["kind"] == "world":
            row["height_m"] = data["height"]["%d,%d" % s]
        rows.append(row)
        if o == num:
            own.append((s, row))
    sites = []
    if data["kind"] == "hexcrawl":
        namer = mpw_names.Namer(data["language"])
        c, q = C.parse_hex(num)
        r = P.Rng(data["seed"], 11000 + 100 * c + q)
        dry = [(s, row) for s, row in own if row["terrain"] != "lake"]
        if data["key"]:
            home = [t for t in dry if t[1]["terrain"] == data["hexes"][num]] or dry or own
            s, row = min(home, key=lambda t: (lat.reach(t[0], num), t[0]))
            sites.append(dict(hex=row["hex"], kind=data["key"]["kind"], title=data["key"]["title"], parent=True))
        free = [t for t in dry if t[1]["hex"] not in {x["hex"] for x in sites}]
        for i in range(min(len(free), int(round(len(own) / float(SITE_PER))))):
            s, row = free.pop(r.randint(0, len(free) - 1))
            kind = C._pick_kind(r, row["terrain"])
            sites.append(dict(hex=row["hex"], kind=kind, title="%s %s" % (namer.name("subsite", (c, q, i)), kind)))
    else:
        for p in data["places"]:
            s = tuple(p["hex"])
            sites.append(dict(hex=lat.name(s, lat.owner(s)), kind=p["rank"], title=p["name"], at=p["at"]))
    count = {}
    for _, row in own:
        count[row["terrain"]] = count.get(row["terrain"], 0) + 1
    body = dict(parent=dict(kind=data["kind"], name=data["name"], hex=num, terrain=data["hexes"][num]),
                ratio=n, size=data["size"], unit=data["unit"], small=round(data["size"] / float(n), 6),
                owned=len(own), shares={t: round(k / float(len(own)), 4) for t, k in sorted(count.items())},
                hexes=rows, sites=sites)
    if data.get("feature"):
        body["parent"]["feature"] = data["feature"]
    os.makedirs(out, exist_ok=True)
    P.dump(os.path.join(out, "parent.json"), data)
    P.dump(os.path.join(out, "subhex.json"), body)
    P.dump(os.path.join(out, "sources.json"), {"files": [], "note": "made from the parent map; nothing fetched"})
    P.dump(os.path.join(out, "recipe.json"), dict(kind="subhex", seed=data["seed"], tool_version=version,
                                                  subhex_version=VERSION, params=dict(hex=num, ratio=n)))
    with open(os.path.join(out, "map.svg"), "w", encoding="utf-8", newline="\n") as f:
        f.write(render_svg(data, body))
    return dict(out=out, kind="subhex", hex=num, name=data["name"], ratio=n, hexes=len(own), shared=sum("shared" in x for x in rows),
                shares=body["shares"], sites=len(sites), small="%g %s" % (body["small"], data["unit"]),
                cells=data.get("cells"), times=dict(total=round(time.perf_counter() - t0, 3)))


def gen_subhex(parent, num, out, ratio=6, version="0", size=None, point=False, origin=None):
    if not RATIOS[0] <= ratio <= RATIOS[1]:
        raise ValueError("--ratio is %d to %d small hexes across a large one" % RATIOS)
    C.parse_hex(num)
    kind = P.load(parent, "recipe.json")["kind"]
    if kind == "hexcrawl":
        if size or point or origin:
            raise ValueError("a hexcrawl has its own grid; --hex-size, --hex-point and --hex-origin are for worlds")
        data = read_hexcrawl(parent, num)
    elif kind in ("world", "region"):
        data = read_world(parent, num, ratio, size, point, origin)
    else:
        raise ValueError("--parent wants a hexcrawl, a world or a region, not a %s" % kind)
    return build(data, num, ratio, out, version)


def regenerate(d, tmp):
    rc = P.load(d, "recipe.json")
    build(P.load(d, "parent.json"), rc["params"]["hex"], rc["params"]["ratio"], tmp, rc["tool_version"])


# ------------------------------------------------------------------ drawing
ST = dict(C.ST, parent="#2b2118", river="#3f78a8", road="#8a4a2a")


def _mark(t, high, x, y, r, ink):
    """A small sign for the land: peak, hill, tree or marsh."""
    if t == "mountains" or high is not None and high > 1500 and t not in ("sea", "lake"):
        return '<path d="M%.1f %.1fL%.1f %.1fL%.1f %.1f" stroke="%s"/>' % (x - r, y + r * 0.6, x, y - r * 0.8, x + r, y + r * 0.6, ink)
    if t == "hills" or high is not None and high > 800 and t not in ("sea", "lake"):
        return '<path d="M%.1f %.1fQ%.1f %.1f %.1f %.1f" stroke="%s"/>' % (x - r, y + r * 0.4, x, y - r, x + r, y + r * 0.4, ink)
    if t == "forest" or t in WOODS:
        return '<path d="M%.1f %.1fv%.1f" stroke="%s"/><circle cx="%.1f" cy="%.1f" r="%.1f" stroke="%s"/>' % (
            x, y + r * 0.8, -r * 0.7, ink, x, y - r * 0.35, r * 0.5, ink)
    if t == "marsh":
        return '<path d="M%.1f %.1fh%.1fM%.1f %.1fh%.1f" stroke="%s"/>' % (x - r, y, r * 2, x - r * 0.5, y + r * 0.5, r, ink)
    return ""


def render_svg(data, body, st=ST):
    n, point, num = body["ratio"], data["point"], body["parent"]["hex"]
    big = 620.0                                     # px across the large hex, side to side
    small = big / n
    f = escape(st["font"], {"'": "&apos;"})
    rad = small / X.SQ3
    cx, cy = 60 + big / X.SQ3 + rad, 80 + big / 2 + rad
    if point:
        cx, cy = 60 + big / 2 + rad, 70 + big / X.SQ3 + rad
    w, h = int(2 * cx + 250), int(2 * cy + 20)
    u0, v0 = to_uv(num, point)
    a0 = 30 if point else 0

    def at(s):
        x, y = plane(s[0] - n * u0, s[1] - n * v0, point)
        return cx + x * small, cy + y * small

    def shape(x, y, r):
        return "M" + "L".join("%.1f %.1f" % (x + r * math.cos(math.radians(a0 + 60 * i)),
                                            y + r * math.sin(math.radians(a0 + 60 * i))) for i in range(6)) + "Z"
    o = ['<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d">' % (w, h, w, h),
         '<rect width="100%%" height="100%%" fill="%s"/>' % st["bg"]]
    place = {x["hex"]: at(x["at"]) for x in body["hexes"]}
    for x in body["hexes"]:
        px, py = place[x["hex"]]
        fill = st["bg"] if x["terrain"] == "off the map" else colour(x["terrain"])
        o.append('<path class="sub" d="%s" fill="%s"%s stroke="%s" stroke-width="0.6"/>'
                 % (shape(px, py, rad), fill, "" if x["of"] == num else ' fill-opacity="0.55"', st["grid"]))
    o.append('<g class="marks" fill="none" stroke-width="1" stroke-opacity="0.45" stroke-linecap="round" stroke-linejoin="round">')
    busy = {s["hex"] for s in body["sites"]}
    for x in body["hexes"]:
        if x["hex"] not in busy:
            px, py = place[x["hex"]]
            o.append(_mark(x["terrain"], x.get("height_m"), px, py + rad * 0.15, rad * 0.32, st["ink"]))
    o.append("</g>")
    edge = shape(cx, cy, big / X.SQ3 + rad)
    if data.get("lines"):
        o.append('<defs><clipPath id="win"><path d="%s"/></clipPath></defs><g clip-path="url(#win)" fill="none" '
                 'stroke-linejoin="round" stroke-linecap="round">' % edge)
        for ln in data["lines"]:
            o.append('<path class="%s" d="M%s" stroke="%s" stroke-width="%s"%s/>' % (
                ln["kind"], "L".join("%.1f %.1f" % (cx + p[0] * big, cy + p[1] * big) for p in ln["line"]),
                st[ln["kind"]], "2.6" if ln["kind"] == "river" else "1.8", "" if ln["kind"] == "river" else ' stroke-dasharray="6 3"'))
        o.append("</g>")
    o.append('<path class="parent" d="%s" fill="none" stroke="%s" stroke-width="2.6"/>' % (shape(cx, cy, big / X.SQ3), st["parent"]))
    fs = max(6.0, min(11.0, rad * 0.36))
    o.append('<g class="sub-numbers" font-family="%s" font-size="%.1f" fill="%s" text-anchor="middle">' % (f, fs, st["grid"]))
    for x in body["hexes"]:
        if x["of"] == num:
            px, py = place[x["hex"]]
            o.append('<text x="%.1f" y="%.1f">%s</text>' % (px, py - rad * 0.55, x["hex"].split(".")[1]))
    o.append('</g><g class="neighbours" font-family="%s" font-size="13" fill="%s" text-anchor="middle">' % (f, st["ink"]))
    for a, b in SIDES:
        other = to_num(u0 + a, v0 + b, point)
        if other in data["hexes"]:
            x, y = plane(a, b, point)
            k = 0.5 * big + rad + 16
            o.append('<text x="%.1f" y="%.1f">%s</text>' % (cx + x * k, cy + y * k + 5, other))
    o.append("</g>")
    for i, s in enumerate(body["sites"]):
        px, py = (cx + s["at"][0] * big, cy + s["at"][1] * big) if "at" in s else place[s["hex"]]
        o.append('<circle class="site" cx="%.1f" cy="%.1f" r="%.1f" fill="%s" stroke="%s" stroke-width="1"/>'
                 '<text x="%.1f" y="%.1f" font-family="%s" font-size="10" font-weight="bold" fill="%s" text-anchor="middle">%d</text>'
                 % (px, py, 7.5, st["key"] if s.get("parent") or "at" in s else "#7a6a55", st["bg"], px, py + 3.6, f, st["bg"], i + 1))
    lx, y = 2 * cx + 6, 96.0
    o.append('<text x="30" y="36" font-family="%s" font-size="20" fill="%s">Hex %s of %s</text>' % (f, st["ink"], num, escape(data["name"])))
    sub = "%g %s across, in hexes of %g %s" % (body["size"], body["unit"], round(body["small"], 2), body["unit"])
    if body["parent"].get("feature"):
        sub += "; part of the " + body["parent"]["feature"]
    o.append('<text x="30" y="56" font-family="%s" font-size="12" fill="%s">%s</text>' % (f, st["grid"], escape(sub)))
    o.append('<g class="legend" font-family="%s" font-size="11" fill="%s">' % (f, st["ink"]))
    for t, k in sorted(body["shares"].items(), key=lambda t: (-t[1], t[0])):
        o.append('<rect x="%.1f" y="%.1f" width="16" height="11" fill="%s" stroke="%s" stroke-width="0.6"/><text x="%.1f" y="%.1f">%s, %d%%</text>'
                 % (lx, y - 9, st["bg"] if t == "off the map" else colour(t), st["grid"], lx + 23, y, t, round(100 * k)))
        y += 18
    y += 12
    for i, s in enumerate(body["sites"][:24]):
        o.append('<text x="%.1f" y="%.1f">%d  %s  %s</text>' % (lx, y, i + 1, s["hex"], escape(s["title"])))
        y += 16
    o.append('<text x="%.1f" y="%.1f" fill="%s">Pale hexes belong to the</text><text x="%.1f" y="%.1f" fill="%s">neighbour they lie on.</text></g>'
             % (lx, y + 12, st["grid"], lx, y + 26, st["grid"]))
    o.append("</svg>")
    return "\n".join(x for x in o if x) + "\n"


# ------------------------------------------------------------------ bars
def bars(d):
    body, data = P.load(d, "subhex.json"), P.load(d, "parent.json")
    n, num = body["ratio"], body["parent"]["hex"]
    lat = Lattice(data["hexes"], n, data["point"])
    own = [x for x in body["hexes"] if x["of"] == num]
    whole = all(o for o, _ in lat.near(num))
    out = [("subhex: a large hex owns ratio squared small ones", len(own) == n * n if whole else len(own) >= 1,
            "%d for ratio %d%s" % (len(own), n, "" if whole else " (at the edge of the map)"))]
    ids = [x["hex"] for x in body["hexes"]]
    out.append(("subhex: every small hex has its own number", len(set(ids)) == len(ids), "%d numbers" % len(ids)))
    if data["kind"] == "hexcrawl":
        got = body["shares"].get(data["hexes"][num], 0.0)
        out.append(("subhex: the parent's terrain keeps its share", abs(got - KEEP) <= 0.5 / len(own) + 1e-3,
                    "%s %.3f, wanted %.2f" % (data["hexes"][num], got, KEEP)))
    else:
        cells = data["cells"]
        # both counts sample the same land, so the gap shrinks with the root of the smaller count (measured: TESTS.md)
        tol = 0.9 / math.sqrt(max(1, min(cells, len(own)))) + 0.04
        off = max([abs(body["shares"].get(t, 0.0) - data["shares"].get(t, 0.0)) for t in set(body["shares"]) | set(data["shares"])])
        out.append(("subhex: land shares match the parent's", off <= tol, "largest difference %.3f, allowed %.3f; %d world cells"
                    % (off, tol, cells)))
    seen, bad, common = {}, 0, 0
    mine = {tuple(x["at"]): x for x in body["hexes"]}
    for o, _ in lat.near(num):                      # the neighbour's own child map, made here from the parent's data
        if o:
            for s in lat.touching(o):
                if s in mine:
                    common += 1
                    bad += mine[s]["terrain"] != land_of(lat, data, s, seen) or mine[s]["hex"] != lat.name(s, lat.owner(s))
    out.append(("subhex: shared sides match the neighbours' maps", bad == 0, "%d hexes on shared sides, %d differ" % (common, bad)))
    if data.get("key"):
        out.append(("subhex: the parent's keyed site is on the map", any(s.get("parent") for s in body["sites"]), data["key"]["title"]))
    return out
