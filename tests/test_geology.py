"""Tests for the geologic map types: bars pass over seeds, regeneration is byte identical, broken data fails."""
import json
import os
import shutil
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "scripts"))
import mpw  # noqa: E402
import mpw_gen  # noqa: E402
import mpw_geology as G  # noqa: E402


class GeologyTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp(prefix="mpw-geo-")

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def test_geology_bars_over_seeds(self):
        for s in range(1, 7):
            out = os.path.join(self.tmp, "g%d" % s)
            G.gen_geology(s, out, w=80, h=60, units=3 + s)
            for n, name, ok, det in G.check(out, determinism=s < 3):
                self.assertTrue(ok, "seed %d bar %d %s: %s" % (s, n, name, det))

    def test_no_fault_no_pluton(self):
        out = os.path.join(self.tmp, "plain")
        G.gen_geology(4, out, w=60, h=40, fault=False, pluton=False, fold=False)
        d = json.load(open(os.path.join(out, "geology.json")))
        self.assertIsNone(d["fault"])
        self.assertTrue(all(ok for _, _, ok, _ in G.check(out)))
        obj = open(os.path.join(out, "block.obj")).read()
        self.assertTrue(obj.count("\nf ") > 100 and len(obj.split("\nv ")[1].split()) == 6)

    def test_broken_superposition_fails(self):
        out = os.path.join(self.tmp, "bad")
        G.gen_geology(2, out, w=60, h=40)
        p = os.path.join(out, "geology.json")
        d = json.load(open(p))
        col = d["section"]["columns"][5]
        col.reverse()
        json.dump(d, open(p, "w"))
        bars = {name: ok for _, name, ok, _ in G.check(out, determinism=False)}
        self.assertFalse(bars["superposition: younger over older, no gaps or overlaps down every section column"])

    def test_tectonic_cli(self):
        w = os.path.join(self.tmp, "world")
        mpw_gen.gen_world(5, 3000, w, raster_px=128, version="test")
        t = os.path.join(self.tmp, "tect")
        mpw.main(["gen", "tectonic", "--seed", "2", "--parent", w, "--out", t])
        rows = G.check(t)
        self.assertTrue(all(ok for _, _, ok, _ in rows), rows)
        with self.assertRaises(ValueError):
            G.gen_tectonic(1, os.path.join(self.tmp, "x"), t)


if __name__ == "__main__":
    unittest.main()
