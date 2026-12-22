"""The drawing page (serve WORLD --edit)."""
import json
import os
import re
import shutil
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "scripts"))
import mpw_draw as W  # noqa: E402
import mpw_edit as E  # noqa: E402
import mpw_gen as G  # noqa: E402


def files(d):
    out = {}
    for fn in sorted(os.listdir(d)):
        with open(os.path.join(d, fn), "rb") as f:
            out[fn] = f.read()
    return out


class Page(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp(prefix="mpw-draw-")
        cls.world = os.path.join(cls.tmp, "world")
        G.gen_world(5, 1500, cls.world, version="t")
        cls.first = files(cls.world)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def start(self, name):
        out = os.path.join(self.tmp, name)
        srv = W.make_server(self.world, out)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        self.addCleanup(srv.server_close)
        self.addCleanup(srv.shutdown)
        self.assertEqual(srv.server_address[0], "127.0.0.1")
        url = "http://127.0.0.1:%d" % srv.server_address[1]
        with urllib.request.urlopen(url + "/") as r:
            page = r.read().decode("utf-8")
        return out, url, re.search(r'KEY = "([^"@]{20,})"', page).group(1)

    def ask(self, url, path, body=None, **head):
        """(status, answer)"""
        data = None if body is None else body if isinstance(body, bytes) else json.dumps(body).encode()
        try:
            with urllib.request.urlopen(urllib.request.Request(url + path, data, head)) as r:
                raw = r.read()
                return r.status, json.loads(raw) if raw[:1] == b"{" else raw
        except urllib.error.HTTPError as e:
            with e:
                return e.code, json.loads(e.read())

    def test_a_drawing_is_the_edit_that_could_be_typed(self):
        out, url, key = self.start("a")
        before = self.ask(url, "/map.svg")[1]
        self.assertFalse(os.path.exists(out))
        q = dict(do="raise", points=[[480, 480], [560, 520]], by=900, reach=70, fill=False, lakes=False, keep_rivers=False)
        code, s = self.ask(url, "/edit", q, **{"X-Mapwright": key})
        self.assertEqual((code, s["undo"], len(s["edits"])), (200, 1, 1), s)
        self.assertTrue(any(t.startswith("ground:") for t in s["report"]))
        self.assertNotEqual(self.ask(url, "/map.svg")[1], before)
        typed = os.path.join(self.tmp, "typed")
        E.run(self.world, typed, E.make_edit("raise", q["points"], 900, 70))
        self.assertEqual(files(typed), files(out))
        self.assertEqual(files(self.world), self.first)
        self.assertEqual(self.ask(url, "/undo", {}, **{"X-Mapwright": key})[1]["undo"], 0)
        self.assertEqual(files(out), self.first)
        self.assertEqual(self.ask(url, "/map.svg")[1], before)
        self.assertEqual(self.ask(url, "/undo", {}, **{"X-Mapwright": key})[0], 400)

    def test_what_the_command_refuses_changes_nothing(self):
        out, url, key = self.start("b")
        for q, why in ((dict(do="raise", points=[[500, 500]]), "--by"), (dict(do="river", points=[[500, 500]]), "two points"),
                       (dict(do="land", points=[[5000, 5000]]), "outside"), (dict(do="land", points=[["a", 1]]), "convert"),
                       (dict(do="land", points=[]), "1 to 2000 points"), (dict(do="undo", points=[[1, 1]]), "unknown edit"),
                       (dict(do="land", points=["Nowhere"]), "nor a place"), (dict(do="land", points=[[1, 1]], out="x"), "not an edit"),
                       (dict(do="land", points=[[1, 1]] * 3000), "points"), ([1], "not an edit"), (b"{", "")):
            code, s = self.ask(url, "/edit", q, **{"X-Mapwright": key})
            self.assertEqual(code, 400, q)
            self.assertIn(why, s["error"])
        self.assertFalse(os.path.exists(out))

    def test_only_its_own_page_can_ask(self):
        out, url, key = self.start("c")
        q = dict(do="land", points=[[500, 500]])
        self.assertEqual(self.ask(url, "/edit", q)[0], 403)
        self.assertEqual(self.ask(url, "/edit", q, **{"X-Mapwright": "guess"})[0], 403)
        self.assertEqual(self.ask(url, "/edit", q, **{"X-Mapwright": key, "Host": "elsewhere.example"})[0], 403)
        self.assertEqual(self.ask(url, "/", **{"Host": "elsewhere.example"})[0], 403)
        self.assertEqual(self.ask(url, "/../recipe.json")[0], 404)
        self.assertEqual(self.ask(url, "/map.svg?style=nonsense")[0], 404)
        self.assertFalse(os.path.exists(out))

    def test_a_folder_that_holds_a_map_is_not_written_over(self):
        other = os.path.join(self.tmp, "other")
        shutil.copytree(self.world, other)
        with self.assertRaisesRegex(ValueError, "holds a map already"):
            W.make_server(self.world, other)

    def test_the_page_needs_nothing_from_elsewhere(self):
        with open(W.PAGE, encoding="utf-8") as f:
            page = f.read()
        self.assertEqual(set(re.findall(r"https?://[^\s\"']+", page)), {"http://www.w3.org/2000/svg"})
        self.assertEqual(set(re.findall(r"^  (\w+): \{ name", page, re.M)), set(E.ACTIONS))


if __name__ == "__main__":
    unittest.main()
