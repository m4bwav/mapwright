"""Heights estimated from the light and shadow of a picture (import --shaded-relief)."""
import json
import math
import os
import shutil
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "scripts"))
import mpw_gen as G  # noqa: E402
import mpw_import as I  # noqa: E402
import mpw_read as R  # noqa: E402

W, H = 500, 400


def ground(x, y):
    """Metres of an island with a bumpy range in the east; below 0 is sea."""
    base = 300 - 300 * (((x - 250) / 210.0) ** 2 + ((y - 200) / 160.0) ** 2) ** 2
    up = math.exp(-((x - 340) / 45.0) ** 2 - ((y - 200) / 90.0) ** 2)
    return base + 2200 * up + (380 * up + 12) * math.sin(x / 7.0 + 1.3 * math.sin(y / 11.0)) * math.sin(y / 8.0) * (base > 60)


def corr(a, b):
    n = float(len(a))
    p, q = sum(a) / n, sum(b) / n
    return sum((x - p) * (y - q) for x, y in zip(a, b)) / math.sqrt(sum((x - p) ** 2 for x in a) * sum((y - q) ** 2 for y in b))


class Shading(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp, True)

    def picture(self, name, light=(-1, -1), strength=0.5):
        rows = []
        for y in range(H):
            row = bytearray()
            for x in range(W):
                if ground(x, y) < 0:
                    row += bytes((150, 195, 225))
                    continue
                dx, dy = (ground(x + 1, y) - ground(x - 1, y)) / 2.0, (ground(x, y + 1) - ground(x, y - 1)) / 2.0
                k = 1.0 - strength * (dx * light[0] + dy * light[1]) / (60.0 + math.hypot(dx, dy))        # a side that falls to the light is lit
                c = (214, 206, 170) if (x // 90 + y // 80) % 2 else (150, 190, 130)        # two painted lands, no meaning
                row += bytes(max(0, min(255, int(v * k))) for v in c)
            rows.append(row)
        p = os.path.join(self.tmp, name)
        with open(p, "wb") as f:
            f.write(R.png_rgb_bytes(W, H, rows))
        return p

    def match(self, p, **kw):
        out = p[:-4]
        r = I.run_import([p], out, cells=2500, version="t", **kw)
        with open(os.path.join(out, "mesh.json"), encoding="utf-8") as f:
            m = json.load(f)
        cs = [c for c in range(len(m["x"])) if not m["ocean"][c]]
        return corr([ground(m["x"][c] * W / 1000.0, m["y"][c] * W / 1000.0) for c in cs], [m["h"][c] for c in cs]), r, m

    def test_the_range_is_found_from_its_light_and_shadow(self):
        plain, r, _ = self.match(self.picture("a.png"), find_mountains=False)
        self.assertEqual(r["layers"]["heights"], "estimated")
        read, r, m = self.match(self.picture("b.png"), shaded_relief="nw", high_m=2000)
        self.assertEqual(r["layers"]["heights"], "estimated from the shading")
        self.assertGreater(read, 0.7)
        self.assertGreater(read, plain + 0.15)
        self.assertLessEqual(max(m["h"]) * G.ELEV_LAND, 2000.5)
        self.assertTrue(any("2000 m for the highest ground" in n for n in r["notes"]))

    def test_the_corner_of_the_light_can_be_given(self):
        p = self.picture("c.png", light=(1, 1))
        right = self.match(p, shaded_relief="se")[0]
        self.assertGreater(right, 0.7)
        self.assertGreater(right, self.match(p, shaded_relief="nw")[0] + 0.1)

    def test_a_flat_picture_is_refused(self):
        with self.assertRaisesRegex(ValueError, "no light and shadow"):
            self.match(self.picture("d.png", strength=0.0), shaded_relief="nw")
        with self.assertRaisesRegex(ValueError, "leave out --shaded-relief"):
            self.match(self.picture("e.png"), shaded_relief="nw", height_colours="#d6ceaa=0,#96be82=900")


if __name__ == "__main__":
    unittest.main()
