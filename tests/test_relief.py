import math
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.join(os.path.dirname(HERE), "scripts")
sys.path.insert(0, SCRIPTS)

import mpw_read as RD  # noqa: E402
import mpw_relief as RL  # noqa: E402


def terrarium_png(fn):
    """A 256 px Terrarium tile whose height at pixel (x, y) is fn(x, y) metres."""
    rows = []
    for y in range(256):
        r = bytearray()
        for x in range(256):
            v = fn(x, y) + 32768.0
            hi = int(v // 256)
            lo = int(v - hi * 256)
            fr = int(round((v - hi * 256 - lo) * 256)) % 256
            r += bytes((hi, lo, fr))
        rows.append(r)
    return RD.png_rgb_bytes(256, 256, rows)


class TestRelief(unittest.TestCase):
    def test_terrarium_decode(self):
        self.assertEqual(RL.decode_terrarium([bytearray((128, 0, 0))]), [[0.0]])
        self.assertEqual(RL.decode_terrarium([bytearray((131, 232, 128))]), [[1000.5]])

    def test_tile_round_trip(self):
        for lon, lat in ((6.86, 45.83), (-155.5, 19.5), (170.1, -43.6)):
            x, y = RL.lonlat_to_tile(lon, lat, 10)
            lo, la = RL.tile_to_lonlat(x, y, 10)
            self.assertAlmostEqual(lo, lon, places=9)
            self.assertAlmostEqual(la, lat, places=9)

    def test_flat_water_finds_lake_not_slope(self):
        Z = [[100.0 + x + y for x in range(60)] for y in range(60)]
        for y in range(20, 40):
            for x in range(20, 40):
                Z[y][x] = 50.0
        m = RL.flat_water(Z)
        self.assertTrue(m[30][30])
        self.assertFalse(m[5][5])
        self.assertFalse(m[50][50])

    def test_relief_svg_offline(self):
        def hill(x, y):
            return max(-200.0, 3000.0 - math.hypot(x - 128, y - 128) * 25)
        data = terrarium_png(hill)
        calls = []

        def fetch(z, x, y):
            calls.append((z, x, y))
            return data
        with tempfile.TemporaryDirectory() as d:
            # one zoom-8 tile around (0, 0)
            bbox = (0.2, -1.2, 1.2, -0.2)
            places = [dict(name="Summit", lat=-0.7, lon=0.7, kind="peak"),
                      dict(name="Far", lat=50.0, lon=50.0, kind="town")]
            svg, info = RL.relief_svg(bbox, places, "relief", width=300, title="Test", cache=d, fetch=fetch, zoom=8)
            self.assertTrue(svg.startswith("<svg"))
            self.assertIn("Terrain Tiles", svg)
            self.assertEqual(info["width"], 300)
            self.assertIn("Summit", info["placed"])
            self.assertIn("Far", info["dropped"])
            n = len(calls)
            RL.relief_svg(bbox, [], "night", width=300, cache=d, fetch=fetch, zoom=8)
            self.assertEqual(len(calls), n, "second run must use the tile cache")

    def test_bad_inputs(self):
        with self.assertRaises(ValueError):
            RL.relief_svg((5, 5, 4, 6), look="relief")
        with self.assertRaises(ValueError):
            RL.relief_svg((4, 5, 5, 6), look="nope")


if __name__ == "__main__":
    unittest.main()
