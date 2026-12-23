"""Tests for `import`: maps made elsewhere become world recipes that keep their coast, rivers and names."""
import contextlib
import io
import json
import math
import os
import shutil
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "scripts"))
import mpw  # noqa: E402
import mpw_gen as G  # noqa: E402
import mpw_import as I  # noqa: E402
import mpw_read as R  # noqa: E402

CELLS = 6000


def run(*args):
    out, err = io.StringIO(), io.StringIO()
    code = 0
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        try:
            mpw.main(list(args))
        except SystemExit as e:
            code = e.code or 0
    return code, out.getvalue() + err.getvalue()


def picture(d, path, px=700):
    """The world as a flat colour picture: shaded biomes, a dark coast line, rivers two pixels wide, marks at sea."""
    m = G.load(d, "mesh.json")
    ext = G.load(d, "recipe.json")["extent"]
    Z, B, p = G.raster(dict(X=m["x"], Y=m["y"], tris=G._tris(m)), m["h"], m["biome"], *ext, px)
    rows, h = G.shaded_rgb(Z, B, p), len(Z)

    def dot(x, y, c):
        if 0 <= x < px and 0 <= y < h:
            rows[y][3 * x:3 * x + 3] = bytes(c)
    for y in range(1, h - 1):
        for x in range(1, px - 1):
            if Z[y][x] >= 0 and min(Z[y][x - 1], Z[y][x + 1], Z[y - 1][x], Z[y + 1][x]) < 0:
                dot(x, y, (30, 40, 45))
    for c, r in enumerate(m["rcv"]):
        if m["river"][c] and r >= 0:
            for i in range(41):
                t = i / 40.0
                x = int((m["x"][c] * (1 - t) + m["x"][r] * t) / p)
                y = int((m["y"][c] * (1 - t) + m["y"][r] * t) / p)
                if Z[min(h - 1, y)][min(px - 1, x)] >= 0:
                    for a, b in ((0, 0), (1, 0), (0, 1), (1, 1)):
                        dot(x + a, y + b, (47, 111, 168))
    for k in range(8):
        for s in range(10):
            dot(20 + k * 8, 30 + s, (20, 20, 20))
    with open(path, "wb") as f:
        f.write(R.png_rgb_bytes(px, h, rows))


def agreement(a, b):
    """(land and sea share, share of a's river cells near b's rivers, the reverse), near = 1.5 spacings."""
    A, B = G.load(a, "mesh.json"), G.load(b, "mesh.json")
    sp = max(A["sp"], B["sp"])
    ga = G.Grid(A["x"], A["y"], A["sp"])
    same = n = 0
    for x, y, o in zip(B["x"], B["y"], B["ocean"]):
        if max(x, y) <= G.WORLD - A["sp"]:       # the generated mesh stops one spacing short
            n += 1
            same += A["ocean"][ga.near(x, y, 1)[0][1]] == o

    def pts(M, lakes):
        return [(M["x"][c], M["y"][c]) for c in range(len(M["x"]))
                if (M["river"][c] and not M["ocean"][c] and (lakes or M["lake"][c] < 0)) or (lakes and M["lake"][c] >= 0)]

    def cover(P, Q):
        g = G.Grid([q[0] for q in Q], [q[1] for q in Q], sp)
        hits = [g.near(x, y, 1, 3) for x, y in P]
        return sum(1 for k in hits if k and math.sqrt(k[0][0]) <= 1.5 * sp) / float(max(1, len(P)))
    return same / float(n), cover(pts(A, False), pts(B, True)), cover(pts(B, False), pts(A, True))


def names(d, kind):
    return {e["name"] for e in G.load(d, "names.json")["names"] if e["kind"] == kind}


class Base(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp(prefix="mpw-imp-")

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def path(self, name):
        return os.path.join(self.tmp, name)

    def write(self, name, obj):
        with open(self.path(name), "w", encoding="utf-8", newline="") as f:
            f.write(obj if isinstance(obj, str) else json.dumps(obj))
        return self.path(name)

    def bars(self, d, determinism=True):
        for b in G.check(d, determinism=determinism):
            self.assertTrue(b[2], "%s bar %d %s: %s" % (os.path.basename(d), b[0], b[1], b[3]))


class RoundTrip(Base):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.worlds = {}
        for s in (4, 7):
            d = os.path.join(cls.tmp, "w%d" % s)
            G.gen_world(s, CELLS, d)
            cls.worlds[s] = d

    def trip(self, how, back, forth=0.95):
        for s, w in self.worlds.items():
            f = [os.path.join(w, "heights.png"), os.path.join(w, "features.geojson")]
            if how == "geojson":
                f = f[1:]
            elif how == "picture":
                f = [self.path("p%d.png" % s)]
                picture(w, f[0])
            out = self.path("%s%d" % (how, s))
            r = I.run_import(f, out, cells=CELLS)
            sea, there, again = agreement(w, out)
            self.assertGreaterEqual(sea, 0.97, (how, s))
            self.assertGreaterEqual(there, forth, (how, s))
            self.assertGreaterEqual(again, back, (how, s))
            self.bars(out)
            yield s, w, out, r

    def test_heights_and_features(self):
        for s, w, out, r in self.trip("heights", 0.90):
            self.assertEqual(r["layers"]["heights"], "imported")
            A, B = G.load(w, "mesh.json"), G.load(out, "mesh.json")
            ga = G.Grid(A["x"], A["y"], A["sp"])
            err = sorted(abs(h - A["h"][ga.near(x, y, 1)[0][1]]) * G.ELEV_LAND for x, y, h, o in zip(
                B["x"], B["y"], B["h"], B["ocean"]) if not o)
            self.assertLess(err[len(err) // 2], 150, s)

    def test_geojson(self):
        for s, w, out, r in self.trip("geojson", 0.85):
            self.assertEqual(r["layers"]["heights"], "estimated")
            for kind, share in (("settlement", 0.95), ("river", 0.8), ("lake", 0.7), ("land", 0.7)):
                a, b = names(w, kind), names(out, kind)
                if kind == "lake":           # a generated lake of a few cells is exported without an outline
                    a = {f["properties"]["name"] for f in G.load(w, "features.geojson")["features"]
                         if f["properties"]["kind"] == "lake" and f["geometry"]["coordinates"]}
                self.assertGreaterEqual(len(a & b), share * len(a), (s, kind))

    def test_picture(self):
        for s, w, out, r in self.trip("picture", 0.75, 0.90):
            self.assertEqual(r["layers"]["rivers"], "imported")

    def test_everything_downstream_runs(self):
        w = self.path("down")
        I.run_import([os.path.join(self.worlds[4], "features.geojson")], w, cells=CELLS)
        for args in (["gen", "region", "--parent", w, "--out", self.path("reg")],
                     ["gen", "tectonic", "--parent", w, "--seed", "1", "--out", self.path("tec")],
                     ["gen", "realms", "--parent", w, "--seed", "1", "--out", self.path("rea")],
                     ["render", w, "--style", "fantasy", "-o", self.path("r.svg")],
                     ["render", w, "--style", "koppen", "-o", self.path("k.svg")],
                     ["travel", w, "--from", "300,300", "--out", self.path("trv")],
                     ["path", w, "--from", "300,300", "--to", "480,480", "--out", self.path("pth")]):
            code, text = run(*args)
            self.assertEqual(code, 0, (args[:2], text))
        for d in ("reg", "tec", "rea"):
            code, text = run("check", self.path(d))
            self.assertEqual(code, 0, text)
        code, text = run("names", w, "--style", "isle")
        self.assertEqual(code, 0, text)
        self.bars(w)
        self.assertNotEqual(run("sheet", w, "--seeds", "1,2", "-o", self.path("s.svg"))[0], 0)


def square(x0, y0, x1, y1):
    return [[x0, y0], [x1, y0], [x1, y1], [x0, y1], [x0, y0]]


def feature(shape, coords, **props):
    return {"type": "Feature", "properties": props, "geometry": {"type": shape, "coordinates": coords}}


class Shapes(Base):
    def test_wide_map_in_degrees_with_land_on_the_edge(self):
        """Land runs off the west edge, a river leaves there, and the latitude comes from the coordinates."""
        p = self.write("wide.geojson", {"type": "FeatureCollection", "features": [
            feature("Polygon", [square(-10, 41, 18, 49)], name="Mainland"),
            feature("Polygon", [square(-2, 44, 1, 46)], natural="water", name="Mirror Lake"),
            feature("LineString", [[8, 45], [4, 45], [0, 45], [-5, 45.2], [-10, 45]], waterway="river", name="Long Run"),
            feature("Point", [5, 47], place="town", name="Hill & Dale", population=9000)]})
        out = self.path("wide")
        r = I.run_import([p], out, cells=3000, bbox=(-10, 40, 20, 50))
        self.assertEqual(r["layers"]["latitude"], "imported")
        rc, m = G.load(out, "recipe.json"), G.load(out, "mesh.json")
        w, h = rc["extent"][2:]
        self.assertAlmostEqual(w / h, 3 * math.cos(math.radians(45)), places=3)
        lat = [G.lat_of(y, rc["params"]["lat_top"], rc["params"]["lat_bottom"]) for y in (0, h)]
        self.assertAlmostEqual(lat[0], 50, places=6)
        self.assertAlmostEqual(lat[1], 40, places=4)
        self.assertEqual((min(m["x"]), min(m["y"]), max(m["x"])), (0, 0, 1000))
        self.assertAlmostEqual(max(m["y"]), h, places=5)
        self.assertEqual(max(m["lake"]), 0)
        west = [c for c in m["outlets"] if m["x"][c] == 0 and m["river"][c]]
        self.assertEqual(len(west), 1)
        self.assertLess(abs(m["y"][west[0]] - h / 2), 2 * m["sp"])
        for kind, name in (("lake", "Mirror Lake"), ("river", "Long Run"), ("settlement", "Hill & Dale")):
            self.assertIn(name, names(out, kind))
        self.bars(out)
        code, text = run("render", out, "-o", self.path("wide.svg"))
        self.assertEqual(code, 0, text)
        with self.assertRaises(ValueError):
            G.gen_region(out, (0, 400, 250, 650), 3000, self.path("off"))

    def test_heightmap_needs_a_sea_level(self):
        rows = [[max(0, int(200 - 4 * math.hypot(x - 30, y - 20))) for x in range(60)] for y in range(40)]
        p = self.path("dem.png")
        with open(p, "wb") as f:
            f.write(G.png_bytes(60, 40, rows, 16, 0))
        with self.assertRaisesRegex(ValueError, "--sea-value"):
            I.run_import([p], self.path("dem"), cells=1500)
        r = I.run_import([p], self.path("dem"), cells=1500, sea_value=120, high_m=2000)
        self.assertEqual(r["layers"]["coast"], "imported")
        m = G.load(self.path("dem"), "mesh.json")
        self.assertAlmostEqual(max(m["h"]) * G.ELEV_LAND, 2000, delta=150)
        self.assertEqual(max(m["ocean"][c] for c in range(len(m["x"])) if math.hypot(m["x"][c] - 500, m["y"][c] - 333)
                             < 250), 0)
        self.bars(self.path("dem"))

    def test_rows_that_are_a_tie(self):
        """120 by 130 pixels at 1,000 cells come to 32.5 rows, and the frame as import.json rounds it tips that the other way."""
        exact, kept = (1000.0 * 120 / 130, 1000.0), (round(1000.0 * 120 / 130, 6), 1000.0)
        self.assertNotEqual(I.mesh_shape(*exact, 1000)[:2], I.mesh_shape(*kept, 1000)[:2])
        p = self.path("tie.png")
        with open(p, "wb") as f:
            f.write(G.png_bytes(120, 130, [[200 if math.hypot(x - 60, y - 65) < 40 else 0 for x in range(120)] for y in range(130)], 16, 0))
        I.run_import([p], self.path("tie"), cells=1000, sea_value=100, high_m=2000)
        self.assertEqual(len(G.load(self.path("tie"), "mesh.json")["x"]), math.prod(I.mesh_shape(*kept, 1000)[:2]))
        self.bars(self.path("tie"))

    def test_ignored_box_takes_the_side_around_it(self):
        """A legend drawn over the sea is land to the colour rule until its box is ignored."""
        rows = [bytearray(bytes((150, 195, 225)) * 200) for _ in range(150)]
        for y in range(40, 110):
            rows[y][3 * 70:3 * 150] = bytes((200, 205, 140)) * 80
        for y in range(100, 150):
            rows[y][0:3 * 50] = bytes((245, 240, 225)) * 50
        p = self.path("legend.png")
        with open(p, "wb") as f:
            f.write(R.png_rgb_bytes(200, 150, rows))

        def corner(d):
            m = G.load(d, "mesh.json")
            return sum(1 for x, y, o in zip(m["x"], m["y"], m["ocean"]) if x < 230 and y > 520 and not o)
        I.run_import([p], self.path("lg1"), cells=1500)
        self.assertGreater(corner(self.path("lg1")), 50)
        code, text = run("import", p, "--ignore", "0,98,52,150", "--cells", "1500", "--out", self.path("lg2"))
        self.assertEqual(code, 0, text)
        self.assertEqual(corner(self.path("lg2")), 0)
        self.bars(self.path("lg2"))
        with self.assertRaisesRegex(ValueError, "outside"):
            I.run_import([p], self.path("lg3"), cells=1500, ignore=[(0, 0, 900, 10)])

    def test_refusals(self):
        line = self.write("line.geojson", {"type": "FeatureCollection", "features": [
            feature("LineString", [[0, 0], [5, 5], [9, 1]], kind="coast")]})
        with self.assertRaisesRegex(ValueError, "does not close"):
            I.run_import([line], self.path("x"), cells=1000)
        grey = self.path("grey.png")
        with open(grey, "wb") as f:
            f.write(R.png_rgb_bytes(50, 50, [bytearray([150] * 150) for _ in range(50)]))
        with self.assertRaisesRegex(ValueError, "--sea-colour"):
            I.run_import([grey], self.path("x"), cells=1000)
        self.assertNotEqual(run("import", self.write("a.txt", "no"), "--out", self.path("x"))[0], 0)
        with self.assertRaisesRegex(ValueError, "not an Azgaar"):
            I.run_import([self.write("bad.map", "1|2\r\n3")], self.path("x"), cells=1000)


def azgaar(rivers=True, modern=False):
    """A small save in the record order of the generator's save.ts: an island, a lake, a river, two towns."""
    w, h, sp = 600.0, 400.0, 20.0
    pts, hs, fid = [], [], []
    for j in range(20):
        for i in range(30):
            x, y = (i + 0.5) * sp, (j + 0.5) * sp
            d = math.hypot((x - 300) / 230, (y - 200) / 160)
            lake = math.hypot(x - 340, y - 200) < 35
            v = 15 if lake else 5 if d > 1 else int(20 + 50 * (1 - d))
            pts.append([x, y])
            hs.append(v)
            fid.append(3 if lake else 1 if d > 1 else 2)
    rec = [""] * 40
    rec[0] = "1.%d.0|text|2026-1-1|7|600|400|1" % (154 if modern else 112)
    coords = {"latN": 50, "latS": 30, "lonW": -10, "lonE": 20}
    if modern:
        rec[1] = json.dumps({"units": {"height": {"exponent": 2}, "distance": {"unit": "mi", "scale": 2}}, "geography": {"coordinates": coords},
                             "lore": {"name": "Testland"}})
    else:
        rec[1] = "|".join(["km", "1", "square", "m", "2"] + [""] * 15 + ["Testland"])
        rec[2] = json.dumps(coords)
    path = '<path id="river5" d="M340,240C340,250,342,270,340,290L340,400L344,400L346,290C346,270,344,250,344,240"/>'
    rec[5] = '<svg><g id="rivers" fill="#000">%s</g></svg>' % path if rivers else '<svg><g id="rivers" fill="#000"/></svg>'
    rec[6] = json.dumps({"spacing": sp, "cellsX": 30, "cellsY": 20, "points": pts, "features": [
        0, {"i": 1, "type": "ocean"}, {"i": 2, "type": "island"}, {"i": 3, "type": "lake"}]})
    rec[7] = ",".join(map(str, hs))
    rec[9] = ",".join(map(str, fid))
    rec[15] = json.dumps([0, {"i": 1, "x": 250, "y": 200, "name": "First", "capital": 1, "population": 2},
                          {"i": 2, "x": 200, "y": 180, "name": "Second", "population": 9},
                          {"i": 3, "x": 210, "y": 220, "name": "Gone", "removed": True}])
    rec[32] = json.dumps([{"i": 5, "name": "Silver"}])
    return "\r\n".join(rec)


class Lettering(unittest.TestCase):
    SEA, LAND, WHITE, INK = (120, 170, 215), (225, 215, 170), (252, 252, 252), (20, 20, 20)

    def read(self, boxes, w=600, h=400, ground=None):
        rows = [bytearray(bytes(ground or self.SEA) * w) for _ in range(h)]
        for x0, y0, x1, y1, c in boxes:
            for y in range(y0, y1):
                rows[y][3 * x0:3 * x1] = bytes(c) * (x1 - x0)
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "p.png")
            with open(path, "wb") as f:
                f.write(R.png_rgb_bytes(w, h, rows))
            L, _ = I.read_picture(path, {"find_mountains": False})
        return L

    def test_rims_of_letters_are_not_islands(self):
        fringe = (190, 150, 110)
        letters = []
        for x in (400, 416, 432, 448):          # a stroke, its smoothed edge in another colour, and a white rim
            letters += [(x - 2, 62, x + 6, 94, self.WHITE), (x - 1, 63, x + 5, 93, fringe), (x, 64, x + 4, 92, self.INK)]
        land = [(60, 60, 300, 340, self.LAND), (360, 200, 560, 340, self.WHITE)]
        on_land = [(a - 250, b + 60, c - 250, d + 60, e if e != fringe else (90, 120, 180)) for a, b, c, d, e in letters]
        L = self.read(land + letters + on_land)
        want = self.read(land)
        self.assertEqual(sum(v == 0 for r in want.water for v in r), 240 * 280 + 200 * 140)       # a white country stays land
        self.assertEqual([bytes(r) for r in L.water], [bytes(r) for r in want.water])

    def test_frame_and_margin(self):
        land = (200, 120, 400, 280, self.LAND)
        for wide, line in ((1, 0), (20, 3)):
            sea = [(wide, wide, 600 - wide, 400 - wide, self.INK), (wide + line, wide + line, 600 - wide - line, 400 - wide - line, self.SEA)]
            L = self.read(sea + [land], ground=self.WHITE)
            self.assertEqual(sum(v == 0 for r in L.water for v in r), 200 * 160)
            self.assertEqual(any("frame or margin" in n for n in L.notes), wide > 2)
        shore = [(20 + abs(y - 200) // 4, y, 580, y + 1, self.SEA) for y in range(20, 380)]       # land to every edge is no frame
        L = self.read(shore, ground=self.LAND)
        self.assertEqual((L.water[200][5], L.water[5][300]), (0, 0))


class Azgaar(Base):
    def test_both_settings_formats(self):
        for modern in (False, True):
            out = self.path("az%d" % modern)
            r = I.run_import([self.write("a%d.map" % modern, azgaar(modern=modern))], out, cells=3000)
            rc = G.load(out, "recipe.json")
            self.assertEqual(rc["title"], "Testland")
            self.assertEqual(rc["params"]["lat_top"], 50)
            self.assertEqual({k for k, v in r["layers"].items() if v == "imported"},
                             {"coast", "heights", "lakes", "rivers", "names", "settlements", "latitude", "scale"})
            self.assertAlmostEqual(r["km"], 600 * 2 * 1.609344 if modern else 600, places=1)
            self.assertEqual(names(out, "settlement"), {"First", "Second"})
            self.assertEqual(names(out, "river"), {"Silver"})
            sets = [f["properties"] for f in G.load(out, "features.geojson")["features"]
                    if f["properties"]["kind"] == "settlement"]
            self.assertEqual([s["name"] for s in sets if s["rank"] == "city"], ["First"])
            self.assertEqual(r["lakes"], 1)
            self.bars(out)

    def test_save_without_a_river_layer_says_so(self):
        r = I.run_import([self.write("dry.map", azgaar(rivers=False))], self.path("dry"), cells=3000)
        self.assertEqual(r["layers"]["rivers"], "computed")
        self.assertTrue(any("no drawn river layer" in n for n in r["notes"]))
        self.bars(self.path("dry"))

    def test_exported_rivers_join_the_save(self):
        """The generator exports rivers in degrees over the save's own coordinates."""
        line = [[-10 + 30 * x / 600.0, 50 - 20 * y / 400.0] for x, y in ((340, 240), (342, 290), (345, 400))]
        riv = self.write("rivers.geojson", {"type": "FeatureCollection", "features": [
            feature("LineString", line, id=5, discharge=9, name="Silver", type="Fork")]})
        out = self.path("both")
        r = I.run_import([self.write("dry2.map", azgaar(rivers=False)), riv], out, cells=3000)
        self.assertEqual(r["layers"]["rivers"], "imported")
        self.assertEqual(names(out, "river"), {"Silver"})
        m = G.load(out, "mesh.json")
        xs = [m["x"][c] for c in range(len(m["x"])) if m["river"][c] and not m["ocean"][c] and m["lake"][c] < 0]
        self.assertTrue(xs and all(abs(x - 343 / 0.6) < 3 * m["sp"] for x in xs))
        self.bars(out)


class Skeleton(unittest.TestCase):
    def test_slanting_line_stays_in_one_piece(self):
        """A two-pixel line at a slant used to break at every stair corner."""
        mask = [bytearray(80) for _ in range(50)]
        for i in range(700):
            x, y = 5 + i / 10.0, 5 + i / 20.0
            for a, b in ((0, 0), (1, 0), (0, 1), (1, 1)):
                mask[int(y) + b][int(x) + a] = 1
        lines = R.skeleton_lines(R.thin(mask), 1.0, 6)
        self.assertEqual(len(lines), 1)
        got = sum(math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(lines[0], lines[0][1:]))
        self.assertGreater(got, 70)


if __name__ == "__main__":
    unittest.main()
