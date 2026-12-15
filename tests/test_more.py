"""Tests for the eight map types in mpw_more: every check bar passes over many seeds, regeneration is byte
identical, the CLI writes and checks each kind, and broken maps fail their bars."""
# harvestwright: 1yhf9c0 https://www.reddit.com/r/proceduralgeneration/comments/1yhf9c0/trying_to_add_more_variance_to_my_planet_generator/ tier - 2026-12-14 (gen wfc --share tests)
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

    def test_wfc_share(self):
        # --share draws a per-map terrain mix and pre-collapses cells by it: bars pass, the mix differs from seed
        # to seed, and maps made without it keep their recipe keys
        mixes = []
        for s in (1, 2, 3):
            out = self.sweep("wfc", (s,), w=24, h=16, share=8)
            d = json.load(open(os.path.join(out, "tiles.json"), encoding="utf-8"))
            self.assertEqual((d["share"], len(d["mix"])), (8, len(M.WFC_TILES)))
            self.assertAlmostEqual(sum(d["mix"]), 1.0, places=3)
            mixes.append(d["mix"])
        self.assertEqual(len({tuple(m) for m in mixes}), 3)
        out = self.sweep("wfc", (4,), w=32, h=24, island=True, share=12)
        g = json.load(open(os.path.join(out, "tiles.json"), encoding="utf-8"))["grid"]
        self.assertTrue(all(v == 0 for v in g[0]))
        plain = os.path.join(self.tmp, "wfc-plain")
        M.gen_wfc(1, plain, w=16, h=12)
        self.assertNotIn("share", json.load(open(os.path.join(plain, "recipe.json"), encoding="utf-8"))["params"])
        self.assertNotIn("mix", json.load(open(os.path.join(plain, "tiles.json"), encoding="utf-8")))
        with self.assertRaises(ValueError):
            M.gen_wfc(1, plain, w=8, h=8, share=17)
        self.assertIn("wrote", run_cli("gen", "wfc", "--seed", "5", "--out", plain, "--w", "16", "--h", "12",
                                       "--share", "4"))
        self.assertIn("PASS byte-identical", run_cli("check", plain))

    def test_wfc_share_bar_fails_a_broken_mix(self):
        out = os.path.join(self.tmp, "wfc-badmix")
        M.gen_wfc(2, out, w=16, h=12, share=4)
        p = os.path.join(out, "tiles.json")
        d = json.load(open(p, encoding="utf-8"))
        d["mix"] = d["mix"][:-1]
        json.dump(d, open(p, "w", encoding="utf-8"))
        rows = M.check(out, determinism=False)
        self.assertFalse(rows[-1][2])

    def test_skirmish(self):
        self.sweep("skirmish", range(1, 21))
        self.sweep("skirmish", range(1, 11), players=4)

    def test_metro(self):
        self.sweep("metro", range(1, 21))
        self.sweep("metro", range(1, 4), lines=8, grid=60)

    def test_metro_labels_never_overlap(self):
        for kw in (dict(), dict(lines=8, grid=30)):
            for seed in range(1, 31):
                out = os.path.join(self.tmp, "ml-%d-%d" % (seed, len(kw)))
                M.gen_metro(seed, out, **kw)
                d = json.load(open(os.path.join(out, "metro.json"), encoding="utf-8"))
                boxes = [(b["x0"], b["y0"], b["x1"], b["y1"]) for b in d["labels"]]
                self.assertEqual(len(boxes), len(d["stations"]))
                W = d["grid"] * M.MS + 2 * M.MPAD
                for i, a in enumerate(boxes):
                    self.assertTrue(a[0] >= 0 and a[1] >= 0 and a[2] <= W and a[3] <= W, (seed, a))
                    for b in boxes[:i]:
                        self.assertFalse(M._box_hit(a, b, 0), (seed, kw, a, b))
        d["labels"][1] = dict(d["labels"][0])
        self.assertFalse(M._metro_bars(d)[0][1])

    def test_metroidvania(self):
        self.sweep("metroidvania", range(1, 121))
        self.sweep("metroidvania", range(1, 21), abilities=6, cols=14, rows=9)
        self.sweep("metroidvania", range(1, 21), abilities=2, cols=6, rows=4, loops=1.0)
        a, b = os.path.join(self.tmp, "mv-a"), os.path.join(self.tmp, "mv-b")
        M.gen_metroidvania(9, a)
        M.gen_metroidvania(9, b)
        for f in ("metroidvania.json", "map.svg"):
            self.assertEqual(open(os.path.join(a, f), "rb").read(), open(os.path.join(b, f), "rb").read())
        M.gen_metroidvania(10, b)
        self.assertNotEqual(open(os.path.join(a, "map.svg"), "rb").read(), open(os.path.join(b, "map.svg"), "rb").read())

    def test_metroidvania_bars_catch_softlock_and_lost_item(self):
        out = os.path.join(self.tmp, "mv-broken")
        M.gen_metroidvania(4, out)
        d = json.load(open(os.path.join(out, "metroidvania.json"), encoding="utf-8"))
        # move the first ability behind its own gate: no longer completable
        last = [r for r in d["rooms"] if r["zone"] == len(d["abilities"])][0]
        bad = json.loads(json.dumps(d))
        bad["abilities"][0]["room"] = [last["x"], last["y"]]
        self.assertFalse(M._mv_bars(bad)[1][1])
        # make every door at the start a one-way drop out of it: the player cannot come back
        bad = json.loads(json.dumps(d))
        for dr in bad["doors"]:
            if d["start"] in (dr["a"], dr["b"]):
                other = dr["b"] if dr["a"] == d["start"] else dr["a"]
                dr["oneway"], dr["gate"] = [d["start"], other], None
        self.assertFalse(M._mv_bars(bad)[2][1])

    def test_render_converts_map_svg(self):
        out = os.path.join(self.tmp, "mv-render")
        M.gen_metroidvania(2, out)
        svg = os.path.join(self.tmp, "mv.svg")
        self.assertIn("wrote", run_cli("render", out, "-o", svg))
        self.assertEqual(open(svg, encoding="utf-8").read(), open(os.path.join(out, "map.svg"), encoding="utf-8").read())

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
