"""An imported world answers like the original: climate, currents, town sites, distances (wishlist W3, W4, W7)."""
import json
import math
import os
import shutil
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "scripts"))
import mpw_export  # noqa: E402
import mpw_gen as G  # noqa: E402
import mpw_human  # noqa: E402
import mpw_import as I  # noqa: E402
import mpw_more  # noqa: E402
import mpw_path  # noqa: E402
import mpw_render  # noqa: E402

CELLS = 6000


def koppen(d):
    rc, m = G.load(d, "recipe.json"), G.load(d, "mesh.json")
    return m, mpw_render.koppen_cells(rc, m)


def sites(d, ranks=("city", "town", "village")):
    m = G.load(d, "mesh.json")
    return [(m["x"][f["properties"]["cell"]], m["y"][f["properties"]["cell"]])
            for f in G.load(d, "features.geojson")["features"]
            if f["properties"]["kind"] == "settlement" and f["properties"]["rank"] in ranks]


class Analysis(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.t = tempfile.mkdtemp(prefix="mpw-ia-")
        cls.w = os.path.join(cls.t, "w")
        G.gen_world(7, CELLS, cls.w, climate_opts=dict(G.CLIMATE_DEFAULT))
        # the same map with its towns taken off, as another tool might export it
        cls.bare = os.path.join(cls.t, "bare")
        os.mkdir(cls.bare)
        for n in ("recipe.json", "heights.png", "heights.pgw"):
            shutil.copy(os.path.join(cls.w, n), cls.bare)
        fc = G.load(cls.w, "features.geojson")
        fc["features"] = [f for f in fc["features"] if f["properties"]["kind"] != "settlement"]
        G.dump(os.path.join(cls.bare, "features.geojson"), fc)
        cls.src = [os.path.join(cls.bare, n) for n in ("heights.png", "features.geojson")]
        cls.i = os.path.join(cls.t, "i")
        cls.r = I.run_import(cls.src, cls.i, cells=CELLS)
        cls.big = os.path.join(cls.t, "big")
        cls.rbig = I.run_import(cls.src, cls.big, cells=CELLS, km=3000, lat_top=60, lat_bottom=0)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.t, True)

    def test_climate_agrees(self):
        A, ka = koppen(self.w)
        B, kb = koppen(self.i)
        g = G.Grid(A["x"], A["y"], A["sp"])
        n = group = exact = 0
        for c, k in enumerate(kb):
            o = ka[g.near(B["x"][c], B["y"][c], 1)[0][1]]
            if k and o:
                n, group, exact = n + 1, group + (k[0] == o[0]), exact + (k == o)
        self.assertGreater(n, 1500)
        self.assertGreaterEqual(group / n, 0.85)
        self.assertGreaterEqual(exact / n, 0.72)

    def test_currents_agree(self):
        """Every current on the original has one of the same kind close by on the import."""
        a, b = [mpw_render.current_arrows(G.load(d, "recipe.json"), G.load(d, "mesh.json"), (0, 0, 1.0, 1000.0))
                for d in (self.w, self.i)]
        self.assertGreater(len(a), 10)
        hit = sum(any(p[0] == q[0] and math.dist(p[1], q[1]) < 60 for q in b) for p in a)
        self.assertGreaterEqual(hit / len(a), 0.85)

    def test_town_sites_agree(self):
        m = G.load(self.w, "mesh.json")
        reach = max(mpw_human.SPACING_WORLD, 3 * m["sp"])
        old, new = sites(self.w, ("city", "town")), sites(self.i)
        self.assertGreaterEqual(sum(any(math.dist(p, q) <= reach for q in new) for p in old) / len(old), 0.9)
        old = sites(self.w)
        self.assertGreaterEqual(sum(any(math.dist(p, q) <= reach / 2 for q in old) for p in new) / len(new), 0.5)

    def test_stated_width_scales_time_and_ground(self):
        self.assertEqual((self.r["layers"]["scale"], self.rbig["layers"]["scale"]), ("filled in", "stated"))
        self.assertEqual(G.load(self.big, "recipe.json")["params"]["km_per_unit"], 3.0)
        self.assertNotIn("km_per_unit", G.load(self.i, "recipe.json")["params"])
        hours = []
        for d in (self.i, self.big):
            m = G.load(d, "mesh.json")
            m["h"] = [0.001 if h > 0 else h for h in m["h"]]        # flat, so only distance counts
            rc = G.load(d, "recipe.json")
            M = mpw_path.MeshGraph(m, mpw_human.neighbours(m), rc["params"]["river_threshold"], rc["extent"], "walk")
            a = M.nodes[len(M.nodes) // 2]
            b = next(q for q in M.nb[a] if q in M.ok)
            hours.append(M.step(a, b))
        self.assertAlmostEqual(hours[1] / hours[0], 3.0, places=6)
        self.assertEqual([mpw_export.load_heights(d)[2] for d in (self.i, self.big)],
                         [(1000000.0, 1000000.0), (3000000.0, 3000000.0)])
        st = mpw_render.STYLES["topographic"]
        frame = (0.0, 0.0, 1.0, 1000.0)
        _, b1, k1 = mpw_render.scale_bar(frame, G.load(self.i, "recipe.json"), dict(st, font="serif"))
        _, b3, k3 = mpw_render.scale_bar(frame, G.load(self.big, "recipe.json"), dict(st, font="serif"))
        self.assertAlmostEqual((b1[2] - b1[0] - 20) / k1, 3 * (b3[2] - b3[0] - 20) / k3, places=6)

    def test_a_wide_map_keeps_its_town_count_in_bounds(self):
        self.assertLessEqual(self.rbig["settlements"], I.MAX_PLACES)
        self.assertGreater(self.rbig["settlements"], self.r["settlements"])

    def test_child_map_keeps_the_scale(self):
        out = os.path.join(self.t, "child")
        G.gen_region(self.big, (300, 300, 600, 600), 3000, out)
        self.assertEqual(G.load(out, "recipe.json")["params"]["km_per_unit"], 3.0)
        self.assertEqual(G.load(out, "mesh.json")["kmu"], 3.0)

    def test_latitudes_follow_the_width(self):
        self.assertEqual(I._band(None, None, None), (60.0, 0.0))
        self.assertEqual(I._band(None, None, 20.0), (50.0, 30.0))
        self.assertEqual(I._band(60, None, 9.0), (60, 51.0))
        self.assertEqual(I._band(None, 10, 9.0), (19.0, 10))
        self.assertEqual(I._band(None, None, 200.0), (90.0, -90.0))
        with self.assertRaises(ValueError):
            I.run_import(self.src, os.path.join(self.t, "x"), cells=1000, km=0.5)

    def test_degrees_give_the_scale(self):
        p = os.path.join(self.t, "deg.geojson")
        ring = [[2, 42], [8, 42], [8, 48], [2, 48], [2, 42]]
        with open(p, "w", encoding="utf-8") as f:
            json.dump({"type": "FeatureCollection", "features": [
                {"type": "Feature", "properties": {}, "geometry": {"type": "Polygon", "coordinates": [ring]}}]}, f)
        r = I.run_import([p], os.path.join(self.t, "deg"), cells=1500, bbox=(0, 40, 10, 50))
        self.assertEqual(r["layers"]["scale"], "imported")
        self.assertAlmostEqual(r["km"], 10 * 111.2 * math.cos(math.radians(45)), delta=1)

    def test_realms_follow_the_coast_and_old_folders_still_check(self):
        for version, new in (("1.7.0", False), ("1.8.0", True)):
            out = os.path.join(self.t, "r" + version)
            mpw_more.gen_realms(1, out, self.w, version=version)
            with open(os.path.join(out, "map.svg"), encoding="utf-8") as f:
                self.assertEqual('class="coast"' in f.read(), new)


if __name__ == "__main__":
    unittest.main()
