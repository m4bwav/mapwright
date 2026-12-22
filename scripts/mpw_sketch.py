"""Plate boundaries drawn on a world in the browser (`serve WORLD --plates --out NEW`)."""
import json
import os
import re
import threading

import mpw_bounds as B
import mpw_gen as G
import mpw_geology as Y
import mpw_plates as P
import mpw_render as D

PAGE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "plates.html")
MOST = 60


class Sketch:
    """The lines of one sitting. The page sends all of them after every change; the folder is written anew each time."""

    def __init__(self, src, out, style, version="0"):
        rc = G.load(src, "recipe.json")
        if rc.get("kind") != "world":
            raise ValueError("--plates works on a world folder, not a %s" % rc.get("kind"))
        self.lines = []
        if os.path.exists(os.path.join(out, "recipe.json")):
            old = G.load(out, "recipe.json").get("params", {})
            home = os.path.abspath(os.path.join(out, str(old.get("parent", ""))))
            if "lines" not in old or home != os.path.abspath(src):
                raise ValueError("%s holds a map already; name another --out" % out)
            self.lines = [dict(kind=k, points=p) for k, p in old["lines"]]         # go on where it was left
        self.src, self.out, self.style, self.version, self.title = src, out, style, version, rc.get("title") or "world"
        self.seed, self.box = rc["seed"], rc["extent"]
        self.lock, self.pictures = threading.Lock(), {}
        self.posts = {"/plates": self.run, "/fit": self.fitted}

    def picture(self, style):
        """The world in a style of its own, or the plates under the name `plates`."""
        with self.lock:
            if style == "plates":
                x0, y0, x1, y1 = self.box                           # the map without the key under it
                with open(os.path.join(self.out, "map.svg"), encoding="utf-8") as f:
                    text = f.read()
                head = re.search("<svg[^>]*>", text).group(0)
                new = re.sub(' (width|height|viewBox)="[^"]*"', "", head)[:-1] + ' width="%g" height="%g" viewBox="%g %g %g %g">' % (
                    x1 - x0, y1 - y0, x0, y0, x1 - x0, y1 - y0)
                return text.replace(head, new, 1)
            if style not in self.pictures:
                self.pictures[style] = D.render_svg(self.src, style)[0]
            return self.pictures[style]

    def state(self):
        return dict(title=self.title, extent=self.box, style=self.style, styles=list(D.STYLES), lines=self.lines,
                    folder=os.path.basename(os.path.abspath(self.out)))

    def fitted(self, q):
        """Lines of the plates that fit the land, to start from: one for each stretch between two plates, its kind left open."""
        many = q.get("plates")
        if many is not None and not (isinstance(many, int) and 2 <= many <= P.MOST):
            raise ValueError("how many plates: 2 to %d" % P.MOST)
        m = G.load(self.src, "mesh.json")
        pairs = {}
        for bd in P.fit(m, self.seed, many)["bounds"]:
            pairs.setdefault(tuple(bd["plates"]), []).extend(bd["edges"])
        return dict(lines=[dict(kind=None, points=[[round(v, 1) for v in p] for p in B.thinned(line, 2.0)])
                           for _, e in sorted(pairs.items()) for line in P.lines_of(sorted(e), m)])

    def run(self, q):
        rows = q.get("lines") if isinstance(q, dict) else None
        if not isinstance(rows, list) or not 1 <= len(rows) <= MOST:
            raise ValueError("draw 1 to %d lines" % MOST)
        lines = []
        for r in rows:
            kind = r.get("kind") or None
            pts = [[round(float(x), 1), round(float(y), 1)] for x, y in r["points"]]
            if kind is not None and kind not in B.KINDS:
                raise ValueError("%r is not a kind of boundary" % kind)
            if len(pts) < 2 or not all(abs(v) < 1e5 for p in pts for v in p):
                raise ValueError("a line wants two points or more on the map")
            lines.append((kind, pts))
        with self.lock:
            got = Y.gen_tectonic(self.seed, self.out, self.src, version=self.version, lines=lines)
            path = self.out + "-lines.geojson"
            with open(path, "w", encoding="utf-8", newline="") as f:
                json.dump(dict(type="FeatureCollection", mapwright=dict(coordinates="map"), features=[
                    dict(type="Feature", properties=dict(kind=k) if k else {}, geometry=dict(type="LineString", coordinates=p))
                    for k, p in lines]), f, indent=1)
            self.lines = [dict(kind=k, points=p) for k, p in lines]
        names = ['"%s"' % a if set(a) & set(" #&()") else a for a in (self.src, self.out, path)]
        return dict(plates=got["plates"], report=B.said(got), ends=got["ends"], lines=[dict(
            became=r["became"], why=r.get("why"), plates=", ".join(P.letter(p) for p in r["plates"])) for r in got["lines"]],
            command="python scripts/mpw.py gen tectonic --parent %s --seed %d --out %s --lines %s" % (names[0], self.seed, names[1], names[2]))
