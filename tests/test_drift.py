"""Plates run forward (gen drift): toy worlds with known answers, runs from maps, the files, and bars that catch faults."""
import contextlib
import io
import json
import math
import os
import shutil
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts"))
import mpw                  # noqa: E402
import mpw_drift as D       # noqa: E402
import mpw_edit             # noqa: E402
import mpw_gen as G         # noqa: E402
import mpw_geology as T     # noqa: E402
import mpw_import           # noqa: E402
import mpw_plates as P      # noqa: E402

SVG = "{http://www.w3.org/2000/svg}"


def load(d, name):
    with open(os.path.join(d, name), encoding="utf-8") as f:
        return json.load(f)


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def save(d, name, data):
    with open(os.path.join(d, name), "w", encoding="utf-8", newline="\n") as f:
        json.dump(data, f)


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


def toy(nx, ny, km, land, plate, vel, age=80.0, thick=36.0):
    """A flat world by hand: land(i, j) and plate(i, j) for each cell, km per million years for each plate."""
    cells = [(c % nx, c // nx) for c in range(nx * ny)]
    return D.Run(nx, ny, km, [plate(i, j) for i, j in cells], [thick if land(i, j) else 0.0 for i, j in cells],
                 [age] * (nx * ny), vel, 1)


class Toys(unittest.TestCase):
    """Answers known without the code."""

    def test_height_of_crust_and_sea_floor(self):
        self.assertEqual(D.height(35.0, 0.0), 0.0)
        self.assertAlmostEqual(D.height(41.0, 0.0), 1.0)                # 6 km of crust for 1 km of height
        self.assertAlmostEqual(D.depth(0.0), 2.5)                       # Parsons and Sclater: a ridge lies 2,500 m down
        self.assertAlmostEqual(D.depth(25.0), 4.25)                     # 2500 + 350 * 5
        self.assertAlmostEqual(D.depth(100.0), 5.749, places=3)         # 6400 - 3200 * exp(-100 / 62.8)
        self.assertLess(abs(D.depth(39.999) - D.depth(40.0)), 0.01)     # the two laws meet within 10 m
        deep = [D.height(t, 80.0) for t in range(0, 71)]
        self.assertEqual(deep, sorted(deep))                            # more crust never stands lower

    def test_a_plate_on_its_own_moves_as_one_block(self):
        shape = {(i, j) for i in range(8, 15) for j in range(8, 20) if (i * 7 + j * 3) % 11}
        r = toy(44, 30, 50.0, lambda i, j: (i, j) in shape, lambda i, j: int(5 <= i < 18 and 5 <= j < 23), [[0.0, 0.0], [50.0, 0.0]])
        for _ in range(6):
            r.step(1.0)
        land = {(c % 44, c // 44) for c, h in enumerate(r.home) if h >= 0 and r.root[c] == 1 and (h % 44, h // 44) in shape}
        self.assertEqual(land, {(i + 6, j) for i, j in shape})
        self.assertTrue(all(r.thick[j * 44 + i] >= 35.0 for i, j in land))
        self.assertLess(r.off_balance(), 1e-6)

    def test_sea_floor_between_parting_plates_has_the_age_of_its_distance(self):
        r = toy(60, 12, 50.0, lambda i, j: False, lambda i, j: int(i >= 30), [[-25.0, 0.0], [25.0, 0.0]], age=100.0)
        for _ in range(20):
            r.step(1.0)
        row = r.age[6 * 60:7 * 60]
        for i, age in enumerate(row):                                   # half speed 25 km a million years, ridge at 1,500 km
            far = abs((i + 0.5) * 50.0 - 1500.0)
            if far < 20 * 25.0 - 50.0:
                self.assertLessEqual(abs(age - far / 25.0), 2.0, (i, age, far / 25.0))
            elif far > 20 * 25.0 + 50.0:
                self.assertGreaterEqual(age, 100.0)

    def test_half_of_what_overlaps_in_a_collision_is_stacked_and_half_sinks(self):
        r = toy(50, 24, 50.0, lambda i, j: 10 <= i < 40 and 4 <= j < 20, lambda i, j: int(i >= 25), [[50.0, 0.0], [0.0, 0.0]])
        before = sum(r.thick)
        r.step(1.0)                                                     # one column of 16 cells runs under the other plate
        self.assertAlmostEqual(r.flow["sunk"], 0.5 * 16 * 36.0)
        self.assertAlmostEqual(sum(r.fold), 0.5 * 16 * 36.0)
        self.assertAlmostEqual(sum(r.thick), before + r.flow["arcs"] + r.flow["came"] - r.flow["worn"] - r.flow["left"] - r.flow["sunk"], places=6)
        front = [c for c, v in enumerate(r.fold) if v > 0.2]
        self.assertTrue(all(abs(c % 50 - 25) <= 7 for c in front))      # beside the front, nowhere else
        for _ in range(29):
            r.step(1.0)
        self.assertEqual([e["kind"] for e in r.events if e["kind"] == "join"], ["join"])    # half used up: one plate
        self.assertEqual(r.vel[0], [0.0, 0.0] if r.boss[0] == 1 else r.vel[0])
        self.assertLessEqual(max(r.thick), D.FULL + 1e-9)
        self.assertLess(r.off_balance(), 1e-6)

    def test_sea_floor_goes_under_land_and_volcanoes_rise_behind_the_trench(self):
        r = toy(50, 24, 50.0, lambda i, j: i >= 25, lambda i, j: int(i >= 25), [[50.0, 0.0], [0.0, 0.0]])
        for _ in range(10):
            r.step(1.0)
        self.assertEqual({e["kind"] for e in r.events if e["cells"] > 5} - {"part"}, {"under"})
        e = max((e for e in r.events if e["kind"] == "under"), key=lambda e: e["cells"])
        self.assertEqual(e["plates"], [1, 0])                           # the land on top, the sea floor below
        self.assertAlmostEqual(r.flow["arcs"], D.ARC * e["cells"], places=6)
        far = [(c % 50 - 25) * 50.0 for c, v in enumerate(r.arc) if v > 0.5]
        self.assertTrue(all(0 <= v < 450 for v in far), sorted(set(far)))
        self.assertEqual(r.flow["sunk"], 0.0)

    def test_plates_that_slide_past_do_not_stop(self):
        r = toy(40, 40, 50.0, lambda i, j: 5 <= i < 35 and 5 <= j < 35, lambda i, j: int(j >= 20 + i % 2), [[30.0, 0.0], [-30.0, 0.0]])
        for _ in range(10):
            r.step(1.0)
        self.assertEqual([e for e in r.events if e["kind"] == "join"], [])
        self.assertGreater(abs(r.vel[0][0] - r.vel[1][0]) * 50.0, 0.8 * 60.0)

    def test_a_cell_keeps_the_event_behind_most_of_what_stands_there(self):
        r = toy(6, 6, 50.0, lambda i, j: True, lambda i, j: 0, [[0.0, 0.0]], thick=60.0)
        r.credit(7, 4, 6.0)
        r.credit(7, 5, 2.0)                                             # less than the first one gave: it stays the first
        self.assertEqual((r.pair[7], r.hold[7]), (4, 4.0))
        r.wear(80.0)                                                    # 63 percent of the high ground is gone, and of its weight
        self.assertAlmostEqual(r.hold[7], 4.0 * math.exp(-1.0))
        r.credit(7, 5, 2.0)
        self.assertEqual(r.pair[7], 5)

    def test_land_that_comes_in_over_the_frame_runs_out_and_no_coast_is_straight(self):
        r = toy(80, 60, 50.0, lambda i, j: i < 20 and 15 <= j < 45, lambda i, j: 0, [[50.0, 0.0]], thick=44.0)
        for _ in range(40):
            r.step(1.0)
        new = {(c % 80, c // 80) for c in range(80 * 60) if r.home[c] < 0 and r.thick[c] >= 35.0}
        self.assertGreater(len(new), 150)                               # the land goes on beyond the old frame ...
        self.assertAlmostEqual(r.flow["came"], sum(r.thick[c] for c in range(80 * 60) if r.home[c] < 0), delta=0.1 * r.flow["came"])
        north = [min(j for i, j in new if i == k) for k in range(40) if any(i == k for i, _ in new)]
        south = [max(j for i, j in new if i == k) for k in range(40) if any(i == k for i, _ in new)]
        self.assertGreater(len(set(north)) + len(set(south)), 6)        # ... with coasts that wander
        self.assertLess(sum(r.thick[c] for c in range(0, 80 * 60, 80)) / 60.0, 0.5 * 44.0)      # and thins out towards the west

    def test_the_ledger_shows_a_leak(self):
        rows = [[0, 100.0, 0, 0, 0, 0, 0], [1, 99.0, 1.0, 0, 2.0, 0, 0]]
        self.assertEqual(D.off_balance(rows), 0.0)
        self.assertAlmostEqual(D.off_balance(rows + [[2, 98.0, 1.0, 0, 2.0, 0, 0]]), 0.01)


class Worlds(unittest.TestCase):
    """Folders, small ones."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp(prefix="mpw-test-drift-")
        cls.at = lambda _, *p: os.path.join(cls.tmp, *p)
        cls.new = os.path.join(cls.tmp, "new")
        cls.code, cls.said = cli("gen", "drift", "--seed", "3", "--cells", "2500", "--out", cls.new)
        cls.gen = os.path.join(cls.tmp, "gen")
        G.gen_world(5, 1600, cls.gen)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def test_new_world_passes_every_bar(self):
        self.assertEqual(self.code, 0, self.said)
        bars = G.check(self.new)
        self.assertEqual([b for b in bars if not b[2]], [])
        self.assertEqual(sum(b[1].startswith("drift: ") for b in bars), 4)

    def test_what_is_printed_is_the_history_and_no_plate_is_unnamed(self):
        text = read(self.at("new", "history.txt"))
        lines = text.split("\n")[3:-1]
        self.assertGreater(len(lines), 6)
        self.assertTrue(all(line in self.said for line in lines))
        self.assertIn("A rule of thumb", text)
        f = D.facts(self.new)
        names = {e["name"] for e in load(self.new, "names.json")["names"]}
        self.assertTrue(f["lands"] and all(e["name"] in names for e in f["lands"] + f["ranges"]))
        self.assertTrue(all(e["start"] <= e["end"] <= 50.0 for e in f["met"] + f["under"]))

    def test_pictures_parse_and_end_today(self):
        strip = ET.parse(self.at("new", "history.svg")).getroot()
        when = [t.text for t in strip.iter(SVG + "text") if t.get("class") == "when"]
        self.assertEqual(when, ["50 million years ago", "40 million years ago", "30 million years ago", "20 million years ago",
                                "10 million years ago", "today"])
        plates = "".join(ET.parse(self.at("new", "plates.svg")).getroot().itertext())
        self.assertIn("flooded land", plates)
        self.assertIn("Plates of World seed 3", plates)

    def test_same_seed_same_bytes_and_another_seed_another_world(self):
        for k, seed in (("again", 3), ("other", 4)):
            D.gen_drift(seed, self.at(k), cells=2500, version=load(self.new, "recipe.json")["tool_version"])
        for fn in G.FILES + D.FILES + ("history.txt", "import.json"):
            with open(self.at("new", fn), "rb") as a, open(self.at("again", fn), "rb") as b:
                self.assertEqual(a.read(), b.read(), fn)
        self.assertNotEqual(load(self.new, "import.json")["z"], load(self.at("other"), "import.json")["z"])

    def test_no_time_gives_the_map_back(self):
        r = D.gen_drift(None, self.at("zero"), self.gen, myr=0)
        self.assertEqual(r["steps"], 0)
        a, b = load(self.gen, "mesh.json"), load(self.at("zero"), "mesh.json")
        grid = G.Grid(a["x"], a["y"], a["sp"])
        near = [grid.near(x, y, 1)[0][1] for x, y in zip(b["x"], b["y"])]
        self.assertEqual([a["ocean"][c] for c in near], b["ocean"])
        self.assertLess(max(abs(a["h"][c] - h) * G.ELEV_LAND for c, h in zip(near, b["h"]) if not a["ocean"][c]), 1.0)
        # from a map that was imported the mesh is the same one, cell by cell
        D.gen_drift(None, self.at("zero2"), self.new, myr=0)
        self.assertEqual(load(self.new, "mesh.json")["ocean"], load(self.at("zero2"), "mesh.json")["ocean"])

    def test_a_run_from_a_map_keeps_its_names_and_language_and_can_go_on(self):
        code, said = cli("gen", "drift", "--parent", self.gen, "--myr", "20", "--out", self.at("on"))
        self.assertEqual(code, 0, said)
        self.assertIn("those the world grew from", said)
        self.assertIn("another map than the one it came from", said)
        rc = load(self.at("on"), "recipe.json")
        self.assertEqual(rc["title"], "World seed 5 in 20 million years")
        self.assertEqual(rc["language"], load(self.gen, "recipe.json")["language"])
        lands = lambda d: {e["name"] for e in load(d, "names.json")["names"] if e["kind"] == "land"}     # noqa: E731
        self.assertTrue(lands(self.gen) & lands(self.at("on")))
        self.assertEqual([b for b in G.check(self.at("on")) if not b[2]], [])
        r = D.gen_drift(None, self.at("on2"), self.at("on"), myr=10)
        self.assertEqual((r["since"], r["plates_from"]), (30.0, "as the last run left them"))
        self.assertEqual(load(self.at("on2"), "recipe.json")["title"], "World seed 5 in 30 million years")
        when = [t.text for t in ET.parse(self.at("on2", "history.svg")).getroot().iter(SVG + "text") if t.get("class") == "when"]
        self.assertEqual((when[0], when[-1]), ("in 20 million years", "in 30 million years"))

    def test_plates_fitted_to_a_drawn_map_are_large(self):
        """A scrap of a plate would tear a hole in the land."""
        mpw_import.run_import([os.path.join(self.gen, "heights.png")], self.at("im"), sea_value=10000, high_m=3000.0, km=5000.0, cells=2500)
        s, w = D.start(None, self.at("im"), myr=10.0)
        self.assertEqual(w["how"], "fitted to the land")
        n = len(s["plate"])
        self.assertGreaterEqual(min(s["plate"].count(p) for p in set(s["plate"])) / n, 0.8 * D.LEAST)
        small = P.fit(load(self.at("im"), "mesh.json"), load(self.at("im"), "recipe.json")["seed"])["plate"]
        self.assertGreater(len(set(small)), len(set(s["plate"])))       # a plate map keeps the small ones

    def test_from_plates_drawn_by_hand(self):
        T.gen_tectonic(1, self.at("tec"), self.gen, lines=[("parting", [[500.0, 0.0], [500.0, 1000.0]])])
        D.gen_drift(None, self.at("drawn"), self.at("tec"), myr=20)
        s, was = load(self.at("drawn"), "drift.json")["start"], load(self.at("tec"), "tectonic.json")
        self.assertEqual(len(s["velocity"]), 2)
        self.assertAlmostEqual(s["plate"].count(0) / len(s["plate"]), was["plate"].count(0) / len(was["plate"]), delta=0.03)
        a, b = s["velocity"]
        left = sum(c % s["nx"] for c, p in enumerate(s["plate"]) if p == 0) / s["plate"].count(0)
        right = sum(c % s["nx"] for c, p in enumerate(s["plate"]) if p == 1) / s["plate"].count(1)
        self.assertGreater((b[0] - a[0]) * (right - left), 0.0)         # they move apart
        end = load(self.at("drawn"), "drift.json")["end"]
        self.assertGreater(sum(h < 0 for h in end["home"]), 0)

    def test_plate_map_of_a_drifted_world_shows_the_plates_of_its_run(self):
        r = T.gen_tectonic(1, self.at("ptec"), self.new)
        self.assertTrue(r["run"])
        self.assertEqual([b for b in T.check(self.at("ptec")) if not b[2]], [])
        end = load(self.new, "drift.json")["end"]["plate"]
        plate = load(self.at("ptec"), "tectonic.json")["plate"]
        pairs = {}
        for a, b in zip(plate, end):
            pairs.setdefault(a, {}).setdefault(b, 0)
            pairs[a][b] += 1
        self.assertGreater(sum(max(v.values()) for v in pairs.values()), 0.97 * len(end))
        self.assertTrue(T.gen_tectonic(1, self.at("pfit"), self.new, fit=True)["fitted"])

    def test_edit_and_names_carry_the_run_along(self):
        m = load(self.new, "mesh.json")
        c = max(range(len(m["h"])), key=lambda k: m["h"][k])
        mpw_edit.run(self.new, self.at("ed"), [mpw_edit.make_edit("lower", [[m["x"][c], m["y"][c]]], 800.0, 60.0, False, None, False)])
        self.assertEqual([b for b in G.check(self.at("ed")) if not b[2]], [])
        self.assertTrue(os.path.isfile(self.at("ed", "history.txt")))
        shutil.copytree(self.new, self.at("nm"))
        code, said = cli("names", self.at("nm"), "--style", "desert")
        self.assertEqual(code, 0, said)
        names = {e["name"] for e in load(self.at("nm"), "names.json")["names"] if e["kind"] == "land"}
        text = read(self.at("nm", "history.txt"))
        self.assertTrue(any(n in text for n in names))
        self.assertEqual([b for b in G.check(self.at("nm")) if not b[2]], [])

    def test_bars_catch_faults(self):
        def bad(change):
            d = tempfile.mkdtemp(dir=self.tmp)
            shutil.copytree(self.new, os.path.join(d, "w"))
            d = os.path.join(d, "w")
            dj = load(d, "drift.json")
            change(dj, d)
            save(d, "drift.json", dj)
            return [b[0] for b in D.bars(d, False) if not b[1]]
        self.assertEqual(bad(lambda dj, d: None), [])
        self.assertEqual(len(bad(lambda dj, d: dj["ledger"][20].__setitem__(1, dj["ledger"][20][1] * 1.01))), 1)
        k = next(c for c, h in enumerate(load(self.new, "drift.json")["end"]["home"]) if h > 100)
        self.assertIn("one block", bad(lambda dj, d: dj["end"]["home"].__setitem__(k, dj["end"]["home"][k] - 7))[0])
        self.assertIn("youngest", bad(lambda dj, d: dj["end"].update(age=[140.0 - a for a in dj["end"]["age"]]))[0])
        d = self.at("faked")
        shutil.copytree(self.new, d)
        data = load(d, "import.json")
        data["z"][k] += 50.0
        save(d, "import.json", data)
        self.assertEqual([b[2] for b in D.bars(d) if not b[1]], ["differ: heights"])

    def test_refusals_say_what_to_do(self):
        for args, word in ((("--myr", "250"), "it stays on the map"), (("--myr", "-1"), "0 to 300"), (("--speed", "40"), "at most 15"),
                           (("--parent", self.gen, "--cells", "900"), "keeps what the map has"), (("--lat-top", "10", "--lat-bottom", "10"), "must differ"),
                           (("--parent", self.at("nowhere")), "recipe.json")):
            code, said = cli("gen", "drift", "--out", self.at("no"), *args)
            self.assertNotEqual(code, 0, args)
            self.assertIn(word, said)
            self.assertFalse(os.path.isdir(self.at("no")), args)
        G.gen_region(self.gen, (200.0, 200.0, 500.0, 500.0), 900, self.at("reg"))
        self.assertRaisesRegex(ValueError, "needs a world", D.gen_drift, None, self.at("no"), self.at("reg"))
        self.assertRaisesRegex(ValueError, "another folder", D.gen_drift, None, self.gen, self.gen)

    def test_a_small_map_says_how_long_it_can_run(self):
        """A stated scale counts: on a map 900 km across the plates are off it within 20 million years."""
        png = self.at("isle.png")
        rows = [[40000 if (x - 40) ** 2 + (y - 40) ** 2 < 600 else 0 for x in range(80)] for y in range(80)]
        mpw.write_png_grey16(png, rows)
        mpw_import.run_import([png], self.at("isle"), cells=900, km=900.0, sea_value=1000, high_m=2000.0)
        self.assertRaisesRegex(ValueError, "900 km across.*--myr 10 ", D.gen_drift, None, self.at("no"), self.at("isle"))
        r = D.gen_drift(None, self.at("isle2"), self.at("isle"), myr=5)
        self.assertTrue(r["scale_given"])
        self.assertEqual(r["km_across"], 900)


class Winds(unittest.TestCase):
    def test_a_row_of_cells_has_one_wind_in_the_bars_as_in_the_climate(self):
        """At 30 degrees the wind turns; jittered points of one row lie on both sides of it."""
        y = [499.0, 502.0, 497.0, 501.0] + [600.0] * 4
        rc = dict(params=dict(lat_top=60.0, lat_bottom=0.0))
        self.assertEqual(G.row_winds(rc, dict(nx=4, y=y)), [1, -1])
        self.assertEqual({G.wind_dir(G.lat_of(v, 60.0, 0.0)) for v in y[:4]}, {1, -1})


if __name__ == "__main__":
    unittest.main()
