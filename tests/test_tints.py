"""Heights read off a picture that paints them (import --height-colours)."""
import json
import math
import os
import shutil
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "scripts"))
import mpw_edit as E  # noqa: E402
import mpw_gen as G  # noqa: E402
import mpw_import as I  # noqa: E402
import mpw_read as R  # noqa: E402
import mpw_tints as T  # noqa: E402

SCALE = "#8fbf7f=0,#e3e2a0=500,#b88a5a=2000,#f2f0ee=4500"


def hill(x, y):
    """Metres of an island 440 pixels wide with one peak; below 0 is sea."""
    return 3600 * math.exp(-((x - 240) ** 2 + (y - 200) ** 2) / 9000.0) + 700 - 700 * ((x - 300) ** 2 / 48400.0 + (y - 200) ** 2 / 25600.0) ** 2


class Tints(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp, True)

    def picture(self, bands):
        stops, w, h, rows = T.parse(SCALE), 600, 400, []
        for y in range(h):
            row = bytearray()
            for x in range(w):
                z = hill(x, y)
                if z < 0:
                    c = (150, 195, 225)
                elif bands:
                    c = [c for m, c in stops if m <= z][-1]
                else:
                    (a, p), (b, q) = next((s, t) for s, t in zip(stops, stops[1:]) if z <= t[0])
                    c = [u + (v - u) * (z - a) / (b - a) for u, v in zip(p, q)]
                    k = 1 + max(-0.18, min(0.18, (hill(x + 2, y) - hill(x - 2, y)) / 500.0))      # lit from the west
                    c = [v * k for v in c]
                if z >= 0 and (hill(x - 1, y) < 0 or hill(x + 1, y) < 0 or hill(x, y - 1) < 0):
                    c = (40, 50, 60)
                if 330 <= x < 420 and 240 <= y < 254:           # a name in a pale halo
                    c = (30, 30, 30) if (x // 3) % 3 == 0 and 243 <= y < 251 else (245, 245, 245)
                row += bytes(int(max(0, min(255, v))) for v in c)
            rows.append(row)
        p = os.path.join(self.tmp, "b.png" if bands else "t.png")
        with open(p, "wb") as f:
            f.write(R.png_rgb_bytes(w, h, rows))
        return p

    def test_heights_come_back(self):
        for bands, most in ((False, 100), (True, 260)):
            out = os.path.join(self.tmp, "o%d" % bands)
            r = I.run_import([self.picture(bands)], out, cells=3000, height_colours=SCALE, height_bands=bands)
            self.assertEqual(r["layers"]["heights"], "read from the picture")
            with open(os.path.join(out, "mesh.json"), encoding="utf-8") as f:
                m = json.load(f)
            pairs = [(hill(x * 0.6, y * 0.6), h * G.ELEV_LAND) for x, y, h, o in zip(m["x"], m["y"], m["h"], m["ocean"])
                     if not o and hill(x * 0.6, y * 0.6) > 0]
            off = sum(abs(a - b) for a, b in pairs) / len(pairs)
            self.assertLess(off, most, "bands %s" % bands)
            name = [abs(a - h * G.ELEV_LAND) for x, y, h in zip(m["x"], m["y"], m["h"])
                    for a in [hill(x * 0.6, y * 0.6)] if 330 < x * 0.6 < 420 and 240 < y * 0.6 < 254]
            self.assertLess(max(name), 400)                     # the pale halo is not snow
            self.assertEqual([b for b in G.check(out) if b[2] is False], [])

    def test_biomes_come_back_and_stay(self):
        w, h, rows = 600, 400, []
        for y in range(h):
            row = bytearray()
            for x in range(w):
                c = (150, 195, 225)
                if 60 <= x < 540 and 40 <= y < 360:             # forest, desert and rock side by side, unevenly lit
                    c = [(95, 127, 90), (230, 210, 154), (185, 178, 166)][min(2, (x - 60) // 160)]
                    c = [int(v * (0.92 if (y // 20) % 2 else 1.0)) for v in c]
                row += bytes(c)
            rows.append(row)
        p = os.path.join(self.tmp, "k.png")
        with open(p, "wb") as f:
            f.write(R.png_rgb_bytes(w, h, rows))

        def share(d, scale=0.6):
            with open(os.path.join(d, "mesh.json"), encoding="utf-8") as f:
                m = json.load(f)
            ok = n = 0
            for x, y, b, o, lake in zip(m["x"], m["y"], m["biome"], m["ocean"], m["lake"]):
                x, y = x * scale, y * scale
                if not o and lake < 0 and 80 < x < 520 and 60 < y < 340 and abs((x - 60) % 160 - 80) < 60:
                    n += 1
                    ok += G.BIOMES[b][0] == ("boreal forest", "subtropical desert", "alpine")[int((x - 60) // 160)]
            return ok / float(n)
        out = os.path.join(self.tmp, "k")
        pal = "#5f7f5a=taiga,#e6d29a=desert,#b9b2a6=rock"
        r = I.run_import([p], out, cells=3000, biome_colours=pal)
        self.assertEqual((r["layers"]["biomes"], r["layers"]["mountains"]), ("read from the picture", "imported"))
        self.assertGreater(share(out), 0.99)
        with open(os.path.join(out, "mesh.json"), encoding="utf-8") as f:
            m = json.load(f)
        mean = [[z for x, z, o in zip(m["x"], m["h"], m["ocean"]) if not o and a < x * 0.6 < a + 120] for a in (80, 400)]
        self.assertGreater(sum(mean[1]) / len(mean[1]), 1.5 * sum(mean[0]) / len(mean[0]))      # painted rock is high
        kid, new = os.path.join(self.tmp, "kid"), os.path.join(self.tmp, "new")
        G.gen_region(out, (300, 200, 700, 500), 1500, kid, raster_px=128, version="1.26.0")
        E.run(out, new, E.make_edit("raise", [(250, 300), (300, 350)], by=300))
        self.assertGreater(share(kid), 0.97)
        self.assertGreater(share(new), 0.99)
        for d in (out, kid, new):
            self.assertEqual([b for b in G.check(d) if b[2] is False], [])
        with self.assertRaisesRegex(ValueError, "no biome 'swampland'"):
            I.run_import([p], out + "2", cells=1000, biome_colours="#5f7f5a=swampland")

    def test_a_scale_that_does_not_fit_is_refused(self):
        p = self.picture(False)
        for scale, said in (("#ff00ff=0,#ee00ee=900", "of the land has a colour"), ("#8fbf7f=0", "two or more"),
                            ("green=0,#ffffff=9", "is not that"), ("#8fbf7f=5,#ffffff=5", "a height of its own")):
            with self.assertRaisesRegex(ValueError, said):
                I.run_import([p], os.path.join(self.tmp, "bad"), cells=1000, height_colours=scale)


if __name__ == "__main__":
    unittest.main()
