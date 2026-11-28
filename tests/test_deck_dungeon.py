"""Tests for gen dungeon --deck: room cards laid door to door, wander checks on re-entry, the run ends at the start."""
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


def run_cli(*args):
    buf = io.StringIO()
    with redirect_stdout(buf):
        mpw.main(list(args))
    return buf.getvalue()


class DeckDungeon(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="mpw-deck-")

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def gen(self, seed, *extra):
        out = os.path.join(self.tmp, "d%d" % seed)
        txt = run_cli("gen", "dungeon", "--seed", str(seed), "--deck", "--out", out, *extra)
        with open(os.path.join(out, "grid.json"), encoding="utf-8") as f:
            return out, txt, json.load(f)

    def test_cards_meet_door_to_door(self):
        for seed in range(1, 9):
            g, rects, deck = P.deck_dungeon(48, 36, P.Rng(seed, 2))
            self.assertGreater(deck["laid"], 5)
            self.assertEqual(deck["laid"] + deck["discarded"], deck["cards"])
            self.assertEqual(len(deck["doors"]), len(rects) - 1)
            for x, y in deck["doors"]:
                self.assertEqual(g[y][x], P.DOOR)
            for i, a in enumerate(rects):        # no two cards overlap
                for b in rects[i + 1:]:
                    self.assertTrue(a[0] + a[2] < b[0] or b[0] + b[2] < a[0] or
                                    a[1] + a[3] < b[1] or b[1] + b[3] < a[1])

    def test_walk_ends_at_start_with_wander_on_reentry(self):
        g, rects, deck = P.deck_dungeon(48, 36, P.Rng(3, 2))
        walk = deck["walk"]
        self.assertEqual(walk[0], 0)
        self.assertEqual(walk[-1], 0)
        self.assertNotIn(0, walk[1:-1][:1])
        self.assertEqual(set(walk), set(range(len(rects))))
        seen, re = set(), []
        for i, r in enumerate(walk):
            if r in seen:
                re.append(i)
            seen.add(r)
        self.assertEqual([w["step"] for w in deck["wander"]], re[:-1])   # the final return ends the run
        self.assertEqual(len(deck["wander"]), len(rects) - 2)

    def test_cli_seeded_and_checks_pass(self):
        out, txt, gj = self.gen(4)
        self.assertIn("deck:", txt)
        self.assertIn("ends at the start", txt)
        self.assertEqual(gj["entrance"], [gj["rooms"][0]["x"] + 2, gj["rooms"][0]["y"] + 2])
        self.assertEqual(gj["rooms"][0]["card"], "Entry stair")
        _, _, again = self.gen(4)
        self.assertEqual(gj["deck"], again["deck"])
        other = os.path.join(self.tmp, "o")
        run_cli("gen", "dungeon", "--seed", "5", "--deck", "--out", other)
        with open(os.path.join(other, "grid.json"), encoding="utf-8") as f:
            self.assertNotEqual(json.load(f)["deck"]["draws"], gj["deck"]["draws"])
        rep = run_cli("check", out)
        self.assertNotIn("FAIL", rep)
        self.assertIn("deck walk enters every laid room", rep)
        with open(os.path.join(out, "features.geojson"), encoding="utf-8") as f:
            kinds = [ft["properties"]["kind"] for ft in json.load(f)["features"]]
        self.assertEqual(kinds.count("wander check"), len(gj["deck"]["wander"]))

    def test_deck_rejects_method(self):
        with self.assertRaises(SystemExit):
            with redirect_stdout(io.StringIO()):
                self.gen(1, "--method", "cave")


if __name__ == "__main__":
    unittest.main()
