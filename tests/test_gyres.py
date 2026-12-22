"""Ocean currents from the winds and the coast (render --gyres): a known solution, the real Earth, and the drawing."""
import math
import os
import shutil
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "scripts"))
import mpw_gen as G  # noqa: E402
import mpw_gyres as Y  # noqa: E402
import mpw_render as R  # noqa: E402

# Land of the Earth in cells of 3 degrees, 180 W to 180 E, 78 N to 78 S, one bit a cell. Made with Natural Earth
# (public domain), a cell being land when half of it is.
EARTH = """
00000d0587fff8000000000f800000
00003caa807ff800000211ffe60000
03e007c9f83ff0001c003fffffff80
c7ffffff0e3f80007f8ffffffffffc
03fffffd1c1c0601effffffffffff0
07fffff8300c0003dfffffffffffb8
0183fff83e000002cfffffffffe040
0000ffff3f0000611fffffffffc0c0
00007fffbf800057fffffffffff080
00003ffffc40000ffffffffffff000
00001ffffc00001ffd77ffffffc000
00003ffff00000793877ffffff9000
00001fffe00000703ff3fffffe0000
00001fffe000006007fbfffff22000
00000fffc000003f00fffffff08000
000007ff8000007fbbfffffff00000
000003f0800000fffff7fffff00000
000000e0000001fffff8bffff00000
00000060000003ffff7f1fffc00000
00000072080001ffff3e0f1e000000
0000001e000003ffffb80e0f080000
00000003000003ffffe00607000000
000000001e0001fffff80401000000
000000003f0000fffff00000040000
000000003fe00001fff00008200000
000000007fe00001ffe00004e00000
000000007ff80001ffc00006608000
000000007fff0000ff800002007000
000000007fff0000ff800000403800
000000003fff0000ff800000000000
000000001ffe0000ff800000019000
000000000ffe0000ff90000007d000
0000000007fe0000ff1000000ff800
000000000ffc00007f1000003ffc00
000000000ff000007e0000003ffe00
000000000ff000007e0000003ffe00
000000000fe000003c0000003ffe00
000000000fc0000000000000003c00
000000001f80000000000000001c02
000000001e00000000000000000002
000000001c00000000000000000008
000000001c00000000000000000000
000000001800000000000000000000
000000000800000000000000000000
000000000000000000000000000000
000000000000000000000000000000
000000000000000000000000000000
000000000000000000000000000000
0000000000000000001fc1fffff000
000000000e000007f7ffefffffffe0
0000003fff0001ffffffffffffffe0
001ffffff0003fffffffffffffffc0
""".split()

# name, west, east, south, north, part of the flow, its sign. Written down before the model was first run.
CURRENTS = [
    ("Gulf Stream", -80, -70, 27, 36, "v", 1), ("Kuroshio", 125, 140, 25, 34, "v", 1), ("Brazil", -50, -38, -30, -18, "v", -1),
    ("Agulhas", 28, 38, -34, -24, "v", -1), ("East Australian", 152, 158, -34, -24, "v", -1),
    ("California", -128, -118, 25, 38, "v", -1), ("Canary", -22, -12, 20, 32, "v", -1), ("Peru", -82, -73, -30, -12, "v", 1),
    ("Benguela", 5, 14, -30, -16, "v", 1), ("West Australian", 105, 113, -32, -22, "v", 1),
    ("Circumpolar in Drake Passage", -68, -60, -62, -56, "u", 1), ("Circumpolar south of India", 60, 100, -54, -46, "u", 1),
    ("North Atlantic Drift", -40, -18, 45, 53, "u", 1), ("North Equatorial", 180, 220, 12, 18, "u", -1),
    ("South Equatorial, Atlantic", -25, -5, -12, -3, "u", -1), ("Oyashio", 150, 162, 45, 52, "v", -1),
    ("Labrador", -58, -50, 50, 58, "v", -1), ("Alaska", -145, -133, 52, 59, "v", 1)]


def stommel(a, b, drag, beta, x, y):
    """psi in a closed basin a by b under a wind of -cos(pi y / b): the solution of Stommel's equation."""
    k, h = math.pi / b, beta / drag / 2
    p, q = -h + math.sqrt(h * h + k * k), -h - math.sqrt(h * h + k * k)
    c = (1 - math.exp(q * a)) / (math.exp(p * a) - math.exp(q * a))
    return math.sin(k * y) / (drag * k) * (1 - c * math.exp(p * x) - (1 - c) * math.exp(q * x))


class Gyres(unittest.TestCase):
    def test_a_closed_basin_matches_the_known_solution(self):
        a, b, drag, beta, last = 1.0, 0.6, 0.06, 1.0, 1.0
        for nx, most in ((30, 0.10), (60, 0.06)):
            ny = nx * 6 // 10
            got = Y.solve([[0] * nx for _ in range(ny)], [beta] * ny,
                          [-(math.pi / b) * math.sin(math.pi * (j + 0.5) / ny) for j in range(ny)], drag, a / nx, b / ny)
            true = [[stommel(a, b, drag, beta, (i + 0.5) * a / nx, (j + 0.5) * b / ny) for i in range(nx)] for j in range(ny)]
            top = max(map(max, true))
            off = max(abs(g - t) for p, q in zip(got, true) for g, t in zip(p, q)) / top
            self.assertLess(off, most)
            self.assertLess(off, last)                          # finer is closer
            last = off
            mid = got[ny // 2]
            self.assertLess(mid.index(max(mid)), nx * 0.3)      # the gyre leans on its western side

    def test_the_currents_of_the_earth(self):
        rows = [[int(c) for c in bin(int(r, 16))[2:].zfill(120)] for r in EARTH]
        top, low, west, span = 78.0, -78.0, -180.0, 540.0       # one and a half turns, so that no ocean is cut
        F = Y.flow(lambda x, y: not rows[min(51, int(y * 52))][int(x * 180) % 120], span * 111.2, 156 * 111.2, top, low, across=180)
        wrong = []
        for name, a, b, c, d, part, sign in CURRENTS:
            if a < -90:
                a, b = a + 360, b + 360
            vals = []
            for j in range(F["ny"]):
                lat = top + (low - top) * (j + 0.5) / F["ny"]
                vals += [F[part][j][i] for i in range(F["nx"]) if c <= lat <= d
                         and a <= west + span * (i + 0.5) / F["nx"] <= b and not F["land"][j][i]]
            if sum(vals) * sign <= 0:
                wrong.append(name)
        self.assertLessEqual(len(wrong), 1, wrong)              # Drake Passage is two cells wide here

    def test_drawn_at_sea_with_a_legend(self):
        d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, d, True)
        w = os.path.join(d, "w")
        G.gen_world(7, 3000, w, raster_px=128, version="1.24.0")
        rc, m, _ = R.load(w)
        grid = G.Grid(m["x"], m["y"], m["sp"])
        lines = Y.streamlines(Y.under(rc, m, grid), 1000, 1000, lambda x, y: m["ocean"][grid.near(x, y, 1)[0][1]],
                              lambda y: G.lat_of(y, 60, 0))
        self.assertGreater(len(lines), 80)
        self.assertEqual({k for k, _, _ in lines}, {"warm", "cold", "along"})
        for _, _, pts in lines:
            self.assertTrue(all(m["ocean"][grid.near(x, y, 1)[0][1]] for x, y in pts))
        plain = R.render_svg(w)[0]
        svg, info = R.render_svg(w, gyres=True)
        self.assertIn('class="currents gyres"', svg)
        self.assertIn("east-west current", info["legend"])
        self.assertEqual(svg, R.render_svg(w, gyres=True)[0])
        self.assertNotIn("gyres", plain)
        with self.assertRaises(ValueError):
            R.render_svg(w, gyres=True, currents=True)
        G.gen_region(w, (300, 300, 700, 700), 1500, os.path.join(d, "r"), raster_px=128, version="1.24.0")
        with self.assertRaises(ValueError):
            R.render_svg(os.path.join(d, "r"), gyres=True)


if __name__ == "__main__":
    unittest.main()
