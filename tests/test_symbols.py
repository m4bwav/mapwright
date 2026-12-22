"""Mountain symbols found by their shape on a picture."""
import json
import math
import os
import random
import shutil
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts"))
import mpw_import as I  # noqa: E402
import mpw_read as R  # noqa: E402
import mpw_symbols as S  # noqa: E402

SEA, LAND, INK = (120, 170, 215), (240, 228, 196), (50, 35, 25)


class Sheet:
    """A blank island to draw on."""

    def __init__(self, n=600):
        self.n = n
        self.rows = [bytearray(b"".join(bytes(LAND if math.hypot(x - n / 2, y - n / 2) < 0.44 * n else SEA)
                                        for x in range(n))) for y in range(n)]

    def dot(self, x, y):
        for a in (int(x), int(x) + 1):
            if 0 <= a < self.n and 0 <= int(y) < self.n:
                self.rows[int(y)][3 * a:3 * a + 3] = bytes(INK)

    def line(self, *pts):
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
            k = int(2 * max(abs(x1 - x0), abs(y1 - y0))) + 1
            for i in range(k + 1):
                self.dot(x0 + (x1 - x0) * i / k, y0 + (y1 - y0) * i / k)

    def peak(self, x, y, h):
        self.line((x - 0.9 * h, y + h), (x, y), (x + h, y + h))

    def hill(self, x, y, h):
        self.line(*[(x + 1.3 * h * math.cos(t * math.pi / 12), y + h - 0.7 * h * math.sin(t * math.pi / 12))
                    for t in range(13)])

    def tree(self, x, y, r):
        self.line(*[(x + r * math.cos(t * math.pi / 8), y + r * math.sin(t * math.pi / 8)) for t in range(17)])
        self.line((x, y + r), (x, y + 2 * r))

    def word(self, x, y, h):
        """AMOA, near enough."""
        w = 0.4 * h
        self.line((x - w, y + h), (x, y), (x + w, y + h))
        x += 1.2 * h
        self.line((x - w, y + h), (x - w, y), (x, y + h / 2), (x + w, y), (x + w, y + h))
        x += 1.2 * h
        self.line(*[(x + w * math.cos(t * math.pi / 8), y + h / 2 + h / 2 * math.sin(t * math.pi / 8)) for t in range(17)])
        x += 1.2 * h
        self.line((x - w, y + h), (x, y), (x + w, y + h))

    def image(self):
        return R.Image(self.n, self.n, self.rows, "drawn")

    def save(self, path):
        with open(path, "wb") as f:
            f.write(R.png_rgb_bytes(self.n, self.n, self.rows))


PEAKS = [(200 + 38 * i + 9 * (j % 2), 190 + 40 * j, 13 + (i + j) % 3 * 3) for i in range(4) for j in range(3)]


def clutter(sheet, seed=3):
    r = random.Random(seed)
    for i in range(12):
        sheet.word(170 + 85 * (i % 3), 345 + 34 * (i // 3), r.choice([10, 14]))
        sheet.hill(r.uniform(400, 480), r.uniform(200, 420), r.uniform(8, 14))
        sheet.tree(r.uniform(130, 170), r.uniform(230, 380), r.uniform(4, 6))


class Symbols(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp, True)

    def test_peaks_are_found_and_nothing_else(self):
        s = Sheet()
        clutter(s)
        self.assertEqual(S.find(s.image()), [])
        for p in PEAKS:
            s.peak(*p)
        got = S.find(s.image())
        near = [p for p in PEAKS if any(math.hypot(p[0] - q[0], p[1] - q[1]) < 4 for q in got)]
        self.assertGreaterEqual(len(near), 10)
        self.assertEqual(len(got), len(near))
        self.assertEqual(S.find(s.image(), [(150, 150, 400, 330)]), [])

    def test_round_humps_are_found_when_they_are_the_mountains(self):
        def hump(s, x, foot, r):
            """An arch with a flat foot, drawn over what lies behind it."""
            for q in range(-r, r + 1):
                top = foot - int(round(1.1 * r * math.sqrt(max(0.0, 1.0 - q * q / float(r * r)))))
                for y in range(top, foot):
                    s.rows[y][3 * (x + q):3 * (x + q) + 3] = bytes((235, 225, 195))
            for i in range(-90, 91):
                t = math.radians(i)
                px, py = x + r * math.sin(t), foot - 1.1 * r * math.cos(t)
                for dx in (0, 1):
                    s.rows[int(py)][3 * (int(px) + dx):3 * (int(px) + dx) + 3] = bytes((50, 40, 30))
        s = Sheet()
        clutter(s)
        self.assertEqual(S.find(s.image()), [])                 # hills, trees and words alone
        # three rows, the nearer ones over the feet of those behind
        true = [(200 + 32 * i + 14 * (j % 2), 200 + 17 * j, 13 + (i + j) % 3) for j in range(3) for i in range(5)]
        for t in true:
            hump(s, *t)
        got = S.find(s.image())
        hit = [t for t in true if any(math.hypot(t[0] - q[0], t[1] - 1.1 * t[2] - q[1]) < 5 for q in got)]
        self.assertGreaterEqual(len(hit), 11)
        self.assertLessEqual(len(got), len(hit) + 2)
        self.assertEqual(S.find(s.image(), (), False), [])
        for p in PEAKS:                                         # beside pointed peaks an arch is a hill
            s.peak(p[0], p[1] + 120, p[2])
        self.assertGreater(len(S.find(s.image())), 9)

    def test_the_outline_of_the_peaks_can_be_chosen(self):
        import mpw_gen as G
        import mpw_render as D
        w = os.path.join(self.tmp, "w")
        G.gen_world(11, 3000, w, raster_px=128, version="1.29.0")
        usual, hump = D.render_svg(w, "fantasy")[0], D.render_svg(w, "fantasy", peaks="hump")[0]
        self.assertEqual(usual, D.render_svg(w, "fantasy", peaks=None)[0])
        self.assertNotEqual(usual, hump)
        self.assertEqual(usual.count("east-face"), hump.count("east-face"))     # the same mountains, another outline
        for style, peaks, said in (("fantasy", "lump", "no outline 'lump'"), ("atlas", "hump", "draws mountains")):
            with self.assertRaisesRegex(ValueError, said):
                D.render_svg(w, style, peaks=peaks)

    def arcs(self, s, spots, fall=0.55):
        for x, y, w in spots:
            s.line(*[(x + w * t / 8, y + fall * w * (t / 8) ** 2) for t in range(-8, 9)])

    def test_hill_arcs_are_found_and_nothing_else(self):
        spots = [(400 + 40 * (i % 3) + 5 * (i // 3), 200 + 40 * (i // 3), 8 + i % 4) for i in range(12)]
        s = Sheet()
        for p in PEAKS:
            s.peak(*p)
        r = random.Random(3)
        for i in range(12):
            s.word(170 + 85 * (i % 3), 370 + 30 * (i // 3), r.choice([10, 14]))
            s.tree(r.uniform(130, 170), r.uniform(230, 340), r.uniform(4, 6))
        self.assertEqual(S.hills(s.image()), [])
        self.arcs(s, spots)
        got = S.hills(s.image())
        self.assertGreaterEqual(len(got), 10)
        for p in got:
            self.assertTrue(any(abs(p[0] - x) < 3 and abs(p[1] - y) < 3 for x, y, _ in spots), p)
        self.assertEqual(S.hills(s.image(), [(380, 180, 560, 370)]), [])

    def test_import_raises_the_ground_under_hills_a_little(self):
        s, pic = Sheet(), os.path.join(self.tmp, "hills.png")
        for p in PEAKS:
            s.peak(*p)
        self.arcs(s, [(240 + 40 * (i % 4), 370 + 28 * (i // 4), 9) for i in range(12)])
        s.save(pic)
        mean = {}
        for name, find in (("on", True), ("off", False)):
            out = os.path.join(self.tmp, name)
            r = I.run_import([pic], out, cells=1500, find_mountains=find)
            with open(os.path.join(out, "mesh.json"), encoding="utf-8") as f:
                m = json.load(f)
            for area, (x0, y0, x1, y1) in dict(hills=(400, 610, 610, 740), flat=(180, 420, 290, 640), peaks=(330, 320, 540, 480)).items():
                h = [v for v, x, y in zip(m["h"], m["x"], m["y"]) if x0 < x < x1 and y0 < y < y1]
                mean[name, area] = sum(h) / len(h)
            self.assertEqual(r["layers"].get("hills"), "found by shape" if find else None)
        self.assertGreater(mean["on", "hills"] / mean["on", "flat"], 1.3 * mean["off", "hills"] / mean["off", "flat"])
        self.assertGreater(mean["on", "peaks"], mean["on", "hills"])
        self.assertLess(mean["on", "flat"], mean["off", "flat"])
        import mpw_gen as G
        self.assertEqual([b for b in G.check(os.path.join(self.tmp, "on")) if not b[2]], [])

    def test_a_few_strays_are_not_a_range(self):
        s = Sheet()
        for p in ((200, 200, 14), (400, 250, 14), (300, 420, 14), (215, 225, 14)):
            s.peak(*p)
        self.assertEqual(S.find(s.image()), [])

    def test_import_raises_the_ground_under_them(self):
        s, pic = Sheet(), os.path.join(self.tmp, "map.png")
        for p in PEAKS:
            s.peak(*p)
        s.save(pic)

        def run(name, *more, **k):
            out = os.path.join(self.tmp, name)
            r = I.run_import([pic] + list(more), out, cells=1500, **k)
            with open(os.path.join(out, "mesh.json"), encoding="utf-8") as f:
                m = json.load(f)
            box = [h for h, x, y in zip(m["h"], m["x"], m["y"]) if 330 < x < 540 and 320 < y < 480]
            return r, sum(box) / len(box), out
        r, high, out = run("on")
        self.assertEqual(r["layers"]["mountains"], "found by shape")
        self.assertTrue(any("mountain symbols found" in n for n in r["notes"]))
        r, low, _ = run("off", find_mountains=False)
        self.assertNotIn("mountains", r["layers"])
        self.assertGreater(high, 1.4 * low)
        import mpw_gen as G
        self.assertEqual([b for b in G.check(out) if not b[2]], [])
        r, _, _ = run("given", mountain_box=[(300, 400, 340, 440)])     # marks that were given come first
        self.assertEqual(r["layers"]["mountains"], "imported")


if __name__ == "__main__":
    unittest.main()
