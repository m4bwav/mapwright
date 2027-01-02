import json
import os
import subprocess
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

    def test_outlines_credit(self):
        feats = ST.read_geojson(self.gj)
        _, info = ST.site_svg(feats, base="topo", width=300, cache=self.tmp, fetch=terrarium_tile)
        self.assertIn("Outlines: county parcel GIS; not a survey.", info["credit"])
        got = ST.site_views(feats, ["topo"], width=300, cache=self.tmp, fetch=terrarium_tile,
                            outlines="invented lots")
        self.assertIn("Outlines: invented lots; not a survey.", got[0][2]["credit"])
        self.assertNotIn("county parcel", got[0][1])

    def test_own_colour_drawn_inside_its_lot(self):
        feats = ST.read_geojson(self.gj)
        plain, _ = ST.site_svg(feats, base="topo", width=300, cache=self.tmp, fetch=terrarium_tile)
        self.assertNotIn("url(#lot0)", plain)
        for f in feats:
            f["color"] = "#00c2ff"
        svg, _ = ST.site_svg(feats, base="topo", width=300, cache=self.tmp, fetch=terrarium_tile)
        self.assertEqual(svg.count("<clipPath id=\"lot"), len(feats))
        self.assertIn('clip-path="url(#lot0)"', svg)

    def test_views_share_one_frame(self):
        feats = ST.read_geojson(self.gj)
        got = ST.site_views(feats, width=600, title="T", subtitle="12 ac", cache=self.tmp,
                            fetch=terrarium_tile, img_fetch=photo_tile)
        self.assertEqual([t for t, _, _ in got], ["aerial", "topo", "aerial-contours"])
        by = dict((t, (svg, info)) for t, svg, info in got)
        boxes = set(tuple(info["bbox"]) for _, info in by.values())
        sizes = set((info["width"], info["height"]) for _, info in by.values())
        self.assertEqual(len(boxes), 1)
        self.assertEqual(len(sizes), 1)
        self.assertEqual([info["base"] for _, info in (by["aerial"], by["topo"], by["aerial-contours"])],
                         ["aerial", "topo", "aerial"])
        self.assertNotIn("contour_ft", by["aerial"][1])
        self.assertEqual(by["topo"][1]["contour_ft"], by["aerial-contours"][1]["contour_ft"])
        self.assertIn("Elevation, ft", by["topo"][0])
        self.assertIn("12 ac  |  aerial + contours", by["aerial-contours"][0])
        self.assertIn("12 ac  |  topo", by["topo"][0])
        self.assertEqual(by["aerial-contours"][1]["view"], "aerial-contours")

    def test_views_match_single_sheets(self):
        # one run of --views gives the same drawing as three single runs on the same box
        feats = ST.read_geojson(self.gj)
        box = ST.feats_bbox(feats)
        got = dict((t, svg) for t, svg, _ in ST.site_views(feats, width=600, cache=self.tmp,
                                                           fetch=terrarium_tile, img_fetch=photo_tile))
        for tag, base, contours in (("aerial", "aerial", False), ("topo", "topo", None),
                                    ("aerial-contours", "aerial", True)):
            svg, _ = ST.site_svg(feats, box, base, 600, cache=self.tmp, contours=contours,
                                 fetch=terrarium_tile, img_fetch=photo_tile)
            self.assertEqual(svg, got[tag], tag)

    def test_street_base_draws_map_tiles_with_dark_outlines(self):
        feats = ST.read_geojson(self.gj)
        asked = []

        def tile(src, z, x, y):
            asked.append(src)
            return photo_tile(src, z, x, y)

        svg, info = ST.site_svg(feats, base="street", width=600, cache=self.tmp, img_fetch=tile)
        self.assertEqual(set(asked), {"street"})
        self.assertEqual(info["imagery"], "street")
        self.assertIn("USGS The National Map", info["credit"])
        self.assertNotIn("elev_min_ft", info)                      # no elevation is fetched for a street map
        self.assertIn(ST.TOPO_ROLE["subject"][0], svg)             # dark outlines read on a light map
        self.assertNotIn(ST.ROLE["subject"][0], svg)
        self.assertTrue(any("zoom 16" in w for w in info["warnings"]))   # a lot this small is past the map's detail
        wide = ST.site_svg(feats, [-84.50, 33.62, -84.32, 33.78], "street", 600, cache=self.tmp, img_fetch=tile)[1]
        self.assertEqual(wide["warnings"], [])
        self.assertEqual(ST.parse_views("street,aerial"), ["street", "aerial"])
        with self.assertRaises(ValueError):
            ST.site_svg(feats, base="roads", cache=self.tmp)

    def test_parse_views_and_paths(self):
        self.assertEqual(ST.parse_views("all"), ["aerial", "topo", "aerial-contours"])
        self.assertEqual(ST.parse_views("topo, aerial,topo"), ["topo", "aerial"])
        for bad in ("satellite", "", ","):
            with self.assertRaises(ValueError):
                ST.parse_views(bad)
        with self.assertRaises(ValueError):
            ST.site_views(ST.read_geojson(self.gj), ["nope"], cache=self.tmp)
        self.assertEqual(ST.view_path(os.path.join("out", "lots.png"), "aerial-contours"),
                         os.path.join("out", "lots-aerial-contours.png"))
        self.assertEqual(ST.view_path("lots.v2.svg", "topo"), "lots.v2-topo.svg")

    def test_cli_views_errors_before_any_download(self):
        mpw = os.path.join(os.path.dirname(__file__), "..", "scripts", "mpw.py")
        out = os.path.join(self.tmp, "lots.svg")
        for extra, want in ((["--views", "satellite"], "--views wants"),
                            (["--views", "all", "--base", "topo"], "leave out --base"),
                            (["--views", "all", "--contours"], "leave out --base")):
            r = subprocess.run([sys.executable, mpw, "site", "--geojson", self.gj, "-o", out,
                                "--cache", self.tmp] + extra, capture_output=True, text=True)
            self.assertNotEqual(r.returncode, 0, extra)
            self.assertIn(want, r.stdout + r.stderr)
        self.assertEqual([n for n in os.listdir(self.tmp) if n.endswith(".svg")], [])

    def test_cli_views_writes_three_named_files(self):
        import contextlib
        import io
        from unittest import mock
        import mpw
        real = ST.site_svg

        def offline(*args, **kw):
            args = list(args)[:10]
            return real(*args, fetch=terrarium_tile, img_fetch=photo_tile)

        out = os.path.join(self.tmp, "pack", "lots.svg")
        os.makedirs(os.path.dirname(out))
        buf = io.StringIO()
        with mock.patch.object(ST, "site_svg", offline), contextlib.redirect_stdout(buf):
            mpw.main(["site", "--geojson", self.gj, "-o", out, "--views", "all", "--width", "500",
                      "--title", "T", "--cache", self.tmp, "--json"])
        info = json.loads(buf.getvalue())
        names = sorted(os.listdir(os.path.dirname(out)))
        self.assertEqual(names, ["lots-aerial-contours.svg", "lots-aerial.svg", "lots-topo.svg"])
        self.assertEqual([v["view"] for v in info["views"]], ["aerial", "topo", "aerial-contours"])
        self.assertEqual([os.path.basename(v["out"]) for v in info["views"]],
                         ["lots-aerial.svg", "lots-topo.svg", "lots-aerial-contours.svg"])
        with open(os.path.join(os.path.dirname(out), "lots-topo.svg"), encoding="utf-8") as f:
            self.assertIn("Elevation, ft", f.read())
        # one sheet still works as before, with aerial as the default base
        one = os.path.join(self.tmp, "one.svg")
        buf = io.StringIO()
        with mock.patch.object(ST, "site_svg", offline), contextlib.redirect_stdout(buf):
            mpw.main(["site", "--geojson", self.gj, "-o", one, "--width", "500", "--cache", self.tmp, "--json"])
        self.assertEqual(json.loads(buf.getvalue())["base"], "aerial")
        self.assertTrue(os.path.exists(one))

    def test_sample_lots_read(self):
        path = os.path.join(os.path.dirname(__file__), "..", "scripts", "data", "site-sample.geojson")
        feats = ST.read_geojson(path)
        self.assertEqual([f["label"] for f in feats if f["role"] == "subject"], ["Lot 1", "Lot 2", "Lot 3"])
        self.assertEqual(sum(1 for f in feats if f["role"] == "context"), 2)
        got = ST.site_views(feats, width=500, cache=self.tmp, fetch=terrarium_tile, img_fetch=photo_tile)
        self.assertEqual(len(got), 3)
        self.assertTrue(all("Lot 3" in svg for _, svg, _ in got))


if __name__ == "__main__":
    unittest.main()
