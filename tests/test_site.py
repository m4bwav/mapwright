import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
import mpw_gen as G  # noqa: E402
import mpw_site as ST  # noqa: E402


def terrarium_tile(z, x, y):
    rows = []
    for j in range(256):
        row = bytearray()
        for i in range(256):
            m = 280.0 + i * 0.05 + j * 0.02 + 32768
            row += bytes((int(m // 256), int(m % 256), 0))
        rows.append(bytes(row))
    return G.png_bytes(256, 256, rows, 8, 2)


def photo_tile(src, z, x, y):
    return G.png_bytes(2, 2, [b"\x50\x60\x40" * 2] * 2, 8, 2)


SQUARE = {"type": "FeatureCollection", "features": [
    {"type": "Feature", "properties": {"label": "Lot A", "role": "subject"},
     "geometry": {"type": "Polygon", "coordinates": [[[-84.410, 33.700], [-84.408, 33.700], [-84.408, 33.702],
                                                      [-84.410, 33.702], [-84.410, 33.700]]]}},
    {"type": "Feature", "properties": {"role": "context"},
     "geometry": {"type": "Polygon", "coordinates": [[[-84.412, 33.700], [-84.410, 33.700], [-84.410, 33.701],
                                                      [-84.412, 33.700]]]}}]}


class SiteTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.gj = os.path.join(self.tmp, "lots.geojson")
        with open(self.gj, "w") as f:
            json.dump(SQUARE, f)

    def test_bbox_frames_subject_only(self):
        feats = ST.read_geojson(self.gj)
        w, s, e, n = ST.feats_bbox(feats)
        self.assertLess(w, -84.410)
        self.assertGreater(e, -84.408)
        self.assertGreater(w, -84.413)  # not stretched by the context lot

    def test_area_of_square(self):
        feats = ST.read_geojson(self.gj)
        a = ST.ring_area_m2(feats[0]["rings"][0])
        self.assertAlmostEqual(a, 186.2 * 222.6, delta=a * 0.01)

    def test_contours_on_a_ramp(self):
        rows = [[float(i) for i in range(10)] for _ in range(5)]
        segs = ST.contour_segments(rows, 4.5)
        self.assertEqual(len(segs), 4)
        self.assertTrue(all(abs(p[0] - 4.5) < 1e-9 for s in segs for p in s))
        self.assertEqual(len(ST.chain(segs)), 1)

    def test_aerial_and_topo_render(self):
        feats = ST.read_geojson(self.gj)
        svg, info = ST.site_svg(feats, base="aerial", width=600, title="T", cache=self.tmp,
                                fetch=terrarium_tile, img_fetch=photo_tile, contours=True)
        self.assertIn("Lot A", svg)
        self.assertGreater(info["tiles"], 0)
        self.assertIn("contour_ft", info)
        svg, info = ST.site_svg(feats, base="topo", width=600, cache=self.tmp, fetch=terrarium_tile)
        self.assertIn("Elevation, ft", svg)
        self.assertLess(info["elev_min_ft"], info["elev_max_ft"])


if __name__ == "__main__":
    unittest.main()
