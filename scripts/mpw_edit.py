"""mapwright: edit a world recipe folder and rerun what depends on the edit.

An edited world is its first recipe plus a list, `recipe.json` `edits`. Every run makes the first world again,
plays the list over it in order and then reruns water, climate, towns, roads and names once. So the same recipe
gives the same bytes, any edit can be undone, and a layer the edits do not reach comes out as it was: a cell keeps
its water unless the ground beside it changed, a town keeps its place, rank and name unless it drowned.
Standard library only.
"""
import json
import math
import os
import shutil
import tempfile

import mpw_gen as G
import mpw_human
import mpw_import

ACTIONS = ("raise", "lower", "land", "sea", "coast", "river")
SLOPE = 0.0014          # height units per map unit beside a new coast: about 4 m, the slope an imported coast gets
STEP = mpw_import.STEP
SNAP = 3.0              # cells: a river edit starts on a river when one is this near
KEEP_FLOW = 0.5         # a drawn river cell stays a river while it keeps this share of its water


# ------------------------------------------------------------------ the list
def make_edit(action, points, by=None, reach=None, fill=False, lakes=False, keep_rivers=False):
    """One entry of `edits`, checked. points: [[x, y], ...] in map units, y down, as in `zoom --window`."""
    if action not in ACTIONS:
        raise ValueError("unknown edit %r (%s)" % (action, ", ".join(ACTIONS)))
    if not points:
        raise ValueError("%s wants at least one point x,y" % action)
    e = dict(do=action, points=[[round(float(x), 2), round(float(y), 2)] for x, y in points])
    if action in ("raise", "lower", "coast"):
        if by is None or not math.isfinite(by) or by == 0:
            raise ValueError("%s wants --by, in %s" % (action, "map units, minus for inland" if action == "coast" else "metres"))
        if action != "coast" and by < 0:
            raise ValueError("--by counts up from 0; use %s" % ("lower" if action == "raise" else "raise"))
        e["by"] = float(by)
    elif by is not None:
        raise ValueError("--by goes with raise, lower and coast")
    if action == "river":
        if len(points) < 2:
            raise ValueError("river wants two points or more: where it leaves its bed, and where it runs to")
        if reach is not None:
            raise ValueError("--reach does not go with river")
    else:
        e["reach"] = float(reach) if reach is not None else dict(land=30.0, sea=30.0, coast=80.0).get(action, 60.0)
        if not 0 < e["reach"] <= 1000:
            raise ValueError("--reach wants map units above 0")
    if fill:
        if action == "river" or len(points) < 3:
            raise ValueError("--fill wants three points or more, and not a river")
        e["fill"] = True
    if lakes:
        if action not in ("raise", "lower"):
            raise ValueError("--lakes goes with raise and lower")
        e["lakes"] = True
    if keep_rivers:
        if action != "raise":
            raise ValueError("--keep-rivers goes with raise")
        e["keep_rivers"] = True
    return e


# ------------------------------------------------------------------ shapes
def _line_dist(x, y, pts):
    if len(pts) == 1:
        return math.hypot(x - pts[0][0], y - pts[0][1])
    return min(G._dseg(x, y, a[0], a[1], b[0], b[1]) for a, b in zip(pts, pts[1:]))


def _inside(x, y, pts):
    odd = False
    for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1]):
        if (y0 > y) != (y1 > y) and x < x0 + (y - y0) / (y1 - y0) * (x1 - x0):
            odd = not odd
    return odd


def _shape(e, M):
    """Distance of every cell near the edit from its points or its filled outline (0 inside)."""
    pts, reach = e["points"], e["reach"]
    ring = pts + pts[:1] if e.get("fill") else pts
    far = 1.6 * reach + 2 * M["sp"]
    x0, x1 = min(p[0] for p in pts) - far, max(p[0] for p in pts) + far
    y0, y1 = min(p[1] for p in pts) - far, max(p[1] for p in pts) + far
    out = {}
    for c, (x, y) in enumerate(zip(M["X"], M["Y"])):
        if x0 <= x <= x1 and y0 <= y <= y1:
            d = 0.0 if e.get("fill") and _inside(x, y, pts) else _line_dist(x, y, ring)
            if d <= far:
                out[c] = d
    return out


def _ground(e, seed, k, M, H):
    """raise and lower: a rounded profile across the line, uneven along it. Land only; it stays land."""
    out = {}
    for c, d in _shape(e, M).items():
        t = d / e["reach"]
        if H[c] < 0 or t >= 1:
            continue
        rough = 1.0 + 0.45 * G.fbm(seed + 7000 + k, M["X"][c], M["Y"][c], 0.03, 3)
        h = e["by"] / G.ELEV_LAND * (1 - t * t) ** 2 * max(0.2, rough)
        h = H[c] + h if e["do"] == "raise" else max(min(H[c], 1e-4), H[c] - h)
        if h != H[c]:
            out[c] = h
    return out


def _coast_dist(M, H, cells):
    """Signed distance to the coast line, land positive."""
    grid = G.SegGrid(G._coast_segs(M["X"], M["Y"], H, M["tris"]), M["sp"] * 2)
    if not grid.segs:
        raise ValueError("this map has no coast to move")
    return {c: grid.dist(M["X"][c], M["Y"][c]) * (-1 if H[c] < 0 else 1) for c in cells}


def _shore(e, seed, k, M, H):
    """land, sea and coast: g says how far a cell lies inside the new land (positive) or the new sea (negative)."""
    near, g, out = _shape(e, M), {}, {}
    rough = lambda c, f: 1.0 + f * G.fbm(seed + 7000 + k, M["X"][c], M["Y"][c], 0.02, 4)      # noqa: E731
    if e["do"] == "coast":
        near = {c: d for c, d in near.items() if d < e["reach"]}
        sd = _coast_dist(M, H, near)
        for c, d in near.items():
            g[c] = sd[c] + e["by"] * (1 - (d / e["reach"]) ** 2) ** 2 * max(0.2, rough(c, 0.5))
        grow = e["by"] > 0
    else:
        grow = e["do"] == "land"
        for c, d in near.items():
            v = e["reach"] * max(0.3, rough(c, 0.6)) - d
            g[c] = v if grow else -v
    for c, v in g.items():
        if grow and H[c] < 0:
            if v > 0:
                out[c] = 1e-4 + SLOPE * v
            elif v > -2 * M["sp"] and H[c] < -1e-4 + SLOPE * v:      # shallow water off the new coast
                out[c] = -1e-4 + SLOPE * v
        elif not grow and H[c] >= 0 and v < 0:
            out[c] = -1e-4 + SLOPE * v
    return out


# ------------------------------------------------------------------ water
class Water:
    """The water of a world while its ground is edited. Built from what the generator or the import used."""

    def __init__(self, base):
        self.M, self.nb = base["M"], base["M"]["nb"]
        self.H = base["H"][:]
        self.thr, self.open_edge = base["thr"], base["open_edge"]
        self.outlets = set(base["outlets"])
        # a river holds its bed while the bed still runs downhill, also where a neighbour is now a little lower
        self.forced = {c: t for c, t in enumerate(base["hyd"]["rcv"]) if base["hyd"]["river"][c] and t >= 0}
        self.forced.update(base["forced"] or {})
        self.drawn = base["drawn"]          # rivers are the drawn ones, not every cell with enough water
        self.first = base["hyd"]
        self.springs = set()                # new rivers begin here
        F = self.first["F"]
        self.hollow = {c for c in range(len(F)) if not self.first["ocean"][c] and F[c] > base["H"][c] + 1e-12}
        self.filled = set()
        self.beds = set()                   # cells of beds the edits made
        self.hyd = self.first

    def route(self):
        H, nb = self.H, self.nb
        ocean = [h < 0 for h in H]
        if not any(ocean) and any(self.first["ocean"]):
            raise ValueError("this edit leaves no sea on the map; the water needs somewhere to go")
        self.outlets = {c for c in self.outlets if not ocean[c]}
        if self.open_edge:
            self.outlets = mpw_import.edge_outlets(self.M, H, ocean, self.outlets)
        hyd = G.hydrology(H, nb, self.thr, outlets=self.outlets, forced=self.forced, open_edge=self.open_edge)
        rcv = hyd["rcv"]
        flag = hyd["river"]
        if self.drawn:
            old, was, now = self.first["river"], self.first["acc"], hyd["acc"]
            flag = [False] * len(H)
            for c in range(len(H)):
                if old[c] and not ocean[c] and now[c] >= KEEP_FLOW * was[c]:
                    self._walk(c, rcv, ocean, flag)
        for c in sorted(self.springs):
            self._walk(c, rcv, ocean, flag)
        hyd["river"] = flag
        self.hyd = hyd
        return hyd

    @staticmethod
    def _walk(c, rcv, ocean, flag):
        while c >= 0 and not ocean[c] and not flag[c]:
            flag[c] = True
            c = rcv[c]

    def settle(self, lakes):
        """Fill the hollows an edit made, so that it brings no lakes nobody asked for."""
        ocean = [h < 0 for h in self.H]
        F, _ = G.priority_flood(self.H, self.nb, ocean, outlets=self.outlets if self.open_edge or not any(ocean) else ())
        for c, f in enumerate(F):
            if not ocean[c] and f > self.H[c] + 1e-12 and c not in self.hollow:
                if lakes:
                    self.hollow.add(c)
                else:
                    self.H[c] = f
                    self.filled.add(c)

    def lengthen(self, before):
        """Rivers that ended at a coast which moved out: a bed across the new land to the new coast."""
        ocean = [h < 0 for h in self.H]
        mouths = [c for c in range(len(ocean)) if before["river"][c] and not ocean[c] and before["rcv"][c] >= 0
                  and before["ocean"][before["rcv"][c]] and not ocean[before["rcv"][c]]]
        if not mouths:
            return
        F, up = G.priority_flood(self.H, self.nb, ocean)
        for c in sorted(mouths, key=lambda c: (-before["acc"][c], c)):
            path = [c]
            while up[path[-1]] >= 0 and not ocean[path[-1]] and path[-1] not in self.beds:
                path.append(up[path[-1]])
            self._bed(path)

    def _bed(self, path):
        """Lower the ground along a path to its last cell, a little at every step."""
        end = path[-1]
        low = max(0.0, self.H[end])
        top = self.H[path[0]]
        if top <= low:
            top = low + STEP * len(path)
        for i, c in enumerate(path[:-1]):
            level = low + (top - low) * (1 - i / float(len(path)))
            self.H[c] = min(self.H[c], level) if self.H[c] > low else level
            self.forced[c] = path[i + 1]
            self.hollow.discard(c)
            self.beds.add(c)

    def reroute(self, points):
        """A river along the given line. It starts on the river nearest to the first point, or as a new spring."""
        M, H, nb = self.M, self.H, self.nb
        hyd = self.hyd
        river, ocean, lake, rcv = hyd["river"], hyd["ocean"], hyd["lake"], hyd["rcv"]
        X, Y, sp = M["X"], M["Y"], M["sp"]
        x, y = points[0]
        near = [c for c in range(len(X)) if river[c] and lake[c] < 0 and (X[c] - x) ** 2 + (Y[c] - y) ** 2 <= (SNAP * sp) ** 2]
        grid = G.Grid(X, Y, sp)
        line = [tuple(p) for p in points]
        s = min(near, key=lambda c: ((X[c] - x) ** 2 + (Y[c] - y) ** 2, c)) if near else None
        if s is not None:
            line[0] = (X[s], Y[s])
        cells = mpw_import._line_cells(line, grid, X, Y, nb, sp)
        if s is None:
            s = cells[0]
            if ocean[s]:
                raise ValueError("a river cannot begin in the sea; start it on land")
            self.springs.add(s)
        elif cells[0] != s:
            cells.insert(0, s)
        left, c = set(), rcv[s]              # the bed the river leaves
        while c >= 0 and not ocean[c] and c not in left:
            left.add(c)
            c = rcv[c]
        path, seen = [s], {s}
        for c in cells[1:]:
            if c in seen:                    # a loop in the line: cut it off
                while path[-1] != c:
                    seen.discard(path.pop())
                continue
            path.append(c)
            seen.add(c)
            if ocean[c] or lake[c] >= 0 or river[c] and c not in left:
                break
        while not (ocean[path[-1]] or len(path) > 1 and (lake[path[-1]] >= 0 or river[path[-1]] and path[-1] not in left)):
            c = rcv[path[-1]]                # the line ends on dry land: from there on the water finds its own way
            if c < 0 or c in seen:
                break
            path.append(c)
            seen.add(c)
        end = path[-1]
        low = max(0.0, hyd["F"][end])
        if not ocean[end] and H[s] <= low + STEP * len(path) and rcv[end] >= 0:
            raise ValueError("water would have to run uphill: the river stands at %.0f m where it leaves, and the line %s "
                             "%.0f m" % (G.elev_m(H[s]), "meets other water at" if lake[end] >= 0 or river[end] else "ends at", G.elev_m(low)))
        c, n = end, 0
        while c >= 0 and not ocean[c] and n < len(X):
            if c == s:
                raise ValueError("the line ends upstream of where it starts; the river would run in a circle")
            c, n = rcv[c], n + 1
        cut = max(0.0, max(H[c] - (low + (H[s] - low) * (1 - i / float(len(path)))) for i, c in enumerate(path[:-1])))
        self._bed(path)
        return path, cut


# ------------------------------------------------------------------ the whole run
def base_world(rc, src, tmp, language=None):
    """The world before any edit, written to tmp; returns what the generator held in memory."""
    keep = {}
    first = {k: v for k, v in rc.items() if k != "edits"}
    if language:
        first["language"] = language
    os.makedirs(tmp, exist_ok=True)
    G.dump(os.path.join(tmp, "recipe.json"), first)
    if rc.get("import"):
        shutil.copyfile(os.path.join(src, "import.json"), os.path.join(tmp, "import.json"))
    G.regenerate(tmp, tmp, keep)
    return keep


def play(base, seed, edits):
    """Run the list over the first world: (Water, notes per edit)."""
    w, notes = Water(base), []
    for k, e in enumerate(edits):
        H0 = w.H[:]
        note = {}
        if e["do"] == "river":
            path, cut = w.reroute(e["points"])
            note = dict(cells=len(path), deepest_cut_m=round(cut * G.ELEV_LAND, 1))
        else:
            before = w.hyd
            new = (_ground if e["do"] in ("raise", "lower") else _shore)(e, seed, k, w.M, w.H)
            if not new:
                raise ValueError("this edit changes nothing: %s" % (
                    "no land within reach of the points" if e["do"] in ("raise", "lower", "sea") else
                    "no coast near enough to the points" if e["do"] == "coast" else "it is land already"))
            for c, h in new.items():
                if not (e.get("keep_rivers") and w.hyd["river"][c]):
                    w.H[c] = h
            if e["do"] in ("land", "coast"):
                w.lengthen(before)
        w.settle(e.get("lakes"))
        w.route()
        note["ground"] = sum(1 for a, b in zip(H0, w.H) if a != b)
        notes.append(note)
    return w, notes


def _towns(d, w):
    """Towns of the first world that still stand on dry land."""
    feats = [f["properties"] for f in G.load(d, "features.geojson")["features"] if f["properties"]["kind"] == "settlement"]
    names = {e["id"]: e for e in G.load(d, "names.json")["names"] if e["kind"] == "settlement"}
    H, lake = w.H, w.hyd["lake"]
    out = []
    for s in feats:
        if H[s["cell"]] >= 0 and lake[s["cell"]] < 0:
            e = names[s["id"]]
            out.append(dict(cell=s["cell"], name=s["name"], rank=s["rank"], gloss=e.get("gloss"), generic=e.get("generic")))
    if out and not any(p["rank"] == "city" for p in out):
        out[0]["rank"] = "city"
    return out


def _names(d, base):
    """Names of the first world tied to cells, so a feature keeps its name while any of those cells is still in it."""
    m = G.load(d, "mesh.json")
    nb = mpw_human.neighbours(m)
    n = len(m["x"])
    entries = G.load(d, "names.json")["names"]
    land, lands = mpw_human.components(n, nb, mpw_human.passable(m))
    _, seas = mpw_human.components(n, nb, m["ocean"])
    _, ranges = mpw_human.range_components(m, nb)
    lakes, rivers = {}, {}
    for c, v in enumerate(m["lake"]):
        if v >= 0:
            lakes.setdefault(v, []).append(c)
    stem, _ = mpw_human.river_stems(m, nb)
    for c, v in enumerate(stem):
        if v >= 0:
            rivers.setdefault(v, []).append(c)
    where = dict(land=dict(enumerate(lands)), sea=dict(enumerate(seas)), ocean=dict(enumerate(seas)), range=dict(enumerate(ranges)),
                 lake=lakes, river=rivers)
    out = []
    for e in entries:
        cells = where.get(e["kind"], {}).get(e["id"])
        if not cells:
            continue
        if e["kind"] == "river":
            order = sorted(cells, key=lambda c: (-m["acc"][c], c))
        elif e["kind"] == "range":
            order = sorted(cells, key=lambda c: (-m["h"][c], c))
        else:
            order = [mpw_human.far_cell(cells, nb, None)] + cells
        pick = order[:1] + [order[len(order) * k // 5] for k in range(1, 5)]
        for c in dict.fromkeys(pick):
            out.append(dict(kind=e["kind"], cell=c, name=e["name"]))
    return out


def rebuild(d, out, language=None, edits=None, recipe=None):
    """Write the folder d again into out, from its recipe. edits replaces the list. Returns the notes of the run."""
    rc = recipe or G.load(d, "recipe.json")
    edits = rc.get("edits", []) if edits is None else edits
    tmp = tempfile.mkdtemp(prefix="mpw-edit-")
    try:
        base = base_world(rc, d, tmp, language)
        w, notes = play(base, rc["seed"], edits)
        first = G.load(tmp, "recipe.json")
        p = first["params"]
        M, H, hyd = w.M, w.H, w.hyd
        ex = {}
        temp, prec, biome = G.climate(rc["seed"], M, H, hyd, p["lat_top"], p["lat_bottom"], p.get("climate"), extra=ex)
        if p.get("biomes") == "drawn":
            mpw_import.drawn_biomes(G.load(tmp, "import.json"), biome, hyd["ocean"], hyd["lake"], temp, prec)
        changed = [c for c, h in enumerate(H) if h != base["H"][c]]
        towns = _towns(tmp, w)
        grown = [c for c in changed if H[c] >= 0 and base["H"][c] < 0]
        rec = dict(first, edits=edits)
        info = G.write_folder(out, rec, M, H, hyd, temp, prec, biome, base["window"], p["raster_px"],
                              trange=ex.get("trange"), places=towns, given=_names(tmp, base), near=grown)
        shutil.copyfile(os.path.join(tmp, "sources.json"), os.path.join(out, "sources.json"))
        if rc.get("import"):
            shutil.copyfile(os.path.join(tmp, "import.json"), os.path.join(out, "import.json"))
        if rc.get("drift"):                         # the run is the same, its story follows the names and heights of now
            import mpw_drift
            if os.path.abspath(d) != os.path.abspath(out):
                for fn in mpw_drift.FILES:
                    shutil.copyfile(os.path.join(d, fn), os.path.join(out, fn))
            mpw_drift.tell(out)
        return dict(info, notes=notes, changed=len(changed), filled=len(w.filled), base=_state(tmp))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


# ------------------------------------------------------------------ what changed
def _state(d):
    m = G.load(d, "mesh.json")
    m["_towns"], m["_roads"], m["_rivers"], m["_lakes"] = {}, set(), {}, {}
    for f in G.load(d, "features.geojson")["features"]:
        p = f["properties"]
        if p["kind"] == "settlement":
            m["_towns"][p["name"]] = p["cell"]
        elif p["kind"] in ("road", "track"):
            m["_roads"].add(tuple(p["cells"]))
        elif p["kind"] == "river" and p.get("name"):
            m["_rivers"].setdefault(p["name"], []).extend(p["cells"])
        elif p["kind"] == "lake":
            m["_lakes"][p.get("name")] = p["cells"]
    m["_names"] = {(e["kind"], e["name"]) for e in G.load(d, "names.json")["names"]}
    return m


def compare(a, b):
    """What changed between two states of one world, layer by layer."""
    n, area = len(a["x"]), (a["sp"] * (a.get("kmu") or 1.0)) ** 2
    cells = range(n)
    diff = lambda k: [c for c in cells if a[k][c] != b[k][c]]        # noqa: E731
    ground = diff("h")
    out = dict(cells=n)
    out["ground"] = dict(cells=len(ground), up_m=round(max([0] + [(max(0, b["h"][c]) - max(0, a["h"][c])) * G.ELEV_LAND for c in ground]), 1),
                         down_m=round(max([0] + [(max(0, a["h"][c]) - max(0, b["h"][c])) * G.ELEV_LAND for c in ground]), 1))
    out["coast"] = dict(new_land_km2=round(sum(1 for c in cells if a["ocean"][c] and not b["ocean"][c]) * area),
                        new_sea_km2=round(sum(1 for c in cells if b["ocean"][c] and not a["ocean"][c]) * area))
    moved = sorted(k for k in a["_rivers"].keys() & b["_rivers"].keys() if a["_rivers"][k] != b["_rivers"][k])
    out["rivers"] = dict(cells=len(diff("river")), flow=len(diff("rcv")), changed=moved, new=sorted(b["_rivers"].keys() - a["_rivers"].keys()),
                         gone=sorted(a["_rivers"].keys() - b["_rivers"].keys()))
    out["lakes"] = dict(new=sorted(b["_lakes"].keys() - a["_lakes"].keys()), gone=sorted(a["_lakes"].keys() - b["_lakes"].keys()),
                        changed=sorted(k for k in a["_lakes"].keys() & b["_lakes"].keys() if a["_lakes"][k] != b["_lakes"][k]))
    turn = {}
    for c in diff("biome"):
        k = (G.BIOMES[a["biome"][c]][0], G.BIOMES[b["biome"][c]][0])
        if "ocean" not in k:
            turn[k] = turn.get(k, 0) + 1
    out["climate"] = dict(temperature=len(diff("temp")), rain=len(diff("prec")), biome=len(diff("biome")),
                          turned=[dict(was=k[0], now=k[1], cells=v) for k, v in sorted(turn.items(), key=lambda t: (-t[1], t[0]))[:3]])
    A, B = a["_towns"], b["_towns"]
    wet = lambda m, c: m["river"][c]                                 # noqa: E731
    out["towns"] = dict(kept=sum(1 for k in A if B.get(k) == A[k]), gone=sorted(A.keys() - B.keys()), new=sorted(B.keys() - A.keys()),
                        lost_river=sorted(k for k in A.keys() & B.keys() if wet(a, A[k]) and not wet(b, B[k])),
                        won_river=sorted(k for k in A.keys() & B.keys() if not wet(a, A[k]) and wet(b, B[k])))
    out["roads"] = dict(kept=len(a["_roads"] & b["_roads"]), changed=len(b["_roads"] - a["_roads"]))
    out["names"] = dict(kept=len(a["_names"] & b["_names"]), gone=len(a["_names"] - b["_names"]), new=len(b["_names"] - a["_names"]))
    return out


def outside(a, b, nb):
    """Changes that the reach of the edits does not explain, per layer. All zero, or the edit leaked.

    Water may turn only beside changed ground inside a hollow that fills to its brim, or into and along a new bed, temperature only on changed ground or in a row whose sea changed,
    rain only in a row with changed ground or water, a town may go only under water."""
    n, nx = len(a["x"]), a["nx"]
    ground = {c for c in range(n) if a["f"][c] != b["f"][c] or a["h"][c] != b["h"][c] or a["f"][c] > a["h"][c] + 2e-7}
    beside = set(ground)
    for c in ground:
        beside.update(nb[c])
    sea_rows = {c // nx for c in range(n) if a["ocean"][c] != b["ocean"][c]}
    rows = {c // nx for c in range(n) if a["h"][c] != b["h"][c] or (a["lake"][c] >= 0) != (b["lake"][c] >= 0)}
    fresh = lambda c: c >= 0 and b["river"][c] and not a["river"][c]      # noqa: E731
    return dict(
        flow=sum(1 for c in range(n) if a["rcv"][c] != b["rcv"][c] and c not in beside and not (fresh(c) or fresh(b["rcv"][c]))),
        temperature=sum(1 for c in range(n) if a["temp"][c] != b["temp"][c] and a["h"][c] == b["h"][c] and c // nx not in sea_rows),
        rain=sum(1 for c in range(n) if a["prec"][c] != b["prec"][c] and c // nx not in rows),
        towns=sum(1 for k, c in a["_towns"].items() if b["_towns"].get(k) != c and not b["ocean"][c] and b["lake"][c] < 0))


def bars(d):
    """Extra bar for `check` on an edited folder."""
    rc = G.load(d, "recipe.json")
    tmp = tempfile.mkdtemp(prefix="mpw-edit-")
    try:
        base_world(rc, d, tmp)
        a = _state(tmp)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    b = _state(d)
    leak = outside(a, b, G._neighbours(b))
    return ("the edits change nothing outside their reach", not any(leak.values()),
            "%d edits, %d of %d cells of ground; outside: %s" % (len(rc["edits"]), sum(1 for x, y in zip(a["h"], b["h"]) if x != y), len(a["h"]),
                                                                 ", ".join("%s %d" % kv for kv in leak.items())))


def place(d, text, wide=()):
    """A point: 'x,y' in map units, or the name of a place on the map. wide: kinds of names that are too large to be a place."""
    m = text.split(",")
    if len(m) == 2:
        try:
            return [float(m[0]), float(m[1])]
        except ValueError:
            pass
    want = text.strip().lower()
    for f in G.load(d, "features.geojson")["features"]:
        p, g = f["properties"], f["geometry"]
        if str(p.get("name") or "").lower() == want and g["type"] == "Point":
            if p.get("kind") in wide:
                raise ValueError("%r is %s %s, not a place: name a town, or give x,y in map units" % (text, "an" if p["kind"][0] in "aeiou" else "a", p["kind"]))
            return [g["coordinates"][0] / 1000.0, G.WORLD - g["coordinates"][1] / 1000.0]
    raise ValueError("%r is neither a point x,y in map units nor a place on this map" % text)


def shapes(d, path):
    """[(points in map units, is it an outline)] from a GeoJSON file in the coordinates of the world's features.geojson."""
    with open(path, encoding="utf-8-sig") as f:
        g = json.load(f)
    x0, y0, x1, y1 = G.load(d, "recipe.json")["extent"]
    out = []

    def add(pts, ring):
        if all(abs(p[0]) < 2000 and abs(p[1]) < 2000 for p in pts):
            raise ValueError("%s: these look like degrees or pixels; draw over the world's own features.geojson, whose unit is the metre"
                             % os.path.basename(path))
        pts = [[p[0] / 1000.0, G.WORLD - p[1] / 1000.0] for p in pts]
        if ring and len(pts) > 1 and pts[0] == pts[-1]:
            pts.pop()
        if not any(x0 <= x <= x1 and y0 <= y <= y1 for x, y in pts):
            raise ValueError("%s: a shape lies outside the map; draw over the world's own features.geojson, whose unit is the metre"
                             % os.path.basename(path))
        out.append((pts, ring))

    def walk(g):
        t, c = (g or {}).get("type"), (g or {}).get("coordinates")
        if t == "FeatureCollection":
            for f in g["features"]:
                walk(f)
        elif t == "Feature":
            walk(g["geometry"])
        elif t == "GeometryCollection":
            for q in g["geometries"]:
                walk(q)
        elif t == "Point":
            add([c], False)
        elif t in ("LineString", "MultiPoint"):
            for part in [c] if t == "LineString" else [[p] for p in c]:
                add(part, False)
        elif t == "Polygon":
            add(c[0], True)
        elif t in ("MultiLineString", "MultiPolygon"):
            for part in c:
                add(part if t == "MultiLineString" else part[0], t == "MultiPolygon")
    walk(g)
    if not out:
        raise ValueError("%s holds no point, line or polygon" % os.path.basename(path))
    return out


def run(d, out, entry=None, undo=0):
    """Add one edit, or a list of them, to a world folder, or take the last ones off. Returns the report."""
    rc = G.load(d, "recipe.json")
    if rc.get("kind") != "world":
        raise ValueError("edit works on a world folder, not a %s%s" % (
            rc.get("kind"), "; edit its world, then zoom again" if rc.get("kind") == "region" else ""))
    edits = list(rc.get("edits", []))
    if undo:
        if undo > len(edits):
            raise ValueError("this world has %d edits to undo" % len(edits))
        edits = edits[:-undo]
    else:
        edits += entry if isinstance(entry, list) else [entry]
    before = _state(d)
    tmp = tempfile.mkdtemp(prefix="mpw-new-", dir=os.path.dirname(os.path.abspath(out)) if os.path.isdir(
        os.path.dirname(os.path.abspath(out))) else None)
    try:
        if edits:
            r = rebuild(d, tmp, edits=edits, recipe=rc)
            first = r.pop("base")
        else:
            base_world(rc, d, tmp)
            r, first = dict(notes=[], filled=0), _state(tmp)
        if not rc.get("edits") and any(before[k] != first[k] for k in ("h", "rcv", "biome", "_towns")):
            raise ValueError("this folder cannot be made again from its recipe with this version, so an edit would change more than "
                             "you asked for; run `check` on it")
        after = _state(tmp)
        os.makedirs(out, exist_ok=True)
        for fn in sorted(os.listdir(tmp)):
            shutil.copyfile(os.path.join(tmp, fn), os.path.join(out, fn))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    rep = compare(before, after)
    rep.update(out=out, edits=len(edits), note=r["notes"][-1] if r["notes"] and not undo else {}, filled=r["filled"],
               km_per_unit=before.get("kmu") or 1.0)
    return rep


def _some(names, most=6):
    return ", ".join(names[:most]) + (" and %d more" % (len(names) - most) if len(names) > most else "")


def report(r):
    """The report as lines of plain text."""
    g, c, rv, lk, cl, t = r["ground"], r["coast"], r["rivers"], r["lakes"], r["climate"], r["towns"]
    out = ["wrote %s: %d edit%s in its recipe" % (r["out"], r["edits"], "" if r["edits"] == 1 else "s")]
    out.append("ground: %d of %d cells changed, up to %.0f m up and %.0f m down%s" % (
        g["cells"], r["cells"], g["up_m"], g["down_m"],
        "; new land %s km2, new sea %s km2" % (c["new_land_km2"], c["new_sea_km2"]) if c["new_land_km2"] or c["new_sea_km2"] else ""))
    if r["note"].get("deepest_cut_m", 0) > 100:
        out.append("note: the new bed is cut up to %.0f m deep; a line through lower ground makes a more likely river" % r["note"]["deepest_cut_m"])
    bits = ["%s %s" % (w, _some(rv[k])) for k, w in (("changed", "changed"), ("new", "new"), ("gone", "gone")) if rv[k]]
    out.append("rivers: " + ("; ".join(bits) or "as they were"))
    bits = ["%s %s" % (w, _some(lk[k])) for k, w in (("new", "new"), ("gone", "gone"), ("changed", "another size")) if lk[k]]
    if bits:
        out.append("lakes: " + "; ".join(bits))
    out.append("climate: rain changed in %d cells, temperature in %d, biome in %d%s" % (
        cl["rain"], cl["temperature"], cl["biome"],
        " (%s)" % "; ".join("%s to %s %d" % (x["was"], x["now"], x["cells"]) for x in cl["turned"]) if cl["turned"] else ""))
    bits = ["%d as they were" % t["kept"]] + ["%s %s" % (w, _some(t[k])) for k, w in (
        ("gone", "under water:"), ("new", "new:"), ("lost_river", "no longer on a river:"), ("won_river", "now on a river:")) if t[k]]
    out.append("towns: " + "; ".join(bits))
    out.append("roads: %d as they were, %d changed; names: %d kept, %d gone, %d new" % (
        r["roads"]["kept"], r["roads"]["changed"], r["names"]["kept"], r["names"]["gone"], r["names"]["new"]))
    return out


def listing(d):
    """The edits of a folder, one line each."""
    out = []
    for k, e in enumerate(G.load(d, "recipe.json").get("edits", []), 1):
        more = ["%s %g" % (n, e[n]) for n in ("by", "reach") if n in e] + [n.replace("_", " ") for n in ("fill", "lakes", "keep_rivers") if e.get(n)]
        out.append("%2d  %-6s %s%s" % (k, e["do"], " ".join("%g,%g" % tuple(p) for p in e["points"]), "  (%s)" % ", ".join(more) if more else ""))
    return out


def dumps(r):
    return json.dumps(r, indent=1, ensure_ascii=False)
