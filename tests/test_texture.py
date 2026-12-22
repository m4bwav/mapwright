"""Mountains, hills and trees drawn over a map picture (wishlist W8; bars from TESTS.md T-20261221-6)."""
import base64
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import mpw_read as R  # noqa: E402
import mpw_texture as T  # noqa: E402

SEA, LAND, ROCK, DOWN, WOOD, INK = (110, 160, 210), (235, 225, 190), (190, 170, 150), (215, 200, 130), (150, 185, 120), (20, 20, 20)
AREAS = {"mountains": (100, 100, 400, 350), "hills": (450, 100, 750, 350), "forest": (100, 400, 750, 550)}
COLOURS = {"mountains": "#bea996", "hills": "#d7c882", "forest": "#96b978"}
LABEL = (200, 200, 320, 225)
RIVER = (90, 470, 760, 476)
NUM = r"(-?[\d.]+)"


def picture():
    """800 x 600: sea, land, three coloured areas, a black label and a blue river."""
    rows = [bytearray(bytes(SEA) * 800) for _ in range(600)]

    def box(b, c):
        for y in range(b[1], b[3]):
            rows[y][3 * b[0]:3 * b[2]] = bytes(c) * (b[2] - b[0])
    box((50, 50, 780, 580), LAND)
    for k, c in (("mountains", ROCK), ("hills", DOWN), ("forest", WOOD)):
        box(AREAS[k], c)
    box(LABEL, INK)
    box(RIVER, SEA)
    return rows


def feet(svg):
    """Foot of every symbol in picture pixels: {kind: [(x, y)]} (frame units are 1000 per 800 pixels)."""
    f = 0.8
    peaks = re.findall(r'class="east-face"[^>]* d="M%s %sQ%s %s %s %sL%s %sZ"' % ((NUM,) * 8), svg)
    arcs = re.findall(r'<path stroke-width="0\.75" d="M%s %sQ%s %s %s %s"/>' % ((NUM,) * 6), svg)
    round_ = re.findall(r'<path stroke-width="0\.6" d="M%s %sv' % ((NUM,) * 2), svg)
    pines = re.findall(r'class="pine"[^>]* d="M%s %sv' % ((NUM,) * 2), svg)
    return dict(peak=[(float(p[6]) * f, float(p[7]) * f) for p in peaks],
                hill=[((float(p[0]) + float(p[4])) / 2 * f, float(p[1]) * f) for p in arcs],
                tree=[(float(a) * f, float(b) * f) for a, b in round_ + pines])


def inside(p, b, slack=2.0):
    return b[0] - slack <= p[0] <= b[2] + slack and b[1] - slack <= p[1] <= b[3] + slack


class Texture(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp(prefix="mpw-tex-")
        cls.png = os.path.join(cls.tmp, "map.png")
        with open(cls.png, "wb") as f:
            f.write(R.png_rgb_bytes(800, 600, picture()))

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    made = {}

    def colours(self, again=False, **kw):
        key = repr(sorted(kw.items()))
        if again or key not in self.made:
            self.made[key] = T.draw(self.png, {k: [c] for k, c in COLOURS.items()}, tol=10, **kw)
        return self.made[key]

    def test_symbols_stand_in_their_areas(self):
        svg, info = self.colours()
        got = feet(svg)
        self.assertGreater(len(got["peak"]), 40)
        self.assertGreater(len(got["hill"]), 20)
        self.assertGreater(len(got["tree"]), 60)
        self.assertEqual(info["peaks"], len(got["peak"]))
        for kind, area in (("peak", "mountains"), ("hill", "hills"), ("tree", "forest")):
            for p in got[kind]:
                self.assertTrue(inside(p, AREAS[area]), (kind, p))

    def test_lettering_and_rivers_stay_clear(self):
        svg, info = self.colours()
        got = feet(svg)
        self.assertGreater(info["kept_clear"], 0)
        for p in got["peak"] + got["tree"]:
            self.assertFalse(inside(p, LABEL, 0) or inside(p, RIVER, 0), p)
        road = (180, 60, 50)
        rows = [bytearray(r) for r in picture()]
        for y in range(300, 306):
            rows[y][3 * 60:3 * 780] = bytes(road) * 720
        path = os.path.join(self.tmp, "road.png")
        with open(path, "wb") as f:
            f.write(R.png_rgb_bytes(800, 600, rows))
        on = lambda **k: sum(302 < p[1] < 316 for p in feet(T.draw(path, {"mountains": ["100,100,400,350"]}, **k)[0])["peak"])      # noqa: E731
        self.assertGreater(on(), 0)
        self.assertEqual(on(avoid=["#b43c32"]), 0)
        with self.assertRaises(ValueError):
            on(avoid=["#ff00ff"])
        covered = feet(T.draw(self.png, {"mountains": ["100,100,400,350"]}, cover=True)[0])
        self.assertTrue(any(inside(p, LABEL, 0) for p in covered["peak"]))

    def test_picture_is_embedded_untouched_and_the_layer_has_none(self):
        svg, _ = self.colours()
        with open(self.png, "rb") as f:
            self.assertEqual(base64.b64decode(re.search(r"base64,([^\"]+)", svg).group(1)), f.read())
        self.assertIn('width="800" height="600" viewBox="0 0 1000 750.0"', svg)
        layer, _ = self.colours(layer=True)
        self.assertNotIn("<image", layer)
        self.assertEqual(feet(layer), feet(svg))

    def test_same_input_same_bytes_and_seed_rearranges(self):
        self.assertEqual(self.colours()[0], self.colours(again=True)[0])
        self.assertNotEqual(self.colours()[0], self.colours(seed=2)[0])

    def test_traced_outlines_and_boxes_do_what_the_colour_does(self):
        out = os.path.join(self.tmp, "rock.geojson")
        fc = R.trace(self.png, colour=ROCK, tol=10)
        with open(out, "w", encoding="utf-8") as f:
            json.dump(fc, f)
        n = T.draw(self.png, {"mountains": [COLOURS["mountains"]]}, tol=10)[1]["peaks"]
        for src in (out, "100,100,400,350"):
            svg, info = T.draw(self.png, {"mountains": [src]})
            self.assertTrue(all(inside(p, AREAS["mountains"]) for p in feet(svg)["peak"]))
            self.assertLess(abs(info["peaks"] - n), 0.15 * n, src)

    def test_ignored_box_and_size(self):
        svg, _ = self.colours(ignore=[(100, 100, 250, 350)])
        self.assertTrue(all(p[0] > 245 for p in feet(svg)["peak"]))
        self.assertLess(self.colours(size=2.0)[1]["peaks"], 0.5 * self.colours()[1]["peaks"])

    def test_areas_come_from_the_world_made_of_the_picture(self):
        import mpw_import as I
        world = os.path.join(self.tmp, "world")
        I.run_import([self.png], world, cells=2500, version="t", mountain_box=[AREAS["mountains"]], ignore=[LABEL], find_mountains=False)
        high = T.from_world(world, 200, 150)[0]["mountains"]
        svg, info = T.draw(self.png, {}, world=world)
        self.assertGreater(info["peaks"], 10)
        for x, y in feet(svg)["peak"]:              # foothills stand beside the range
            self.assertTrue(any(high[min(149, max(0, int(y / 4) + j))][min(199, max(0, int(x / 4) + i))] for i in range(-9, 10, 3) for j in range(-9, 10, 3)))
        self.assertGreater(sum(inside(p, AREAS["mountains"], 20) for p in feet(svg)["peak"]), 0.7 * info["peaks"])
        named = T.draw(self.png, {"mountains": ["450,100,750,350"]}, world=world)[0]        # what is named wins
        self.assertTrue(all(inside(p, AREAS["hills"], 25) for p in feet(named)["peak"] if p[1] < 300 and p[0] > 430))
        self.assertGreater(sum(inside(p, AREAS["hills"]) for p in feet(named)["peak"]), 10)
        with self.assertRaisesRegex(ValueError, "another shape"):
            T.from_world(world, 200, 200)

    def test_a_symbol_takes_the_colour_of_the_ground_not_of_a_letter(self):
        svg = self.colours(cover=True)[0]
        fills = set(re.findall(r'<path fill="(#[0-9a-f]{6})" stroke="none"', svg))
        self.assertTrue(fills <= {"#%02x%02x%02x" % c for c in (ROCK, DOWN, LAND)}, fills)

    def test_refusals(self):
        for src, why in (("#ff00ff", "no area"), ("0,0,9999,5", "outside"), ("nowhere.geojson", "want a colour")):
            with self.assertRaisesRegex(ValueError, why):
                T.draw(self.png, {"forest": [src]}, tol=5)
        with self.assertRaisesRegex(ValueError, "say where"):
            T.draw(self.png, {})

    def test_command(self):
        out = os.path.join(self.tmp, "o.svg")
        r = subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "mpw.py"), "render", self.png, "--mountains",
                            COLOURS["mountains"], "--forest", "100,400,750,550", "--tol", "10", "-o", out],
                           capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("peaks", r.stdout)
        self.assertTrue(os.path.getsize(out) > 10000)


if __name__ == "__main__":
    unittest.main()
