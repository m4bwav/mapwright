"""Plate boundaries drawn by hand: lines closed into plates, motions that suit them, and the page to draw them on."""
import contextlib
import io
import json
import math
import os
import re
import shlex
import shutil
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "scripts"))
import mpw  # noqa: E402
import mpw_bounds as B  # noqa: E402
import mpw_draw as W  # noqa: E402
import mpw_gen as G  # noqa: E402
import mpw_geology as Y  # noqa: E402
import mpw_plates as P  # noqa: E402
import mpw_sketch as S  # noqa: E402

BOX = (0.0, 0.0, 1000.0, 1000.0)


def flat(n=50):
    """Open sea, n by n cells, their middles on a plain grid."""
    sp = 1000.0 / n
    return dict(nx=n, ny=n, sp=sp, gx0=0, gy0=0, x=[(c % n + 0.5) * sp for c in range(n * n)], y=[(c // n + 0.5) * sp for c in range(n * n)],
                h=[-0.5] * (n * n), ocean=[True] * (n * n))


def cli(*args):
    o = io.StringIO()
    with contextlib.redirect_stdout(o), contextlib.redirect_stderr(o):
        try:
            code = mpw.main(list(args)) or 0
        except SystemExit as x:
            code = x.code or 0
    return code, o.getvalue()


class Lines(unittest.TestCase):
    def test_reading(self):
        self.assertEqual(B.parse("closing:1,2 3,4.5"), ("closing", [(1, 2), (3, 4.5)]))
        self.assertEqual(B.parse("1,2 3,4")[0], None)
        for bad in ("colliding:1,2 3,4", "1,2", "1,2 3", "a,b c,d", "1,nan 2,3", ""):
            with self.assertRaises(ValueError):
                B.parse(bad)
        line = dict(type="LineString", coordinates=[[1000, 999000], [5000, 990000]])
        fc = dict(type="FeatureCollection", features=[dict(type="Feature", properties=dict(kind="parting"), geometry=line)])
        self.assertEqual(B.from_geojson(fc), [("parting", [(1.0, 1.0), (5.0, 10.0)])])
        self.assertEqual(B.from_geojson(dict(fc, mapwright=dict(coordinates="map")))[0][1][0], (1000, 999000))
        with self.assertRaises(ValueError):
            B.from_geojson(dict(type="FeatureCollection", features=[]))

    def test_loose_ends(self):
        through = [(0, 500), (1000, 500)]
        _, e = B.close([through, [(300, 480), (300, 0)]], BOX)                       # 20 short of the other line
        self.assertEqual([(q["line"], q["to"], q["how"]) for q in e], [(2, [300, 500], "joined")])
        _, e = B.close([through, [(300, 300), (320, 0)]], BOX)                       # 200 short: straight on
        self.assertEqual((e[0]["how"], e[0]["length"] > 199, e[0]["to"][1]), ("carried on", True, 500))
        self.assertLess(e[0]["to"][0], 300)
        self.assertEqual(B.close([through, [(300, 530), (300, 0)]], BOX)[1], [])     # ran over it: the tail is left loose
        _, e = B.close([[(200, 200), (600, 200), (600, 600), (210, 230)]], BOX)      # nearly a ring
        self.assertEqual([q["to"] for q in e], [[200, 200]])
        self.assertEqual(B.close([[(200, 200), (230, 200), (215, 230), (200, 200)]], BOX)[1], [])
        _, e = B.close([[(20, 500), (980, 480)]], BOX)
        self.assertEqual(sorted(q["to"][0] for q in e), [0, 1000])
        _, e = B.close([[(500, 22), (500, 1000)], [(524, 20), (800, 1000)]], BOX)    # the edge, not the end of the neighbour
        self.assertEqual([q["to"] for q in e], [[500, 0], [524, 0]])

    def test_cells_part_where_the_line_runs(self):
        m = flat()
        ring = [[(300, 300), (700, 300), (700, 700), (300, 700), (300, 300)]]
        lab, scraps = B.split(B.walls(ring, m), m)
        self.assertEqual([p != lab[0] for p in lab], [300 < x < 700 and 300 < y < 700 for x, y in zip(m["x"], m["y"])])
        self.assertEqual(scraps, 0)
        slant = [[(-10, 130), (1010, 777)]]
        lab, _ = B.split(B.walls(slant, m), m)
        self.assertEqual([p != lab[0] for p in lab], [y > 130 + (x + 10) * 647 / 1020 for x, y in zip(m["x"], m["y"])])
        lab, scraps = B.split(B.walls(slant + [[(480, 100), (520, 100), (520, 140), (480, 140), (480, 100)]], m), m)
        self.assertEqual((len(set(lab)), scraps), (2, 1))
        with self.assertRaisesRegex(ValueError, "part no plates"):
            B.plates(m, 1, [(None, [(0, 0), (0, 900)])])
        with self.assertRaisesRegex(ValueError, "leaves the map"):
            B.plates(m, 1, [(None, [(0, 500), (2000, 500)])])

    def test_kinds_come_from_one_motion_a_plate(self):
        m = flat()
        for kind, other in B.KINDS.items():
            f = B.plates(m, 1, [(kind, [(0, 450), (1000, 550)])])
            self.assertEqual([b["type"] for b in f["bounds"]], [other])
            self.assertNotIn("why", f["lines"][0])
        f = B.plates(m, 1, [("closing", [(300, 300), (700, 300), (700, 700), (300, 700), (300, 300)])])
        self.assertEqual(f["lines"][0]["why"], "turns")                               # no plate closes on every side
        self.assertGreater(f["lines"][0]["became"]["parting"], 20)
        f = B.plates(m, 1, [("closing", [(0, 300), (1000, 300)]), ("parting", [(0, 700), (1000, 700)])])
        self.assertEqual([r["became"][r["asked"]] for r in f["lines"]], [100, 100])
        f = B.plates(m, 1, [("closing", [(0, 500), (500, 500)]), ("closing", [(500, 500), (1000, 500)]), ("sliding", [(500, 500), (500, 0)]),
                            ("closing", [(500, 500), (500, 1000)])])
        lab, vel = f["plate"], f["velocity"]
        for bd in f["bounds"]:                                                        # and every kind is what the arrows say
            p, q = bd["plates"]
            rx, ry = vel[p][0] - vel[q][0], vel[p][1] - vel[q][1]
            here = {(a, b) for a, b, _ in bd["edges"]}
            close = [(rx * u + ry * v) / (math.hypot(rx, ry) or 1) for a, b, _, u, v in P.edges_of(lab, m) if (a, b) in here]
            mean = sum(close) / len(close)
            self.assertEqual(bd["type"], "transform" if abs(mean) < 0.45 else "convergent" if mean > 0 else "divergent")


class Folder(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp(prefix="mpw-bounds-")
        cls.world = os.path.join(cls.tmp, "w")
        G.gen_world(5, 2500, cls.world)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def path(self, *p):
        return os.path.join(self.tmp, *p)

    def test_folder_checks_and_says_what_it_did(self):
        code, said = cli("gen", "tectonic", "--parent", self.world, "--out", self.path("t"), "--boundary", "closing:100,40 480,500 500,960",
                         "--boundary", "parting:510,480 800,300")
        self.assertEqual(code, 0, said)
        self.assertIn("3 plates from 2 lines", said)
        self.assertIn("line 2: its end at 800,300 was carried on to 1", said)
        self.assertEqual([b for b in Y.check(self.path("t")) if not b[2]], [])
        with open(self.path("t", "map.svg"), encoding="utf-8") as f:
            self.assertIn("Plates drawn on", f.read())
        with open(self.path("t", "tectonic.json"), encoding="utf-8") as f:
            d = json.load(f)
        d["plate"][0] = 1 - min(1, d["plate"][0])                                      # a plate that no line encloses is caught
        with open(self.path("t", "tectonic.json"), "w", encoding="utf-8") as f:
            json.dump(d, f)
        self.assertIn("every boundary lies on a drawn line", [b[1] for b in Y.check(self.path("t"), determinism=False) if not b[2]])
        code, said = cli("gen", "tectonic", "--parent", self.world, "--out", self.path("no"), "--boundary", "0,500 1000,500", "--plates", "4")
        self.assertNotEqual(code, 0)
        self.assertIn("without --fit and --plates", said)

    def test_the_page_draws_what_the_command_draws(self):
        out = self.path("page")
        srv = W.make_server(self.world, out, plates=mpw.VERSION)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        self.addCleanup(srv.server_close)
        self.addCleanup(srv.shutdown)
        url = "http://127.0.0.1:%d" % srv.server_address[1]
        with urllib.request.urlopen(url + "/") as r:
            page = r.read().decode("utf-8")
        self.assertNotIn("@@", page)
        key = re.search(r'KEY = "([^"]{20,})"', page).group(1)

        def send(path, q):
            try:
                with urllib.request.urlopen(urllib.request.Request(url + path, json.dumps(q).encode(), {"X-Mapwright": key})) as r:
                    return r.status, json.loads(r.read())
            except urllib.error.HTTPError as e:
                with e:
                    return e.code, json.loads(e.read())
        for bad in (dict(lines=[]), dict(lines=[dict(kind="odd", points=[[0, 0], [9, 9]])]), dict(lines=[dict(points=[[0, 0]])]), [],
                    dict(lines=[dict(points=[[0, 0], [0, 900]])])):
            self.assertEqual(send("/plates", bad)[0], 400)
            self.assertFalse(os.path.exists(os.path.join(out, "recipe.json")))
        code, s = send("/plates", dict(lines=[dict(kind="closing", points=[[90.04, 0], [500, 1000]]), dict(kind=None, points=[[330, 480], [980, 200]])]))
        self.assertEqual((code, s["plates"], len(s["lines"])), (200, 3, 2), s)
        with urllib.request.urlopen(url + "/map.svg?style=plates") as r:
            self.assertRegex(r.read().decode("utf-8")[:300], r'viewBox="0 0 1000 1000"')
        args = shlex.split(s["command"].replace(os.sep, "/"))[2:]
        args[args.index("--out") + 1] = self.path("typed").replace(os.sep, "/")
        code, said = cli(*args)
        self.assertEqual(code, 0, said)
        for fn in ("recipe.json", "tectonic.json", "map.svg"):
            with open(os.path.join(out, fn), "rb") as f, open(self.path("typed", fn), "rb") as g:
                self.assertEqual(f.read(), g.read(), fn)
        code, s = send("/fit", dict(plates=5))
        self.assertEqual(code, 200)
        m = G.load(self.world, "mesh.json")
        got = B.plates(m, 5, [(q["kind"], q["points"]) for q in s["lines"]])
        self.assertEqual(len(got["velocity"]), len(P.fit(m, 5, 5)["velocity"]))
        self.assertEqual(len(S.Sketch(self.world, out, "atlas").lines), 2)               # a second sitting goes on with the lines
        with self.assertRaisesRegex(ValueError, "holds a map already"):
            S.Sketch(self.world, self.world, "atlas")
        self.assertIn("plates are drawn on a world", cli("serve", self.world, "--plates")[1])


if __name__ == "__main__":
    unittest.main()
