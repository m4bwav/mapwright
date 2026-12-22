"""Tests for `import --outline`: maps whose coast is a drawn line and whose sea has the colour of the land."""
import math
import os
import random
import shutil
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "scripts"))
import mpw_import as I  # noqa: E402
import mpw_read as R  # noqa: E402

W, H = 400, 300
PAPER, INK, BLUE = (226, 208, 165), (70, 50, 30), (70, 96, 122)


def island(cx, cy, r, n=720):
    return [(cx + r * math.cos(t) * (1 + 0.15 * math.sin(3 * t)), cy + r * math.sin(t)) for t in (2 * math.pi * i / n for i in range(n))]


def paper(lines, gaps=(), px=1.3, blue=()):
    """Dots of ink along the lines on spotted paper that darkens to the right; no ink near the gaps, given as (x, y, width)."""
    rnd = random.Random(3)
    rows = []
    for y in range(H):
        r = bytearray()
        for x in range(W):
            d = rnd.randint(-6, 6) - 50 * x // W
            r += bytes(v + d for v in PAPER)
        rows.append(r)
    for line, ink in [(ln, BLUE) for ln in blue] + [(ln, INK) for ln in lines]:
        for (x0, y0), (x1, y1) in zip(line, line[1:]):
            n = int(2 * math.hypot(x1 - x0, y1 - y0)) + 1
            for i in range(n):
                x, y = x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n
                if any(math.hypot(x - a, y - b) < g / 2 for a, b, g in gaps):
                    continue
                for q in range(max(0, int(y - px)), min(H, int(y + px) + 1)):
                    for p in range(max(0, int(x - px)), min(W, int(x + px) + 1)):
                        rows[q][3 * p:3 * p + 3] = bytes(ink)
    return rows


class Outline(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp(prefix="mpw-outline-")

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def read(self, rows, **opts):
        path = os.path.join(self.tmp, self.id().split(".")[-1] + ".png")
        with open(path, "wb") as f:
            f.write(R.png_rgb_bytes(W, H, rows))
        return I.read_picture(path, dict(outline=True, **opts))[0]

    def wrong(self, L, land):
        """Share of the picture on the wrong side, given a test for land."""
        kx, ky = len(L.water[0]) / W, len(L.water) / H
        pts = [(x, y) for y in range(12, H - 12, 3) for x in range(12, W - 12, 3)]
        return sum(bool(L.water[int(y * ky)][int(x * kx)]) == bool(land(x, y)) for x, y in pts) / len(pts)

    @staticmethod
    def inside(ring):
        rows = I.fill_rings([ring], W, H, 1, 1)
        return lambda x, y: rows[y][x]

    def test_the_inside_of_a_coast_is_land(self):
        a = island(180, 150, 90)
        self.assertLess(self.wrong(self.read(paper([a + a[:1]])), self.inside(a)), 0.02)

    def test_gaps_are_found_and_closed(self):
        a = island(180, 150, 90)
        gaps = [(*a[i], 5) for i in (40, 300, 500)]
        self.assertLess(self.wrong(self.read(paper([a + a[:1]], gaps)), self.inside(a)), 0.03)
        with self.assertRaisesRegex(ValueError, "no closed coast"):
            self.read(paper([a + a[:1]], [(*a[40], 40)]))
        self.assertLess(self.wrong(self.read(paper([a + a[:1]], [(*a[40], 14)]), gap=16), self.inside(a)), 0.06)

    def test_points_name_the_sea_and_the_lakes(self):
        coast, lake = [(x, 210 + 12 * math.sin(x / 25)) for x in range(-2, W + 3)], island(200, 90, 30)
        rows, dry = paper([coast, lake + lake[:1]]), self.inside(lake)

        def land(x, y):
            return y < 210 + 12 * math.sin(x / 25) and not dry(x, y)
        L = self.read(rows, sea_at=[(200, 270), (200, 90)])         # the land runs off three sides of the picture
        self.assertLess(self.wrong(L, land), 0.015)
        self.assertGreater(self.wrong(self.read(rows, sea_at=[(200, 270)]), land), 0.02)       # the lake was not named

    def test_a_drawn_border_and_the_insides_of_letters_are_not_land(self):
        a = island(150, 150, 80)
        border = [[(q, q), (W - 1 - q, q), (W - 1 - q, H - 1 - q), (q, H - 1 - q), (q, q)] for q in (3, 8)]
        o = island(330, 60, 2.5)
        L = self.read(paper([a + a[:1], o + o[:1]] + border))
        self.assertLess(self.wrong(L, self.inside(a)), 0.02)
        self.assertEqual(sum(1 - v for r in L.water[:20] for v in r), 0)
        self.assertEqual(sum(1 - v for r in L.water[40:80] for v in r[310:350]), 0)

    def test_rivers_and_lakes_by_the_colour_of_their_lines(self):
        a, lake = island(180, 150, 110), island(150, 120, 14)
        river = [(200 + 2 * i, 130 + i + 5 * math.sin(i / 6)) for i in range(0, 36)]
        road = [(100, 170), (250, 175)]                 # drawn over the river, in ink
        rows = paper([a + a[:1], road], px=1, blue=[river, lake + lake[:1]])
        L = self.read(rows, river_colour="#46607a")
        kx, ky = L.w / W, L.h / H
        got = [(x0 + (x1 - x0) * i / 9, y0 + (y1 - y0) * i / 9) for ln in L.rivers for (x0, y0), (x1, y1) in zip(ln, ln[1:]) for i in range(10)]
        for x, y in river[3:-3]:
            self.assertLess(min(math.hypot(p / kx - x, q / ky - y) for p, q in got), 5)
        for p, q in got:
            self.assertLess(min(math.hypot(p / kx - x, q / ky - y) for x, y in river), 4)       # neither road, coast nor lake shore
        ky, kx = len(L.water) / H, len(L.water[0]) / W
        self.assertTrue(L.water[int(120 * ky)][int(150 * kx)])
        self.assertFalse(L.water[int(150 * ky)][int(150 * kx)])
        self.assertFalse(self.read(rows).water[int(120 * ky)][int(150 * kx)])
        with self.assertRaisesRegex(ValueError, "no line on the land"):
            self.read(rows, river_colour="#ff00ff")

    def test_boxes_at_the_edge_do_not_part_the_sea(self):
        a = [(-2, 120), (120, 90), (260, 100), (402, 130)], [(402, 200), (250, 220), (120, 215), (-2, 190)]
        ring = [(0, 120), (120, 90), (260, 100), (W, 130), (W, 200), (250, 220), (120, 215), (0, 190)]

        def land(x, y, f=self.inside(ring)):
            return f(x, y)
        # land from edge to edge: the sea has two parts, and a line parts them, not a box
        self.assertGreater(self.wrong(self.read(paper(a)), land), 0.2)
        self.assertLess(self.wrong(self.read(paper(a), sea_at=[(200, 40), (200, 260)]), land), 0.03)
        b = island(200, 150, 80)
        box = [(200, 0, 260, 75), (200, 225, 260, 300)]          # two boxes that reach from the edge to the island
        self.assertLess(self.wrong(self.read(paper([b + b[:1]]), ignore=box), self.inside(b)), 0.04)

    def test_refusals(self):
        a = island(180, 150, 90)
        rows = paper([a + a[:1]])
        for opts, why in ((dict(sea_colour="#3366aa"), "leave out"), (dict(sea_at=[(900, 5)]), "outside"), (dict(gap=500), "--gap wants"),
                          (dict(outline=False, gap=3), "go with --outline"), (dict(outline=False), "--outline when the coast")):
            with self.assertRaisesRegex(ValueError, why):
                self.read(rows, **opts) if opts.get("outline", True) else I.read_picture(os.path.join(self.tmp, "test_refusals.png"), opts)


if __name__ == "__main__":
    unittest.main()
