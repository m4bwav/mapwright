"""Tests for the eight map types in mpw_more: every check bar passes over many seeds, regeneration is byte
identical, the CLI writes and checks each kind, and broken maps fail their bars."""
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
import mpw_gen  # noqa: E402
import mpw_more as M  # noqa: E402


def run_cli(*args):
    buf = io.StringIO()
    with redirect_stdout(buf):
        mpw.main(list(args))
    return buf.getvalue()


class MoreTypesTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp(prefix="mpw-more-")
        cls.world = os.path.join(cls.tmp, "world")
        mpw_gen.gen_world(3, 3000, cls.world, raster_px=256, version="test")

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def sweep(self, kind, seeds, **kw):
        for s in seeds:
            out = os.path.join(self.tmp, "%s-%d-%d" % (kind, s, len(kw)))
            M.GEN[kind](s, out, **kw)
            bars = M.check(out, determinism=(s == seeds[0]))
            bad = [b for b in bars if not b[2]]
            self.assertEqual(bad, [], "%s seed %d %r" % (kind, s, kw))
        return out

    def test_nodemap(self):
        self.sweep("nodemap", range(1, 31))
        self.sweep("nodemap", range(1, 6), floors=10, width=5, paths=3, easy=True)

    def test_roomgrid(self):
        self.sweep("roomgrid", range(1, 31))
        self.sweep("roomgrid", range(1, 6), level=6)

    def test_platformer(self):
        self.sweep("platformer", range(1, 41))
        self.sweep("platformer", range(1, 6), cols=6, rows=3)

    def test_wfc(self):
        self.sweep("wfc", (1, 2), w=24, h=16)
        out = self.sweep("wfc", (3,), w=32, h=24, island=True)
        g = json.load(open(os.path.join(out, "tiles.json"), encoding="utf-8"))["grid"]
        self.assertGreater(sum(v >= 2 for row in g for v in row), 50)

    def test_skirmish(self):
        self.sweep("skirmish", range(1, 21))
        self.sweep("skirmish", range(1, 11), players=4)

    def test_metro(self):
        self.sweep("metro", range(1, 21))
        self.sweep("metro", range(1, 4), lines=8, grid=60)

    def test_maze(self):
        for algo in ("backtracker", "wilson", "prim", "kruskal"):
            self.sweep("maze", range(1, 6), algo=algo)
        out = self.sweep("maze", (1,), braid=1.0)
        d = json.load(open(os.path.join(out, "maze.json"), encoding="utf-8"))
        self.assertLess(d["dead_ends"], d["dead_ends_before_braid"] / 4)

    def test_realms(self):
        self.sweep("realms", range(1, 6), parent=self.world)

    def test_bars_catch_breakage(self):
        out = os.path.join(self.tmp, "broken")
        M.gen_maze(1, out)
        p = os.path.join(out, "maze.json")
        d = json.load(open(p, encoding="utf-8"))
        d["links"].append([[0, 0], [2, 0]])
        json.dump(d, open(p, "w", encoding="utf-8"))
        self.assertFalse(all(b[2] for b in M.check(out)))
        M.gen_platformer(2, out)
        p = os.path.join(out, "level.json")
        d = json.load(open(p, encoding="utf-8"))
        d["tiles"] = [r.replace("X", "#") for r in d["tiles"]]
        x = d["tiles"][-2]
        d["tiles"][-2] = x[:1] + "X" + x[2:]
        d["tiles"] = [("#" * len(r) if 0 < i < len(d["tiles"]) - 2 else r) for i, r in enumerate(d["tiles"])]
        json.dump(d, open(p, "w", encoding="utf-8"))
        self.assertFalse(M.check(out, determinism=False)[0][2])

    def test_cli(self):
        for kind in M.KINDS:
            out = os.path.join(self.tmp, "cli-" + kind)
            extra = ["--parent", self.world] if kind == "realms" else []
            extra += ["--w", "16", "--h", "12"] if kind == "wfc" else []
            self.assertIn("wrote", run_cli("gen", kind, "--seed", "2", "--out", out, *extra))
            self.assertIn("PASS byte-identical", run_cli("check", out))
            self.assertTrue(os.path.isfile(os.path.join(out, "map.svg")))

    def test_bad_args(self):
        with self.assertRaises(ValueError):
            M.gen_skirmish(1, os.path.join(self.tmp, "x"), players=3)
        with self.assertRaises(ValueError):
            M.gen_maze(1, os.path.join(self.tmp, "x"), algo="eller")


if __name__ == "__main__":
    unittest.main()
