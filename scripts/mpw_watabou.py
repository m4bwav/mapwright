"""Read the JSON exports of three free Watabou generators: One Page Dungeon, Medieval Fantasy City Generator and
Village Generator.

A dungeon becomes an ordinary dungeon recipe folder, a city or a village an ordinary city recipe folder. import.json
keeps the parts of the export that were used, and `check` rebuilds the folder from it. Layouts confirmed on real
exports: dungeons 1.1.1 and 1.2.4b, cities 0.9.2 and 0.12.3, villages 1.6.10. Standard library only.
"""
import hashlib
import json
import math
import os
import re
import time

import mpw_names
import mpw_places as P

VERSION = "watabou-2"        # 2 adds the palisade, the bridges and the frame of a village
OPD_KEYS = ("title", "story", "rects", "doors", "notes", "columns", "water")
# what each door number means; the two kinds of stairs and the ways out are open squares, not doors
DOOR_KINDS = {0: "open", 1: "door", 2: "archway", 3: "way out", 4: "portcullis", 5: "double door", 6: "secret door",
              7: "barred door", 8: "stairs down", 9: "stairs"}
SHUT = (1, 4, 5, 6, 7)
CITY_AREAS = {"buildings": "building", "prisms": "landmark", "squares": "plaza", "greens": "green", "fields": "field",
              "water": "water"}
# read, or known and of no use here: "extendable" says where the generator may carry a road or a river on
CITY_IDS = set(CITY_AREAS) | {"values", "earth", "roads", "rivers", "planks", "walls", "districts", "trees", "palisade",
                              "extendable"}


def sniff(d):
    """dungeon, city or None for a parsed JSON document."""
    if not isinstance(d, dict):
        return None
    if isinstance(d.get("rects"), list) and isinstance(d.get("doors"), list):
        return "dungeon"
    if d.get("type") == "FeatureCollection" and isinstance(d.get("features"), list):
        ids = {f.get("id") for f in d["features"] if isinstance(f, dict) and isinstance(f.get("id"), str)}
        if {"values", "buildings"} <= ids:
            return "city"
    return None


def read(path):
    """(kind, document) of a file, or (None, None) when it is not one of the two exports."""
    if os.path.splitext(path)[1].lower() not in (".json", ".geojson"):
        return None, None
    try:
        with open(path, encoding="utf-8-sig") as f:
            d = json.load(f)
    except (ValueError, OSError):
        return None, None
    return sniff(d), d


# ------------------------------------------------------------------ dungeon
def _dungeon_doc(d):
    out = {k: d.get(k) or ([] if k not in ("title", "story") else "") for k in OPD_KEYS}
    if not out["rects"]:
        raise ValueError("the dungeon export holds no rooms")
    for r in out["rects"]:
        if any(not isinstance(r.get(k), int) for k in "xywh") or r["w"] < 1 or r["h"] < 1:
            raise ValueError("a room in the dungeon export has no whole-number box: %r" % (r,))
    return out


def dungeon_grid(d):
    """The squares and lists of grid.json from an export."""
    R = d["rects"]
    x0, y0 = min(r["x"] for r in R) - 2, min(r["y"] for r in R) - 2
    w = max(12, max(r["x"] + r["w"] for r in R) + 2 - x0)
    h = max(10, max(r["y"] + r["h"] for r in R) + 2 - y0)
    if w * h > 250000:
        raise ValueError("the dungeon is %d x %d squares, too large" % (w, h))
    g = [[P.WALLC] * w for _ in range(h)]
    for r in R:
        cx, cy, rad = r["x"] + r["w"] / 2.0, r["y"] + r["h"] / 2.0, min(r["w"], r["h"]) / 2.0
        for y in range(r["y"], r["y"] + r["h"]):
            for x in range(r["x"], r["x"] + r["w"]):
                if not r.get("rotunda") or math.hypot(x + 0.5 - cx, y + 0.5 - cy) <= rad + 1e-9:
                    g[y - y0][x - x0] = P.FLOOR
    doors, at = [], set()
    for a in d["doors"]:
        x, y, t = a["x"] - x0, a["y"] - y0, a.get("type", 1)
        if not (0 <= x < w and 0 <= y < h):
            continue
        at.add((x, y))
        way = a.get("dir") or {}
        joins = [(x + s * way.get("x", 0), y + s * way.get("y", 0)) for s in (1, -1)]
        shut = t not in DOOR_KINDS or t in SHUT
        inside = all(0 <= p < w and 0 <= q < h and g[q][p] != P.WALLC for p, q in joins)
        g[y][x] = P.DOOR if shut and inside else P.FLOOR
        doors.append(dict(x=x, y=y, type=DOOR_KINDS.get(t, "type %s" % t), dir=[way.get("x", 0), way.get("y", 0)]))
    # two passages can lie side by side with only a wall line between their squares: a door square opens along its
    # own direction, never sideways
    thin = set()
    for a in doors:
        dx, dy = a["dir"]
        for sx, sy in ((dy, dx), (-dy, -dx)):
            x, y = a["x"] + sx, a["y"] + sy
            if (sx or sy) and 0 <= x < w and 0 <= y < h and g[y][x] != P.WALLC:
                if sx:
                    e = max(a["x"], x)
                    thin.add(((e, y), (e, y + 1)))
                else:
                    e = max(a["y"], y)
                    thin.add(((x, e), (x + 1, e)))
    rooms = []
    for r in R:
        x, y = r["x"] - x0, r["y"] - y0
        if (x, y) in at and r["w"] * r["h"] == 1:
            continue
        q = dict(id=len(rooms), x=x, y=y, w=r["w"], h=r["h"])
        for k in ("rotunda", "ending"):
            if r.get(k):
                q[k] = True
        rooms.append(q)
    outs = [a for a in doors if a["type"] == "way out"]
    ent = outs[0] if outs else rooms[0]
    # squares cut off from the entrance would make a map nobody can walk; report them instead of hiding them
    notes = [dict(ref=str(n.get("ref", "")), x=round(n["pos"]["x"] - x0, 3), y=round(n["pos"]["y"] - y0, 3),
                  text=n.get("text", "")) for n in d["notes"] if n.get("pos")]
    floor = lambda q: 0 <= q[0] < w and 0 <= q[1] < h and g[q[1]][q[0]] != P.WALLC  # noqa: E731
    wet = sorted({(p["x"] - x0, p["y"] - y0) for p in d["water"]})
    return dict(w=w, h=h, g=g, thin=sorted(thin), rooms=rooms, doors=doors, entrance=[ent["x"], ent["y"]], notes=notes,
                water=[list(p) for p in wet if floor(p)], water_off=sum(not floor(p) for p in wet),
                columns=[[c["x"] - x0, c["y"] - y0] for c in d["columns"]])


def _portal(x, y, way):
    """A door line across the passage it stands in."""
    if way[1]:
        return dict(x=x, y=y, bounds=[[x, y + 0.5], [x + 1, y + 0.5]], rotation=0.0)
    return dict(x=x, y=y, bounds=[[x + 0.5, y], [x + 0.5, y + 1]], rotation=round(math.pi / 2, 6))


def build_dungeon(data, out, version):
    d, seed = data["source"], data["seed"]
    D = dungeon_grid(d)
    g, w, h = D["g"], D["w"], D["h"]
    lang = mpw_names.make_language(seed, None)
    name = data["title"]
    walls = P.wall_segments(g, w, h, border_walls=True) + D["thin"]
    way = {(a["x"], a["y"]): a["dir"] for a in D["doors"]}
    portals = [_portal(p["x"], p["y"], way[p["x"], p["y"]]) for p in P.door_portals(g, w, h)]
    secrets = [[a["x"], a["y"]] for a in D["doors"] if a["type"] == "secret door" and g[a["y"]][a["x"]] == P.DOOR]
    gj = dict(w=w, h=h, grid="square", cells=["".join(r) for r in g], rooms=D["rooms"], entrance=D["entrance"],
              walls=[[list(a), list(b)] for a, b in walls], portals=portals, lights=[], trees=[], doors=D["doors"],
              secrets=secrets, thin_walls=[[list(a), list(b)] for a, b in D["thin"]], columns=D["columns"], water=D["water"],
              notes=[dict(ref=n["ref"], x=n["x"], y=n["y"]) for n in D["notes"]])
    F = []

    def add(kind, typ, co, **pr):
        F.append({"type": "Feature", "properties": dict(kind=kind, **pr), "geometry": {"type": typ, "coordinates": co}})
    for r in D["rooms"]:
        x, y, rw, rh = r["x"], r["y"], r["w"], r["h"]
        add("room", "Polygon", [[[x, y], [x + rw, y], [x + rw, y + rh], [x, y + rh], [x, y]]], id=r["id"],
            number=r["id"] + 1, **{k: True for k in ("rotunda", "ending") if r.get(k)})
    for p in portals:
        add("door", "LineString", p["bounds"])
    for a, b in walls:
        add("wall", "LineString", [list(a), list(b)])
    ex, ey = D["entrance"]
    add("entrance", "Point", [ex + 0.5, ey + 0.5])
    for a in D["doors"]:
        if [a["x"], a["y"]] == D["entrance"]:
            continue
        if a["type"] != "open":
            add("secret door" if a["type"] == "secret door" else "doorway", "Point", [a["x"] + 0.5, a["y"] + 0.5],
                type=a["type"], dir=a["dir"])
    for n in D["notes"]:
        add("note", "Point", [n["x"], n["y"]], ref=n["ref"], text=n["text"])
    for c in D["columns"]:
        add("column", "Point", c)
    for x, y in D["water"]:
        add("water", "Point", [x + 0.5, y + 0.5])
    recipe = dict(kind="dungeon", seed=seed, generator=data["version"], tool="mapwright", tool_version=version, name=name,
                  params=dict(w=w, h=h, method=None, grid="square", pps=data["pps"], style=None, name_style=None,
                              goal=None),
                  projection=dict(kind="grid", units="square", axes="x east, y south, origin top-left"),
                  extent=[0, 0, w, h], parent=None, language=lang, story=d["story"],
                  **{"import": dict(file="import.json", kind="one page dungeon")})
    _write(data, out, recipe, F, [dict(kind="dungeon", id=0, name=name)], gj)
    return dict(out=out, kind="dungeon", name=name, w=w, h=h, rooms=len(D["rooms"]), doors=len(portals),
                secret_doors=len(secrets), notes=len(D["notes"]), columns=len(D["columns"]), water=len(D["water"]),
                thin_walls=len(D["thin"]),
                water_off=D["water_off"])


# ------------------------------------------------------------------ city
def _ring(r):
    """A closed ring without repeated corners, or None when it holds no area."""
    q = []
    for c in r:
        c = [float(c[0]), float(c[1])]
        if not q or q[-1] != c:
            q.append(c)
    while len(q) > 1 and q[0] == q[-1]:
        q.pop()
    if len(q) < 3 or abs(P.area([tuple(c) for c in q])) < 1e-6:
        return None
    return q + [q[0]]


def _city_doc(d):
    """The layers of a city export in one plain shape: {id: [[rings] ...]} for areas, lines with a width."""
    doc = dict(values={}, areas={}, roads=[], rivers=[], planks=[], walls=[], districts=[], trees=[], palisade=[],
               earth=None, unknown=[], dropped=0)
    for f in d["features"]:
        i, t = f.get("id"), f.get("type")
        if i == "values":
            doc["values"] = {k: v for k, v in f.items() if isinstance(v, (int, float, str)) and k not in ("id", "type")}
        elif i in CITY_AREAS:
            polys = f.get("coordinates") or []
            polys = [polys] if t == "Polygon" else polys
            got = []
            for p in polys:
                rs = [q for q in (_ring(r) for r in p) if q]
                if rs:
                    got.append(rs)
                else:
                    doc["dropped"] += 1
            doc["areas"][i] = got
        elif i in ("roads", "rivers", "planks"):
            for q in f.get("geometries") or []:
                if q.get("type") == "LineString" and len(q["coordinates"]) > 1:
                    doc[i].append(dict(width=q.get("width"), line=q["coordinates"]))
        elif i in ("walls", "districts"):
            for q in f.get("geometries") or []:
                r = _ring(q["coordinates"][0]) if q.get("type") == "Polygon" and q.get("coordinates") else None
                if r:
                    doc[i].append(dict(width=q.get("width"), name=q.get("name"), ring=r))
        elif i == "trees":
            doc["trees"] = f.get("coordinates") or []
        elif i == "palisade":
            lines = f.get("coordinates") or []
            doc["palisade"] = [q for q in ([lines] if t == "LineString" else lines) if len(q) > 1]
        elif i == "earth":
            r = _ring((f.get("coordinates") or [[]])[0]) if t == "Polygon" else None
            doc["earth"] = r and [min(c[0] for c in r), min(c[1] for c in r), max(c[0] for c in r), max(c[1] for c in r)]
        elif i not in CITY_IDS:
            doc["unknown"].append(str(i))
    if not doc["areas"].get("buildings"):
        raise ValueError("the city export holds no buildings")
    return doc


def _near_water(c, water, tol):
    for rs in water:
        r = rs[0]
        if P._inside(c, r[:-1]) or any(P.seg_dist(c[0], c[1], *a, *b) <= tol for a, b in zip(r, r[1:])):
            return True
    return False


def open_wall(ring, water, tol):
    """A wall ring as lines: the export closes the ring along the shore, where no wall stands."""
    n = len(ring) - 1
    keep = []
    for a, b in zip(ring, ring[1:]):
        mid = [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2]
        keep.append(not all(_near_water(c, water, tol) for c in (a, mid, b)))
    if all(keep):
        return [ring]
    out = []
    for s in range(n):
        if keep[s] and not keep[s - 1]:
            line, i = [ring[s]], s
            while keep[i % n] and i < s + n:
                line.append(ring[(i + 1) % n])
                i += 1
            out.append(line)
    return out


def _gates(roads, walls):
    """Where a road meets a wall line."""
    out = []
    for r in roads:
        for a, b in zip(r["line"], r["line"][1:]):
            for w in walls:
                for c, d in zip(w, w[1:]):
                    p = None
                    for q in (a, b):
                        if P.seg_dist(q[0], q[1], *c, *d) <= 1e-6:
                            p = q
                    if p is None and P.seg_cross(a, b, c, d):
                        den = (b[0] - a[0]) * (d[1] - c[1]) - (b[1] - a[1]) * (d[0] - c[0])
                        t = ((c[0] - a[0]) * (d[1] - c[1]) - (c[1] - a[1]) * (d[0] - c[0])) / den
                        p = [a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1])]
                    if p and all(math.dist(p, q) > 1e-6 for q in out):
                        out.append([p[0], p[1]])
    return out


def _wet(p, polys):
    """Is a point in one of the water areas (and not on an island in it)?"""
    return any(P._inside(p, rs[0][:-1]) and not any(P._inside(p, h[:-1]) for h in rs[1:]) for rs in polys)


def _over_water(line, polys):
    """The stretches of a line over the water areas, each from bank to bank; one that ends in the water is no crossing."""
    pts = []                                  # the corners of the line and its crossings with a bank, in order
    for a, b in zip(line, line[1:]):
        hits = [P._seg_hit(a, b, c, d) for rs in polys for r in rs for c, d in zip(r, r[1:])]
        pts += [(a, False)] + [(list(h[0]), True) for h in sorted((h for h in hits if h), key=lambda h: math.dist(a, h[0]))]
    pts.append((line[-1], False))
    out, run = [], None
    for (a, bank), (b, _) in zip(pts, pts[1:]):
        if math.dist(a, b) < 1e-9:
            continue
        if _wet([(a[0] + b[0]) / 2, (a[1] + b[1]) / 2], polys):
            if run is None:
                run = [a] if bank else []     # [] marks a stretch that began in the water
            if run:
                run.append(b)
        else:
            if run:
                out.append(run)
            run = None
    return out


def _bridges(roads, rivers, water, val):
    """[(line, width)]: where a road crosses a river line or a water area, a little longer than the water is wide."""
    out = []
    for r in roads:
        wide = max(3.0, 1.5 * (r["width"] or val.get("roadWidth") or 8))
        for run in _over_water(r["line"], water):
            a, b, c, d = run[0], run[1], run[-2], run[-1]
            la, lb = math.dist(a, b), math.dist(c, d)
            run = [[a[0] + (a[0] - b[0]) / la, a[1] + (a[1] - b[1]) / la]] + run[1:-1] \
                + [[d[0] + (d[0] - c[0]) / lb, d[1] + (d[1] - c[1]) / lb]]
            out.append(([[round(v, 3) for v in q] for q in run], wide))
        for v in rivers:
            w = v["width"] or val.get("riverWidth") or 20
            seen = []
            for a, b in zip(r["line"], r["line"][1:]):
                for c, d in zip(v["line"], v["line"][1:]):
                    hit = P._seg_hit(a, b, c, d)
                    if not hit or any(math.dist(hit[0], q) < w for q in seen):
                        continue
                    p, (dx, dy) = hit
                    seen.append(p)
                    n = math.hypot(dx, dy)
                    slant = abs(dx * (d[1] - c[1]) - dy * (d[0] - c[0])) / n / math.dist(c, d)
                    half = w / 2 / max(0.5, slant) + 1
                    e = [dx / n * half, dy / n * half]
                    out.append(([[round(p[0] - e[0], 3), round(p[1] - e[1], 3)],
                                 [round(p[0] + e[0], 3), round(p[1] + e[1], 3)]], wide))
    return out


def is_village(val):
    return val.get("generator") == "vg"


def _label_point(ring):
    """A point inside the ring, near its middle."""
    q = [tuple(c) for c in ring[:-1]]
    c = P.centroid(q)
    if P._inside(c, q):
        return [round(c[0], 2), round(c[1], 2)]
    # widest stretch of the level line through the middle
    xs = sorted(a[0] + (c[1] - a[1]) * (b[0] - a[0]) / (b[1] - a[1]) for a, b in zip(ring, ring[1:])
                if (a[1] > c[1]) != (b[1] > c[1]))
    s = max(zip(xs[::2], xs[1::2]), key=lambda p: p[1] - p[0]) if len(xs) > 1 else (q[0][0], q[0][0])
    return [round((s[0] + s[1]) / 2, 2), round(c[1], 2)]


def build_city(data, out, version):
    d, seed = data["source"], data["seed"]
    F = []

    def add(kind, typ, co, **pr):
        F.append({"type": "Feature", "properties": dict(kind=kind, **pr), "geometry": {"type": typ, "coordinates": co}})
    val, A = d["values"], d["areas"]
    water = A.get("water", [])
    thick = val.get("wallThickness") or 6.0
    walls = sorted(d["walls"], key=lambda w: -abs(P.area([tuple(c) for c in w["ring"][:-1]])))
    lines = [(i, ln) for i, w in enumerate(walls) for ln in open_wall(w["ring"], water, thick)]
    since2 = data["version"] != "watabou-1"
    village, fence = since2 and is_village(val), d["palisade"] if since2 else []
    gates = _gates(d["roads"], [ln for _, ln in lines] + fence)
    for i, r in enumerate(d["roads"]):
        add("street", "LineString", r["line"], id=i, rank="main", width_m=r["width"] or val.get("roadWidth") or 8)
    for i, r in enumerate(d["rivers"]):
        add("river", "LineString", r["line"], id=i, width_m=r["width"] or val.get("riverWidth") or 20)
    for src, kind in CITY_AREAS.items():
        for i, rs in enumerate(A.get(src, [])):
            add(kind, "Polygon", rs, id=i,
                **(dict(name="Square" if village else "Market") if kind == "plaza" and i == 0 else {}))
    for i, r in enumerate(d["planks"]):
        a, b = r["line"][0], r["line"][-1]
        over = any(P.seg_cross(a, b, p, q) for v in d["rivers"] for p, q in zip(v["line"], v["line"][1:]))
        add("bridge" if over else "pier", "LineString", r["line"], id=i, width_m=r["width"] or 4.8)
    if since2:
        for i, (ln, wd) in enumerate(_bridges(d["roads"], d["rivers"], water, val)):
            add("bridge", "LineString", ln, id=len(d["planks"]) + i, width_m=wd, computed=True)
    for i, ln in lines:
        add("wall", "LineString", ln, ring=i, part="town" if i == 0 else "castle", width_m=thick)
    for ln in fence:
        add("wall", "LineString", ln, ring=len(walls), part="palisade", width_m=thick)
    houses = [rs[0][:-1] for rs in A.get("buildings", [])] if fence else []
    for i, c in enumerate(gates):             # a palisade gate is a house over the road; "house" says it is there
        add("gate", "Point", c, id=i, **(dict(house=True) if any(P._inside(c, h) for h in houses) else {}))
    for c in d["trees"]:
        add("tree", "Point", c)
    names = [dict(kind="city", id=0, name=data["title"])]
    town = [tuple(c) for c in walls[0]["ring"][:-1]] if walls else None
    for i, w in enumerate(d["districts"]):
        nm, c = w["name"] or "District %d" % (i + 1), _label_point(w["ring"])
        add("ward", "Polygon", [w["ring"]], id=i, name=nm)
        add("district", "Point", c, id=i, name=nm, inside=not town or bool(P._inside(c, town)))
        names.append(dict(kind="district", id=i, name=nm))
    # the frame holds the town and its named districts; farms, roads and sea run on past it
    pts = [c for w in walls + d["districts"] for c in w["ring"]]
    pts = pts or [c for k in ("buildings", "squares") for rs in A.get(k, []) for c in rs[0]]
    xs, ys = sorted(c[0] for c in pts), sorted(c[1] for c in pts)
    pad = 0.08 * max(xs[-1] - xs[0], ys[-1] - ys[0])
    ext = [round(v, 1) for v in (xs[0] - pad, ys[0] - pad, xs[-1] + pad, ys[-1] + pad)]
    if village and d["earth"]:                # the fields and the woods are half of a village: show all its ground
        ext = d["earth"]
    recipe = dict(kind="city", seed=seed, generator=data["version"], tool="mapwright", tool_version=version, name=data["title"],
                  params=dict(style=None, name_style=None),
                  projection=dict(kind="local", units="m", axes="x east, y north, origin as in the export"),
                  extent=ext, parent=None, language=mpw_names.make_language(seed, None),
                  **{"import": dict(file="import.json", kind="fantasy village" if village else "fantasy city",
                                    generator=val.get("generator"),
                                    generator_version=val.get("version"))})
    _write(data, out, recipe, F, names, None)
    n = {}
    for f in F:
        n[f["properties"]["kind"]] = n.get(f["properties"]["kind"], 0) + 1
    return dict(out=out, kind="city", what="village" if village else "city", name=data["title"], counts=n,
                computed=dict(gate=len(gates), bridge=sum(bool(f["properties"].get("computed")) for f in F)),
                dropped=d["dropped"], unknown=d.get("unknown", []))


def city_bars(d):
    """Bars for an imported city. What the source drew is reported, not judged."""
    fc = P.load(d, "features.geojson")["features"]
    src = P.load(d, "import.json")["source"]
    by = {}
    for f in fc:
        by.setdefault(f["properties"]["kind"], []).append(f)
    want = {CITY_AREAS[k]: len(v) for k, v in src["areas"].items()}
    want.update(street=len(src["roads"]), river=len(src["rivers"]), ward=len(src["districts"]), tree=len(src["trees"]))
    since2 = P.load(d, "import.json")["version"] != "watabou-1"
    if since2:
        want["palisade"] = len(src["palisade"])
        by["palisade"] = [f for f in by.get("wall", []) if f["properties"]["part"] == "palisade"]
    off = ["%s %d of %d" % (k, len(by.get(k, [])), n) for k, n in sorted(want.items()) if len(by.get(k, [])) != n]
    bars = [("city import: every shape of the export is in the folder", not off,
             ", ".join(off) or "%d shapes" % sum(want.values()))]
    bad = 0
    for k in set(CITY_AREAS.values()) | {"ward"}:
        for f in by.get(k, []):
            for r in f["geometry"]["coordinates"]:
                bad += len(r) < 4 or r[0] != r[-1] or P.area([tuple(c) for c in r[:-1]]) == 0
    bars.append(("city import: every outline is closed and holds area", bad == 0, "%d bad" % bad))
    segs = [(a, b) for f in by.get("wall", []) for a, b in zip(f["geometry"]["coordinates"],
                                                               f["geometry"]["coordinates"][1:])]
    gates = [f["geometry"]["coordinates"] for f in by.get("gate", [])]
    if segs:
        loose = sum(not any(P.seg_dist(g[0], g[1], *a, *b) <= 1e-6 for a, b in segs) for g in gates)
        cut = 0
        for f in by.get("street", []):
            c = f["geometry"]["coordinates"]
            for a, b in zip(c, c[1:]):
                hit = [1 for p, q in segs if P.seg_cross(a, b, p, q)]
                cut += bool(hit) and not any(P.seg_dist(g[0], g[1], *a, *b) <= 1e-6 for g in gates)
        bars.append(("city import: gates on the wall, roads cross it only at gates", loose == 0 and cut == 0,
                     "%d gates, %d off the wall, %d roads through the wall" % (len(gates), loose, cut)))
    if since2 and by.get("street") and (by.get("water") or by.get("river")):
        bars.append(_dry_bar(by))
    key = lambda c: (round(c[0], 2), round(c[1], 2))  # noqa: E731
    seen = {key(c) for f in by.get("plaza", []) for c in f["geometry"]["coordinates"][0]}
    roads = [{key(c) for c in f["geometry"]["coordinates"]} for f in by.get("street", [])]
    left, n = roads, len(roads)
    while True:
        got = [r for r in left if r & seen]
        if not got:
            break
        left = [r for r in left if not r & seen]
        for r in got:
            seen |= r
    if by.get("plaza"):
        bars.append(("city import: roads joined to the market (reported, not failed)", True, "%d of %d" % (n - len(left), n)))
    return bars


def _dry_bar(by):
    """Every road over water stands on a bridge: the roads are walked in steps of half a metre."""
    polys = [f["geometry"]["coordinates"] for f in by.get("water", [])]
    decks = [(a, b) for f in by.get("bridge", []) + by.get("pier", [])
             for a, b in zip(f["geometry"]["coordinates"], f["geometry"]["coordinates"][1:])]
    ends = wet = over = 0
    hits = []
    for f in by.get("street", []):
        c = f["geometry"]["coordinates"]
        row = []
        for a, b in zip(c, c[1:]):
            n = max(1, int(math.dist(a, b) / 0.5))
            for i in range(n):
                p = [a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n]
                row.append((p, _wet(p, polys)))
            for v in by.get("river", []):
                q = v["geometry"]["coordinates"]
                for s, t in zip(q, q[1:]):
                    m = P._seg_hit(a, b, s, t)
                    if m and all(math.dist(m[0], h) > 1 for h in hits):       # road and river often share a corner
                        hits.append(m[0])
                        over += 1
                        wet += not any(P.seg_dist(*m[0], *x, *y) <= v["properties"]["width_m"] for x, y in decks)
        dry = [i for i, (_, w) in enumerate(row) if not w]
        for i, (p, w) in enumerate(row):
            if not w:
                continue
            if not dry or not dry[0] < i < dry[-1]:
                ends += 1                      # the road runs out into the water: a ford, a landing or the frame
                continue
            over += 1
            wet += not any(P.seg_dist(p[0], p[1], *x, *y) <= 0.6 for x, y in decks)
    return ("city import: roads cross the water on bridges", wet == 0,
            "%d places on roads over water, %d without a bridge%s"
            % (over, wet, ", %d where a road ends in the water" % ends if ends else ""))


# ------------------------------------------------------------------ folder
def _write(data, out, recipe, F, names, gj):
    P.write_place(out, recipe, F, names, gj, None)
    P.dump(os.path.join(out, "sources.json"), {"files": data["files"], "note": "imported; the export's own terms apply"})
    P.dump(os.path.join(out, "import.json"), data)


def build(data, out, version):
    return (build_dungeon if data["kind"] == "dungeon" else build_city)(data, out, version)


def rebuild(d, tmp):
    return build(P.load(d, "import.json"), tmp, P.load(d, "recipe.json")["tool_version"])


def name_of(path):
    """A name from the file name: the generators write "hervey_s_crossing.json" for "Hervey's Crossing"."""
    s = os.path.splitext(os.path.basename(path))[0]
    s = re.sub(r"(?<=[A-Za-z])_s(?=_|$)", "'s", s).replace("_", " ").title()
    return s.replace("'S", "'s")


def run(path, kind, doc, out, seed=1, title=None, pps=None, version="0"):
    t0 = time.perf_counter()
    pps = 70 if pps is None else pps
    if pps < 8:
        raise ValueError("--pps must be at least 8")
    with open(path, "rb") as f:
        sha = hashlib.sha256(f.read()).hexdigest()
    try:
        src = _dungeon_doc(doc) if kind == "dungeon" else _city_doc(doc)
        name = title or (src.get("title") if kind == "dungeon" else None) or name_of(path)
        data = dict(version=VERSION, kind=kind, seed=seed, title=name, pps=pps, source=src,
                    files=[dict(file=os.path.basename(path), kind="watabou " + kind, sha256=sha)])
        r = build(data, out, version)
    except (KeyError, TypeError, IndexError, AttributeError) as e:
        raise ValueError("%s looks like a Watabou %s export but a part of it is not as expected: %r"
                         % (os.path.basename(path), kind, e))
    r["seconds"] = round(time.perf_counter() - t0, 2)
    return r
