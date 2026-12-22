"""Marks on a picture before its import (serve PICTURE --out NEW)."""
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import mpw_draw as W  # noqa: E402
import mpw_marks as K  # noqa: E402
import mpw_read as R  # noqa: E402


def files(d):
    out = {}
    for fn in sorted(os.listdir(d)):
        with open(os.path.join(d, fn), "rb") as f:
            out[fn] = f.read()
    return out


class Marks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp(prefix="mpw-marks-")
        rows = [bytearray(b"".join(bytes((225, 215, 170) if 60 < x < 440 and 50 < y < 250 or x < 40 and y < 30 else (120, 170, 215))
                                   for x in range(500))) for y in range(300)]
        cls.png = os.path.join(cls.tmp, "map.png")
        with open(cls.png, "wb") as f:
            f.write(R.png_rgb_bytes(500, 300, rows))

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def start(self, name):
        out = os.path.join(self.tmp, name)
        srv = W.make_server(self.png, out)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        self.addCleanup(srv.server_close)
        self.addCleanup(srv.shutdown)
        url = "http://127.0.0.1:%d" % srv.server_address[1]
        with urllib.request.urlopen(url + "/") as r:
            page = r.read().decode("utf-8")
        self.assertNotIn("@@", page)
        return out, url, re.search(r'KEY = "([^"]{20,})"', page).group(1)

    def send(self, url, key, q):
        try:
            with urllib.request.urlopen(urllib.request.Request(url + "/import", json.dumps(q).encode(), {"X-Mapwright": key})) as r:
                return r.status, json.loads(r.read())
        except urllib.error.HTTPError as e:
            with e:
                return e.code, json.loads(e.read())

    def test_marks_are_the_import_that_could_be_typed(self):
        out, url, key = self.start("new")
        with urllib.request.urlopen(url + "/picture") as r, open(self.png, "rb") as f:
            self.assertEqual((r.headers["Content-Type"], r.read()), ("image/png", f.read()))
        q = dict(ignore=[[45, 35, 0, 0]], places=[dict(kind="capital", x=200, y=150, name="Old, Port"), dict(kind="town", x=350, y=100, name="Mill")],
                 mountains=[[[280, 120], [400, 120], [400, 220], [280, 220]]], sea="#78AAD7", scale=dict(a=[100, 280], b=[200, 280], km=60),
                 cells=1500)
        code, s = self.send(url, key, q)
        self.assertEqual(code, 200, s)
        self.assertTrue(s["done"])
        with open(os.path.join(out, "mesh.json"), encoding="utf-8") as f:
            m = json.load(f)
        self.assertAlmostEqual(m["kmu"], 0.3, places=4)             # 500 pixels are 300 km, and the frame is 1000 units wide
        self.assertGreater(max(m["h"][c] for c in range(len(m["x"])) if 560 < m["x"][c] < 800 and 240 < m["y"][c] < 440),
                           1.3 * max(m["h"][c] for c in range(len(m["x"])) if 130 < m["x"][c] < 400))
        self.assertTrue(all(o for x, y, o in zip(m["x"], m["y"], m["ocean"]) if x < 80 and y < 60))     # the boxed corner
        with open(os.path.join(out, "features.geojson"), encoding="utf-8") as f:
            names = {t["properties"].get("name") for t in json.load(f)["features"]}
        self.assertLessEqual({"Old, Port", "Mill"}, names)
        first = files(out)
        shutil.rmtree(out)
        args = shlex.split(s["command"].replace("\\", "/"))
        self.assertEqual(args[:3], ["python", "scripts/mpw.py", "import"])
        r = subprocess.run([sys.executable] + args[1:], cwd=ROOT, capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(files(out), first)

    def test_a_drawn_coast_and_points_in_the_water(self):
        out, _, _ = self.start("line")
        m = K.Marks(self.png, out, "atlas")
        args, files_ = m.command(dict(outline=True, river="#46607A", water=[[20, 30], [m.w, m.h]]))
        self.assertEqual(args[1:6], ["--outline", "--sea-at", "20,30", "--sea-at", "%d,%d" % (m.w - 1, m.h - 1)])
        self.assertEqual(args[6:8], ["--river-colour", "#46607a"])
        self.assertEqual(files_, {})
        with self.assertRaisesRegex(ValueError, "drawn line"):
            m.command(dict(water=[[20, 30]]))

    def test_bad_marks_change_nothing(self):
        out, url, key = self.start("bad")
        for q, why in ((dict(places=[dict(kind="realm", x=5, y=5, name=" ")]), "no name"), (dict(places=[dict(kind="cow", x=5, y=5, name="A")]), "not a kind"),
                       (dict(ignore=[[0, 0, 900, 5]]), "outside"), (dict(mountains=[[[1, 1], [2, 2]]]), "three points"),
                       (dict(scale=dict(a=[1, 1], b=[1, 1], km=5)), "scale"), (dict(cells=10 ** 9), "cells"), (dict(border="red"), ""),
                       (dict(border="#123456"), "border"), ([], "not marks")):
            code, s = self.send(url, key, q)
            self.assertEqual(code, 400, q)
            self.assertIn(why, s["error"])
        self.assertEqual(self.send(url, "guess", {})[0], 403)
        self.assertEqual([f for f in os.listdir(self.tmp) if f.startswith("bad")], [])
        os.makedirs(out)
        open(os.path.join(out, "recipe.json"), "w").close()
        with self.assertRaisesRegex(ValueError, "holds a map already"):
            K.Marks(self.png, out, "atlas")

    def test_the_page_needs_nothing_from_elsewhere(self):
        for name in (K.PAGE, os.path.join(W.DATA, "page.css")):
            with open(name, encoding="utf-8") as f:
                text = f.read()
            self.assertLessEqual(set(re.findall(r"https?://[^\s\"']+", text)), {"http://www.w3.org/2000/svg"})
        with open(K.PAGE, encoding="utf-8") as f:
            kinds = json.loads(re.search(r"const KINDS = (\[.*?\]);", f.read()).group(1))
        self.assertEqual(set(kinds), set(K.KINDS))


if __name__ == "__main__":
    unittest.main()
