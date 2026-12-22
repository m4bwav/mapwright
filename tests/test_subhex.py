"""Sub-hex maps: one hex of a larger map in small hexes (wishlist W11; bars from TESTS.md T-20261221-8)."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import mpw_hexcrawl as C  # noqa: E402
import mpw_hexes as X  # noqa: E402
import mpw_space as SP  # noqa: E402
import mpw_subhex as S  # noqa: E402


def cli(*args):
    return subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "mpw.py")] + [str(a) for a in args],
                          capture_output=True, text=True)


class Base(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp()
        cls.hc = os.path.join(cls.tmp, "hc")
        C.gen_hexcrawl(7, cls.hc)
        cls.w = os.path.join(cls.tmp, "w")
        r = cli("gen", "world", "--seed", 11, "--cells", 6000, "--out", cls.w)
        assert r.returncode == 0, r.stderr

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def child(self, parent, num, ratio, *more):
        d = tempfile.mkdtemp(dir=self.tmp)
        S.gen_subhex(parent, num, d, ratio, "0", *more)
        with open(os.path.join(d, "subhex.json"), encoding="utf-8") as f:
            return d, json.load(f)


class Lattice(unittest.TestCase):
    def test_every_ratio_tiles_the_plane_without_a_gap_or_an_overlap(self):
        nums = [X.number(c, q) for c in range(5) for q in range(5)]
        for point in (False, True):
            for n in range(S.RATIOS[0], S.RATIOS[1] + 1):
                lat = S.Lattice(nums, n, point)
                inner = [X.number(c, q) for c in (1, 2, 3) for q in (1, 2, 3)]
                own = {h: lat.owned(h) for h in inner}
                self.assertEqual({len(v) for v in own.values()}, {n * n}, (n, point))
                every = [s for v in own.values() for s in v]
                self.assertEqual(len(every), len(set(every)))
                self.assertEqual(len({lat.name(s, h) for h, v in own.items() for s in v}), len(every))

    def test_numbers_follow_columns_and_rows(self):
        for point in (False, True):
            for n in (3, 6, 7):
                at = {}
                for i, j in S.ring(n):
                    c, q = C.parse_hex(S.local_number(i, j, n, point))
                    x, y = S.plane(i, j, point)
                    # along the lines of hexes, and across them, where odd lines sit half a hex further
                    at[(q, c) if point else (c, q)] = (y, x) if point else (x, y)
                (c0, q0), (x0, y0) = min(at.items())
                for (c, q), (x, y) in at.items():
                    self.assertAlmostEqual(x - x0, (c - c0) * X.SQ3 / 2)
                    self.assertAlmostEqual(y - y0, q - q0 + 0.5 * ((c & 1) - (c0 & 1)))


class Shared(Base):
    def agree(self, parent, nums, ratio, *more):
        seen, twice = {}, 0
        for h in nums:
            _, b = self.child(parent, h, ratio, *more)
            for x in b["hexes"]:
                if x["hex"] in seen:
                    twice += 1
                    self.assertEqual(seen[x["hex"]], (x["terrain"], x["of"], x["shared"]))
                elif "shared" in x:
                    seen[x["hex"]] = (x["terrain"], x["of"], x["shared"])
        return twice

    def test_child_maps_made_apart_agree_on_their_sides(self):
        nums = [X.number(c, q) for c in range(4, 8) for q in range(4, 8)]
        for n in (2, 5, 6):
            self.assertGreater(self.agree(self.hc, nums, n), 16 * n // 2)
        for point in (False, True):
            self.assertGreater(self.agree(self.w, nums[:9], 6, "50km", point), 30)

    def test_the_edge_of_the_map_works_too(self):
        self.agree(self.hc, ["0101", "0102", "0201", "2016", "1916", "2001"], 6)
        d, b = self.child(self.hc, "0101", 6)
        self.assertGreater(b["owned"], 36)
        self.assertTrue(all(ok is not False for _, _, ok, _ in SP.check(d)))


class Child(Base):
    def test_the_parents_terrain_keeps_its_share(self):
        with open(os.path.join(self.hc, "hexcrawl.json"), encoding="utf-8") as f:
            land = {x["hex"]: x["terrain"] for x in json.load(f)["hexes"]}
        for h in sorted(land)[::23]:
            for n in (3, 8):
                _, b = self.child(self.hc, h, n)
                self.assertLessEqual(abs(b["shares"][land[h]] - S.KEEP) * b["owned"], 0.5 + 0.01)

    def test_a_worlds_land_shares_are_kept_and_check_passes(self):
        for h in ("0911", "0404", "1208", "1817"):
            d, b = self.child(self.w, h, 6, "50km")
            for _, name, ok, det in SP.check(d):
                self.assertTrue(ok is not False, (h, name, det))

    def test_check_reports_a_changed_side(self):
        d, b = self.child(self.hc, "0807", 6)
        self.assertTrue(all(ok is not False for _, _, ok, _ in SP.check(d)))
        x = next(x for x in b["hexes"] if "shared" in x)
        x["terrain"] = "lake" if x["terrain"] != "lake" else "hills"
        with open(os.path.join(d, "subhex.json"), "w", encoding="utf-8") as f:
            json.dump(b, f)
        bad = [n for _, n, ok, _ in SP.check(d, determinism=False) if ok is False]
        self.assertIn("subhex: shared sides match the neighbours' maps", bad)

    def test_the_keyed_site_carries_over(self):
        with open(os.path.join(self.hc, "sandbox.json"), encoding="utf-8") as f:
            keys = json.load(f)["keys"]
        for k in keys[::15]:
            _, b = self.child(self.hc, k["hex"], 6)
            self.assertEqual([s["title"] for s in b["sites"] if s.get("parent")], [k["title"]])

    def test_command(self):
        out = os.path.join(self.tmp, "c")
        r = cli("gen", "hexcrawl", "--parent", self.hc, "--hex", "0807", "--out", out)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("in 36 hexes of 1 mi", r.stdout)
        self.assertEqual(cli("check", out).returncode, 0)
        for bad, word in ((("--parent", self.hc), "go together"), (("--parent", self.hc, "--hex", "9901"), "not on"),
                          (("--parent", self.w, "--hex", "0807"), "--hex-size"),
                          (("--parent", self.hc, "--hex", "0807", "--ratio", "40"), "2 to 12"),
                          (("--parent", out, "--hex", "0807"), "not a subhex")):
            r = cli("gen", "hexcrawl", "--out", os.path.join(self.tmp, "x"), *bad)
            self.assertNotEqual(r.returncode, 0, bad)
            self.assertIn(word, r.stderr + r.stdout)


if __name__ == "__main__":
    unittest.main()
