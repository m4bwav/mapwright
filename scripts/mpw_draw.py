"""Pages to draw on in the browser, on this computer only: changes to a world folder (`serve WORLD --edit`), and marks on a
picture before its import (mpw_marks)."""
import http.server
import json
import math
import os
import secrets
import threading

import mpw_edit as E
import mpw_gen as G
import mpw_render as D

DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
PAGE = os.path.join(DATA, "draw.html")
RASTER = ("image/png", "image/jpeg", "image/gif", "image/webp")
MOST = 200000           # bytes of one request
POINTS = 2000           # points of one drawing
KEYS = ("do", "points", "by", "reach", "fill", "lakes", "keep_rivers")


class Table:
    """A world being edited: where it is read from, where it is written, and what this sitting added."""

    def __init__(self, src, out, style):
        rc = G.load(src, "recipe.json")
        if rc.get("kind") != "world":
            raise ValueError("--edit works on a world folder, not a %s" % rc.get("kind"))
        if os.path.abspath(out) != os.path.abspath(src) and os.path.exists(os.path.join(out, "recipe.json")):
            raise ValueError("%s holds a map already; go on with it by `serve %s --edit --in-place`, or name another --out" % (out, out))
        self.src, self.out, self.style, self.title = src, out, style, rc.get("title") or "world"
        self.first, self.km = len(rc.get("edits", [])), float(G.load(src, "mesh.json").get("kmu") or 1.0)
        self.lock, self.pictures = threading.Lock(), {}
        self.posts = {"/edit": self.edit, "/undo": lambda q: self.undo()}

    @property
    def now(self):
        return self.out if os.path.isfile(os.path.join(self.out, "recipe.json")) else self.src

    def picture(self, style):
        """SVG of the world as it is, kept until the next edit."""
        with self.lock:
            if style not in self.pictures:
                self.pictures[style] = D.render_svg(self.now, style)[0]
            return self.pictures[style]

    def state(self, report=()):
        rc = G.load(self.now, "recipe.json")
        x0, y0, x1, y1 = rc["extent"]
        return dict(title=self.title, extent=[x0, y0, x1, y1], km=self.km, style=self.style, folder=os.path.basename(os.path.abspath(self.out)),
                    styles=list(D.STYLES), edits=E.listing(self.now), undo=len(rc.get("edits", [])) - self.first,
                    report=list(report))

    def edit(self, q):
        if not isinstance(q, dict) or set(q) - set(KEYS):
            raise ValueError("this is not an edit")
        pts = q.get("points")
        if not isinstance(pts, list) or not 1 <= len(pts) <= POINTS:
            raise ValueError("a drawing wants 1 to %d points" % POINTS)
        with self.lock:
            now = self.now
            x0, y0, x1, y1 = G.load(now, "recipe.json")["extent"]
            pts = [E.place(now, p) if isinstance(p, str) else [float(p[0]), float(p[1])] for p in pts]
            if not all(math.isfinite(v) for p in pts for v in p) or not any(x0 <= x <= x1 and y0 <= y <= y1 for x, y in pts):
                raise ValueError("the drawing lies outside the map")
            num = lambda k: None if q.get(k) is None else float(q[k])       # noqa: E731
            e = E.make_edit(q.get("do"), pts, num("by"), num("reach"), bool(q.get("fill")), bool(q.get("lakes")), bool(q.get("keep_rivers")))
            r = E.run(now, self.out, e)
            self.pictures = {}
        return self.state(E.report(r))

    def undo(self):
        with self.lock:
            now = self.now
            if len(G.load(now, "recipe.json").get("edits", [])) <= self.first:
                raise ValueError("nothing left to undo in this sitting")
            r = E.run(now, self.out, undo=1)
            self.pictures = {}
        return self.state(E.report(r))


def make_server(src, out, style="topographic", port=0, plates=None):
    """HTTP server of a page to draw on, bound to 127.0.0.1. Only the page it serves holds the key its commands want.
    src: a world folder to edit, or a picture to mark and import.
    plates: the version to write, for a page that draws plate boundaries on the world."""
    if style not in D.STYLES:
        raise ValueError("unknown style %r (%s)" % (style, ", ".join(D.STYLES)))
    flat, key = os.path.isfile(src), secrets.token_urlsafe(24)
    if flat:
        import mpw_marks
        table, name = mpw_marks.Marks(src, out, style), mpw_marks.PAGE
    elif plates:
        import mpw_sketch
        table, name = mpw_sketch.Sketch(src, out, style, plates), mpw_sketch.PAGE
    else:
        table, name = Table(src, out, style), PAGE
        table.picture(style)
    with open(name, encoding="utf-8") as f, open(os.path.join(DATA, "page.css"), encoding="utf-8") as g:
        page = f.read().replace("@@KEY@@", key).replace("@@CSS@@", g.read()).encode("utf-8")

    class H(http.server.BaseHTTPRequestHandler):
        def send(self, code, body, kind="application/json"):
            body = body if isinstance(body, bytes) else body.encode("utf-8") if isinstance(body, str) else json.dumps(body).encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", kind if kind in RASTER else kind + "; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Frame-Options", "DENY")
            self.end_headers()
            self.wfile.write(body)

        def own(self):
            """Asked for by this address: a page of another site that was pointed here names another host."""
            port = self.server.server_address[1]
            if self.headers.get("Host") in ("%s:%d" % (h, port) for h in (D.LOOPBACK, "localhost")):
                return True
            self.send(403, dict(error="wrong host"))
            return False

        def do_GET(self):
            if not self.own():
                return
            path, _, query = self.path.partition("?")
            if path in ("/", "/index.html"):
                self.send(200, page, "text/html")
            elif path == "/map.svg":
                want = next((v[6:] for v in query.split("&") if v.startswith("style=")), style).replace("%20", " ").replace("+", " ")
                if want not in D.STYLES and not (plates and want == "plates"):
                    return self.send(404, dict(error="no such style"))
                try:
                    self.send(200, table.picture(want), "image/svg+xml")
                except (ValueError, OSError) as e:
                    self.send(400, dict(error=str(e)))
            elif path == "/picture" and flat:
                self.send(200, table.raw, table.mime)
            elif path == "/state":
                self.send(200, table.state())
            else:
                self.send(404, dict(error="not here"))

        def do_POST(self):
            try:
                size = int(self.headers.get("Content-Length") or 0)
            except ValueError:
                size = -1
            body = self.rfile.read(size) if 0 <= size <= MOST else None      # read before any refusal: closing on unread bytes resets the connection
            if not self.own():
                return
            if not secrets.compare_digest(self.headers.get("X-Mapwright") or "", key):
                return self.send(403, dict(error="this page is out of date; open it again"))
            try:
                if body is None:
                    return self.send(413, dict(error="too much at once"))
                q = json.loads(body or b"{}")
                if self.path in table.posts:
                    self.send(200, table.posts[self.path](q))
                else:
                    self.send(404, dict(error="not here"))
            except (ValueError, TypeError, KeyError, IndexError, OSError) as e:
                self.send(400, dict(error=str(e) or "this is not an edit"))

        def log_message(self, *a):
            pass
    return http.server.ThreadingHTTPServer((D.LOOPBACK, port), H)
