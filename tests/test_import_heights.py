"""Heights estimated for an import that holds none (wishlist W6; bars from TESTS.md T-20261221-5)."""
import json
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_import import Base, CELLS, G, I, R, picture  # noqa: E402

PINK = (200, 40, 200)


def error(world, out):
    """(mean height, mean height in the original, mean error) over land both maps share, metres."""
    A, B = G.load(world, "mesh.json"), G.load(out, "mesh.json")
    near, got = G.Grid(A["x"], A["y"], A["sp"]), []
    for c, h in enumerate(B["h"]):
        o = near.near(B["x"][c], B["y"][c], 1)[0][1]
        if not B["ocean"][c] and not A["ocean"][o]:
            got.append((h * G.ELEV_LAND, A["h"][o] * G.ELEV_LAND))
    n = float(len(got))
    return sum(a for a, _ in got) / n, sum(b for _, b in got) / n, sum(abs(a - b) for a, b in got) / n


class Estimate(Base):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.w = os.path.join(cls.tmp, "w")
        G.gen_world(11, CELLS, cls.w)            # a seed that took no part in the fit
        p = os.path.join(cls.tmp, "flat.png")
        picture(cls.w, p)
        m, im = G.load(cls.w, "mesh.json"), R.load_image(p)
        near = G.Grid(m["x"], m["y"], m["sp"])
        rows = [bytearray(r) for r in im.rows]
        for y in range(im.h):
            for x in range(im.w):
                c = near.near((x + 0.5) * 1000.0 / im.w, (y + 0.5) * 1000.0 / im.h, 1)[0][1]
                if m["h"][c] * G.ELEV_LAND > 1500 and R.classify(*rows[y][3 * x:3 * x + 3]) != "water":
                    rows[y][3 * x:3 * x + 3] = bytes(PINK)
        cls.flat, cls.marked = p, os.path.join(cls.tmp, "marked.png")
        with open(cls.marked, "wb") as f:
            f.write(R.png_rgb_bytes(im.w, im.h, rows))

    def test_closer_than_the_placeholder_and_closer_still_with_marks(self):
        a, b = self.path("a"), self.path("b")
        r = I.run_import([self.flat], a, cells=CELLS)
        self.assertEqual(r["layers"]["heights"], "estimated")
        self.assertNotIn("mountains", r["layers"])
        q = I.run_import([self.marked], b, cells=CELLS, mountain_colour="#c828c8")
        self.assertEqual(q["layers"]["mountains"], "imported")
        old = G.load(a, "import.json")
        old["version"] = "import-1"
        I.build(old, self.path("old"), "1.8.0")
        (m0, true, e0), (m1, _, e1), (m2, _, e2) = (error(self.w, d) for d in (self.path("old"), a, b))
        self.assertLess(m0, 0.3 * true)
        self.assertTrue(0.5 * true < m1 < 1.5 * true, (m1, true))
        self.assertTrue(0.75 * true < m2 < 1.25 * true, (m2, true))
        self.assertLess(e1, 0.9 * e0)
        self.assertLess(e2, 0.75 * e1)
        self.bars(a)                             # the river bars and a byte-for-byte rebuild
        self.bars(b)
        self.bars(self.path("old"))              # a folder from before the estimate keeps its heights

    def test_every_drawn_river_runs_downhill(self):
        out = self.path("lines")
        r = I.run_import([os.path.join(self.w, "features.geojson")], out, cells=CELLS)
        m = G.load(out, "mesh.json")
        self.assertGreater(r["fit"]["cells"], 100)
        for c, t in enumerate(m["rcv"]):
            if m["river"][c] and t >= 0 and m["lake"][c] < 0:
                self.assertGreater(m["h"][c], m["h"][t] if m["lake"][t] < 0 else -1)

    def test_no_drawn_lake_is_lost(self):
        for f in ([self.flat], [os.path.join(self.w, "heights.png"), os.path.join(self.w, "features.geojson")]):
            out = self.path("k%d" % len(f))
            I.run_import(f, out, cells=CELLS)
            d, m = G.load(out, "import.json"), G.load(out, "mesh.json")
            nb = I.make_mesh(d["seed"], d["frame"][0], d["frame"][1], CELLS)["nb"]
            left = {c for c, v in enumerate(d["lake"]) if v and not m["ocean"][c]}
            self.assertTrue(left)
            while left:
                comp = [left.pop()]
                for c in comp:
                    for q in nb[c]:
                        if q in left:
                            left.remove(q)
                            comp.append(q)
                self.assertTrue(any(m["lake"][c] >= 0 for c in comp), (f, comp[:3], len(comp)))

    def test_bad_marks_are_refused(self):
        with self.assertRaisesRegex(ValueError, "matches no pixel"):
            I.run_import([self.flat], self.path("x"), cells=CELLS, mountain_colour="#00ff00", tol=5.0)
        with self.assertRaisesRegex(ValueError, "outside"):
            I.run_import([self.flat], self.path("x"), cells=CELLS, mountain_box=[(0, 0, 9999, 5)])


class Marks(Base):
    def island(self, *extra):
        sq = lambda a, b: [[[a, a], [b, a], [b, b], [a, b], [a, a]]]    # noqa: E731
        f = [dict(type="Feature", properties={}, geometry=dict(type="Polygon", coordinates=sq(100, 900)))]
        for kind, g in extra:
            f.append(dict(type="Feature", properties=dict(kind=kind), geometry=g))
        out = self.path("i%d" % len(os.listdir(self.tmp)))
        r = I.run_import([self.write("i.geojson", dict(type="FeatureCollection", features=f))], out, cells=1500,
                         bbox=(0, 0, 1000, 1000), units="m")
        m = G.load(out, "mesh.json")
        self.bars(out)

        def mean(x0, y0, x1, y1):                # box in map units, y south
            hs = [h for x, y, h in zip(m["x"], m["y"], m["h"]) if x0 <= x <= x1 and y0 <= y <= y1]
            return sum(hs) / len(hs) * G.ELEV_LAND
        return r, mean

    def test_polygon_line_and_point(self):
        for kind, g, box in (
                ("mountains", dict(type="Polygon", coordinates=[[[600, 600], [800, 600], [800, 800], [600, 800],
                                                                 [600, 600]]]), (620, 220, 780, 380)),
                ("ridge", dict(type="LineString", coordinates=[[600, 700], [800, 700]]), (620, 280, 780, 320)),
                ("peak", dict(type="Point", coordinates=[700, 700]), (680, 280, 720, 320))):
            r, mean = self.island((kind, g))
            self.assertEqual(r["layers"]["mountains"], "imported", kind)
            mirror = (1000 - box[2], 1000 - box[3], 1000 - box[0], 1000 - box[1])
            self.assertGreater(mean(*box), 1.3 * mean(*mirror), kind)

    def test_mountains_alone_are_not_land(self):
        f = dict(type="Feature", properties=dict(kind="mountains"),
                 geometry=dict(type="Polygon", coordinates=[[[0, 0], [1, 0], [1, 1], [0, 0]]]))
        with self.assertRaisesRegex(ValueError, "no land"):
            I.run_import([self.write("m.geojson", json.dumps(f))], self.path("m"), cells=1500)


if __name__ == "__main__":
    unittest.main()
