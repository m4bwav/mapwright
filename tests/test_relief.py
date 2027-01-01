import io
import math
import os
import struct
import subprocess
import sys
import tempfile
import unittest
import zipfile
from unittest import mock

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


def ne_zip(name, stype, records, attrs):
    """A Natural Earth style zip: .shp of polyline (3) or polygon (5) records and a .dbf with
    scalerank (N) and featurecla (C, NUL padded like the real files)."""
    body_all = b""
    for k, parts in enumerate(records):
        pts = [p for part in parts for p in part]
        xs, ys = [p[0] for p in pts], [p[1] for p in pts]
        starts, s = [], 0
        for part in parts:
            starts.append(s)
            s += len(part)
        body = struct.pack("<i4d2i", stype, min(xs), min(ys), max(xs), max(ys), len(parts), len(pts))
        body += struct.pack("<%di" % len(parts), *starts)
        body += b"".join(struct.pack("<2d", *p) for p in pts)
        body_all += struct.pack(">2i", k + 1, len(body) // 2) + body
    hdr = struct.pack(">i5ii", 9994, 0, 0, 0, 0, 0, (100 + len(body_all)) // 2)
    hdr += struct.pack("<2i4d4d", 1000, stype, -180, -90, 180, 90, 0, 0, 0, 0)
    fields = [(b"scalerank", b"N", 4, 0), (b"featurecla", b"C", 16, 0)]
    rlen = 1 + sum(f[2] for f in fields)
    dbf = struct.pack("<4BIHH20x", 3, 126, 1, 1, len(attrs), 32 + 32 * len(fields) + 1, rlen)
    for nm, t, size, dec in fields:
        dbf += nm.ljust(11, b"\0") + t + b"\0" * 4 + bytes((size, dec)) + b"\0" * 14
    dbf += b"\r"
    for rank, cla in attrs:
        dbf += b" " + str(rank).rjust(4).encode() + cla.encode().ljust(16, b"\0")
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr(name + ".shp", hdr + body_all)
        z.writestr(name + ".dbf", dbf)
    return buf.getvalue()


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

    def test_pure_and_numpy_agree(self):
        Z = [[max(-50.0, 1500.0 - math.hypot(x - 20, y - 18) * 60 + 40 * math.sin(x / 3.0)) for x in range(48)]
             for y in range(40)]
        with mock.patch.dict(os.environ, {"MAPWRIGHT_NO_NUMPY": "1"}):
            self.assertIsNone(RL._np())
            R = RL.resample(Z, 30)
            rows, ex = RL.shade_rows(R, 120.0, "relief")
            crows, _ = RL.shade_rows(R, 120.0, "contour", contour=200)
            self.assertEqual(len(rows), len(R))
            self.assertEqual(len(rows[0]), 30 * 3)
            lake = RL.flat_water([[5.0] * 40 for _ in range(40)])
            self.assertTrue(lake[20][20])
        np = RL._np()
        if np is None:
            self.skipTest("numpy not installed; pure path checked above")
        Rn = RL.resample(np.array(Z, np.float32), 30)
        self.assertLess(float(np.abs(Rn - np.array(R)).max()), 1e-2)
        nrows, ex2 = RL.shade_rows(Rn, 120.0, "relief")
        self.assertEqual(ex, ex2)
        diff = max(abs(a - b) for ra, rb in zip(rows, nrows) for a, b in zip(ra, rb))
        self.assertLessEqual(diff, 3, "numpy and pure shading must match")
        ncrows, _ = RL.shade_rows(Rn, 120.0, "contour", contour=200)
        diff = sum(abs(a - b) > 3 for ra, rb in zip(crows, ncrows) for a, b in zip(ra, rb))
        self.assertLess(diff, 30)
        self.assertTrue(RL.flat_water(np.full((40, 40), 5.0, np.float32))[20][20])

    def test_box_blur(self):
        B = RL.box_blur([[0.0, 0.0, 9.0, 0.0, 0.0]] * 3, 1)
        self.assertAlmostEqual(B[1][2], 3.0)
        self.assertAlmostEqual(B[1][0], 0.0)

    def test_tile_raw_cache(self):
        data = terrarium_png(lambda x, y: 100.0)
        with tempfile.TemporaryDirectory() as d:
            t = RL.get_tile(3, 1, 2, d, fetch=lambda z, x, y: data)
            self.assertEqual(t[5][5], 100.0)
            os.remove(os.path.join(d, "3_1_2.png"))
            t2 = RL.get_tile(3, 1, 2, d, fetch=lambda z, x, y: self.fail("must read the .rgb cache"))
            self.assertEqual(t2[255][255], 100.0)

    def test_natural_earth_rivers_offline(self):
        def hill(x, y):
            return max(-200.0, 3000.0 - math.hypot(x - 128, y - 128) * 25)
        data = terrarium_png(hill)
        line = [(0.3, -0.3), (0.7, -0.7), (1.1, -1.1)]
        far = [(40.0, 40.0), (41.0, 41.0)]
        ring = [(0.5, -0.5), (0.5, -0.4), (0.6, -0.4), (0.6, -0.5), (0.5, -0.5)]
        zips = {"ne_10m_rivers_lake_centerlines": ne_zip("ne_10m_rivers_lake_centerlines", 3,
                                                         [[line], [far]], [(2, "River"), (5, "River")]),
                "ne_10m_lakes": ne_zip("ne_10m_lakes", 5, [[ring]], [(0, "Lake")]),
                "ne_10m_coastline": ne_zip("ne_10m_coastline", 3, [[line]], [(0, "Coastline")])}
        asked = []

        def ne_fetch(name):
            asked.append(name)
            if name not in zips:
                raise OSError("offline")
            return zips[name]
        with tempfile.TemporaryDirectory() as d:
            shp = RL.ne_files("ne_10m_rivers_lake_centerlines", "10m", d, ne_fetch)
            recs = RL.read_shp_clip(shp, (0.2, -1.2, 1.2, -0.2))
            self.assertEqual(len(recs), 1, "the far record must be skipped by its box")
            self.assertEqual(recs[0][1]["scalerank"], 2.0)
            self.assertEqual(recs[0][1]["featurecla"], "River")
            self.assertAlmostEqual(recs[0][0][0][1][0], 0.7)
            bbox = (0.2, -1.2, 1.2, -0.2)
            svg, info = RL.relief_svg(bbox, [], "relief", width=300, title="T", cache=d,
                                      fetch=lambda z, x, y: data, zoom=8, rivers=True, ne_fetch=ne_fetch,
                                      graticule_deg=0.5, frame=True)
            self.assertIn(RL.NE_CREDIT, svg)
            self.assertIn(RL.NE_CREDIT, info["credit"])
            self.assertEqual((info["rivers"], info["lakes"], info["coast"]), (1, 1, 1))
            self.assertEqual(info["warnings"], [])
            self.assertNotIn("ne_10m_rivers_europe", asked, "regional supplements only where they apply")
            with tempfile.TemporaryDirectory() as d2:
                parts, counts, warn = RL.water_layers(bbox, 8, lambda lo, la: (lo, la), 300, 300, 1.0, "relief",
                                                      d2, ne_fetch=lambda nm: (_ for _ in ()).throw(OSError("off")))
                self.assertEqual(parts, [])
                self.assertEqual(len(warn), 3, "a failed download is a warning, not an error")
            self.assertIn('stroke-linecap="round"', svg)
            self.assertIn('fill-rule="evenodd"', svg)
            self.assertIn("0.5°E", svg)
            self.assertGreater(info["width"], 300)
            self.assertEqual(info["map_width"], 300)
            n = len(asked)
            RL.relief_svg(bbox, [], "relief", width=300, cache=d, fetch=lambda z, x, y: data, zoom=8,
                          rivers=True, ne_fetch=ne_fetch)
            self.assertEqual(len([a for a in asked[n:] if a in zips]), 0, "Natural Earth files are cached")
            svg2, info2 = RL.relief_svg(bbox, [], "relief", width=300, cache=d, fetch=lambda z, x, y: data, zoom=8)
            self.assertNotIn(RL.NE_CREDIT, svg2)

    def test_cli_flags(self):
        import mpw
        a = mpw.build_parser().parse_args(["relief", "--bbox", "0,0,1,1", "-o", "x.png"])
        self.assertEqual(a.width, 2000)
        self.assertTrue(a.rivers and a.coast)
        self.assertEqual(a.ne_scale, "10m")
        a = mpw.build_parser().parse_args(["relief", "--bbox", "0,0,1,1", "-o", "x.png", "--no-rivers",
                                           "--ne-scale", "50m", "--graticule", "2", "--frame"])
        self.assertFalse(a.rivers)
        self.assertEqual((a.ne_scale, a.graticule, a.frame), ("50m", 2.0, True))

    def test_bad_inputs(self):
        with self.assertRaises(ValueError):
            RL.relief_svg((5, 5, 4, 6), look="relief")
        with self.assertRaises(ValueError):
            RL.relief_svg((4, 5, 5, 6), look="nope")


if __name__ == "__main__":
    unittest.main()


class TestEngrave(unittest.TestCase):
    def test_hatch_crosses_only_on_the_steepest_slopes(self):
        import mpw_relief as RL
        n = 120
        Z = [[max(0.0, 3000.0 - 40.0 * math.hypot(i - 60, j - 60)) ** 1.0 if math.hypot(i - 60, j - 60) > 20
              else 3000.0 - 2.0 * math.hypot(i - 60, j - 60) ** 2 for i in range(n)] for j in range(n)]
        rows = [bytes([200, 190, 160] * n) for _ in range(n)]
        out, c = RL.engrave_rows(rows, Z, 30.0, 1.0, (43, 29, 16))
        self.assertGreater(c["one"], 0)
        self.assertGreater(c["cross"], 0)
        S = RL.land_slopes(RL.box_blur(Z, 1), 30.0, 1.0)
        vals = sorted(v for r in S for v in r if v is not None)
        t1 = max(RL.ENGRAVE_FLOOR[0], vals[int(len(vals) * RL.ENGRAVE_ONE)])
        for j in range(n):
            for i in range(n):
                changed = out[j][3 * i:3 * i + 3] != rows[j][3 * i:3 * i + 3]
                if changed:
                    self.assertGreaterEqual(S[j][i], t1)
                    self.assertTrue((i + j) % RL.ENGRAVE_PERIOD == 0 or (i - j) % RL.ENGRAVE_PERIOD == 0)
        flat = [[100.0] * 10 for _ in range(10)]
        self.assertEqual(RL.engrave_rows([bytes(30)] * 10, flat, 30.0, 1.0, (0, 0, 0))[1], dict(one=0, cross=0))
        ramp = [[60.0 * i for i in range(20)] for _ in range(20)]
        self.assertEqual(RL.engrave_rows([bytes(60)] * 20, ramp, 30.0, 1.0, (0, 0, 0))[1]["cross"], 0)
        self.assertEqual(RL.engrave_rows([bytes(30)] * 10, [[-5.0] * 10] * 10, 30.0, 1.0, (0, 0, 0))[1],
                         dict(one=0, cross=0))
        self.assertIsNotNone(flat)


class TestCacheFolder(unittest.TestCase):
    def test_a_new_one_keeps_itself_out_of_git(self):
        with tempfile.TemporaryDirectory() as tmp:
            new, mine = os.path.join(tmp, "a", "tiles"), os.path.join(tmp, "mine")
            os.mkdir(mine)
            for d in (new, new, mine):
                RL.cache_dir(d)
            with open(os.path.join(new, ".gitignore"), encoding="utf-8") as f:
                self.assertEqual(f.read(), "*\n")
            self.assertEqual(os.listdir(mine), [])

    def test_no_tiles_in_this_repository(self):
        """200 MB of them were in every install from 1.2.0 to 1.45.0."""
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        if not os.path.exists(os.path.join(root, ".git")):
            self.skipTest("not a clone")
        files = subprocess.run(["git", "ls-files", "-z"], cwd=root, capture_output=True, check=True).stdout.decode("utf-8").split("\0")
        big = sum(os.path.getsize(os.path.join(root, f)) for f in files if f and os.path.exists(os.path.join(root, f)))
        self.assertFalse([f for f in files if f.startswith(".mpw-tiles/")])
        self.assertLess(big, 12e6)
