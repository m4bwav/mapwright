"""Tests for the hand-drawn dungeon and battle looks (old-school, vellum, battlemat) in mpw_tactical."""
import io
import os
import shutil
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from contextlib import redirect_stdout

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "scripts"))
import mpw  # noqa: E402
import mpw_places as P  # noqa: E402
import mpw_tactical as T  # noqa: E402


def run_cli(*args):
    buf = io.StringIO()
    with redirect_stdout(buf):
        mpw.main(list(args))
    return buf.getvalue()


def cells_of(rows):
    return lambda x, y: rows[y][x] == "."


class TestOutlines(unittest.TestCase):
    def test_square_block_is_one_ring(self):
        rows = ["....", "....", "...."]
        ls = T.loops(cells_of(rows), 4, 3)
        self.assertEqual(len(ls), 1)
        self.assertEqual(sorted(T.simplify(ls[0])), [(0, 0), (0, 3), (4, 0), (4, 3)])

    def test_diagonal_cells_stay_apart(self):
        rows = [".#", "#."]
        self.assertEqual(len(T.loops(cells_of(rows), 2, 2)), 2)

    def test_hole_is_its_own_ring(self):
        rows = ["...", ".#.", "..."]
        ls = T.loops(cells_of(rows), 3, 3)
        self.assertEqual(len(ls), 2)
        self.assertEqual(sorted(len(T.simplify(r)) for r in ls), [4, 4])

    def test_chaikin_rounds_inside_the_hull(self):
        ring = [(0, 0), (4, 0), (4, 4), (0, 4)]
        out = T.chaikin(ring, 3)
        self.assertEqual(len(out), 4 * 2 ** 3)
        self.assertTrue(all(0 <= x <= 4 and 0 <= y <= 4 for x, y in out))
        self.assertFalse(set(ring) & set(out), "every sharp corner is cut")

    def test_organic_is_seeded(self):
        ls = T.loops(cells_of(["...", "..."]), 3, 2)
        self.assertEqual(T.organic(ls, 5), T.organic(ls, 5))
        self.assertNotEqual(T.organic(ls, 5), T.organic(ls, 6))


class TestLooks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp(prefix="mpw-tactical-")

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def gen(self, name, *args):
        out = os.path.join(self.tmp, name)
        if not os.path.exists(out):
            run_cli("gen", *args, "--out", out)
        return out

    def svg(self, d, style=None):
        s = P.render_svg(d, style)
        ET.fromstring(s.encode("utf-8"))           # well-formed
        return s

    def test_defaults(self):
        self.assertEqual(P.DEFAULT_PSTYLE["dungeon"], "old-school")
        self.assertEqual(P.DEFAULT_PSTYLE["battle"], "battlemat")

    def test_dungeon_old_school(self):
        d = self.gen("cyc", "dungeon", "--method", "cyclic", "--seed", "3", "--branches", "4", "--w", "32", "--h", "24")
        s = self.svg(d)
        for c in ("hatch", "floor", "walls", "doors", "stairs", "goal", "labels"):
            self.assertIn('class="%s"' % c, s)
        self.assertEqual(s, self.svg(d))           # same recipe, same bytes

    def test_dungeon_vellum_has_paper(self):
        d = self.gen("bsp", "dungeon", "--seed", "5", "--w", "30", "--h", "24")
        s = self.svg(d, "vellum")
        self.assertIn('class="paper"', s)
        self.assertIn('class="hatch"', s)

    def test_blueprint_still_drawn_flat(self):
        d = self.gen("bsp", "dungeon", "--seed", "5", "--w", "30", "--h", "24")
        s = self.svg(d, "blueprint")
        self.assertNotIn('class="hatch"', s)
        self.assertIn('<g class="walls"', s)

    def test_cave_outline_is_smooth(self):
        d = self.gen("sol", "dungeon", "--method", "cave", "--cave-type", "solution", "--seed", "8", "--w", "40",
                     "--h", "30")
        s = self.svg(d)
        path = s.split('class="floor" d="')[1].split('"')[0]
        nums = path.replace("M", " ").replace("L", " ").replace("Z", " ").split()
        self.assertTrue(any("." in n for n in nums), "rounded outline leaves the whole-pixel corners")

    def test_cave_types_differ(self):
        lava = self.svg(self.gen("lava", "dungeon", "--method", "cave", "--cave-type", "lava", "--seed", "13"))
        ice = self.svg(self.gen("ice", "dungeon", "--method", "cave", "--cave-type", "glacial", "--seed", "13"))
        self.assertIn('class="glow"', lava)
        self.assertIn('class="cracks"', ice)
        self.assertIn(T.CAVE_LOOK["lava"]["rock"], lava)
        self.assertIn(T.CAVE_LOOK["glacial"]["rock"], ice)

    def test_battlemat(self):
        d = self.gen("battle", "battle", "--seed", "7")
        s = self.svg(d)
        for c in ("ground", "canopy", "torches", "grid", "legend", "map"):
            self.assertIn('class="%s"' % c, s)
        self.assertTrue('class="ruin"' in s or 'class="boulders"' in s)

    def test_deck_dungeon_renders(self):
        d = self.gen("deck", "dungeon", "--deck", "--seed", "4")
        self.assertIn('class="hatch"', self.svg(d))

    def test_dungeon_frame(self):
        d = self.gen("bsp", "dungeon", "--seed", "5", "--w", "30", "--h", "24")
        for st in (None, "vellum"):
            s = self.svg(d, st)
            for c in ("band" if st is None else "hatch", "cartouche", "compass", "scale"):
                self.assertIn('class="%s"' % c, s)

    def test_chambers(self):
        import json
        d = self.gen("lava", "dungeon", "--method", "cave", "--cave-type", "lava", "--seed", "13")
        with open(os.path.join(d, "recipe.json"), encoding="utf-8") as f:
            self.assertEqual(json.load(f)["params"]["cave"]["chambers"], 5)
        s = self.svg(d)
        for c in ("lava-core", "lava-halo", "ledges", "stalagmites"):
            self.assertIn('class="%s"' % c, s)
        import mpw_gen as G
        import mpw_caves as C
        g0, _ = C.typed_cave(48, 36, P.Rng(4, 2), "solution")
        st = {}
        g1, _ = C.typed_cave(48, 36, P.Rng(4, 2), "solution", st, 4)
        f0 = sum(r.count(".") for r in g0)
        f1 = sum(r.count(".") for r in g1)
        self.assertEqual(len(st["chambers"]), 4)
        self.assertEqual(f1 - f0, st["chamber_squares_opened"])
        self.assertGreater(f1, f0)
        self.assertTrue(all(g1[0][x] == "#" and g1[-1][x] == "#" for x in range(48)), "border stays rock")

    def test_road_and_swamp(self):
        import json
        d = self.gen("road", "battle", "--seed", "7", "--road")
        with open(os.path.join(d, "grid.json"), encoding="utf-8") as f:
            gj = json.load(f)
        self.assertTrue(gj["road"])
        for x, yc in gj["road"]:
            xi = int(x)
            if 0 <= xi < gj["w"]:
                self.assertNotEqual(gj["cells"][int(yc)][xi], "T", "no tree on the road")
        self.assertIn('class="road"', self.svg(d))
        self.assertEqual(P.check(d) and [b for b in P.check(d) if b[-2] is False], [])
        sw = self.svg(self.gen("swamp", "battle", "--seed", "7", "--biome", "swamp"))
        self.assertIn('class="swamp-water"', sw)
        self.assertIn('class="reeds"', sw)

    def test_styles_bound_to_kinds(self):
        with self.assertRaises(ValueError):
            P.pstyle("battlemat", "dungeon")
        with self.assertRaises(ValueError):
            P.pstyle("old-school", "city")
        self.assertEqual(P.pstyle("vellum", "dungeon")[0], "vellum")
        self.assertEqual(P.pstyle("blueprint", "battle")[0], "blueprint")


if __name__ == "__main__":
    unittest.main()
