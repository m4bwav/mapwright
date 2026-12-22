"""The swatches of a legend, found and read (read, read --legend)."""
import os
import random
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "scripts"))
import mpw_legend as L  # noqa: E402
import mpw_read as R  # noqa: E402

KEY = [(201, 199, 167), (95, 127, 90), (230, 210, 154), (185, 178, 166), (79, 138, 99), (122, 84, 60)]


def picture(k=1, noise=0, legend=True, w=400, h=300):
    """A sea with an island in the colours of the legend, and the legend in a pale box, k times as large."""
    rnd = random.Random(5)
    rows = [[(170, 205, 225)] * w for _ in range(h)]

    def box(x0, y0, x1, y1, c):
        for y in range(y0, y1):
            rows[y][x0:x1] = [c] * (x1 - x0)
    for i, c in enumerate(KEY):
        box(200 + 23 * i, 60 + 9 * i, 260 + 17 * i, 150 + 11 * i, c)
    if legend:
        box(8, 100, 130, 230, (250, 250, 250))
        for i, c in enumerate(KEY):
            box(16, 110 + 18 * i, 38, 122 + 18 * i, (40, 40, 40))
            box(17, 111 + 18 * i, 37, 121 + 18 * i, c)
            for x in range(46, 90, 5):                                      # something like lettering
                box(x, 113 + 18 * i, x + 2, 120 + 18 * i, (20, 20, 20))
    out = []
    for row in rows:
        for _ in range(k):
            out.append(bytearray(v for p in row for _ in range(k)
                                 for v in ([max(0, min(255, q + rnd.randint(-noise, noise))) for q in p] if noise else p)))
    return R.Image(w * k, h * k, out, "test")


class Legend(unittest.TestCase):
    def test_a_clean_legend_is_exact(self):
        got = L.find(picture())
        self.assertEqual([q[4] for q in got], KEY)
        self.assertEqual(got[0][:4], (17, 111, 37, 121))

    def test_a_wide_picture_gives_the_same_colours(self):
        got = L.find(picture(k=4))
        self.assertEqual([q[4] for q in got], KEY)
        self.assertLessEqual(abs(got[0][0] - 68), 4)

    def test_noise_moves_a_colour_little(self):
        got = L.find(picture(noise=6))
        self.assertEqual(len(got), len(KEY))
        for q, c in zip(got, KEY):
            self.assertLessEqual(max(abs(a - b) for a, b in zip(q[4], c)), 4)

    def test_no_legend_is_said_so(self):
        img = picture(legend=False)
        self.assertEqual(L.find(img), [])
        found, why = L.report(img)
        self.assertIsNone(found)
        self.assertIn("--legend", why)
        with self.assertRaisesRegex(ValueError, "inside the picture"):
            L.find(img, (900, 900, 950, 950))

    def test_names_come_from_the_line_of_the_swatch(self):
        words = [dict(text=t, box=[x, y, x + 20, y + 8]) for t, x, y in (
            ("tundra", 46, 112), ("boreal", 46, 130), ("forest", 70, 130), ("Portwen", 300, 130))]
        found, _ = L.report(picture(), None, words)
        self.assertEqual([r["label"] for r in found["value"]][:3], ["tundra", "boreal forest", None])
        self.assertTrue(found["for_import"].startswith("#c9c7a7=tundra,#5f7f5a=boreal forest,#e6d29a=?,"))

    def test_read_reports_it(self):
        img = picture()
        with tempfile.TemporaryDirectory() as tmp:
            p = os.path.join(tmp, "m.png")
            with open(p, "wb") as f:
                f.write(R.png_rgb_bytes(img.w, img.h, img.rows))
            for box in (None, (8, 100, 130, 230)):
                rep = R.read_report(p, ocr=lambda _: R.unsure("no text"), legend=box)
                self.assertEqual([r["colour"] for r in rep["legend"]["value"]], ["#%02x%02x%02x" % c for c in KEY])


if __name__ == "__main__":
    unittest.main()
