"""Lands of a whole globe put together again (gen drift --back on a world map): turns, cells, views, fits with a known answer, folders, bars."""
import json
import math
import os
import random
import shutil
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..", "scripts")]
import mpw                  # noqa: E402
import mpw_back as B        # noqa: E402
import mpw_drift as D       # noqa: E402
import mpw_gen as G         # noqa: E402
import mpw_geology as T     # noqa: E402
import mpw_globe as S       # noqa: E402
import mpw_import           # noqa: E402
import mpw_pangaea as A     # noqa: E402
from test_back import SVG, cli, load, read, save, texts     # noqa: E402

FINE = A.DEGREES


def setUpModule():
    A.DEGREES = 2.0         # four times fewer cells than a run of a real map has: quick, and near enough for these lands


def tearDownModule():
    A.DEGREES = FINE


def place(lon, lat):
    return S.vec(math.radians(lon), math.radians(lat))


# one old land of 48 degrees round a middle, torn along three wavy lines that meet there; each third went outward and turned
MID = place(10, 5)
EAST, NORTH = A.northing(MID)
MOVES = []
for _k, (_out, _turn) in enumerate(((22, 15), (24, -20), (20, 10))):
    _t = 2 * math.pi * ((_k + 0.5) / 3 - 0.1)
    _way = tuple(math.cos(_t) * a + math.sin(_t) * b for a, b in zip(EAST, NORTH))
    MOVES.append(S.after(S.spin(S.cross(MID, _way), math.radians(_out)), S.spin(S.step(MID, _way, 2800), math.radians(_turn))))


def third(p):
    """Which part of the old land holds a place, or -1."""
    r, t = S.far(MID, p) / S.R, math.atan2(S.dot(p, NORTH), S.dot(p, EAST))
    if r > math.radians(48 + 4 * math.sin(3 * t + 1) + 2 * math.sin(7 * t)):
        return -1
    t += 0.45 * math.sin(8 * r) + 0.18 * math.sin(19 * r + 1)
    return int((t / (2 * math.pi) + 0.1) % 1.0 * 3)


def today(p):
    """(which part lies at a place today, where in the old land it was), or (-1, None)."""
    for k, g in enumerate(MOVES):
        q = S.put(S.undo(g), p)
        if third(q) == k:
            return k, q
    return -1, None


def torn(path, w=240, h=120):
    """The torn lands of today as a picture of heights."""
    rows = []
    for j in range(h):
        row = []
        for i in range(w):
            k, q = today(place((i + 0.5) / w * 360 - 180, 90 - (j + 0.5) / h * 180))
            row.append(0 if k < 0 else 9000 + int(9000 * abs(math.sin(5 * q[0] + 3 * q[1] + 4 * q[2]))))
        rows.append(row)
    mpw.write_png_grey16(path, rows)


class Turns(unittest.TestCase):
    """Motions on the ball."""

    def test_after_undo_share_and_nearest(self):
        r = random.Random(4)
        some = lambda: S.unit((r.gauss(0, 1), r.gauss(0, 1), r.gauss(0, 1)))        # noqa: E731
        for _ in range(40):
            g, h, p = S.spin(some(), r.uniform(-3, 3)), S.spin(some(), r.uniform(-3, 3)), some()
            self.assertLess(math.dist(S.put(S.after(g, h), p), S.put(g, S.put(h, p))), 1e-12)
            self.assertLess(math.dist(S.put(S.undo(g), S.put(g, p)), p), 1e-12)
            half = S.share(g, 0.5)
            self.assertLess(math.dist(S.put(half, S.put(half, p)), S.put(g, p)), 1e-9)          # two halves are the whole
            pts = [some() for _ in range(8)]
            self.assertLess(max(abs(a - b) for a, b in zip(S.nearest([(q, S.put(g, q)) for q in pts]), g)), 1e-9)
            t, q = S.turned(g, p)
            self.assertLess(max(abs(a - b) for a, b in zip(S.about(t, p, q), g)), 1e-9)         # where a place goes and how it turns say all
            self.assertLess(max(abs(a - b) for a, b in zip(A.turn_of(A.pole(g)), g)), 1e-6)     # and so do a pole and an angle

    def test_half_a_turn_and_none(self):
        for p in ((1.0, 0.0, 0.0), S.unit((1.0, -2.0, 0.5))):
            g = S.spin(p, math.pi)
            q, t = S.axis(g)
            self.assertAlmostEqual(abs(S.dot(p, q)), 1.0)
            self.assertAlmostEqual(t, math.pi)
        self.assertEqual(S.axis(S.STILL)[1], 0.0)
        self.assertEqual(S.bring((0.0, 0.0, 1.0), (0.0, 0.0, 1.0)), S.STILL)
        self.assertLess(math.dist(S.put(S.bring((0.0, 0.0, 1.0), (0.0, 0.0, -1.0)), (0.0, 0.0, 1.0)), (0.0, 0.0, -1.0)), 1e-12)

    def test_where_gives_today_and_the_break(self):
        inner, outer = (60.0, 20.0, 30.0), (-10.0, 80.0, -40.0)
        way = [(outer, 40.0), (inner, 15.0)]
        self.assertEqual(A.where(way, 0.0), S.STILL)
        for a, b in zip(A.where(way, 40.0), S.after(A.turn_of(outer), A.turn_of(inner))):
            self.assertAlmostEqual(a, b)
        for a, b in zip(A.where(way, 20.0), S.after(A.turn_of((-10.0, 80.0, -20.0)), A.turn_of(inner))):     # the later sea is closed, the first half open
            self.assertAlmostEqual(a, b)


class Cells(unittest.TestCase):
    """The cells of the globe and the distances on it."""

    def test_all_cells_have_one_size_and_know_their_place(self):
        net = A.rings(2.0)
        self.assertAlmostEqual(len(net.places) * net.km ** 2 / (4 * math.pi * S.R ** 2), 1.0, delta=0.02)
        r = random.Random(2)
        for _ in range(300):
            p = S.unit((r.gauss(0, 1), r.gauss(0, 1), r.gauss(0, 1)))
            self.assertLess(S.far(p, net.places[net.at(p)]), 1.0 * net.km)
        for c in range(0, len(net.places), 37):
            for o, _ in net.around(c):
                self.assertIn(c, [q for q, _ in net.around(o)])                         # whoever is my neighbour has me for one

    def test_distances_go_over_the_poles_and_the_date_line(self):
        net = A.rings(2.0)
        for lon, lat in ((179, 10), (30, 88), (-120, -70)):
            start = net.at(place(lon, lat))
            d, near = net.spread([start])
            off = [abs(v - S.far(net.places[start], p)) / max(500.0, S.far(net.places[start], p)) for v, p in zip(d, net.places)]
            self.assertLess(max(off), 0.12)
            self.assertLess(sum(off) / len(off), 0.05)
            self.assertEqual(set(near), {start})
            q = place(lon + 3.3, lat - 2.1)
            self.assertAlmostEqual(net.value(d, q), S.far(net.places[start], q), delta=0.75 * net.km)

    def test_lands_of_a_map_are_one_across_its_edge(self):
        net = A.rings(2.0)
        on = [S.far(p, place(180, 0)) < 1500 or S.far(p, place(0, 90)) < 1500 or S.far(p, place(20, 0)) < 1000 for p in net.places]
        self.assertEqual(len(net.parts(on)), 3)                                         # not five: the first two reach over an edge

    def test_the_way_between_two_cells_has_no_gap(self):
        net, r = A.rings(2.0), random.Random(5)
        for _ in range(60):
            a, b = r.randrange(net.n), r.randrange(net.n)
            way = net.way(a, b)
            self.assertEqual((way[0], way[-1]), (a, b))
            for c, o in zip(way, way[1:]):
                self.assertTrue(any(o == q for q, _ in net.around(c)) or any(c == q for v in way for q, _ in net.around(v)))
            self.assertLess(max(min(S.far(net.places[c], net.places[a]), 1e9) for c in way), S.far(net.places[a], net.places[b]) + 2 * net.km)
        self.assertEqual(net.way(7, 7), [7])

    def test_a_line_through_a_strait_frees_an_island(self):
        net = A.rings(2.0)
        z = [500.0 if S.far(p, place(0, 0)) < 3000 or S.far(p, place(36.9, 0)) < 500 else -3000.0 for p in net.places]
        line = lambda lon: {net.at(place(lon, v / 4.0)) for v in range(-60, 61)}        # noqa: E731
        lands = lambda cut: B.pieces(z, 0, 0, net.km, 1.0, on=net, cut=cut, ride=lambda n: 2000.0)      # noqa: E731
        isle = net.at(place(36.9, 0))
        for cut, count in (((), 1), (line(29.7), 2), (line(-31), 1)):                   # none, one in the strait, one on the other side
            lab, n = lands(cut)
            self.assertEqual((n, lab[isle]), (count, count - 1))


class Maps(unittest.TestCase):
    """A map of the whole globe, and the views of it."""

    def test_what_counts_as_the_whole_globe(self):
        for frame, band, good in (((1000.0, 500.0), (90.0, -90.0), True), ((1000.0, 444.0), (80.0, -80.0), True), ((1000.0, 1000.0), (90.0, -90.0), False),
                                  ((1000.0, 500.0), (60.0, 0.0), False), ((1000.0, 300.0), (60.0, -48.0), False), ((1000.0, 876.7), (50.0, -65.0), False)):
            self.assertEqual(A.whole(frame, band), good, (frame, band))

    def test_a_place_and_its_spot(self):
        r = random.Random(7)
        views = [A.Oval(), A.Oval(math.radians(130)), A.Disc(place(40, 30), math.pi)]
        frame = A.Frame((1000.0, 444.0), (80.0, -80.0))
        for _ in range(200):
            p = place(r.uniform(-179, 179), r.uniform(-79, 79))
            self.assertLess(S.far(frame.place(*frame.spot(p)), p), 0.01)
            for v in views:
                q, ok = v.place(*v.show(p))
                self.assertTrue(not ok or S.far(q, p) < 1.0, (p, q))
        self.assertGreater(sum(views[0].place(*views[0].show(place(a, b)))[1] for a in range(-170, 171, 20) for b in range(-80, 81, 20)), 150)

    def test_the_views_keep_areas_true(self):
        for v in (A.Oval(math.radians(40)), A.Disc(place(40, 30), math.radians(150))):
            for lon, lat in ((40, 30), (0, 0), (90, 60), (70, -50)):
                a, b, c = (v.show(place(lon + dx, lat + dy)) for dx, dy in ((0, 0), (0.01, 0), (0, 0.01)))
                area = abs((b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]))
                self.assertAlmostEqual(area / (math.radians(0.01) ** 2 * math.cos(math.radians(lat))), 1.0, delta=0.002)

    def test_plates_cut_by_the_edge_are_one(self):
        nx, ny = 20, 10
        plate = [0 if c % nx < 4 else 1 if c % nx < 12 else 2 for c in range(nx * ny)]
        self.assertEqual(A.welded(plate, nx, ny), {0: 0, 1: 1, 2: 0})
        plate = [3 if c // nx >= 5 and c % nx >= 12 else p for c, p in enumerate(plate)]        # the right side is two plates, each with half the edge
        self.assertEqual(A.welded(plate, nx, ny), {0: 0, 1: 1, 2: 0, 3: 0})

    def test_the_drawn_coast_has_no_teeth_near_a_pole(self):
        frame = A.Frame([1000.0, 500.0], (90.0, -90.0))
        for lat, more in ((70, 0.1), (2, None)):                                        # degrees; how much longer than the circle the coast may be
            y = lambda k, lat=lat: (90.0 - lat + (1 if k % 2 else -1)) / 0.36           # noqa: E731
            ring = [((k + 0.5) / 0.36, y(k)) for k in range(360)] + [(1000.0, y(359)), (1000.0, 0.0), (0.0, 0.0), (0.0, y(0))]
            out = A.calm([(p, k > 359) for k, p in enumerate(ring)], frame)
            self.assertEqual([p for p, _ in out[360:]], ring[360:])                     # what lies on the edge of the map stays
            pts = [p for p, _ in out[:360]]
            if more is None:
                self.assertLess(max(math.dist(p, q) for p, q in zip(pts, ring)), 0.1)
                continue
            long = sum(S.far(frame.place(*p), frame.place(*q)) for p, q in zip(pts, pts[1:]))
            self.assertLess(long, (1 + more) * 2 * math.pi * S.R * math.cos(math.radians(lat)))
            self.assertAlmostEqual(sum(90 - 0.36 * v for _, v in pts) / 360, lat, delta=0.05)       # and the land keeps its size

    def test_a_circle_round_places(self):
        r = random.Random(1)
        heart = place(170, 60)
        pts = [S.step(heart, S.toward(heart, S.unit((r.gauss(0, 1), r.gauss(0, 1), r.gauss(0, 1)))), 3000) for _ in range(60)]
        mid, reach = A.cap(pts)
        self.assertLess(S.far(mid, heart), 150)
        self.assertAlmostEqual(reach * S.R, 3000, delta=60)
        self.assertTrue(all(S.far(mid, p) <= reach * S.R + 1e-6 for p in pts))
        pts = [p for p in A.rings(6.0).places if S.far(p, heart) < math.radians(150) * S.R]             # most of the globe
        mid, reach = A.cap(pts)
        self.assertLess(S.far(mid, heart), 700)
        self.assertAlmostEqual(math.degrees(reach), 150, delta=6)
        net = A.rings(6.0)
        for _ in range(12):                                                             # one to four lands anywhere: no other middle does much better
            lands = [(S.unit((r.gauss(0, 1), r.gauss(0, 1), r.gauss(0, 1))), r.uniform(500, 3500)) for _ in range(r.randint(1, 4))]
            pts = [p for p in net.places if any(S.far(p, q) < km for q, km in lands)]
            best = min(max(S.far(m, p) for p in pts) for m in net.places)
            self.assertLess(A.cap(pts)[1] * S.R, best + 100)


class Fits(unittest.TestCase):
    """Fits with an answer known without the code."""

    def lands(self, moves, parts):
        """Two lands of one disc, torn along a wavy line and moved. parts: on which side of the line a place of the old land lies."""
        net, lab = A.rings(2.0), []
        back = [S.undo(g) for g in moves]
        for p in net.places:
            lab.append(next((k for k, g in enumerate(back) if parts(S.put(g, p)) == k), -1))
        z = [500.0 if k >= 0 else -3000.0 for k in lab]
        return [S.Land(k, lab, z, net, B.STEEP, False, True) for k in range(len(moves))]

    def side(self, p):
        lon, lat = (math.degrees(v) for v in S.lonlat(p))
        if S.far(p, place(0, 0)) > 4200:
            return -1
        return int(lon >= 6 * math.sin(math.radians(lat) * 7) + 3.5 * math.sin(math.radians(lat) * 15 + 1))

    def test_a_land_torn_along_a_wavy_line_goes_back_to_where_it_was(self):
        for pole, turn in (((90, 0), 35), ((60, -20), 40), ((-50, 40), -38)):           # the last way ends beyond the pole of the map
            moves = [S.STILL, S.spin(place(pole[1], pole[0]), math.radians(turn))]
            shapes = self.lands(moves, self.side)
            on = S.Globe(shapes, None, A.rings(2.0), A.GAP, 260.0)
            at = next(on.arrangements())
            found, true = S.after(S.undo(at[0]), at[1]), S.undo(moves[1])
            off = [S.far(S.put(found, (x, y, z)), S.put(true, (x, y, z))) for x, y, z, *_ in shapes[1].coast]
            self.assertLess(sum(off) / len(off), 350.0, (pole, turn))                   # the coasts lie a gap of 150 km apart, and a cell is 222 km

    def test_places_that_lay_side_by_side_come_first(self):
        moves = [S.STILL, S.spin(place(0, 90), math.radians(35))]
        shapes = self.lands(moves, self.side)
        coast = lambda k, lat: min((p[:3] for p in shapes[k].coast), key=lambda p: S.far(p, S.put(moves[k], place(1, lat))))        # noqa: E731
        pairs = [(0, coast(0, a), 1, coast(1, b)) for a, b in ((-24, 0), (2, 26))]      # land 1 went 26 degrees along the crack, says somebody
        for pins, good in ((pairs, True), ((), False)):
            at = next(S.Globe(shapes, None, A.rings(2.0), A.GAP, 260.0, pins).arrangements())
            off = [S.far(S.put(S.after(S.undo(at[0]), at[1]), q), p) for _, p, _, q in pairs]
            self.assertEqual(max(off) < 2 * S.PIN_KM, good, off)


class Folder(unittest.TestCase):
    """A map of a whole globe whose lands were one."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp(prefix="mpw-test-globe-")
        cls.at = lambda _, *p: os.path.join(cls.tmp, *p)
        cls.map, cls.past = os.path.join(cls.tmp, "map"), os.path.join(cls.tmp, "past")
        torn(os.path.join(cls.tmp, "torn.png"))
        mpw_import.run_import([os.path.join(cls.tmp, "torn.png")], cls.map, cells=8000, sea_value=3000, high_m=2500.0, lat_top=90.0, lat_bottom=-90.0, title="Torn")
        cls.code, cls.said = cli("gen", "drift", "--back", "--parent", cls.map, "--out", cls.past)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def closed(self, d):
        """(for each land the motion back to the old world, which third of the old land it is)."""
        dj = load(d, "drift.json")
        frame = A.Frame(dj["start"]["mesh"]["frame"], dj["start"]["band"])
        return [A.where([(e[:3], e[3]) for e in w], dj["myr"]) for w in dj["ways"]], [today(frame.place(*p["spot"]))[0] for p in dj["pieces"]]

    def test_every_land_comes_back_whole_to_where_it_was(self):
        self.assertEqual(self.code, 0, self.said)
        at, own = self.closed(self.past)
        self.assertEqual(sorted(own), [0, 1, 2])
        net = A.rings(2.0)
        for i in range(3):
            for j in range(i):
                found, true = S.after(S.undo(at[i]), at[j]), S.after(MOVES[own[i]], S.undo(MOVES[own[j]]))
                off = [S.far(S.put(found, p), S.put(true, p)) for p in net.places if today(p)[0] == own[j]]
                self.assertLess(sum(off) / len(off), 500.0, (own[i], own[j]))
        bars = B.bars(self.past)
        self.assertEqual([b for b in bars if not b[1]], [])
        self.assertEqual(len(bars), 4)
        m, w, home = load(self.past, "mesh.json"), load(self.map, "mesh.json"), load(self.past, "drift.json")["end"]["home"]
        size = lambda e, on: sum(math.cos(math.radians(90.0 - y * 0.36)) for y, o in zip(e["y"], on) if o)      # noqa: E731
        self.assertAlmostEqual(size(m, [h >= 0 for h in home]) / size(w, [not o for o in w["ocean"]]), 1.0, delta=0.03)     # all of every land is there

    def test_the_run_says_what_it_did(self):
        dj, rc, text = load(self.past, "drift.json"), load(self.past, "recipe.json"), read(self.past, "history.txt")
        self.assertEqual((dj["version"], rc["drift"]["back"], rc["params"]["max_places"]), ("back-2", dj["myr"], -1))
        self.assertTrue(dj["start"]["shallow"])                                         # a picture of heights with a flat sea
        self.assertTrue(all(line in self.said for line in text.split("\n")[4:-1]))
        page = os.path.join(self.past, "plates.svg")
        self.assertEqual([t for t in texts(page) if "million" in t or t == "today"][:2], ["Torn, %d million years ago" % dj["myr"], "today"])
        root = ET.parse(page).getroot()
        views = {g.get("class"): g for g in root.iter(SVG + "svg") if g.get("class")}
        self.assertEqual(set(views), {"then", "now"})
        for name, v in views.items():                                                   # and what is left out, on the globe of today
            self.assertEqual(sum(e.get("class") == "piece" for e in v.iter(SVG + "path")), 3 + (name == "now" and -3 in dj["lab"]))
            self.assertEqual({t.text for t in v.iter(SVG + "text") if t.get("class") == "land"}, {p["name"] for p in dj["pieces"]})
        self.assertEqual(sum(t.startswith(p["name"] + ": ") for t in texts(page) for p in dj["pieces"]), 3)
        when = texts(os.path.join(self.past, "history.svg"), "when")
        self.assertEqual((len(when), when[0], when[-1]), (6, "%d million years ago" % dj["myr"], "today"))

    def test_an_island_that_is_left_out_shows_on_the_globe_of_today(self):
        dj = load(self.past, "drift.json")
        dj["lab"] = [max(k, -1) for k in dj["lab"]]
        M, (x, y) = mpw_import.make_mesh(dj["start"]["mesh"]["seed"], *dj["start"]["mesh"]["frame"], dj["start"]["mesh"]["cells"]), dj["pieces"][0]["spot"]
        count = {}
        for word, lab in (("whole", dj["lab"]), ("less", [-3 if k == 0 and math.hypot(a - x, b - y) < 30 else k for k, a, b in zip(dj["lab"], M["X"], M["Y"])])):
            page = A.views(dict(dj, lab=lab), "Torn")
            root = ET.fromstring(page)
            count[word] = [sum(e.get("class") == "piece" for e in g.iter(SVG + "path")) for g in root.iter(SVG + "svg") if g.get("class")]
            self.assertEqual("islands that the old map leaves out" in page, word == "less")
        self.assertEqual(count, {"whole": [3, 3], "less": [3, 4]})                      # then, now

    def test_the_old_view_keeps_areas_true_wherever_the_lands_lie(self):
        dj = load(self.past, "drift.json")
        M, frame = mpw_import.make_mesh(dj["start"]["mesh"]["seed"], *dj["start"]["mesh"]["frame"], dj["start"]["mesh"]["cells"]), A.Frame(dj["start"]["mesh"]["frame"], dj["start"]["band"])
        true = [sum(math.sqrt(max(0.0, 1 - frame.place(x, y)[2] ** 2)) for x, y, k in zip(M["X"], M["Y"], dj["lab"]) if k == i) for i in range(3)]
        for apart in (0, 100):                                                          # as they lay, and all round the globe
            ways = [[[0, 0, 0, dj["myr"]]] if k == 0 and apart else [[*w[0][:2], w[0][2] + apart * k, w[0][3]], *w[1:]] for k, w in enumerate(dj["ways"])]
            page = ET.fromstring(A.views(dict(dj, ways=ways), "Torn"))
            seen = {e.get("id"): e.get("d") for e in page.iter(SVG + "path") if e.get("class") == "piece"}
            size = []
            for k in range(3):
                rings = [[tuple(map(float, p.split())) for p in r.strip("MZ").split("L")] for r in seen["land0-%d" % k].split("Z") if r]
                size.append(abs(sum(a[0] * b[1] - b[0] * a[1] for r in rings for a, b in zip(r, r[1:] + r[:1]))) / 2)
            for a, b in ((0, 1), (0, 2)):
                self.assertAlmostEqual(size[a] / size[b] / (true[a] / true[b]), 1.0, delta=0.06, msg=str((apart, size, true)))

    def test_the_last_stage_is_the_map_of_today(self):
        s, _ = B.start(self.map)
        _, dj, stages = A.result(s, 2, True)
        self.assertEqual([f["t"] for f in stages], [dj["myr"], 0.0])
        self.assertTrue(B.again_today(s, stages[-1]["today"]))
        self.assertEqual([a for a, b in zip(stages[-1]["today"], s["z"]) if b >= 0], [b for b in s["z"] if b >= 0])
        deep = sorted(v for v in stages[-1]["today"] if v < 0)
        self.assertLess(deep[len(deep) // 2], -3000.0)                                  # the sea keeps the floor of the run, not the flat one of the picture

    def test_a_cut_frees_a_part_and_places_go_side_by_side(self):
        dj = load(self.past, "drift.json")
        k = max(range(3), key=lambda k: dj["pieces"][k]["share"])
        frame = A.Frame(dj["start"]["mesh"]["frame"], dj["start"]["band"])
        x, y = dj["pieces"][k]["spot"]
        a, b = [i for i in range(3) if i != today(frame.place(x, y))[0]]                # the two others met on a crack: a place on either side of it
        ring = [S.step(MID, tuple(math.cos(t * 0.02) * e + math.sin(t * 0.02) * n for e, n in zip(EAST, NORTH)), 3300) for t in range(315)]
        p, q = next((p, q) for p, q in zip(ring, ring[1:] + ring[:1]) if {third(p), third(q)} == {a, b})
        spots = [frame.spot(S.put(MOVES[third(v)], v)) for v in (p, q)]
        cut = "%g,%g %g,%g" % (x, y - 170, x, y + 170)
        code, said = cli("gen", "drift", "--back", "--parent", self.map, "--out", self.at("cut"), "--cut", cut, "--beside", "%g,%g+%g,%g" % (*spots[0], *spots[1]))
        self.assertEqual(code, 0, said)
        new = load(self.at("cut"), "drift.json")
        self.assertEqual((len(new["pieces"]), len(new["start"]["cut"]), len(new["beside"])), (4, 1, 1))
        self.assertIn("Side by side as you said", said)
        e = new["beside"][0]
        self.assertLess(e["then_km"], e["now_km"])
        self.assertEqual([b for b in B.bars(self.at("cut"), False) if not b[1]], [])
        self.assertEqual(sum(c.get("class") == "pin" for c in ET.parse(self.at("cut", "plates.svg")).getroot().iter(SVG + "circle")), 4)
        self.assertGreater(e["now_km"], 3000)

    def test_refusals_say_what_to_do(self):
        x, y = load(self.past, "drift.json")["pieces"][0]["spot"]
        for args, word in ((("--cut", "1,1 9,9"), "parts no land"), (("--cut", "10,10"), "two points or more"), (("--cut", "closing:1,1 9,9"), "two points or more"),
                           (("--beside", "%g,%g" % (x, y)), "wants two places"), (("--beside", "%g,%g+%g,%g" % (x, y, x + 5, y)), "both lie on"),
                           (("--beside", "%g,%g+1,1" % (x, y)), "no land that moves lies at 1,1"), (("--beside", "Nowhere+1,1"), "neither a point"),
                           (("--myr", "1"), "is the least")):
            code, said = cli("gen", "drift", "--back", "--parent", self.map, "--out", self.at("no"), *args)
            self.assertNotEqual(code, 0, args)
            self.assertIn(word, said)
            self.assertFalse(os.path.isdir(self.at("no")), args)
        two, lines = B.said(self.map, ["1,2+3,4; 5,6+7,8;", "9,9+8,8"], ["1,1 2,2; 3,3 4,4 5,5"])         # several in one text
        self.assertEqual(([e[:2] for e in two], [len(v) for v in lines]), ([[[1, 2], [3, 4]], [[5, 6], [7, 8]], [[9, 9], [8, 8]]], [2, 3]))
        name = next(f["properties"] for f in load(self.map, "features.geojson")["features"] if f["properties"]["kind"] in ("land", "ocean"))
        code, said = cli("gen", "drift", "--back", "--parent", self.map, "--out", self.at("no"), "--beside", "%s+1,1" % name["name"])
        self.assertIn("not a place", said)
        code, said = cli("gen", "drift", "--parent", self.map, "--out", self.at("no"), "--beside", "1,1+2,2")
        self.assertIn("goes with --back", said)

    def test_a_plate_map_of_it_says_what_the_lands_are(self):
        T.gen_tectonic(1, self.at("tm"), self.map)
        code, said = cli("gen", "drift", "--back", "--parent", self.at("tm"), "--out", self.at("by"))
        self.assertEqual(code, 0, said)
        dj = load(self.at("by"), "drift.json")
        plate, lab = dj["start"]["plate"], dj["lab"]
        m = load(self.at("by"), "mesh.json")
        boss = A.welded(plate, m["nx"], m["ny"])
        for k in range(len(dj["pieces"])):
            votes = [boss[plate[c]] for c, v in enumerate(lab) if v == k]
            self.assertGreater(max(votes.count(p) for p in set(votes)), 0.8 * len(votes))
        self.assertEqual([b for b in B.bars(self.at("by"), False) if not b[1]], [])
        code, said = cli("gen", "drift", "--back", "--parent", self.at("tm"), "--out", self.at("no"), "--cut", "1,1 9,9")
        self.assertIn("the plates say what the pieces are", said)

    def test_forward_again_it_ends_on_another_today(self):
        dj = load(self.past, "drift.json")
        D.gen_drift(None, self.at("fw"), self.past, myr=dj["myr"])
        self.assertEqual(load(self.at("fw"), "recipe.json")["title"], "Torn, another today")
        self.assertEqual([b for b in D.bars(self.at("fw"), False) if not b[1]], [])

    def test_bars_catch_faults(self):
        was, m = load(self.past, "drift.json"), load(self.past, "mesh.json")

        def bad(change):
            d = os.path.join(tempfile.mkdtemp(dir=self.tmp), "w")
            shutil.copytree(self.past, d)
            dj = load(d, "drift.json")
            change(dj)
            save(d, "drift.json", dj)
            return [b[0] for b in B.bars(d, False) if not b[1]]
        self.assertEqual(bad(lambda dj: None), [])
        self.assertIn("shape and size", bad(lambda dj: dj["ways"][0][0].__setitem__(2, dj["ways"][0][0][2] + 12.0))[0])
        self.assertIn("hardly any land", bad(lambda dj: dj["ledger"][2].__setitem__(2, dj["ledger"][2][1] // 10))[0])
        home, net, wide = list(was["end"]["home"]), G.Grid(m["x"], m["y"], m["sp"]), was["start"]["mesh"]["frame"][0]
        for k in range(3):                                                              # the lands pushed over the flat map instead of round the globe
            cells = [c for c, h in enumerate(home) if h >= 0 and was["lab"][h] == k]
            c = cells[len(cells) // 2]
            dx, dy = m["x"][home[c]] - m["x"][c], m["y"][home[c]] - m["y"][c]
            for c in cells:
                h = net.near((m["x"][c] + dx) % wide, m["y"][c] + dy, 1)[0][1]
                home[c] = h if was["lab"][h] == k else home[c]
        self.assertIn("shape and size", bad(lambda dj: dj["end"].update(home=home))[0])
        d = self.at("faked")
        shutil.copytree(self.past, d)
        data = load(d, "import.json")
        data["z"][max(range(len(data["z"])), key=lambda c: data["z"][c])] += 50.0
        save(d, "import.json", data)
        self.assertEqual([b[2] for b in B.bars(d) if not b[1]], ["differ: heights"])


class Imports(unittest.TestCase):
    def test_a_world_in_degrees_is_no_wider_than_the_globe(self):
        tmp = tempfile.mkdtemp(prefix="mpw-test-round-")
        try:
            ring = lambda x0, y0, x1, y1: [[x0, y0], [x1, y0], [x1, y1], [x0, y1], [x0, y0]]       # noqa: E731
            shapes = [ring(-180, 50, -100, 80), ring(20, -30, 60, 40), ring(120, 10, 180, 70), ring(-180, -90, 180, -72)]
            save(tmp, "world.geojson", dict(type="FeatureCollection", features=[dict(type="Feature", properties={}, geometry=dict(type="Polygon", coordinates=[r])) for r in shapes]))
            mpw_import.run_import([os.path.join(tmp, "world.geojson")], os.path.join(tmp, "w"), cells=2500)
            s = load(os.path.join(tmp, "w"), "import.json")
            self.assertTrue(A.whole(s["frame"], (s["params"]["lat_top"], s["params"]["lat_bottom"])), s["frame"])
            self.assertAlmostEqual(s["frame"][0] / s["frame"][1], 2.0, delta=0.02)
            steep = {}                                                                  # metres up or down from cell to cell, to the east against to the south
            for version in ("import-3", "import-4"):
                mpw_import.build(dict(s, version=version), os.path.join(tmp, version), mpw.VERSION)
                m = load(os.path.join(tmp, version), "mesh.json")
                nx, h = m["nx"], [v * G.ELEV_LAND for v in m["h"]]
                rows = [c for c in range(len(h) - nx) if m["y"][c] > 0.93 * s["frame"][1] and (c + 1) % nx and min(h[c], h[c + 1], h[c + nx]) > 0]
                steep[version] = sum(abs(h[c] - h[c + 1]) for c in rows) / sum(abs(h[c] - h[c + nx]) for c in rows)
            self.assertGreater(len(rows), 50)
            self.assertLess(steep["import-4"], 0.35)                                    # cells ten times as narrow as they are high
            self.assertGreater(steep["import-3"], 2 * steep["import-4"])
        finally:
            shutil.rmtree(tmp, ignore_errors=True)


class Files(unittest.TestCase):
    def test_json_of_a_way_is_a_pole_and_an_angle(self):
        g = S.spin(place(-30, 65), math.radians(74))                                    # as published for Africa and North America, about
        lat, lon, turn = json.loads(json.dumps(A.pole(g)))
        self.assertEqual((round(lat, 3), round(lon, 3), round(turn, 3)), (65.0, -30.0, 74.0))


if __name__ == "__main__":
    unittest.main()
