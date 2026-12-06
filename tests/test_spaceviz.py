"""Tests for the drawn look of space maps: system views, belts, sector chart, deck plan, planet clouds and globe."""
import os
import shutil
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "scripts"))

import mpw_space as S  # noqa: E402
import mpw_spaceviz as V  # noqa: E402


class VizBase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="mpw-viz-")

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def d(self, name):
        return os.path.join(self.tmp, name)


class TestSystemViews(VizBase):
    def test_three_views_and_bad_view(self):
        out = self.d("sys")
        S.gen_system(4, out)
        for view, word in (("schematic", "LOGARITHMIC DISTANCE"), ("scale", "to scale"), ("log", "LOGARITHMIC RADIUS")):
            svg = S.render_svg(out, view)
            self.assertIn(word, svg, view)
            self.assertIn('class="table"', svg, view)
            self.assertEqual(svg, S.render_svg(out, view), "render is byte-stable")
        with self.assertRaises(ValueError):
            S.render_svg(out, "globe")

    def test_scale_view_inset_when_crowded(self):
        out = self.d("sys")
        S.gen_system(4, out)      # inner planets under 4 AU, ice giant near 29 AU
        self.assertIn("INNER SYSTEM", S.render_svg(out, "scale"))


class TestBelts(VizBase):
    def test_belts_clear_of_neighbours(self):
        out = self.d("b")
        found = 0
        for seed in range(1, 31):
            S.gen_system(seed, out)
            s = S.P.load(out, "system.json")
            B = s["bodies"]
            for bt in s.get("belts", []):
                found += 1
                inner = [b for b in B if b["a_au"] < bt["inner_au"]][-1]
                outer = [b for b in B if b["a_au"] > bt["outer_au"]][0]
                self.assertIn(outer["kind"], ("gas", "ice-giant"))
                self.assertGreaterEqual(bt["inner_au"], inner["a_au"] * (1 + inner["e"]) + S.BELT_HILL * inner["hill_au"] - 1e-3)
                self.assertLessEqual(bt["outer_au"], outer["a_au"] * (1 - outer["e"]) - S.BELT_HILL * outer["hill_au"] + 1e-3)
                self.assertIn('class="belt"', S.render_svg(out, "schematic"))
        self.assertGreater(found, 3)


class TestSectorChart(VizBase):
    def test_sector_and_subsector(self):
        out = self.d("sec")
        S.gen_sector(12, out, size="sector")
        svg = S.render_svg(out)
        for cls in ('class="subsectors"', 'class="legend"', 'class="hexgrid"', 'class="glow"'):
            self.assertIn(cls, svg)
        out2 = self.d("sub")
        S.gen_sector(12, out2)
        svg = S.render_svg(out2)
        self.assertNotIn('class="subsectors"', svg)
        self.assertIn("LEGEND", svg)
        self.assertIn("0101", svg)


class TestDeckPlan(VizBase):
    def test_deck_parts(self):
        out = self.d("deck")
        S.gen_deck(3, out)
        svg = S.render_svg(out)
        for cls in ('class="hull"', 'class="walls"', 'class="door"', 'class="lift"', 'class="airlock-door"',
                    'class="titleblock"', 'class="icon"'):
            self.assertIn(cls, svg)


class TestPlanetCloudsAndGlobe(VizBase):
    def test_clouds_recorded_and_bars_pass(self):
        a, b = self.d("a"), self.d("b")
        S.gen_planet(6, a, "ocean", 512)
        S.gen_planet(6, b, "ocean", 512, clouds=True)
        self.assertTrue(S.P.load(b, "recipe.json")["params"]["clouds"])
        with open(os.path.join(a, "texture.png"), "rb") as f:
            ta = f.read()
        with open(os.path.join(b, "texture.png"), "rb") as f:
            tb = f.read()
        self.assertNotEqual(ta, tb)
        for name, ok, det in S.texture_bars(tb):
            self.assertTrue(ok, (name, det))
        with tempfile.TemporaryDirectory() as t:
            S.regenerate(b, t)
            with open(os.path.join(t, "texture.png"), "rb") as f:
                self.assertEqual(f.read(), tb)

    def test_globe_view(self):
        out = self.d("p")
        S.gen_planet(2, out, "rocky", 512)
        svg = S.render_svg(out, "globe")
        self.assertIn('class="globe"', svg)
        self.assertIn('class="atmosphere"', svg)
        with self.assertRaises(ValueError):
            S.render_svg(out, "log")

    def test_globe_pixels_lit_and_round(self):
        rows = [[(200, 200, 200)] * 64 for _ in range(32)]
        g = V.globe_png(rows, 64, 32, 60, 0.0, 0.0, "rocky", light=(-1.0, 0.0, 0.3))
        self.assertEqual(g[0][3], 0, "corner outside the disc is transparent")
        self.assertEqual(g[30][30 * 4 + 3], 255, "centre is opaque")
        left, right = g[30][8 * 4], g[30][52 * 4]
        self.assertGreater(left, right + 100, "lit limb far brighter than the night side")


if __name__ == "__main__":
    unittest.main()
