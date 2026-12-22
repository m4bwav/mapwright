"""Plates fitted to the land as drawn (wishlist W5, T-20261221-10)."""
import contextlib
import io
import json
import os
import shutil
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "scripts"))

import mpw  # noqa: E402
import mpw_gen as G  # noqa: E402
import mpw_geology as T  # noqa: E402
import mpw_plates as F  # noqa: E402


def read(*p):
    with open(os.path.join(*p), encoding="utf-8") as f:
        return f.read()


def area(rings):
    """Even-odd area of simple rings that do not cross: signed areas would need nesting, so sample instead."""
    n = 0
    for a in range(50):
        for b in range(50):
            x, y, odd = a * 20 + 10.3, b * 20 + 10.7, False
            for r in rings:
                for (x0, y0), (x1, y1) in zip(r, r[1:] + r[:1]):
                    if (y0 > y) != (y1 > y) and x < x0 + (y - y0) / (y1 - y0) * (x1 - x0):
                        odd = not odd
            n += odd
    return n * 400.0


class Plates(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp()
        cls.world = {}
        for s in (3, 11):
            cls.world[s] = os.path.join(cls.tmp, "w%d" % s)
            G.gen_world(s, 5000, cls.world[s], raster_px=128, version="t")

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def run_cli(self, *args):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            mpw.main(list(args))
        return out.getvalue()

    def mesh(self, s):
        return json.loads(read(self.world[s], "mesh.json"))

    def test_folder_checks_and_repeats(self):
        a, b = os.path.join(self.tmp, "a"), os.path.join(self.tmp, "b")
        for d in (a, b):
            text = self.run_cli("gen", "tectonic", "--parent", self.world[3], "--fit", "--seed", "1", "--out", d)
        self.assertIn("one plausible answer", text)
        for f in ("recipe.json", "tectonic.json", "map.svg"):
            self.assertEqual(read(a, f), read(b, f))
        self.assertNotIn("FAIL", self.run_cli("check", a))

    def test_generated_world_keeps_its_own_plates(self):
        a, b = os.path.join(self.tmp, "plain"), os.path.join(self.tmp, "nofit")
        self.run_cli("gen", "tectonic", "--parent", self.world[3], "--seed", "1", "--out", a)
        self.run_cli("gen", "tectonic", "--parent", self.world[3], "--seed", "1", "--no-fit", "--out", b)
        self.assertEqual(read(a, "map.svg"), read(b, "map.svg"))
        self.assertNotIn("fit", json.loads(read(a, "recipe.json"))["params"])     # as in folders before the fit
        with self.assertRaises(ValueError):
            T.gen_tectonic(1, b, self.world[3], plates=5)
        with self.assertRaises(ValueError):
            T.gen_tectonic(1, b, self.world[3], fit=True, plates=40)

    def test_number_of_plates(self):
        for want in (2, 5):
            f = F.fit(self.mesh(3), 1, want)
            self.assertEqual(len(f["continental"]), want)
            self.assertEqual(sorted(set(f["plate"])), list(range(want)))

    def test_ranges_are_explained(self):
        for s in (3, 11):
            m = self.mesh(s)
            why = F.explained(m, F.fit(m, 1))
            self.assertGreater(why["mountains"], why["land"] + 0.15)

    def test_types_follow_the_motion(self):
        m = self.mesh(11)
        f = F.fit(m, 1)
        for b in f["bounds"]:
            total = sum(e[2] for e in b["edges"])
            if b["type"] != "transform":
                self.assertEqual(b["type"] == "convergent", total > 0)
            if b["subducting"] is not None:
                side = b["setting"].split("-")[b["plates"].index(b["subducting"])]
                self.assertEqual(side, "ocean")

    def test_closer_to_the_truth_than_chance(self):
        """The plates a world grew from are hidden from the fit. Its closing boundaries must beat other seeds' plates."""
        m = self.mesh(11)
        nx = m["nx"]
        conv = [e[0] for b in F.fit(m, 1)["bounds"] if b["type"] == "convergent" for e in b["edges"]]

        def closing(seed):
            _, _, plate, kind, _ = G.plate_uplift(seed, m["x"], m["y"], 12)
            return [c for c in range(len(plate)) if kind[c] == 1 and any(
                o < len(plate) and plate[o] != plate[c] for o in ([c + 1] if c % nx < nx - 1 else []) + [c + nx])]

        def near(a, b):
            return sum(any((m["x"][c] - m["x"][d]) ** 2 + (m["y"][c] - m["y"][d]) ** 2 <= 3600 for d in b) for c in a) / len(a)
        true = closing(11)
        chance = [near(closing(k), true) for k in range(100, 104)]
        self.assertGreater(near(conv, true), sum(chance) / 4 + 0.1)

    def test_land_that_runs_off_the_map(self):
        nx = 10
        m = dict(nx=nx, ny=nx, sp=100.0, gx0=0, gy0=0)
        cell = lambda want: [not want(i * 100 + 50, j * 100 + 50) for j in range(nx) for i in range(nx)]      # noqa: E731
        cases = [
            ("left half", [[(500, 0), (500, 1000)]], lambda x, y: x < 500, 500000),
            ("right half", [[(500, 0), (500, 1000)]], lambda x, y: x > 500, 500000),
            ("a band", [[(0, 300), (1000, 300)], [(1000, 700), (0, 700)]], lambda x, y: 300 < y < 700, 400000),
            ("two corners", [[(300, 0), (0, 300)], [(1000, 700), (700, 1000)]], lambda x, y: x + y < 300 or x + y > 1700, 90000),
            ("all but a sea", [[(300, 300), (700, 300), (700, 700), (300, 700), (300, 300)]],
             lambda x, y: not (300 < x < 700 and 300 < y < 700), 840000),
            ("an island", [[(300, 300), (700, 300), (700, 700), (300, 700), (300, 300)]],
             lambda x, y: 300 < x < 700 and 300 < y < 700, 160000)]
        for name, coast, want, size in cases:
            m["ocean"] = cell(want)
            self.assertAlmostEqual(area(F.land_rings(coast, m)), size, delta=12000, msg=name)

    def test_map_without_high_ground(self):
        m = self.mesh(3)
        m["h"] = [min(h, 0.01) for h in m["h"]]
        f = F.fit(m, 1)
        self.assertGreaterEqual(len(f["continental"]), 2)
        f["belt"] = [0.0] * len(f["belt"])
        self.assertIsNone(F.explained(m, f)["mountains"])


if __name__ == "__main__":
    unittest.main()
