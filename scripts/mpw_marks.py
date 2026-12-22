"""Marks drawn on a picture in the browser, and its import with them (`serve PICTURE --out NEW`)."""
import csv
import io
import json
import math
import os
import subprocess
import sys
import threading

import mpw_import as I
import mpw_read as R
import mpw_render as D

HERE = os.path.dirname(os.path.abspath(__file__))
PAGE = os.path.join(HERE, "data", "marks.html")
KINDS = tuple(I.LIST_SIZE) + ("realm", "range", "river", "lake", "sea", "land")
TYPES = ((b"\x89PNG", "image/png"), (b"\xff\xd8", "image/jpeg"), (b"GIF", "image/gif"), (b"RIFF", "image/webp"))


class Marks:
    """A picture being marked. The page sends the marks; this writes them to files and runs the `import` command on them."""

    def __init__(self, src, out, style):
        img = R.load_image(src)
        if os.path.exists(os.path.join(out, "recipe.json")):
            raise ValueError("%s holds a map already; name another --out" % out)
        self.src, self.out, self.style, self.w, self.h = src, out, style, img.w, img.h
        with open(src, "rb") as f:
            self.raw = f.read()
        self.mime = next((m for t, m in TYPES if self.raw.startswith(t)), None)
        if self.mime is None:
            raise ValueError("%s: save the picture as PNG, JPEG or WebP first" % os.path.basename(src))
        self.lock, self.pictures, self.done, self.posts = threading.Lock(), {}, False, {"/import": self.run, "/towns": self.towns}

    def picture(self, style):
        with self.lock:
            if not self.done:
                raise ValueError("not imported yet")
            if style not in self.pictures:
                self.pictures[style] = D.render_svg(self.out, style)[0]
            return self.pictures[style]

    def state(self):
        return dict(title=os.path.basename(self.src), width=self.w, height=self.h, style=self.style, styles=list(D.STYLES),
                    folder=os.path.basename(os.path.abspath(self.out)), done=self.done)

    def _at(self, x, y):
        x, y = float(x), float(y)
        if not (0 <= x <= self.w and 0 <= y <= self.h):
            raise ValueError("a mark lies outside the picture")
        return [round(x, 1), round(y, 1)]

    def towns(self, q):
        """The dots of towns outside the boxes, for the person to name."""
        import mpw_towns
        boxes = []
        for x0, y0, x1, y1 in q.get("ignore") or ():
            a, b = self._at(x0, y0), self._at(x1, y1)
            boxes.append([min(a[0], b[0]), min(a[1], b[1]), max(a[0], b[0]), max(a[1], b[1])])
        return dict(towns=[dict(kind=k, x=x, y=y) for k, x, y in mpw_towns.towns(R.load_image(self.src), boxes)])

    def command(self, q):
        """The marks as the arguments of `import`, and the files they need: {path: text}."""
        if not isinstance(q, dict):
            raise ValueError("these are not marks")
        args, files, places = [self.src], {}, []
        for p in q.get("places") or ():
            kind, name = str(p.get("kind")), " ".join(str(p.get("name") or "").split())
            if kind not in KINDS:
                raise ValueError("%r is not a kind of place" % kind)
            if not name and kind not in I.LIST_SIZE:
                raise ValueError("a %s has no name yet" % kind)
            places.append([kind] + self._at(p["x"], p["y"]) + [name[:80]])
        if places:
            t = io.StringIO()
            csv.writer(t, lineterminator="\n").writerows([["kind", "x", "y", "name"]] + places)
            files[self.out + "-marks.csv"] = t.getvalue()
        rings = [[self._at(*p) for p in r] for r in q.get("mountains") or ()]
        if any(len(r) < 3 for r in rings):
            raise ValueError("an outline of mountains wants three points or more")
        if rings:
            files[self.out + "-marks.geojson"] = json.dumps(dict(
                type="FeatureCollection", mapwright=dict(coordinates="pixel", width=self.w, height=self.h),
                features=[dict(type="Feature", properties=dict(kind="mountains"),
                               geometry=dict(type="Polygon", coordinates=[r + r[:1]])) for r in rings]), indent=1) + "\n"
        args += list(files)
        for x0, y0, x1, y1 in q.get("ignore") or ():
            a, b = self._at(x0, y0), self._at(x1, y1)
            args += ["--ignore", "%g,%g,%g,%g" % (min(a[0], b[0]), min(a[1], b[1]), max(a[0], b[0]), max(a[1], b[1]))]
        water = [self._at(*p) for p in q.get("water") or ()]
        if q.get("outline"):
            args.append("--outline")
            for p in water:
                args += ["--sea-at", "%g,%g" % (min(p[0], self.w - 1), min(p[1], self.h - 1))]
        elif water:
            raise ValueError("points in the water go with a coast that is a drawn line")
        for k in ("sea", "river", "border"):
            if q.get(k):
                args += ["--%s-colour" % k, R.hexc(R.parse_hex(str(q[k])))]
        if q.get("scale"):
            a, b, km = self._at(*q["scale"]["a"]), self._at(*q["scale"]["b"]), float(q["scale"]["km"])
            long = math.hypot(a[0] - b[0], a[1] - b[1])
            if long < 2 or not 0 < km < 41000:
                raise ValueError("the scale wants a line and its length in km")
            args += ["--km", "%.6g" % (km * self.w / long)]
        if q.get("shaded"):
            args.append("--shaded-relief")
            if q.get("high_m"):
                args += ["--high-m", "%g" % float(q["high_m"])]
        cells = int(q.get("cells") or 16000)
        if not 1000 <= cells <= 40000:
            raise ValueError("cells: 1000 to 40000")
        return args + ["--cells", "%d" % cells, "--out", self.out], files

    def run(self, q):
        args, files = self.command(q)
        with self.lock:
            for path, text in files.items():
                with open(path, "w", encoding="utf-8", newline="") as f:
                    f.write(text)
            r = subprocess.run([sys.executable, os.path.join(HERE, "mpw.py"), "import"] + args, capture_output=True, text=True,
                               encoding="utf-8", env=dict(os.environ, PYTHONIOENCODING="utf-8"))
            if r.returncode:
                said = (r.stderr or r.stdout).strip().split("\n")[-1]
                raise ValueError(said.replace("error: ", "") or "the import failed")
            self.pictures, self.done = {}, True
        shown = " ".join('"%s"' % a if set(a) & set(" #&()") else a for a in args)
        return dict(self.state(), report=r.stdout.strip().split("\n"), command="python scripts/mpw.py import " + shown)
