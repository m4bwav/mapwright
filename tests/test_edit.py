"""Edit a world and rerun what depends on it (wishlist W2, T-20261222-1)."""
import contextlib
import io
import json
import os
import shutil
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "scripts"))

import mpw  # noqa: E402
import mpw_edit as E  # noqa: E402
import mpw_gen as G  # noqa: E402
import mpw_import as I  # noqa: E402


def data(d, fn):
    with open(os.path.join(d, fn), "rb") as f:
        return f.read()


class Edit(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp()
        cls.w = os.path.join(cls.tmp, "w")
        G.gen_world(3, 5000, cls.w, raster_px=128, version="t")
        cls.m = G.load(cls.w, "mesh.json")
        # an import with a drawn coast, river and lake
        gj = dict(type="FeatureCollection", features=[
            dict(type="Feature", properties=dict(kind="land"), geometry=dict(type="Polygon", coordinates=[
                [[5, 5], [5, 95], [80, 95], [95, 50], [80, 5], [5, 5]]])),
            dict(type="Feature", properties=dict(waterway="river"), geometry=dict(type="LineString", coordinates=[
                [30, 80], [45, 60], [60, 45], [85, 35], [99, 30]]))])
        src = os.path.join(cls.tmp, "in.geojson")
        with open(src, "w") as f:
            json.dump(gj, f)
        cls.i = os.path.join(cls.tmp, "i")
        I.run_import([src], cls.i, cells=3000, raster_px=128, version="t")

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def out(self, name):
        return os.path.join(self.tmp, name)

    def edit(self, src, name, *a, **k):
        r = E.run(src, self.out(name), E.make_edit(*a, **k))
        return self.out(name), r

    def ok(self, d):
        self.assertEqual([b[1:] for b in G.check(d) if not b[2]], [])

    def cli(self, *args):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            mpw.main(list(args))
        return out.getvalue()

    def spot(self, want):
        """A cell for which want(c) holds, far from the frame."""
        m = self.m
        for c in range(len(m["x"])):
            if 100 < m["x"][c] < 900 and 100 < m["y"][c] < 900 and want(c):
                return c
        self.fail("no such cell")

    def test_no_edit_gives_every_byte_back(self):
        for src in (self.w, self.i):
            out = self.out("same")
            E.rebuild(src, out, edits=[])
            for fn in G.FILES[1:]:
                self.assertEqual(data(src, fn), data(out, fn), fn)

    def test_raise(self):
        c = self.spot(lambda c: not self.m["ocean"][c] and self.m["h"][c] < 0.2)
        at = [(self.m["x"][c], self.m["y"][c])]
        d, r = self.edit(self.w, "up", "raise", at, by=2000, reach=50)
        self.ok(d)
        m = G.load(d, "mesh.json")
        self.assertGreater(m["h"][c] - self.m["h"][c], 0.3)
        for k in range(len(m["x"])):
            far = (m["x"][k] - at[0][0]) ** 2 + (m["y"][k] - at[0][1]) ** 2 > 50 ** 2
            if far and m["h"][k] != self.m["h"][k]:
                self.assertAlmostEqual(m["h"][k], m["f"][k], places=6)     # only hollows filled to their brim
        self.assertEqual(m["ocean"], self.m["ocean"])
        self.assertEqual(r["towns"]["gone"], [])
        self.assertEqual(r["coast"], dict(new_land_km2=0, new_sea_km2=0))

    def test_land_and_sea(self):
        c = self.spot(lambda c: self.m["h"][c] < -0.25)
        d, r = self.edit(self.w, "isle", "land", [(self.m["x"][c], self.m["y"][c])], reach=50)
        self.ok(d)
        self.assertFalse(G.load(d, "mesh.json")["ocean"][c])
        self.assertGreater(r["coast"]["new_land_km2"], 2000)
        town = next(f["properties"] for f in G.load(self.w, "features.geojson")["features"] if f["properties"]["kind"] == "settlement")
        c = town["cell"]
        d, r = self.edit(self.w, "bay", "sea", [(self.m["x"][c], self.m["y"][c])], reach=30)
        self.ok(d)
        self.assertIn(town["name"], r["towns"]["gone"])
        self.assertTrue(G.load(d, "mesh.json")["ocean"][c])

    def test_coast_moves_and_rivers_follow(self):
        m = self.m
        c = self.spot(lambda c: m["river"][c] and not m["ocean"][c] and m["rcv"][c] >= 0 and m["ocean"][m["rcv"][c]])
        d, r = self.edit(self.w, "out", "coast", [(m["x"][c], m["y"][c])], by=40, reach=100)
        self.ok(d)
        n = G.load(d, "mesh.json")
        self.assertGreater(r["coast"]["new_land_km2"], 500)
        self.assertTrue(n["river"][c])
        self.assertFalse(n["ocean"][m["rcv"][c]])       # the old mouth is inland now, and the river goes on to the sea
        self.assertTrue(n["river"][n["rcv"][c]])
        d, r = self.edit(self.w, "in", "coast", [(m["x"][c], m["y"][c])], by=-30, reach=100)
        self.ok(d)
        self.assertGreater(r["coast"]["new_sea_km2"], 500)
        self.assertEqual(r["coast"]["new_land_km2"], 0)

    def test_reroute_a_drawn_river(self):
        m = G.load(self.i, "mesh.json")
        d, r = self.edit(self.i, "bend", "river", [(450, 400), (420, 700), (450, 980)])
        self.ok(d)
        n = G.load(d, "mesh.json")
        near = lambda q, x, y: any(q["river"][c] and not q["ocean"][c] and (q["x"][c] - x) ** 2 + (q["y"][c] - y) ** 2 < 900      # noqa: E731
                                   for c in range(len(q["x"])))
        self.assertTrue(near(m, 750, 610) and near(n, 430, 800))
        self.assertFalse(near(n, 750, 610))             # the bed it left is dry
        self.assertTrue(near(n, 330, 240))              # its upper course stays

    def test_uphill_and_circles_are_refused(self):
        m = self.m
        low = self.spot(lambda c: m["river"][c] and not m["ocean"][c] and m["lake"][c] < 0 and m["h"][c] < 0.05)
        up = low
        for _ in range(30):
            more = [c for c in range(len(m["x"])) if m["rcv"][c] == up and m["river"][c]]
            if not more:
                break
            up = more[0]
        with self.assertRaises(ValueError):
            E.run(self.w, self.out("no"), E.make_edit("river", [(m["x"][low], m["y"][low]), (m["x"][up], m["y"][up])]))
        self.assertFalse(os.path.exists(self.out("no")))

    def test_undo_and_list(self):
        c = self.spot(lambda c: not self.m["ocean"][c])
        p = "%g,%g" % (self.m["x"][c], self.m["y"][c])
        a, b = self.out("a"), self.out("b")
        text = self.cli("edit", self.w, "raise", p, "--by", "900", "--out", a)
        self.assertIn("1 edit in its recipe", text)
        self.cli("edit", a, "lower", p, "--by", "300", "--out", b)
        self.assertEqual(len(E.listing(b)), 2)
        self.cli("edit", b, "undo", "--in-place")
        for fn in G.FILES:
            self.assertEqual(data(a, fn), data(b, fn), fn)
        self.cli("edit", b, "undo", "--in-place")
        for fn in G.FILES:
            self.assertEqual(data(self.w, fn), data(b, fn), fn)
        self.assertIn("no edits", self.cli("edit", b, "list"))

    def test_lakes_and_keep_rivers(self):
        m = self.m
        c = self.spot(lambda c: not m["ocean"][c] and m["lake"][c] < 0 and m["h"][c] > 0.2 and not any(
            m["ocean"][c + i + j * m["nx"]] for i in range(-5, 6) for j in range(-5, 6)))
        at = [(m["x"][c], m["y"][c])]
        d, r = self.edit(self.w, "dry", "lower", at, by=2500, reach=60)
        self.assertEqual(r["lakes"]["new"], [])
        self.ok(d)
        d, r = self.edit(self.w, "wet", "lower", at, by=2500, reach=60, lakes=True)
        self.assertTrue(r["lakes"]["new"] or r["lakes"]["changed"])
        self.ok(d)
        c = self.spot(lambda c: m["river"][c] and not m["ocean"][c] and m["lake"][c] < 0 and m["acc"][c] > 60)
        d, r = self.edit(self.w, "gorge", "raise", [(m["x"][c], m["y"][c])], by=1500, reach=60, keep_rivers=True)
        self.ok(d)
        n = G.load(d, "mesh.json")
        self.assertTrue(n["river"][c])
        self.assertLess(n["h"][c], self.m["h"][c] + 0.05)

    def test_filled_outline(self):
        e = E.make_edit("land", [(500, 850), (600, 850), (600, 950), (500, 950)], reach=8, fill=True)
        E.run(self.w, self.out("box"), e)
        self.ok(self.out("box"))
        n = G.load(self.out("box"), "mesh.json")
        inside = [c for c in range(len(n["x"])) if 505 < n["x"][c] < 595 and 855 < n["y"][c] < 945]
        self.assertFalse(any(n["ocean"][c] for c in inside))

    def test_bad_input(self):
        for a, k in ((("raise", [(1, 1)]), {}), (("raise", [(1, 1)]), dict(by=-5)), (("river", [(1, 1)]), {}),
                     (("land", [(1, 1)]), dict(by=5)), (("land", [(1, 1), (2, 2)]), dict(fill=True)), (("coast", []), dict(by=5))):
            with self.assertRaises(ValueError):
                E.make_edit(*a, **k)
        with self.assertRaises(ValueError):
            E.place(self.w, "Nowhere At All")
        name = next(f["properties"]["name"] for f in G.load(self.w, "features.geojson")["features"] if f["properties"]["kind"] == "land")
        self.assertEqual(len(E.place(self.w, name)), 2)

    def test_shapes_from_a_file(self):
        geo = lambda *p: [[x * 1000.0, (1000 - y) * 1000.0] for x, y in p]      # noqa: E731
        path = os.path.join(self.tmp, "plan.geojson")
        ring = geo((500, 850), (600, 850), (600, 950), (500, 950), (500, 850))
        with open(path, "w") as f:
            json.dump(dict(type="FeatureCollection", features=[
                dict(type="Feature", properties={}, geometry=dict(type="Polygon", coordinates=[ring])),
                dict(type="Feature", properties={}, geometry=dict(type="Point", coordinates=geo((430, 900))[0]))]), f)
        a, b, c = self.out("file"), self.out("typed"), self.out("typed2")
        self.assertIn("2 edits", self.cli("edit", self.w, "land", path, "--reach", "20", "--out", a))
        self.cli("edit", self.w, "land", "500,850", "600,850", "600,950", "500,950", "--fill", "--reach", "20", "--out", b)
        self.cli("edit", b, "land", "430,900", "--reach", "20", "--out", c)
        for fn in G.FILES:
            self.assertEqual(data(a, fn), data(c, fn), fn)
        for at in ([-97.7, 30.3], [10.5, 20.5], [640, 480], [2000000, 10]):        # degrees, pixels, off the map
            with open(path, "w") as f:
                json.dump(dict(type="Point", coordinates=at), f)
            with self.assertRaises(ValueError):
                E.shapes(self.w, path)

    def test_maps_made_from_a_world_follow(self):
        w, box = self.out("fw"), ["250,250", "330,300"]
        shutil.copytree(self.w, w)
        kid, plates, hexes = self.out("kid"), self.out("plates"), self.out("hexes")
        self.cli("zoom", w, "--window", "200,200,400,400", "--cells", "2500", "--out", kid)
        self.cli("gen", "tectonic", "--parent", w, "--fit", "--out", plates)
        self.cli("gen", "realms", "--parent", w, "--out", hexes)
        for d in (kid, plates, hexes):
            self.assertIn("nothing changed", self.cli("remake", d))
        w2 = self.out("fw2")
        self.cli("edit", w, "raise", *(box + ["--by", "2500", "--out", w2]))
        for d in (kid, plates, hexes):                      # from the edited copy
            self.assertIn("files changed", self.cli("remake", d, "--parent", w2))
            self.assertNotIn("FAIL", self.cli("check", d, "--no-labels") if d == kid else self.cli("check", d))
        fresh = self.out("kid2")
        self.cli("zoom", w2, "--window", "200,200,400,400", "--cells", "2500", "--out", fresh)
        for fn in G.FILES:
            self.assertEqual(data(kid, fn), data(fresh, fn), fn)
        self.cli("edit", w2, "undo", "--in-place")          # and after a change in place
        self.assertIn("files changed", self.cli("remake", kid))
        self.assertFalse([p for p in os.listdir(self.tmp) if p.startswith(".remake")])

    def test_rename_an_edited_world(self):
        c = self.spot(lambda c: self.m["h"][c] < -0.25)
        d, _ = self.edit(self.w, "ren", "land", [(self.m["x"][c], self.m["y"][c])])
        before = data(d, "mesh.json")
        self.cli("names", d, "--style", "soft")
        self.assertEqual(before, data(d, "mesh.json"))
        self.ok(d)

    def test_hook_worlds_can_be_made_again(self):
        """regenerate left out the sea level of a --hook preset, so `check` failed and an edit had no base."""
        d = self.out("hook")
        self.cli("gen", "world", "--seed", "4", "--cells", "2000", "--hook", "archipelago", "--out", d)
        self.assertTrue(next(b for b in G.check(d) if b[0] == 4)[2])


if __name__ == "__main__":
    unittest.main()
