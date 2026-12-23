"""Lands put together again (gen drift --back): motions, pieces, breaks with a known answer, the South Atlantic, folders, bars."""
import base64
import contextlib
import io
import json
import math
import os
import random
import shutil
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
import zlib

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts"))
import mpw                  # noqa: E402
import mpw_back as B        # noqa: E402
import mpw_drift as D       # noqa: E402
import mpw_edit             # noqa: E402
import mpw_gen as G         # noqa: E402
import mpw_geology as T     # noqa: E402
import mpw_import           # noqa: E402
import mpw_strip            # noqa: E402

SVG = "{http://www.w3.org/2000/svg}"
# South America and Africa on an equal-area map about 8 S 20 W, 73 by 63 cells of 200 km (coasts of Natural Earth, public domain)
ATLANTIC = ("c-p0r!41P83`Idir8hQc*65AV$O>Jcvt$&cF2IpPife!DTq^Zaq@ZW~{f&upzgKt~(Frew^6nEd4Lu<`Vb>Hjg9EUVsuQU?lBxr#+A|ziHKHYND5D3}sqUq#"
            "DA5Mhh>{b}2n&V)`v_=|``Mb$XX{Mj5A!YK4vF>zU^_0Wa;N4{AE>h$eGe{>(b+9vs=~H_mA4|0c*_EjQ)yth88|;?fG72UB7qE&^>Y_7+x4N7L97biz%_%r"
            "!Ob9^KXEgvU+TsEvp(vNlRN")


def load(d, name):
    with open(os.path.join(d, name), encoding="utf-8") as f:
        return json.load(f)


def save(d, name, data):
    with open(os.path.join(d, name), "w", encoding="utf-8", newline="\n") as f:
        json.dump(data, f)


def read(*path):
    with open(os.path.join(*path), encoding="utf-8") as f:
        return f.read()


def cli(*args):
    """(exit code, what it printed)."""
    out = io.StringIO()
    code = 0
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
        try:
            mpw.main(list(args))
        except SystemExit as e:
            code = e.code if isinstance(e.code, int) else 1
            if isinstance(e.code, str):
                out.write(e.code)
    return code, out.getvalue()


def texts(path, kind=None):
    return [t.text for t in ET.parse(path).getroot().iter(SVG + "text") if kind is None or t.get("class") == kind]


def drawn(nx, ny, *lands):
    """Heights of a map by hand: lands as tests of a place, the first that holds gives its number + 1 hundred metres."""
    return [next((100.0 * (k + 1) for k, f in enumerate(lands) if f(c % nx + 0.5, c // nx + 0.5)), -3000.0) for c in range(nx * ny)]


def shapes_of(z, nx, ny, km, plate=None):
    lab, n = B.pieces(z, nx, ny, 1.0, km, plate)
    return [B.Shape(i, lab, z, nx, ny, 1.0, km, bool(plate)) for i in range(n)], lab


class Motions(unittest.TestCase):
    """Turns and shifts of the plane."""

    def test_after_undo_share_and_nearest(self):
        r = random.Random(4)
        for _ in range(40):
            g, h = [(r.uniform(-1.5, 1.5), r.uniform(-90, 90), r.uniform(-90, 90)) for _ in range(2)]
            p = r.uniform(0, 99), r.uniform(0, 99)
            self.assertLess(math.dist(B.put(B.after(g, h), *p), B.put(g, *B.put(h, *p))), 1e-9)
            self.assertLess(math.dist(B.put(B.undo(g), *B.put(g, *p)), p), 1e-9)
            half = B.share(g, 0.5)
            self.assertLess(math.dist(B.put(half, *B.put(half, *p)), B.put(g, *p)), 1e-6)       # two halves are the whole
            pts = [(r.uniform(0, 99), r.uniform(0, 99)) for _ in range(8)]
            again = B.nearest([(q, B.put(g, *q)) for q in pts])
            self.assertLess(max(abs(a - b) for a, b in zip(again, g)), 1e-6)

    def test_where_gives_today_and_the_break(self):
        inner, outer = (0.2, 5.0, 1.0), (-0.1, 3.0, 8.0)
        way = [(outer, 40.0), (inner, 15.0)]
        self.assertEqual(B.where(way, 0.0), B.STILL)
        for a, b in zip(B.where(way, 40.0), B.after(outer, inner)):
            self.assertAlmostEqual(a, b)
        at20 = B.where(way, 20.0)                                       # the later sea is closed, the first one half open
        self.assertAlmostEqual(at20[0], 0.5 * outer[0] + inner[0])


class Pieces(unittest.TestCase):
    def test_a_narrow_neck_parts_two_lands_and_a_wide_one_does_not(self):
        two = lambda neck: drawn(60, 30, lambda x, y: 4 < x < 24 and 5 < y < 25, lambda x, y: 34 < x < 54 and 5 < y < 25,     # noqa: E731
                                 lambda x, y: 24 <= x <= 34 and abs(y - 15) < neck)
        self.assertEqual(B.pieces(two(1.5), 60, 30, 1.0, 100.0)[1], 2)
        self.assertEqual(B.pieces(two(8.0), 60, 30, 1.0, 100.0)[1], 1)

    def test_a_line_through_a_strait_frees_an_island(self):
        z = [500.0 if 5 <= c % 60 < 35 or 40 <= c % 60 < 45 and 10 <= c // 60 < 15 else -3000.0 for c in range(1800)]
        for x, count in ((None, 1), (37, 2), (2, 1)):                                   # none, one in the strait, one on the other side
            lab, n = B.pieces(z, 60, 30, 1.0, 20.0, cut={j * 60 + x for j in range(2, 28)} if x else ())
            self.assertEqual((n, lab[12 * 60 + 42]), (count, count - 1))

    def test_islands_ride_along_or_are_not_there_yet(self):
        z = drawn(60, 30, lambda x, y: 4 < x < 24 and 5 < y < 25, lambda x, y: 25 < x < 27 and 9 < y < 11, lambda x, y: 50 < x < 52 and 9 < y < 11)
        lab, n = B.pieces(z, 60, 30, 1.0, 100.0)
        self.assertEqual((n, lab[10 * 60 + 26], lab[10 * 60 + 51], lab[0]), (1, 0, -3, -1))

    def test_plates_say_what_the_pieces_are(self):
        z = drawn(60, 30, lambda x, y: 4 < x < 54 and 5 < y < 25)
        lab, n = B.pieces(z, 60, 30, 1.0, 100.0, [int(c % 60 >= 20) for c in range(1800)])
        self.assertEqual((n, lab[15 * 60 + 10], lab[15 * 60 + 40]), (2, 1, 0))      # the larger one comes first


class Breaks(unittest.TestCase):
    """Fits with an answer known without the code."""

    def test_a_land_torn_along_a_wavy_line_goes_back_to_where_it_was(self):
        nx, ny = 90, 60
        whole = lambda x, y: ((x - 32) / 24.0) ** 2 + ((y - 30) / 19.0) ** 2 < 1        # noqa: E731
        crack = lambda y: 32 + 4 * math.sin(y / 5.0) + 2.5 * math.sin(y / 2.3 + 1)      # noqa: E731
        for turn, move in ((0.0, (18.0, 0.0)), (0.35, (22.0, 4.0)), (-0.5, (24.0, -5.0))):
            g = B.about(turn, 44.0, 30.0, 44.0 + move[0], 30.0 + move[1])
            home = lambda x, y: B.put(B.undo(g), x, y)                  # noqa: B023, E731
            z = drawn(nx, ny, lambda x, y: whole(x, y) and x < crack(y), lambda x, y: whole(*home(x, y)) and home(x, y)[0] >= crack(home(x, y)[1]))
            sh, lab = shapes_of(z, nx, ny, 100.0)
            self.assertEqual(len(sh), 2)
            at = next(B.assemble(B.Sheet(sh, [v >= 0 for v in z], nx, 1.0, 0.2, 1.2)))
            right = next(k for k in (0, 1) if sh[k].x > 45)
            back, true = B.after(B.undo(at[1 - right]), at[right]), B.undo(g)
            self.assertLess(math.dist(B.put(back, sh[right].x, sh[right].y), B.put(true, sh[right].x, sh[right].y)), 1.2, (turn, move))
            self.assertLess(abs(math.degrees(back[0] - true[0])), 4.0, (turn, move))

    def test_south_america_goes_back_to_africa(self):
        """The published turn (Bullard, Everett and Smith 1965, fit 9: 57 degrees about 44 N 30.6 W), laid on this flat map, is a turn of
        30 degrees and a shift; no motion of a flat map follows it better than 213 km."""
        nx, ny = 73, 63
        bits = bin(int.from_bytes(zlib.decompress(base64.b85decode(ATLANTIC)), "big"))[2:].zfill(nx * ny)
        z = [300.0 if b == "1" else -3000.0 for b in bits]
        sh, _ = shapes_of(z, nx, ny, 200.0)
        self.assertEqual([len(p.cells) for p in sh], [756, 469])        # Africa, South America
        at = next(B.assemble(B.Sheet(sh, [v >= 0 for v in z], nx, 1.0, B.GAP_KM / 200.0, 1.2)))
        g, published, p = B.after(B.undo(at[0]), at[1]), (-0.5236, 12.993, 12.589), sh[1]
        self.assertLess(200.0 * math.dist(B.put(g, p.x, p.y), B.put(published, p.x, p.y)), 200.0)
        self.assertLess(abs(math.degrees(g[0] - published[0])), 5.0)
        self.assertGreater(200.0 * math.dist((p.x, p.y), B.put(published, p.x, p.y)), 4000.0)   # and it has come a long way since

    def test_lands_that_go_through_each_other_are_seen(self):
        z = drawn(60, 30, lambda x, y: 4 < x < 14 and 5 < y < 25, lambda x, y: 44 < x < 54 and 5 < y < 25)
        sh, _ = shapes_of(z, 60, 30, 100.0)
        still, by, through = [[(B.STILL, 10.0)], [(B.STILL, 10.0)]], (0.0, -25.0, 0.0), (0.0, -80.0, 0.0)
        self.assertEqual(B.crossed(sh, [still[0], [(by, 10.0)]], 10.0), 0.0)
        self.assertGreater(B.crossed(sh, [still[0], [(through, 10.0)]], 10.0), 0.3)     # clear at both ends, one over the other between

    def test_a_larger_map_is_fitted_on_a_coarser_grid_to_the_same_place(self):
        z = drawn(120, 80, lambda x, y: 10 < x < 45 + 5 * math.sin(y / 9.0) and 12 < y < 68, lambda x, y: 75 + 5 * math.sin(y / 9.0) < x < 108 and 12 < y < 68)
        fine, _ = shapes_of(z, 120, 80, 50.0)
        lab, _ = B.pieces(z, 120, 80, 1.0, 50.0)
        Z, L, mx, my = B.coarser(z, lab, 120, 80, 2)
        self.assertEqual((mx, my, len(Z)), (60, 40, 2400))
        rough = [B.Shape(i, L, Z, mx, my, 2.0, 50.0) for i in range(2)]
        a = next(B.assemble(B.Sheet(fine, [v >= 0 for v in z], 120, 1.0, 3.0, 2.2)))[1]
        b = next(B.assemble(B.Sheet(rough, [v >= 0 for v in Z], mx, 2.0, 3.0, 2.4)))[1]
        self.assertLess(math.dist(B.put(a, fine[1].x, fine[1].y), B.put(b, fine[1].x, fine[1].y)), 3.0)


class Worlds(unittest.TestCase):
    """Folders, small ones."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp(prefix="mpw-test-back-")
        cls.at = lambda _, *p: os.path.join(cls.tmp, *p)
        cls.map, cls.past = os.path.join(cls.tmp, "map"), os.path.join(cls.tmp, "past")
        D.gen_drift(3, cls.map, cells=2500)
        cls.code, cls.said = cli("gen", "drift", "--back", "--parent", cls.map, "--out", cls.past)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def test_the_old_land_passes_every_bar_and_nobody_lives_there(self):
        self.assertEqual(self.code, 0, self.said)
        bars = G.check(self.past)
        self.assertEqual([b for b in bars if not b[2]], [])
        self.assertEqual(sum(b[1].startswith("back: ") for b in bars), 4)
        rc, dj = load(self.past, "recipe.json"), load(self.past, "drift.json")
        self.assertEqual(rc["title"], "World seed 3, %d million years ago" % dj["myr"])
        self.assertEqual(dj["myr"], round(dj["myr"]))                   # a round number: running forward as long ends today
        self.assertEqual((rc["drift"]["back"], rc["drift"]["before"], rc["params"]["max_places"]), (dj["myr"], -dj["myr"], -1))
        kinds = {f["properties"]["kind"] for f in load(self.past, "features.geojson")["features"]}
        self.assertFalse(kinds & {"settlement", "road", "track"})
        self.assertTrue(len(dj["pieces"]) >= 3)
        self.assertEqual(dj["seas"][-1]["age"], dj["myr"])              # the first sea to open is the last in the list

    def test_the_last_stage_is_the_map_of_today(self):
        s, _ = B.start(self.map)
        _, dj, stages = B.result(s, 3)
        self.assertEqual(stages[-1]["z"], s["z"])
        self.assertEqual([f["t"] for f in stages], [dj["myr"], dj["myr"] / 2.0, 0.0])
        self.assertFalse(any(f["double"] for f in stages[-1:]))

    def test_words_and_pictures_tell_the_same(self):
        text = read(self.past, "history.txt")
        self.assertIn("One guess among many", text)
        self.assertTrue(all(line in self.said for line in text.split("\n")[4:-1]))
        self.assertIn("A made-up map has no past", self.said)
        self.assertIn("its real past is in its own history.svg", self.said)     # the parent came out of a run itself
        dj = load(self.past, "drift.json")
        when = texts(os.path.join(self.past, "history.svg"), "when")
        self.assertEqual((len(when), when[0], when[-1]), (6, "%d million years ago" % dj["myr"], "today"))
        for g in ET.parse(os.path.join(self.past, "history.svg")).getroot().iter(SVG + "svg"):       # no letter under the time or over the edge
            if g.get("class") == "stage":
                said = next(t.text for t in g.iter(SVG + "text") if t.get("class") == "when")
                for t in g.iter(SVG + "text"):
                    if t.get("class") == "plate":
                        x, y = float(t.get("x")), float(t.get("y"))
                        self.assertTrue(8 < x < float(g.get("width")) - 8 and 12 < y < float(g.get("height")) - 4, (said, t.text, x, y))
                        self.assertFalse(x < 20 + 7 * len(said) and y < 36, (said, t.text, x, y))
        cut = texts(os.path.join(self.past, "plates.svg"))
        self.assertEqual(cut[:1] + [t for t in cut if t == "today"], ["World seed 3, %d million years ago" % dj["myr"], "today"])
        root = ET.parse(os.path.join(self.past, "plates.svg")).getroot()
        self.assertEqual(sum(g.get("class") == "piece" for g in root.iter(SVG + "g")), 2 * len(dj["pieces"]))
        for p in dj["pieces"][:3]:
            self.assertIn(p["name"], text)

    def test_same_map_same_bytes(self):
        B.gen_back(self.at("again"), self.map, version=load(self.past, "recipe.json")["tool_version"])
        for fn in G.FILES + D.FILES + ("history.txt", "import.json"):
            with open(os.path.join(self.past, fn), "rb") as a, open(self.at("again", fn), "rb") as b:
                self.assertEqual(a.read(), b.read(), fn)

    def test_time_and_speed_say_the_same_thing(self):
        dj = load(self.past, "drift.json")
        s, _ = B.start(self.map, myr=2 * dj["myr"])
        slow = B.result(s)[1]
        self.assertAlmostEqual(slow["speed"], dj["speed"] / 2.0, places=2)
        self.assertEqual([e["km"] for e in slow["seas"]], [e["km"] for e in dj["seas"]])
        s, _ = B.start(self.map, speed=8.0)
        fast = B.result(s)[1]
        self.assertAlmostEqual(fast["myr"], dj["myr"] / 2.0, delta=0.6)

    def test_names_and_edit_carry_the_past_along(self):
        shutil.copytree(self.past, self.at("nm"))
        code, said = cli("names", self.at("nm"), "--style", "isle")
        self.assertEqual(code, 0, said)
        names = {e["name"] for e in load(self.at("nm"), "names.json")["names"] if e["kind"] == "land"}
        self.assertTrue(any(n in read(self.at("nm"), "history.txt").split("\n")[0] for n in names))
        self.assertEqual([b for b in G.check(self.at("nm")) if not b[2]], [])
        m = load(self.past, "mesh.json")
        c = max(range(len(m["h"])), key=lambda k: m["h"][k])
        mpw_edit.run(self.past, self.at("ed"), [mpw_edit.make_edit("lower", [[m["x"][c], m["y"][c]]], 500.0, 60.0, False, None, False)])
        self.assertEqual([b for b in G.check(self.at("ed")) if not b[2]], [])
        self.assertTrue(os.path.isfile(self.at("ed", "history.txt")))

    def test_a_region_of_it_is_empty_too_and_has_no_realms(self):
        G.gen_region(self.past, (300.0, 300.0, 700.0, 700.0), 2500, self.at("reg"))
        kinds = {f["properties"]["kind"] for f in load(self.at("reg"), "features.geojson")["features"]}
        self.assertIn("lake", kinds | {"lake"})
        self.assertFalse(kinds & {"settlement", "road", "track"})
        self.assertEqual([b for b in G.check(self.at("reg")) if not b[2]], [])
        code, said = cli("gen", "realms", "--parent", self.past, "--out", self.at("rl"))
        self.assertNotEqual(code, 0)
        self.assertIn("fewer than 2 settlements", said)

    def test_forward_again_ends_on_another_today(self):
        dj = load(self.past, "drift.json")
        D.gen_drift(None, self.at("fw"), self.past, myr=dj["myr"])
        self.assertEqual(load(self.at("fw"), "recipe.json")["title"], "World seed 3, another today")
        self.assertEqual(texts(self.at("fw", "history.svg"), "when")[::5], ["%d million years ago" % dj["myr"], "today"])
        self.assertEqual([b for b in G.check(self.at("fw")) if not b[2]], [])
        T.gen_tectonic(1, self.at("tec"), self.past)                    # the plates that will part
        self.assertEqual([b for b in T.check(self.at("tec")) if not b[2]], [])
        self.assertGreater(sum(b["type"] == "divergent" for b in load(self.at("tec"), "tectonic.json")["boundaries"]), 0)

    def test_the_past_of_a_future_counts_from_today(self):
        D.gen_drift(None, self.at("fu"), self.map, myr=30.0)
        r = B.gen_back(self.at("fp"), self.at("fu"), myr=50.0)
        self.assertEqual(r["when"], "20 million years ago")
        self.assertEqual(load(self.at("fp"), "recipe.json")["title"], "World seed 3, 20 million years ago")
        when = texts(self.at("fp", "history.svg"), "when")
        self.assertEqual((when[0], when[2], when[-1]), ("20 million years ago", "today", "in 30 million years"))
        self.assertIn("in 30 million years", texts(self.at("fp", "plates.svg")))
        self.assertIn(" later", read(self.at("fp"), "history.txt"))

    def test_other_guesses_are_other_places(self):
        a = load(self.past, "drift.json")
        code, said = cli("gen", "drift", "--back", "--parent", self.map, "--guess", "2", "--out", self.at("g2"))
        self.assertEqual(code, 0, said)
        self.assertIn("--guess 3 gives another", said)
        b = load(self.at("g2"), "drift.json")
        s = a["start"]
        M = mpw_import.make_mesh(s["mesh"]["seed"], *s["mesh"]["frame"], s["mesh"]["cells"])
        sh = [B.Shape(i, a["lab"], s["z"], M["nx"], M["ny"], M["sp"], s["km"] / M["sp"]) for i in range(len(a["pieces"]))]
        at = [[B.where([(tuple(g[:3]), g[3]) for g in w], dj["myr"]) for w in dj["ways"]] for dj in (a, b)]
        lie = [lambda i, j, q=q: B.after(B.undo(q[i]), q[j]) for q in at]
        self.assertTrue(any(not B.alike(sh, i, j, lie[0](i, j), lie[1](i, j)) for i in range(len(sh)) for j in range(i)))
        self.assertEqual([q for q in B.bars(self.at("g2"), False) if not q[1]], [])

    def test_one_land_in_one_piece_is_refused(self):
        png = self.at("isle.png")
        rows = [[40000 if (x - 40) ** 2 + (y - 40) ** 2 < 600 else 0 for x in range(80)] for y in range(80)]
        mpw.write_png_grey16(png, rows)
        mpw_import.run_import([png], self.at("isle"), cells=900, sea_value=1000, high_m=2000.0)
        code, said = cli("gen", "drift", "--back", "--parent", self.at("isle"), "--out", self.at("no"))
        self.assertNotEqual(code, 0)
        self.assertIn("one land in one piece, so there is nothing to put together", said)
        self.assertFalse(os.path.isdir(self.at("no")))
        T.gen_tectonic(1, self.at("cut"), self.at("isle"), lines=[("parting", [[500.0, 0.0], [500.0, 1000.0]])])
        self.assertRaisesRegex(ValueError, "lie together already", B.gen_back, self.at("no"), self.at("cut"))     # cut, but nothing opened

    def test_the_plates_of_a_plate_map_are_the_pieces(self):
        T.gen_tectonic(1, self.at("tm"), self.map)
        r = B.gen_back(self.at("by"), self.at("tm"))
        self.assertTrue(r["by_plates"])
        dj = B.result(B.start(self.at("tm"), beyond=False)[0])[1]
        plate, lab = dj["start"]["plate"], dj["lab"]
        for k in range(r["pieces"]):
            votes = [plate[c] for c, v in enumerate(lab) if v == k]
            self.assertGreater(max(votes.count(p) for p in set(votes)), 0.9 * len(votes))        # small scraps ride with a neighbour
        self.assertEqual([q for q in B.bars(self.at("by")) if not q[1]], [])

    def test_bars_catch_faults(self):
        def bad(change):
            d = os.path.join(tempfile.mkdtemp(dir=self.tmp), "w")
            shutil.copytree(self.past, d)
            dj = load(d, "drift.json")
            change(dj)
            save(d, "drift.json", dj)
            return [b[0] for b in B.bars(d, False) if not b[1]]
        self.assertEqual(bad(lambda dj: None), [])
        was = load(self.past, "drift.json")

        def wrong_turn(dj):
            dj["ways"][0][0][0] += 0.5
        self.assertIn("shape and size", bad(wrong_turn)[0])
        home = was["end"]["home"]
        near = lambda h: h - 1 if h > 0 and was["lab"][h - 1] == was["lab"][h] and h % 5 else h          # noqa: E731
        self.assertIn("shape and size", bad(lambda dj: dj["end"].update(home=[near(near(h)) if h >= 0 and h % 2 else h for h in home]))[0])
        self.assertIn("hardly any land", bad(lambda dj: dj["ledger"][2].__setitem__(2, dj["ledger"][2][1] // 10))[0])
        d = self.at("faked")
        shutil.copytree(self.past, d)
        data = load(d, "import.json")
        k = max(range(len(data["z"])), key=lambda c: data["z"][c])
        data["z"][k] += 50.0
        save(d, "import.json", data)
        self.assertEqual([b[2] for b in B.bars(d) if not b[1]], ["differ: heights"])

    def test_refusals_say_what_to_do(self):
        for args, word in ((("--parent", self.map, "--myr", "50", "--speed", "3"), "one gives the other"), (("--parent", self.map, "--myr", "0.5"), "is the least"),
                           (("--parent", self.map, "--myr", "900"), "at most 500"), (("--parent", self.map, "--speed", "40"), "at most 15"),
                           (("--parent", self.map, "--guess", "9"), "1 to 5"), (("--parent", self.map, "--cells", "900"), "keeps what the map has"),
                           ((), "give it with --parent"), (("--parent", self.at("nowhere")), "recipe.json")):
            code, said = cli("gen", "drift", "--back", "--out", self.at("no"), *args)
            self.assertNotEqual(code, 0, args)
            self.assertIn(word, said)
            self.assertFalse(os.path.isdir(self.at("no")), args)
        code, said = cli("gen", "drift", "--guess", "2", "--out", self.at("no"))
        self.assertIn("--guess goes with --back", said)
        self.assertRaisesRegex(ValueError, "another folder", B.gen_back, self.map, self.map)


class Words(unittest.TestCase):
    def test_a_title_has_its_time(self):
        self.assertEqual([mpw_strip.dated("X", t) for t in (-36.0, -7.25, 0.0, 0.03, 2.5, 50.0, 6.029)],
                         ["X, 36 million years ago", "X, 7.2 million years ago", "X, another today", "X, another today", "X in 2.5 million years",
                          "X in 50 million years", "X in 6 million years"])

    def test_pieces_with_one_name_get_their_side(self):
        nx, lab = 20, [0 if c % 20 < 6 else 1 if c % 20 > 13 else -1 for c in range(200)]
        names = [dict(kind="land", name="Oru", cells=[c for c, k in enumerate(lab) if k >= 0])]
        self.assertEqual(B.called(names, lab, 2, nx), ["Oru (west)", "Oru (east)"])
        self.assertEqual(B.called([], lab, 2, nx), ["land A", "land B"])
        west, east = 5 * nx + 2, 5 * nx + 17                            # the source of the map wrote a name on each of them
        self.assertEqual(B.called(names, lab, 2, nx, [(west, "Oru"), (east, "Ama")]), ["Oru", "Ama"])
        self.assertEqual(B.called(names, lab, 2, nx, [(west, "Oru")]), ["Oru (west)", "Oru (east)"])
        self.assertEqual(B.called(names, lab, 2, nx, [(west, "Old"), (east, "Ama")]), ["Oru (west)", "Oru (east)"])      # renamed since
        M = dict(nx=20, ny=10, sp=50.0)
        self.assertEqual(D._marked(dict(names=[["land", 7, "Oru"], ["sea", 9, "Deep"]], pointed=[dict(kind="land", x=120.0, y=60.0, name="Ama")]), M),
                         [(7, "Oru"), (22, "Ama")])


if __name__ == "__main__":
    unittest.main()
