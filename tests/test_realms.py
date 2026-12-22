"""Realms on an imported map: its own capitals and its own borders."""
import json
import os
import shutil
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, "..", "scripts"), HERE]
import mpw_import as I  # noqa: E402
import mpw_more as M  # noqa: E402
import test_import as T  # noqa: E402


def box(x0, y0, x1, y1):
    return [[[x0, y0], [x1, y0], [x1, y1], [x0, y1], [x0, y0]]]


def town(x, y, name, **k):
    return T.feature("Point", [x, y], name=name, kind="town", **k)


class Realms(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp, True)

    def path(self, *p):
        return os.path.join(self.tmp, *p)

    def load(self, folder, name):
        with open(self.path(folder, name), encoding="utf-8") as f:
            return json.load(f)

    def bring(self, name, features, **k):
        with open(self.path(name + ".geojson"), "w", encoding="utf-8") as f:
            json.dump({"type": "FeatureCollection", "features": features}, f)
        return I.run_import([self.path(name + ".geojson")], self.path(name), cells=1500, units="m", **k)

    def realms(self, parent, out, **k):
        M.gen_realms(1, self.path(out), self.path(parent), **M.realm_plan(self.path(parent), **k))
        self.assertEqual([b for b in M.check(self.path(out)) if not b[2]], [])
        return self.load(out, "realms.json")["realms"]

    def test_capitals_come_from_the_map(self):
        towns = [town(20 + 7 * i, 20 + 11 * (i % 4), "T%d" % i, population=100 * i) for i in range(9)]
        self.bring("a", [T.feature("Polygon", box(5, 5, 95, 70))] + towns)
        got = [r["capital_name"] for r in self.realms("a", "r1", count=3)]
        self.assertEqual(got[0], "T8")                              # the largest, whatever its site is worth
        self.assertEqual([r["capital_name"] for r in self.realms("a", "r2", capitals=["T2", "t5"])], ["T2", "T5"])
        with self.assertRaises(ValueError):
            self.realms("a", "r3", capitals=["Nowhere", "T2"])
        towns[1]["properties"]["capital"] = towns[2]["properties"]["capital"] = "yes"
        self.bring("b", [T.feature("Polygon", box(5, 5, 95, 70))] + towns)
        self.assertEqual([r["capital_name"] for r in self.realms("b", "r4")], ["T2", "T1"])

    def test_drawn_borders_are_kept(self):
        self.bring("c", [T.feature("Polygon", box(5, 5, 40, 70), name="West & Co", kind="country"),
                         T.feature("Polygon", box(40, 5, 95, 70), name="East", kind="country"),
                         town(60, 30, "Small", population=10), town(80, 60, "Big", population=90)])
        got = {r["name"]: r for r in self.realms("c", "r5")}
        self.assertEqual(set(got), {"West & Co", "East"})
        self.assertEqual(got["East"]["capital_name"], "Big")
        self.assertNotIn("capital", got["West & Co"])
        self.assertAlmostEqual(got["West & Co"]["cells"] / got["East"]["cells"], 35 / 55, delta=0.06)
        own, m = self.load("r5", "realms.json")["owner"], self.load("c", "mesh.json")
        self.assertFalse([c for c, o in enumerate(own) if o < 0 and not m["ocean"][c] and m["lake"][c] < 0])
        grown = self.realms("c", "r6", count=2)                     # a count asks for grown realms instead
        self.assertTrue(all(r["name"].startswith("Realm of") for r in grown))

    def test_many_countries_keep_apart_in_colour(self):
        self.bring("d", [T.feature("Polygon", box(5 + 15 * i, 5 + 15 * j, 20 + 15 * i, 20 + 15 * j), name="C%d%d" % (i, j),
                                   kind="country") for i in range(6) for j in range(4)])
        self.realms("d", "r7")
        d, m = self.load("r7", "realms.json"), self.load("d", "mesh.json")
        self.assertEqual(len(d["realms"]), 24)
        tint = [d["realms"][o]["tint"] if o >= 0 else None for o in d["owner"]]
        for c, o in enumerate(d["owner"][:-m["nx"]]):
            for q in (c + 1, c + m["nx"]):
                if o >= 0 and d["owner"][q] >= 0 and d["owner"][q] != o and (q != c + 1 or q % m["nx"]):
                    self.assertNotEqual(tint[c], tint[q])

    def test_borders_on_the_main_map(self):
        import mpw_borders as B
        import mpw_gen as G
        import mpw_render as R
        w, kid, r = self.path("w"), self.path("kid"), self.path("wr")
        G.gen_world(5, 3000, w, raster_px=128, version="1.21.0")
        G.gen_region(w, (300, 300, 700, 700), 2000, kid, raster_px=128, version="1.21.0")
        M.gen_realms(2, r, w, 5)
        m, own = self.load("w", "mesh.json"), self.load("wr", "realms.json")["owner"]
        g = G.Grid(m["x"], m["y"], m["sp"])
        segs = B.segments(m, own)
        self.assertGreater(len(segs), 50)
        for a, b in segs:                                       # two owners stand beside every piece
            x, y = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
            self.assertGreater(len({own[c] for _, c in g.near(x, y, 6)}), 1)
        joined = sum(len(ln) - (0 if closed else 1) for ln, closed in B.chains(segs))
        self.assertEqual(joined, len(segs))
        for d in (w, kid):
            svg, info = R.render_svg(d, "fantasy", realms=r)
            self.assertIn('class="borders"', svg)
            self.assertIn("realm border", info["legend"])
            self.assertTrue([x for x in info["labels"] if x["kind"] == "realm"])
            self.assertNotIn('class="borders"', R.render_svg(d, "fantasy")[0])
        with self.assertRaises(ValueError):                     # realms of another map
            G.gen_world(6, 3000, self.path("w6"), raster_px=128, version="1.21.0")
            R.render_svg(self.path("w6"), realms=r)

    def azgaar(self, states):
        rec = T.azgaar().split("\r\n")
        rec[14] = json.dumps([{"i": 0, "name": "Neutrals"}, {"i": 1, "name": "Upland"}, {"i": 2, "name": "Downland"},
                              {"i": 3, "name": "Gone", "removed": True}])
        if states:
            rec[5] = rec[5].replace("</svg>", '<g id="regions"><g id="statesBody"><path d="M0,0 L600,0 600,200 0,200 Z" '
                                    'fill="#abc" id="state1" /><path d="M0,0 L9,9" id="state-gap1" /><path fill="#cba" '
                                    'id="state2" d="M0,200 L600,200 600,400 0,400 Z" /></g></g></svg>')
        with open(self.path("a.map"), "w", encoding="utf-8", newline="") as f:
            f.write("\r\n".join(rec))
        return self.path("a.map")

    def test_states_of_an_azgaar_save(self):
        r = I.run_import([self.azgaar(True)], self.path("az"), cells=2000)
        self.assertEqual(r["layers"]["borders"], "imported")
        self.assertEqual({x["name"] for x in self.realms("az", "r8")}, {"Upland", "Downland"})
        r = I.run_import([self.azgaar(False)], self.path("ay"), cells=2000)
        self.assertNotIn("borders", r["layers"])
        self.assertTrue(any("no drawn states layer" in n for n in r["notes"]))

    def test_exported_cells_bring_the_states(self):
        def at(x, y):
            return [-10 + 30 * x / 600.0, 50 - 20 * y / 400.0]
        cells = []
        for i in range(12):
            for j in range(8):
                x, y = 50 * i, 50 * j
                ring = [at(*p) for p in ((x, y), (x + 50, y), (x + 50, y + 50), (x, y + 50), (x, y))]
                cells.append(T.feature("Polygon", [ring], id=len(cells), type="island", state=1 if i < 6 else 2))
        with open(self.path("cells.geojson"), "w", encoding="utf-8") as f:
            json.dump({"type": "FeatureCollection", "features": cells}, f)
        I.run_import([self.azgaar(False), self.path("cells.geojson")], self.path("ax"), cells=2000)
        self.assertEqual({x["name"] for x in self.realms("ax", "r9")}, {"Upland", "Downland"})


if __name__ == "__main__":
    unittest.main()
