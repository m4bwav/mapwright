"""Tests for gen sector / system / planet / deck, their check bars and the planet and sector exports."""
import io
import json
import os
import shutil
import sys
import tempfile
import unittest
from contextlib import redirect_stdout

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "scripts"))
import mpw  # noqa: E402
import mpw_places as P  # noqa: E402
import mpw_space as S  # noqa: E402


def run_cli(*args):
    buf = io.StringIO()
    with redirect_stdout(buf):
        mpw.main(list(args))
    return buf.getvalue()


def failed(bars):
    return [b for b in bars if b[-2] is False]


def named(bars, part):
    return [b for b in bars if part in b[-3]][0]


class SpaceBase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp(prefix="mpw-space-")

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def d(self, name):
        return os.path.join(self.tmp, name)

    def edit(self, d, name, fn):
        obj = P.load(d, name)
        fn(obj)
        P.dump(os.path.join(d, name), obj)


class TestSector(SpaceBase):
    def test_rendered_extra_file_does_not_fail_determinism(self):
        # Step E 2026-11-15: `render DIR -o DIR/map.png` left a PNG the gen never
        # writes, and the byte-identical bar failed on it.
        out = self.d("extra")
        S.gen_sector(5, out)
        with open(os.path.join(out, "map.png"), "wb") as f:
            f.write(b"not from gen")
        self.assertTrue(named(S.check(out, labels=False), "byte-identical")[-2])
        os.remove(os.path.join(out, "sources.json"))
        self.assertFalse(named(S.check(out, labels=False), "byte-identical")[-2])

    def test_subsector_bars_pass_and_regen(self):
        out = self.d("sub")
        r = S.gen_sector(3, out)
        self.assertGreater(r["worlds"], 20)
        bars = S.check(out)
        self.assertEqual(failed(bars), [], bars)
        self.assertTrue(named(bars, "byte-identical")[-2])
        self.assertTrue(named(bars, "route graph connected")[-2])
        self.assertTrue(named(bars, "T5 tab")[-2])

    def test_sector_sweep_connected(self):
        for seed in range(1, 4):
            for kw in (dict(size="sector"), dict(density=0.2, jump=1), dict(density=0.9, jump=4)):
                out = self.d("sw%d%s" % (seed, len(kw)))
                S.gen_sector(seed, out, **kw)
                self.assertEqual(failed(S.check(out, determinism=False, labels=False)), [], (seed, kw))

    def test_broken_graph_and_mislabel_fail(self):
        out = self.d("broken")
        S.gen_sector(5, out)
        sec = P.load(out, "sector.json")
        lone = sec["worlds"][0]["id"]
        self.edit(out, "sector.json", lambda s: s.__setitem__("routes", [e for e in s["routes"] if lone not in (e["a"], e["b"])]))
        self.assertFalse(named(S.check(out, False, False), "connected")[-2])
        S.gen_sector(5, out)
        self.edit(out, "sector.json", lambda s: s["routes"][0].__setitem__("kind", "long"))
        self.assertFalse(named(S.check(out, False, False), "jump routes")[-2])

    def test_t5_reader_by_header(self):
        text = "Name\tUWP\tHex\tZone\nAlpha\tA788899-C\t0101\t\nBeta\tX000000-0\t0203\tR\n"
        rows = S.read_t5_tab(text)
        self.assertEqual([(r["Hex"], r["Name"]) for r in rows], [("0101", "Alpha"), ("0203", "Beta")])
        with self.assertRaises(ValueError):
            S.read_t5_tab("Name\tZone\nA\t\n")

    def test_hex_distance(self):
        self.assertEqual(S.hex_dist((0, 0), (1, 0)), 1)
        self.assertEqual(S.hex_dist((1, 0), (2, 0)), 1)
        self.assertEqual(S.hex_dist((0, 0), (0, 3)), 3)
        self.assertEqual(S.hex_dist((0, 0), (4, 0)), 4)

    def test_real_stars_at_published_distances(self):
        out = self.d("real")
        S.gen_sector(1, out, real=True, radius_pc=8, jump=2.5)
        sec = P.load(out, "sector.json")
        by = {w["name"]: w for w in sec["worlds"]}
        self.assertAlmostEqual(by["Proxima Centauri"]["dist_pc"], 1.302, places=3)
        self.assertAlmostEqual(by["Sirius"]["dist_pc"], 2.637, places=3)
        bars = S.check(out)
        self.assertEqual(failed(bars), [], bars)
        self.edit(out, "sector.json", lambda s: s["worlds"][1]["xyz"].__setitem__(0, s["worlds"][1]["xyz"][0] + 0.01))
        self.assertFalse(named(S.check(out, False, False), "published distances")[-2])
        with open(os.path.join(out, "sources.json"), encoding="utf-8") as f:
            self.assertIn("Gaia", f.read())


class TestSystem(SpaceBase):
    def test_system_bars_sweep(self):
        for seed in range(1, 11):
            for star in (None, "M", "G", "F"):
                out = self.d("sys%d%s" % (seed, star))
                S.gen_system(seed, out, star)
                bars = S.check(out, determinism=seed == 1)
                self.assertEqual(failed(bars), [], (seed, star, bars))
        self.assertTrue(os.path.isfile(os.path.join(out, "orbits.svg")))

    def test_forced_failures(self):
        out = self.d("sysbad")
        S.gen_system(4, out, "G", 6)

        def squeeze(s):
            s["bodies"][1]["a_au"] = s["bodies"][0]["a_au"] * 1.001
        self.edit(out, "system.json", squeeze)
        self.assertFalse(named(S.check(out, False, False), "Hill radii apart")[-2])
        S.gen_system(4, out, "G", 6)
        giants = [b for b in P.load(out, "system.json")["bodies"] if b["moons"]]
        self.assertTrue(giants)

        def fling(s):
            for b in s["bodies"]:
                for m in b["moons"]:
                    m["a_au"] = b["a_au"]
        self.edit(out, "system.json", fling)
        self.assertFalse(named(S.check(out, False, False), "Hill sphere")[-2])


class TestOrbitPhysics(SpaceBase):
    """Year, days, temperature, tidal lock, eccentricity, companion and T5 pins (scifi-maps.md 6.1)."""

    def test_formulas(self):
        self.assertAlmostEqual(S.kepler_years(4, 1), 8.0, 6)
        self.assertAlmostEqual(S.kepler_years(1, 0.25), 2.0, 6)
        self.assertAlmostEqual(S.solar_day_h(23.934, 365.256), 24.00, 2)
        self.assertIsNone(S.solar_day_h(365.256 * 24, 365.256))
        self.assertAlmostEqual(S.t_equilibrium(1, 0.3, 1), 254.6, 1)
        self.assertAlmostEqual(S.t_equilibrium(1, 0.3, 1) + 33, 288, 0)
        self.assertGreater(S.lock_time_yr(1, 1, 1, 1), 10e9)
        self.assertLess(S.lock_time_yr(0.05, 0.2, 1, 1), 1e9)
        self.assertAlmostEqual(S.hw_s_limit(0.5, 0) * 20, 5.48, 2)   # not 9.2: 0.464 is the mu -> 0 term

    def test_defaults_keep_lock_rule_and_physics_flag_agrees(self):
        for seed in range(1, 11):
            out = self.d("lk%d" % seed)
            S.gen_system(seed, out, "M", lock="physics")
            s = P.load(out, "system.json")
            for b in s["bodies"]:
                if b["kind"] == "rocky":
                    self.assertEqual(b["texture"] == "locked", b["tidally_locked"], (seed, b["name"]))
                if b["tidally_locked"]:
                    self.assertIsNone(b["solar_day_h"])
            self.assertEqual(failed(S.check(out, determinism=seed == 1, labels=False)), [])
            S.gen_system(seed, out, "M")
            self.assertTrue(all(b["tidally_locked"] == (b["texture"] == "locked")
                                for b in P.load(out, "system.json")["bodies"]))

    def test_crossing_orbits_fail(self):
        out = self.d("ecc")
        S.gen_system(3, out, "G", 6)

        def cross(s):
            s["bodies"][0].update(a_au=1.0, e=0.3)
            s["bodies"][1].update(a_au=1.5, e=0.2)
        self.edit(out, "system.json", cross)
        self.assertFalse(named(S.check(out, False, False), "crosses its neighbour")[-2])

    def test_companion_limit(self):
        out = self.d("bin")
        S.gen_system(5, out, "G", 8, companion=(1, 20, 0))
        s = P.load(out, "system.json")
        self.assertAlmostEqual(s["companion"]["stable_limit_au"], 5.48, 2)
        self.assertTrue(all(b["apoapsis_au"] <= 5.48 for b in s["bodies"]))
        self.assertEqual(failed(S.check(out, True, False)), [])

        def fling(s):
            s["bodies"][-1]["a_au"] = 6.0
            s["bodies"][-1]["e"] = 0.0
        self.edit(out, "system.json", fling)
        self.assertFalse(named(S.check(out, False, False), "Holman-Wiegert")[-2])
        for seed in range(1, 11):
            out = self.d("binr%d" % seed)
            S.gen_system(seed, out, companion="random", lock="physics")
            self.assertEqual(failed(S.check(out, seed == 1, False)), [], seed)

    def test_system_honours_the_sectors_full_star(self):
        # regression: --sector-seed 5 --hex 0102 made M8 V while sector.tab said G8 V (--tab gave G5 V)
        sec = self.d("sec5")
        S.gen_sector(5, sec)
        with open(os.path.join(sec, "sector.tab"), encoding="utf-8") as f:
            rows = S.read_t5_tab(f.read())
        stars = {w["Hex"]: w["Stars"] for w in rows}
        self.assertEqual(stars["0102"], "G8 V")
        for tab in (None, os.path.join(sec, "sector.tab")):
            out = self.d("sys5-%s" % bool(tab))
            S.gen_system(None, out, sector_seed=5, hex_id="0102", tab=tab)
            self.assertEqual(P.load(out, "system.json")["star"]["spectral"], "G8 V")
            self.assertEqual(failed(S.check(out, True, False)), [])
        for hx, want in sorted(stars.items())[:12]:
            out = self.d("sysall-" + hx)
            S.gen_system(None, out, sector_seed=5, hex_id=hx)
            self.assertEqual(P.load(out, "system.json")["star"]["spectral"], want, hx)
        # gen sector --systems writes the same system as gen system --sector-seed --hex
        both = self.d("sec5sys")
        S.gen_sector(5, both, systems=True)
        a = P.load(os.path.join(both, "systems", "0102"), "system.json")
        self.assertEqual(a, P.load(self.d("sys5-False"), "system.json"))
        g = S.parse_spectral("M0 III")
        self.assertEqual(g, ("M", 0, "III"))
        self.assertAlmostEqual(S.ms_mass("G", 2), 1.02)

    def test_tab_row_pins_star_and_giants(self):
        sec = self.d("pinsec")
        S.gen_sector(11, sec, density=0.6)
        tab = os.path.join(sec, "sector.tab")
        with open(tab, encoding="utf-8") as f:
            rows = S.read_t5_tab(f.read())[:20]
        for w in rows:
            out = self.d("pin" + w["Hex"])
            S.gen_system(None, out, sector_seed=11, hex_id=w["Hex"], tab=tab)
            s = P.load(out, "system.json")
            self.assertEqual(sum(1 for b in s["bodies"] if b["kind"] == "gas"), int(w["PBG"][2]), w)
            if w["Stars"][:1] in S.MS:
                self.assertEqual(s["star"]["cls"], w["Stars"][:1])
            self.assertEqual(failed(S.check(out, w is rows[0], False)), [], w["Hex"])


class TestPlanet(SpaceBase):
    def test_every_kind_passes(self):
        for i, kind in enumerate(S.PLANET_KINDS):
            out = self.d("pl-" + kind)
            S.gen_planet(i + 1, out, kind, 512)
            bars = S.check(out, determinism=kind in ("moon", "gas"))
            self.assertEqual(failed(bars), [], (kind, bars))
        self.assertTrue(named(S.check(self.d("pl-moon"), False, False), "crater sizes")[-2])

    def test_uv_sampling_fails_seam_and_pole(self):
        out = self.d("pl-uv")
        S.gen_planet(1, out, "rocky", 512, sampling="uv")
        bars = S.check(out, False, False)
        self.assertFalse(named(bars, "seam")[-2])
        self.assertFalse(named(bars, "pinch")[-2])

    def test_small_width_refused_and_png_decoder(self):
        with self.assertRaises(ValueError):
            S.gen_planet(1, self.d("tiny"), "rocky", 256)
        png = S.G.png_bytes(3, 2, [bytearray([1, 2, 3, 4, 5, 6, 7, 8, 9]), bytearray([9, 8, 7, 6, 5, 4, 3, 2, 1])], 8, 2)
        w, h, px = S.decode_png(png)
        self.assertEqual((w, h), (3, 2))
        self.assertEqual(px[1][0], (9, 8, 7))

    def test_export_sphere_png(self):
        out = self.d("pl-exp")
        S.gen_planet(2, out, "ocean", 512)
        dst = self.d("ocean.png")
        txt = run_cli("export", out, "-o", dst)
        self.assertIn("PASS: planet: no seam", txt)
        with open(self.d("ocean.sphere.json"), encoding="utf-8") as f:
            note = json.load(f)
        self.assertIn("threewright", note["plugins"])
        with open(dst, "rb") as f:
            self.assertEqual(P.png_size(f.read(32)), (512, 256))


class TestDeck(SpaceBase):
    def test_deck_bars_sweep(self):
        for seed in range(1, 9):
            for kw in ({}, dict(w=60, h=25, decks=3), dict(w=30, h=30, decks=2, hull="station"), dict(w=16, h=11, decks=1)):
                out = self.d("dk%d%d" % (seed, len(kw)))
                S.gen_deck(seed, out, **kw)
                bars = S.check(out, determinism=seed == 1)
                self.assertEqual(failed(bars), [], (seed, kw, bars))

    def test_forced_failures(self):
        out = self.d("dkbad")
        S.gen_deck(2, out)
        dj = P.load(out, "deck.json")
        rm = [r for r in dj["rooms"] if not r.get("outer")][0]

        def wall_off(d):
            x, y = rm["door"]
            row = d["decks"][rm["deck"]][y]
            d["decks"][rm["deck"]][y] = row[:x] + "#" + row[x + 1:]
        self.edit(out, "deck.json", wall_off)
        self.assertFalse(named(S.check(out, False, False), "every room reached")[-2])
        S.gen_deck(2, out)

        def move_lift(d):
            x, y = d["lift"]
            row = d["decks"][1][y]
            d["decks"][1][y] = row[:x] + ".L" + row[x + 2:]
        self.edit(out, "deck.json", move_lift)
        self.assertFalse(named(S.check(out, False, False), "lifts line up")[-2])
        S.gen_deck(2, out)

        def seal(d):
            al = [r for r in d["rooms"] if r.get("outer")][0]
            x, y = al["outer"]
            row = d["decks"][al["deck"]][y]
            d["decks"][al["deck"]][y] = row[:x] + "#" + row[x + 1:]
        self.edit(out, "deck.json", seal)
        self.assertFalse(named(S.check(out, False, False), "outer door")[-2])


class TestCli(SpaceBase):
    def test_cli_gen_check_render_export(self):
        out = self.d("cli-sec")
        self.assertIn("worlds", run_cli("gen", "sector", "--seed", "2", "--out", out))
        bars = json.loads(run_cli("check", out, "--json"))
        self.assertTrue(all(b["ok"] is not False for b in bars))
        tab = self.d("cli.tab")
        self.assertIn("PASS: T5 tab", run_cli("export", out, "-o", tab))
        sysd = self.d("cli-sys")
        run_cli("gen", "system", "--seed", "2", "--star", "K", "--out", sysd)
        svg = self.d("cli-scale.svg")
        run_cli("render", sysd, "--view", "scale", "-o", svg)
        with open(svg, encoding="utf-8") as f:
            self.assertIn("to scale", f.read())
        deck = self.d("cli-deck")
        self.assertIn("rooms", run_cli("gen", "deck", "--seed", "2", "--decks", "1", "--out", deck))
        with self.assertRaises(SystemExit):
            run_cli("export", sysd, "-o", self.d("x.png"))


class TestSystemHzLegend(SpaceBase):
    """L-041: the habitable-zone key appears exactly when the zone is drawn, in both views."""

    def test_key_iff_band(self):
        out = self.d("hz")
        seen = set()
        for seed in range(1, 41):
            S.gen_system(seed, out)
            for view in ("schematic", "scale"):
                svg = S.render_svg(out, view)
                band = 'class="hz"' in svg
                self.assertEqual(band, 'class="legend-hz"' in svg, (seed, view))
                seen.add(band)
        self.assertEqual(seen, {True, False})


if __name__ == "__main__":
    unittest.main()


class TestPlaceSeeds(SpaceBase):
    """Backlog row 4: a system made alone from sector seed + hex equals the one made inside the sector."""

    def test_place_seed_stable(self):
        self.assertEqual(S.place_seed(7, "system", "0118"), S.place_seed(7, "system", "0118"))
        self.assertNotEqual(S.place_seed(7, "system", "0118"), S.place_seed(7, "system", "0117"))
        self.assertNotEqual(S.place_seed(7, "system", "0118"), S.place_seed(8, "system", "0118"))
        # pinned: the hash must not drift between runs, Pythons or machines
        self.assertEqual(S.place_seed(7, "system", "0118"), 4689945048436341793)

    def test_alone_equals_inside_sector(self):
        sec = self.d("secsys")
        run_cli("gen", "sector", "--seed", "7", "--systems", "--out", sec)
        hexes = sorted(w["hex"] for w in P.load(sec, "sector.json")["worlds"])
        for hx in [h for h in hexes if h.startswith("01")][:2] + [hexes[-1]]:
            alone = self.d("alone" + hx)
            run_cli("gen", "system", "--sector-seed", "7", "--hex", hx, "--out", alone)
            inside = os.path.join(sec, "systems", hx)
            for f in ("system.json", "names.json", "recipe.json", "map.svg", "orbits.svg"):
                with open(os.path.join(alone, f), "rb") as a, open(os.path.join(inside, f), "rb") as b:
                    self.assertEqual(a.read(), b.read(), "%s %s" % (hx, f))

    def test_default_sector_unchanged(self):
        out = self.d("secplain")
        S.gen_sector(7, out)
        self.assertFalse(os.path.exists(os.path.join(out, "systems")))
