"""Fantasy-style hand-inked lettering (per-letter dy and tilt), seeded and bounded.
Fantasy hand-inked lettering (_inked_attrs): harvest spritefusion-atlas, technique from https://www.spritefusion.com/blog/making-a-fantasy-map-like-a-16th-century-atlas, written fresh.
"""
import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
import mpw_render as R


class InkedLettering(unittest.TestCase):
    def test_bounded_and_seeded(self):
        a = R._inked_attrs(7, "Northmarch", 14)
        self.assertEqual(a, R._inked_attrs(7, "Northmarch", 14))
        self.assertNotEqual(a, R._inked_attrs(8, "Northmarch", 14))
        dys = [float(v) for v in a[0][4:-1].split()]
        rots = [float(v) for v in a[1][8:-1].split()]
        self.assertEqual(len(dys), 10)
        self.assertEqual(len(rots), 10)
        pos = 0.0
        for d in dys:
            pos += d
            self.assertLessEqual(abs(pos), 0.04 * 14 + 0.011)
        self.assertTrue(all(abs(r) <= 3.0 for r in rots))
        self.assertTrue(any(abs(d) > 0 for d in dys))


if __name__ == "__main__":
    unittest.main()
