#!/usr/bin/env python3
# harvestwright: asf-map-export https://github.com/0x0funky/agent-sprite-forge/blob/main/skills/generate2dmap/scripts/export_tiled.py tier A 2026-12-02 (Tiled draw and tile-name bars)
"""mapwright CLI: read, write, measure and project maps with the standard library.

Subcommands: doctor, explain, inspect, convert, measure, project, read, trace, gen, zoom, check,
names, render, label, legend, style, serve, sheet, aistyle.
Optional extras (numpy, shapely, pyproj, GDAL, geographiclib) are probed, never
imported at the top level.
"""
import argparse
import importlib
import importlib.util
import io
import json
import math
import os
import re
import shutil
import sqlite3
import struct
import sys
import xml.etree.ElementTree as ET
import zipfile
import zlib

VERSION = "1.45.0"

# ---------------------------------------------------------------- ellipsoids
ELLIPSOIDS = {
    "WGS84": (6378137.0, 1 / 298.257223563),
    "GRS80": (6378137.0, 1 / 298.257222101),
    "clarke1866": (6378206.4, 1 / 294.978698214),
}
WEB_R = 6378137.0


def die(msg, code=2):
    print("mpw: " + msg, file=sys.stderr)
    sys.exit(code)


# ---------------------------------------------------------------- doctor
def _probe_module(name):
    spec = importlib.util.find_spec(name)
    if spec is None:
        return None
    try:
        mod = importlib.import_module(name)
        return getattr(mod, "__version__", "present")
    except Exception as e:  # broken install
        return "broken: %s" % e.__class__.__name__



def find_browser():
    cands = []
    if os.name == "nt":
        for base in (os.environ.get("PROGRAMFILES", r"C:\Program Files"),
                     os.environ.get("PROGRAMFILES(X86)", r"C:\Program Files (x86)"),
                     os.environ.get("LOCALAPPDATA", "")):
            if not base:
                continue
            cands += [os.path.join(base, "Google", "Chrome", "Application", "chrome.exe"),
                      os.path.join(base, "Microsoft", "Edge", "Application", "msedge.exe")]
    elif sys.platform == "darwin":
        cands += ["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
                  "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge"]
    for c in cands:
        if os.path.isfile(c):
            return c
    for n in ("google-chrome", "chromium", "chromium-browser", "chrome", "msedge", "microsoft-edge"):
        p = shutil.which(n)
        if p:
            return p
    return None


def cmd_doctor(a):
    gdal = _probe_module("osgeo")
    info = {
        "mapwright": VERSION,
        "python": sys.version.split()[0],
        "python_ok": sys.version_info >= (3, 9),
        "browser": find_browser(),
        "sqlite": sqlite3.sqlite_version,
        "extras": {
            "numpy": _probe_module("numpy"),
            "shapely": _probe_module("shapely"),
            "pyproj": _probe_module("pyproj"),
            "gdal": gdal or (shutil.which("gdalinfo") and "gdalinfo on PATH"),
            "geographiclib": _probe_module("geographiclib"),
            "pillow": _probe_module("PIL"),
            "tesseract": shutil.which("tesseract") and "tesseract on PATH",
        },
    }
    # export targets: everything but print is standard library only
    info["export"] = {"heightmaps": True, "tiled": True, "uvtt": True, "mesh": True, "print": bool(info["browser"])}
    try:
        info["aistyle"] = _aistyle().doctor(getattr(a, "host", None))
    except (ValueError, OSError) as e:
        info["aistyle"] = {"note": "workflow template unreadable: %s" % e}
    if a.json:
        print(json.dumps(info, indent=2))
        return
    print("mapwright %s" % VERSION)
    print("python        %s %s" % (info["python"], "ok" if info["python_ok"] else "(need 3.9+)"))
    print("sqlite        %s" % info["sqlite"])
    print("browser       %s" % (info["browser"] or "none found (PNG/PDF export needs Chrome or Edge)"))
    for k, v in info["extras"].items():
        print("%-14s%s" % (k, v or "absent (optional)"))
    print("export        heightmaps, tiled, uvtt and mesh ready; print (PDF/PNG at a paper size) %s"
          % ("ready" if info["browser"] else "skipped: no Chrome or Edge"))
    ai = info["aistyle"]
    if not ai.get("answers"):
        print("aistyle       %s" % ai.get("note", "not checked"))
    else:
        files = ai.get("files", {})
        missing = sorted(k for k, v in files.items() if v is False)
        unknown = sorted(k for k, v in files.items() if v is None)
        print("aistyle       ComfyUI %s answers; model %s %s"
              % (ai.get("comfyui") or "?", ai.get("model"),
                 ("MISSING on the server: " + ", ".join(missing)) if missing
                 else ("not checked: " + ", ".join(unknown)) if unknown else "present"))


# ---------------------------------------------------------------- explain
GLOSSARY = {
    "ability-gate": ("A door a metroidvania player passes only with an ability found elsewhere (dash, double jump, "
                     "swim, a key). `gen metroidvania` proves the world completable with no softlock.",
                     "references/more-map-types.md"),
    "web-mercator": ("EPSG:3857. Spherical Mercator on the WGS84 radius used by web tiles. Conformal, "
                     "area grows as sec^2(lat); cut at about 85.0511 deg. Never use it for area.",
                     "references/projections.md"),
    "mercator": ("Conformal cylindrical projection: angles and local shapes kept, area wildly "
                 "inflated toward the poles. Good for navigation (rhumb lines are straight).",
                 "references/projections.md"),
    "equirectangular": ("Plate carree when the standard parallel is 0: x = lon, y = lat scaled. "
                        "Neither equal-area nor conformal; the usual texture layout for globes.",
                        "references/projections.md"),
    "mollweide": ("Equal-area pseudocylindrical world projection, elliptical outline; meridians are "
                  "ellipses. Needs a Newton step on the auxiliary angle. Common for whole-sky maps.",
                  "references/projections.md"),
    "laea": ("Lambert azimuthal equal-area: true area, directions true from the centre. Good for "
             "continents and polar maps (EPSG:3035 is Europe's).", "references/projections.md"),
    "robinson": ("Compromise world projection from a 5-degree table; keeps nothing exactly, looks "
                 "right. Poles are lines 0.5322 of the equator.", "references/projections.md"),
    "equal-earth": ("Equal-area pseudocylindrical projection (2018), a free equal-area alternative "
                    "to Robinson.", "references/projections.md"),
    "utm": ("Universal Transverse Mercator: 60 zones 6 deg wide, k0 = 0.9996, false easting "
            "500 000 m. Do not draw data spanning several zones in one zone.", "references/projections.md"),
    "tissot": ("Tissot's indicatrix: the ellipse a small circle becomes; shows a projection's "
               "local scale and angle distortion.", "references/projections.md"),
    "geodesic": ("Shortest path on the ellipsoid. mpw.py uses Vincenty's inverse formula, with "
                 "geographiclib (Karney) when installed or near antipodes.", "references/projections.md"),
    "rhumb-line": ("Loxodrome: a line of constant bearing; straight on Mercator, longer than the "
                   "geodesic.", "references/projections.md"),
    "authalic-sphere": ("The sphere with the same surface area as the ellipsoid (WGS84 R = 6371007.2 m). "
                        "With authalic latitude it maps ellipsoid area exactly.", "references/projections.md"),
    "scale": ("Representative fraction 1:N: 1 unit on the map is N on the ground. 1:50000 means "
              "1 cm = 500 m. Large scale = small N = more detail.", "references/cartography-design.md"),
    "contour": ("Line of equal elevation. Interval stays constant on one map; every fifth is an "
                "index contour, drawn heavier and labelled uphill.", "references/relief-and-labels.md"),
    "hillshade": ("Relief shading from a light, usually NW at 315 deg azimuth, 45 deg altitude, "
                  "from the slope and aspect of a heightmap.", "references/relief-and-labels.md"),
    "hachures": ("Short strokes drawn down the slope, denser and heavier where steeper; the "
                 "pre-contour way to show relief.", "references/relief-and-labels.md"),
    "geojson": ("RFC 7946: JSON features in WGS84 lon/lat, CCW outer rings, no CRS member.",
                "references/formats-and-tools.md"),
    "world-file": ("Six-line sidecar (.pgw, .wld): pixel size x, two rotations, negative pixel "
                   "size y, x and y of the top-left pixel centre. Holds no CRS.",
                   "references/formats-and-tools.md"),
    "priority-flood": ("Depression filling in O(n log n): flood from the edges with a priority "
                       "queue, raise pits to their spill height (plus epsilon so water drains).",
                       "references/realistic-land.md"),
    "voronoi": ("Cells closest to each seed point; the dual of the Delaunay triangulation. The "
                "mesh mapwright generators grow land on.", "references/realistic-land.md"),
    "heightmap": ("A grey image whose values are elevations. Engines want set sizes: Unity a square 16-bit RAW of "
                  "2^n + 1 samples, Unreal a 16-bit PNG of 1009, 2017 and kin, Roblox a PNG up to 4096 px. The "
                  "file holds no scale, so `export` writes the metres per pixel and height range beside it.",
                  "references/games-film-print.md"),
    "bleed": ("Print that runs past the trim line, 3 mm per edge in Europe and 0.125 in in the US, so a cut that "
              "lands a little off shows no white edge. The page is the paper plus the bleed on every side.",
              "references/games-film-print.md"),
    "crop-marks": ("Short lines at the corners of a printed sheet that show where to cut. `export --to print "
                   "--bleed 3` draws them inside the bleed, on the trim lines.", "references/games-film-print.md"),
    "tmj": ("Tiled's JSON map: tile layers of global tile ids (0 is empty, the top four bits are flip flags), "
            "object layers for walls and doors, and a tileset with a first gid and an image.",
            "references/games-film-print.md"),
    "jump-point-search": ("JPS (Harabor and Grastien 2011): A* on a uniform-cost grid that jumps along straight and "
                          "diagonal lines and queues only squares with a forced neighbour. Same cost as A*, fewer "
                          "queued nodes. mpw.py path --jps; doors are always jump points.",
                          "references/pathfinding.md"),
    "nav-export": ("Navigation hand-over: walkable squares merged into convex rectangles plus the portals between "
                   "them, JSON an engine can load as a navmesh. mpw.py export DIR --nav -o map.nav.json.",
                   "references/games-film-print.md"),
    "keys-and-locks": ("Lock-aware search: state is (square, keys held), a locked door opens only with its key. "
                       "mpw.py path on a cyclic dungeon does this by default; --ignore-locks opens every lock.",
                       "references/pathfinding.md"),
    "3d-map": ("Five looks: photorealistic 3D tiles, stylized architectural (extruded footprints), shaded relief or "
               "raytraced terrain, extruded data (prism, hexbin), voxel or low-poly. Pick by use, then follow the recipe.",
               "references/3d-map-types.md"),
    "uvtt": ("Universal VTT (.dd2vtt): one JSON file with a square-grid map picture in base64, walls as line of "
             "sight, doors as portals and lights. Foundry and other tabletops import it. It has no hex form.",
             "references/games-film-print.md"),
}
ALIASES = {"epsg:3857": "web-mercator", "3857": "web-mercator", "webmercator": "web-mercator",
           "plate-carree": "equirectangular", "lambert-azimuthal-equal-area": "laea",
           "indicatrix": "tissot", "great-circle": "geodesic", "loxodrome": "rhumb-line",
           "pgw": "world-file", "representative-fraction": "scale", "tiled": "tmj", "dd2vtt": "uvtt", "jps": "jump-point-search",
           "navmesh": "nav-export", "nav": "nav-export", "locks": "keys-and-locks",
           "universal-vtt": "uvtt", "trim-marks": "crop-marks", "height-map": "heightmap",
           "3d-maps": "3d-map", "voxel": "3d-map", "low-poly": "3d-map", "photorealistic": "3d-map",
           "raytraced": "3d-map", "prism-map": "3d-map", "hexbin": "3d-map"}


def cmd_explain(a):
    key = a.term.strip().lower().replace(" ", "-").replace("_", "-")
    key = ALIASES.get(key, key)
    if key == "list":
        print("\n".join(sorted(GLOSSARY)))
        return
    if key not in GLOSSARY:
        print("Not in the built-in glossary: %r. Try `mpw.py explain list`, or search "
              "references/sources-and-terms.md and references/projections.md." % a.term)
        sys.exit(1)
    text, ref = GLOSSARY[key]
    print("%s: %s\nMore: %s" % (key, text, ref))


# ---------------------------------------------------------------- safe XML
def parse_xml(data):
    if isinstance(data, bytes):
        head = data[:4096].decode("utf-8", "replace")
    else:
        head = data[:4096]
    if "<!ENTITY" in head or "<!DOCTYPE" in head:
        die("refusing XML with a DOCTYPE or ENTITY (entity-expansion risk)")
    return ET.fromstring(data)


def local(tag):
    return tag.rsplit("}", 1)[-1]


# ---------------------------------------------------------------- GeoJSON model
def fc(features):
    return {"type": "FeatureCollection", "features": features}


def feat(geom, props=None):
    return {"type": "Feature", "geometry": geom, "properties": props or {}}


def read_geojson(path):
    with open(path, encoding="utf-8-sig") as f:
        d = json.load(f)
    if d.get("type") == "FeatureCollection":
        return d
    if d.get("type") == "Feature":
        return fc([d])
    return fc([feat(d)])


def iter_coords(geom):
    t = geom["type"] if geom else None
    if t is None:
        return
    if t == "GeometryCollection":
        for g in geom["geometries"]:
            yield from iter_coords(g)
        return
    c = geom["coordinates"]
    depth = {"Point": 0, "MultiPoint": 1, "LineString": 1, "MultiLineString": 2,
             "Polygon": 2, "MultiPolygon": 3}[t]

    def walk(x, d):
        if d == 0:
            yield x
        else:
            for y in x:
                yield from walk(y, d - 1)
    yield from walk(c, depth)


def extent(features):
    xs, ys = [], []
    for f in features:
        for p in iter_coords(f.get("geometry")):
            xs.append(p[0])
            ys.append(p[1])
    if not xs:
        return None
    return [min(xs), min(ys), max(xs), max(ys)]


# ---------------------------------------------------------------- GPX
GPX_NS = "http://www.topografix.com/GPX/1/1"


def _pt(el):
    p = [float(el.get("lon")), float(el.get("lat"))]
    for ch in el:
        if local(ch.tag) == "ele" and ch.text:
            p.append(float(ch.text))
    return p


def _meta(el):
    props = {}
    for ch in el:
        if local(ch.tag) in ("name", "desc", "type", "time") and ch.text:
            props[local(ch.tag)] = ch.text
    return props


def read_gpx(path):
    with open(path, "rb") as f:
        root = parse_xml(f.read())
    out = []
    for el in root:
        t = local(el.tag)
        if t == "wpt":
            out.append(feat({"type": "Point", "coordinates": _pt(el)}, dict(_meta(el), gpx="wpt")))
        elif t == "rte":
            pts = [_pt(p) for p in el if local(p.tag) == "rtept"]
            out.append(feat({"type": "LineString", "coordinates": pts}, dict(_meta(el), gpx="rte")))
        elif t == "trk":
            segs = [[_pt(p) for p in s if local(p.tag) == "trkpt"] for s in el if local(s.tag) == "trkseg"]
            props = dict(_meta(el), gpx="trk")
            if len(segs) == 1:
                out.append(feat({"type": "LineString", "coordinates": segs[0]}, props))
            else:
                out.append(feat({"type": "MultiLineString", "coordinates": segs}, props))
    return fc(out)


def _fmt(v):
    return repr(float(v))


def write_gpx(collection, path):
    ET.register_namespace("", GPX_NS)
    root = ET.Element("{%s}gpx" % GPX_NS, version="1.1", creator="mapwright mpw.py " + VERSION)
    skipped = 0

    def add_meta(el, props):
        for k in ("name", "desc", "type"):
            if k in props and props[k] is not None:
                ET.SubElement(el, "{%s}%s" % (GPX_NS, k)).text = str(props[k])

    def add_pt(parent, tag, p):
        e = ET.SubElement(parent, "{%s}%s" % (GPX_NS, tag), lat=_fmt(p[1]), lon=_fmt(p[0]))
        if len(p) > 2:
            ET.SubElement(e, "{%s}ele" % GPX_NS).text = _fmt(p[2])
        return e

    wpts, rtes, trks = [], [], []
    for f in collection["features"]:
        g, props = f.get("geometry"), f.get("properties") or {}
        if not g:
            continue
        t = g["type"]
        if t == "Point":
            wpts.append((g["coordinates"], props))
        elif t == "MultiPoint":
            wpts += [(c, props) for c in g["coordinates"]]
        elif t == "LineString":
            (rtes if props.get("gpx") == "rte" else trks).append(([g["coordinates"]], props))
        elif t == "MultiLineString":
            trks.append((g["coordinates"], props))
        else:
            skipped += 1
    for c, props in wpts:  # GPX 1.1 schema order: wpt, rte, trk
        add_meta(add_pt(root, "wpt", c), props)
    for segs, props in rtes:
        r = ET.SubElement(root, "{%s}rte" % GPX_NS)
        add_meta(r, props)
        for p in segs[0]:
            add_pt(r, "rtept", p)
    for segs, props in trks:
        t = ET.SubElement(root, "{%s}trk" % GPX_NS)
        add_meta(t, props)
        for s in segs:
            se = ET.SubElement(t, "{%s}trkseg" % GPX_NS)
            for p in s:
                add_pt(se, "trkpt", p)
    ET.ElementTree(root).write(path, encoding="utf-8", xml_declaration=True)
    return skipped


# ---------------------------------------------------------------- KML
KML_NS = "http://www.opengis.net/kml/2.2"


def _kml_coords(text):
    pts = []
    for tok in (text or "").split():
        pts.append([float(v) for v in tok.split(",")])
    return pts


def _kml_geom(el):
    t = local(el.tag)
    if t == "Point":
        return {"type": "Point", "coordinates": _kml_coords(_find_text(el, "coordinates"))[0]}
    if t == "LineString":
        return {"type": "LineString", "coordinates": _kml_coords(_find_text(el, "coordinates"))}
    if t == "Polygon":
        rings = []
        for b in el:
            if local(b.tag) in ("outerBoundaryIs", "innerBoundaryIs"):
                for lr in b.iter():
                    if local(lr.tag) == "coordinates":
                        if local(b.tag) == "outerBoundaryIs":
                            rings.insert(0, _kml_coords(lr.text))
                        else:
                            rings.append(_kml_coords(lr.text))
        return {"type": "Polygon", "coordinates": rings}
    if t == "MultiGeometry":
        gs = [_kml_geom(c) for c in el if local(c.tag) in ("Point", "LineString", "Polygon", "MultiGeometry")]
        return {"type": "GeometryCollection", "geometries": gs}
    return None


def _find_text(el, name):
    for e in el.iter():
        if local(e.tag) == name:
            return e.text
    return None


def read_kml(path):
    if path.lower().endswith(".kmz"):
        with zipfile.ZipFile(path) as z:
            names = [n for n in z.namelist() if n.lower().endswith(".kml")]
            main = "doc.kml" if "doc.kml" in names else names[0]
            data = z.read(main)
    else:
        with open(path, "rb") as f:
            data = f.read()
    root = parse_xml(data)
    out = []
    for pm in root.iter():
        if local(pm.tag) != "Placemark":
            continue
        props, geom = {}, None
        for ch in pm:
            t = local(ch.tag)
            if t in ("name", "description") and ch.text:
                props["desc" if t == "description" else t] = ch.text
            elif t == "ExtendedData":
                for d in ch:
                    if local(d.tag) == "Data":
                        v = _find_text(d, "value")
                        props[d.get("name")] = v
            elif t in ("Point", "LineString", "Polygon", "MultiGeometry"):
                geom = _kml_geom(ch)
        out.append(feat(geom, props))
    return fc(out)


def write_kml(collection, path):
    ET.register_namespace("", KML_NS)
    k = "{%s}" % KML_NS
    root = ET.Element(k + "kml")
    doc = ET.SubElement(root, k + "Document")

    def coords(pts):
        return " ".join(",".join(_fmt(v) for v in p) for p in pts)

    def geom(parent, g):
        t = g["type"]
        if t == "Point":
            ET.SubElement(ET.SubElement(parent, k + "Point"), k + "coordinates").text = coords([g["coordinates"]])
        elif t == "LineString":
            ET.SubElement(ET.SubElement(parent, k + "LineString"), k + "coordinates").text = coords(g["coordinates"])
        elif t == "Polygon":
            pe = ET.SubElement(parent, k + "Polygon")
            for i, ring in enumerate(g["coordinates"]):
                b = ET.SubElement(pe, k + ("outerBoundaryIs" if i == 0 else "innerBoundaryIs"))
                ET.SubElement(ET.SubElement(b, k + "LinearRing"), k + "coordinates").text = coords(ring)
        elif t.startswith("Multi"):
            m = ET.SubElement(parent, k + "MultiGeometry")
            for c in g["coordinates"]:
                geom(m, {"type": t[5:], "coordinates": c})
        elif t == "GeometryCollection":
            m = ET.SubElement(parent, k + "MultiGeometry")
            for sub in g["geometries"]:
                geom(m, sub)

    for f in collection["features"]:
        pm = ET.SubElement(doc, k + "Placemark")
        props = dict(f.get("properties") or {})
        if "name" in props:
            ET.SubElement(pm, k + "name").text = str(props.pop("name"))
        if "desc" in props:
            ET.SubElement(pm, k + "description").text = str(props.pop("desc"))
        if props:
            ed = ET.SubElement(pm, k + "ExtendedData")
            for key, v in props.items():
                d = ET.SubElement(ed, k + "Data", name=str(key))
                ET.SubElement(d, k + "value").text = "" if v is None else str(v)
        if f.get("geometry"):
            geom(pm, f["geometry"])
    ET.ElementTree(root).write(path, encoding="utf-8", xml_declaration=True)
    return 0


# ---------------------------------------------------------------- Shapefile / DBF
SHP_TYPES = {0: "Null", 1: "Point", 3: "PolyLine", 5: "Polygon", 8: "MultiPoint",
             11: "PointZ", 13: "PolyLineZ", 15: "PolygonZ", 18: "MultiPointZ",
             21: "PointM", 23: "PolyLineM", 25: "PolygonM", 28: "MultiPointM", 31: "MultiPatch"}


def read_dbf(path, encoding=None):
    if encoding is None:
        cpg = os.path.splitext(path)[0] + ".cpg"
        encoding = open(cpg).read().strip() if os.path.exists(cpg) else "latin-1"
    with open(path, "rb") as f:
        hdr = f.read(32)
        nrec, hlen, rlen = struct.unpack("<IHH", hdr[4:12])
        fields = []
        while True:
            fd = f.read(32)
            if not fd or fd[0] == 0x0D:
                break
            name = fd[:11].split(b"\0")[0].decode("ascii", "replace")
            fields.append((name, chr(fd[11]), fd[16], fd[17]))
        f.seek(hlen)
        rows = []
        for _ in range(nrec):
            rec = f.read(rlen)
            if not rec or rec[0:1] == b"*":
                continue
            pos, row = 1, {}
            for name, typ, size, dec in fields:
                raw = rec[pos:pos + size].decode(encoding, "replace").strip()
                pos += size
                if typ in "NF":
                    try:
                        row[name] = (float(raw) if (dec or "." in raw) else int(raw)) if raw else None
                    except ValueError:
                        row[name] = None
                elif typ == "L":
                    row[name] = raw.upper() in ("Y", "T") if raw and raw != "?" else None
                else:
                    row[name] = raw
            rows.append(row)
    return fields, rows


def _ring_area(r):
    return sum(r[i][0] * r[i + 1][1] - r[i + 1][0] * r[i][1] for i in range(len(r) - 1)) / 2.0


def read_shp(path):
    """Return (shape_type_name, bbox, list of GeoJSON geometries)."""
    geoms = []
    with open(path, "rb") as f:
        hdr = f.read(100)
        code, = struct.unpack(">i", hdr[:4])
        if code != 9994:
            die("not a shapefile (file code %d)" % code)
        stype, = struct.unpack("<i", hdr[32:36])
        bbox = struct.unpack("<4d", hdr[36:68])
        while True:
            rh = f.read(8)
            if len(rh) < 8:
                break
            _, clen = struct.unpack(">2i", rh)
            body = f.read(clen * 2)
            t, = struct.unpack("<i", body[:4])
            base = t % 10 if t < 30 else t
            if t == 0:
                geoms.append(None)
            elif base == 1:
                x, y = struct.unpack("<2d", body[4:20])
                geoms.append({"type": "Point", "coordinates": [x, y]})
            elif base == 8:
                n, = struct.unpack("<i", body[36:40])
                pts = [list(struct.unpack("<2d", body[40 + 16 * i:56 + 16 * i])) for i in range(n)]
                geoms.append({"type": "MultiPoint", "coordinates": pts})
            elif base in (3, 5):
                nparts, npts = struct.unpack("<2i", body[36:44])
                parts = list(struct.unpack("<%di" % nparts, body[44:44 + 4 * nparts]))
                o = 44 + 4 * nparts
                pts = [list(struct.unpack("<2d", body[o + 16 * i:o + 16 * i + 16])) for i in range(npts)]
                rings = [pts[parts[i]:(parts[i + 1] if i + 1 < nparts else npts)] for i in range(nparts)]
                if base == 3:
                    geoms.append({"type": "LineString", "coordinates": rings[0]} if nparts == 1
                                 else {"type": "MultiLineString", "coordinates": rings})
                else:
                    # Shapefile outer rings are clockwise (negative signed area), holes CCW.
                    # A hole goes to the last outer ring before it (common writer order).
                    polys = []
                    for r in rings:
                        if _ring_area(r) <= 0 or not polys:
                            polys.append([list(reversed(r))])  # to RFC 7946 CCW outer
                        else:
                            polys[-1].append(list(reversed(r)))  # CW hole
                    geoms.append({"type": "Polygon", "coordinates": polys[0]} if len(polys) == 1
                                 else {"type": "MultiPolygon", "coordinates": polys})
            else:
                geoms.append(None)
    return SHP_TYPES.get(stype, str(stype)), bbox, geoms


def read_shapefile(path):
    stype, bbox, geoms = read_shp(path)
    dbf = os.path.splitext(path)[0] + ".dbf"
    rows = read_dbf(dbf)[1] if os.path.exists(dbf) else [{}] * len(geoms)
    return fc([feat(g, r) for g, r in zip(geoms, rows)])


# ---------------------------------------------------------------- PNG + world file
def png_header(path):
    with open(path, "rb") as f:
        sig = f.read(8)
        if sig != b"\x89PNG\r\n\x1a\n":
            die("not a PNG")
        ln, typ = struct.unpack(">I4s", f.read(8))
        if typ != b"IHDR":
            die("PNG without IHDR first")
        w, h, depth, ctype, comp, filt, inter = struct.unpack(">IIBBBBB", f.read(13))
    names = {0: "greyscale", 2: "RGB", 3: "palette", 4: "greyscale+alpha", 6: "RGBA"}
    return {"width": w, "height": h, "bit_depth": depth, "colour": names.get(ctype, ctype),
            "interlaced": bool(inter), "colour_type": ctype}


def png_grey_range(path):
    """Min and max of a non-interlaced greyscale PNG (8 or 16 bit), stdlib only."""
    with open(path, "rb") as f:
        data = f.read()
    pos, idat, hdr = 8, b"", None
    while pos < len(data):
        ln, typ = struct.unpack(">I4s", data[pos:pos + 8])
        chunk = data[pos + 8:pos + 8 + ln]
        if typ == b"IHDR":
            hdr = struct.unpack(">IIBBBBB", chunk)
        elif typ == b"IDAT":
            idat += chunk
        pos += 12 + ln
    w, h, depth, ctype, _, _, inter = hdr
    if ctype != 0 or inter or depth not in (8, 16):
        return None
    bpp = depth // 8
    stride = w * bpp
    raw = zlib.decompress(idat)
    prev = bytearray(stride)
    lo, hi = None, None
    for y in range(h):
        ft = raw[y * (stride + 1)]
        line = bytearray(raw[y * (stride + 1) + 1:(y + 1) * (stride + 1)])
        for i in range(stride):
            a = line[i - bpp] if i >= bpp else 0
            b = prev[i]
            c = prev[i - bpp] if i >= bpp else 0
            if ft == 1:
                line[i] = (line[i] + a) & 255
            elif ft == 2:
                line[i] = (line[i] + b) & 255
            elif ft == 3:
                line[i] = (line[i] + (a + b) // 2) & 255
            elif ft == 4:
                p = a + b - c
                pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
                line[i] = (line[i] + (a if pa <= pb and pa <= pc else b if pb <= pc else c)) & 255
        vals = struct.unpack(">%d%s" % (w, "H" if bpp == 2 else "B"), bytes(line))
        mn, mx = min(vals), max(vals)
        lo = mn if lo is None else min(lo, mn)
        hi = mx if hi is None else max(hi, mx)
        prev = line
    return lo, hi


def write_png_grey16(path, rows):
    """Write a 16-bit greyscale PNG from a list of rows of ints 0..65535."""
    h, w = len(rows), len(rows[0])
    raw = b"".join(b"\0" + struct.pack(">%dH" % w, *r) for r in rows)

    def chunk(t, d):
        return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF)
    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 16, 0, 0, 0, 0))
                + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))


def world_file_for(path):
    stem, ext = os.path.splitext(path)
    short = "." + ext[1] + ext[-1] + "w" if len(ext) == 4 else None
    for cand in ([stem + short] if short else []) + [path + "w", stem + ".wld"]:
        if os.path.exists(cand):
            vals = [float(x) for x in open(cand).read().split()[:6]]
            return cand, vals
    return None, None


# ---------------------------------------------------------------- inspect
def _crs_from_prj(path):
    prj = os.path.splitext(path)[0] + ".prj"
    if os.path.exists(prj):
        txt = open(prj, encoding="utf-8", errors="replace").read().strip()
        return txt[:120] + ("..." if len(txt) > 120 else "")
    return None


def _summary_fc(collection, fmt, crs):
    counts = {}
    for f in collection["features"]:
        t = (f.get("geometry") or {}).get("type", "null")
        counts[t] = counts.get(t, 0) + 1
    keys = sorted({k for f in collection["features"] for k in (f.get("properties") or {})})
    return {"format": fmt, "features": len(collection["features"]), "geometry_types": counts,
            "extent": extent(collection["features"]), "crs": crs, "properties": keys[:30]}


def boundary_notes(features):
    """OpenStreetMap boundary tags in a GeoJSON (tags flat in properties, or under properties.tags as some
    Overpass converters write them): how many boundaries, which are disputed, which name languages exist, and
    the legend and credit lines a map drawn from them should carry. None when no feature has boundary tags."""
    n, disputed, langs = 0, [], set()
    for f in features:
        pr = f.get("properties") or {}
        t = pr["tags"] if isinstance(pr.get("tags"), dict) else pr
        if not (t.get("boundary") or t.get("admin_level")):
            continue
        n += 1
        langs |= {k[5:] for k in t if k.startswith("name:") and 2 <= len(k[5:]) <= 3}
        if t.get("boundary") == "disputed" or t.get("disputed") == "yes" or t.get("disputed_by"):
            disputed.append(t.get("name") or t.get("name:en") or str(pr.get("id", f.get("id", "?"))))
    if not n:
        return None
    legend = ["boundary"] + (["disputed boundary (dashed)"] if disputed else [])
    return {"count": n, "disputed": len(disputed), "disputed_names": disputed[:10],
            "name_languages": sorted(langs),
            "legend": legend,
            "credit": "boundaries: OpenStreetMap contributors, ODbL; names: the name tag (local language) unless a "
                      "name:xx tag is chosen, so say which"}


def inspect_file(path):
    low = path.lower()
    if not os.path.exists(path):
        die("no such file: " + path)
    if low.endswith((".geojson", ".json")):
        with open(path, encoding="utf-8-sig") as f:
            d = json.load(f)
        crs = "WGS84 lon/lat (RFC 7946)"
        if "crs" in d:
            crs = "stated (pre-RFC 7946 crs member): " + json.dumps(d["crs"])[:100]
        fc = read_geojson(path)
        s = _summary_fc(fc, "GeoJSON", crs)
        b = boundary_notes(fc["features"])
        if b:
            s["boundaries"] = b
        return s
    if low.endswith(".gpx"):
        s = _summary_fc(read_gpx(path), "GPX 1.1", "WGS84 (by schema)")
        pts = sum(1 for f in read_gpx(path)["features"] for _ in iter_coords(f["geometry"]))
        s["points"] = pts
        return s
    if low.endswith((".kml", ".kmz")):
        return _summary_fc(read_kml(path), "KMZ" if low.endswith("kmz") else "KML", "WGS84 (by spec)")
    if low.endswith(".shp"):
        stype, bbox, geoms = read_shp(path)
        s = _summary_fc(read_shapefile(path), "Shapefile", _crs_from_prj(path) or "not stated (no .prj)")
        s["shape_type"] = stype
        s["header_bbox"] = list(bbox)
        return s
    if low.endswith(".dbf"):
        fields, rows = read_dbf(path)
        return {"format": "dBASE", "records": len(rows),
                "fields": [{"name": n, "type": t, "size": s} for n, t, s, _ in fields]}
    if low.endswith(".png"):
        h = png_header(path)
        s = {"format": "PNG", **{k: v for k, v in h.items() if k != "colour_type"}}
        if h["colour_type"] == 0 and h["bit_depth"] == 16:
            s["note"] = "16-bit greyscale: likely a heightmap"
        rng = png_grey_range(path) if h["colour_type"] == 0 and h["width"] * h["height"] <= 4_000_000 else None
        if rng:
            s["value_range"] = list(rng)
        wf, vals = world_file_for(path)
        if wf:
            A, D, B, E, C, F = vals
            s["world_file"] = os.path.basename(wf)
            s["pixel_size"] = [A, E]
            s["rotation"] = [D, B]
            # world file holds the centre of the top-left pixel; edges are half a pixel out
            x0, y0 = C - A / 2, F - E / 2
            s["extent"] = [x0, y0 + E * h["height"], x0 + A * h["width"], y0]
            s["crs"] = _crs_from_prj(path) or "not stated (world files carry no CRS)"
        return s
    if low.endswith((".gpkg", ".mbtiles", ".sqlite")):
        con = sqlite3.connect("file:%s?mode=ro" % path.replace("\\", "/"), uri=True)
        try:
            tabs = {r[0] for r in con.execute("select name from sqlite_master where type='table'")}
            app = con.execute("pragma application_id").fetchone()[0]
            if "gpkg_contents" in tabs:
                rows = con.execute("select table_name, data_type, srs_id, min_x, min_y, max_x, max_y "
                                   "from gpkg_contents").fetchall()
                layers = []
                for tn, dt, srs, *bb in rows:
                    n = con.execute('select count(*) from "%s"' % tn.replace('"', '""')).fetchone()[0]
                    srsname = con.execute("select srs_name, organization, organization_coordsys_id "
                                          "from gpkg_spatial_ref_sys where srs_id=?", (srs,)).fetchone()
                    layers.append({"table": tn, "type": dt, "rows": n, "extent": bb,
                                   "crs": "%s (%s:%s)" % srsname if srsname else srs})
                return {"format": "GeoPackage", "application_id": hex(app),
                        "user_version": con.execute("pragma user_version").fetchone()[0], "layers": layers}
            if "tiles" in tabs or "metadata" in tabs:
                meta = dict(con.execute("select name, value from metadata").fetchall()) if "metadata" in tabs else {}
                s = {"format": "MBTiles", "metadata": meta}
                if "tiles" in tabs:
                    s["tiles"] = con.execute("select count(*) from tiles").fetchone()[0]
                    s["zooms"] = [r[0] for r in con.execute("select distinct zoom_level from tiles order by 1")]
                s["crs"] = "EPSG:3857 tiles (TMS row order)"
                return s
            return {"format": "SQLite", "tables": sorted(tabs)}
        finally:
            con.close()
    die("unknown format: %s (GeoJSON, GPX, KML/KMZ, SHP, DBF, PNG, GPKG, MBTiles)" % path)


def cmd_inspect(a):
    s = inspect_file(a.file)
    if a.json:
        print(json.dumps(s, indent=2, default=str))
    else:
        for k, v in s.items():
            print("%-15s %s" % (k, json.dumps(v, default=str) if isinstance(v, (list, dict)) else v))


# ---------------------------------------------------------------- convert
READERS = {".geojson": read_geojson, ".json": read_geojson, ".gpx": read_gpx, ".kml": read_kml,
           ".kmz": read_kml, ".shp": read_shapefile}


def write_geojson(collection, path):
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(collection, f, indent=1)
        f.write("\n")
    return 0


WRITERS = {".geojson": write_geojson, ".json": write_geojson, ".gpx": write_gpx, ".kml": write_kml}


def convert(src, dst):
    ri = os.path.splitext(src)[1].lower()
    wo = os.path.splitext(dst)[1].lower()
    if ri not in READERS:
        die("cannot read %s (reads %s)" % (ri, ", ".join(sorted(READERS))))
    if wo not in WRITERS:
        die("cannot write %s (writes %s)" % (wo, ", ".join(sorted(WRITERS))))
    col = READERS[ri](src)
    skipped = WRITERS[wo](col, dst)
    return len(col["features"]), skipped


def cmd_convert(a):
    n, skipped = convert(a.input, a.output)
    print("wrote %s: %d features%s" % (a.output, n - skipped,
                                       ", %d skipped (GPX holds points and lines only)" % skipped if skipped else ""))


# ---------------------------------------------------------------- geodesy
def vincenty_inverse(lat1, lon1, lat2, lon2, ell="WGS84", tol=1e-12, maxiter=200):
    """Distance (m), initial and final azimuth (deg). Raises ValueError if it does not converge."""
    a, f = ELLIPSOIDS[ell]
    b = a * (1 - f)
    if lat1 == lat2 and lon1 == lon2:
        return 0.0, 0.0, 0.0
    L = math.radians(lon2 - lon1)
    U1 = math.atan((1 - f) * math.tan(math.radians(lat1)))
    U2 = math.atan((1 - f) * math.tan(math.radians(lat2)))
    sU1, cU1, sU2, cU2 = math.sin(U1), math.cos(U1), math.sin(U2), math.cos(U2)
    lam = L
    for _ in range(maxiter):
        sl, cl = math.sin(lam), math.cos(lam)
        ss = math.hypot(cU2 * sl, cU1 * sU2 - sU1 * cU2 * cl)
        if ss == 0:
            return 0.0, 0.0, 0.0
        cs = sU1 * sU2 + cU1 * cU2 * cl
        sig = math.atan2(ss, cs)
        sa = cU1 * cU2 * sl / ss
        c2a = 1 - sa * sa
        c2sm = cs - 2 * sU1 * sU2 / c2a if c2a else 0.0
        C = f / 16 * c2a * (4 + f * (4 - 3 * c2a))
        lp = lam
        lam = L + (1 - C) * f * sa * (sig + C * ss * (c2sm + C * cs * (-1 + 2 * c2sm * c2sm)))
        if abs(lam - lp) < tol:
            break
    else:
        raise ValueError("Vincenty did not converge (nearly antipodal points)")
    u2 = c2a * (a * a - b * b) / (b * b)
    A = 1 + u2 / 16384 * (4096 + u2 * (-768 + u2 * (320 - 175 * u2)))
    B = u2 / 1024 * (256 + u2 * (-128 + u2 * (74 - 47 * u2)))
    ds = B * ss * (c2sm + B / 4 * (cs * (-1 + 2 * c2sm ** 2) - B / 6 * c2sm * (-3 + 4 * ss ** 2) * (-3 + 4 * c2sm ** 2)))
    s = b * A * (sig - ds)
    a1 = math.degrees(math.atan2(cU2 * math.sin(lam), cU1 * sU2 - sU1 * cU2 * math.cos(lam)))
    a2 = math.degrees(math.atan2(cU1 * math.sin(lam), -sU1 * cU2 + cU1 * sU2 * math.cos(lam)))
    return s, a1 % 360, a2 % 360


def geodesic_inverse(lat1, lon1, lat2, lon2, ell="WGS84"):
    """Returns dict with distance, azimuths and the method used."""
    try:
        s, a1, a2 = vincenty_inverse(lat1, lon1, lat2, lon2, ell)
        return {"distance_m": s, "azimuth1": a1, "azimuth2": a2, "method": "Vincenty (%s)" % ell}
    except ValueError:
        pass
    try:
        from geographiclib.geodesic import Geodesic
        a, f = ELLIPSOIDS[ell]
        r = Geodesic(a, f).Inverse(lat1, lon1, lat2, lon2)
        return {"distance_m": r["s12"], "azimuth1": r["azi1"] % 360, "azimuth2": r["azi2"] % 360,
                "method": "Karney via geographiclib (%s)" % ell}
    except ImportError:
        pass
    R = authalic_radius(ell)
    p1, p2, dl = math.radians(lat1), math.radians(lat2), math.radians(lon2 - lon1)
    h = math.sin((p2 - p1) / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    s = 2 * R * math.asin(min(1.0, math.sqrt(h)))
    az = math.degrees(math.atan2(math.sin(dl) * math.cos(p2),
                                 math.cos(p1) * math.sin(p2) - math.sin(p1) * math.cos(p2) * math.cos(dl)))
    return {"distance_m": s, "azimuth1": az % 360, "azimuth2": None,
            "method": "haversine on the authalic sphere (Vincenty failed near antipodes; install "
                      "geographiclib for an exact answer; error up to ~0.5%)"}


def _q(sinphi, e):
    """Snyder 1987 eq. 3-12 (q for authalic latitude)."""
    if e == 0:
        return 2 * sinphi
    es = e * sinphi
    return (1 - e * e) * (sinphi / (1 - es * es) - (1 / (2 * e)) * math.log((1 - es) / (1 + es)))


def authalic_radius(ell="WGS84"):
    a, f = ELLIPSOIDS[ell]
    e = math.sqrt(f * (2 - f))
    return a * math.sqrt(_q(1.0, e) / 2)


def ellipsoid_area(ring, ell="WGS84"):
    """Area (m^2) of a lon/lat ring on the ellipsoid.

    Each point goes to the cylindrical equal-area projection of the ellipsoid
    (x = a*lambda, y = a*q(phi)/2), which is exact for area, and the ring's area
    is the planar shoelace there. Edges are therefore taken as straight in that
    projection: exact for parallels and meridians, an approximation for long
    oblique edges (densify them first).
    """
    a, f = ELLIPSOIDS[ell]
    e = math.sqrt(f * (2 - f))
    pts = [(a * math.radians(p[0]), a * _q(math.sin(math.radians(p[1])), e) / 2) for p in ring]
    if pts[0] != pts[-1]:
        pts.append(pts[0])
    return abs(sum(pts[i][0] * pts[i + 1][1] - pts[i + 1][0] * pts[i][1] for i in range(len(pts) - 1)) / 2)


def polygon_area(geom, ell="WGS84"):
    t = geom["type"]
    polys = [geom["coordinates"]] if t == "Polygon" else geom["coordinates"] if t == "MultiPolygon" else []
    total = 0.0
    for poly in polys:
        total += ellipsoid_area(poly[0], ell) - sum(ellipsoid_area(h, ell) for h in poly[1:])
    return total


def _local_plane(rings, ell="WGS84"):
    """Lon/lat rings to metres on a plane tangent at their mean point (radii of curvature there)."""
    a, f = ELLIPSOIDS[ell]
    e2 = f * (2 - f)
    pts = [p for r in rings for p in r]
    lon0 = sum(p[0] for p in pts) / len(pts)
    lat0 = math.radians(sum(p[1] for p in pts) / len(pts))
    w = math.sqrt(1 - e2 * math.sin(lat0) ** 2)
    n, m = a / w, a * (1 - e2) / w ** 3
    kx, ky = n * math.cos(lat0) * math.pi / 180, m * math.pi / 180
    return [[((p[0] - lon0) * kx, p[1] * ky) for p in r] for r in rings]


def _convex_hull(pts):
    pts = sorted(set((p[0], p[1]) for p in pts))
    if len(pts) < 3:
        return pts

    def half(seq):
        h = []
        for q in seq:
            while len(h) >= 2 and ((h[-1][0] - h[-2][0]) * (q[1] - h[-2][1]) - (h[-1][1] - h[-2][1]) * (q[0] - h[-2][0])) <= 0:
                h.pop()
            h.append(q)
        return h[:-1]
    return half(pts) + half(pts[::-1])


def _parts_contiguous(polys):
    """Count connected groups of polygon parts; parts sharing a vertex are joined."""
    parent = list(range(len(polys)))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i
    seen = {}
    for i, poly in enumerate(polys):
        for p in poly[0]:
            k = (round(p[0], 9), round(p[1], 9))
            if k in seen:
                parent[find(i)] = find(seen[k])
            else:
                seen[k] = i
    return len(set(find(i) for i in range(len(polys))))


def compactness(geom, ell="WGS84", planar=False):
    """Polsby-Popper (4 pi A / P^2), convex-hull ratio (A / hull area) and part count of a polygon.

    Lon/lat goes to a local tangent plane first, so use it for districts up to a few
    hundred km; pass planar=True for coordinates already in a projected CRS (metres).
    """
    t = geom["type"]
    polys = [geom["coordinates"]] if t == "Polygon" else geom["coordinates"] if t == "MultiPolygon" else []
    if not polys:
        return None
    rings = [r for poly in polys for r in poly]
    plane = rings if planar else _local_plane(rings, ell)
    it = iter(plane)
    area = perim = 0.0
    outer = []
    for poly in polys:
        for j, _ in enumerate(poly):
            r = [tuple(p[:2]) for p in next(it)]
            if r[0] != r[-1]:
                r.append(r[0])
            ar = abs(_ring_area(r))
            area += ar if j == 0 else -ar
            perim += sum(math.hypot(r[i + 1][0] - r[i][0], r[i + 1][1] - r[i][1]) for i in range(len(r) - 1))
            if j == 0:
                outer.extend(r)
    hull = _convex_hull(outer)
    hull_area = abs(_ring_area(hull + hull[:1])) if len(hull) >= 3 else 0.0
    return {"area": area, "perimeter": perim,
            "polsby_popper": 4 * math.pi * area / perim ** 2 if perim else 0.0,
            "hull_ratio": area / hull_area if hull_area else 0.0,
            "parts": len(polys), "contiguous_groups": _parts_contiguous(polys)}


def parse_scale(s):
    s = s.replace(",", "").replace(" ", "")
    if ":" in s:
        s = s.split(":")[1]
    return float(s)


UNITS = {"mm": 0.001, "cm": 0.01, "m": 1.0, "km": 1000.0, "in": 0.0254, "ft": 0.3048, "mi": 1609.344}


def parse_len(s):
    for u in sorted(UNITS, key=len, reverse=True):
        if s.endswith(u):
            return float(s[:-len(u)]) * UNITS[u], u
    return float(s), "m"


def cmd_measure(a):
    if a.what == "distance":
        r = geodesic_inverse(a.lat1, a.lon1, a.lat2, a.lon2, a.ellipsoid)
        if a.json:
            print(json.dumps(r, indent=2))
        else:
            print("distance  %.3f m (%.3f km)" % (r["distance_m"], r["distance_m"] / 1000))
            print("bearing   %.6f deg (initial)" % r["azimuth1"])
            if r["azimuth2"] is not None:
                print("final     %.6f deg" % r["azimuth2"])
            print("method    %s" % r["method"])
    elif a.what == "area":
        col = READERS[os.path.splitext(a.file)[1].lower()](a.file)
        total = sum(polygon_area(f["geometry"], a.ellipsoid) for f in col["features"] if f.get("geometry"))
        r = {"area_m2": total, "area_km2": total / 1e6,
             "method": "ellipsoid (%s) via authalic latitude; edges straight in cylindrical equal-area" % a.ellipsoid}
        print(json.dumps(r, indent=2) if a.json else "area  %.1f m2 (%.6f km2)\nmethod %s" % (total, total / 1e6, r["method"]))
    elif a.what == "compact":
        col = READERS[os.path.splitext(a.file)[1].lower()](a.file)
        out = []
        for i, f in enumerate(col["features"]):
            r = f.get("geometry") and compactness(f["geometry"], a.ellipsoid, a.planar)
            if r:
                props = f.get("properties") or {}
                r["feature"] = props.get("name", props.get("id", i))
                out.append(r)
        if a.json:
            print(json.dumps(out, indent=2))
        else:
            for r in out:
                print("%s  polsby-popper %.4f  hull ratio %.4f  parts %d  contiguous groups %d"
                      % (r["feature"], r["polsby_popper"], r["hull_ratio"], r["parts"], r["contiguous_groups"]))
            print("method %s; 1.0 is a circle (Polsby-Popper) or a convex shape (hull ratio)"
                  % ("planar coordinates as given" if a.planar else "local tangent plane on %s" % a.ellipsoid))
    elif a.what == "scale":
        n = parse_scale(a.scale)
        if a.map:
            m, _ = parse_len(a.map)
            g = m * n
            print("%s on the map = %.6g m = %.6g km on the ground at 1:%g" % (a.map, g, g / 1000, n))
        elif a.ground:
            g, _ = parse_len(a.ground)
            m = g / n
            print("%s on the ground = %.6g cm on the map at 1:%g" % (a.ground, m * 100, n))
        else:
            print("1:%g  1 cm = %.6g m = %.6g km; 1 km = %.6g cm" % (n, n / 100, n / 1e5, 1e5 / n))


# ---------------------------------------------------------------- projections (sphere unless noted)
def _wrap(lon):
    return (lon + 180.0) % 360.0 - 180.0


# Robinson as PROJ does it (src/projections/robin.cpp, MIT): per 5-degree node the
# value and cubic spline coefficients in degrees within the interval, stored by PROJ
# as C floats, so they are rounded to float32 here to reproduce PROJ to 0.1 mm.
def _f32(v):
    return struct.unpack("<f", struct.pack("<f", v))[0]


_ROB_X = [tuple(_f32(v) for v in c) for c in (
    (1.0, 2.2199e-17, -7.15515e-05, 3.1103e-06), (0.9986, -0.000482243, -2.4897e-05, -1.3309e-06),
    (0.9954, -0.00083103, -4.48605e-05, -9.86701e-07), (0.99, -0.00135364, -5.9661e-05, 3.6777e-06),
    (0.9822, -0.00167442, -4.49547e-06, -5.72411e-06), (0.973, -0.00214868, -9.03571e-05, 1.8736e-08),
    (0.96, -0.00305085, -9.00761e-05, 1.64917e-06), (0.9427, -0.00382792, -6.53386e-05, -2.6154e-06),
    (0.9216, -0.00467746, -0.00010457, 4.81243e-06), (0.8962, -0.00536223, -3.23831e-05, -5.43432e-06),
    (0.8679, -0.00609363, -0.000113898, 3.32484e-06), (0.835, -0.00698325, -6.40253e-05, 9.34959e-07),
    (0.7986, -0.00755338, -5.00009e-05, 9.35324e-07), (0.7597, -0.00798324, -3.5971e-05, -2.27626e-06),
    (0.7186, -0.00851367, -7.01149e-05, -8.6303e-06), (0.6732, -0.00986209, -0.000199569, 1.91974e-05),
    (0.6213, -0.010418, 8.83923e-05, 6.24051e-06), (0.5722, -0.00906601, 0.000182, 6.24051e-06),
    (0.5322, -0.00677797, 0.000275608, 6.24051e-06))]
_ROB_Y = [tuple(_f32(v) for v in c) for c in (
    (-5.20417e-18, 0.0124, 1.21431e-18, -8.45284e-11), (0.062, 0.0124, -1.26793e-09, 4.22642e-10),
    (0.124, 0.0124, 5.07171e-09, -1.60604e-09), (0.186, 0.0123999, -1.90189e-08, 6.00152e-09),
    (0.248, 0.0124002, 7.10039e-08, -2.24e-08), (0.31, 0.0123992, -2.64997e-07, 8.35986e-08),
    (0.372, 0.0124029, 9.88983e-07, -3.11994e-07), (0.434, 0.0123893, -3.69093e-06, -4.35621e-07),
    (0.4958, 0.0123198, -1.02252e-05, -3.45523e-07), (0.5571, 0.0121916, -1.54081e-05, -5.82288e-07),
    (0.6176, 0.0119938, -2.41424e-05, -5.25327e-07), (0.6769, 0.011713, -3.20223e-05, -5.16405e-07),
    (0.7346, 0.0113541, -3.97684e-05, -6.09052e-07), (0.7903, 0.0109107, -4.89042e-05, -1.04739e-06),
    (0.8435, 0.0103431, -6.4615e-05, -1.40374e-09), (0.8936, 0.00969686, -6.4636e-05, -8.547e-06),
    (0.9394, 0.00840947, -0.000192841, -4.2106e-06), (0.9761, 0.00616527, -0.000256, -4.2106e-06),
    (1.0, 0.00328947, -0.000319159, -4.2106e-06))]
_ROB_FXC, _ROB_FYC = 0.8487, 1.3523


def _robv(c, z):
    return c[0] + z * (c[1] + z * (c[2] + z * c[3]))


def _robdv(c, z):
    return c[1] + z * (c[2] + c[2] + z * 3 * c[3])


def _rob_fwd(lam, phi):
    dphi = abs(phi)
    i = min(int(math.floor(dphi * 11.45915590261646417544 + 1e-15)), 18)
    dphi = math.degrees(dphi - 0.08726646259971647884 * i)
    return _robv(_ROB_X[i], dphi) * _ROB_FXC * lam, math.copysign(_robv(_ROB_Y[i], dphi) * _ROB_FYC, phi)


def _rob_inv(x, y):
    lam = x / _ROB_FXC
    phi = abs(y / _ROB_FYC)
    if phi >= 1.0:
        if phi > 1.000001:
            raise ValueError("outside the Robinson outline")
        return lam / _ROB_X[18][0], math.copysign(math.pi / 2, y)
    i = int(math.floor(phi * 18))
    while True:
        if _ROB_Y[i][0] > phi:
            i -= 1
        elif _ROB_Y[i + 1][0] <= phi:
            i += 1
        else:
            break
    c = _ROB_Y[i]
    t = 5.0 * (phi - c[0]) / (_ROB_Y[i + 1][0] - c[0])
    for _ in range(100):  # Newton-Raphson, as PROJ
        t1 = (_robv(c, t) - phi) / _robdv(c, t)
        t -= t1
        if abs(t1) < 1e-10:
            break
    return lam / _robv(_ROB_X[i], t), math.copysign(math.radians(5 * i + t), y)


EE = (1.340264, -0.081106, 0.000893, 0.003796)


def eqdc_constants(lat1, lat2):
    """(n, G) of the equidistant conic with two standard parallels (Snyder 1987 eq. 16-1 to 16-4, sphere)."""
    lat1 = 20.0 if lat1 is None else lat1
    lat2 = 60.0 if lat2 is None else lat2
    if max(abs(lat1), abs(lat2)) > 90 or abs(lat1 + lat2) < 1e-6:
        raise ValueError("eqdc wants standard parallels that are not mirror images across the equator; "
                         "for those use equirectangular with lat0")
    p1, p2 = math.radians(lat1), math.radians(lat2)
    n = math.sin(p1) if abs(p1 - p2) < 1e-10 else (math.cos(p1) - math.cos(p2)) / (p2 - p1)
    return n, math.cos(p1) / n + p1


def forward(name, lon, lat, R=1.0, lon0=0.0, lat0=0.0, lat1=None, lat2=None):
    return forward_rad(name, math.radians(_wrap(lon - lon0)), math.radians(lat), R, lat0, lat1, lat2)


def forward_rad(name, lam, phi, R=1.0, lat0=0.0, lat1=None, lat2=None):
    """The projection itself: longitude from the central meridian and latitude, in radians."""
    if name == "webmercator":
        if abs(phi) > math.radians(85.05112877980659) * (1 + 1e-15):
            raise ValueError("Web Mercator is cut at +-85.0511 deg")
        return WEB_R * lam, WEB_R * math.atanh(math.sin(phi))
    if name == "equirectangular":
        return R * lam * math.cos(math.radians(lat0)), R * phi
    if name == "mollweide":
        th = phi
        if abs(abs(phi) - math.pi / 2) < 1e-15:
            th = math.copysign(math.pi / 2, phi)
        else:
            k = math.pi * math.sin(phi)
            th = phi
            for _ in range(100):  # Newton on 2t + sin 2t = pi sin(phi), t = theta
                d = -(2 * th + math.sin(2 * th) - k) / (2 + 2 * math.cos(2 * th))
                th += d
                if abs(d) < 1e-15:
                    break
        return R * 2 * math.sqrt(2) / math.pi * lam * math.cos(th), R * math.sqrt(2) * math.sin(th)
    if name == "laea":
        p0 = math.radians(lat0)
        cc = math.sin(p0) * math.sin(phi) + math.cos(p0) * math.cos(phi) * math.cos(lam)
        if cc <= -1 + 1e-15:
            raise ValueError("LAEA is undefined at the antipode of the centre")
        k = math.sqrt(2 / (1 + cc))
        return (R * k * math.cos(phi) * math.sin(lam),
                R * k * (math.cos(p0) * math.sin(phi) - math.sin(p0) * math.cos(phi) * math.cos(lam)))
    if name == "robinson":
        x, y = _rob_fwd(lam, phi)
        return R * x, R * y
    if name == "equalearth":
        A1, A2, A3, A4 = EE
        th = math.asin(math.sqrt(3) / 2 * math.sin(phi))
        t2 = th * th
        t6 = t2 * t2 * t2
        x = R * 2 * math.sqrt(3) * lam * math.cos(th) / (3 * (A1 + 3 * A2 * t2 + t6 * (7 * A3 + 9 * A4 * t2)))
        y = R * th * (A1 + A2 * t2 + t6 * (A3 + A4 * t2))
        return x, y
    if name == "eqdc":
        n, G = eqdc_constants(lat1, lat2)
        rho, th = G - phi, n * lam
        return R * rho * math.sin(th), R * (G - math.radians(lat0) - rho * math.cos(th))
    raise ValueError("unknown projection " + name)


def inverse(name, x, y, R=1.0, lon0=0.0, lat0=0.0, lat1=None, lat2=None):
    lam, phi = inverse_rad(name, x, y, R, lat0, lat1, lat2)
    return _wrap(math.degrees(lam) + lon0), math.degrees(phi)


def inverse_rad(name, x, y, R=1.0, lat0=0.0, lat1=None, lat2=None):
    if name == "webmercator":
        lam, phi = x / WEB_R, 2 * math.atan(math.exp(y / WEB_R)) - math.pi / 2
    elif name == "equirectangular":
        lam, phi = x / (R * math.cos(math.radians(lat0))), y / R
    elif name == "mollweide":
        th = math.asin(max(-1.0, min(1.0, y / (R * math.sqrt(2)))))
        phi = math.asin(max(-1.0, min(1.0, (2 * th + math.sin(2 * th)) / math.pi)))
        c = math.cos(th)
        lam = math.pi * x / (2 * R * math.sqrt(2) * c) if c > 1e-15 else 0.0
    elif name == "laea":
        p0 = math.radians(lat0)
        rho = math.hypot(x, y)
        if rho < 1e-15:
            return 0.0, p0
        c = 2 * math.asin(min(1.0, rho / (2 * R)))
        phi = math.asin(max(-1.0, min(1.0, math.cos(c) * math.sin(p0) + y * math.sin(c) * math.cos(p0) / rho)))
        lam = math.atan2(x * math.sin(c), rho * math.cos(p0) * math.cos(c) - y * math.sin(p0) * math.sin(c))
    elif name == "robinson":
        lam, phi = _rob_inv(x / R, y / R)
    elif name == "equalearth":
        A1, A2, A3, A4 = EE
        yy = y / R
        th = yy
        for _ in range(100):
            t2 = th * th
            t6 = t2 * t2 * t2
            fy = th * (A1 + A2 * t2 + t6 * (A3 + A4 * t2)) - yy
            fpy = A1 + 3 * A2 * t2 + t6 * (7 * A3 + 9 * A4 * t2)
            d = fy / fpy
            th -= d
            if abs(d) < 1e-15:
                break
        t2 = th * th
        t6 = t2 * t2 * t2
        lam = 3 * (x / R) * (A1 + 3 * A2 * t2 + t6 * (7 * A3 + 9 * A4 * t2)) / (2 * math.sqrt(3) * math.cos(th))
        phi = math.asin(max(-1.0, min(1.0, 2 * math.sin(th) / math.sqrt(3))))
    elif name == "eqdc":
        n, G = eqdc_constants(lat1, lat2)
        s, yy = math.copysign(1.0, n), G - math.radians(lat0) - y / R
        lam, phi = math.atan2(s * x / R, s * yy) / n, G - s * math.hypot(x / R, yy)
    else:
        raise ValueError("unknown projection " + name)
    return lam, phi


PROJECTIONS = {
    "webmercator": "EPSG:3857 spherical Mercator on R = 6378137 m (metres; conformal)",
    "equirectangular": "plate carree (lat0 = standard parallel; R units)",
    "mollweide": "Mollweide, equal-area (R units)",
    "laea": "Lambert azimuthal equal-area centred on lon0, lat0 (sphere, R units)",
    "robinson": "Robinson, PROJ cubic-spline table (compromise; R units)",
    "equalearth": "Equal Earth, equal-area (R units)",
    "eqdc": "equidistant conic, true distances along meridians (lat1, lat2 = standard parallels, 20 and 60; R units)",
}


def _project_file(a):
    import mpw_project
    if not a.out:
        die("project FILE wants -o OUT")
    try:
        gcps = [tuple(float(v) for v in g.split(",")) for g in a.gcp or ()]
        if any(len(g) != 4 for g in gcps):
            raise ValueError("--gcp wants px,py,lon,lat")
        for k, n in (("bounds", 4), ("center", 2)):
            v = getattr(a, k)
            v = [float(t) for t in v.split(",")] if v else None
            if v and len(v) != n:
                raise ValueError("--%s wants %d numbers with commas" % (k, n))
            setattr(a, k, v)
        r = mpw_project.run(a.name, a.out, a.source, a.to, bounds=a.bounds, gcps=gcps, center=a.center, back=a.back,
                            sample=a.sample, width=a.width, max_mp=a.max_mp, step=a.step, radius=a.radius)
    except (ValueError, OSError, KeyError) as e:
        die(str(e))
    if a.json:
        print(json.dumps(r, indent=1))
    else:
        print("\n".join(mpw_project.say(r)))


def cmd_project(a):
    if a.list:
        for k, v in PROJECTIONS.items():
            print("%-16s %s" % (k, v))
        return
    if a.name not in PROJECTIONS and os.path.isfile(a.name):
        return _project_file(a)
    if a.name not in PROJECTIONS:
        die("unknown projection or file %r; --list shows the projections" % a.name)
    a.radius = 1.0 if a.radius is None else a.radius
    try:
        if a.inverse:
            lon, lat = inverse(a.name, a.x, a.y, a.radius, a.lon0, a.lat0, a.lat1, a.lat2)
            r = {"lon": lon, "lat": lat}
        else:
            x, y = forward(a.name, a.x, a.y, a.radius, a.lon0, a.lat0, a.lat1, a.lat2)
            r = {"x": x, "y": y}
    except ValueError as e:
        die(str(e))
    print(json.dumps(r) if a.json else "  ".join("%s=%.10g" % kv for kv in r.items()))


# ---------------------------------------------------------------- find / fetch
def _find():
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import mpw_find
    return mpw_find


def cmd_find(a):
    F = _find()
    if a.list:
        for s in F.CATALOGUE:
            print("%-19s %-40s %s | %s" % (s["id"], s["name"][:40], s["licence"], s["credit"]))
        return
    if not a.query:
        die("find QUERY (a place, a time or a subject); --list shows the catalogue")
    http = F.Http(VERSION, cache_dir=a.cache) if a.online else None
    out = F.find(" ".join(a.query), http=http, online=a.online, limit=a.limit)
    if a.json:
        print(json.dumps(out, indent=1, ensure_ascii=False))
        return
    print("query: %s  (kinds: %s)" % (out["query"], ", ".join(out["kinds"])))
    for r in out["results"]:
        print("- [%s] %s\n    %s\n    licence: %s\n    credit: %s" % (r["source"], r["title"], r["url"], r["licence"], r["credit"]))
        if r.get("key"):
            print("    key: " + r["key"])
    for e in out["errors"]:
        print("lookup failed: " + e)


def cmd_fetch(a):
    F = _find()
    try:
        http = F.Http(VERSION, cache_dir=a.cache, cap_mb=a.max_mb)
        e = F.fetch(a.url, a.out, http, source_id=a.source, name=a.name, licence=a.licence, credit=a.credit)
    except F.Refused as ex:
        die(str(ex))
    print("%s  %d bytes  (%s, cache %s)\ncredit: %s\nwrote %s and %s" % (
        os.path.join(a.out, e["file"]), e["bytes"], e["source"], e["cache"], e["credit"],
        os.path.join(a.out, "sources.json"), os.path.join(a.out, "CREDITS.txt")))


# ---------------------------------------------------------------- generator
# ---------------------------------------------------------------- read / trace
def _read():
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import mpw_read
    return mpw_read


def _gcps(R, a):
    try:
        return [R.parse_gcp(g) for g in (a.gcp or [])]
    except ValueError as e:
        die(str(e))


def cmd_read(a):
    R = _read()
    if not os.path.isfile(a.image):
        die("no such image: " + a.image)
    g = _gcps(R, a)
    try:
        if a.like and not a.towns:
            raise ValueError("--like goes with --towns FILE.csv")
        if a.towns:
            import mpw_import
            import mpw_towns
            boxes = [tuple(float(v) for v in b.split(",")) for b in a.ignore or ()]
            if any(len(b) != 4 for b in boxes):
                raise ValueError("--ignore wants x0,y0,x1,y1 in pixels")
            like = _likes(a.like, tuple(mpw_import.LIST_SIZE) + ("forest", "hill", "mountain"), "town")
            found, sheets, seen, told = mpw_towns.write(a.image, a.towns, boxes, like)
            towns = sum(1 for p in found if p[0] in mpw_import.LIST_SIZE)
            out = dict(towns=towns, list=a.towns, close_ups=sheets, finds=seen,
                       next="look at the picture with the finds boxed; read the names off the close-ups into the list, numbered in its "
                            "order; delete rows that are wrong, add what was missed; then `import PICTURE LIST`. A town left "
                            "without a name gets a new one")
            if like:
                out.update(symbols=len(found) - towns, examples=told)
        elif a.prompt:
            out = R.agent_prompt(a.image)
        elif a.answers:
            with open(a.answers, encoding="utf-8") as f:
                out = R.validate_answers(a.image, json.load(f), g, a.units)
        else:
            box = None
            if a.legend:
                try:
                    box = tuple(int(float(v)) for v in a.legend.split(","))
                except ValueError:
                    box = ()
                if len(box) != 4:
                    raise ValueError("--legend wants x0,y0,x1,y1 in pixels")
            out = R.read_report(a.image, g, a.units, write_world=a.world, legend=box)
    except (ValueError, OSError) as e:
        die(str(e))
    print(R.dumps(out))


def cmd_trace(a):
    R = _read()
    if not os.path.isfile(a.image):
        die("no such image: " + a.image)
    g = _gcps(R, a)
    world = a.world
    if world == "auto":
        world = R.world_file_path(a.image)
        world = world if os.path.isfile(world) else None
    try:
        colour = R.parse_hex(a.colour) if a.colour else None
        fc_ = R.trace(a.image, a.cls, colour, a.tol, a.mode, a.epsilon, a.min_area, a.min_length, a.clean,
                      g, a.units, world, a.fill_holes)
    except ValueError as e:
        die(str(e))
    if a.out:
        with open(a.out, "w", encoding="utf-8", newline="\n") as f:
            json.dump(fc_, f)
        print(json.dumps(dict(fc_["mapwright"], out=a.out)))
    else:
        print(json.dumps(fc_))


def _gen():
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import mpw_gen
    return mpw_gen


def _window(s):
    try:
        v = tuple(float(t) for t in s.split(","))
    except ValueError:
        v = ()
    if len(v) != 4:
        die("--window wants x0,y0,x1,y1 in map units (0..1000, y down)")
    return v


def _places():
    _gen()
    import mpw_places
    return mpw_places


def _space():
    _gen()
    import mpw_space
    return mpw_space


SPACE = ("sector", "system", "planet", "deck", "hexcrawl", "subhex")


def _gen_subhex(a):
    """One hex of a larger map in small hexes."""
    import mpw_subhex
    if not a.parent or not a.hex:
        raise ValueError("--parent and --hex go together: the larger map, and the number of one of its hexes")
    _need_recipe(a.parent)
    at = None
    if a.hex_origin:
        at = [float(v) for v in a.hex_origin.split(",")]
        if len(at) != 2:
            raise ValueError("--hex-origin wants x,y")
    r = mpw_subhex.gen_subhex(a.parent, a.hex, a.out, a.ratio, VERSION, a.hex_size, a.hex_point, at)
    if a.json:
        print(json.dumps(r, indent=1))
        return
    print("wrote %s: hex %s of %s in %d hexes of %s, %d more on shared sides, %d sites" % (
        r["out"], r["hex"], r["name"], r["hexes"], r["small"], r["shared"], r["sites"]))
    print("land: " + ", ".join("%s %d%%" % (t, round(100 * v)) for t, v in sorted(r["shares"].items(), key=lambda t: (-t[1], t[0]))))
    if r["cells"] is not None and r["cells"] < r["hexes"]:
        print("note: the world holds %d cells in this hex, fewer than the small hexes, so neighbours repeat; a lower "
              "--ratio fits, or a world with more --cells" % r["cells"])


def cmd_gen_space(a):
    S = _space()
    try:
        if a.what == "hexcrawl" and (a.parent or a.hex):
            return _gen_subhex(a)
        if a.what == "hexcrawl":
            import mpw_hexcrawl
            r = mpw_hexcrawl.gen_hexcrawl(a.seed, a.out, a.cols, a.rows, a.keyed, a.miles, VERSION, a.name_style,
                                          a.anchors_only, a.risk_rings)
        elif a.what == "sector":
            r = S.gen_sector(a.seed, a.out, a.size, a.density, a.jump, a.real, a.radius_pc, VERSION, a.name_style,
                             a.systems, a.hazards or 0)
        elif a.what == "system":
            comp = a.companion
            if comp and comp != "random":
                comp = [float(x) for x in comp.split(",")]
                if len(comp) != 3:
                    raise ValueError("--companion is random or q,a_au,e such as 1,20,0")
            r = S.gen_system(a.seed, a.out, a.star, a.planets, VERSION, a.name_style, a.sector_seed, a.hex,
                             a.lock, comp, a.tab, None, a.sector_size, a.sector_density)
        elif a.what == "planet":
            r = S.gen_planet(a.seed, a.out, a.kind, a.width, VERSION, clouds=a.clouds)
        else:
            r = S.gen_deck(a.seed, a.out, a.w, a.h, a.decks, a.hull, a.pps, VERSION, a.name_style)
    except (ValueError, OSError, KeyError) as e:
        die(str(e))
    if a.json:
        print(json.dumps(r, indent=1))
    elif a.what == "hexcrawl":
        print("wrote %s: %s, %d hexes, %d features, %d keyed (%d landmarks) in %.2f s"
              % (r["out"], r["name"], r["hexes"], r["features"], r["keyed"], r["landmarks"], r["times"]["total"]))
    elif a.what == "sector":
        print("wrote %s: %s, %d worlds, %d routes (%d long) in %.2f s"
              % (r["out"], r["name"], r["worlds"], r["routes"], r["long"], r["times"]["total"]))
    elif a.what == "system":
        print("wrote %s: %s (%s), %d planets, %d moons in %.2f s"
              % (r["out"], r["name"], r["star"], r["planets"], r["moons"], r["times"]["total"]))
    elif a.what == "planet":
        print("wrote %s: %s planet texture %dx%d, %d craters in %.2f s"
              % (r["out"], r["planet"], r["width"], r["height"], r["craters"], r["times"]["total"]))
    else:
        print("wrote %s: %s, %d deck(s), %d rooms in %.2f s" % (r["out"], r["name"], r["decks"], r["rooms"],
                                                                r["times"]["total"]))


def _kind(d):
    try:
        with open(os.path.join(d, "recipe.json"), encoding="utf-8") as f:
            return json.load(f).get("kind")
    except (OSError, ValueError):
        return None


def cmd_gen_place(a):
    P = _places()
    try:
        if a.what == "city":
            r = P.gen_city(a.seed, a.out, a.bands, None if a.no_walls else a.wall, a.spokes, a.ring_m, a.lot_m2,
                           a.parent, a.settlement, a.sea, a.river, a.style, VERSION, a.name_style)
        else:
            cave = {k: getattr(a, k) for k in ("fill", "passes", "birth", "survival", "radius", "border")
                    if getattr(a, k, None) is not None}
            if getattr(a, "cave_type", None):
                cave["type"] = a.cave_type
                ch = getattr(a, "chambers", None)
                if ch is None:
                    ch = 5 if a.cave_type in ("solution", "lava", "sea") else 0
                if not 0 <= ch <= 12:
                    die("--chambers must be 0 to 12")
                cave["chambers"] = ch
            elif getattr(a, "chambers", None) is not None:
                die("--chambers works with --cave-type")
            geo = {k: getattr(a, k) for k in ("rock", "above", "water_table", "heat", "humidity")
                   if getattr(a, k, None) is not None}
            if getattr(a, "built", False):
                geo["built"] = True
            if geo:
                import mpw_caves
                try:
                    cave["geo"] = mpw_caves.geo_defaults(cave.get("type"), geo)
                except ValueError as e:
                    die(str(e))
            meth = getattr(a, "method", "bsp")
            if getattr(a, "deck", False):
                if meth != "bsp":
                    die("--deck replaces --method; leave --method out")
                meth = "deck"
            r = P.gen_grid(a.what, a.seed, a.out, a.w, a.h, meth, getattr(a, "grid", "square"),
                           a.pps, a.style, VERSION, a.name_style, cave=cave or None,
                           density=getattr(a, "density", None), branches=getattr(a, "branches", None),
                           corridor=getattr(a, "corridor", None), biome=getattr(a, "biome", None),
                           rules=_load_rules(getattr(a, "rules", None)), road=getattr(a, "road", False))
    except (ValueError, OSError, KeyError) as e:
        die(str(e))
    if a.json:
        print(json.dumps(r, indent=1))
    elif a.what == "city":
        print("wrote %s: %s, %d streets, %d blocks, %d lots, %d districts, %d gates, %d bridges in %.2f s"
              % (r["out"], r["name"], r["streets"], r["blocks"], r["lots"], r["districts"], r["gates"], r["bridges"],
                 r["times"]["total"]))
    else:
        print("wrote %s: %s, %dx%d %s squares at %d px, %d rooms, %d doors, %d wall runs, %d lights in %.2f s"
              % (r["out"], r["name"], r["w"], r["h"], r["grid"], r["pps"], r["rooms"], r["doors"], r["walls"],
                 r["lights"], r["times"]["total"]))
        if r.get("deck"):
            print("deck: %d of %d cards laid, %d discarded, walk of %d steps with %d wander checks, ends at the start"
                  % (r["deck"]["laid"], r["deck"]["cards"], r["deck"]["discarded"], len(r["deck"]["walk"]) - 1,
                     len(r["deck"]["wander"])))


def _load_rules(path):
    if not path:
        return None
    import mpw_biome
    return mpw_biome.load_rules(path)


GEO = ("geology", "tectonic")
MORE = ("nodemap", "roomgrid", "platformer", "wfc", "skirmish", "metro", "maze", "realms", "metroidvania")


def _more_parsers(gs):
    def p(name, help_):
        x = gs.add_parser(name, help=help_)
        x.add_argument("--seed", type=int, default=1)
        x.add_argument("--out", required=True)
        x.add_argument("--json", action="store_true")
        return x
    x = p("nodemap", "run map: floors of rooms joined by non-crossing paths to a boss, room types by odds and rules")
    x.add_argument("--floors", type=int, default=15)
    x.add_argument("--width", type=int, default=7)
    x.add_argument("--paths", type=int, default=6)
    x.add_argument("--easy", action="store_true", help="fewer elites (53/8 monster/elite odds)")
    x = p("roomgrid", "room-grid floor: rooms grown on a grid from the middle, boss on the farthest dead end, "
          "treasure, shop and a secret room")
    x.add_argument("--level", type=int, default=1)
    x.add_argument("--cols", type=int, default=9)
    x.add_argument("--rows", type=int, default=8)
    x = p("platformer", "side-view level: a grid of rooms with a guaranteed drop-down route from entrance to exit")
    x.add_argument("--cols", type=int, default=4)
    x.add_argument("--rows", type=int, default=4)
    x = p("wfc", "terrain tile map by wave function collapse: every neighbour pair allowed, restarts counted")
    x.add_argument("--w", type=int, default=48)
    x.add_argument("--h", type=int, default=32)
    x.add_argument("--island", action="store_true", help="pre-fill the border with deep water")
    x.add_argument("--clump", type=float, default=6, help="weight boost per settled neighbour of the same tile "
                   "(0 = plain WFC noise)")
    x.add_argument("--share", type=int, default=0, help="draw this map's own terrain mix and pre-collapse N random "
                   "cells by it (about cells / 48, e.g. 32 at 48 x 32; 0 = off, the default)")
    x = p("skirmish", "fair strategy map for 2 or 4 players: rotational symmetry, resources in distance rings, "
          "carved connections")
    x.add_argument("--size", type=int, default=64)
    x.add_argument("--players", type=int, default=2)
    x = p("metro", "octilinear metro diagram: lines at 45-degree angles, interchanges, named stations")
    x.add_argument("--lines", type=int, default=5)
    x.add_argument("--grid", type=int, default=40)
    x.add_argument("--name-style", help="name sound pattern (`names --list`)")
    x = p("maze", "maze: backtracker, wilson, prim or kruskal, optional braiding, with the solution")
    x.add_argument("--w", type=int, default=24)
    x.add_argument("--h", type=int, default=16)
    x.add_argument("--algo", default="backtracker", choices=("backtracker", "wilson", "prim", "kruskal"))
    x.add_argument("--braid", type=float, default=0.0, help="share of dead ends opened into loops (0-1)")
    x = p("realms", "political realms on a world: capitals from its settlements grow over land by travel cost")
    x.add_argument("--parent", required=True, help="world or region recipe folder")
    x.add_argument("--count", type=int, help="realms, 2 to 12 (default 6; an imported map with borders keeps its own)")
    x.add_argument("--capitals", help="towns to start from, by name: \"First;Second;Third\"")
    x = p("metroidvania", "metroidvania world map: areas behind ability gates (dash, double jump, swim, grapple, "
          "bomb, key), proven completable with no softlock")
    x.add_argument("--cols", type=int, default=10)
    x.add_argument("--rows", type=int, default=7)
    x.add_argument("--abilities", type=int, default=4, help="2-6 gate types, one area each")
    x.add_argument("--loops", type=float, default=0.4, help="share of extra doors: loops, shortcuts, one-way drops")
    x = p("geology", "bedrock geologic map: folded, faulted layers cut by the land surface, strike and dip, pluton, "
          "alluvium; cross-section A-A', stratigraphic column, block diagram and block.obj for 3D")
    x.add_argument("--w", type=int, default=160)
    x.add_argument("--h", type=int, default=120)
    x.add_argument("--cell", type=float, default=25.0, help="metres per cell")
    x.add_argument("--units", type=int, default=7, help="3-10 sedimentary units")
    x.add_argument("--vex", type=float, default=2.0, help="vertical exaggeration of section and block")
    x.add_argument("--no-fold", action="store_true")
    x.add_argument("--no-fault", action="store_true")
    x.add_argument("--no-pluton", action="store_true")
    x = p("tectonic", "plate tectonic map of a world: plates, convergent, divergent and transform boundaries, "
          "subduction teeth, arc volcanoes, plate motion")
    x.add_argument("--parent", required=True, help="world recipe folder, generated or imported")
    x.add_argument("--fit", action=argparse.BooleanOptionalAction, default=None, help="fit plates to the land as drawn "
                   "(the default on an imported map); --no-fit draws plates from the world's seed; a world from `gen drift` shows the plates of its run")
    x.add_argument("--boundary", action="append", default=[], metavar="LINE", help="draw the plates yourself: a boundary as "
                   "'KIND:X,Y X,Y ...' in map units, repeatable; KIND is closing, parting or sliding (without one the land decides). "
                   "Loose ends are carried on until they meet a line or the edge")
    x.add_argument("--lines", metavar="FILE.geojson", help="the same from a GeoJSON of lines or rings, in the metres of "
                   "features.geojson; the property kind as above")
    x.add_argument("--plates", type=int, help="with --fit: how many plates, 2 to 14 (default: as many as the land gives signs of)")


def _drift_parser(gs):
    x = gs.add_parser("drift", help="plates run in time: a new world made by its plates, the map you have some million years on, or with --back "
                      "its lands put together again as the one continent they may have come from")
    x.add_argument("--parent", help="a world, or a plate map of one from `gen tectonic`; without it a new world")
    x.add_argument("--out", required=True)
    x.add_argument("--seed", type=int, help="new world: its seed (default 1); a map: for the plates fitted to it and the finish (default: the map's)")
    x.add_argument("--back", action="store_true", help="work back from --parent: close its seas so that coasts which face each other lie side by "
                   "side. A guess, and only one of many")
    x.add_argument("--guess", type=int, default=1, help="with --back: 2 for the next best way to put the lands together, with some land clearly elsewhere, and so on up to 5")
    x.add_argument("--beside", action="append", default=[], metavar="A+B", help="with --back: two places that lay side by side, each the name of a town on the map or x,y "
                   "in map units. Repeatable, or several with ; between them; two pairs settle how one land lay to another")
    x.add_argument("--cut", action="append", default=[], metavar="'X,Y X,Y ...'", help="with --back: a line along which a land comes apart, so that a part of it moves on its own, "
                   "or through a strait, so that an island does; points in map units, repeatable or several with ; between them")
    x.add_argument("--no-beyond", action="store_true", help="with --back: a land that runs off the map ends at its frame; without it the lands of a "
                   "region are completed beyond the frame, as they may go on")
    x.add_argument("--myr", type=float, help="million years to run (default 50); with --back how long ago the lands parted (default: as --speed says)")
    x.add_argument("--speed", type=float, help="cm a year of the fastest plate, at most 15 (default 5); with --back of two lands that part (default 4)")
    x.add_argument("--cells", type=int, help="new world: cells (default 16000)")
    x.add_argument("--lat-top", type=float, help="new world: latitude at the north edge (default 60)")
    x.add_argument("--lat-bottom", type=float, help="new world: latitude at the south edge (default 0); the two set how many km the map is across")
    x.add_argument("--raster", type=int, help="new world: heights.png width in pixels (default 512)")
    x.add_argument("--style", help="new world: name sound pattern (`names --list`)")
    x.add_argument("--pattern", help="new world: custom sound pattern 'C=..;V=..;F=..;S=CV CVF;N=2-3'")
    x.add_argument("--json", action="store_true")


def cmd_gen_drift(a):
    import mpw_drift
    kw = {k: getattr(a, k) for k in ("cells", "lat_top", "lat_bottom", "raster", "style", "pattern") if getattr(a, k) is not None}
    if a.parent and kw:
        die("--%s is for a new world; a run from a map keeps what the map has" % sorted(kw)[0].replace("_", "-"))
    if a.back:
        return cmd_gen_back(a)
    for k, usual in (("guess", 1), ("beside", []), ("cut", []), ("no_beyond", False)):
        if getattr(a, k) != usual:
            die("--%s goes with --back" % k.replace("_", "-"))
    try:
        r = mpw_drift.gen_drift(a.seed, a.out, a.parent, 50.0 if a.myr is None else a.myr, a.speed, version=VERSION, **kw)
    except (ValueError, OSError, KeyError) as e:
        die(str(e))
    if a.json:
        print(json.dumps(r, indent=1))
        return
    print("wrote %s: %g million years in %d steps, %d plates (%s), the fastest at %.1f cm a year; land %.0f percent of the map before and "
          "%.0f after, %d towns, in %.1f s" % (r["out"], r["myr"], r["steps"], r["plates"], r["plates_from"], r["speed"],
                                             100 * r["land_before"], 100 * r["land_fraction"], r["settlements"], r["times"]["total"]))
    print("\n".join(r["story"]))
    print("pictures: history.svg shows six stages, plates.svg the plates now and the sea floor by age; the lines above are in history.txt")
    if not r["scale_given"]:
        print("note: the map counts as %s km across, from its latitudes" % format(r["km_across"], ","))
    if r["far"] > 0.6:
        print("note: the fastest plate crossed %.0f percent of the map, so much of what was there has left it; a smaller --myr keeps more" % (100 * r["far"]))
    if a.parent:
        print("note: this is another map than the one it came from, and one plausible future among many. A rule of thumb, not a simulation of the Earth")


def cmd_gen_back(a):
    import mpw_back
    if not a.parent:
        die("--back starts from a map: give it with --parent")
    try:
        r = mpw_back.gen_back(a.out, a.parent, a.seed, a.myr, a.speed, a.guess, VERSION, a.beside, a.cut, not a.no_beyond)
    except (ValueError, OSError, KeyError) as e:
        die(str(e))
    if a.json:
        print(json.dumps(r, indent=1))
        return
    print("wrote %s: %d lands put together as they may have lain %s, at %.1f cm a year; at most %.1f percent of the land over other "
          "land on the way, in %.1f s" % (r["out"], r["pieces"], r["when"], r["speed"], 100 * r["double"], r["times"]["total"]))
    print("\n".join(r["story"]))
    print("pictures: plates.svg shows the lands of today laid together, history.svg how they came apart; the lines above are in history.txt")
    if not r["scale_given"]:
        print("note: the map counts as %s km across, from its latitudes" % format(r["km_across"], ","))
    if r["beyond"] >= 1:
        print("note: %.0f percent of the land lay beyond the edge of this map" % r["beyond"])
    if r["drifted"]:
        print("note: this world was made by a run of `gen drift`, so its real past is in its own history.svg; the guess here looks at its coasts only")
    if r["guessed"]:
        print("note: the map it starts from is itself such a guess, so this is a guess about a guess")
    print("note: a guess, and one of many (--guess %d gives another). A made-up map has no past, and its coasts fit by chance" % (a.guess % mpw_back.GUESSES + 1))


def cmd_gen_more(a):
    import mpw_more
    keys = dict(nodemap=("floors", "width", "paths", "easy"), roomgrid=("level", "cols", "rows"),
                platformer=("cols", "rows"), wfc=("w", "h", "island", "clump", "share"), skirmish=("size", "players"),
                metro=("lines", "grid", "name_style"), maze=("w", "h", "algo", "braid"), realms=("parent", "count"),
                metroidvania=("cols", "rows", "abilities", "loops"))
    try:
        kw = {k: getattr(a, k) for k in keys[a.what]}
        if a.what == "realms":
            named = [t.strip() for t in (a.capitals or "").split(";") if t.strip()]
            kw = dict(parent=a.parent, **mpw_more.realm_plan(a.parent, a.count, named))
        r = mpw_more.GEN[a.what](a.seed, a.out, version=VERSION, **kw)
    except (ValueError, OSError, KeyError) as e:
        die(str(e))
    if a.json:
        print(json.dumps(r, indent=1))
    else:
        print("wrote %s: %s %s in %.2f s" % (r["out"], a.what, ", ".join(
            "%s %s" % (k, v) for k, v in r.items() if k not in ("out", "times")), r["times"]["total"]))


def cmd_gen_geo(a):
    import mpw_geology
    kw = dict(w=a.w, h=a.h, cell=a.cell, units=a.units, fold=not a.no_fold, fault=not a.no_fault,
              pluton=not a.no_pluton, vex=a.vex) if a.what == "geology" else dict(parent=a.parent, fit=a.fit, plates=a.plates)
    try:
        if a.what == "tectonic" and (a.boundary or a.lines):
            import mpw_bounds
            kw["lines"] = [mpw_bounds.parse(t) for t in a.boundary]
            if a.lines:
                with open(a.lines, encoding="utf-8") as f:
                    kw["lines"] += mpw_bounds.from_geojson(json.load(f))
        r = mpw_geology.GEN[a.what](a.seed, a.out, version=VERSION, **kw)
    except (ValueError, OSError, KeyError) as e:
        die(str(e))
    if a.json:
        print(json.dumps(r, indent=1))
    elif r.get("lines"):
        print("wrote %s: %d plates from %d line%s, %d closing, %d parting and %d sliding boundaries, %d volcanoes in %.2f s" % (
            r["out"], r["plates"], len(r["lines"]), "" if len(r["lines"]) == 1 else "s", r["closing"], r["parting"], r["sliding"],
            r["volcanoes"], r["times"]["total"]))
        print("\n".join(mpw_bounds.said(r)))
    elif r.get("run"):
        print("wrote %s: the %d plates its run ended with, %d closing, %d parting and %d sliding boundaries, %d volcanoes in %.2f s" % (
            r["out"], r["plates"], r["closing"], r["parting"], r["sliding"], r["volcanoes"], r["times"]["total"]))
    elif r.get("fitted"):
        why = r["explained"]
        print("wrote %s: %d plates fitted to the land, %d closing, %d parting and %d sliding boundaries, %d volcanoes in %.2f s" % (
            r["out"], r["plates"], r["closing"], r["parting"], r["sliding"], r["volcanoes"], r["times"]["total"]))
        if why["mountains"] is None:
            print("note: no high ground on this map, so only the coasts and the open sea shaped the plates")
        else:
            print("%.0f percent of the high ground lies near a closing boundary, against %.0f percent of all land" % (
                100 * why["mountains"], 100 * why["land"]))
        with open(os.path.join(a.parent, "import.json"), encoding="utf-8") if os.path.isfile(
                os.path.join(a.parent, "import.json")) else io.StringIO("{}") as f:
            marked = "mount" in json.load(f)
        print("this is one plausible answer among many; another --seed or --plates N gives another")
        if r["heights"] == "estimated" and not marked:
            print("note: the heights of this map are an estimate, so its ranges are too. Mark the mountains at import "
                  "(--mountain-colour, --mountain-box) for a fit that means more")
    else:
        print("wrote %s: %s %s in %.2f s" % (r["out"], a.what, ", ".join(
            "%s %s" % (k, v) for k, v in r.items() if k not in ("out", "times")), r["times"]["total"]))


def _print_place(r, as_json):
    if as_json:
        print(json.dumps(r, indent=1))
        return
    if r["kind"] == "dungeon":
        print("wrote %s: dungeon %s, %dx%d squares, %d rooms, %d doors (%d secret), %d notes in %.1f s"
              % (r["out"], r["name"], r["w"], r["h"], r["rooms"], r["doors"], r["secret_doors"], r["notes"], r["seconds"]))
        if r["thin_walls"]:
            print("note: %d walls between touching squares kept as lines; path does not see them"
                  % r["thin_walls"])
        if r["water_off"]:
            print("note: %d water squares outside the rooms left out" % r["water_off"])
        return
    print("wrote %s: %s %s in %.1f s" % (r["out"], r["what"], r["name"], r["seconds"]))
    n = dict(r["counts"], bridge=r["counts"].get("bridge", 0) - r["computed"]["bridge"])
    print("imported: " + ", ".join("%d %s" % (v, k) for k, v in n.items() if v and k not in ("district", "gate")))
    print("computed: %s, where a road meets the wall; %s, where a road crosses the water"
          % tuple("%d %s%s" % (n, k, "s" * (n != 1)) for k, n in (("gate", r["computed"]["gate"]), ("bridge", r["computed"]["bridge"]))))
    if r["unknown"]:
        print("note: parts of the export this version does not know, left out: %s" % ", ".join(r["unknown"]))
    if r["dropped"]:
        print("note: %d outlines without area left out" % r["dropped"])


def cmd_edit(a):
    import mpw_edit as E
    try:
        if a.action == "list":
            for line in E.listing(a.dir) or ["no edits"]:
                print(line)
            return
        if bool(a.out) == a.in_place:
            die("say where the edited world goes: --out FOLDER, or --in-place")
        if a.action == "undo":
            r = E.run(a.dir, a.out or a.dir, undo=int(a.points[0]) if a.points else 1)
        else:
            if len(a.points) == 1 and a.points[0].lower().endswith((".geojson", ".json")):
                todo = E.shapes(a.dir, a.points[0])
            else:
                todo = [([E.place(a.dir, p) for p in a.points], a.fill)]
            e = [E.make_edit(a.action, pts, a.by, a.reach, ring, a.lakes, a.keep_rivers) for pts, ring in todo]
            r = E.run(a.dir, a.out or a.dir, e)
    except (ValueError, OSError, KeyError) as e:
        die(str(e))
    for line in [E.dumps(r)] if a.json else E.report(r):
        print(line)


def _likes(given, kinds, usual=None):
    import mpw_like
    return [mpw_like.parse(v, kinds, usual) for v in given or ()]


def cmd_import(a):
    _gen()
    import mpw_import
    if a.gcp and a.units is None:
        a.units = "deg"
    try:
        box = tuple(float(v) for v in a.bbox.split(",")) if a.bbox else None
        if box and len(box) != 4:
            raise ValueError("--bbox wants W,S,E,N")
        boxes = [tuple(float(v) for v in b.split(",")) for b in a.ignore or ()]
        if any(len(b) != 4 for b in boxes):
            raise ValueError("--ignore wants x0,y0,x1,y1 in pixels")
        peaks = [tuple(float(v) for v in b.split(",")) for b in a.mountain_box or ()]
        if any(len(b) != 4 for b in peaks):
            raise ValueError("--mountain-box wants x0,y0,x1,y1 in pixels")
        like = _likes(a.like, ("forest", "hill", "mountain") + tuple(mpw_import.LIST_SIZE))
        seas = [tuple(float(v) for v in b.split(",")) for b in a.sea_at or ()]
        if any(len(b) != 2 for b in seas):
            raise ValueError("--sea-at wants x,y in pixels")
        import mpw_watabou
        kind, doc = mpw_watabou.read(a.inputs[0])
        if kind:
            if len(a.inputs) > 1:
                raise ValueError("a Watabou %s export is imported on its own" % kind)
            r = mpw_watabou.run(a.inputs[0], kind, doc, a.out, seed=a.seed, title=a.title, pps=a.pps, version=VERSION)
            return _print_place(r, a.json)
        r = mpw_import.run_import(
            a.inputs, a.out, seed=a.seed, cells=a.cells, lat_top=a.lat_top, lat_bottom=a.lat_bottom,
            raster_px=a.raster, version=VERSION, title=a.title, plates=a.plates, max_places=a.max_places, km=a.km,
            sea_value=a.sea_value, high_m=a.high_m, sea_colour=a.sea_colour, land_colour=a.land_colour, tol=a.tol,
            river_px=a.river_px, min_px=a.min_px, gcps=_gcps(_read(), a), units=a.units, bbox=box,
            polygons=a.polygons, ignore=boxes, outline=a.outline, sea_at=seas, gap=a.gap,
            mountain_colour=a.mountain_colour, mountain_box=peaks,
            find_mountains=not a.no_find_mountains, like=like, border_colour=a.border_colour, river_colour=a.river_colour,
            height_colours=a.height_colours, height_bands=a.height_bands, shaded_relief=a.shaded_relief, biome_colours=a.biome_colours)
    except (ValueError, OSError) as e:
        die(str(e))
    if a.json:
        print(json.dumps(r, indent=1))
        return
    print("wrote %s: %d cells, %.0f%% land, %d rivers, %d lakes, %d settlements, %d roads in %.1f s"
          % (r["out"], r["cells"], 100 * r["land_fraction"], r["rivers"], r["lakes"], r["settlements"], r["roads"],
             r["seconds"]))
    print("scale:     %s km across%s" % (format(r["km"], ",.0f"), "" if r["layers"]["scale"] != "filled in" else
                                          " (assumed; --km states the real width)"))
    for how in ("imported", "read from the picture", "stated", "found by example", "found by shape", "computed", "estimated", "estimated from the shading", "filled in", "none"):
        ks = [k for k, v in r["layers"].items() if v == how]
        if ks:
            print("%-10s %s" % (how + ":", ", ".join(ks)))
    f = r["fit"]
    if f["cells"]:
        print("drawn rivers: %d cells; %d gaps bridged, %d carried on to water; bed lowered in %d cells, at most %g m"
              % (f["cells"], f["bridged"], f["extended"], f["lowered"], f["deepest_cut_m"]))
    if r["places_left_out"]:
        print("%d settlements left out (over --max-places, or no dry cell near them)" % r["places_left_out"])
    if r["layers"]["heights"] == "estimated":
        print("note: heights are an estimate from the coast%s, not a reading of the map; relief and climate "
              "follow it" % (", the rivers and the mountain marks" if "mountains" in r["layers"] else
                             " and rivers alone (mark the mountains with --mountain-colour, --mountain-box or GeoJSON)"))
    for n in r["notes"]:
        print("note: " + n)


def cmd_gen(a):
    if a.what in GEO:
        return cmd_gen_geo(a)
    if a.what == "drift":
        return cmd_gen_drift(a)
    if a.what in MORE:
        return cmd_gen_more(a)
    if a.what in ("city", "dungeon", "battle"):
        return cmd_gen_place(a)
    if a.what in SPACE:
        return cmd_gen_space(a)
    g = _gen()
    try:
        if a.what == "world":
            import mpw_survey
            co = None if a.climate_model == 1 else dict(hadley=a.hadley, ferrel=a.ferrel)
            hk = mpw_survey.HOOKS.get(a.hook) or dict(sea=0.0, plates=12, lat_top=60.0, lat_bottom=0.0)
            pick = lambda v, k: hk[k] if v is None else v   # noqa: E731
            r = g.gen_world(a.seed, a.cells, a.out, pick(a.plates, "plates"), a.erosion, pick(a.lat_top, "lat_top"),
                            pick(a.lat_bottom, "lat_bottom"), a.raster, VERSION, style=a.style, pattern=a.pattern,
                            climate_opts=co, sea_shift=hk["sea"], hook=a.hook)
            if a.survey_report is not None:
                r["survey"] = mpw_survey.survey_report(a.out, a.survey_report, a.seed)
        else:
            win = _window(a.window) if a.window else None
            ch = None
            if getattr(a, "chunk", None):
                try:
                    c_, r_ = (int(v) for v in a.chunk.split(","))
                except ValueError:
                    die("--chunk is COL,ROW, e.g. 1,2")
                ch = (c_, r_, a.chunk_km)
            r = g.gen_region(a.parent, win, a.cells, a.out, a.detail, a.raster, VERSION, chunk=ch,
                             upwind=getattr(a, "upwind", None))
            if getattr(a, "prospects", False):
                import mpw_survey
                r["prospects"] = mpw_survey.prospects(a.out)
    except (ValueError, OSError) as e:
        die(str(e))
    if a.json:
        print(json.dumps(r, indent=1))
    else:
        print("wrote %s: %d cells, %d rivers, %d lakes, %d settlements, %d roads, %d names in %.2f s"
              % (r["out"], r["cells"], r["rivers"], r["lakes"], r["settlements"], r["roads"], r["names"],
                 r["times"]["total"]))
        if "survey" in r:
            print("survey: %(surveyed)d of %(land)d land cells, %(wrong)d wrong but certain "
                  "(survey_player.json, survey_gm.json)" % r["survey"])
        if "prospects" in r:
            print("prospects: %d land cells, best %s (prospects.json)" % (r["prospects"]["cells"],
                                                                          r["prospects"]["best"]))


def cmd_zoom(a):
    a.what = "region"
    a.parent = a.dir
    cmd_gen(a)


def cmd_check_range(a):
    P = _places()
    if a.seeds < 2:
        die("--seeds must be at least 2")
    out = a.dir or "range-" + a.range
    try:
        rep = P.dungeon_range(a.range, a.seeds, a.w, a.h)
    except ValueError as e:
        die(str(e))
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, "range.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(rep, f, indent=1)
        f.write("\n")
    with open(os.path.join(out, "range.svg"), "w", encoding="utf-8", newline="\n") as f:
        f.write(P.range_svg(rep))
    if a.json:
        print(json.dumps({k: v for k, v in rep.items() if k != "rows"}, indent=1))
        return
    print("expressive range: gen dungeon --method %s, %d seeds, %dx%d -> %s" % (a.range, a.seeds, a.w, a.h, out))
    for k, m in rep["metrics"].items():
        print("  %-19s min %.3f  mean %.3f  max %.3f" % (k, m["min"], m["mean"], m["max"]))
    for p in rep["pairs"]:
        print("  %s x %s: %d of %d bins used, fullest bin %.1f%%%s, %s TV %.3f"
              % (p["x"], p["y"], p["occupied"], P.RANGE_BINS ** 2, 100 * p["fullest_share"],
                 " DOMINANT" if p["dominant"] else "", rep["stability"], p["stability_tv"]))


def _pathmod():
    _places()
    import mpw_path
    return mpw_path


def _xy(s):
    try:
        return tuple(float(t) for t in s.split(","))
    except (ValueError, AttributeError):
        die("bad coordinate %r: want X,Y" % s)


def cmd_path(a):
    M = _pathmod()
    out = a.out or a.dir
    try:
        G, rc = M.build(a.dir, a.moves, agent=a.agent)
        if a.jps and M.jps_refusal(G):
            die(M.jps_refusal(G))
        if not a.to:
            die("path needs --to")
        goals = [G.node(_xy(t)) for t in a.to]
        if a.field:
            dist, flow = M.field(G, goals)
            rep = M.field_files(a.dir, out, G, goals, dist, flow)
            rep = {k: v for k, v in rep.items() if k != "cells"}
            msg = "field: %d goal(s), %d cells reached, %d unreachable, max %.3f %s -> %s" % (
                len(goals), rep["reachable"], rep["unreachable"], rep["max"], G.units, out)
        else:
            if not a.src or len(goals) != 1:
                die("path needs --from and one --to (or --field)")
            s = G.node(_xy(a.src))
            locked = getattr(G, "locks", 0) and not a.ignore_locks
            extra = None
            if a.jps:
                if locked:
                    die("--jps does not track keys; add --ignore-locks to search with every lock open")
            if locked:
                cost, path, picks, exp = M.lock_search(G, s, goals[0])
                extra = {"locks": G.locks, "keys": [dict(key=p["key"], step=p["step"], cell=G.xy(path[p["step"]]))
                                                    for p in picks] if path else []}
                if cost is None:
                    die("no route: the goal cannot be reached from the start with the keys on the map "
                        "(--ignore-locks opens every lock)", 1)
            else:
                cost, path, exp = (M.jps if a.jps else M.search)(G, s, goals[0] if a.jps else goals)
                if cost is None:
                    die("no route: the goal cannot be reached from the start", 1)
                if getattr(G, "locks", 0):
                    extra = {"locks_open": G.locks}
            if a.jps:
                extra = dict(extra or {}, search="jps")
            if a.agent > 1:
                extra = dict(extra or {}, agent=dict(squares=a.agent, anchor="top-left"))
            rep = M.path_files(a.dir, out, G, s, goals[0], cost, path, exp, extra)
            rep = {k: v for k, v in rep.items() if k != "path"}
            msg = "path: cost %.4f %s, %d steps, %d cells expanded -> %s" % (rep["cost"], G.units, rep["steps"],
                                                                             exp, out)
    except (ValueError, OSError) as e:
        die(str(e))
    print(json.dumps(rep, indent=1) if a.json else msg)


def cmd_travel(a):
    M = _pathmod()
    out = a.out or a.dir
    if _kind(a.dir) not in ("world", "region"):
        die("travel works on world and region recipes")
    G, rc = M.build(a.dir, cost=a.mode)
    s = G.node(_xy(a.src))
    rep = M.travel(a.dir, out, G, s, a.band, G.node(_xy(a.to)) if a.to else None)
    if a.json:
        print(json.dumps({k: v for k, v in rep.items() if k != "cells"}, indent=1))
    else:
        print("travel (%s): %d cells reached, farthest %.2f h, bands of %.1f h: %s -> %s" % (
            a.mode, rep["reachable"], rep["max_hours"], a.band, rep["bands"], out)
            + ("; to goal %s h" % rep["to"]["hours"] if rep.get("to") else ""))


def _pts(G, s):
    return [G.node(_xy(t)) for t in s.split(";") if t.strip()]


def cmd_check_grid(a):
    M = _pathmod()
    if _kind(a.dir) not in ("dungeon", "battle", "deck"):
        die("--chokepoints and --fair work on dungeon, battle and deck recipes")
    G, rc = M.build(a.dir)
    gj = M._load(a.dir, "grid.json") if rc["kind"] != "deck" else {}
    ent = tuple(gj["entrance"]) if gj.get("entrance") else G.nodes[0]
    out = {}
    try:
        if a.chokepoints:
            goal = tuple(gj["goal"]) if gj.get("goal") else None
            rep = M.chokepoints(G, gj.get("rooms", []), ent, goal)
            M.write(a.dir, "chokepoints.json", rep)
            out["chokepoints"] = rep
            if not a.json:
                print("chokepoints: %d cells, %d bridges, %d passable%s%s" % (
                    len(rep["chokepoints"]), rep["bridges"], rep["passable"],
                    ", min cut entrance to goal %s" % rep["min_cut"]["size"] if "min_cut" in rep else "",
                    ", equals brute force: %s" % rep["brute_force_equal"] if "brute_force_equal" in rep else ""))
                for r in sorted(rep["chokepoints"], key=lambda r: -r["cut_off"])[:8]:
                    print("  %s cuts off %d cells%s" % (r["cell"], r["cut_off"],
                                                        ", rooms %s" % r["rooms_cut_off"] if r["rooms_cut_off"] else ""))
        if a.fair:
            if a.starts:
                starts = _pts(G, a.starts)
            else:
                d0, _ = M.dijkstra(G.out, [ent])
                starts = [ent, max(d0, key=lambda n: (d0[n], n))]
            if a.resources:
                res = _pts(G, a.resources)
            else:
                cand = [(int(L["x"]), int(L["y"])) for L in gj.get("lights", [])]
                cand = cand or [(r["x"] + r["w"] // 2, r["y"] + r["h"] // 2) for r in gj.get("rooms", [])]
                res = [c for c in cand if c in G.ok]
            if not res:
                die("--fair needs resources: none found, pass --resources X,Y;X,Y")
            rep = M.fair(G, starts, res)
            M.write(a.dir, "fair.json", rep)
            out["fair"] = rep
            if not a.json:
                print("fair: areas %s (ratio %s), tied %d, unreached %d of %d; resources reached first %s" % (
                    rep["areas"], rep["area_ratio"], rep["tied"], rep["unreached"], rep["passable"],
                    rep["resources_first"]))
    except ValueError as e:
        die(str(e))
    if a.json:
        print(json.dumps(out, indent=1))


def cmd_remake(a):
    """Make a folder again from its recipe, so a map cut from a world follows the world's edits."""
    import shutil
    import tempfile
    d = os.path.abspath(a.dir)
    if not os.path.isfile(os.path.join(d, "recipe.json")):
        die("no recipe.json in " + a.dir)
    with open(os.path.join(d, "recipe.json"), encoding="utf-8") as f:
        rc = json.load(f)
    kind, src = rc.get("kind"), d
    old = {}
    for fn in sorted(os.listdir(d)):
        if os.path.isfile(os.path.join(d, fn)):
            with open(os.path.join(d, fn), "rb") as f:
                old[fn] = f.read()
    up = os.path.dirname(d)
    new = tempfile.mkdtemp(prefix=".remake-", dir=up)       # beside the folder, so paths to the parent stay right
    try:
        if a.parent:
            if not os.path.isfile(os.path.join(a.parent, "recipe.json")):
                die("no recipe.json in " + a.parent)
            ref = os.path.relpath(os.path.abspath(a.parent), d).replace(os.sep, "/")
            if isinstance(rc.get("parent"), dict) and "path" in rc["parent"]:
                rc["parent"]["path"] = ref
            elif rc.get("params", {}).get("parent"):
                rc["params"]["parent"] = ref
            else:
                die("%s was not made from another folder, so it has no parent to change" % a.dir)
            src = tempfile.mkdtemp(prefix=".remake-", dir=up)
            for fn, raw in old.items():
                with open(os.path.join(src, fn), "wb") as f:
                    f.write(raw if fn != "recipe.json" else json.dumps(rc).encode("utf-8"))
        if kind in GEO:
            import mpw_geology as mod
        elif kind in MORE:
            import mpw_more as mod
        else:
            mod = _places() if kind in ("city", "dungeon", "battle") else _space() if kind in SPACE else _gen()
        mod.regenerate(src, new)
        made = [fn for fn in sorted(os.listdir(new)) if os.path.isfile(os.path.join(new, fn))]
        changed = []
        for fn in made:
            with open(os.path.join(new, fn), "rb") as f:
                raw = f.read()
            if raw != old.get(fn):
                changed.append(fn)
                with open(os.path.join(d, fn), "wb") as f:
                    f.write(raw)
    except (ValueError, OSError, KeyError) as e:
        die(str(e))
    finally:
        shutil.rmtree(new, ignore_errors=True)
        if src != d:
            shutil.rmtree(src, ignore_errors=True)
    print("%s: %s" % (a.dir, "made again, %d of %d files changed: %s" % (len(changed), len(made), ", ".join(changed)) if changed
                      else "made again, nothing changed"))
    left = [fn for fn in old if fn not in made]
    if changed and left:
        print("note: not made by the recipe, so still the old ones: " + ", ".join(left))


def cmd_check(a):
    if a.range:
        return cmd_check_range(a)
    if (a.chokepoints or a.fair) and a.dir:
        return cmd_check_grid(a)
    if not a.dir:
        die("check needs a recipe folder (or --range METHOD)")
    g = _gen()
    if not os.path.isfile(os.path.join(a.dir, "recipe.json")):
        die("no recipe.json in " + a.dir)
    if _kind(a.dir) in MORE + GEO:
        import mpw_more
        import mpw_geology
        mod = mpw_geology if _kind(a.dir) in GEO else mpw_more
        bars = mod.check(a.dir, determinism=not a.no_regen)
        bad = 0
        for n, name, ok, detail in bars:
            print("%2d %s %s (%s)" % (n, "PASS" if ok else "FAIL", name, detail))
            bad += not ok
        if bad:
            sys.exit(1)
        return
    if _kind(a.dir) in ("city", "dungeon", "battle"):
        bars = _places().check(a.dir, determinism=not a.no_regen, labels=not a.no_labels)
    elif _kind(a.dir) in SPACE:
        bars = _space().check(a.dir, determinism=not a.no_regen, labels=not a.no_labels)
    else:
        bars = g.check(a.dir, determinism=not a.no_regen)
    if not a.no_labels and _kind(a.dir) not in ("city", "dungeon", "battle") + SPACE:
        r = _render()
        try:
            lb = r.check_labels(a.dir, a.style)
        except ValueError as e:
            die(str(e))
        nxt = max(b[0] for b in bars) + 1
        bars += [(nxt + i, name, ok, detail) for i, (name, ok, detail) in enumerate(lb)]
    if _kind(a.dir) not in ("city", "dungeon", "battle") + SPACE and a.style in _render().STYLES:
        sb = _render().style_bars(a.style)
        nxt = max(b[0] for b in bars) + 1
        bars += [(nxt + i, name, ok, detail) for i, (name, ok, detail) in enumerate(sb)]
    if not a.no_aistyle and _kind(a.dir) not in ("city", "dungeon", "battle") + SPACE:
        # optional: one bar per styled picture with a sidecar in the folder; none there, no bar
        ab = _aistyle().bars(a.dir)
        nxt = max(b[0] for b in bars) + 1
        bars += [(nxt + i, name, ok, detail) for i, (name, ok, detail) in enumerate(ab)]
    period = a.period
    if period is None and a.style in _render().STYLES:
        period = _render().STYLES[a.style].get("period")  # a style may carry its year
    if period is not None:
        r = _render()
        try:
            used = set()
            if _kind(a.dir) not in ("city", "dungeon", "battle") + SPACE:
                with open(os.path.join(a.dir, "recipe.json"), encoding="utf-8") as f:
                    used = r.map_conventions(a.style, json.load(f))
            used |= {u.strip() for u in (a.uses or "").split(",") if u.strip()}
            pb = r.period_lint(used, period, a.period_kind)
        except ValueError as e:
            die(str(e))
        nxt = max(b[0] for b in bars) + 1
        bars += [(nxt + i, name, ok, detail) for i, (name, ok, detail) in enumerate(pb)]
    if a.tmj:
        # harvestwright: asf-map-export https://github.com/0x0funky/agent-sprite-forge/blob/main/skills/generate2dmap/scripts/export_tiled.py tier A 2026-12-02
        import mpw_export
        tb = mpw_export.tiled_bars(a.tmj, a.dir)
        nxt = max(b[0] for b in bars) + 1
        bars += [(nxt + i, name, ok, detail) for i, (name, ok, detail) in enumerate(tb)]
    if a.json:
        print(json.dumps([dict(bar=b[0], name=b[1], ok=b[2], detail=b[3]) for b in bars], indent=1))
    else:
        for num, name, ok, detail in bars:
            print("bar %d %s: %s (%s)" % (num, "SKIP" if ok is None else ("PASS" if ok else "FAIL"), name, detail))
    if any(b[2] is False for b in bars):
        sys.exit(1)


def cmd_grow(a):
    import mpw_grow
    if a.stronghold:
        try:
            plan = mpw_grow.write_stronghold(a.out, a.seed, VERSION, style=a.stronghold, facade_only=a.facade_only)
        except (ValueError, OSError) as e:
            die(str(e))
        g = plan["stronghold"]
        print("wrote %s: %s %s footprint, %d storeys, %d rooms%s"
              % (os.path.join(a.out, "recipe.json"), g["shape"], g["style"], g["storeys"], g["rooms"],
                 " (facade only)" if g["facade_only"] else ""))
        return
    try:
        plan = mpw_grow.write_plan(a.out, a.seed, VERSION, transitions=a.transitions, trick_every=a.trick_every,
                                   lair=a.lair, edge=a.edge)
    except (ValueError, OSError) as e:
        die(str(e))
    g = plan["grow"]
    print("wrote %s: %d areas, %d transitions, %d tricks, empty share %.2f (cap %.2f), goal %s"
          % (os.path.join(a.out, "recipe.json"), len(plan["rooms"]), len(plan["links"]), g["tricks"],
             g["empty_share"], g["empty_cap"], plan["goal"]))


def cmd_lint(a):
    lt = importlib.import_module("mpw_lint")
    extra = [s.strip() for s in (a.landmarks or "").split(",") if s.strip()]
    try:
        res = lt.lint(a.dir, extra)
    except ValueError as e:
        die(str(e))
    if a.json:
        print(json.dumps(res, indent=1))
    else:
        for w in res["warnings"]:
            print("WARN %s: %s" % (w["check"], w["text"]))
        for i in res["info"]:
            print("info: %s" % i)
        for e in res["escape"]:
            if e["exit"] is None:
                print("escape: treasure %s has no path to an exit" % e["treasure"])
            else:
                print("escape: treasure %s to exit %s: %g" % (e["treasure"], e["exit"], e["distance"]))
        print("%d warning(s)" % len(res["warnings"]))
    if a.strict and res["warnings"]:
        sys.exit(1)


def cmd_sky(a):
    sky = importlib.import_module("mpw_sky")
    try:
        stars = sky.read_stars(a.csv)
        centre = tuple(float(v) for v in a.centre.split(",")) if a.centre else None
        svg, desc = sky.render(stars, a.projection, a.orientation, a.epoch, a.mag_limit, centre, a.title)
        bars = sky.check(desc, svg)
        if a.period is not None:
            used = sky.sky_conventions(desc) | {u.strip() for u in (a.uses or "").split(",") if u.strip()}
            bars += _render().period_lint(used, a.period, "sky")
    except ValueError as e:
        die(str(e))
    with open(a.out, "w", encoding="utf-8", newline="\n") as f:
        f.write(svg)
    with open(os.path.splitext(a.out)[0] + ".sky.json", "w", encoding="utf-8", newline="\n") as f:
        json.dump(desc, f, indent=1, sort_keys=True)
    if a.json:
        print(json.dumps(dict(out=a.out, descriptor=desc,
                              bars=[dict(name=n, ok=ok, detail=d) for n, ok, d in bars]), indent=1))
    else:
        print("wrote %s" % a.out)
        for n, ok, d in bars:
            print("%s: %s (%s)" % ("SKIP" if ok is None else ("PASS" if ok else "FAIL"), n, d))
    if any(b[1] is False for b in bars):
        sys.exit(1)


def cmd_names(a):
    _gen()
    import mpw_names
    if a.list:
        for k in sorted(mpw_names.STYLES):
            st = mpw_names.STYLES[k]
            print("%-9s %s (C=%s; V=%s; S=%s)" % (k, st["desc"], st["C"], st["V"], st["S"]))
        return
    try:
        if a.dir:
            g = _gen()
            rc_path = os.path.join(a.dir, "recipe.json")
            if not os.path.isfile(rc_path):
                die("no recipe.json in " + a.dir)
            with open(rc_path, encoding="utf-8") as f:
                rc = json.load(f)
            if rc["kind"] != "world":
                die("names DIR renames a world; a child map takes its parent's language (rename the parent, "
                    "then zoom again)")
            if a.style or a.pattern:
                rc["language"] = mpw_names.make_language(rc["seed"], a.style, a.pattern)
                p = rc["params"]
                if rc.get("edits"):
                    import mpw_edit
                    mpw_edit.rebuild(a.dir, a.dir, rc["language"])
                elif rc.get("import"):
                    import mpw_import
                    mpw_import.rebuild(a.dir, a.dir, rc["language"])
                    if rc.get("drift"):
                        import mpw_drift
                        mpw_drift.tell(a.dir)
                else:
                    g.gen_world(rc["seed"], p["cells"], a.dir, p["plates"], p["erosion_steps"], p["lat_top"],
                            p["lat_bottom"], p["raster_px"], rc["tool_version"], language=rc["language"],
                            climate_opts=p.get("climate"))
            with open(os.path.join(a.dir, "names.json"), encoding="utf-8") as f:
                nj = json.load(f)
            if a.json:
                print(json.dumps(nj, indent=1))
            else:
                print("language: %s" % nj["language"]["style"])
                for e in nj["names"]:
                    print("%-10s %4d  %s" % (e["kind"], e["id"], e["name"]))
            return
        lang, names = mpw_names.sample(a.sample, a.seed, a.style, a.pattern)
    except ValueError as e:
        die(str(e))
    if a.json:
        print(json.dumps(dict(language=lang, names=names), indent=1))
    else:
        print("\n".join(names))


# ---------------------------------------------------------------- render
def _render():
    _gen()
    import mpw_render
    return mpw_render


def _need_recipe(d):
    if not os.path.isfile(os.path.join(d, "recipe.json")):
        die("no recipe.json in " + d)


def cmd_site(a):
    import mpw_site as ST

    def say(out, info):
        print("wrote %s: %s, %d x %d px, %.2f m/px, %d outlines" % (out, info["base"], info["width"],
              info["height"], info["metres_per_px"], info["features"]))
        if "elev_min_ft" in info:
            print("elevation %.0f-%.0f ft, contours every %s ft" % (info["elev_min_ft"], info["elev_max_ft"],
                  info.get("contour_ft", "-")))

    try:
        tags = ST.parse_views(a.views) if a.views else None
        if tags and (a.base or a.contours is not None):
            raise ValueError("--views picks the base and the contours for each sheet; leave out --base and --contours")
        feats = ST.read_geojson(a.geojson)
        bbox = [float(v) for v in a.bbox.split(",")] if a.bbox else None
        if tags:
            done = []
            for tag, svg, info in ST.site_views(feats, tags, bbox, a.width, a.title, a.subtitle, a.imagery,
                                                a.interval, a.cache, outlines=a.outlines):
                info["out"] = ST.view_path(a.out, tag)
                _render().write_out(svg, info["out"])
                done.append(info)
        else:
            svg, info = ST.site_svg(feats, bbox, a.base or "aerial", a.width, a.title, a.subtitle, a.imagery,
                                    a.contours, a.interval, a.cache, outlines=a.outlines)
            _render().write_out(svg, a.out)
    except (ValueError, RuntimeError, OSError, KeyError) as e:
        die(str(e))
    if tags:
        if a.json:
            print(json.dumps({"views": done}, indent=1))
            return
        seen = []
        for info in done:
            say(info["out"], info)
            for w in info["warnings"]:
                if w not in seen:
                    seen.append(w)
        print("credit: " + "; ".join(dict.fromkeys(i["credit"] for i in done)))
        for w in seen:
            print("warning: " + w)
        return
    if a.json:
        print(json.dumps(info, indent=1))
    else:
        say(a.out, info)
        print("credit: " + info["credit"])
        for w in info["warnings"]:
            print("warning: " + w)


def cmd_relief(a):
    import mpw_relief as RL
    try:
        bbox = [float(v) for v in a.bbox.split(",")]
        if len(bbox) != 4:
            raise ValueError("--bbox wants W,S,E,N")
        places = RL.read_places(a.places) if a.places else []
        svg, info = RL.relief_svg(bbox, places, a.look, a.width, a.title, a.cache, contour=a.contour,
                                  exaggerate=a.exaggerate, zoom=a.zoom, sea_level=a.sea_level,
                                  lakes=not a.no_lakes, rivers=a.rivers, ne_scale=a.ne_scale,
                                  coast=a.coast, graticule_deg=a.graticule, frame=a.frame,
                                  subtitle=a.subtitle)
        _render().write_out(svg, a.out)
    except (ValueError, RuntimeError, OSError) as e:
        die(str(e))
    if a.json:
        print(json.dumps(info, indent=1))
    else:
        print("wrote %s: look %s, zoom %d, %d x %d px, %.1f m/px, x%.1f relief, %d labels (%d dropped), %.1f s"
              % (a.out, info["look"], info["zoom"], info["width"], info["height"], info["metres_per_px"],
                 info["exaggeration"], len(info["placed"]), len(info["dropped"]), info["seconds"]))
        print("credit: " + info["credit"])
        if a.rivers:
            print("natural earth: %d rivers, %d lakes, %d coast lines" % (info["rivers"], info["lakes"], info["coast"]))
        for w in info["warnings"]:
            print("warning: " + w)


TEXTURE = ("mountains", "hills", "forest")


def _hexes(a, w, h, per_km, px):
    """(grid, SVG lines, numbers drawn) for --hexes over a w x h sheet.

    per_km: sheet units per km along x and y, or None. px: sheet units per pixel."""
    import mpw_hexes as X
    size, unit = X.parse_size(a.hexes)
    if unit == "px":
        sx = sy = px
    elif per_km is None:
        raise ValueError("the picture has no scale: give its real width with --km, a world file or --gcp, or a size in px")
    else:
        sx, sy = (v * X.UNITS[unit] for v in per_km)
    at = None
    if a.hex_origin:
        at = [float(v) * px for v in a.hex_origin.split(",")]
        if len(at) != 2:
            raise ValueError("--hex-origin wants x,y")
    grid = X.HexGrid(w, h, size, sx, sy, a.hex_point, at)
    lines, named = X.svg(grid, ink=a.ink or "#2b2118", label=X.scale_text(size, unit))
    return grid, lines, named


def _say_hexes(a, grid, named, notes, to=sys.stdout):
    print("hexes: %d numbered, %d columns by %d rows, %s from middle to middle"
          % (len(grid.cells()), grid.cols, grid.rows, a.hexes), file=to)
    if not named:
        print("note: the hexes are too small on the page for numbers; --hex-table lists them", file=to)
    for n in notes:
        print("note: " + n, file=to)


def _picture_hexes(a):
    """Hex grid over a picture: (grid, lines, numbers drawn, table rows, notes)."""
    import mpw_hexes as X
    R = _read()
    img = R.load_image(a.dir)
    f, co, notes, units, per = 1000.0 / img.w, None, [], a.units, None
    if a.gcp:
        fit = R.fit_affine(_gcps(R, a), units or "deg")
        co, units = fit["coefficients"], units or "deg"
        notes.append("georeference from %d control points, rms %.3g m" % (fit["gcps"], fit["rms_m"]))
    elif os.path.isfile(R.world_file_path(a.dir)):
        co = R.read_world_file(R.world_file_path(a.dir))
    if a.km is not None:
        if a.km <= 0:
            raise ValueError("--km wants the real width of the picture in km")
        per = (1000.0 / a.km, 1000.0 / a.km)
    elif co and X.parse_size(a.hexes)[1] != "px":
        per, note = X.picture_scale(co, units, img.w, img.h, lambda *p: geodesic_inverse(*p)["distance_m"])
        per = tuple(v * f for v in per)
        notes += [note] if note else []
    grid, lines, named = _hexes(a, 1000.0, img.h * f, per, f)
    return grid, lines, named, X.picture_rows(grid, f, co), notes


def _recipe_hexes(a, svg):
    """The finished SVG of a world, region or city with a hex grid put under its labels."""
    import mpw_hexes as X
    rc = _gen().load(a.dir, "recipe.json")
    e = rc["extent"]
    w, h = 1000.0, 1000.0 * (e[3] - e[1]) / (e[2] - e[0])
    city = rc["kind"] == "city"             # a city is measured in metres, a world in units of one or more km
    per = w / (e[2] - e[0]) * 1000.0 if city else w / (e[2] - e[0]) / (rc["params"].get("km_per_unit") or 1.0)
    grid, lines, named = _hexes(a, w, h, (per, per), 1.0)
    if a.hex_table:
        if city:
            raise ValueError("--hex-table lists a picture, a world or a region")
        _, m, feats = _render().load(a.dir)
        X.write_table(a.hex_table, X.world_rows(grid, rc, m, feats))
    _say_hexes(a, grid, named, [], sys.stderr if a.json else sys.stdout)
    return X.overlay(svg, lines)


def _render_picture(a, r):
    """Symbols and hexes over a map picture."""
    if a.realms:
        die("--realms goes over a world or a region folder, not a picture")
    import mpw_texture
    hexed = None
    try:
        if a.hexes:
            hexed = _picture_hexes(a)
        boxes = [tuple(float(v) for v in b.split(",")) for b in a.ignore or ()]
        if any(len(b) != 4 for b in boxes):
            raise ValueError("--ignore wants x0,y0,x1,y1 in pixels")
        if a.ink:
            _read().parse_hex(a.ink)
        svg, info = mpw_texture.draw(a.dir, {k: getattr(a, k) for k in TEXTURE}, seed=a.seed, size=a.symbol_size,
                                     ink=a.ink, layer=a.layer, ignore=boxes, cover=a.cover, tol=a.tol, avoid=a.avoid or (), peaks=a.peaks, world=a.symbols_from,
                                     over=hexed[1] if hexed else ())
        r.write_out(svg, a.out, clear=a.layer)
    except (ValueError, RuntimeError, OSError) as e:
        die(str(e))
    info["out"] = a.out
    if hexed:
        info["hexes"] = dict(numbered=len(hexed[0].cells()), columns=hexed[0].cols, rows=hexed[0].rows, size=a.hexes,
                             notes=hexed[4])
        if a.hex_table:
            import mpw_hexes
            mpw_hexes.write_table(a.hex_table, hexed[3])
    if a.json:
        print(json.dumps(info, indent=1))
        return
    if hexed:
        _say_hexes(a, hexed[0], hexed[2], hexed[4])
        if not any(getattr(a, k) for k in TEXTURE + ("symbols_from",)):
            print("wrote %s" % a.out)
            return
    print("wrote %s: %d peaks, %d hills, %d trees%s" % (a.out, info["peaks"], info["hills"], info["trees"],
                                                        " on a clear layer" if a.layer else " over the picture"))
    if not info["peaks"] + info["hills"] + info["trees"]:
        print("note: nothing fitted; --cover draws over ink and water, --symbol-size makes the symbols smaller")


def cmd_render(a):
    r = _render()
    if os.path.isfile(a.dir):
        return _render_picture(a, r)
    if a.realms and _kind(a.dir) not in ("world", "region"):
        die("--realms goes over a world or a region, not a %s" % _kind(a.dir))
    if any(getattr(a, k) for k in TEXTURE + ("symbols_from",)):
        die("--mountains, --hills, --forest and --symbols-from draw over a picture; a recipe folder places its own (--style fantasy)")
    if a.hexes and os.path.isfile(os.path.join(a.dir, "recipe.json")):
        if _kind(a.dir) not in ("world", "region", "city"):
            die("--hexes goes over a picture, a world, a region or a city, not a %s" % _kind(a.dir))
        if a.km or a.gcp:
            die("--km and --gcp are for pictures; a recipe folder knows its own size")
    _need_recipe(a.dir)
    if _kind(a.dir) in SPACE:
        try:
            if a.title:
                print("mpw: --title is not used on %s maps yet; the recipe's name stays" % _kind(a.dir), file=sys.stderr)
            svg = _space().render_svg(a.dir, a.view)
            r.write_out(svg, a.out)
        except (ValueError, RuntimeError, OSError) as e:
            die(str(e))
        print("wrote %s" % a.out)
        return
    if _kind(a.dir) in MORE + GEO:   # these kinds draw one map.svg; render converts it (png, pdf) or copies it
        try:
            with open(os.path.join(a.dir, "map.svg"), encoding="utf-8") as f:
                r.write_out(f.read(), a.out)
        except (ValueError, RuntimeError, OSError) as e:
            die(str(e))
        print("wrote %s" % a.out)
        return
    if _kind(a.dir) in ("city", "dungeon", "battle"):
        try:
            svg = _places().render_svg(a.dir, None if a.style == "topographic" else a.style, a.title)
            if a.hexes:
                svg = _recipe_hexes(a, svg)
            r.write_out(svg, a.out)
        except (ValueError, RuntimeError, OSError) as e:
            die(str(e))
        print("wrote %s" % a.out)
        return
    try:
        svg, info = r.render_svg(a.dir, a.style, a.font, a.title, a.currents, a.grid or 0, a.realms, a.gyres, a.peaks)
        if a.hexes:
            svg = _recipe_hexes(a, svg)
        r.write_out(svg, a.out)
        if a.gazetteer:
            rows = r.gazetteer(a.dir, a.grid or 8)
            with open(a.gazetteer, "w", encoding="utf-8", newline="\n") as f:
                f.write("name,kind,ref\n")
                for nm, kd, ref in rows:
                    f.write('"%s",%s,%s\n' % (nm.replace('"', '""'), kd, ref))
            info["gazetteer"] = len(rows)
    except (ValueError, RuntimeError, OSError) as e:
        die(str(e))
    info.pop("labels")
    info["out"] = a.out
    info["svg_bytes"] = len(svg.encode("utf-8"))
    if a.json:
        print(json.dumps(info, indent=1))
    else:
        print("wrote %s: style %s, %d labels (%d dropped), %d legend entries, %.2f s"
              % (a.out, a.style, info["placed"], len(info["dropped"]), len(info["legend"]), info["times"]["total"]))


def _export():
    _gen()
    import mpw_export
    return mpw_export


EXPORT_OPTS = ("size", "flip", "bits", "tile", "encoding", "csv", "deck", "pps", "exaggeration", "base", "print_mm",
               "flat_sea", "paper", "landscape", "dpi", "bleed", "no_marks", "margin", "fit", "style", "nav", "agent")


def cmd_export(a):
    _need_recipe(a.dir)
    try:
        bars, files = _export().export(a.dir, a.out, a.to, VERSION, **{k: getattr(a, k) for k in EXPORT_OPTS})
    except (ValueError, OSError, KeyError, RuntimeError) as e:
        die(str(e))
    if a.json:
        print(json.dumps(dict(files=files, bars=[dict(name=n, ok=ok, detail=det) for n, ok, det in bars]), indent=1))
    else:
        for name, ok, detail in bars:
            print("%s: %s (%s)" % ("PASS" if ok else "FAIL", name, detail))
        print("wrote %s" % ", ".join(files))
    if any(b[1] is False for b in bars):
        sys.exit(1)


def cmd_label(a):
    r = _render()
    _need_recipe(a.dir)
    try:
        svg, info = r.render_svg(a.dir, a.style, a.font)
    except (ValueError, OSError) as e:
        die(str(e))
    bars = r.label_bars(svg)
    res = dict(placed=[dict(text=x["text"], kind=x["kind"], x=x["x"], y=x["y"], size=x["size"], angle=x["angle"],
                            box=[round(v, 1) for v in x["box"]]) for x in info["labels"]],
               dropped=info["dropped"], bars=[dict(name=n, ok=ok, detail=dt) for n, ok, dt in bars])
    if a.json:
        print(json.dumps(res, indent=1))
    else:
        print("%d labels placed, %d dropped (no free spot)" % (len(res["placed"]), len(res["dropped"])))
        for n, ok, dt in bars:
            print("%s: %s (%s)" % ("SKIP" if ok is None else ("PASS" if ok else "FAIL"), n, dt))
    if any(b[1] is False for b in bars):
        sys.exit(1)


def cmd_legend(a):
    r = _render()
    _need_recipe(a.dir)
    kind = _kind(a.dir)
    if kind == "battle":
        P = _places()
        ents = [dict(kind=k, label=t) for k, t in P.battle_legend(P.load(a.dir, "grid.json"))]
        if a.out and ents:
            _, st = P.pstyle(None, "battle")
            body, box = P.legend_box_svg([(e["kind"], e["label"]) for e in ents], 0, 0, st, 40)
            w, h = box[2] - box[0] + 8, box[3] - box[1] + 8
            svg = "\n".join(['<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="%.1f %.1f %d %d">'
                             % (w, h, box[0] - 4, box[1] - 4, w, h), body, "</svg>", ""])
            try:
                r.write_out(svg, a.out)
            except (ValueError, RuntimeError) as e:
                die(str(e))
        if a.json:
            print(json.dumps(ents, indent=1))
        else:
            for e in ents:
                print("%-6s %s" % (e["kind"], e["label"]))
        return
    if not os.path.exists(os.path.join(a.dir, "mesh.json")):
        die("legend lists symbols on world, region and battle maps; this %s map has no legend" % (kind or "unknown"))
    try:
        st = r.style(a.style)
    except ValueError as e:
        die(str(e))
    rc, m, feats = r.load(a.dir)
    ents = r.legend_entries(feats, m, st, rc)
    if a.out:
        frame = (0, 0, 1, 22 + 15 * len(ents) + 2 * r.MARGIN)
        body, box = r.legend_svg(ents, frame, st)
        w, h = box[2] + r.MARGIN, box[3] + r.MARGIN
        svg = "\n".join(['<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d">'
                         % (w, h, w, h)] + body + ["</svg>", ""])
        try:
            r.write_out(svg, a.out)
        except (ValueError, RuntimeError) as e:
            die(str(e))
    if a.json:
        print(json.dumps(ents, indent=1))
    else:
        for e in ents:
            print("%-6s %s" % (e["kind"], e["label"]))


def cmd_style(a):
    r = _render()
    if a.list or not a.name:
        for k in sorted(r.STYLES):
            print("%-18s %s" % (k, r.STYLES[k]["desc"]))
        return
    try:
        print(json.dumps(r.style(a.name), indent=1))
    except ValueError as e:
        die(str(e))


def _aistyle():
    _render()
    import mpw_aistyle
    return mpw_aistyle


def cmd_aistyle(a):
    ai = _aistyle()
    if a.list:
        for k in sorted(ai.LOOKS):
            print("%-18s over %-18s %s" % (k, ai.LOOKS[k]["base"], ai.LOOKS[k]["desc"]))
        return
    if not a.dir:
        die("aistyle RECIPE --look NAME [--dry-run]; --list shows the looks")
    _need_recipe(a.dir)
    if a.measure:
        try:
            m = ai.measure(a.dir, a.measure)
        except (ValueError, OSError) as e:
            die(str(e))
        ok, detail = ai.judge(m)
        if a.json:
            print(json.dumps(dict(overlap=m, ok=ok, detail=detail), indent=1))
        else:
            print("%s: %s" % ("SKIP" if ok is None else ("PASS" if ok else "FAIL"), detail))
        if ok is False:
            sys.exit(1)
        return
    if not a.look:
        die("aistyle wants --look NAME (%s)" % ", ".join(sorted(ai.LOOKS)))
    try:
        res = ai.run(a.dir, a.look, out=a.out, host=a.host, denoise=a.denoise, seed=a.seed, dry_run=a.dry_run,
                     template=a.workflow, model=a.model, clip=a.clip, vae=a.vae, size=a.size, style=a.style,
                     font=a.font, title=a.title, timeout=a.timeout, do_measure=not a.no_measure,
                     control=a.control, strength=a.strength)
    except (ValueError, RuntimeError, OSError) as e:
        die(str(e))
    if a.json:
        print(json.dumps(res, indent=1))
        return
    if res.get("warning"):
        print("warning: " + res["warning"])
    if res["dry_run"]:
        print("dry run: wrote %s and %s (%dx%d, %s, seed %d, denoise %.2f runs as %.3f); no server contacted"
              % (res["control"], res["workflow"], res["size"][0], res["size"][1], res["look"], res["seed"],
                 res["denoise"], res["denoise_effective"]))
        return
    ov = res["overlap"]
    print("wrote %s (%s, seed %d, denoise %.2f runs as %.3f, %.0f s) and %s"
          % (res["out"], res["look"], res["seed"], res["denoise"], res["denoise_effective"], res["seconds"],
             res["sidecar"]))
    print("%s: %s" % ("SKIP" if ov["ok"] is None else ("PASS" if ov["ok"] else "FAIL"), ov["detail"]))
    if ov["ok"] is False:
        sys.exit(1)


def cmd_serve(a):
    r = _render()
    flat = os.path.isfile(a.dir)
    if flat and (a.edit or a.in_place or not a.out):
        die("a picture is marked for its import: serve PICTURE --out FOLDER, without --edit or --in-place")
    if not flat:
        _need_recipe(a.dir)
    if a.edit and bool(a.out) == a.in_place:
        die("say where the edited world goes: --out FOLDER, or --in-place")
    if a.plates and (flat or a.edit or a.in_place or not a.out):
        die("plates are drawn on a world: serve WORLD --plates --out FOLDER, without --edit or --in-place")
    if not a.edit and not flat and not a.plates and (a.out or a.in_place):
        die("--out and --in-place go with --edit or --plates")
    try:
        if a.edit or flat or a.plates:
            import mpw_draw
            srv = mpw_draw.make_server(a.dir, a.out or a.dir, a.style, a.port, VERSION if a.plates else None)
        else:
            srv = r.make_server(r.render_svg(a.dir, a.style)[0], os.path.basename(os.path.abspath(a.dir)), a.port)
    except (ValueError, OSError) as e:
        die(str(e))
    url = "http://%s:%d/" % srv.server_address[:2]
    print("%s %s (127.0.0.1 only; Ctrl+C stops)" % ("draw on the map at" if a.edit or flat or a.plates else "serving", url), flush=True)
    if a.open:
        import webbrowser
        webbrowser.open(url)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        srv.server_close()


def cmd_sheet(a):
    import tempfile
    r = _render()
    g = _gen()
    _need_recipe(a.dir)
    items = []
    styles = [s.strip() for s in a.styles.split(",")] if a.styles else []
    try:
        seeds = [int(s) for s in a.seeds.split(",")] if a.seeds else []
    except ValueError:
        die("--seeds wants a comma list of integers")
    if not styles and not seeds:
        styles = sorted(r.STYLES)
    tmp = tempfile.mkdtemp(prefix="mpw-sheet-")
    try:
        if seeds:
            with open(os.path.join(a.dir, "recipe.json"), encoding="utf-8") as f:
                rc = json.load(f)
            if rc["kind"] != "world":
                die("--seeds works on a world recipe")
            if rc.get("import"):
                die("--seeds grows new worlds; an imported map has only the land it came with")
            p = rc["params"]
            st = styles[0] if styles else r.DEFAULT_STYLE
            for sd in seeds:
                out = os.path.join(tmp, "s%d" % sd)
                g.gen_world(sd, p["cells"], out, p["plates"], p["erosion_steps"], p["lat_top"], p["lat_bottom"],
                            p["raster_px"], VERSION, climate_opts=p.get("climate"))
                items.append(("seed %d, %s" % (sd, st), r.render_svg(out, st)[0]))
        else:
            for st in styles:
                items.append((st, r.render_svg(a.dir, st)[0]))
        svg = r.sheet_svg(items, a.cols)
        r.write_out(svg, a.out)
    except (ValueError, RuntimeError, OSError) as e:
        die(str(e))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("wrote %s: %d maps" % (a.out, len(items)))


# ---------------------------------------------------------------- main
class _Parser(argparse.ArgumentParser):
    """Python before 3.14 refuses an option value such as -84.4,33.7: anything after a minus had to be a plain number."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._negative_number_matcher = re.compile(r"-\.?\d")


def build_parser():
    p = _Parser(prog="mpw.py", description="mapwright: read, write, measure and project maps")
    p.add_argument("--version", action="version", version=VERSION)
    sub = p.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("doctor", help="check Python, browser and optional extras")
    s.add_argument("--json", action="store_true")
    s.add_argument("--host", help="ComfyUI server to probe for aistyle (default: MAPWRIGHT_COMFYUI; unset = not probed)")
    s.set_defaults(fn=cmd_doctor)

    s = sub.add_parser("explain", help="explain a cartography term (`explain list`)")
    s.add_argument("term")
    s.set_defaults(fn=cmd_explain)

    s = sub.add_parser("inspect", help="what a map file holds")
    s.add_argument("file")
    s.add_argument("--json", action="store_true")
    s.set_defaults(fn=cmd_inspect)

    s = sub.add_parser("convert", help="convert between GeoJSON, GPX and KML (reads SHP, KMZ)")
    s.add_argument("input")
    s.add_argument("output")
    s.set_defaults(fn=cmd_convert)

    s = sub.add_parser("measure", help="geodesic distance, ellipsoid area, map scale")
    ms = s.add_subparsers(dest="what", required=True)
    d = ms.add_parser("distance", help="distance and bearing: LAT1 LON1 LAT2 LON2")
    for n in ("lat1", "lon1", "lat2", "lon2"):
        d.add_argument(n, type=float)
    ar = ms.add_parser("area", help="area of the polygons in a file")
    ar.add_argument("file")
    cp = ms.add_parser("compact", help="shape compactness per polygon: Polsby-Popper, convex-hull ratio, parts")
    cp.add_argument("file")
    cp.add_argument("--planar", action="store_true", help="coordinates are already projected (metres), not lon/lat")
    sc = ms.add_parser("scale", help="1:N conversions")
    sc.add_argument("scale", help="e.g. 1:50000")
    sc.add_argument("--map", help="length on the map, e.g. 2cm")
    sc.add_argument("--ground", help="length on the ground, e.g. 3km")
    for x in (d, ar, cp, sc):
        x.add_argument("--ellipsoid", default="WGS84", choices=sorted(ELLIPSOIDS))
        x.add_argument("--json", action="store_true")
    s.set_defaults(fn=cmd_measure)

    s = sub.add_parser("project", help="move one point, a whole map picture or a vector file between projections")
    s.add_argument("name", nargs="?", help="a projection for one point, or a picture or vector file")
    s.add_argument("x", nargs="?", type=float, help="lon (forward) or x (inverse)")
    s.add_argument("y", nargs="?", type=float, help="lat (forward) or y (inverse)")
    s.add_argument("--inverse", action="store_true")
    s.add_argument("--radius", type=float, help="sphere radius: 1 for a point, 6371008.8 m for a file")
    s.add_argument("--lon0", type=float, default=0.0)
    s.add_argument("--lat0", type=float, default=0.0)
    s.add_argument("--lat1", type=float, help="eqdc: first standard parallel (20)")
    s.add_argument("--lat2", type=float, help="eqdc: second standard parallel (60)")
    s.add_argument("-o", "--out", help="file: where to write the result")
    s.add_argument("--from", dest="source", metavar="PROJ", help="file: its projection, such as equirectangular or "
                   "eqdc:lon0=15,lat0=50,lat1=40,lat2=60 (vector files start as lonlat)")
    s.add_argument("--to", metavar="PROJ", help="file: projection to write; settings left out are chosen and printed")
    s.add_argument("--bounds", metavar="W,S,E,N", help="picture: its edges in degrees (default: the whole world)")
    s.add_argument("--gcp", action="append", metavar="PX,PY,LON,LAT", help="picture: a point of known place; 3 or more")
    s.add_argument("--center", metavar="LON,LAT", help="file: middle of the new map")
    s.add_argument("--back", action="store_true", help="file: undo a run, from the notes beside its output")
    s.add_argument("--sample", choices=("smooth", "nearest"), default="smooth", help="picture: cubic, or the nearest "
                   "pixel (exact both ways)")
    s.add_argument("--width", type=int, help="picture: output width in pixels (default: no source pixel is skipped)")
    s.add_argument("--max-mp", type=float, default=40.0, help="picture: largest output in megapixels (40)")
    s.add_argument("--step", type=float, metavar="DEG", help="vector: add points so no step is longer than this")
    s.add_argument("--list", action="store_true")
    s.add_argument("--json", action="store_true")
    s.set_defaults(fn=cmd_project)

    s = sub.add_parser("read", help="what a map picture shows: size, colour classes, the colours of its legend, text (OCR), georeference from GCPs")
    s.add_argument("image")
    s.add_argument("--gcp", action="append", help="px,py,lon,lat (pixel from top-left corner); 3 or more fit an affine")
    s.add_argument("--units", choices=["deg", "m"], default="deg", help="GCP map units: degrees or metres")
    s.add_argument("--world", action="store_true", help="write a world file beside the image from the GCP fit")
    s.add_argument("--legend", metavar="X0,Y0,X1,Y1", help="pixels around the legend, when it is not found or the picture is a "
                                                             "poor JPEG; the colours of its swatches are listed")
    s.add_argument("--towns", metavar="FILE.csv", help="find the dots of towns and list them for `import`, with a picture of numbered "
                                                       "close-ups beside it to read the names from")
    s.add_argument("--like", action="append", metavar="X,Y[,R]=KIND",
                   help="--towns: find every symbol that looks like the one at this pixel, for towns drawn as rings, squares, houses or "
                        "castles; KIND is capital, city, town, village, forest, hill or mountain; one example for each kind "
                        "(repeat for more); R is its radius, when it is not found without")
    s.add_argument("--ignore", action="append", metavar="X0,Y0,X1,Y1", help="--towns: a box in pixels to skip, such as a legend (repeat for more)")
    s.add_argument("--prompt", action="store_true", help="print the checklist for an agent's own vision to fill in")
    s.add_argument("--answers", help="JSON answers from --prompt to check against the picture")
    s.set_defaults(fn=cmd_read)

    s = sub.add_parser("edit", help="change the ground, the coast or a river of a world folder, then rerun water, climate, "
                                    "towns and roads and say what changed")
    s.add_argument("dir", help="world recipe folder, generated or imported")
    s.add_argument("action", choices=("raise", "lower", "land", "sea", "coast", "river", "undo", "list"),
                   help="raise or lower ground; make land or sea; move a coast; reroute or add a river; take the last edit off; "
                        "list the edits")
    s.add_argument("points", nargs="*", metavar="POINT", help="x,y in map units (0 to 1000, y down), or the name of a place on the map, "
                                                               "or one GeoJSON file drawn over the world's features.geojson; "
                                                               "two or more make a line. undo: how many edits (default 1)")
    s.add_argument("--by", type=float, help="raise, lower: metres at the crest. coast: map units, plus is out to sea, minus is inland")
    s.add_argument("--reach", type=float, help="map units on each side of the points (default: raise and lower 60, coast 80, land and sea 30)")
    s.add_argument("--fill", action="store_true", help="the points are an outline, filled")
    s.add_argument("--lakes", action="store_true", help="raise, lower: let water stand in the hollows this makes")
    s.add_argument("--keep-rivers", action="store_true", help="raise: rivers keep their beds and cut through")
    s.add_argument("--out", help="folder for the edited world")
    s.add_argument("--in-place", action="store_true", help="write over the folder itself (undo still works)")
    s.add_argument("--json", action="store_true")
    s.set_defaults(fn=cmd_edit)

    s = sub.add_parser("remake", help="make a folder again from its recipe, so a region, realm map or plate map follows an edited world")
    s.add_argument("dir", help="recipe folder")
    s.add_argument("--parent", help="make it from this folder instead of the one it came from")
    s.set_defaults(fn=cmd_remake)

    s = sub.add_parser("import", help="turn a map made elsewhere (picture, heightmap, GeoJSON, Azgaar .map or JSON) into a "
                                      "world recipe folder, or a Watabou JSON export into a dungeon or city")
    s.add_argument("inputs", nargs="+", help="the first sets the frame; later ones add layers it lacks")
    s.add_argument("--out", required=True)
    s.add_argument("--seed", type=int, default=1, help="for what is filled in or computed: mesh, names, plates")
    s.add_argument("--cells", type=int, default=16000)
    s.add_argument("--title", help="default: the file name, or the name in the save")
    s.add_argument("--km", type=float, help="real width of the map in km (default: the georeference or the save, else "
                                            "1000 for the longer side)")
    s.add_argument("--lat-top", type=float, help="latitude at the top edge (default: the georeference, else 60)")
    s.add_argument("--lat-bottom", type=float, help="latitude at the bottom edge (default: the georeference, else 0)")
    s.add_argument("--sea-value", type=float, help="heightmap: the grey value at sea level")
    s.add_argument("--high-m", type=float, help="heightmap: metres above the sea of the highest value, or of the highest ground with --shaded-relief (default 3000)")
    s.add_argument("--sea-colour", help="picture: #rrggbb of the sea (default: any blue)")
    s.add_argument("--land-colour", help="picture: #rrggbb of the land; everything else is water")
    s.add_argument("--outline", action="store_true",
                   help="picture: the coast is a drawn line, and sea and land have the same colour, as in ink on paper")
    s.add_argument("--sea-at", action="append", metavar="X,Y",
                   help="with --outline: a pixel in the sea or a lake; name every one (default: what touches the picture's edge)")
    s.add_argument("--gap", type=float, metavar="PX", help="with --outline: close gaps in the coast line up to this wide (default: found)")
    s.add_argument("--tol", type=float, default=40.0, help="RGB distance for the two colours")
    s.add_argument("--river-px", type=float, default=3.0, help="picture: water up to twice this wide is a river")
    s.add_argument("--min-px", type=int, help="picture: drop islands and lakes under this many pixels")
    s.add_argument("--mountain-colour", help="picture: #rrggbb the mountains are drawn in, to estimate heights")
    s.add_argument("--border-colour", help="picture: #rrggbb of the lines between realms, solid or dashed")
    s.add_argument("--river-colour", help="picture: #rrggbb the rivers are drawn in, when they are thin lines or not blue; a closed line is a lake")
    s.add_argument("--shaded-relief", nargs="?", const="nw", choices=("nw", "ne", "sw", "se"),
                   help="picture: estimate heights from its light and shadow; the light comes from the upper left unless you name "
                        "another corner")
    s.add_argument("--height-colours", metavar="#RRGGBB=M,...", help="picture: heights in metres by colour, as in its legend")
    s.add_argument("--biome-colours", metavar="#RRGGBB=BIOME,...", help="picture: biomes by colour, as in its legend")
    s.add_argument("--height-bands", action="store_true", help="each of those colours is a flat band that starts at its height")
    s.add_argument("--no-find-mountains", action="store_true",
                   help="picture: do not look for mountain symbols by their shape")
    s.add_argument("--mountain-box", action="append", metavar="X0,Y0,X1,Y1",
                   help="picture: pixel box that holds mountains (repeatable)")
    s.add_argument("--like", action="append", metavar="X,Y[,R]=KIND",
                   help="picture: point at one drawn tree, and every one like it is found and becomes forest; KIND is forest, hill, "
                        "mountain, or capital, city, town, village (repeat for each symbol); R is its radius, when it is not found without")
    s.add_argument("--ignore", action="append", metavar="X0,Y0,X1,Y1",
                   help="picture: a box in pixels to skip, such as a legend or title (repeat for more)")
    s.add_argument("--pps", type=int, help="Watabou dungeon: pixels per square of map.png (default 70)")
    s.add_argument("--polygons", choices=["land", "water"], default="land", help="GeoJSON: what a plain polygon is")
    s.add_argument("--bbox", help="GeoJSON: W,S,E,N of the map (default: the data plus 5 percent)")
    s.add_argument("--gcp", action="append", help="picture or heightmap: px,py,lon,lat (3 or more)")
    s.add_argument("--units", choices=["deg", "m"], help="units of the georeference (default: read from its size)")
    s.add_argument("--max-places", type=int, default=150, help="most settlements to keep, largest first")
    s.add_argument("--plates", type=int, default=12, help="plates for gen tectonic (from the seed, not the land)")
    s.add_argument("--raster", type=int, default=512, help="heights.png width in pixels")
    s.add_argument("--json", action="store_true")
    s.set_defaults(fn=cmd_import)

    s = sub.add_parser("trace", help="map picture to GeoJSON polygons or centre lines by colour class or colour")
    s.add_argument("image")
    s.add_argument("--class", dest="cls", default="water",
                   choices=["water", "vegetation", "relief", "light", "ink", "grey", "other"])
    s.add_argument("--colour", help="#rrggbb to trace instead of a class")
    s.add_argument("--tol", type=float, default=40.0, help="RGB distance for --colour")
    s.add_argument("--mode", choices=["polygons", "lines"], default="polygons")
    s.add_argument("--epsilon", type=float, default=1.0, help="Douglas-Peucker tolerance, pixels")
    s.add_argument("--min-area", type=float, default=16.0, help="drop rings smaller than this, pixels")
    s.add_argument("--min-length", type=float, default=8.0, help="drop lines shorter than this, pixels")
    s.add_argument("--fill-holes", type=float, default=0.0,
                   help="fill holes smaller than this, pixels (label halos over the sea)")
    s.add_argument("--clean", type=int, default=1, help="3x3 majority filter passes before tracing")
    s.add_argument("--gcp", action="append", help="px,py,lon,lat; output georeferenced by an affine fit")
    s.add_argument("--units", choices=["deg", "m"], default="deg")
    s.add_argument("--world", help="world file to georeference with ('auto' looks beside the image)")
    s.add_argument("-o", "--out", help="write GeoJSON here (default stdout)")
    s.set_defaults(fn=cmd_trace)

    s = sub.add_parser("gen", help="generate a world or a child region as a recipe folder")
    gs = s.add_subparsers(dest="what", required=True)
    w = gs.add_parser("world", help="new world: plates, erosion, rivers, lakes, climate, biomes")
    w.add_argument("--seed", type=int, required=True)
    w.add_argument("--cells", type=int, default=16000)
    w.add_argument("--plates", type=int, help="tectonic plates (default 12, or the --hook preset)")
    w.add_argument("--erosion", type=int, default=15, help="stream-power steps (10-20)")
    w.add_argument("--lat-top", type=float, help="latitude at the north edge (default 60, or the --hook preset)")
    w.add_argument("--lat-bottom", type=float, help="latitude at the south edge (default 0, or the --hook preset)")
    w.add_argument("--hook", choices=("archipelago", "desert", "arctic", "forest", "mountain", "ocean", "steppe",
                                      "swamp"), help="world hook preset: sea level, plate count and latitude band")
    w.add_argument("--survey-report", type=float, metavar="PCT",
                   help="also write survey_player.json (PCT%% of land surveyed, a few wrong readings marked "
                        "certain) and survey_gm.json (the truth)")
    w.add_argument("--hadley", type=float, default=30.0, help="Hadley cell edge, degrees (trade winds inside)")
    w.add_argument("--ferrel", type=float, default=60.0, help="Ferrel cell edge, degrees (westerlies inside)")
    w.add_argument("--climate-model", type=int, choices=(1, 2), default=2,
                   help="2: currents, marine west coasts, continentality, snowline, Koppen; 1: the pre-0.x sweep")
    w.add_argument("--out", required=True)
    w.add_argument("--style", help="name sound pattern (`names --list`); default: picked from the seed")
    w.add_argument("--pattern", help="custom sound pattern 'C=..;V=..;F=..;S=CV CVF;N=2-3'")
    rg = gs.add_parser("region", help="child map of a window of a parent world")
    rg.add_argument("--parent", required=True)
    for x in (rg,):
        x.add_argument("--window", help="x0,y0,x1,y1 in map units of the parent, 0 to 1000 along its longer side, y down; default: the coast-richest quarter tile")
        x.add_argument("--chunk", help="COL,ROW: that chunk of the parent as the window, with its own per-place "
                       "seed so it regenerates alone (instead of --window)")
        x.add_argument("--chunk-km", type=float, default=250.0, help="with --chunk: chunk width in km (default 250)")
        x.add_argument("--cells", type=int, default=16000)
        x.add_argument("--detail", type=float, default=0.03, help="detail noise amplitude (height units)")
        x.add_argument("--upwind", choices=("sea", "land", "parent"),
                       help="what lies upwind of the window edge (default: sea, or the parent's setting)")
        x.add_argument("--out", required=True)
        x.add_argument("--prospects", action="store_true",
                       help="also write prospects.json: per-cell fuel and ore prospects, depleted near settlements")
    for x in (w, rg):
        x.add_argument("--raster", type=int, default=512, help="heights.png width in pixels")
        x.add_argument("--json", action="store_true")
    c = gs.add_parser("city", help="seeded city: streets, blocks, lots, wall and gates, districts, names")
    c.add_argument("--seed", type=int, required=True)
    c.add_argument("--bands", type=int, default=6, help="rings of blocks around the market")
    c.add_argument("--wall", type=int, default=4, help="ring the wall stands on (1..bands-1)")
    c.add_argument("--no-walls", action="store_true")
    c.add_argument("--spokes", type=int, help="gate roads from the market (default 5-7 by seed)")
    c.add_argument("--ring-m", type=float, default=55.0, help="metres between rings")
    c.add_argument("--lot-m2", type=float, default=300.0, help="target lot area inside the wall")
    c.add_argument("--parent", help="world recipe folder: the city takes a settlement's name, coast and river")
    c.add_argument("--settlement", type=int, help="settlement id in the parent (default: the top-scored one)")
    c.add_argument("--sea", type=float, help="direction of the sea in radians (0 east, pi/2 south)")
    c.add_argument("--river", type=float, help="direction a river runs through the city, radians")
    d = gs.add_parser("dungeon", help="seeded dungeon on a square grid: BSP rooms, cellular caves or a cyclic "
                                      "lock-and-key graph; doors, lights, entrance and goal")
    d.add_argument("--seed", type=int, required=True)
    d.add_argument("--method", choices=("bsp", "cave", "cyclic", "blocks"), default="bsp")
    d.add_argument("--deck", action="store_true",
                   help="lay room cards door to door from a seeded shuffled deck (method deck); grid.json deck "
                        "holds the draws, a depth-first walk with a wander check on every re-entry, ending at the start")
    d.add_argument("--fill", type=float, help="cave: share of squares that start as wall (default 0.45)")
    d.add_argument("--passes", type=int, help="cave: smoothing passes (default 5)")
    d.add_argument("--birth", type=int, help="cave: floor turns to wall at this many wall neighbours (default 5)")
    d.add_argument("--survival", type=int, help="cave: wall stays wall at this many wall neighbours (default 4)")
    d.add_argument("--radius", type=int, choices=(1, 2), help="cave: neighbourhood radius, 1 = 8 cells, 2 = 24")
    d.add_argument("--border", type=int, help="cave: solid border in squares (default 1)")
    d.add_argument("--cave-type", choices=("solution", "lava", "sea", "canyon", "crevice", "talus", "glacial"),
                   help="cave: draw this natural cave type's shape and tag its passages (grid.json cave)")
    d.add_argument("--chambers", type=int, help="with --cave-type: open this many round chambers, 0 to 12, spread over "
                                                "the cave (default 5 for solution, lava and sea, else 0)")
    d.add_argument("--rock", help="cave geography: limestone, basalt, sandstone, granite, shale or ice")
    d.add_argument("--above", help="cave geography: what lies above (open, soil, forest, mountain, lake, sea, "
                                   "city, ruins)")
    d.add_argument("--water-table", type=float, help="cave geography: share of the floor below water, 0 to 1")
    d.add_argument("--heat", help="cave geography: cold, temperate, hot or volcanic")
    d.add_argument("--humidity", help="cave geography: dry, damp or wet")
    d.add_argument("--built", action="store_true", help="cave geography: dug, not natural (worked stone)")
    d.add_argument("--branches", type=int, help="cyclic: dead-end side branches, 0 to 8 (treasure, secret doors; "
                                                "never a key). Default none")
    d.add_argument("--corridor", type=int, help="bsp, cyclic, blocks: corridor width in squares, 1 to 3; above 1 the "
                                                "openings are open gaps, so a body of that size reaches every "
                                                "room (cyclic locks and one-way doors become gates across the "
                                                "whole gap). Default 1")
    d.add_argument("--w", type=int, default=48, help="width in squares")
    d.add_argument("--h", type=int, default=36, help="height in squares")
    d.add_argument("--pps", type=int, default=70, help="pixels per square (whole number)")
    b = gs.add_parser("battle", help="gridded battle map (square or hex): ruins, rocks, trees, torches")
    b.add_argument("--seed", type=int, required=True)
    b.add_argument("--grid", choices=("square", "hex"), default="square")
    b.add_argument("--w", type=int, default=30, help="width in squares or hexes")
    b.add_argument("--h", type=int, default=20, help="height in squares or hex rows")
    b.add_argument("--pps", type=int, default=100, help="pixels per square (hex: hex width, even)")
    b.add_argument("--density", choices=("sparse", "normal", "dense"), default="normal",
                   help="share of squares holding a feature: sparse = the pre-0.11 map (about 0.13 square, 0.07 hex), "
                        "normal 0.22, dense 0.32")
    b.add_argument("--biome", choices=("temperate", "boreal", "tundra", "desert", "swamp"),
                   help="ground terrain cut from a seeded noise field into bands, plus the biome's scatter rules "
                        "(count per 10k cells, min spacing, edge margin, avoided terrain); --density then scales counts "
                        "by 0.6, 1 or 1.4")
    b.add_argument("--road", action="store_true", help="square grid: a dirt road two squares wide crosses the map "
                                                     "west to east; trees on it are cleared")
    b.add_argument("--rules", help="JSON file of scatter rules replacing the biome's (a list, or an object with a "
                                   "scatter list); implies --biome temperate when no biome is given")
    sc = gs.add_parser("sector", help="hex subsector or sector: worlds, T5 tab file, connected routes; --real for near stars")
    sc.add_argument("--seed", type=int, default=1)
    sc.add_argument("--size", choices=("subsector", "sector"), default="subsector", help="8x10 or 32x40 hexes")
    sc.add_argument("--density", type=float, default=0.5, help="share of hexes with a world")
    sc.add_argument("--jump", type=float, default=2, help="jump range: hexes, or parsecs with --real")
    sc.add_argument("--real", action="store_true", help="bundled near stars (scripts/data/near-stars.csv) by parallax")
    sc.add_argument("--radius-pc", type=float, default=6.0, help="with --real: stars within this distance")
    sc.add_argument("--systems", action="store_true", help="also write systems/<hex>/ per world from per-place seeds")
    sc.add_argument("--hazards", type=int, help="1-20 hazard zones on empty hexes: prohibited centre, danger ring, "
                                                "warning ring; routes avoid danger and prohibited where they can")
    sy = gs.add_parser("system", help="star, planets on stable orbits, moons; schematic and to-scale diagrams")
    sy.add_argument("--seed", type=int, help="system seed; or use --sector-seed with --hex")
    sy.add_argument("--sector-seed", type=int, help="with --hex: the system at that hex of this sector's seed")
    sy.add_argument("--hex", help="with --sector-seed: four-digit hex such as 0118")
    sy.add_argument("--sector-size", choices=("subsector", "sector"), default="subsector",
                    help="with --sector-seed: the size that sector was made at (its star comes from it)")
    sy.add_argument("--sector-density", type=float, default=0.5,
                    help="with --sector-seed: the density that sector was made at")
    sy.add_argument("--star", choices=("M", "K", "G", "F"))
    sy.add_argument("--planets", type=int)
    sy.add_argument("--lock", choices=("distance", "physics"), default="distance",
                    help="tidal lock: distance rule (default) or the Gladman despin time against system age")
    sy.add_argument("--companion", nargs="?", const="random",
                    help="add a companion star: random, or q,a_au,e; planets stay inside the Holman-Wiegert limit")
    sy.add_argument("--tab", help="with --sector-seed and --hex: T5 tab file whose row pins star class and gas giants")
    pl = gs.add_parser("planet", help="equirectangular sphere texture with no seam or pole pinch")
    pl.add_argument("--seed", type=int, required=True)
    pl.add_argument("--kind", choices=("rocky", "ice", "ocean", "gas", "moon", "locked"), default="rocky")
    pl.add_argument("--width", type=int, default=1024, help="texture width (even, 512+); height is half")
    pl.add_argument("--clouds", action="store_true", help="add a cloud layer (not on gas giants, whose bands are cloud)")
    dk = gs.add_parser("deck", help="ship or station deck plan: rooms, doors, airlock, lifts, all reachable")
    dk.add_argument("--seed", type=int, required=True)
    dk.add_argument("--hull", choices=("ship", "station"), default="ship")
    dk.add_argument("--w", type=int, default=40, help="length in 1.5 m squares")
    dk.add_argument("--h", type=int, default=21, help="beam in 1.5 m squares")
    dk.add_argument("--decks", type=int, default=2)
    dk.add_argument("--pps", type=int, default=16, help="pixels per square in map.svg")
    hc = gs.add_parser("hexcrawl", help="fantasy wilderness hex map: terrain features lettered A-Z, about a third of "
                       "hexes keyed, hazards and top predators per terrain, landmark sight; writes sandbox.json")
    hc.add_argument("--seed", type=int, default=1)
    hc.add_argument("--cols", type=int, default=20, help="hex columns (6-60)")
    hc.add_argument("--rows", type=int, default=16, help="hex rows (6-60)")
    hc.add_argument("--keyed", type=float, default=0.33, help="share of land hexes keyed (0.05-0.9)")
    hc.add_argument("--miles", type=int, default=6, help="miles per hex, printed on the map")
    hc.add_argument("--anchors-only", action="store_true", help="large hexes: key one anchor site per feature "
                    "plus landmarks, marked detail on arrival")
    hc.add_argument("--risk-rings", action="store_true", help="risk tier 0-3 per hex in rings around villages")
    hc.add_argument("--parent", metavar="DIR", help="sub-hex map: the larger map, a hexcrawl, world or region folder")
    hc.add_argument("--hex", metavar="CCRR", help="sub-hex map: number of the parent's hex to detail, such as 0307")
    hc.add_argument("--ratio", type=int, default=6, help="sub-hex map: small hexes across the large one (2-12)")
    hc.add_argument("--hex-size", metavar="SIZE", help="world or region parent: size of its hexes, as in render --hexes")
    hc.add_argument("--hex-point", action="store_true", help="world or region parent: its hexes stand on a point")
    hc.add_argument("--hex-origin", metavar="X,Y", help="world or region parent: as in render --hex-origin")
    for x in (sc, sy, pl, dk, hc):
        x.add_argument("--out", required=True)
        x.add_argument("--json", action="store_true")
    for x in (sc, sy, dk, hc):
        x.add_argument("--name-style", help="name sound pattern (`names --list`)")
    for x in (c, d, b):
        x.add_argument("--out", required=True)
        x.add_argument("--style", choices=("ink-and-parchment", "blueprint", "old-school", "vellum", "battlemat", "fantasy"))
        x.add_argument("--name-style", help="name sound pattern (`names --list`)")
        x.add_argument("--json", action="store_true")
    _more_parsers(gs)
    _drift_parser(gs)
    s.set_defaults(fn=cmd_gen)

    s = sub.add_parser("export", help="recipe to game, tabletop, 3D and print files: engine heightmaps, Tiled maps, "
                                      "Universal VTT, a terrain mesh, a sphere PNG, a T5 file, PDF and PNG at a paper size")
    s.add_argument("dir")
    s.add_argument("-o", "--out", required=True, help="output file; the extension picks the target when --to is absent "
                                                      "(.dd2vtt .tmj .raw .r16 .obj .pdf .tab, .png for a planet or hex map)")
    s.add_argument("--to", choices=("uvtt", "png", "sphere", "t5", "unity", "unreal", "godot", "roblox", "tiled",
                                    "mesh", "print", "nav", "player"),
                   help="player: a dungeon copy for players (-o is a folder): secret doors walled, the floor behind "
                        "them filled, secret and treasure marks dropped")
    s.add_argument("--nav", action="store_true", help="same as --to nav: walkable squares merged into rectangles "
                                                      "with portals, JSON for a game engine (dungeon, square battle)")
    s.add_argument("--agent", type=int, help="nav: body width in squares (default 1); walkable squares are eroded "
                                             "so each rect square is a top-left anchor where the whole body fits")
    s.add_argument("--size", type=int, help="heightmap or mesh samples on a side (unity 2^n+1, unreal 1009 and kin)")
    s.add_argument("--flip", action="store_true", help="unity: write the south row first")
    s.add_argument("--bits", type=int, choices=(8, 16), help="roblox heightmap depth (default 8)")
    s.add_argument("--tile", type=int, help="tiled: tile size in px (default 32)")
    s.add_argument("--encoding", choices=("csv", "base64"), help="tiled: layer data as numbers or base64 + zlib")
    s.add_argument("--csv", action="store_true", help="tiled: also write each tile layer as a .csv")
    s.add_argument("--deck", type=int, help="uvtt: one deck of a deck plan (default every deck)")
    s.add_argument("--pps", type=int, help="uvtt for a deck: pixels per square (default 50 or the recipe's if larger)")
    s.add_argument("--exaggeration", type=float, help="mesh: vertical exaggeration (default 1)")
    s.add_argument("--base", type=float, help="mesh: close it with a base this thick under the lowest point")
    s.add_argument("--print-mm", type=float, help="mesh: a print tile this many mm on its longer side (base 2 mm)")
    s.add_argument("--flat-sea", action="store_true", help="mesh: flatten everything below sea level")
    s.add_argument("--paper", help="print: A0..A5, Letter, Legal, Tabloid or WxH in mm (default A4)")
    s.add_argument("--landscape", action="store_true")
    s.add_argument("--dpi", type=int, help="print: PNG resolution (default 300)")
    s.add_argument("--bleed", type=float, help="print: bleed in mm on every edge, with crop marks")
    s.add_argument("--no-marks", action="store_true", help="print: no crop marks")
    s.add_argument("--margin", type=float, help="print: margin in mm inside the trim (default 10)")
    s.add_argument("--fit", choices=("contain", "cover"), help="print: whole map inside the margin, or map over the bleed")
    s.add_argument("--style", help="print and png: the look to draw")
    s.add_argument("--json", action="store_true")
    s.set_defaults(fn=cmd_export)

    s = sub.add_parser("zoom", help="same as `gen region --parent DIR`")
    s.add_argument("dir")
    s.add_argument("--window")
    s.add_argument("--cells", type=int, default=16000)
    s.add_argument("--detail", type=float, default=0.03)
    s.add_argument("--raster", type=int, default=512)
    s.add_argument("--out", required=True)
    s.add_argument("--json", action="store_true")
    s.set_defaults(fn=cmd_zoom)

    s = sub.add_parser("check", help="run the proof bars on a recipe folder (world, region, city, dungeon, battle, sector, system, planet, deck)")
    s.add_argument("dir", nargs="?", help="recipe folder (with --range: where range.json and range.svg go)")
    s.add_argument("--range", choices=("bsp", "cave", "cyclic", "blocks"), help="expressive range of gen dungeon --method over many seeds")
    s.add_argument("--seeds", type=int, default=500, help="--range: number of seeds (default 500)")
    s.add_argument("--w", type=int, default=48, help="--range: width in squares")
    s.add_argument("--h", type=int, default=36, help="--range: height in squares")
    s.add_argument("--no-regen", action="store_true", help="skip the byte-identical regeneration bar")
    s.add_argument("--no-labels", action="store_true", help="skip the label bars (overlap, edge, OCR)")
    s.add_argument("--style", default="topographic", help="style the label bars render with")
    s.add_argument("--no-aistyle", action="store_true", help="skip the bars on styled pictures (*.aistyle.json) in the folder")
    s.add_argument("--period", type=int, help="period lint: fail every convention on the map younger than YEAR "
                   "(first-use tables, book dates; a style may carry a 'period' year)")
    s.add_argument("--period-kind", choices=("map", "chart", "mappa", "sky"), default="map",
                   help="--period: land map, sea chart, mappa mundi or sky chart (their rules differ)")
    s.add_argument("--uses", help="--period: more conventions the map carries, comma separated (e.g. "
                   "mercator,land-contours,dot-map,greenwich)")
    s.add_argument("--tmj", help="grid recipes: rerun the Tiled bars on this exported .tmj (cells, draw, tile names)")
    s.add_argument("--chokepoints", action="store_true", help="grid recipes: cells whose loss cuts the map, what each "
                   "cuts off, the minimum cut entrance to goal; writes chokepoints.json")
    s.add_argument("--fair", action="store_true", help="grid recipes: per-start distances to resources and "
                   "first-reach areas; writes fair.json")
    s.add_argument("--starts", help="--fair: starts as X,Y;X,Y (default: entrance and the cell farthest from it)")
    s.add_argument("--resources", help="--fair: resources as X,Y;X,Y (default: lights, else room centres)")
    s.add_argument("--json", action="store_true")
    s.set_defaults(fn=cmd_check)

    s = sub.add_parser("lint", help="design warnings on a recipe's optional room plan or sandbox.json: entrances, danger by "
                       "distance, level routes, empty share, terrain, five-room roles, tavern layout, "
                       "landmarks, treasure escape distance")
    s.add_argument("dir", help="recipe folder")
    s.add_argument("--landmarks", help="more landmark names that must be on the map, comma separated")
    s.add_argument("--strict", action="store_true", help="exit 1 when there is any warning")
    s.add_argument("--json", action="store_true")
    s.set_defaults(fn=cmd_lint)

    s = sub.add_parser("grow", help="room plan grown transition-first from one map edge: a transition, then the "
                       "area beyond; a trick on every N-th transition; --lair caps empty areas. Lint reads it")
    s.add_argument("--seed", type=int, required=True)
    s.add_argument("--out", required=True, help="folder for recipe.json (kind plan)")
    s.add_argument("--transitions", type=int, default=8, help="transitions to place, 1 to 60 (default 8)")
    s.add_argument("--trick-every", type=int, default=3, help="every N-th transition carries a trick (default 3)")
    s.add_argument("--lair", action="store_true", help="lair mode: at most 15%% of areas empty")
    s.add_argument("--edge", choices=("north", "south", "east", "west"), default="south")
    s.add_argument("--stronghold", help="instead: a stronghold plan; footprint shape rolled, rooms and storeys from "
                   "this style (tower, hall-keep, shell-keep, courtyard, concentric, manor), day and night shifts, "
                   "break values on doors and windows")
    s.add_argument("--facade-only", action="store_true", help="with --stronghold: outside and gate only")
    s.set_defaults(fn=cmd_grow)

    s = sub.add_parser("path", help="cheapest route (A*) or a Dijkstra field on a dungeon, battle, deck, world or "
                       "region recipe; writes path.json, path.geojson and path.svg (or field.json and field.svg)")
    s.add_argument("dir")
    s.add_argument("--from", dest="src", help="start: X,Y squares or hexes, DECK,X,Y on decks, map km on worlds")
    s.add_argument("--to", action="append", help="goal (repeat for several goals with --field)")
    s.add_argument("--field", action="store_true", help="cost to the nearest goal from every cell, with a flow step")
    s.add_argument("--moves", type=int, choices=(4, 8), default=8, help="square grids: 4- or 8-way moves")
    s.add_argument("--ignore-locks", action="store_true",
                   help="cyclic dungeons: treat every locked door as open (default: fetch each key before its lock)")
    s.add_argument("--jps", action="store_true", help="jump point search on 8-way square grids (same cost as A*)")
    s.add_argument("--agent", type=int, default=1, help="square grids: body width in squares (default 1); "
                   "--from and --to name the body's top-left square, which must have room for the whole body")
    s.add_argument("--out", help="folder for the output files (default: the recipe folder)")
    s.add_argument("--json", action="store_true")
    s.set_defaults(fn=cmd_path)

    s = sub.add_parser("travel", help="travel-time map on a world or region with Tobler's hiking function; "
                       "writes travel.json and travel.svg")
    s.add_argument("dir")
    s.add_argument("--from", dest="src", required=True, help="start in map units X,Y (km, unless an import states a scale)")
    s.add_argument("--to", help="also report the fastest route to X,Y")
    s.add_argument("--mode", choices=("walk", "offpath", "horse"), default="walk")
    s.add_argument("--band", type=float, default=6.0, help="isochrone band width in hours (default 6)")
    s.add_argument("--out", help="folder for the output files (default: the recipe folder)")
    s.add_argument("--json", action="store_true")
    s.set_defaults(fn=cmd_travel)

    s = sub.add_parser("find", help="maps and data for a place, time or subject, each with licence and credit")
    s.add_argument("query", nargs="*")
    s.add_argument("--online", action="store_true", help="also ask Nominatim, Wikimedia Commons and the Library of Congress")
    s.add_argument("--list", action="store_true", help="print the source catalogue")
    s.add_argument("--limit", type=int, default=8)
    s.add_argument("--cache", help="cache folder (default MAPWRIGHT_CACHE or ~/.cache/mapwright)")
    s.add_argument("--json", action="store_true")
    s.set_defaults(fn=cmd_find)

    s = sub.add_parser("fetch", help="download one file politely and cached; writes sources.json and CREDITS.txt")
    s.add_argument("url")
    s.add_argument("-o", "--out", required=True, help="folder the file, sources.json and CREDITS.txt go in")
    s.add_argument("--source", help="catalogue id when the host alone does not say")
    s.add_argument("--name", help="file name to save as")
    s.add_argument("--licence", help="licence, required for a host not in the catalogue")
    s.add_argument("--credit", help="credit line, required for a host not in the catalogue")
    s.add_argument("--max-mb", type=float, default=200, help="size cap; bigger downloads are refused")
    s.add_argument("--cache", help="cache folder (default MAPWRIGHT_CACHE or ~/.cache/mapwright)")
    s.set_defaults(fn=cmd_fetch)

    s = sub.add_parser("names", help="place names from a sound pattern: sample, list styles, or rename a world")
    s.add_argument("dir", nargs="?", help="world recipe folder: print its names, or rename with --style/--pattern")
    s.add_argument("--sample", type=int, default=12, help="how many names to print without a folder")
    s.add_argument("--style", help="built-in style (see --list)")
    s.add_argument("--pattern", help="custom 'C=p t k;V=a i u;F=n;S=CV CVF;N=2-3'")
    s.add_argument("--seed", type=int, default=0)
    s.add_argument("--list", action="store_true", help="list the built-in styles")
    s.add_argument("--json", action="store_true")
    s.set_defaults(fn=cmd_names)

    s = sub.add_parser("sky", help="sky chart from a ra,dec,mag,name CSV (degrees): stereographic or sinusoidal, "
                       "equatorial grid, magnitude legend, the five statements; prints its bars")
    s.add_argument("csv")
    s.add_argument("-o", "--out", default="sky.svg", help="SVG out; the descriptor goes beside it as NAME.sky.json")
    s.add_argument("--projection", choices=("stereographic", "sinusoidal"), default="stereographic")
    s.add_argument("--orientation", choices=("sky", "globe"), default="sky",
                   help="sky: as seen from Earth (east left, north up); globe: mirrored, as on a celestial globe")
    s.add_argument("--epoch", default="J2000", help="epoch of the input coordinates (stated, not converted)")
    s.add_argument("--mag-limit", type=float, default=6.0, help="faintest magnitude drawn")
    s.add_argument("--centre", help="chart centre RA,DEC in degrees (default: middle of the stars)")
    s.add_argument("--title")
    s.add_argument("--period", type=int, help="period lint the chart against YEAR (kind sky)")
    s.add_argument("--uses", help="--period: more conventions, e.g. bayer-letters,iau-boundaries,stick-figures")
    s.add_argument("--json", action="store_true")
    s.set_defaults(fn=cmd_sky)

    s = sub.add_parser("render", help="recipe folder to a print map (.svg, or .png/.pdf via headless Chrome or Edge), "
                                      "or a map picture with drawn mountains, hills and trees")
    s.add_argument("dir", help="recipe folder, or a map picture to draw symbols on")
    for what in TEXTURE:
        s.add_argument("--" + what, action="append", metavar="AREA",
                       help="picture: where to draw %s: a colour #rrggbb, a box x0,y0,x1,y1 in pixels or a GeoJSON "
                            "file of outlines from `trace` (repeatable)" % what)
    s.add_argument("--symbols-from", metavar="DIR", help="picture: take the mountains, hills and forests from the world folder "
                                                         "`import` made of this picture; an area named above beats it")
    s.add_argument("--layer", action="store_true", help="picture: only the symbols, on a clear ground")
    s.add_argument("--symbol-size", type=float, default=1.0, help="picture: symbol size, 0.3 to 5 (default 1)")
    s.add_argument("--ink", help="picture: #rrggbb of the pen (default dark brown)")
    s.add_argument("--ignore", action="append", metavar="X0,Y0,X1,Y1", help="picture: pixel box to keep free of symbols")
    s.add_argument("--avoid", action="append", metavar="#RRGGBB", help="picture: colour of roads or borders to keep free of "
                                                                       "symbols (ink and water always are)")
    s.add_argument("--cover", action="store_true", help="picture: draw over lettering, lines and water too")
    s.add_argument("--tol", type=float, default=40.0, help="picture: RGB distance for a colour")
    s.add_argument("--seed", type=int, default=1, help="picture: another arrangement of the symbols")
    s.add_argument("--hexes", metavar="SIZE", help="numbered hex grid over a picture, world, region or city: distance "
                                                   "between neighbouring middles, such as 10km, 6mi, 500m or 40px")
    s.add_argument("--hex-point", action="store_true", help="hexes stand on a point instead of a flat side")
    s.add_argument("--hex-origin", metavar="X,Y", help="middle of hex 0101, in pixels of the picture or of the 1000 px "
                                                       "wide drawing of a recipe")
    s.add_argument("--hex-table", metavar="FILE", help="also write a CSV of the hexes: middle, and land, height and "
                                                       "places on a world")
    s.add_argument("--km", type=float, help="picture: its real width in km, for --hexes")
    s.add_argument("--gcp", action="append", help="picture: px,py,lon,lat control point, for --hexes (three or more)")
    s.add_argument("--units", choices=["deg", "m"], help="picture: units of the georeference (default: from its size)")
    s.add_argument("-o", "--out", required=True)
    s.add_argument("--title")
    s.add_argument("--view", choices=("schematic", "scale", "log", "texture", "globe"),
                   help="system: schematic (default, log distance axis and data table), scale (top view, orbits to "
                        "scale with an inner-system inset) or log (top view, log radius); planet: texture (default) "
                        "or globe (lit orthographic globe with atmosphere rim)")
    s.add_argument("--realms", metavar="DIR", help="world or region: draw the borders and names of a `gen realms` folder")
    s.add_argument("--currents", action="store_true", help="world or region: draw the ocean currents climate model 2 "
                                                           "applies (warm red, cold blue arrows)")
    s.add_argument("--peaks", metavar="SHAPE[,SHAPE]", help="outline of the mountains in the fantasy style and over a picture: "
                                                             "pointed, notched, twin, rounded, spire (all five in turn by default) or hump")
    s.add_argument("--gyres", action="store_true", help="world: draw ocean currents worked out from the winds and the coast "
                                                        "(gyres, strong western boundary currents); a few seconds")
    s.add_argument("--grid", type=int, help="world or region: letter-number index grid this many columns across")
    s.add_argument("--gazetteer", help="world or region: also write a CSV index (name, kind, grid ref; "
                                       "grid of --grid columns, default 8)")
    s.set_defaults(fn=cmd_render)
    rn = s
    s = sub.add_parser("relief", help="shaded relief map of a real place from open elevation tiles (Terrain Tiles): "
                       "tints, multi-direction hillshade, contours, labels from a CSV, scale bar, credit")
    s.add_argument("--bbox", required=True, help="W,S,E,N in degrees")
    s.add_argument("-o", "--out", required=True)
    s.add_argument("--look", default="relief", help="relief, desert, swiss, contour, antique, night")
    s.add_argument("--places", help="CSV name,lat,lon[,kind]; kind city, town, peak, water or region")
    s.add_argument("--title")
    s.add_argument("--width", type=int, default=2000, help="map width in px (default 2000)")
    s.add_argument("--zoom", type=int, help="tile zoom (default: picked from --width)")
    s.add_argument("--rivers", action=argparse.BooleanOptionalAction, default=True,
                   help="Natural Earth rivers, lakes and coast as vector lines (default on; cached in --cache)")
    s.add_argument("--ne-scale", default="10m", choices=["10m", "50m"], help="Natural Earth scale (default 10m)")
    s.add_argument("--coast", action=argparse.BooleanOptionalAction, default=True,
                   help="thin Natural Earth coastline when --rivers is on (default on)")
    s.add_argument("--graticule", type=float, default=0, help="graticule every DEG degrees (default off)")
    s.add_argument("--frame", action="store_true", help="paper margin, neat line and a title cartouche")
    s.add_argument("--subtitle", help="cartouche subtitle with --frame (default: Shaded relief, Web Mercator)")
    s.add_argument("--contour", type=float, default=0, help="contour step in metres (contour and night looks pick one)")
    s.add_argument("--exaggerate", type=float, help="vertical exaggeration for the hillshade (default: from the relief)")
    s.add_argument("--sea-level", type=float, default=0.0, help="heights at or below this are drawn as water")
    s.add_argument("--no-lakes", action="store_true", help="do not draw dead-flat areas as lakes")
    s.add_argument("--cache", default=".mpw-tiles", help="tile cache folder")
    s.add_argument("--json", action="store_true")
    s.set_defaults(fn=cmd_relief)

    s = sub.add_parser("site", help="site map: parcels or other GeoJSON polygons outlined over an aerial photo "
                       "(--base aerial) or a topographic sheet with contours and elevation key (--base topo); "
                       "--views all writes the aerial, topo and aerial-with-contours sheets in one run")
    s.add_argument("--geojson", required=True, help="Polygon/MultiPolygon features; properties label, role, color")
    s.add_argument("-o", "--out", required=True, help="with --views, the name each sheet's tag is added to: "
                   "lots.png gives lots-aerial.png, lots-topo.png, lots-aerial-contours.png")
    s.add_argument("--base", choices=["aerial", "topo"], help="one sheet: aerial (default) or topo")
    s.add_argument("--views", help="several sheets on one frame from one run: all, or a comma list of "
                   "aerial, topo, aerial-contours")
    s.add_argument("--imagery", default="esri", choices=["esri", "usgs"], help="aerial source (default esri)")
    s.add_argument("--contours", action=argparse.BooleanOptionalAction, default=None,
                   help="contour lines (default on for topo, off for aerial)")
    s.add_argument("--interval", type=float, help="contour interval in feet (default picked from the relief)")
    s.add_argument("--outlines", help='where the outlines came from, for the credit line (default "county parcel GIS")')
    s.add_argument("--bbox", help="W,S,E,N (default: the polygons plus a margin)")
    s.add_argument("--title")
    s.add_argument("--subtitle")
    s.add_argument("--width", type=int, default=1600)
    s.add_argument("--cache", default=".mpw-tiles")
    s.add_argument("--json", action="store_true")
    s.set_defaults(fn=cmd_site)

    s = sub.add_parser("label", help="place labels with collision avoidance and run the label bars")
    s.add_argument("dir")
    s.set_defaults(fn=cmd_label)
    lb = s

    s = sub.add_parser("legend", help="the legend entries for the symbols on this map")
    s.add_argument("dir")
    s.add_argument("-o", "--out", help="write the legend alone (.svg/.png/.pdf)")
    s.set_defaults(fn=cmd_legend)
    lg = s
    for x in (rn, lb, lg):
        x.add_argument("--style", default="topographic", help="named look (`style --list`)")
        x.add_argument("--json", action="store_true")
    for x in (rn, lb):
        x.add_argument("--font", help="TTF whose hmtx widths measure the labels (default: shipped wide table)")

    s = sub.add_parser("style", help="list the named looks or show one")
    s.add_argument("name", nargs="?")
    s.add_argument("--list", action="store_true")
    s.set_defaults(fn=cmd_style)

    s = sub.add_parser("serve", help="pan/zoom page of the rendered map on 127.0.0.1 only, or a page to draw on: changes to a "
                                     "world with --edit, plate boundaries with --plates, or marks on a picture before its import")
    s.add_argument("dir", help="recipe folder, or a picture to mark and import into --out")
    s.add_argument("--edit", action="store_true", help="world: draw ranges, coasts and rivers on the map; each runs as an `edit`")
    s.add_argument("--out", help="folder for the edited or the imported world; the first one stays as it is")
    s.add_argument("--plates", action="store_true", help="world: draw plate boundaries on the map; each change runs `gen tectonic` "
                   "into --out")
    s.add_argument("--in-place", action="store_true", help="--edit: change the folder itself (undo still works)")
    s.add_argument("--open", action="store_true", help="open the page in your browser")
    s.add_argument("--style", default="topographic")
    s.add_argument("--port", type=int, default=8765)
    s.set_defaults(fn=cmd_serve)

    s = sub.add_parser("sheet", help="several styles or seeds side by side in one SVG/PNG/PDF")
    s.add_argument("dir")
    s.add_argument("-o", "--out", required=True)
    s.add_argument("--styles", help="comma list (default: all styles)")
    s.add_argument("--seeds", help="comma list of seeds: regenerate the world per seed (first --styles entry)")
    s.add_argument("--cols", type=int)
    s.set_defaults(fn=cmd_sheet)

    s = sub.add_parser("aistyle", help="optional AI style pass on a ComfyUI server: the unlabelled render is the "
                                       "init image, labels and furniture are set in code after, the coast is measured")
    s.add_argument("dir", nargs="?", help="world or region recipe folder")
    s.add_argument("--look", help="named look (`aistyle --list`)")
    s.add_argument("--list", action="store_true", help="list the looks")
    s.add_argument("--denoise", type=float, help="how far the model may repaint, 0-1 (default 0.45, the "
                                                 "measured ceiling: above it the coast drifts)")
    s.add_argument("--seed", type=int, default=0)
    s.add_argument("--host", help="ComfyUI server URL (default: the MAPWRIGHT_COMFYUI environment variable)")
    s.add_argument("-o", "--out", help=".png, .svg or .pdf (default: RECIPE/aistyle-LOOK.png); the control "
                                       "picture, workflow, raw styled picture and sidecar go beside it")
    s.add_argument("--dry-run", action="store_true", help="write the control PNG and the workflow JSON; contact no server")
    s.add_argument("--measure", metavar="PNG", help="only measure an unlabelled picture of this map against the recipe")
    s.add_argument("--workflow", help="workflow template JSON (default: scripts/data/aistyle-zimage-turbo.json)")
    s.add_argument("--control", choices=("none", "canny", "depth"), default="none",
                   help="ControlNet hint drawn from the geometry: canny (coast lines) or depth (heights); "
                        "uses scripts/data/aistyle-zimage-cnet.json unless --workflow is given (default none)")
    s.add_argument("--strength", type=float, help="ControlNet strength with --control (default 0.9)")
    s.add_argument("--model", help="diffusion model file name on the server (overrides the template)")
    s.add_argument("--clip", help="text encoder file name on the server")
    s.add_argument("--vae", help="VAE file name on the server")
    s.add_argument("--size", type=int, help="long side sent to the model, px (default: the template's, 1024)")
    s.add_argument("--style", help="code style under the look (default: the look's own)")
    s.add_argument("--font", help="TTF whose hmtx widths measure the labels")
    s.add_argument("--title")
    s.add_argument("--timeout", type=float, default=900, help="seconds to wait for the server")
    s.add_argument("--no-measure", action="store_true", help="skip the overlap measurement")
    s.add_argument("--json", action="store_true")
    s.set_defaults(fn=cmd_aistyle)
    return p


def main(argv=None):
    a = build_parser().parse_args(argv)
    if a.cmd == "project" and not a.list and (
            a.name is None or (a.x is None or a.y is None) and not os.path.isfile(a.name)):
        die("project NAME X Y [--inverse], or project FILE -o OUT --from A --to B; --list shows names")
    a.fn(a)


if __name__ == "__main__":
    main()
