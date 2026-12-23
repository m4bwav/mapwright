"""Lands that run off a region map, completed beyond its frame (gen drift --back): the coast, the cracks, the folder, words and pictures."""
import json
import math
import os
import shutil
import sys
import tempfile
import types
import unittest
import unittest.mock
import xml.etree.ElementTree as ET

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mpw                  # noqa: E402
import mpw_back as B        # noqa: E402
import mpw_beyond as Y      # noqa: E402
import mpw_gen as G         # noqa: E402
import mpw_import           # noqa: E402
import mpw_plates as P      # noqa: E402
from test_back import SVG, cli, drawn, load, read, save, texts      # noqa: E402

NX, NY = 60, 40
STILL = (0.0, 0.0, 0.0)


def wavy(y):
    """The middle of a strait that runs down the map."""
    return 30.0 + 3.0 * math.sin(y / 5.0)


def grown(z, seed=1, poles=(-1e9, 1e9), bond=None, apart=2.0):
    """Two lands on a map of 60 by 40 cells, the right one moved left until the strait is `apart` cells wide."""
    lab, n = B.pieces(z, NX, NY, 1.0, 50.0, None)
    at = {0: STILL, 1: (0.0, apart - 6.0, 0.0)}
    g = Y.Grown(lab, z, NX, NY, 1.0, (0.0, 0.0, float(NX), float(NY)), bond or list(range(n)), at, apart, seed, poles)
    g.sown()
    return g, lab


class Coasts(unittest.TestCase):
    """The old continent on its grid."""

    @classmethod
    def setUpClass(cls):
        cls.both = drawn(NX, NY, lambda x, y: x < wavy(y) - 3 and 6 < y, lambda x, y: x > wavy(y) + 3 and x < 56)
        cls.g, cls.lab = grown(cls.both)

    def test_the_frame_and_the_lands_it_cuts(self):
        ring = Y.rim(5, 4)
        self.assertEqual((ring[:5], len(ring), len(set(ring))), ([0, 1, 2, 3, 4], 14, 14))
        self.assertEqual(set(ring), {c for c in range(20) if c < 5 or c >= 15 or c % 5 in (0, 4)})
        self.assertEqual(sorted(Y.cut(self.lab, NX, NY)), [0, 1])       # the left one runs off to the left and below, the right one above and below
        self.assertEqual(Y.cut(drawn(NX, NY), NX, NY), {})              # a map of heights is no list of lands: nothing at 0 or more

    def test_a_strip_of_sea_along_the_frame_is_no_coast(self):
        self.assertEqual(Y.bared(self.both, NX, NY), (self.both, None))         # lands that run off the map, and one side at sea
        ring = drawn(NX, NY, lambda x, y: math.hypot((x - 15) / 13.0, (y - 20) / 18.0) < 1, lambda x, y: math.hypot((x - 44) / 14.0, (y - 20) / 18.0) < 1)
        self.assertIsNone(Y.bared(ring, NX, NY)[1])                             # two round islands that come close to it
        for k in (1, 2):                                                        # a border of 1 and of 2 cells
            at = [min(c % NX, NX - 1 - c % NX, c // NX, NY - 1 - c // NX) < k for c in range(NX * NY)]
            z, wide = Y.bared([-1200.0 if a else v for a, v in zip(at, self.both)], NX, NY)
            self.assertEqual(wide, [k, k, 0, k])
            self.assertEqual([v for a, v in zip(at, z) if not a], [v for a, v in zip(at, self.both) if not a])
            self.assertLessEqual(sum((v >= 0) != (o >= 0) for v, o in zip(z, self.both)), 6)
            self.assertEqual(sorted(Y.cut(B.pieces(z, NX, NY, 1.0, 50.0, None)[0], NX, NY)), [0, 1])

    def test_a_land_that_is_cut_along_a_line_goes_on_and_closes(self):
        g = self.g
        for k in (0, 1):
            mine = [c for c in range(g.nx * g.ny) if g.who[c] == k]
            self.assertGreater(len(mine), 40)
            self.assertLessEqual(max(g.off[c] for c in mine), g.far + 1e-9)
            whole = [a == k or b == k for a, b in zip(g.own, g.who)]
            self.assertEqual(len([p for p in P.pieces(whole, g.nx, g.ny) if len(p) > 3]), 1)          # it hangs on what the map shows
            for c in range(g.nx * g.ny):                                # and it ends in the sea, not at the end of the grid
                if whole[c]:
                    self.assertTrue(0 < c % g.nx < g.nx - 1 and 0 < c // g.nx < g.ny - 1)
        for k, places in g.spots().items():                             # nothing is made up where the map shows what there is
            for x, y in places:
                self.assertFalse(0.3 < x < NX - 0.3 and 0.3 < y < NY - 0.3, (k, x, y))

    def test_the_crack_goes_on_between_what_was_made_up(self):
        g = self.g
        lands = [a if a >= 0 else b for a, b in zip(g.own, g.who)]
        near = 0
        for c, k in enumerate(lands):
            if g.who[c] < 0:
                continue
            for o in (c - 1, c + 1, c - g.nx, c + g.nx):
                self.assertFalse(lands[o] >= 0 and lands[o] != k, "two lands touch at %d" % c)
            near += any(lands[c + i + j * g.nx] not in (-1, k) for i in range(-4, 5) for j in range(-4, 5) if 0 <= c + i + j * g.nx < len(lands))
        self.assertGreater(near, 5)                                     # yet they lie side by side out there as well

    def test_a_land_goes_on_along_the_coast_of_another(self):
        """The right land lay 8 cells further down, so its upper edge on the map cuts it where the coast of the left one still goes on."""
        z = drawn(NX, NY, lambda x, y: x < 28, lambda x, y: x > 34)
        lab, _ = B.pieces(z, NX, NY, 1.0, 50.0, None)
        at = {0: STILL, 1: (0.0, -4.0, 8.0)}

        def beside():
            g = Y.Grown(lab, z, NX, NY, 1.0, (0.0, 0.0, float(NX), float(NY)), [0, 1], at, 2.0, 1)
            g.sown()
            rows = [int(y - g.y0) for y in (2.5, 3.5, 4.5, 5.5)]
            return g, [next((i for i in range(int(28.5 - g.x0), int(44.5 - g.x0)) if g.who[j * g.nx + i] == 1), None) for j in rows], int(28.5 - g.x0)
        g, first, coast = beside()
        self.assertNotIn(None, first)                           # its ground lies there, one crack off the coast of the left one
        self.assertLessEqual(max(first) - coast, 4)
        self.assertGreaterEqual(min(first) - coast, 1)
        with unittest.mock.patch.object(Y, "BESIDE", 0.0):      # taken for sea that is known, it is a gulf, which the outer coast closes
            self.assertLessEqual(max(beside()[1]) - coast, 4)
            with unittest.mock.patch.object(Y, "CLOSE", 0.0):   # and which stays open without that
                self.assertGreaterEqual(min(beside()[1]) - coast, 5)

    def test_a_gulf_that_the_map_shows_stays_open(self):
        """Between two lands that hang together at the top the sea of today is seen from both, and neither can fill it."""
        z = drawn(NX, NY, lambda x, y: 6 < y and (x < 24 or y < 14 and x < 29), lambda x, y: 6 < y and (x > 36 or y < 14 and x > 33))
        lab, _ = B.pieces(z, NX, NY, 1.0, 50.0, None)
        g = Y.Grown(lab, z, NX, NY, 1.0, (0.0, 0.0, float(NX), float(NY)), [0, 1], {0: STILL, 1: (0.0, -2.0, 0.0)}, 2.0, 1)
        g.sown()
        for y in (18.5, 26.5, 34.5):
            self.assertLess(g.who[int(y - g.y0) * g.nx + int(29.5 - g.x0)], 0)

    def test_a_thin_arm_ends_early(self):
        """A block that the map shows, with a wide part, an arm 5 cells across, a second narrow land and an island made up beside it."""
        nx, ny = 80, 60
        own, who = [-1] * (nx * ny), [-1] * (nx * ny)
        for c in range(nx * ny):
            x, y = c % nx, c // nx
            if 10 <= x < 40 and 20 <= y < 50:
                own[c] = 0
            elif 40 <= x < 60 and 20 <= y < 50 or 60 <= x < 75 and 20 <= y < 25 or 66 <= x < 72 and 40 <= y < 46:
                who[c] = 0
            elif 10 <= x < 16 and 2 <= y < 8:
                own[c] = 1
            elif 16 <= x < 40 and 2 <= y < 8:
                who[c] = 1
        ends = [k == 0 and c % nx == 39 or k == 1 and c % nx == 15 for c, k in enumerate(own)]          # the frame cuts both on the right
        for c in range(nx * ny):                                        # a strip along the frame, past the end of the cut and beside the coast
            if c % nx in (40, 41) and 50 <= c // nx < 58:
                who[c] = 0
        g = types.SimpleNamespace(nx=nx, ny=ny, sp=1.0, long=100.0, own=own, bond=[0, 1], count=2, ends=ends)
        Y.Grown._trim(g, who)
        self.assertTrue(all(who[y * nx + x] == 0 for x in range(40, 60) for y in range(26, 44)))        # the wide part is there
        arm = [x for x in range(60, 80) if who[22 * nx + x] == 0]
        self.assertTrue(arm and max(arm) < 66, arm)                                                      # the arm goes on for a little only
        self.assertEqual([c for c, k in enumerate(who) if k == 0 and (c % nx >= 66 or c // nx >= 55)], [])      # no island, no tail
        end = [x for x in range(16, 80) if who[5 * nx + x] == 1]
        self.assertTrue(18 <= max(end) <= 16 + Y.CAP * 100, end)        # a narrow land gets a short end: its cut leaves no straight edge

    def test_no_island_is_made_up(self):
        with unittest.mock.patch.object(Y, "SWING", 0.4):               # so rough that the noise throws up islands
            for seed in (1, 2, 3):
                g, _ = grown(self.both, seed=seed)
                for k in (0, 1):
                    for part in P.pieces([a == k or b == k for a, b in zip(g.own, g.who)], g.nx, g.ny):
                        self.assertTrue(any(g.own[c] == k for c in part))

    def test_ground_that_was_taken_back_leaves_no_fringe(self):
        """A place beside ground that stays has a coast of its own only where the grid has one."""
        seen = 0
        with unittest.mock.patch.object(Y, "SWING", 0.4):
            g, _ = grown(self.both, seed=2)
            for c in sorted(g.gone):
                x, y = g.x0 + (c % g.nx + 0.5) * g.sp, g.y0 + (c // g.nx + 0.5) * g.sp
                for k in (0, 1):
                    f = g.grows(k, *B.put(g.back[k], x, y))
                    seen += f is not None
                    self.assertLessEqual(f or 0.0, 0.0)
        self.assertGreater(seen, 0)

    def test_lands_that_moved_as_one_have_no_crack(self):
        g, _ = grown(self.both, bond=[0, 0])
        lands = [a if a >= 0 else b for a, b in zip(g.own, g.who)]
        self.assertTrue(any(g.who[c] >= 0 and lands[c + 1] >= 0 and lands[c + 1] != lands[c] for c in range(len(lands) - 1)))

    def test_same_seed_same_coast_and_another_seed_another(self):
        self.assertEqual(grown(self.both)[0].who, self.g.who)
        self.assertNotEqual(grown(self.both, seed=2)[0].who, self.g.who)

    def test_no_land_beyond_a_pole(self):
        g, _ = grown(self.both, poles=(-3.0, 1e9))
        self.assertGreater(min(y for q in g.spots().values() for _, y in q), -3.0)
        self.assertLess(min(y for q in self.g.spots().values() for _, y in q), -3.0)

    def test_a_land_in_full_view_stays_as_it_is(self):
        g, lab = grown(drawn(NX, NY, lambda x, y: 6 < x < wavy(y) - 3 and 6 < y < 34, lambda x, y: x > wavy(y) + 3 and y < 34 and y > 6 and x < 54))
        self.assertEqual((Y.cut(lab, NX, NY), g.spots()), ({}, {}))


class Regions(unittest.TestCase):
    """Folders: a strait between two lands that run off the map, and an island that no land takes along."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp(prefix="mpw-test-beyond-")
        cls.at = lambda _, *p: os.path.join(cls.tmp, *p)
        cls.map, cls.past = os.path.join(cls.tmp, "map"), os.path.join(cls.tmp, "past")
        cls.picture = lambda _, name, land: cls.drawn(os.path.join(cls.tmp, name), land)
        cls.drawn(cls.map, lambda x, y: (y > 0.12 and x < cls.strait(y) - 0.09) or (y < 0.8 and cls.strait(y) + 0.09 < x) or math.hypot(x - 0.93, y - 0.95) < 0.045)
        cls.code, cls.said = cli("gen", "drift", "--back", "--parent", cls.map, "--out", cls.past)

    @staticmethod
    def strait(y):
        return 0.5 + 0.06 * math.sin(9.0 * y) + 0.15 * (y - 0.5)

    @staticmethod
    def drawn(folder, land, **kw):
        rows = [[int(42000 + 12000 * math.sin(9 * i / 120.0) * math.cos(7 * j / 90.0)) if land((i + 0.5) / 120.0, (j + 0.5) / 90.0) else 0 for i in range(120)] for j in range(90)]
        mpw.write_png_grey16(folder + ".png", rows)
        mpw_import.run_import([folder + ".png"], folder, **dict(dict(cells=2600, sea_value=1000, high_m=2500.0, km=5000.0, lat_top=50.0, title="The Strait"), **kw))

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def test_the_folder_passes_and_holds_the_wider_map(self):
        self.assertEqual(self.code, 0, self.said)
        bars = G.check(self.past)
        self.assertEqual([b for b in bars if not b[2]], [])
        self.assertEqual(sum(b[1].startswith("back: ") for b in bars), 5)
        dj, rc = load(self.past, "drift.json"), load(self.past, "recipe.json")
        s, t, m = dj["start"], dj["wide"], load(self.past, "mesh.json")
        self.assertEqual((dj["version"], s["beyond"], t["cut"]), (B.BEYOND, True, [0, 1]))
        self.assertTrue(15.0 < t["made"] < 70.0, t["made"])
        self.assertEqual((len(t["z"]), len(dj["lab"]), len(m["h"])), (t["nx"] * t["ny"],) * 3)
        self.assertEqual((t["mesh"]["frame"][0], max(t["mesh"]["frame"])), (rc["extent"][2] if "extent" in rc else t["mesh"]["frame"][0], 1000.0))
        self.assertAlmostEqual(t["km"], s["km"], delta=0.02 * s["km"])                                 # cells as large as before
        x0, y0, x1, y1 = t["inner"]
        self.assertAlmostEqual((x1 - x0) / (y1 - y0), s["mesh"]["frame"][0] / s["mesh"]["frame"][1], places=3)
        self.assertGreater(Y.kept(dj), B.KEPT)
        (top, low), (a, b) = s["band"], t["band"]                       # what lies on a latitude lies on it still
        self.assertAlmostEqual(a + (b - a) * y0 / t["mesh"]["frame"][1], top, places=2)
        self.assertAlmostEqual(a + (b - a) * y1 / t["mesh"]["frame"][1], low, places=2)
        km = rc["params"]["km_per_unit"] * t["mesh"]["frame"][0]                                       # and a kilometre is as long as before
        self.assertAlmostEqual(km * (x1 - x0) / t["mesh"]["frame"][0], 5000.0, delta=60.0)

    def test_what_was_made_up_ends_in_the_sea_and_moves_with_its_land(self):
        dj = load(self.past, "drift.json")
        t = dj["wide"]
        self.assertEqual([c for c in Y.rim(t["nx"], t["ny"]) if dj["lab"][c] >= 0], [])
        self.assertLess(max(d / float(n) for _, n, d in dj["ledger"]), B.CROSS)
        self.assertEqual(dj["beyond"], 0.0)                             # none of the old continent lies off the new map
        out = [c for c, k in enumerate(dj["lab"]) if k >= 0 and not (t["inner"][0] < c % t["nx"] * 1000.0 / (t["nx"] - 1) < t["inner"][2])]
        self.assertGreater(len(out), 20)
        self.assertTrue(all(t["z"][c] > 0 for c in out))

    def test_words_and_pictures_say_what_is_made_up(self):
        dj, story = load(self.past, "drift.json"), read(self.past, "history.txt")
        self.assertIn("Beyond the map: ", story)
        self.assertIn(" run off it. What lies beyond its frame is made up, %.0f percent of all land" % dj["wide"]["made"], story)
        self.assertNotIn("Cut off", story)
        self.assertIn(" percent of all land", self.said)
        self.assertIn("made up beyond the frame", load(self.past, "recipe.json")["import"]["layers"]["coast"])
        root = ET.parse(os.path.join(self.past, "plates.svg")).getroot()
        kinds = [g.get("class") for g in root.iter()]
        self.assertEqual((kinds.count("piece"), kinds.count("made"), kinds.count("frame"), kinds.count("alone")), (4, 4, 1, 1))
        said = " ".join(t for t in texts(os.path.join(self.past, "plates.svg")) if t)
        self.assertIn("dashed: the frame of the map, paler: made up", said)
        self.assertIn("grey: islands left out", said)
        strip = ET.parse(os.path.join(self.past, "history.svg")).getroot()
        self.assertEqual(sum(g.get("class") == "frame" for g in strip.iter()), 1)                      # on the last stage
        self.assertIn("the frame of the map; beyond it all is made up", " ".join(t for t in texts(os.path.join(self.past, "history.svg")) if t))

    def test_the_coast_runs_between_the_cells_and_not_along_them(self):
        """How far the drawn coast lies from the same line averaged over 3 cells, in cells and in the middle of all places: 0.08 to 0.09 where it
        was made up, and 0.13 to 0.15 when the ground jumps from high to deep between two cells."""
        dj = load(self.past, "drift.json")
        s, q = B.today(dj), dj["wide"]["inner"]
        M, off = mpw_import.make_mesh(s["mesh"]["seed"], *s["mesh"]["frame"], s["mesh"]["cells"]), []
        sp = M["sp"]
        for k in (0, 1):
            for ring in B.outline(M, s["z"], dj["lab"], k):
                line, left = [], 0.0
                for (x, y), (u, v) in zip(ring, ring[1:] + ring[:1]):
                    n, t = math.hypot(u - x, v - y), left
                    while t < n:
                        line.append((x + (u - x) * t / n, y + (v - y) * t / n))
                        t += 0.25 * sp
                    left = t - n
                for i, (x, y) in enumerate(line if len(line) > 48 else ()):
                    if max(q[0] - x, x - q[2], q[1] - y, y - q[3]) > 1.5 * sp:
                        near = [line[(i + j) % len(line)] for j in range(-6, 7)]
                        off.append(math.hypot(sum(p[0] for p in near) / 13 - x, sum(p[1] for p in near) / 13 - y) / sp)
        self.assertGreater(len(off), 400)
        self.assertLess(sorted(off)[len(off) // 2], 0.11)

    def test_a_range_that_is_cut_goes_on(self):
        s = B.start(self.map)[0]
        nx, ny = s["nx"], s["ny"]
        s["z"] = [v if v < 0 else 3000.0 if abs(c // nx - ny // 3) <= 2 else 150.0 for c, v in enumerate(s["z"])]
        t = B.result(s, 0)[1]["wide"]
        (W, H), (x0, y0, x1, y1), got = t["mesh"]["frame"], t["inner"], ([], [])
        for c, v in enumerate(t["z"]):
            x, y = c % t["nx"] * W / (t["nx"] - 1.0), c // t["nx"] * H / (t["ny"] - 1.0)
            if v >= 0 and x1 < x < x1 + 0.06 * W and y0 < y < y0 + 0.75 * (y1 - y0):
                got[abs((y - y0) / (y1 - y0) - 1 / 3.0) > 0.15].append(v)
        self.assertGreater(min(map(len, got)), 10)
        self.assertGreater(sum(got[0]) / len(got[0]), 2.5 * sum(got[1]) / len(got[1]))

    def test_the_names_of_lands_stand_inside_the_frame(self):
        dj = load(self.past, "drift.json")
        x0, y0, x1, y1 = dj["wide"]["inner"]
        for p in dj["pieces"]:
            self.assertTrue(x0 < p["spot"][0] < x1 and y0 < p["spot"][1] < y1, p)

    def test_same_map_same_bytes(self):
        B.gen_back(self.at("again"), self.map, version=load(self.past, "recipe.json")["tool_version"])
        for fn in G.FILES + ("drift.json", "history.svg", "plates.svg", "history.txt", "import.json"):
            with open(os.path.join(self.past, fn), "rb") as a, open(self.at("again", fn), "rb") as b:
                self.assertEqual(a.read(), b.read(), fn)

    def test_it_can_be_left_at_the_frame(self):
        code, said = cli("gen", "drift", "--back", "--no-beyond", "--parent", self.map, "--out", self.at("plain"))
        self.assertEqual(code, 0, said)
        dj, was = load(self.at("plain"), "drift.json"), load(self.past, "drift.json")
        self.assertNotIn("wide", dj)
        self.assertIn("Cut off: 2 of the 2 lands end at the edge of the map", said)
        self.assertNotIn("Beyond the map", said)
        self.assertEqual([b for b in B.bars(self.at("plain")) if not b[1]], [])
        self.assertEqual([p["name"] for p in dj["pieces"]], [p["name"] for p in was["pieces"]])        # the fit looks at the map alone
        self.assertEqual([e["age"] for e in dj["seas"]], [e["age"] for e in was["seas"]])
        code, said = cli("gen", "drift", "--no-beyond", "--out", self.at("no"))
        self.assertNotEqual(code, 0)
        self.assertIn("--no-beyond goes with --back", said)

    def test_a_picture_with_a_border_gives_the_same_lands(self):
        """The same map with a line of sea all around it, as heights.png of a region has."""
        self.picture("framed", lambda x, y: min(x, 1 - x, y, 1 - y) > 0.012 and ((y > 0.12 and x < self.strait(y) - 0.09) or (y < 0.8 and self.strait(y) + 0.09 < x)))
        framed, plain = (B.start(self.at(n))[0] for n in ("framed", "map"))
        self.assertEqual((framed["bare"], "bare" in plain), ([1, 1, 1, 1], False))
        z, dj, _ = B.result(framed, 0)
        self.assertEqual(dj["wide"]["cut"], [0, 1])
        self.assertAlmostEqual(dj["wide"]["made"], load(self.past, "drift.json")["wide"]["made"], delta=8.0)
        cli("gen", "drift", "--back", "--parent", self.at("framed"), "--out", self.at("unframed"))
        self.assertIn("Along its frame the map shows a strip of sea, as a picture with a border does. It is taken for no coast", read(self.at("unframed", "history.txt")))
        self.assertNotIn("a strip of sea", read(os.path.join(self.past, "history.txt")))
        self.assertEqual([b for b in B.bars(self.at("unframed"), determinism=False) if not b[1]], [])

    def test_a_folder_without_the_key_stays_as_it_was(self):
        s, _ = B.start(self.map)
        self.assertIs(s.pop("beyond"), True)
        _, dj, _ = B.result(s)
        self.assertEqual((dj["version"], "wide" in dj), (B.VERSION, False))

    def test_a_map_that_shows_its_lands_in_full_gets_no_wider_one(self):
        self.picture("full", lambda x, y: 0.05 < y < 0.95 and (0.05 < x < self.strait(y) - 0.09 or self.strait(y) + 0.09 < x < 0.95))
        B.gen_back(self.at("fullpast"), self.at("full"))
        dj = load(self.at("fullpast"), "drift.json")
        self.assertEqual((dj["start"]["beyond"], "wide" in dj), (True, False))
        self.assertEqual([b for b in B.bars(self.at("fullpast")) if not b[1]], [])

    def test_land_on_every_side_and_a_pole_near_by(self):
        self.drawn(self.at("polar"), lambda x, y: abs(x - self.strait(y)) > 0.08, km=5000.0, lat_top=80.0, lat_bottom=None)
        B.gen_back(self.at("polarpast"), self.at("polar"))
        dj = load(self.at("polarpast"), "drift.json")
        self.assertLessEqual(dj["wide"]["band"][0], 90.0)
        self.assertGreater(dj["wide"]["band"][0], 80.0)
        t = dj["wide"]
        self.assertEqual([c for c in Y.rim(t["nx"], t["ny"]) if dj["lab"][c] >= 0], [])                # the land ends before the pole
        self.assertEqual([b for b in B.bars(self.at("polarpast")) if not b[1]], [])

    def test_the_bar_sees_a_map_that_lies_wrong(self):
        d = self.at("wrong")
        shutil.copytree(self.past, d)
        dj = load(d, "drift.json")
        step = dj["wide"]["mesh"]["frame"][0] / (dj["wide"]["nx"] - 1.0)
        dj["wide"]["inner"] = [v + 3 * step * (i % 2 == 0) for i, v in enumerate(dj["wide"]["inner"])]
        save(d, "drift.json", dj)
        self.assertIn("back: inside its frame the wider map is the map of today", [b[0] for b in B.bars(d, False) if not b[1]])

    def test_ranges_keep_their_place(self):
        dj = dict(start=dict(nx=5, ny=4), wide=dict(nx=9, ny=8, mesh=dict(frame=[8.0, 7.0]), inner=[2.0, 2.0, 6.0, 5.0]))
        got = Y.named([dict(name="Spine", kind="range", cells=[0, 6, 19])], dj)
        self.assertEqual(got, [dict(name="Spine", kind="range", cells=[20, 30, 51])])


if __name__ == "__main__":
    unittest.main()
