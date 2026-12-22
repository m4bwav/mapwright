"""Dots of towns found on a picture, and the list and close-ups made of them."""
import csv
import json
import math
import os
import shutil
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(os.path.dirname(HERE), "scripts"), HERE]
import mpw_import as I  # noqa: E402
import mpw_marks as K  # noqa: E402
import mpw_read as R  # noqa: E402
import mpw_towns as T  # noqa: E402
from test_import import run  # noqa: E402
from test_symbols import Sheet  # noqa: E402

TOWNS = [(200, 180, 5), (330, 170, 3), (420, 220, 3), (190, 280, 3), (300, 270, 5), (420, 320, 1.6), (230, 390, 1.6), (340, 380, 3)]


def letters(s, x, y, text):
    """Separate letters of thin strokes, 5 by 9 pixels, from the digits of the close-up sheets, on cleared ground as maps have it."""
    for j in range(y - 3, y + 12):
        s.rows[j][3 * (x - 3):3 * (x + 8 * len(text) + 1)] = bytes(s.rows[150][3 * 150:3 * 151]) * (8 * len(text) + 4)
    for d, ch in enumerate(text):
        for q, v in enumerate(T.GLYPHS[int(ch)]):
            if v == "1":
                for j in range(1 if q // 3 == 4 else 2):
                    for i in range(1 if q % 3 == 2 else 2):
                        p = 3 * (x + 7 * d + 2 * (q % 3) + i)
                        s.rows[y + 2 * (q // 3) + j][p:p + 3] = bytes((50, 35, 25))


def country():
    """An island with dots of three sizes, a name beside each, a road through some, and names and trees that are no towns."""
    s = Sheet()
    s.line((200, 180), (330, 170), (420, 220), (300, 270), (190, 280))
    for x, y, r in TOWNS:
        for j in range(-6, 7):
            for i in range(-6, 7):
                if math.hypot(i, j) <= r:
                    s.rows[y + j][3 * (x + i):3 * (x + i) + 3] = bytes((50, 35, 25))
        letters(s, x + 8, y - 5, "2745310")
    for x, y in ((250, 450), (270, 330), (360, 450)):
        letters(s, x, y, "74025")
        s.tree(x - 40, y, 5)
    return s


class Towns(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp(prefix="mpw-towns-")
        cls.png = os.path.join(cls.tmp, "map.png")
        country().save(cls.png)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def test_dots_are_found_and_nothing_else(self):
        got = T.towns(R.load_image(self.png))
        self.assertEqual(len(got), len(TOWNS), got)
        for kind, x, y in got:
            r = min((math.hypot(x - a, y - b), q) for a, b, q in TOWNS)
            self.assertLess(r[0], 2)
            self.assertEqual(kind, {5: "city", 3: "town", 1.6: "village"}[r[1]])
        self.assertEqual(len(T.towns(R.load_image(self.png), [(150, 150, 290, 420)])), len(TOWNS) - 3)

    def test_list_close_ups_and_import(self):
        out = os.path.join(self.tmp, "towns.csv")
        code, said = run("read", self.png, "--towns", out)
        self.assertEqual(code, 0, said)
        self.assertEqual(json.loads(said)["towns"], len(TOWNS))
        sheet = R.load_image(os.path.join(self.tmp, "towns.png"))
        self.assertEqual((sheet.w, sheet.h), (T.COLUMNS * (T.TILE[0] * T.ZOOM + 4), 2 * (T.TILE[1] * T.ZOOM + 4)))
        x, y = 2 + T.TILE[0] * T.ZOOM // 2, 2 + T.TILE[1] * T.ZOOM // 2
        self.assertLess(sum(sheet.rows[y][3 * x:3 * x + 3]), 200)                 # the first town stands in the middle of its tile
        with open(out, encoding="utf-8", newline="") as f:
            rows = list(csv.reader(f))
        self.assertEqual(rows[0], ["kind", "x", "y", "name"])
        rows[1][3], rows[2][3] = "Harrow", "Midford"
        with open(out, "w", encoding="utf-8", newline="") as f:
            csv.writer(f).writerows(rows)
        d = os.path.join(self.tmp, "world")
        r = I.run_import([self.png, out], d, cells=1500)
        self.assertTrue(any(n.startswith("6 towns on the map have no name") for n in r["notes"]))
        with open(os.path.join(d, "features.geojson"), encoding="utf-8") as f:
            names = [q["properties"]["name"] for q in json.load(f)["features"] if q["properties"]["kind"] == "settlement"]
        self.assertEqual((len(names), len(set(names))), (len(TOWNS), len(TOWNS)))
        self.assertLessEqual({"Harrow", "Midford"}, set(names))
        self.assertTrue(all(names))
        import mpw_gen as G
        self.assertEqual([b for b in G.check(d) if not b[2]], [])

    def test_no_dots_and_bad_boxes(self):
        empty = os.path.join(self.tmp, "empty.png")
        Sheet(120).save(empty)
        out = os.path.join(self.tmp, "none.csv")
        self.assertIn("no dots of towns", run("read", empty, "--towns", out)[1])
        self.assertFalse(os.path.exists(out))
        self.assertIn("--ignore wants", run("read", self.png, "--towns", out, "--ignore", "1,2")[1])

    def test_the_page_asks_for_them(self):
        m = K.Marks(self.png, os.path.join(self.tmp, "page"), "atlas")
        got = m.posts["/towns"](dict(ignore=[[290, 420, 150, 150]]))["towns"]
        self.assertEqual(len(got), len(TOWNS) - 3)
        args, files = m.command(dict(places=[dict(got[0], name="")]))
        self.assertIn("%s,%s,%s,\n" % (got[0]["kind"], float(got[0]["x"]), float(got[0]["y"])), list(files.values())[0])


if __name__ == "__main__":
    unittest.main()
