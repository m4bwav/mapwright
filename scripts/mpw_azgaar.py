"""What the packed cells of an Azgaar map say: rivers, borders and biomes, and its full JSON export.

The generator keeps two sets of cells. The grid covers the map evenly. The packed cells are the grid without the deep sea and
with extra points along the coast; rivers, states and biomes are stored by packed cell. A .map save does not hold where the
packed cells lie, so they are worked out again from the grid by the same rule (src/model/graph/pack-generator.ts, MIT; read
2026-12-22). A JSON export of all data holds them.
"""
import json
import math
import os

import mpw_gen as G
import mpw_import as I

SEA = 20
BIOME = {"hot desert": "subtropical desert", "grassland": "temperate grassland", "temperate deciduous forest": "temperate seasonal forest",
         "taiga": "boreal forest", "glacier": "ice"}        # the others have the same name here; a wetland has no counterpart


def neighbours(i, pts, near):
    """The points among `near` whose Voronoi cells touch that of point i, in order around it."""
    x, y = pts[i]
    big = 1e9
    poly = [(-big, -big, None), (big, -big, None), (big, big, None), (-big, big, None)]     # a corner, and the point its next side faces
    for j in sorted(near, key=lambda j: ((pts[j][0] - x) ** 2 + (pts[j][1] - y) ** 2, j)):
        a, b = pts[j][0] - x, pts[j][1] - y
        c = (a * a + b * b) / 2.0
        d = [a * p[0] + b * p[1] - c for p in poly]
        if max(d) <= 0 or not c:
            continue
        out = []
        for k, p in enumerate(poly):
            q, u, v = poly[(k + 1) % len(poly)], d[k], d[(k + 1) % len(poly)]
            if u <= 0:
                out.append(p)
            if (u <= 0) != (v <= 0):
                t = u / (u - v)
                out.append((p[0] + t * (q[0] - p[0]), p[1] + t * (q[1] - p[1]), j if u <= 0 else p[2]))
        poly = out
    return [p[2] for p in poly]


def packed(grid, h, t, f):
    """Places of the packed cells of a save: [(x, y, grid cell)]. The number of cells comes out right; along the coast a few
    of the extra points of one grid cell can change places."""
    n, sp = len(grid["points"]), float(grid["spacing"])
    pts = [(float(p[0]), float(p[1])) for p in grid["points"] + (grid.get("boundary") or [])]
    kind = {q["i"]: q.get("type") for q in grid.get("features") or [] if isinstance(q, dict)}
    mid = [(min(p[k] for p in pts) + max(p[k] for p in pts)) / 2 for k in (0, 1)]
    box = {}
    for j, p in enumerate(pts):
        box.setdefault((int(p[0] // sp), int(p[1] // sp)), []).append(j)
    out = []
    for i in range(n):
        if h[i] < SEA and t[i] not in (-1, -2) or t[i] == -2 and (i % 4 == 0 or kind.get(f[i]) == "lake"):
            continue
        x, y = pts[i]
        out.append((x, y, i))
        if t[i] not in (1, -1):
            continue
        a, b = int(x // sp), int(y // sp)
        nb = neighbours(i, pts, [j for q in range(b - 3, b + 4) for p in range(a - 3, a + 4) for j in box.get((p, q), ()) if j != i])
        if any(j is None or j >= n for j in nb):        # beside the edge of the map
            continue
        far = [math.hypot(pts[j][0] - mid[0], pts[j][1] - mid[1]) for j in nb]
        first = far.index(min(far))                     # its triangles are numbered from the middle of the map outwards
        for e in nb[first:] + nb[:first]:
            if e > i and t[e] == t[i] and (x - pts[e][0]) ** 2 + (y - pts[e][1]) ** 2 >= sp * sp:
                out.append((round((x + pts[e][0]) / 2, 1), round((y + pts[e][1]) / 2, 1), i))
    return out


def add(L, k, pts, land, rivers=(), state=None, biome=None, biome_names=()):
    """Fill the rivers, realms and biomes L lacks from packed cells. pts: places in the units of the source, k: frame units
    in one of them, land: is a cell land, rivers: lists of cells, state and biome: a number for each cell."""
    if not L.rivers:
        lines = []
        for r in rivers:
            ids = [c for c in r.get("cells") or () if isinstance(c, int) and 0 <= c < len(pts)]
            line = [(pts[c][0] * k, pts[c][1] * k) for j, c in enumerate(ids) if not j or c != ids[j - 1]]
            if len(line) > 1:
                lines.append(line)
                if r.get("name"):
                    L.names += [("river", x, y, r["name"]) for x, y in line]
        if lines:
            L.rivers = lines
            L.rough.add("rivers")
    dry = [c for c, v in enumerate(land) if v]
    if not dry:
        return
    size = math.sqrt(L.w * L.h / float(len(pts))) * 1.5
    shore = I.chamfer([bytearray(1 - v for v in r) for r in L.water], L.pw, L.ph)      # nobody asks for a realm out at sea

    def nearest(cells, value):
        grid = G.Grid([pts[c][0] * k for c in cells], [pts[c][1] * k for c in cells], size)
        rows = []
        for y in range(L.ph):
            row = []
            for x in range(L.pw):
                hit = shore[y][x] < 2.5 and grid.near((x + 0.5) * L.w / L.pw, (y + 0.5) * L.h / L.ph, 1)
                row.append(value[cells[hit[0][1]]] if hit else 0)
            rows.append(row)
        return rows
    if L.realm is None and state and any(state):
        L.realm = nearest(dry, state)
        L.rough.add("realm")
    if L.biome is None and biome:
        ids = []
        for name in biome_names:
            name = str(name).strip().lower()
            ids.append(G.BIOME_ID.get(BIOME.get(name, name), 0))
        known = [ids[v] if 0 <= v < len(ids) else 0 for v in biome]
        good = [c for c in dry if known[c] and known[c] not in (G.BIOME_ID["ocean"], G.BIOME_ID["lake"])]
        if len(good) > 0.5 * len(dry):
            L.biome = nearest(good, known)
            L.biome = [[v or known[good[0]] for v in r] for r in L.biome]       # out at sea any will do
            other = sorted({str(biome_names[biome[c]]) for c in dry if not known[c] and 0 <= biome[c] < len(biome_names)})
            if other:
                L.notes.append("no such biome here, so the ground beside it goes on: %s" % ", ".join(other))


def is_export(path):
    """Does this .json look like the generator's own export?"""
    with open(path, encoding="utf-8-sig", errors="replace") as f:
        head = f.read(2000)
    return '"info"' in head and ("Azgaar" in head or '"mapName"' in head)


def read_json(path, opts):
    """The generator's JSON export with all data ("Full"), or with its packed cells only."""
    name = os.path.basename(path)
    with open(path, encoding="utf-8-sig") as f:
        d = json.load(f)
    pack = d.get("pack") or d.get("cells")
    cells = pack.get("cells") if isinstance(pack, dict) else None
    if not cells or "p" not in cells[0]:
        raise ValueError("%s: this export has no cells; choose the JSON export with all data (Full), or give the .map save" % name)
    info, st = d.get("info") or {}, d.get("settings") or {}
    w, h = float(info["width"]), float(info["height"])
    fw, fh = I.frame_size(w, h)
    k = fw / w
    L = I.Layers(fw, fh, max(8, int(round(fw * I.FILL_PX / I.LONG))), max(8, int(round(fh * I.FILL_PX / I.LONG))))
    L.title = info.get("mapName") or st.get("mapName") or None
    try:
        L.kmu = float(st["distanceScale"]) * I.DISTANCE_UNITS[st["distanceUnit"]] / k or None
    except (KeyError, ValueError, TypeError):
        pass
    I.azgaar_band(L, d.get("mapCoordinates"))
    try:
        exp = float(st.get("heightExponent") or 2)
    except ValueError:
        exp = 2.0
    pts = [(float(c["p"][0]), float(c["p"][1])) for c in cells]
    kind = {q["i"]: q.get("type") for q in pack.get("features") or [] if isinstance(q, dict)}
    grid = d.get("grid") or {}
    more = [(p, c["h"]) for p, c in zip(grid.get("points") or (), grid.get("cells") or ()) if c["h"] < SEA]      # the deep sea
    px, hs = [p[0] * k for p in pts] + [p[0] * k for p, _ in more], [c["h"] for c in cells] + [v for _, v in more]
    py = [p[1] * k for p in pts] + [p[1] * k for p, _ in more]
    near = G.Grid(px, py, math.sqrt(fw * fh / len(px)) * 1.5)
    lake = [kind.get(c.get("f")) == "lake" for c in cells] + [False] * len(more)
    at = []
    for y in range(L.ph):
        row = []
        for x in range(L.pw):
            hit = near.near((x + 0.5) * fw / L.pw, (y + 0.5) * fh / L.ph, 1, 40)
            row.append(hit[0][1])
        at.append(row)
    L.water = [bytearray(1 if hs[c] < SEA else 0 for c in r) for r in at]
    L.z = [[I.azgaar_metres(hs[c], exp) for c in r] for r in at]
    L.lake = [bytearray(1 if hs[c] < SEA and lake[c] else 0 for c in r) for r in at]
    I.azgaar_places(L, k, pack.get("burgs"), pack.get("states"))
    bio = pack.get("biomes") or d.get("biomesData") or d.get("biomes") or []
    names = bio.get("name") or [] if isinstance(bio, dict) else [b.get("name") for b in bio]
    add(L, k, pts, [c["h"] >= SEA for c in cells], pack.get("rivers") or (), [c.get("state") or 0 for c in cells],
        [c.get("biome") or 0 for c in cells], names)
    for q in pack.get("features") or []:
        if isinstance(q, dict) and q.get("type") == "lake" and q.get("name"):
            own = [i for i, c in enumerate(cells) if c.get("f") == q["i"]]
            if own:
                c = own[len(own) // 2]
                L.names.append(("lake", pts[c][0] * k, pts[c][1] * k, q["name"]))
    return L, (w, h)
