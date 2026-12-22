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

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "scripts"))
import mpw_azgaar as A  # noqa: E402
import mpw_gen as G  # noqa: E402
import mpw_import as I  # noqa: E402

NAMES = ["Marine", "Hot desert", "Taiga", "Wetland"]
COORDS = {"latN": 50, "latS": 30, "lonW": -10, "lonE": 20}


def world():
    """An island of 600 by 400 on a jittered grid, east and west in two states, with a river to the south."""
    w, h, sp, rnd = 600.0, 400.0, 20.0, random.Random(4)
    pts = [[round((i + 0.5 + rnd.uniform(-0.4, 0.4)) * sp, 2), round((j + 0.5 + rnd.uniform(-0.4, 0.4)) * sp, 2)]
           for j in range(20) for i in range(30)]
    edge = [[x, y] for x in range(-10, 611, 20) for y in (-10, 410)] + [[x, y] for y in range(10, 400, 20) for x in (-10, 610)]
    hs = []
    for x, y in pts:
        d = math.hypot((x - 300) / 230, (y - 200) / 160)
        hs.append(5 if d > 1 else int(20 + 50 * (1 - d)))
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
    f = [2 if v else 1 for v in land]
    grid = dict(spacing=sp, cellsX=30, cellsY=20, boundary=edge, points=pts,
                features=[0, {"i": 1, "type": "ocean"}, {"i": 2, "type": "island"}])
    p = A.packed(grid, hs, t, f)
    dry = [hs[q[2]] >= 20 for q in p]
    state = [0 if not v else 1 if q[0] < 300 else 2 for q, v in zip(p, dry)]
    biome = [0 if not v else 1 if q[1] < 180 else 3 if q[1] < 220 else 2 for q, v in zip(p, dry)]
    course = []
    for y in range(200, 400, 12):
        c = min(range(len(p)), key=lambda c: math.hypot(p[c][0] - 330, p[c][1] - y))
        if c not in course:
            course.append(c)
        if not dry[c]:
            break
    return dict(grid=grid, h=hs, t=t, f=f, p=p, state=state, biome=biome, rivers=[{"i": 5, "name": "Silver", "cells": course + [-1]}],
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
    for i, k in ((7, "h"), (9, "f"), (10, "t"), (16, "biome"), (25, "state")):
        rec[i] = ",".join(map(str, q[k]))
    rec[14], rec[15], rec[32] = json.dumps(q["states"]), json.dumps(q["burgs"]), json.dumps(q["rivers"])
    return "\r\n".join(rec)


def export(q):
    cells = [dict(i=i, p=[x, y], g=g, h=q["h"][g], f=q["f"][g], state=s, biome=b)
             for i, ((x, y, g), s, b) in enumerate(zip(q["p"], q["state"], q["biome"]))]
    return json.dumps(dict(
        info=dict(version="1.163.2", description="Azgaar's Fantasy Map Generator output", mapName="Testland", width=600, height=400),
        settings=dict(distanceUnit="km", distanceScale=1, heightExponent="2"), mapCoordinates=COORDS,
        pack=dict(cells=cells, features=q["grid"]["features"], biomes=[{"i": i, "name": n} for i, n in enumerate(NAMES)],
                  burgs=q["burgs"], states=q["states"], rivers=q["rivers"]),
        grid=dict(points=q["grid"]["points"], cells=[dict(h=v) for v in q["h"]])))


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
