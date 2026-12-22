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
import mpw_render as R  # noqa: E402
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

    def drawn(self, gap=0):
        """Land in the sea, cut in two by a dashed line, with an islet, an island far out and specks of the same colour."""
        w, h, rows = 600, 400, []
        for y in range(h):
            row = bytearray()
            for x in range(w):
                c = (160, 200, 230)
                if 60 <= x < 460 and 50 <= y < 350 or 470 <= x < 482 and 180 <= y < 200 or 530 <= x < 590 and 20 <= y < 120:
                    c = (200, 210, 150)
                if 258 <= x < 262 and 50 <= y < 350 and y % 10 < 7 and not 180 <= y < 180 + gap:
                    c = (123, 45, 98)
                if (x // 3, y // 3) in ((40, 40), (45, 40), (120, 90)):
                    c = (123, 45, 98)
                row += bytes(c)
            rows.append(row)
        with open(self.path("p.png"), "wb") as f:
            f.write(T.R.png_rgb_bytes(w, h, rows))
        return self.path("p.png")

    def test_borders_read_from_a_picture(self):
        for gap in (0, 30):                                     # a town name may lie over the line
            r = I.run_import([self.drawn(gap)], self.path("p%d" % gap), cells=4000, border_colour="#7b2d62")
            self.assertEqual(r["layers"]["borders"], "read from the picture")
            d = "p%d" % gap
            realms = self.realms(d, "pr%d" % gap)
            self.assertEqual(len(realms), 3)                    # two halves and the island far out
            m, own = self.load(d, "mesh.json"), self.load("pr%d" % gap, "realms.json")["owner"]
            sides = ([], [])
            for i, o in enumerate(own):
                x, y = m["x"][i] * 0.6, m["y"][i] * 0.6
                if o >= 0 and 60 < x < 460:
                    sides[x > 260].append(o)
            most = [max(set(s), key=s.count) for s in sides]
            self.assertNotEqual(*most)
            for s, o in zip(sides, most):
                self.assertGreater(s.count(o) / len(s), 0.95)
            self.assertEqual([b for b in T.G.check(self.path(d)) if b[2] is False], [])
            self.assertEqual([b for b in M.check(self.path("pr%d" % gap)) if not b[2]], [])

    def places(self, *rows):
        with open(self.path("places.csv"), "w", encoding="utf-8", newline="") as f:
            f.write("\n".join(("kind,x,y,name,population",) + rows) + "\n")
        return self.path("places.csv")

    def test_names_listed_beside_a_picture(self):
        csv = self.places("realm,150,200,Westmark", "realm,360,200,Estmark", "realm,560,70,Westmark", "capital,100,300,Low Seat,",
                          "city,200,120,Big Town,90000", "town,400,300,Port,", "sea,30,30,Grey Sea,", "range,160,90,The Teeth,",
                          "lake,300,300,No Such Lake,")
        r = I.run_import([self.drawn(), csv], self.path("n"), cells=4000, border_colour="#7b2d62")
        self.assertEqual([r["layers"][k] for k in ("settlements", "names", "mountains")], ["imported"] * 3)
        realms = {x["name"]: x for x in self.realms("n", "nr")}
        self.assertEqual(set(realms), {"Westmark", "Estmark"})      # one name in two areas is one realm
        self.assertEqual(realms["Westmark"]["capital_name"], "Low Seat")    # marked, though it is not the largest
        self.assertEqual(realms["Estmark"]["capital_name"], "Port")
        m, k = self.load("n", "mesh.json"), 1000 / 600.0
        at = {f["properties"]["name"]: f["properties"] for f in self.load("n", "features.geojson")["features"]
              if f["properties"].get("name")}
        for name, x, y in (("Low Seat", 100, 300), ("Big Town", 200, 120), ("Port", 400, 300)):
            c = at[name]["cell"]
            self.assertLess(abs(m["x"][c] - x * k) + abs(m["y"][c] - y * k), 3 * m["sp"])
        self.assertIn(at["Grey Sea"]["kind"], ("sea", "ocean"))
        self.assertEqual(at["The Teeth"]["kind"], "range")
        self.assertTrue(any("near these names: No Such Lake" in n for n in r["notes"]), r["notes"])
        self.assertEqual([b for b in T.G.check(self.path("n")) if b[2] is False], [])

    def test_realms_grow_from_their_names(self):
        csv = self.places("realm,150,200,Westmark", "realm,360,200,Estmark", "realm,520,60,Far Isle",
                          "capital,240,300,Low Seat,", "capital,420,300,Port,", "city,100,100,Big Town,90000")
        r = I.run_import([self.drawn(), csv], self.path("s"), cells=4000)
        self.assertEqual(r["layers"]["borders"], "grown from the names")
        got = {x["name"]: x for x in self.realms("s", "sr")}
        self.assertEqual(set(got), {"Westmark", "Estmark", "Far Isle"})     # the last is written in the sea beside its island
        self.assertEqual(got["Westmark"]["capital_name"], "Low Seat")       # nearer to Westmark's name than Port is
        self.assertEqual(got["Estmark"]["capital_name"], "Port")
        self.assertNotIn("capital", got["Far Isle"])
        m, own = self.load("s", "mesh.json"), self.load("sr", "realms.json")["owner"]
        for name, x0, x1 in (("Westmark", 60, 200), ("Estmark", 330, 460), ("Far Isle", 530, 590)):
            mine = [own[i] == got[name]["id"] for i in range(len(own)) if own[i] >= 0 and x0 < m["x"][i] * 0.6 < x1]
            self.assertGreater(sum(mine) / len(mine), 0.95, name)
        self.assertEqual([b for b in T.G.check(self.path("s")) if b[2] is False], [])
        self.assertEqual([b for b in M.check(self.path("sr")) if not b[2]], [])
        self.assertEqual(len(self.realms("s", "s2", count=2)), 2)           # --count still shares out by towns
        r = I.run_import([self.drawn(), self.places("realm,150,200,West", "realm,150,201,Other")], self.path("t"), cells=2000)
        with self.assertRaisesRegex(ValueError, "same place"):
            self.realms("t", "tr")

    def test_a_list_with_a_mistake_names_the_line(self):
        pic = self.drawn()
        for row, said in (("town,900,20,Far", "line 2: 900,20 lies outside"), ("inn,90,90,Boar", "line 2: kind 'inn'"),
                          ("town,a,20,Far", "line 2: x, y"), ("realm,90,90,", "line 2: no name")):
            with self.assertRaisesRegex(ValueError, said):
                I.run_import([pic, self.places(row)], self.path("bad"), cells=2000)
        with self.assertRaisesRegex(ValueError, "goes after"):
            I.run_import([self.places("town,1,1,A"), pic], self.path("bad"), cells=2000)

    def test_a_colour_that_draws_no_border_is_refused(self):
        with self.assertRaises(ValueError):
            I.run_import([self.drawn()], self.path("no"), cells=2000, border_colour="#00ff00")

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
