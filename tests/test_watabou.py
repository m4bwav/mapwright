"""Watabou exports as dungeon and city recipes. The samples are written by hand in the layout of the real exports."""
import json
import math
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import mpw_places as P  # noqa: E402
import mpw_watabou as WB  # noqa: E402

N, E, S = dict(x=0, y=-1), dict(x=1, y=0), dict(x=0, y=1)


def box(x, y, w, h, **k):
    return dict(x=x, y=y, w=w, h=h, **k)


# entrance hall, a round room behind a door, a store behind a secret door, and two passages side by side
DUNGEON = dict(
    version="1.2.4b", title="Test Vault", story="Nobody came back.",
    rects=[box(0, 0, 1, 1), box(-3, -5, 7, 5), box(4, -3, 1, 1), box(5, -5, 5, 5, rotunda=True), box(-4, -3, 1, 1),
           box(-8, -5, 4, 4), box(0, -6, 1, 1), box(1, -6, 1, 1), box(-1, -11, 2, 5), box(1, -11, 3, 5, ending=True)],
    doors=[dict(x=0, y=0, dir=N, type=3), dict(x=4, y=-3, dir=E, type=1), dict(x=-4, y=-3, dir=dict(x=-1, y=0), type=6),
           dict(x=0, y=-6, dir=N, type=4), dict(x=1, y=-6, dir=N, type=2)],
    notes=[dict(text="A cold draught.", ref="1", pos=dict(x=0.5, y=-2.5)),
           dict(text="The hoard.", ref="2", pos=dict(x=-6, y=-3))],
    columns=[dict(x=0, y=-3)], water=[dict(x=6, y=-3), dict(x=7, y=-3), dict(x=40, y=40)])


def sq(x, y, r):
    return [[x - r, y - r], [x + r, y - r], [x + r, y + r], [x - r, y + r]]     # rings are left open, as in the export


def line(width, *c):
    return dict(type="LineString", width=width, coordinates=[list(p) for p in c])


WALL = [[-100, -100], [100, -100], [100, 100], [-100, 100]]
CITY = dict(type="FeatureCollection", features=[
    dict(type="Feature", id="values", roadWidth=8, towerRadius=8, wallThickness=8, generator="mfcg", version="0.12.3"),
    dict(type="Polygon", id="earth", coordinates=[sq(0, 0, 900)]),
    dict(type="GeometryCollection", id="roads", geometries=[line(8, [-10, 10], [-60, 10], [-100, 10], [-800, 40]),
                                                            line(8, [10, 10], [20, 60], [30, 400])]),
    dict(type="GeometryCollection", id="walls", geometries=[dict(type="Polygon", width=8, coordinates=[WALL])]),
    dict(type="GeometryCollection", id="rivers", geometries=[line(20, [-50, -900], [-50, 900])]),
    dict(type="GeometryCollection", id="planks", geometries=[line(5, [100, 0], [130, 0]), line(5, [-65, -20], [-35, -20])]),
    dict(type="MultiPolygon", id="buildings", coordinates=[[sq(40, 40, 8)], [sq(-20, -40, 9)], [[[0, 0], [1, 1], [0, 0]]]]),
    dict(type="MultiPolygon", id="prisms", coordinates=[[sq(0, 0, 2)]]),
    dict(type="MultiPolygon", id="squares", coordinates=[[sq(0, 0, 10)]]),
    dict(type="MultiPolygon", id="greens", coordinates=[]),
    dict(type="MultiPolygon", id="fields", coordinates=[[sq(-300, 0, 30)]]),
    dict(type="MultiPoint", id="trees", coordinates=[[-30, 70]]),
    dict(type="GeometryCollection", id="districts",
         geometries=[dict(type="Polygon", name="Old Town", coordinates=[WALL]),
                     dict(type="Polygon", name="Westgate", coordinates=[[[-160, -40], [-100, -40], [-100, 40], [-160, 40]]])]),
    dict(type="MultiPolygon", id="water", coordinates=[[[[100, -500], [800, -500], [800, 500], [100, 500]]]])])

# a village: its river is an area, its palisade a row of lines that meet at the gate, and it names no walls or districts
VILLAGE = dict(type="FeatureCollection", features=[
    dict(type="Feature", id="values", roadWidth=7, wallThickness=0.7, generator="vg", version="1.6.10"),
    dict(type="Polygon", id="earth", coordinates=[sq(0, 0, 200)]),
    dict(type="MultiPolygon", id="buildings", coordinates=[[sq(20, 30, 5)], [sq(-20, 30, 5)], [sq(0, 60, 4)]]),
    dict(type="MultiPolygon", id="prisms", coordinates=[]),
    dict(type="MultiPoint", id="trees", coordinates=[[-150, 70], [150, 90]]),
    dict(type="GeometryCollection", id="roads",
         geometries=[line(1.4, [0, 10], [0, 60], [0, 200]), line(1.4, [0, 10], [5, -40], [5, -200]),
                     line(1.4, [0, 10], [-60, -20], [-60, -60])]),                    # the third ends in the river
    dict(type="GeometryCollection", id="planks", geometries=[]),
    dict(type="MultiPolygon", id="water", coordinates=[[[[-200, -70], [200, -70], [200, -50], [-200, -50]]]]),
    dict(type="MultiPoint", id="extendable", coordinates=[[-200, -70]]),
    dict(type="MultiPolygon", id="squares", coordinates=[[sq(0, 0, 10)]]),
    dict(type="MultiLineString", id="palisade",
         coordinates=[[[-50, 40], [-30, 60], [0, 60]], [[0, 60], [30, 60], [50, 40]]]),
    dict(type="MultiPolygon", id="fields", coordinates=[[sq(-120, 120, 30)]])])


class Watabou(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.mkdtemp(prefix="mpw-w-")
        self.addCleanup(shutil.rmtree, self.t, True)

    def cli(self, *a, ok=True):
        r = subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "mpw.py"), *a], capture_output=True, text=True,
                           encoding="utf-8")
        if ok:
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        return r

    def bring(self, doc, name, *extra):
        src, out = os.path.join(self.t, name + ".json"), os.path.join(self.t, name)
        with open(src, "w", encoding="utf-8") as f:
            json.dump(doc, f)
        r = self.cli("import", src, "--out", out, *extra)
        return out, r.stdout

    def test_dungeon(self):
        out, said = self.bring(DUNGEON, "vault", "--pps", "20")
        self.assertIn("1 water squares outside", said)
        self.assertNotIn("FAIL", self.cli("check", out).stdout)
        gj, rc = P.load(out, "grid.json"), P.load(out, "recipe.json")
        self.assertEqual((rc["kind"], rc["name"], rc["story"]), ("dungeon", "Test Vault", "Nobody came back."))
        # every square of the export and no other: x0 = -8 - 2, y0 = -11 - 2
        want = set()
        for r in DUNGEON["rects"]:
            for x in range(r["x"], r["x"] + r["w"]):
                for y in range(r["y"], r["y"] + r["h"]):
                    far = math.hypot(x + 0.5 - r["x"] - r["w"] / 2, y + 0.5 - r["y"] - r["h"] / 2)
                    if not r.get("rotunda") or far <= r["w"] / 2:
                        want.add((x + 10, y + 13))
        got = {(x, y) for y, row in enumerate(gj["cells"]) for x, c in enumerate(row) if c != "#"}
        self.assertEqual(got, want)
        self.assertEqual(gj["entrance"], [10, 13])
        self.assertEqual(gj["secrets"], [[6, 10]])
        self.assertEqual(sum(r.count("+") for r in gj["cells"]), 3)     # the archway and the way in are open squares
        self.assertEqual(gj["columns"], [[10, 10]])
        self.assertEqual(gj["water"], [[16, 10], [17, 10]])

    def test_wall_between_side_by_side_passages(self):
        out, _ = self.bring(DUNGEON, "vault", "--pps", "20")
        gj = P.load(out, "grid.json")
        self.assertIn([[11, 7], [11, 8]], gj["thin_walls"])
        self.assertIn([[11, 7], [11, 8]], gj["walls"])
        door = [p for p in gj["portals"] if (p["x"], p["y"]) == (10, 7)][0]
        self.assertEqual(door["bounds"], [[10, 7.5], [11, 7.5]])

    def test_player_copy_keeps_secrets(self):
        out, _ = self.bring(DUNGEON, "vault", "--pps", "20")
        copy = os.path.join(self.t, "players")
        self.cli("export", out, "--to", "player", "-o", copy)
        text = "".join(json.dumps(P.load(copy, n)) for n in ("features.geojson", "grid.json", "recipe.json"))
        for word in ("hoard", "draught", "secret door\"", "Nobody"):
            self.assertNotIn(word, text)
        self.assertEqual([n["ref"] for n in P.load(copy, "grid.json")["notes"]], ["1"])
        said = self.cli("check", copy).stdout                      # a handout has no recipe to make it from
        self.assertNotIn("FAIL", said)
        self.assertIn("a player copy is a handout", said)

    def test_city(self):
        out, said = self.bring(CITY, "port_ash")
        self.assertIn("city Port Ash", said)
        self.assertIn("1 outlines without area", said)
        self.assertNotIn("FAIL", self.cli("check", out).stdout)
        by = {}
        for f in P.load(out, "features.geojson")["features"]:
            by.setdefault(f["properties"]["kind"], []).append(f)
        self.assertEqual(by["building"][0]["geometry"]["coordinates"][0][:-1], sq(40, 40, 8))
        # the wall is open along the shore at x = 100
        self.assertEqual([f["geometry"]["coordinates"] for f in by["wall"]],
                         [[[100, 100], [-100, 100], [-100, -100], [100, -100]]])
        self.assertEqual(sorted(f["geometry"]["coordinates"] for f in by["gate"])[0], [-100, 10])
        self.assertEqual(len(by["gate"]), 2)
        self.assertEqual(len(by["pier"]), 1)
        # one bridge of the export, and one where a road crosses the river: 20 m of water and a metre more at each end
        self.assertEqual([f["geometry"]["coordinates"] for f in by["bridge"]],
                         [[[-65, -20], [-35, -20]], [[-39, 10], [-61, 10]]])
        self.assertIn("1 bridge", said)
        self.assertIn("1 bridge, where a road crosses the water", said)
        self.assertEqual({f["properties"]["name"]: f["properties"]["inside"] for f in by["district"]},
                         {"Old Town": True, "Westgate": False})
        self.cli("render", out, "--style", "fantasy", "-o", os.path.join(self.t, "c.svg"))

    def test_village(self):
        out, said = self.bring(VILLAGE, "hervey_s_crossing")
        self.assertIn("village Hervey's Crossing", said)
        self.assertIn("computed: 1 gate, where a road meets the wall; 1 bridge", said)
        self.assertNotIn("left out", said)
        got = self.cli("check", out).stdout
        self.assertNotIn("FAIL", got)
        self.assertIn("a road ends in the water", got)
        rc, by = P.load(out, "recipe.json"), {}
        self.assertEqual((rc["kind"], rc["import"]["kind"], rc["extent"]),
                         ("city", "fantasy village", [-200, -200, 200, 200]))
        for f in P.load(out, "features.geojson")["features"]:
            by.setdefault(f["properties"]["kind"], []).append(f)
        self.assertEqual([f["properties"]["part"] for f in by["wall"]], ["palisade", "palisade"])
        self.assertEqual([f["geometry"]["coordinates"] for f in by["gate"]], [[0, 60]])
        self.assertEqual([f["geometry"]["coordinates"] for f in by["bridge"]], [[[5, -49], [5, -71]]])
        for style in ("ink-and-parchment", "blueprint", "fantasy"):
            svg = os.path.join(self.t, style + ".svg")
            self.cli("render", out, "--style", style, "-o", svg)
            with open(svg, encoding="utf-8") as f:
                s = f.read()
            self.assertEqual((s.count('class="palisade"'), s.count('class="bridge"')), (2, 1), style)

    def test_the_check_misses_a_bridge(self):
        out, _ = self.bring(VILLAGE, "ford")
        bar = lambda: [b for b in WB.city_bars(out) if "bridges" in b[0]][0]  # noqa: E731
        self.assertTrue(bar()[1], bar())
        fc = P.load(out, "features.geojson")
        fc["features"] = [f for f in fc["features"] if f["properties"]["kind"] != "bridge"]
        P.dump(os.path.join(out, "features.geojson"), fc)
        self.assertFalse(bar()[1], bar())

    def test_a_folder_of_the_first_reader(self):
        # a folder written before villages were known holds no palisade and no computed bridge, and still checks
        for doc, name in ((VILLAGE, "v"), (CITY, "c")):
            out, _ = self.bring(doc, name)
            data = P.load(out, "import.json")
            data["version"] = "watabou-1"
            for k in ("palisade", "earth", "unknown"):
                del data["source"][k]
            old = os.path.join(self.t, name + "-old")
            WB.build(data, old, "1.42.0")
            kinds = [(f["properties"]["kind"], f["properties"].get("part")) for f in P.load(old, "features.geojson")["features"]]
            self.assertNotIn(("wall", "palisade"), kinds)
            self.assertEqual(sum(k == "bridge" for k, _ in kinds), 1 if name == "c" else 0)
            self.assertNotIn("FAIL", self.cli("check", old).stdout)

    def test_unknown_parts_are_named(self):
        doc = dict(VILLAGE, features=VILLAGE["features"] + [dict(type="MultiPoint", id="wells", coordinates=[[1, 1]])])
        self.assertIn("does not know, left out: wells", self.bring(doc, "wells")[1])

    def test_a_road_over_water_with_an_island(self):
        lake = [[[0, 0], [100, 0], [100, 100], [0, 100], [0, 0]], [[40, 40], [60, 40], [60, 60], [40, 60], [40, 40]]]
        self.assertEqual(WB._over_water([[-10, 50], [110, 50]], [lake]), [[[0, 50], [40, 50]], [[60, 50], [100, 50]]])
        self.assertEqual(WB._over_water([[-10, 50], [20, 50], [20, 110]], [lake]), [[[0, 50], [20, 50], [20, 100]]])
        self.assertEqual(WB._over_water([[-10, 50], [30, 50]], [lake]), [])             # it ends in the water
        self.assertEqual(WB._over_water([[30, 50], [-10, 50]], [lake]), [])             # and it begins there

    def test_name_from_the_file(self):
        for path, name in (("a/hervey_s_crossing.json", "Hervey's Crossing"), ("asa_s_sail.json", "Asa's Sail"),
                           ("port_ash.json", "Port Ash"), ("trunwick.json", "Trunwick"), ("st_james_s.json", "St James's"),
                           ("s_hertogen.json", "S Hertogen")):
            self.assertEqual(WB.name_of(path), name)

    def test_check_sees_a_lost_building(self):
        out, _ = self.bring(CITY, "port")
        fc = P.load(out, "features.geojson")
        fc["features"] = [f for f in fc["features"] if f["properties"]["kind"] != "building"]
        P.dump(os.path.join(out, "features.geojson"), fc)
        self.assertIn("building 0 of 2", self.cli("check", out, ok=False).stdout)

    def test_refusals(self):
        src = os.path.join(self.t, "bad.json")
        with open(src, "w", encoding="utf-8") as f:
            json.dump(dict(DUNGEON, rects=[]), f)
        r = self.cli("import", src, "--out", os.path.join(self.t, "x"), ok=False)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("no rooms", r.stderr)
        self.assertIsNone(WB.sniff({"type": "FeatureCollection", "features": [{"type": "Feature"}]}))


if __name__ == "__main__":
    unittest.main()
