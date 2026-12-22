"""A numbered hex grid over any map (wishlist W10; bars from TESTS.md T-20261221-7)."""
import csv
import math
import os
import random
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import mpw  # noqa: E402
import mpw_gen as G  # noqa: E402
import mpw_hexcrawl as C  # noqa: E402
import mpw_hexes as X  # noqa: E402
import mpw_read as R  # noqa: E402


def cli(*args):
    return subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "mpw.py")] + [str(a) for a in args],
                          capture_output=True, text=True)


def numbers(svg):
    """{hex number: (x, y) of its text} read back from a drawing."""
    part = svg[svg.index('class="hex-numbers"'):]
    part = part[:part.index("</g>")]
    return {t: (float(x), float(y)) for x, y, t in re.findall(r'<text x="([\d.-]+)" y="([\d.-]+)">(\d{4})</text>', part)}


class Geometry(unittest.TestCase):
    def grids(self):
        for point in (False, True):
            yield X.HexGrid(1000.0, 700.0, 60.0, point=point)
            yield X.HexGrid(1000.0, 700.0, 25.0, sx=2.0, sy=3.1, point=point, origin=(333.0, 90.0))

    def test_neighbours_lie_the_stated_size_apart(self):
        for g in self.grids():
            for c, q in g.cells()[::7]:
                x, y = g.middle(c, q)
                n = 0
                for a in range(c - 2, c + 3):
                    for b in range(q - 2, q + 3):
                        u, v = g.middle(a, b)
                        d = math.hypot((u - x) / g.sx, (v - y) / g.sy)
                        n += (a, b) != (c, q) and abs(d - g.size) < 1e-9 * g.size
                        self.assertTrue((a, b) == (c, q) or d > g.size * (1 - 1e-9))
                self.assertEqual(n, 6)

    def test_every_point_lies_in_the_hex_it_is_given(self):
        rnd = random.Random(5)
        for g in self.grids():
            for _ in range(2000):
                p = rnd.uniform(0, g.w), rnd.uniform(0, g.h)
                k = g.corners(*g.at(*p))
                turn = [(b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0]) for a, b in zip(k, k[1:] + k[:1])]
                self.assertTrue(min(turn) > -1e-6)

    def test_layout_and_numbers_are_those_of_gen_hexcrawl(self):
        g = X.HexGrid(1000.0, 1000.0, 80.0)
        for c, q in g.cells():
            self.assertEqual(X.number(c, q), C.hex_id(c, q))
            near = {t for t in g.cells() if t != (c, q)
                    and math.dist(g.middle(*t), g.middle(c, q)) < 80.0 * 1.01}
            self.assertEqual(near, set(C.neighbours(c, q, g.cols, g.rows)) & set(g.cells()))

    def test_number_read_back_from_the_drawing(self):
        for g in self.grids():
            lines, named = X.svg(g)
            self.assertTrue(named)
            got = numbers("\n".join(lines))
            self.assertEqual(sorted(got), sorted(X.number(*t) for t in g.cells()))
            for t, (x, y) in got.items():
                self.assertEqual(X.number(*g.at(x, y)), t)

    def test_each_side_is_drawn_once(self):
        g = X.HexGrid(1000.0, 1000.0, 100.0)
        d = re.search(r'<path d="([^"]+)"', "\n".join(X.svg(g)[0])).group(1)
        mids = [((float(a) + float(c)) / 2, (float(b) + float(e)) / 2)
                for a, b, c, e in re.findall(r"M([\d.-]+) ([\d.-]+)L([\d.-]+) ([\d.-]+)", d)]
        for i, p in enumerate(mids):
            self.assertTrue(all(math.dist(p, q) > 10 for q in mids[i + 1:]))
        want = 0            # a side is there wherever two hexes meet on the map
        for c, q in g.cells():
            k = g.corners(c, q)
            for a, b in zip(k, k[1:] + k[:1]):
                m = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
                self.assertTrue(any(math.dist(m, p) < 0.2 for p in mids) or not (0 <= m[0] <= 1000 and 0 <= m[1] <= 1000))
                want += 1
        self.assertLess(len(mids), want)

    def test_refusals(self):
        for bad in ("10", "km", "0km", "-3km", "10 leagues"):
            with self.assertRaises(ValueError):
                X.parse_size(bad)
        with self.assertRaisesRegex(ValueError, "larger"):
            X.HexGrid(1000.0, 1000.0, 5.0)
        with self.assertRaisesRegex(ValueError, "larger"):
            X.HexGrid(1000.0, 1000.0, 0.01)
        with self.assertRaisesRegex(ValueError, "not one"):
            X.HexGrid(100.0, 100.0, 500.0)


class OnMaps(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp(prefix="mpw-hex-")
        cls.png = os.path.join(cls.tmp, "map.png")
        with open(cls.png, "wb") as f:
            f.write(R.png_rgb_bytes(800, 400, [bytearray(b"\xe0\xd8\xb0" * 800) for _ in range(400)]))

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def path(self, n):
        return os.path.join(self.tmp, n)

    def table(self, n):
        with open(self.path(n), encoding="utf-8") as f:
            return {r["hex"]: r for r in csv.DictReader(f)}

    def test_picture_with_a_stated_width(self):
        r = cli("render", self.png, "--hexes", "10km", "--km", "200", "--hex-table", self.path("a.csv"), "-o", self.path("a.svg"))
        self.assertEqual(r.returncode, 0, r.stderr)
        t = self.table("a.csv")
        at = lambda k: (float(t[k]["px"]), float(t[k]["py"]))       # noqa: E731
        self.assertAlmostEqual(math.dist(at("0505"), at("0506")), 40.0, delta=0.11)        # 800 px are 200 km
        self.assertAlmostEqual(math.dist(at("0505"), at("0605")), 40.0, delta=0.11)
        with open(self.path("a.svg"), encoding="utf-8") as f:
            svg = f.read()
        self.assertIn("1 hex = 10 km", svg)
        self.assertEqual(sorted(numbers(svg)), sorted(t))

    def test_picture_in_degrees_by_geodesic(self):
        gcp = ["--gcp", "0,0,-10,60", "--gcp", "800,0,30,60", "--gcp", "0,400,-10,40", "--gcp", "800,400,30,40"]
        r = cli("render", self.png, "--hexes", "50mi", *gcp, "--hex-table", self.path("g.csv"), "-o", self.path("g.svg"))
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("true to size at latitude 50.0", r.stdout)
        t = self.table("g.csv")
        mid = min((k for k in t if 6 < int(k[:2]) < 20), key=lambda k: abs(float(t[k]["y"]) - 50))
        c, q = C.parse_hex(mid)
        for a, b in C.neighbours(c, q, 99, 99):
            o = t[X.number(a, b)]
            d = mpw.geodesic_inverse(float(t[mid]["y"]), float(t[mid]["x"]), float(o["y"]), float(o["x"]))["distance_m"]
            self.assertLess(abs(d / 80467.2 - 1), 0.005, (mid, a, b, d))

    def test_size_in_px_needs_no_scale_and_km_does(self):
        r = cli("render", self.png, "--hexes", "50px", "--hex-origin", "100,100", "--hex-table", self.path("p.csv"),
                "-o", self.path("p.svg"))
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual((self.table("p.csv")["0101"]["px"], self.table("p.csv")["0101"]["py"]), ("100.0", "100.0"))
        with open(self.path("p.svg"), encoding="utf-8") as f:
            self.assertNotIn("hex-scale", f.read())
        r = cli("render", self.png, "--hexes", "10km", "-o", self.path("q.svg"))
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("--km", r.stderr)

    def test_world_table_and_labels_on_top(self):
        d = self.path("w")
        G.gen_world(4, 3000, d)
        plain, hexed = self.path("w0.svg"), self.path("w1.svg")
        self.assertEqual(cli("render", d, "-o", plain).returncode, 0)
        r = cli("render", d, "--hexes", "50km", "--hex-table", self.path("w.csv"), "-o", hexed)
        self.assertEqual(r.returncode, 0, r.stderr)
        with open(plain, encoding="utf-8") as f, open(hexed, encoding="utf-8") as g:
            a, b = f.read(), g.read()
        i, j = b.index('<g class="hexes"'), b.index('<g class="labels"')
        self.assertLess(i, j)
        self.assertEqual(b[:i] + b[j:], a)              # the map itself does not change
        t = self.table("w.csv")
        self.assertAlmostEqual(math.dist((float(t["0505"]["x"]), float(t["0505"]["y"])),
                                         (float(t["0506"]["x"]), float(t["0506"]["y"]))), 50.0, delta=0.02)
        feats = [f for f in G.load(d, "features.geojson")["features"] if f["properties"]["kind"] == "settlement"]
        listed = [n for r in t.values() for n in r["places"].split("; ") if n]
        self.assertGreater(len(listed), 0.9 * len(feats))
        for f in feats:
            x, y = f["geometry"]["coordinates"][0] / 1000.0, 1000.0 - f["geometry"]["coordinates"][1] / 1000.0
            for r in t.values():
                if f["properties"]["name"] in r["places"].split("; "):
                    self.assertLess(math.dist((x, y), (float(r["x"]), float(r["y"]))), 50 / math.sqrt(3) + 0.1)

    def test_other_folders_are_refused(self):
        d = self.path("dun")
        self.assertEqual(cli("gen", "dungeon", "--seed", "3", "--out", d).returncode, 0)
        r = cli("render", d, "--hexes", "10m", "-o", self.path("d.svg"))
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("not a dungeon", r.stderr)


if __name__ == "__main__":
    unittest.main()
