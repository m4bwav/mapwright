"""Tests for fork hints, lair charge distance, world hooks, survey reports and region prospects."""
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
import mpw_lint as L  # noqa: E402


def run_cli(*args):
    buf = io.StringIO()
    with redirect_stdout(buf):
        mpw.main(list(args))
    return buf.getvalue()


def texts(res, check):
    return [w["text"] for w in res["warnings"] if w["check"] == check]


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="mpw-r2s12-")

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def lint(self, plan):
        with open(os.path.join(self.tmp, "recipe.json"), "w", encoding="utf-8") as f:
            json.dump({"kind": "plan", "plan": plan}, f)
        return L.lint(self.tmp)


class TestForks(Base):
    def plan(self, hint):
        links = [["a", "b"], ["b", "c"], {"a": "b", "b": "d", **({"draft": "cold air"} if hint else {})}]
        return {"forks": True, "rooms": [{"id": i} for i in "abcd"], "links": links}

    def test_unhinted_fork_warns(self):
        self.assertEqual(len(texts(self.lint(self.plan(False)), "forks")), 1)
        self.assertEqual(texts(self.lint(self.plan(True)), "forks"), [])

    def test_off_by_default(self):
        p = self.plan(False)
        del p["forks"]
        self.assertEqual(texts(self.lint(p), "forks"), [])


class TestLairCharge(Base):
    def test_door_beyond_charge(self):
        plan = {"rooms": [{"id": "den", "doors": [[0, 0], [20, 0]]}], "links": [],
                "solo": [{"name": "ogre", "room": "den", "rest": [4, 0], "speed": 6}]}
        w = texts(self.lint(plan), "lair-charge")
        self.assertEqual(len(w), 1)
        self.assertIn("(20, 0)", w[0])
        plan["solo"][0]["rest"] = [10, 0]
        self.assertEqual(texts(self.lint(plan), "lair-charge"), [])


class TestWorlds(Base):
    def test_hook_survey_and_prospects(self):
        wd, rd = os.path.join(self.tmp, "w"), os.path.join(self.tmp, "r")
        out = run_cli("gen", "world", "--seed", "3", "--cells", "1600", "--raster", "64", "--hook", "archipelago",
                      "--survey-report", "20", "--out", wd)
        self.assertIn("wrong but certain", out)
        with open(os.path.join(wd, "recipe.json"), encoding="utf-8") as f:
            p = json.load(f)["params"]
        self.assertEqual((p["hook"], p["plates"], p["lat_top"]), ("archipelago", 18, 30.0))
        with open(os.path.join(wd, "survey_gm.json"), encoding="utf-8") as f:
            gm = json.load(f)
        with open(os.path.join(wd, "survey_player.json"), encoding="utf-8") as f:
            pl = json.load(f)
        wrong = [c for c in gm["cells"] if c["wrong"]]
        self.assertTrue(wrong and all(c["reading"] != c["truth"] for c in wrong))
        self.assertTrue(all(c["confidence"] == "certain" for c in pl["cells"]))
        self.assertNotIn("truth", pl["cells"][0])
        run_cli("gen", "region", "--parent", wd, "--cells", "900", "--raster", "64", "--prospects", "--out", rd)
        with open(os.path.join(rd, "prospects.json"), encoding="utf-8") as f:
            pr = json.load(f)
        self.assertTrue(pr["cells"] and pr["best"])
        self.assertTrue(all(0 <= c["ore"] <= 1 and 0 <= c["depletion"] <= 1 for c in pr["cells"]))

    def test_hook_lowers_land_for_ocean(self):
        a = json.loads(run_cli("gen", "world", "--seed", "5", "--cells", "1600", "--raster", "64", "--json",
                               "--out", os.path.join(self.tmp, "a")))
        b = json.loads(run_cli("gen", "world", "--seed", "5", "--cells", "1600", "--raster", "64", "--json",
                               "--hook", "ocean", "--plates", "12", "--lat-top", "60", "--lat-bottom", "0",
                               "--out", os.path.join(self.tmp, "b")))
        self.assertLess(b["land_fraction"], a["land_fraction"])


if __name__ == "__main__":
    unittest.main()
