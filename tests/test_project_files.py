"""Whole pictures and vector files in another projection (wishlist W9; bars from TESTS.md T-20261221-9)."""
import json
import math
import os
import random
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import mpw  # noqa: E402
import mpw_import as I  # noqa: E402
import mpw_project as J  # noqa: E402
import mpw_read as R  # noqa: E402

CONIC = "eqdc:lon0=15,lat0=50,lat1=40,lat2=60"
try:
    import numpy  # noqa: F401
    WAYS = ("numpy", "plain")
except ImportError:
    WAYS = ("plain",)


def cli(*args):
    return subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "mpw.py")] + [str(a) for a in args],
                          capture_output=True, text=True)


def noise(w, h, seed=1):
    """A picture where every pixel differs from its neighbours: the hardest case for a resampler."""
    rnd = random.Random(seed)
    return [bytearray(v for _ in range(w) for v in (rnd.randrange(256), rnd.randrange(256), rnd.randrange(256), 255))
            for _ in range(h)]


class Points(unittest.TestCase):
    def test_conic_matches_snyders_worked_example(self):
        # Snyder 1987 p. 298: parallels 29.5 and 45.5, origin 23 N 96 W, the point 35 N 75 W on a sphere of radius 1
        x, y = mpw.forward("eqdc", -75, 35, 1.0, -96, 23, 29.5, 45.5)
        self.assertAlmostEqual(x, 0.2952057, places=7)
        self.assertAlmostEqual(y, 0.2424021, places=7)

    def test_conic_comes_back(self):
        worst = 0.0
        for a, b in ((20, 60), (-20, -60), (45, 45), (-10, 50), (29.5, 45.5)):
            for lon in range(-179, 180, 17):
                for lat in range(-89, 90, 7):
                    p = mpw.forward("eqdc", lon, lat, 1.0, 12.5, 30, a, b)
                    lo, la = mpw.inverse("eqdc", p[0], p[1], 1.0, 12.5, 30, a, b)
                    worst = max(worst, abs(mpw._wrap(lo - lon)), abs(la - lat))
        self.assertLess(worst, 1e-9)

    def test_conic_keeps_distances_on_meridians_and_its_parallels(self):
        f = lambda lon, lat: mpw.forward("eqdc", lon, lat, 1.0, 0, 0, 40, 60)     # noqa: E731
        self.assertAlmostEqual(math.dist(f(30, 10), f(30, 70)), math.radians(60), places=12)
        for lat in (40, 60):
            arc = sum(math.dist(f(i / 100.0, lat), f((i + 1) / 100.0, lat)) for i in range(1000))
            self.assertAlmostEqual(arc, math.radians(10) * math.cos(math.radians(lat)), places=8)

    def test_mirrored_parallels_are_refused(self):
        with self.assertRaises(ValueError):
            mpw.forward("eqdc", 0, 0, lat1=-30, lat2=30)

    @unittest.skipIf(len(WAYS) < 2, "numpy not installed")
    def test_numpy_does_the_same_sums(self):
        import numpy as np
        rnd = random.Random(4)
        pts = [(rnd.uniform(-179.9, 179.9), rnd.uniform(-84.9, 84.9)) for _ in range(400)]
        lam, phi = (np.radians(np.array(v)) for v in zip(*pts))
        for name in mpw.PROJECTIONS:
            p = J.Proj(name).settle([-180, -90, 180, 90])
            p.lon0 = 0.0
            x, y = J.np_fwd(np, p, lam, phi)
            one = [p.fwd(a, b) for a, b in zip(lam, phi)]
            self.assertLess(max(math.hypot(u - q[0], v - q[1]) for u, v, q in zip(x, y, one)), 1e-12, name)
            lo, la = J.np_inv(np, p, x, y)
            tol = 1e-6 if name == "robinson" else 1e-9
            self.assertLess(float(np.max(np.hypot(lo - lam, la - phi))), tol, name)


class Pictures(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.pic = os.path.join(self.tmp, "a.png")
        self.rows = noise(72, 48)
        J.write_png(self.pic, 72, 48, self.rows)

    def tearDown(self):
        os.environ.pop("MAPWRIGHT_NO_NUMPY", None)
        shutil.rmtree(self.tmp, ignore_errors=True)

    def out(self, n):
        return os.path.join(self.tmp, n)

    def way(self, w):
        os.environ.pop("MAPWRIGHT_NO_NUMPY", None)
        if w == "plain":
            os.environ["MAPWRIGHT_NO_NUMPY"] = "1"

    def test_nearest_comes_back_exactly_both_ways(self):
        box = [-10, 35, 40, 70]
        for way in WAYS:
            self.way(way)
            for to in (CONIC, "eqdc", "laea", "webmercator", "mollweide", "equalearth"):
                r = J.run(self.pic, self.out("b.png"), "equirectangular", to, bounds=box, sample="nearest")
                self.assertEqual((r["kept"], r["round_trip"]["gone"], r["round_trip"]["changed"]), (1.0, 0.0, 0.0), (way, to))
                J.run(self.out("b.png"), self.out("c.png"), back=True, sample="nearest")
                self.assertEqual(J.read_rgba(self.out("c.png")), (72, 48, self.rows), (way, to))
            # and starting from the conic
            g = [(0, 0, -5, 65), (72, 0, 42, 63), (0, 48, 0, 40), (72, 48, 33, 38)]
            r = J.run(self.pic, self.out("d.png"), CONIC, "equirectangular", gcps=g, sample="nearest")
            self.assertEqual((r["round_trip"]["gone"], r["round_trip"]["changed"]), (0.0, 0.0), way)

    def test_a_whole_world_goes_to_the_conic_and_back(self):
        r = J.run(self.pic, self.out("b.png"), "equirectangular", "eqdc", sample="nearest")
        self.assertEqual(r["kept"], 1.0)
        self.assertEqual((r["round_trip"]["gone"], r["round_trip"]["changed"]), (0.0, 0.0))

    def test_recentring_a_world_keeps_its_size_and_every_pixel(self):
        J.write_png(self.pic, 72, 36, noise(72, 36))
        r = J.run(self.pic, self.out("b.png"), "equirectangular", "equirectangular", center=[90, 0], sample="nearest")
        self.assertEqual((r["width"], r["height"], r["round_trip"]["gone"], r["round_trip"]["changed"]), (72, 36, 0.0, 0.0))
        _, _, rows = J.read_rgba(self.out("b.png"))
        _, _, back = J.read_rgba(self.pic)
        self.assertEqual(bytes(rows[0][:4]), bytes(back[0][4 * 18:4 * 19]))      # 90 degrees is 18 of 72 pixels

    @unittest.skipIf(len(WAYS) < 2, "numpy not installed")
    def test_both_ways_of_working_give_the_same_picture(self):
        for sample in ("nearest", "smooth"):
            got = []
            for way in WAYS:
                self.way(way)
                J.run(self.pic, self.out(way + ".png"), "equirectangular", CONIC, bounds=[-10, 35, 40, 70], sample=sample)
                got.append(J.read_rgba(self.out(way + ".png")))
            self.assertEqual(got[0][:2], got[1][:2])
            far = max(abs(p - q) for a, b in zip(got[0][2], got[1][2]) for p, q in zip(a, b))
            self.assertLessEqual(far, 1 if sample == "smooth" else 0)

    def test_smooth_error_is_measured_and_small(self):
        r = J.run(self.pic, self.out("b.png"), "equirectangular", CONIC, bounds=[-10, 35, 40, 70])
        w, h, b = J.read_rgba(self.out("b.png"))
        J.run(self.out("b.png"), self.out("c.png"), back=True)
        _, _, c = J.read_rgba(self.out("c.png"))
        d = [abs(p - q) for x, y in zip(self.rows, c) for i, (p, q) in enumerate(zip(x, y)) if i % 4 < 3]
        self.assertAlmostEqual(sum(d) / float(len(d)), r["round_trip"]["mean"], places=6)
        self.assertEqual(max(d), r["round_trip"]["largest"])
        self.assertLess(r["round_trip"]["mean"], 8)       # on noise; a drawn map stays far below (TESTS.md)

    def test_the_new_picture_lies_where_the_formula_says(self):
        box = [-10, 35, 40, 70]
        rows = [bytearray(b"\xff" * 288) for _ in range(48)]
        rows[20][4 * 30:4 * 31] = b"\xff\x00\x00\xff"
        J.write_png(self.pic, 72, 48, rows)
        J.run(self.pic, self.out("b.png"), "equirectangular", CONIC, bounds=box, sample="nearest")
        w, h, got = J.read_rgba(self.out("b.png"))
        red = [(i, j) for j in range(h) for i in range(w) if tuple(got[j][4 * i:4 * i + 4]) == (255, 0, 0, 255)]
        lon, lat = -10 + 50 * 30.5 / 72, 70 - 35 * 20.5 / 48
        x, y = mpw.forward("eqdc", lon, lat, J.EARTH, 15, 50, 40, 60)
        a, b, c, d, e, f = R.read_world_file(R.world_file_path(self.out("b.png")))
        px, py = (x - c) / a, (y - f) / e
        self.assertIn((int(px), int(py)), red)
        self.assertLess(max(math.hypot(i + 0.5 - px, j + 0.5 - py) for i, j in red), 4)

    def test_the_cut_of_web_mercator_and_a_held_size_are_reported(self):
        r = J.run(self.pic, self.out("b.png"), "equirectangular", "webmercator", sample="nearest")
        self.assertGreater(r["round_trip"]["gone"], 0.03)
        self.assertIn("85.05", " ".join(J.say(r)))
        r = J.run(self.pic, self.out("b.png"), "equirectangular", "laea", max_mp=0.02)
        self.assertLessEqual(r["width"] * r["height"], 0.022e6)
        self.assertLess(r["kept"], 1.0)

    def test_refusals(self):
        out = self.out("x.png")
        for args, word in (((self.pic, "-o", out, "--to", "eqdc"), "--from"),
                           ((self.pic, "-o", out, "--from", "equirectangular"), "--to"),
                           ((self.pic, "-o", self.pic, "--from", "equirectangular", "--to", "eqdc"), "replace"),
                           ((self.pic, "-o", self.out("x.jpg"), "--from", "equirectangular", "--to", "eqdc"), "PNG"),
                           ((self.pic, "-o", out, "--back"), "--back needs"),
                           ((self.pic, "-o", out, "--from", "eqdc", "--bounds=0,0,9,9", "--to", "laea"), "--gcp"),
                           ((self.pic, "-o", out, "--from", "nowhere", "--to", "eqdc"), "nowhere")):
            r = cli("project", *args)
            self.assertNotEqual(r.returncode, 0, args)
            self.assertIn(word, r.stderr + r.stdout)
        self.assertFalse(os.path.exists(out))

    def test_heights_keep_sixteen_bits(self):
        src = os.path.join(HERE, "fixtures", "heights.png")
        first = I.read_grey(src)
        turned = {}
        for numpy_off in ("", "1"):
            with mock.patch.dict(os.environ, {"MAPWRIGHT_NO_NUMPY": numpy_off}):
                for sample in ("nearest", "smooth"):
                    out, back = self.out("h.png"), self.out("hb.png")
                    r = J.run(src, out, "equirectangular", "eqdc", bounds=(-10, 30, 40, 65), sample=sample)
                    self.assertTrue(r["heights"])
                    turned[numpy_off, sample] = J.read_any(out)
                    self.assertEqual(turned[numpy_off, sample][3], True)
                    J.run(out, back, back=True, sample=sample)
                    again = I.read_grey(back)
                    self.assertEqual(again[0], 16)
                    if sample == "nearest":
                        self.assertEqual(again[1], first[1])
                    else:
                        span = max(map(max, first[1])) - min(map(min, first[1]))
                        self.assertLess(r["round_trip"]["mean"], 0.01 * span)
        for sample in ("nearest", "smooth"):            # numpy changes the speed, not the heights
            a, b = turned["", sample], turned["1", sample]
            self.assertLessEqual(max(abs(256 * (p[i] - q[i]) + p[i + 1] - q[i + 1]) for p, q in zip(a[2], b[2])
                                     for i in range(0, 4 * a[0], 4)), 1)

    def test_command(self):
        r = cli("project", self.pic, "--from", "equirectangular", "--bounds=-10,35,40,70", "--to", CONIC, "-o", self.out("b.png"))
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("every source pixel kept", r.stdout)
        self.assertIn("there and back", r.stdout)
        r = cli("project", "eqdc", "-75", "35", "--lat1", "29.5", "--lat2", "45.5", "--lat0", "23", "--lon0", "-96")
        self.assertIn("x=0.2952056", r.stdout)


class Vectors(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def move(self, geoms, *args, **kw):
        a, b = os.path.join(self.tmp, "a.geojson"), os.path.join(self.tmp, "b.geojson")
        with open(a, "w", encoding="utf-8") as f:
            json.dump(mpw.fc([mpw.feat(g, {"n": i}) for i, g in enumerate(geoms)]), f)
        r = J.run(a, b, *args, **kw)
        with open(b, encoding="utf-8") as f:
            return b, r, json.load(f)

    def test_every_vertex_is_the_formula_and_comes_back(self):
        rnd = random.Random(2)
        line = [[rnd.uniform(-10, 40), rnd.uniform(35, 70), 12.0] for _ in range(300)]
        ring = [[0, 40], [30, 42], [25, 65], [2, 60], [0, 40]]
        geoms = [{"type": "LineString", "coordinates": line}, {"type": "Polygon", "coordinates": [ring]},
                 {"type": "MultiPoint", "coordinates": line[:9]}]
        for to, args in ((CONIC, (15, 50, 40, 60)), ("laea:lon0=15,lat0=50", (15, 50)), ("webmercator:lon0=0", (0,)), ("robinson:lon0=5", (5,))):
            b, r, got = self.move(geoms, "lonlat", to)
            self.assertEqual(r["cut"], 0)
            name = to.split(":")[0]
            for p, q in zip(line, got["features"][0]["geometry"]["coordinates"]):
                x, y = mpw.forward(name, p[0], p[1], J.EARTH, *args)
                self.assertLess(math.hypot(q[0] - x, q[1] - y), 1e-7)       # metres
                self.assertEqual(q[2], 12.0)
            back = os.path.join(self.tmp, "c.geojson")
            J.run(b, back, back=True)
            with open(back, encoding="utf-8") as f:
                new = json.load(f)
            self.assertNotIn("projection", new)
            tol = 5e-5 if name == "robinson" else 1e-9
            for f0, f1 in zip(geoms, new["features"]):
                self.assertEqual(f0["type"], f1["geometry"]["type"])
                for p, q in zip(mpw.iter_coords(f0), mpw.iter_coords(f1["geometry"])):
                    self.assertLess(max(abs(p[0] - q[0]), abs(p[1] - q[1])), tol)

    def test_shapes_are_cut_at_the_new_edge_and_keep_their_area(self):
        box = [[-120, 10], [-60, 10], [-60, 40], [-120, 40], [-120, 10]]
        hole = [[-100, 20], [-80, 20], [-80, 30], [-100, 30], [-100, 20]]
        _, r, got = self.move([{"type": "Polygon", "coordinates": [box, hole]},
                               {"type": "LineString", "coordinates": [[-120, 0], [-60, 30]]}], "lonlat", "equalearth:lon0=90", step=0.5)
        self.assertEqual(r["cut"], 2)
        poly, line = (f["geometry"] for f in got["features"])
        self.assertEqual((poly["type"], len(poly["coordinates"])), ("MultiPolygon", 2))
        self.assertEqual((line["type"], len(line["coordinates"])), ("MultiLineString", 2))
        edge = mpw.forward_rad("equalearth", math.pi, math.radians(15))[0] * J.EARTH
        ends = sorted(p[0] for part in line["coordinates"] for p in part if abs(abs(p[0]) - edge) < 1)
        self.assertEqual(len(ends), 2)
        self.assertLess(ends[0], 0 < ends[1])

        def area(r):
            return abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(r, r[1:]))) / 2
        got_a = sum(area(p[0]) - sum(area(h) for h in p[1:]) for p in poly["coordinates"])
        cell = lambda w, s, e, n: math.radians(e - w) * (math.sin(math.radians(n)) - math.sin(math.radians(s))) * J.EARTH ** 2   # noqa: E731
        self.assertAlmostEqual(got_a / (cell(-120, 10, -60, 40) - cell(-100, 20, -80, 30)), 1.0, places=4)

    def test_long_sides_are_reported(self):
        g = [{"type": "LineString", "coordinates": [[-10, 60], [40, 60]]}]
        _, r, _ = self.move(g, "lonlat", CONIC)
        _, s, got = self.move(g, "lonlat", CONIC, step=1)
        self.assertGreater(r["bend_km"], 100)
        self.assertLess(s["bend_km"], r["bend_km"] / 1000)
        self.assertEqual(len(got["features"][0]["geometry"]["coordinates"]), 51)


if __name__ == "__main__":
    unittest.main()
