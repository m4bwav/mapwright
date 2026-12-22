"""Packed cells of an Azgaar map: where they lie, and the rivers, borders and biomes stored by them."""
import itertools
import json
import math
import os
import random
import shutil
import sys
import tempfile
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "scripts"))
import mpw_azgaar as A  # noqa: E402
import mpw_gen as G  # noqa: E402
import mpw_import as I  # noqa: E402

NAMES = ["Marine", "Hot desert", "Taiga", "Wetland"]
COORDS = {"latN": 50, "latS": 30, "lonW": -10, "lonE": 20}


def world(lakes=(), streams=((5, "Silver", [(330, 200), (330, 400)]),)):
    """An island of 600 by 400 on a jittered grid, east and west in two states, with a river to the south.
    lakes: dicts x, y, r, height of the water, name; land: height of the ground around it. streams: (number, name, course, or
    the number of the stream it ends in)."""
    w, h, sp, rnd = 600.0, 400.0, 20.0, random.Random(4)
    pts = [[round((i + 0.5 + rnd.uniform(-0.4, 0.4)) * sp, 2), round((j + 0.5 + rnd.uniform(-0.4, 0.4)) * sp, 2)]
           for j in range(20) for i in range(30)]
    edge = [[x, y] for x in range(-10, 611, 20) for y in (-10, 410)] + [[x, y] for y in range(10, 400, 20) for x in (-10, 610)]
    hs = []
    for x, y in pts:
        d = math.hypot((x - 300) / 230, (y - 200) / 160)
        hs.append(5 if d > 1 else int(20 + 50 * (1 - d)))
    own = [next((k for k, q in enumerate(lakes) if math.hypot(x - q["x"], y - q["y"]) < q["r"]), -1) for x, y in pts]
    for i, (x, y) in enumerate(pts):
        for q in lakes:
            if q.get("land") and hs[i] >= 20 and math.hypot(x - q["x"], y - q["y"]) < q["r"] + 45:
                hs[i] = q["land"]
        if own[i] >= 0:
            hs[i] = 18                                          # a save puts every lake at sea level
    full = [tuple(p) for p in pts + edge]
    nb = [A.neighbours(i, full, [j for j, q in enumerate(full) if j != i and math.hypot(q[0] - x, q[1] - y) < 90]) for i, (x, y) in enumerate(pts)]
    land = [v >= 20 for v in hs]
    t = [0] * len(pts)
    for i, c in enumerate(nb):
        if any(j < len(pts) and land[j] != land[i] for j in c):
            t[i] = 1 if land[i] else -1
    for i, c in enumerate(nb):
        if not t[i] and any(j < len(pts) and t[j] == (1 if land[i] else -1) for j in c):
            t[i] = 2 if land[i] else -2
    f = [3 + o if o >= 0 else 2 if v else 1 for o, v in zip(own, land)]
    grid = dict(spacing=sp, cellsX=30, cellsY=20, boundary=edge, points=pts,
                features=[0, {"i": 1, "type": "ocean"}, {"i": 2, "type": "island"}]
                + [{"i": 3 + i, "type": "lake"} for i in range(len(lakes))])
    p = A.packed(grid, hs, t, f)
    dry = [hs[q[2]] >= 20 for q in p]
    state = [0 if not v else 1 if q[0] < 300 else 2 for q, v in zip(p, dry)]
    biome = [0 if not v else 1 if q[1] < 180 else 3 if q[1] < 220 else 2 for q, v in zip(p, dry)]
    pack, wet = [0, {"i": 1, "type": "ocean"}, {"i": 2, "type": "island"}], [f[q[2]] >= 3 for q in p]
    for i, q in reversed(list(enumerate(lakes))):               # the packed features are numbered anew
        cells = [c for c, v in enumerate(p) if f[v[2]] == 3 + i]
        near = [c for c, v in enumerate(p) if dry[c] and min(math.hypot(v[0] - p[o][0], v[1] - p[o][1]) for o in cells) < 1.3 * sp]
        pack.append(dict({k: q[k] for k in ("height", "name") if k in q}, i=len(pack), type="lake", firstCell=cells[0], shoreline=near,
                         of=3 + i))
    courses = {}
    for number, name, way in streams:
        course, into = [], None
        if isinstance(way[-1], int):
            way, into = way[:-1], way[-1]
        steps = [(a[0] + (b[0] - a[0]) * s / 40.0, a[1] + (b[1] - a[1]) * s / 40.0) for a, b in zip(way, way[1:]) for s in range(41)]
        for x, y in steps:
            c = min(range(len(p)), key=lambda c: math.hypot(p[c][0] - x, p[c][1] - y))
            if c not in course:
                course.append(c)
            if not dry[c] and not wet[c]:
                break
        if into is not None:                                    # it ends in the last dry cell of the other one
            course.append([c for c in courses[into]["cells"] if c >= 0 and dry[c]][-1])
        courses[number] = {"i": number, "name": name, "cells": course + [-1]}
    return dict(grid=grid, h=hs, t=t, f=f, p=p, state=state, biome=biome, pack=pack, rivers=[courses[i] for i in sorted(courses)],
                states=[{"i": 0, "name": "Neutrals"}, {"i": 1, "name": "Westmark"}, {"i": 2, "name": "Eastmark"}],
                burgs=[0, {"i": 1, "x": 250, "y": 200, "name": "First", "capital": 1, "population": 2}])


def save(q, **change):
    q = dict(q, **change)
    rec = [""] * 40
    rec[0] = "1.139.4|text|2026-1-1|7|600|400|1"
    rec[1] = "|".join(["km", "1", "square", "m", "2"] + [""] * 15 + ["Testland"])
    rec[2] = json.dumps(COORDS)
    rec[3] = json.dumps([{"i": i, "name": n} for i, n in enumerate(NAMES)])
    rec[5] = "<svg/>"
    rec[6] = json.dumps(q["grid"])
    rec[12] = json.dumps(q["pack"])
    for i, k in ((7, "h"), (9, "f"), (10, "t"), (16, "biome"), (25, "state")):
        rec[i] = ",".join(map(str, q[k]))
    rec[14], rec[15], rec[32] = json.dumps(q["states"]), json.dumps(q["burgs"]), json.dumps(q["rivers"])
    return "\r\n".join(rec)


def export(q):
    new = {v.get("of", v["i"]): v["i"] for v in q["pack"] if v}
    cells = [dict(i=i, p=[x, y], g=g, h=q["h"][g], f=new[q["f"][g]], state=s, biome=b)
             for i, ((x, y, g), s, b) in enumerate(zip(q["p"], q["state"], q["biome"]))]
    return json.dumps(dict(
        info=dict(version="1.163.2", description="Azgaar's Fantasy Map Generator output", mapName="Testland", width=600, height=400),
        settings=dict(distanceUnit="km", distanceScale=1, heightExponent="2"), mapCoordinates=COORDS,
        pack=dict(cells=cells, features=q["pack"], biomes=[{"i": i, "name": n} for i, n in enumerate(NAMES)],
                  burgs=q["burgs"], states=q["states"], rivers=q["rivers"]),
        grid=dict(points=q["grid"]["points"], cells=[dict(h=v, f=f) for v, f in zip(q["h"], q["f"])], features=q["grid"]["features"])))


def parts(m, own):
    """The connected pieces of a set of mesh cells."""
    left, out = set(own), []
    while left:
        row = [left.pop()]
        for a in row:
            for b in m["nb"][a]:
                if b in left:
                    left.discard(b)
                    row.append(b)
        out.append(row)
    return out


class Azgaar(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp(prefix="mpw-az-")
        cls.q = world()
        cls.fill, I.FILL_PX = I.FILL_PX, 320       # a coarser raster is enough for a small map

    @classmethod
    def tearDownClass(cls):
        I.FILL_PX = cls.fill
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def write(self, name, text):
        path = os.path.join(self.tmp, name)
        with open(path, "w", encoding="utf-8", newline="") as f:
            f.write(text)
        return path

    def test_neighbours_are_the_delaunay_ones(self):
        rnd = random.Random(2)
        pts = [(rnd.uniform(0, 100), rnd.uniform(0, 100)) for _ in range(30)]
        want = {i: set() for i in range(30)}
        for a, b, c in itertools.combinations(range(30), 3):
            (ax, ay), (bx, by), (cx, cy) = pts[a], pts[b], pts[c]
            d = 2 * (ax * (by - cy) + bx * (cy - ay) + cx * (ay - by))
            ux = ((ax * ax + ay * ay) * (by - cy) + (bx * bx + by * by) * (cy - ay) + (cx * cx + cy * cy) * (ay - by)) / d
            uy = ((ax * ax + ay * ay) * (cx - bx) + (bx * bx + by * by) * (ax - cx) + (cx * cx + cy * cy) * (bx - ax)) / d
            r = math.hypot(ax - ux, ay - uy)
            if all(math.hypot(x - ux, y - uy) > r - 1e-9 for x, y in pts):
                for i, j in itertools.permutations((a, b, c), 2):
                    want[i].add(j)
        for i in range(30):
            self.assertEqual(set(A.neighbours(i, pts, [j for j in range(30) if j != i])) - {None}, want[i])

    def test_a_save_without_drawings_keeps_rivers_borders_and_biomes(self):
        out = os.path.join(self.tmp, "a")
        r = I.run_import([self.write("a.map", save(self.q))], out, cells=3000)
        for k in ("rivers", "borders", "biomes", "names", "settlements"):
            self.assertEqual(r["layers"][k], "imported", k)
        self.assertTrue(any("Wetland" in n for n in r["notes"]))
        self.assertFalse(any("no drawn" in n for n in r["notes"]))
        m, imp = G.load(out, "mesh.json"), G.load(out, "import.json")
        self.assertEqual(imp["realms"], ["Westmark", "Eastmark"])
        k = 1000 / 600.0
        land = [c for c in range(len(m["x"])) if not m["ocean"][c]]
        clear = [c for c in land if abs(m["x"][c] - 300 * k) > 20 * k]
        self.assertTrue(all(imp["realm"][c] == (0 if m["x"][c] < 300 * k else 1) for c in clear))
        for c in land:
            if abs(m["y"][c] - 200 * k) > 40 * k and m["lake"][c] < 0:
                self.assertEqual(m["biome"][c], G.BIOME_ID["subtropical desert" if m["y"][c] < 200 * k else "boreal forest"])
        wet = [c for c in land if m["river"][c]]
        self.assertTrue(wet and all(abs(m["x"][c] - 330 * k) < 40 * k for c in wet))
        self.assertIn("Silver", {e["name"] for e in G.load(out, "names.json")["names"]})

    def test_the_json_export_says_the_same(self):
        a, b = self.write("b.map", save(self.q)), self.write("b.json", export(self.q))
        self.assertEqual(I.kind_of(b, {}), "azgaar")
        self.assertEqual(I.kind_of(self.write("c.json", '{"type": "FeatureCollection", "features": []}'), {}), "geojson")
        A_, B = I.read_input(a, {})[1], I.read_input(b, {})[1]
        self.assertEqual((B.title, B.band, B.kmu), (A_.title, A_.band, A_.kmu))
        self.assertEqual((B.rivers, B.places, B.names), (A_.rivers, A_.places, A_.names))
        for k in ("realm", "biome"):
            both = [(p, q) for r, s, u, v in zip(getattr(A_, k), getattr(B, k), A_.water, B.water) for p, q, m, n in zip(r, s, u, v) if not m and not n]
            self.assertTrue(len(both) > 10000 and all(p == q for p, q in both), k)
        off = sum(x != y for r, s in zip(A_.water, B.water) for x, y in zip(r, s))
        self.assertLess(off, 0.03 * A_.pw * A_.ph)          # the packed coast is finer than the grid's
        r = I.run_import([b], os.path.join(self.tmp, "j"), cells=3000)
        self.assertEqual(r["layers"]["borders"], "imported")
        with self.assertRaisesRegex(ValueError, "no cells"):
            d = json.loads(export(self.q))
            del d["pack"]["cells"]
            I.read_input(self.write("min.json", json.dumps(d)), {})

    # a lake high up with a river through it, a wide one with cells away from the shore, and one a metre or two above the sea
    LAKES = (dict(x=330, y=240, r=26, height=44.0, name="First"), dict(x=190, y=150, r=46, height=38.0, name="Broad"),
             dict(x=470, y=170, r=24, height=19.9, name="Low", land=20))
    THROUGH = ((5, "Silver", [(330, 190), (330, 400)]), (6, "First", [(420, 170), (470, 170), (590, 170)]))

    def lakes_of(self, out):
        """{name: (cells, metres)} of the lakes in a finished folder, by the names file."""
        m, imp = G.load(out, "mesh.json"), G.load(out, "import.json")
        called = {e["id"]: e["name"] for e in G.load(out, "names.json")["names"] if e["kind"] == "lake"}
        by = {}
        for c, v in enumerate(m["lake"]):
            if v >= 0:
                by.setdefault(called[v], []).append(c)
        return {k: (cs, sum(imp["z"][c] for c in cs) / len(cs)) for k, cs in by.items()}

    def test_the_lakes_of_a_save_stay_lakes(self):
        q = world(self.LAKES, self.THROUGH)
        for name, text in (("l.map", save(q)), ("l.json", export(q))):
            out = os.path.join(self.tmp, name.replace(".", "-"))
            r = I.run_import([self.write(name, text)], out, cells=3000)
            self.assertEqual(r["layers"]["lakes"], "imported")
            got = self.lakes_of(out)
            # the town "First" keeps its name, so the lake and the river of that name say what they are
            self.assertEqual(set(got), {"Lake First", "Broad", "Low"}, name)
            for lake, metres in (("Lake First", (44 - 18) ** 2), ("Broad", (38 - 18) ** 2), ("Low", (19.9 - 18) ** 2)):
                self.assertLess(abs(got[lake][1] - metres), 0.35 * metres + 5, (name, lake))
            area = 3000 / (600.0 * 400.0)                       # mesh cells in one square of the map
            for lake, radius in (("Lake First", 26), ("Broad", 46), ("Low", 24)):
                want = math.pi * radius ** 2 * area
                self.assertTrue(0.4 * want < len(got[lake][0]) < 2.2 * want, (name, lake, len(got[lake][0]), want))
            self.assertIn("First River", {e["name"] for e in G.load(out, "names.json")["names"] if e["kind"] == "river"})

    def test_a_folder_of_the_second_import_keeps_its_bytes(self):
        # import-2 folders were built without the lift: the low lake is lost there, and has to stay lost
        out = os.path.join(self.tmp, "l2")
        I.run_import([self.write("l2.map", save(world(self.LAKES, self.THROUGH)))], out, cells=3000)
        data = G.load(out, "import.json")
        self.assertEqual(data["version"], "import-3")
        old = os.path.join(self.tmp, "l2-old")
        I.build(dict(data, version="import-2"), old, "1.42.0")
        self.assertNotIn("Low", self.lakes_of(old))
        again = os.path.join(self.tmp, "l2-again")
        I.rebuild(old, again)
        for n in ("mesh.json", "names.json", "features.geojson"):
            with open(os.path.join(old, n), "rb") as a, open(os.path.join(again, n), "rb") as b:
                self.assertEqual(a.read(), b.read(), n)

    def test_the_level_of_a_lake(self):
        self.assertEqual(A.level({"height": 44.25}, [60, 61]), 44.25)
        self.assertAlmostEqual(A.level({}, [47, 52, 19, 18]), 46.9)         # just under the lowest dry cell beside it
        self.assertAlmostEqual(A.level({}, []), 19.9)
        q = world(tuple({k: v for k, v in s.items() if k != "height"} for s in self.LAKES))      # as older versions save them
        L = I.read_input(self.write("n.map", save(q)), {})[1]
        x, y = int(330 * L.pw / 600), int(240 * L.ph / 400)
        low = min(q["h"][c] for c in range(600) if q["h"][c] >= 20 and math.hypot(q["grid"]["points"][c][0] - 330, q["grid"]["points"][c][1] - 240) < 45)
        self.assertTrue(L.lake[y][x])
        self.assertLess(abs(math.sqrt(L.z[y][x]) + 18 - low), 3.0)

    def test_a_river_has_the_name_most_of_its_cells_carry(self):
        # the short "Aar" ends in the last dry cell of "Silver", so that cell holds both names
        q = world(streams=((5, "Silver", [(330, 290), (330, 20)]), (4, "Aar", [(345, 66), (345, 66), 5])))
        out, old = os.path.join(self.tmp, "v"), os.path.join(self.tmp, "v-old")
        I.run_import([self.write("v.map", save(q))], out, cells=1000)
        I.build(dict(G.load(out, "import.json"), version="import-2"), old, "1.42.0")
        said = {}
        for d in (out, old):
            rows = [f for f in G.load(d, "features.geojson")["features"] if f["properties"].get("kind") == "river"]
            said[d] = [f["properties"]["name"] for f in sorted(rows, key=lambda f: -len(f["geometry"]["coordinates"]))]
        self.assertEqual(said[out], ["Silver", "Aar"])
        self.assertEqual(said[old][0], "Aar")                   # what the first cell alone said

    def test_a_lake_with_a_narrow_neck_stays_one(self):
        L = I.read_input(self.write("k.map", save(self.q)), {})[1]
        wide, join = 8, I._join                                 # pixels: half a lake across
        for far, by, pieces in ((9, join, 1), (9, lambda *a: None, 2), (60, join, 0)):          # the length of the neck
            L.lake = [bytearray(L.pw) for _ in range(L.ph)]
            x0, y0 = L.pw // 2 - far // 2, L.ph // 2
            for y in range(L.ph):
                for x in range(L.pw):
                    if min(math.hypot(x - x0 + wide, y - y0), math.hypot(x - x0 - far - wide, y - y0)) < wide or y == y0 and x0 <= x <= x0 + far:
                        L.lake[y][x] = L.water[y][x] = 1
            M = I.make_mesh(1, L.w, L.h, 3000)
            with mock.patch.object(I, "_join", by):
                n = len(parts(M, [c for c, v in enumerate(I.sample(L, M)["lake"]) if v]))
            self.assertTrue(n == pieces or not pieces and n > 1, (far, n))      # a long channel is no lake: it stays apart
            for row in L.lake:
                for x in range(L.pw):
                    row[x] = 0

    def test_the_cell_export_brings_heights_lakes_and_biomes(self):
        # squares of a degree: an island of 14 by 10 with a lake of four cells, a ridge in the west and taiga in the north
        feats = []
        for j in range(16):
            for i in range(20):
                x, y = i - 10, 8 - j
                land, lake = 3 <= i < 17 and 3 <= j < 13, 9 <= i < 11 and 7 <= j < 9
                kind = "lake" if lake else "island" if land else "ocean"
                feats.append(dict(type="Feature", properties=dict(
                    id=len(feats), type=kind, height=-9 if lake or not land else 1600 if i == 4 else 144, biome=0 if lake or not land else 9 if j < 7 else 4,
                    state=0 if lake or not land else 1 if i < 10 else 2, neighbors=[]),
                    geometry=dict(type="Polygon", coordinates=[[[x, y], [x + 1, y], [x + 1, y - 1], [x, y - 1], [x, y]]])))
        out = os.path.join(self.tmp, "g")
        r = I.run_import([self.write("g.geojson", json.dumps(dict(type="FeatureCollection", features=feats)))], out, cells=2000)
        for k in ("coast", "heights", "lakes", "biomes", "borders"):
            self.assertEqual(r["layers"][k], "imported", k)
        self.assertTrue(any("read as metres" in n for n in r["notes"]))
        m, imp = G.load(out, "mesh.json"), G.load(out, "import.json")
        w, h = imp["frame"]
        at = lambda lon, lat: ((lon + 7.7) / 15.4 * w, (5.7 - lat) / 11.4 * h)      # noqa: E731  (the land with a margin of 5 percent)
        cell = lambda lon, lat: min(range(len(m["x"])), key=lambda c: math.hypot(m["x"][c] - at(lon, lat)[0], m["y"][c] - at(lon, lat)[1]))  # noqa: E731
        self.assertGreaterEqual(m["lake"][cell(0, 0)], 0)
        self.assertEqual(len({v for v in m["lake"] if v >= 0}), 1)
        self.assertLess(abs(imp["z"][cell(-5.5, 0)] - 1600), 200)
        self.assertLess(abs(imp["z"][cell(4, 0)] - 144), 5)
        self.assertLess(abs(imp["z"][cell(0, 0)] - 11.9 ** 2), 5)           # the lake lies just under its shore of 144 m
        self.assertEqual(m["biome"][cell(4, 3)], G.BIOME_ID["boreal forest"])
        self.assertEqual(m["biome"][cell(4, -3)], G.BIOME_ID["temperate grassland"])

    def test_exported_rivers_take_the_place_of_the_cells(self):
        line = [[-10 + 30 * x / 600.0, 50 - 20 * y / 400.0] for x, y in ((200, 200), (202, 260), (205, 390))]
        riv = self.write("r.geojson", json.dumps({"type": "FeatureCollection", "features": [
            {"type": "Feature", "properties": {"kind": "river", "name": "Copper"}, "geometry": {"type": "LineString", "coordinates": line}}]}))
        out = os.path.join(self.tmp, "r")
        I.run_import([self.write("d.map", save(self.q)), riv], out, cells=3000)
        imp = G.load(out, "import.json")
        self.assertEqual(len(imp["rivers"]), 1)
        self.assertLess(imp["rivers"][0][0][0], 400)
        self.assertEqual({n[2] for n in imp["names"] if n[0] == "river"}, {"Copper"})
        self.assertEqual(imp["realms"], ["Westmark", "Eastmark"])

    def test_cells_that_do_not_fit_are_left_out(self):
        L = I.read_input(self.write("e.map", save(self.q, state=self.q["state"][:-1])), {})[1]
        self.assertIsNone(L.realm)
        self.assertIsNone(L.rivers)
        self.assertTrue(any("could not be placed" in n for n in L.notes))


if __name__ == "__main__":
    unittest.main()
