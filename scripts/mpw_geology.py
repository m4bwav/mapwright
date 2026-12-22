"""Geologic map types: a bedrock geologic map with strike and dip, faults, a pluton and alluvium, its
cross-section, a stratigraphic column and an isometric block diagram (`gen geology`), and a plate tectonic
map of a generated world (`gen tectonic --parent WORLD`).

Stdlib only. The geology is a model, not a drawing: layers of set thickness are folded, tilted and faulted,
then cut by the land surface, so outcrops follow the rules a field geologist reads (older units below,
V-shaped outcrops where contacts cross valleys, offset contacts at a fault). Colours are the CGMW/USGS
period colours. `block.obj` (vertex colours) is the block as a mesh for a 3D tool such as polywright.
Research and sources: references/geologic-maps.md.
"""
import json
import math
import os
import random
import shutil
import tempfile
import time

KINDS = ("geology", "tectonic")
DATA = dict(geology="geology.json", tectonic="tectonic.json")

# Periods oldest first, with the CGMW (Commission for the Geological Map of the World) colours that USGS
# maps also use, and the age at the base in millions of years (ICS chart 2023/09, rounded).
PERIODS = [("Cambrian", "C", "#7FA056", 539), ("Ordovician", "O", "#009270", 485),
           ("Silurian", "S", "#B3E1B6", 444), ("Devonian", "D", "#CB8C37", 419),
           ("Mississippian", "M", "#678F66", 359), ("Pennsylvanian", "P", "#99C2B5", 323),
           ("Permian", "Pe", "#F04028", 299), ("Triassic", "Tr", "#812B92", 252),
           ("Jurassic", "J", "#34B2C9", 201), ("Cretaceous", "K", "#7FC64E", 145),
           ("Paleogene", "Pg", "#FD9A52", 66), ("Neogene", "N", "#FFE619", 23)]
QUAT = ("Quaternary alluvium", "Qal", "#F9F97F")
PLUTON = ("granite pluton", "gr", "#EF8FA0")
ROCKS = ["sandstone", "shale", "limestone", "siltstone", "conglomerate", "dolomite", "mudstone", "chert"]
PATTERN = dict(sandstone="dots", conglomerate="circles", limestone="bricks", dolomite="bricks",
               shale="dashes", mudstone="dashes", siltstone="dashes", chert="dots")


def _js(o):
    return json.dumps(o, indent=1, sort_keys=True) + "\n"


def _write(out, files):
    os.makedirs(out, exist_ok=True)
    for n, t in files.items():
        with open(os.path.join(out, n), "w", encoding="utf-8", newline="\n") as f:
            f.write(t)


def _load(d, name):
    with open(os.path.join(d, name), encoding="utf-8") as f:
        return json.load(f)


def _done(r, t0):
    r["times"] = dict(total=round(time.time() - t0, 3))
    return r


def _noise(seed):
    import mpw_gen
    return lambda x, y, f, o=4: mpw_gen.fbm(seed, x, y, f, o)


# ---------------------------------------------------------------- the model

def model(seed, nx, ny, cell, units, fold, fault, pluton):
    """Everything the map, section, block and bars read, from the parameters alone."""
    rnd = random.Random(seed)
    n = units
    start = rnd.randint(0, len(PERIODS) - n)
    strat = []
    for k in range(n):
        nm, sym, col, base = PERIODS[start + k]
        rock = ROCKS[rnd.randrange(len(ROCKS))]
        strat.append(dict(id=k, period=nm, symbol=sym + rock[0], colour=col, rock=rock, base_ma=base,
                          thick=round(rnd.uniform(35, 110), 1), pattern=PATTERN[rock]))
    W, H = nx * cell, ny * cell
    st = dict(axis=round(rnd.uniform(0, 180), 2), wave=round(rnd.uniform(0.45, 0.9) * max(W, H), 1),
              amp=round(rnd.uniform(40, 110) if fold else 0.0, 1), plunge=round(rnd.uniform(-0.02, 0.02), 4),
              tilt=round(rnd.uniform(0, 0.035), 4), tilt_dir=round(rnd.uniform(0, 360), 2),
              phase=round(rnd.uniform(0, 2 * math.pi), 4))
    flt = None
    if fault:
        flt = dict(x=round(rnd.uniform(0.3, 0.7) * W, 1), y=round(rnd.uniform(0.3, 0.7) * H, 1),
                   angle=round((st["axis"] + rnd.uniform(50, 130)) % 180, 2), throw=round(rnd.uniform(60, 140), 1))
    plu = None
    if pluton:
        plu = dict(x=round(rnd.uniform(0.2, 0.8) * W, 1), y=round(rnd.uniform(0.2, 0.8) * H, 1),
                   r=round(rnd.uniform(0.07, 0.12) * min(W, H), 1))
    nz = _noise(seed + 101)
    river = dict(y0=rnd.uniform(0.3, 0.7) * H, amp=rnd.uniform(0.05, 0.12) * H, wave=rnd.uniform(0.6, 1.2) * W)
    topo = [[0.0] * nx for _ in range(ny)]
    for j in range(ny):
        for i in range(nx):
            x, y = (i + 0.5) * cell, (j + 0.5) * cell
            ry = river["y0"] + river["amp"] * math.sin(2 * math.pi * x / river["wave"])
            dv = abs(y - ry)
            valley = 120 * (1 - math.exp(-(dv / (0.18 * H)) ** 2))
            topo[j][i] = round(400 + valley + 110 * nz(x, y, 1 / 900.0), 2)
    total = sum(u["thick"] for u in strat)
    zmean = sum(map(sum, topo)) / (nx * ny)
    top0 = zmean + 0.62 * total  # the youngest unit's top: some of it is eroded away

    def structure(x, y):
        a = math.radians(st["axis"])
        across = -x * math.sin(a) + y * math.cos(a)
        along = x * math.cos(a) + y * math.sin(a)
        b = math.radians(st["tilt_dir"])
        s = st["amp"] * math.sin(2 * math.pi * across / st["wave"] + st["phase"]) + st["plunge"] * along
        s -= st["tilt"] * (x * math.sin(b) + y * math.cos(b))
        if flt and _side(flt, x, y) > 0:
            s += flt["throw"]
        return s

    def bottoms(x, y):
        s = structure(x, y)
        out, z = [], top0
        for u in reversed(strat):
            z -= u["thick"]
            out.append(z + s)
        return list(reversed(out))   # bottoms[k] for unit k, oldest first

    def unit_at(x, y, z):
        b = bottoms(x, y)
        for k in range(n - 1, -1, -1):
            if z >= b[k]:
                return k
        return 0

    grid = [[0] * nx for _ in range(ny)]
    for j in range(ny):
        for i in range(nx):
            x, y = (i + 0.5) * cell, (j + 0.5) * cell
            u = unit_at(x, y, topo[j][i])
            if plu and math.hypot(x - plu["x"], y - plu["y"]) < plu["r"] * (1 + 0.18 * nz(x, y, 1 / 300.0, 2)):
                u = n
            ry = river["y0"] + river["amp"] * math.sin(2 * math.pi * x / river["wave"])
            if abs(y - ry) < 0.045 * H + 0.02 * H * nz(x + 77, y, 1 / 400.0, 2):
                u = n + 1
            grid[j][i] = u
    return dict(strat=strat, st=st, fault=flt, pluton=plu, river=river, topo=topo, grid=grid,
                top0=round(top0, 3), structure=structure, bottoms=bottoms, unit_at=unit_at, W=W, H=H)


def _side(f, x, y):
    a = math.radians(f["angle"])
    return (x - f["x"]) * math.sin(a) - (y - f["y"]) * math.cos(a)


def _dip(md, x, y, h=5.0):
    s = md["structure"]
    gx = (s(x + h, y) - s(x - h, y)) / (2 * h)
    gy = (s(x, y + h) - s(x, y - h)) / (2 * h)
    dip = math.degrees(math.atan(math.hypot(gx, gy)))
    # surfaces dip downhill: toward -gradient. y grows south on the map, so north is -y.
    ddir = (math.degrees(math.atan2(-gx, gy)) + 360) % 360
    return round(dip, 1), round((ddir - 90) % 360, 1), round(ddir, 1)


def legend_units(md):
    n = len(md["strat"])
    rows = [dict(u, kind="sedimentary") for u in md["strat"]]
    if md["pluton"]:
        rows.append(dict(id=n, period="intrusive", symbol=PLUTON[1], colour=PLUTON[2], rock="granite",
                         kind="igneous", pattern="crosses"))
    rows.append(dict(id=n + 1, period="Quaternary", symbol=QUAT[1], colour=QUAT[2], rock="alluvium",
                     kind="surficial", pattern="none"))
    return rows


# ---------------------------------------------------------------- 1. geologic map, section, block

def gen_geology(seed, out, w=160, h=120, cell=25.0, units=7, fold=True, fault=True, pluton=True, vex=2.0,
                version="0"):
    t0 = time.time()
    if not (3 <= units <= 10):
        raise ValueError("geology needs --units 3-10")
    if not (40 <= w <= 400 and 30 <= h <= 300):
        raise ValueError("geology needs --w 40-400 and --h 30-300")
    md = model(seed, w, h, cell, units, fold, fault, pluton)
    rnd = random.Random(seed + 9)
    syms = []
    step = max(w, h) // 6
    for j in range(step // 2, h, step):
        for i in range(step // 2, w, step):
            i2 = min(w - 1, i + rnd.randint(-step // 4, step // 4))
            j2 = min(h - 1, j + rnd.randint(-step // 4, step // 4))
            if md["grid"][j2][i2] >= units:
                continue
            x, y = (i2 + 0.5) * cell, (j2 + 0.5) * cell
            if md["fault"] and abs(_side(md["fault"], x, y)) < 3 * cell:
                continue
            dip, strike, ddir = _dip(md, x, y)
            syms.append(dict(i=i2, j=j2, dip=dip, strike=strike, dip_dir=ddir))
    row = h // 2
    sec = _section(md, row, w, cell)
    leg = legend_units(md)
    present = sorted({u for r in md["grid"] for u in r})
    data = dict(w=w, h=h, cell=cell, strat=md["strat"], legend=[u for u in leg if u["id"] in present],
                structure=md["st"], fault=md["fault"], pluton=md["pluton"], grid=md["grid"],
                topo=md["topo"], strike_dip=syms, section=dict(row=row, columns=sec), vex=vex, top0=md["top0"])
    params = dict(w=w, h=h, cell=cell, units=units, fold=fold, fault=fault, pluton=pluton, vex=vex)
    rc = dict(kind="geology", seed=seed, params=params, tool="mapwright", tool_version=version,
              generator="mpw_geology.geology")
    _write(out, {"recipe.json": _js(rc), "geology.json": _js(data), "map.svg": _geo_svg(data),
                 "section.svg": _section_svg(data, standalone=True), "block.svg": _block_svg(data),
                 "block.obj": _block_obj(data)})
    return _done(dict(out=out, units=len(data["legend"]), strike_dip=len(syms), fault=bool(md["fault"]),
                      pluton=bool(md["pluton"])), t0)


def _section(md, row, w, cell):
    y = (row + 0.5) * cell
    n = len(md["strat"])
    floor = min(map(min, md["topo"])) - 0.45 * sum(u["thick"] for u in md["strat"])
    cols = []
    for i in range(w):
        x = (i + 0.5) * cell
        z = md["topo"][row][i]
        b = md["bottoms"](x, y)
        segs, top = [], z
        top_unit = md["grid"][row][i]
        if top_unit == n + 1:   # alluvium: a thin skin over the bedrock
            segs.append([n + 1, round(top, 2), round(top - 8, 2)])
            top -= 8
        plu = md["pluton"]
        if plu and top_unit == n:
            segs.append([n, round(top, 2), round(floor, 2)])
        else:
            for k in range(n - 1, -1, -1):
                bot = max(b[k] if k else floor, floor)
                if bot < top:
                    segs.append([k, round(top, 2), round(bot, 2)])
                    top = bot
                if top <= floor:
                    break
        cols.append(segs)
    return cols


def _pattern_defs():
    return ('<defs><pattern id="p-dots" width="6" height="6" patternUnits="userSpaceOnUse">'
            '<circle cx="3" cy="3" r="0.7" fill="#0005"/></pattern>'
            '<pattern id="p-circles" width="9" height="9" patternUnits="userSpaceOnUse">'
            '<circle cx="4.5" cy="4.5" r="2" fill="none" stroke="#0005" stroke-width="0.6"/></pattern>'
            '<pattern id="p-bricks" width="12" height="6" patternUnits="userSpaceOnUse">'
            '<path d="M0 0H12M0 3H12M3 0V3M9 3V6" stroke="#0004" stroke-width="0.6"/></pattern>'
            '<pattern id="p-dashes" width="10" height="5" patternUnits="userSpaceOnUse">'
            '<path d="M1 2.5H6" stroke="#0005" stroke-width="0.7"/></pattern>'
            '<pattern id="p-crosses" width="8" height="8" patternUnits="userSpaceOnUse">'
            '<path d="M2 4H6M4 2V6" stroke="#0006" stroke-width="0.7"/></pattern></defs>')


def _cols(d):
    c = {u["id"]: dict(u, kind="sedimentary") for u in d["strat"]}
    c.update({u["id"]: u for u in d["legend"]})
    return c


def _map_body(d, s, ox, oy):
    U = _cols(d)
    out = []
    for j, r in enumerate(d["grid"]):
        i = 0
        while i < len(r):
            k = i
            while k + 1 < len(r) and r[k + 1] == r[i]:
                k += 1
            u = U[r[i]]
            out.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="%s"/>'
                       % (ox + i * s, oy + j * s, (k - i + 1) * s + 0.3, s + 0.3, u["colour"]))
            if u["pattern"] != "none":
                out.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="url(#p-%s)"/>'
                           % (ox + i * s, oy + j * s, (k - i + 1) * s + 0.3, s + 0.3, u["pattern"]))
            i = k + 1
    g, segs = d["grid"], []
    for j in range(d["h"]):
        for i in range(d["w"]):
            if i + 1 < d["w"] and g[j][i] != g[j][i + 1]:
                segs.append("M%.1f %.1fv%.1f" % (ox + (i + 1) * s, oy + j * s, s))
            if j + 1 < d["h"] and g[j][i] != g[j + 1][i]:
                segs.append("M%.1f %.1fh%.1f" % (ox + i * s, oy + (j + 1) * s, s))
    out.append('<path d="%s" stroke="#222" stroke-width="0.6" fill="none"/>' % "".join(segs))
    f = d["fault"]
    if f:
        a = math.radians(f["angle"])
        L = 2 * (d["w"] + d["h"]) * d["cell"]
        x1, y1 = f["x"] - L * math.cos(a), f["y"] - L * math.sin(a)
        x2, y2 = f["x"] + L * math.cos(a), f["y"] + L * math.sin(a)
        k = s / d["cell"]
        out.append('<clipPath id="mapclip"><rect x="%.1f" y="%.1f" width="%.1f" height="%.1f"/></clipPath>'
                   % (ox, oy, d["w"] * s, d["h"] * s))
        out.append('<g clip-path="url(#mapclip)"><line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="#000" '
                   'stroke-width="2.6"/>' % (ox + x1 * k, oy + y1 * k, ox + x2 * k, oy + y2 * k))
        # U and D on the up-thrown and down-thrown sides
        nxn, nyn = math.sin(a), -math.cos(a)
        cx, cy = ox + f["x"] * k, oy + f["y"] * k
        out.append('<text x="%.1f" y="%.1f" font-size="13" font-weight="bold" font-family="sans-serif">U</text>'
                   '<text x="%.1f" y="%.1f" font-size="13" font-weight="bold" font-family="sans-serif">D</text></g>'
                   % (cx + 12 * nxn, cy + 12 * nyn, cx - 20 * nxn, cy - 20 * nyn))
    for sd in d["strike_dip"]:
        cx, cy = ox + (sd["i"] + 0.5) * s, oy + (sd["j"] + 0.5) * s
        a = math.radians(sd["strike"])
        dx, dy = math.sin(a) * 9, -math.cos(a) * 9
        b = math.radians(sd["dip_dir"])
        tx, ty = math.sin(b) * 5, -math.cos(b) * 5
        out.append('<path d="M%.1f %.1fL%.1f %.1fM%.1f %.1fl%.1f %.1f" stroke="#000" stroke-width="1.6"/>'
                   '<text x="%.1f" y="%.1f" font-size="10" font-family="sans-serif">%d</text>'
                   % (cx - dx, cy - dy, cx + dx, cy + dy, cx, cy, tx, ty, cx + tx * 2.2 + 2, cy + ty * 2.2 + 3,
                      round(sd["dip"])))
    r = d["section"]["row"]
    y = oy + (r + 0.5) * s
    out.append('<path d="M%.1f %.1fH%.1f" stroke="#c00" stroke-width="1.4" stroke-dasharray="6 3"/>'
               '<text x="%.1f" y="%.1f" font-size="13" fill="#c00" font-family="sans-serif">A</text>'
               '<text x="%.1f" y="%.1f" font-size="13" fill="#c00" font-family="sans-serif">A\'</text>'
               % (ox, y, ox + d["w"] * s, ox + 3, y - 4, ox + d["w"] * s - 14, y - 4))
    return out


def _section_body(d, ox, oy, width):
    U = _cols(d)
    cols = d["section"]["columns"]
    s = width / len(cols)
    zs = [z for c in cols for seg in c for z in seg[1:]]
    ztop, zbot = max(zs), min(zs)
    k = s / d["cell"] * d["vex"]
    out = []
    for i, c in enumerate(cols):
        for u, a, b in c:
            out.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="%s"/>'
                       % (ox + i * s, oy + (ztop - a) * k, s + 0.3, (a - b) * k + 0.3, U[u]["colour"]))
    surf = " ".join("%.1f,%.1f" % (ox + (i + 0.5) * s, oy + (ztop - c[0][1]) * k) for i, c in enumerate(cols))
    out.append('<polyline points="%s" fill="none" stroke="#000" stroke-width="1.2"/>' % surf)
    hgt = (ztop - zbot) * k
    out.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="none" stroke="#000"/>'
               % (ox, oy - 4, width, hgt + 4))
    out.append('<text x="%.1f" y="%.1f" font-size="12" fill="#c00" font-family="sans-serif">A</text>'
               '<text x="%.1f" y="%.1f" font-size="12" fill="#c00" font-family="sans-serif">A\'</text>'
               '<text x="%.1f" y="%.1f" font-size="10" text-anchor="end" font-family="sans-serif">'
               'vertical exaggeration %gx</text>'
               % (ox, oy - 8, ox + width - 12, oy - 8, ox + width, oy + hgt + 14, d["vex"]))
    return out, hgt


def _section_svg(d, standalone=False):
    width = 800
    body, hgt = _section_body(d, 20, 30, width)
    return _svg(width + 40, hgt + 60, _pattern_defs() + "\n".join(body), "geologic cross-section A-A'")


def _svg(w, h, body, title):
    return ('<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d">\n'
            '<title>%s</title>\n<rect width="%d" height="%d" fill="#fbf8f0"/>\n%s\n</svg>\n'
            % (w, h, w, h, title, w, h, body))


def _column_body(d, ox, oy):
    out = ['<text x="%d" y="%d" font-size="14" font-weight="bold" font-family="serif">Explanation</text>'
           % (ox, oy)]
    y = oy + 14
    for u in reversed(d["legend"]):
        hh = 26 if u["kind"] != "sedimentary" else max(18, u["thick"] * 0.35)
        out.append('<rect x="%d" y="%.1f" width="34" height="%.1f" fill="%s" stroke="#222" stroke-width="0.6"/>'
                   % (ox, y, hh, u["colour"]))
        if u["pattern"] != "none":
            out.append('<rect x="%d" y="%.1f" width="34" height="%.1f" fill="url(#p-%s)"/>'
                       % (ox, y, hh, u["pattern"]))
        label = "%s  %s %s" % (u["symbol"], u["period"], u["rock"])
        extra = "%g m" % u["thick"] if u["kind"] == "sedimentary" else u["kind"]
        out.append('<text x="%d" y="%.1f" font-size="11" font-family="serif">%s</text>'
                   '<text x="%d" y="%.1f" font-size="9" fill="#555" font-family="serif">%s</text>'
                   % (ox + 42, y + hh / 2, label, ox + 42, y + hh / 2 + 11, extra))
        y += hh + 4
    y += 10
    out.append('<path d="M%d %.1fh18M%d %.1fv-6" stroke="#000" stroke-width="1.6"/>'
               '<text x="%d" y="%.1f" font-size="11" font-family="serif">strike and dip</text>'
               % (ox + 8, y, ox + 17, y, ox + 42, y + 4))
    y += 18
    out.append('<path d="M%d %.1fh26" stroke="#000" stroke-width="2.6"/>'
               '<text x="%d" y="%.1f" font-size="11" font-family="serif">fault, U up D down</text>'
               % (ox + 4, y, ox + 42, y + 4))
    y += 18
    out.append('<path d="M%d %.1fh26" stroke="#c00" stroke-width="1.4" stroke-dasharray="6 3"/>'
               '<text x="%d" y="%.1f" font-size="11" font-family="serif">line of section</text>'
               % (ox + 4, y, ox + 42, y + 4))
    return out, y


def _geo_svg(d):
    s = min(800.0 / d["w"], 600.0 / d["h"])
    mw, mh = d["w"] * s, d["h"] * s
    body = [_pattern_defs()]
    body.append('<text x="20" y="28" font-size="20" font-family="serif" font-weight="bold">Geologic map</text>')
    body += _map_body(d, s, 20, 44)
    body.append('<rect x="20" y="44" width="%.1f" height="%.1f" fill="none" stroke="#000" stroke-width="1.2"/>'
                % (mw, mh))
    km = d["cell"] * d["w"] / 1000.0
    bar = 1.0 if km > 2 else 0.5
    px = bar * 1000 / d["cell"] * s
    body.append('<path d="M20 %.1fh%.1f" stroke="#000" stroke-width="3"/><text x="%.1f" y="%.1f" font-size="11" '
                'font-family="sans-serif">%g km</text><path d="M%.1f %.1fl6 14h-12z" fill="#000"/>'
                '<text x="%.1f" y="%.1f" font-size="11" text-anchor="middle" font-family="sans-serif">N</text>'
                % (44 + mh + 18, px, 26 + px, 44 + mh + 22, bar, mw - 10, 60, mw - 10, 88))
    sec, hgt = _section_body(d, 20, 44 + mh + 60, mw)
    body += sec
    col, cy = _column_body(d, int(mw + 50), 60)
    body += col
    H = max(44 + mh + 60 + hgt + 30, cy + 20)
    return _svg(int(mw + 330), int(H), "\n".join(body), "geologic map, section and explanation")


def _iso(x, y, z, k, zk):
    return (x - y) * 0.866 * k, (x + y) * 0.5 * k - z * zk


def _block_svg(d, step=2):
    U = _cols(d)
    w, h, cell = d["w"], d["h"], d["cell"]
    k = 520.0 / (w + h) / 0.866
    zk = k / cell * d["vex"]
    cols = d["section"]["columns"]
    zs = [z for c in cols for seg in c for z in seg[1:]]
    zbot = min(zs)
    T = d["topo"]
    items = []
    for j in range(0, h - step, step):
        for i in range(0, w - step, step):
            pts = [(i, j), (i + step, j), (i + step, j + step), (i, j + step)]
            q = [_iso(a, b, T[min(b, h - 1)][min(a, w - 1)], k, zk) for a, b in pts]
            zl = T[j][min(i + step, w - 1)] - T[min(j + step, h - 1)][i]
            shade = max(-0.25, min(0.25, zl / 60.0))
            items.append((i + j, q, U[d["grid"][j][i]]["colour"], shade))
    body = []
    xs = [p[0] for it in items for p in it[1]]
    ys = [p[1] for it in items for p in it[1]]
    ox, oy = 30 - min(xs), 30 - min(ys)
    items.sort(key=lambda t: t[0])
    for _, q, col, sh in items:
        body.append('<path d="M%s Z" fill="%s" stroke="%s" stroke-width="0.4"/>'
                    % (" L".join("%.1f %.1f" % (x + ox, y + oy) for x, y in q), _shade(col, sh), _shade(col, sh)))
    # front faces: the south edge (j = h-1) and the east edge (i = w-1), coloured by unit with depth
    md = _rebuild(d)
    for face in ("south", "east"):
        n = w if face == "south" else h
        for t in range(0, n - step, step):
            i, j = (t, h - 1) if face == "south" else (w - 1, t)
            i2, j2 = (t + step, h - 1) if face == "south" else (w - 1, t + step)
            x, y = (i + 0.5) * cell, (j + 0.5) * cell
            b = md["bottoms"](x, y)
            top = T[j][i]
            levels = [(top, None)]
            for u in range(len(d["strat"]) - 1, -1, -1):
                bot = max(b[u] if u else zbot, zbot)
                if bot < top:
                    levels.append((bot, u))
                    top = bot
            prev = T[j][i]
            prev2 = T[j2][i2]
            for z, u in levels[1:]:
                p = [_iso(i, j if face == "east" else h, prev, k, zk), _iso(i2, j2 if face == "east" else h, prev2, k, zk),
                     _iso(i2, j2 if face == "east" else h, z, k, zk), _iso(i, j if face == "east" else h, z, k, zk)]
                if face == "east":
                    p = [_iso(w, j, prev, k, zk), _iso(w, j2, prev2, k, zk), _iso(w, j2, z, k, zk), _iso(w, j, z, k, zk)]
                col = _shade(U[u]["colour"], -0.12 if face == "south" else -0.22)
                body.append('<path d="M%s Z" fill="%s" stroke="%s" stroke-width="0.4"/>'
                            % (" L".join("%.1f %.1f" % (x_ + ox, y_ + oy) for x_, y_ in p), col, col))
                prev = prev2 = z
    W = int(max(xs) - min(xs) + 60)
    Hh = int(max(ys) - min(ys) + 60 + (T[0][0] - zbot) * zk)
    return _svg(W, Hh, "\n".join(body), "geologic block diagram")


def _shade(col, f):
    r, g, b = (int(col[i:i + 2], 16) for i in (1, 3, 5))
    if f >= 0:
        r, g, b = (int(v + (255 - v) * f) for v in (r, g, b))
    else:
        r, g, b = (int(v * (1 + f)) for v in (r, g, b))
    return "#%02x%02x%02x" % (r, g, b)


def _rebuild(d):
    st = d["structure"]
    md = dict(strat=d["strat"], fault=d["fault"])
    flt = d["fault"]

    def structure(x, y):
        a = math.radians(st["axis"])
        across = -x * math.sin(a) + y * math.cos(a)
        along = x * math.cos(a) + y * math.sin(a)
        b = math.radians(st["tilt_dir"])
        s = st["amp"] * math.sin(2 * math.pi * across / st["wave"] + st["phase"]) + st["plunge"] * along
        s -= st["tilt"] * (x * math.sin(b) + y * math.cos(b))
        if flt and _side(flt, x, y) > 0:
            s += flt["throw"]
        return s

    def bottoms(x, y):
        s = structure(x, y)
        out, z = [], d["top0"]
        for u in reversed(d["strat"]):
            z -= u["thick"]
            out.append(z + s)
        return list(reversed(out))
    md["structure"], md["bottoms"] = structure, bottoms
    return md


def _block_obj(d, step=2):
    """The block as a mesh: top surface plus four walls and a floor, vertex colours by unit (x east, y up,
    z south, metres; vertical exaggeration applied). Blender's OBJ importer reads the colours."""
    U = _cols(d)
    w, h, cell, T = d["w"], d["h"], d["cell"], d["topo"]
    zbot = min(z for c in d["section"]["columns"] for seg in c for z in seg[1:])
    ve = d["vex"]
    ii = list(range(0, w, step))
    jj = list(range(0, h, step))
    lines = ["# mapwright geologic block, metres, vertical exaggeration %g" % ve]

    def rgb(c):
        return " ".join("%.3f" % (int(c[i:i + 2], 16) / 255) for i in (1, 3, 5))
    idx = {}
    for b, j in enumerate(jj):
        for a, i in enumerate(ii):
            idx[a, b] = len(idx) + 1
            lines.append("v %.1f %.2f %.1f %s" % (i * cell, (T[j][i] - zbot) * ve, j * cell,
                                                  rgb(U[d["grid"][j][i]]["colour"])))
    base = {}
    for (a, b), v in list(idx.items()):
        if a in (0, len(ii) - 1) or b in (0, len(jj) - 1):
            base[a, b] = len(idx) + len(base) + 1
            lines.append("v %.1f 0 %.1f 0.3 0.3 0.3" % (ii[a] * cell, jj[b] * cell))
    for b in range(len(jj) - 1):
        for a in range(len(ii) - 1):
            lines.append("f %d %d %d %d" % (idx[a, b], idx[a, b + 1], idx[a + 1, b + 1], idx[a + 1, b]))
    ring = ([(a, 0) for a in range(len(ii))] + [(len(ii) - 1, b) for b in range(1, len(jj))]
            + [(a, len(jj) - 1) for a in range(len(ii) - 2, -1, -1)] + [(0, b) for b in range(len(jj) - 2, 0, -1)])
    for t in range(len(ring)):
        p, q = ring[t], ring[(t + 1) % len(ring)]
        lines.append("f %d %d %d %d" % (idx[p], idx[q], base[q], base[p]))
    lines.append("f " + " ".join(str(base[p]) for p in reversed(ring)))
    return "\n".join(lines) + "\n"


def _geology_bars(d):
    rows = []
    ids = {u["id"] for u in d["legend"]}
    present = {u for r in d["grid"] for u in r}
    rows.append(("every map cell is one legend unit, every legend unit is on the map", present == ids,
                 "%d units" % len(ids)))
    sed = [u for u in d["legend"] if u["kind"] == "sedimentary"]
    ages = [u["base_ma"] for u in d["strat"]]
    colours = {p[0]: p[2] for p in PERIODS}
    ok = all(a > b for a, b in zip(ages, ages[1:])) and all(u["colour"] == colours[u["period"]] for u in sed)
    rows.append(("units in age order, each in its period's CGMW colour", ok, "%d sedimentary" % len(sed)))
    bad = 0
    n = len(d["strat"])
    for c in d["section"]["columns"]:
        sedc = [u for u, _, _ in c if u < n]
        bad += any(a <= b for a, b in zip(sedc, sedc[1:]))
        bad += any(top <= bot for _, top, bot in c)
        bad += any(abs(c[k][2] - c[k + 1][1]) > 1e-6 for k in range(len(c) - 1))
    rows.append(("superposition: younger over older, no gaps or overlaps down every section column", bad == 0,
                 "%d bad of %d columns" % (bad, len(d["section"]["columns"]))))
    r = d["section"]["row"]
    top_ok = sum(1 for i, c in enumerate(d["section"]["columns"]) if c[0][0] == d["grid"][r][i])
    rows.append(("section's top unit matches the map along A-A'", top_ok == d["w"], "%d of %d" % (top_ok, d["w"])))
    md = _rebuild(d)
    worst = 0.0
    for sd in d["strike_dip"]:
        dip, strike, ddir = _dip(md, (sd["i"] + 0.5) * d["cell"], (sd["j"] + 0.5) * d["cell"])
        worst = max(worst, abs(dip - sd["dip"]), min(abs(strike - sd["strike"]), 360 - abs(strike - sd["strike"])))
        worst = max(worst, abs(((sd["dip_dir"] - sd["strike"]) % 360) - 90))
    rows.append(("strike and dip match the folded surface within 0.5 deg, dip 90 deg right of strike",
                 worst <= 0.5 and len(d["strike_dip"]) >= 3, "%d symbols, worst %.2f deg" % (len(d["strike_dip"]), worst)))
    f = d["fault"]
    if f:
        off = 0
        for j in range(d["h"]):
            for i in range(d["w"] - 1):
                x1, x2, y = (i + 0.5) * d["cell"], (i + 1.5) * d["cell"], (j + 0.5) * d["cell"]
                if (_side(f, x1, y) > 0) != (_side(f, x2, y) > 0) and d["grid"][j][i] < n and d["grid"][j][i + 1] < n:
                    off += d["grid"][j][i] != d["grid"][j][i + 1]
        rows.append(("the fault offsets contacts: units differ across it", off > 0, "%d offsets" % off))
    return rows


# ---------------------------------------------------------------- 2. plate tectonic map of a world

def _coast(parent):
    """Coast lines in map units, from the world's features. Lines that run off the map are open."""
    return [[(p[0] / 1000.0, 1000.0 - p[1] / 1000.0) for p in f["geometry"]["coordinates"]]
            for f in _load(parent, "features.geojson")["features"] if f["properties"].get("kind") == "coast"]


def _fitted(seed, out, parent, prc, plates, version, t0, lines=None):
    """Plates fitted to the land as drawn (mpw_plates) or enclosed by drawn lines (mpw_bounds), not drawn from the seed."""
    import mpw_plates
    if plates is not None and not 2 <= plates <= mpw_plates.MOST:
        raise ValueError("--plates wants 2 to %d" % mpw_plates.MOST)
    m = _load(parent, "mesh.json")
    if lines:
        import mpw_bounds
        lines = [[k, [[round(x, 1), round(y, 1)] for x, y in line]] for k, line in lines]
        f = mpw_bounds.plates(m, seed, lines)
    else:
        f = mpw_plates.fit(m, seed, plates)
    why = mpw_plates.explained(m, f)
    imp = prc.get("import") or {}
    layers = imp.get("layers") or {}
    heights = "marked" if layers.get("mountains") == "imported" else layers.get("heights", "computed")
    data = dict(parent=os.path.relpath(parent, out).replace(os.sep, "/"), plate=f["plate"],
                plates=[dict(id=k, name=mpw_plates.letter(k), continental=f["continental"][k],
                             velocity=[round(v, 6) for v in f["velocity"][k]], cells=f["plate"].count(k))
                        for k in range(len(f["continental"]))],
                boundaries=[dict(b, edges=len(b["edges"])) for b in f["bounds"]], volcanoes=f["volcanoes"],
                fit=dict(version=mpw_plates.VERSION, explained=why, heights=heights))
    params, words = dict(parent=data["parent"], fit=True), ()
    if lines:
        data["fit"].update(version=mpw_bounds.VERSION, lines=f["lines"], ends=f["ends"], scraps=f["scraps"])
        params = dict(parent=data["parent"], lines=lines)
        words = ("Plates drawn on %s", "boundaries drawn by hand; the motions that suit them, one answer of several")
    if plates is not None:
        params["plates"] = plates
    rc = dict(kind="tectonic", seed=seed, params=params, tool="mapwright", tool_version=version,
              generator="mpw_bounds." + mpw_bounds.VERSION if lines else "mpw_plates." + mpw_plates.VERSION)
    w, h, body = mpw_plates.draw(m, f, _coast(parent), prc.get("title") or "this map", *words)
    _write(out, {"recipe.json": _js(rc), "tectonic.json": _js(data), "map.svg": _svg(w, h, body, "plate tectonic map")})
    count = lambda t: sum(b["type"] == t for b in f["bounds"])      # noqa: E731
    return _done(dict(out=out, plates=len(data["plates"]), boundaries=len(f["bounds"]), volcanoes=len(f["volcanoes"]), fitted=True,
                      closing=count("convergent"), parting=count("divergent"), sliding=count("transform"), explained=why,
                      heights=heights, **(dict(lines=f["lines"], ends=f["ends"], scraps=f["scraps"]) if lines else {})), t0)


def _drifted(seed, out, parent, prc, version, t0):
    """The plates a run of `gen drift` ended with, over sea floor coloured by its age."""
    import mpw_drift
    import mpw_strip
    m, dj = _load(parent, "mesh.json"), _load(parent, "drift.json")
    f = mpw_strip.plates(dj, m)
    data = dict(parent=os.path.relpath(parent, out).replace(os.sep, "/"), plate=f["plate"],
                plates=[dict(id=k, name=f["letters"][k], continental=f["continental"][k], velocity=[round(v, 6) for v in f["velocity"][k]],
                             cells=f["plate"].count(k)) for k in range(len(f["letters"]))],
                boundaries=[dict(b, edges=len(b["edges"])) for b in f["bounds"]], volcanoes=f["volcanoes"],
                run=dict(version=dj["version"], myr=dj.get("myr", dj["start"]["myr"])))
    rc = dict(kind="tectonic", seed=seed, params=dict(parent=data["parent"]), tool="mapwright", tool_version=version,
              generator="mpw_%s.%s" % ("back" if mpw_drift.backward(parent) else "drift", dj["version"]))
    w, h, body = mpw_strip.plate_map(dj, m, _coast(parent), prc.get("title") or "World seed %d" % prc["seed"], f)
    _write(out, {"recipe.json": _js(rc), "tectonic.json": _js(data), "map.svg": _svg(w, h, body, "plate tectonic map")})
    count = lambda t: sum(b["type"] == t for b in f["bounds"])      # noqa: E731
    return _done(dict(out=out, plates=len(data["plates"]), boundaries=len(f["bounds"]), volcanoes=len(f["volcanoes"]), run=True,
                      closing=count("convergent"), parting=count("divergent"), sliding=count("transform")), t0)


def gen_tectonic(seed, out, parent, version="0", fit=None, plates=None, lines=None):
    """lines: boundaries drawn by hand, [(kind or None, points)]. fit: True fits plates to the land, False draws the plates the world grew from, None fits only on an imported map. A drifted world shows the plates of its run."""
    t0 = time.time()
    import mpw_gen
    prc = _load(parent, "recipe.json")
    if prc.get("kind") != "world":
        raise ValueError("tectonic needs a world folder (gen world), not a %s" % prc.get("kind"))
    if lines:
        if fit is not None or plates is not None:
            raise ValueError("drawn boundaries go without --fit and --plates: the lines say which plates there are")
        return _fitted(seed, out, parent, prc, None, version, t0, lines)
    if prc.get("drift") and not fit and plates is None:
        return _drifted(seed, out, parent, prc, version, t0)
    if fit or fit is None and prc.get("import"):
        return _fitted(seed, out, parent, prc, plates, version, t0)
    if plates is not None:
        raise ValueError("--plates goes with --fit; without it the world's own plates are drawn")
    m = _load(parent, "mesh.json")
    nx, ny = m["nx"], m["ny"]
    _, _, plate, kind, pinfo = mpw_gen.plate_uplift(prc["seed"], m["x"], m["y"], prc["params"]["plates"])
    cont = pinfo["continental"]
    bnd = {}
    for c in range(nx * ny):
        i, j = c % nx, c // nx
        for di, dj in ((1, 0), (0, 1)):
            a, b = i + di, j + dj
            if a < nx and b < ny:
                q = b * nx + a
                if plate[q] != plate[c]:
                    key = tuple(sorted((plate[c], plate[q])))
                    bnd.setdefault(key, []).append([c, q, kind[c] if kind[c] else kind[q]])
    names = dict(enumerate(["convergent", "divergent", "transform"], 1))
    bounds = []
    for (p, q), edges in sorted(bnd.items()):
        votes = [0, 0, 0, 0]
        for _, _, k in edges:
            votes[k] += 1
        k = max((1, 2, 3), key=lambda t: votes[t])
        sub = None
        if k == 1:
            if cont[p] != cont[q]:
                sub = q if cont[p] else p   # the oceanic plate goes under
            elif not cont[p]:
                sub = max(p, q)             # older-numbered ocean plate rides over (a fixed, stated rule)
        bounds.append(dict(plates=[p, q], type=names[k], edges=edges, subducting=sub,
                           setting=("%s-%s" % ("continent" if cont[p] else "ocean", "continent" if cont[q] else "ocean"))))
    volc = []
    rnd = random.Random(seed)
    for bd in bounds:
        if bd["type"] != "convergent" or bd["subducting"] is None:
            continue
        over = [p for p in bd["plates"] if p != bd["subducting"]][0]
        for e in bd["edges"][::6]:
            c = e[0] if plate[e[0]] == over else e[1]
            i, j = c % nx, c // nx
            # step 2-3 cells into the overriding plate, away from the trench
            o = e[1] if c == e[0] else e[0]
            di, dj = i - o % nx, j - o // nx
            a, b = i + 3 * di, j + 3 * dj
            if 0 <= a < nx and 0 <= b < ny and plate[b * nx + a] == over and rnd.random() < 0.6:
                volc.append(b * nx + a)
    data = dict(parent=os.path.relpath(parent, out).replace("\\", "/"), plate=plate,
                plates=[dict(id=k, continental=cont[k], velocity=[round(v, 6) for v in pinfo["velocity"][k]],
                             cells=sum(1 for p in plate if p == k)) for k in range(len(cont))],
                boundaries=[dict(b, edges=len(b["edges"])) for b in bounds], volcanoes=sorted(set(volc)))
    params = dict(parent=data["parent"])
    rc = dict(kind="tectonic", seed=seed, params=params, tool="mapwright", tool_version=version,
              generator="mpw_geology.tectonic")
    _write(out, {"recipe.json": _js(rc), "tectonic.json": _js(data), "map.svg": _tect_svg(data, m, bounds)})
    return _done(dict(out=out, plates=len(cont), boundaries=len(bounds), volcanoes=len(data["volcanoes"])), t0)


TECT = dict(convergent="#b00", divergent="#d60", transform="#226")


def _tect_svg(d, m, bounds):
    s = 0.8
    sp = m["sp"]
    nx = m["nx"]
    body = ['<rect width="800" height="800" fill="#cfe3f0"/>']
    for i, p in enumerate(d["plate"]):
        land = m["ocean"][i] == 0
        cont = d["plates"][p]["continental"]
        col = ("#d9c89a" if land else "#b9d3e6") if cont else ("#c7d79f" if land else "#9fc0dc")
        body.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="%s"/>'
                    % ((m["x"][i] - sp * 0.7) * s, (m["y"][i] - sp * 0.7) * s, sp * s * 1.4, sp * s * 1.4, col))
    for b in bounds:
        col = TECT[b["type"]]
        segs = []
        for c, q, _ in b["edges"]:
            mx, my = (m["x"][c] + m["x"][q]) / 2 * s, (m["y"][c] + m["y"][q]) / 2 * s
            if q == c + 1:
                segs.append("M%.1f %.1fv%.1f" % (mx, my - sp * s / 2, sp * s))
            else:
                segs.append("M%.1f %.1fh%.1f" % (mx - sp * s / 2, my, sp * s))
        wdt = 3.2 if b["type"] == "divergent" else 2.2
        body.append('<path d="%s" stroke="%s" stroke-width="%.1f" fill="none"/>' % ("".join(segs), col, wdt))
        if b["type"] == "convergent" and b["subducting"] is not None:
            over = [p for p in b["plates"] if p != b["subducting"]][0]
            for c, q, _ in b["edges"][::5]:
                o, u = (c, q) if d["plate"][c] == over else (q, c)
                mx, my = (m["x"][c] + m["x"][q]) / 2 * s, (m["y"][c] + m["y"][q]) / 2 * s
                dx, dy = (m["x"][o] - m["x"][u]), (m["y"][o] - m["y"][u])
                L = math.hypot(dx, dy) or 1
                dx, dy = dx / L * 6, dy / L * 6
                body.append('<path d="M%.1f %.1fL%.1f %.1fL%.1f %.1fZ" fill="%s"/>'
                            % (mx - dy * 0.6, my + dx * 0.6, mx + dy * 0.6, my - dx * 0.6, mx + dx, my + dy, col))
        elif b["type"] == "transform":
            for c, q, _ in b["edges"][::8]:
                mx, my = (m["x"][c] + m["x"][q]) / 2 * s, (m["y"][c] + m["y"][q]) / 2 * s
                body.append('<path d="M%.1f %.1fl6 -3M%.1f %.1fl-6 3" stroke="%s" stroke-width="1.2"/>'
                            % (mx + 3, my - 4, mx - 3, my + 4, col))
    for c in d["volcanoes"]:
        x, y = m["x"][c] * s, m["y"][c] * s
        body.append('<path d="M%.1f %.1fl4 7h-8z" fill="#e33" stroke="#400" stroke-width="0.5"/>' % (x, y - 4))
    for p in d["plates"]:
        cs = [i for i, q in enumerate(d["plate"]) if q == p["id"]]
        if not cs:
            continue
        x = sum(m["x"][i] for i in cs) / len(cs) * s
        y = sum(m["y"][i] for i in cs) / len(cs) * s
        vx, vy = p["velocity"]
        body.append('<path d="M%.1f %.1fl%.1f %.1f" stroke="#222" stroke-width="2.4" marker-end="url(#ar)"/>'
                    '<text x="%.1f" y="%.1f" font-size="12" font-family="sans-serif" text-anchor="middle">%s %d</text>'
                    % (x, y, vx * 30, vy * 30, x, y - 8, "continental" if p["continental"] else "oceanic", p["id"]))
    defs = ('<defs><marker id="ar" viewBox="0 0 10 10" refX="5" refY="5" markerWidth="5" markerHeight="5" '
            'orient="auto"><path d="M0 0L10 5L0 10z" fill="#222"/></marker></defs>')
    key = ['<rect x="610" y="680" width="180" height="110" fill="#fffd" stroke="#333"/>']
    for n, (t, col) in enumerate(TECT.items()):
        key.append('<path d="M620 %dh30" stroke="%s" stroke-width="3"/><text x="658" y="%d" font-size="12" '
                   'font-family="sans-serif">%s</text>' % (700 + 20 * n, col, 704 + 20 * n, t))
    key.append('<path d="M631 755l4 7h-8z" fill="#e33"/><text x="658" y="762" font-size="12" '
               'font-family="sans-serif">volcano</text><path d="M620 780h24" stroke="#222" stroke-width="2.4" '
               'marker-end="url(#ar)"/><text x="658" y="784" font-size="12" font-family="sans-serif">plate motion</text>')
    return _svg(800, 800, defs + "\n".join(body + key), "plate tectonic map")


def _tectonic_bars(d, folder):
    rows = []
    parent = os.path.normpath(os.path.join(folder, d["parent"]))
    m = _load(parent, "mesh.json")
    rows.append(("every world cell has one plate", len(d["plate"]) == m["nx"] * m["ny"]
                 and all(0 <= p < len(d["plates"]) for p in d["plate"]), "%d cells" % len(d["plate"])))
    rows.append(("plate cell counts add up", sum(p["cells"] for p in d["plates"]) == len(d["plate"]),
                 "%d plates" % len(d["plates"])))
    ok = all(b["type"] in TECT for b in d["boundaries"]) and len(d["boundaries"]) >= 1
    if "fit" in d or "run" in d:
        # one plate can carry both land and sea floor, so the crust beside the boundary decides
        sub_ok = all(b["subducting"] is None or b["type"] == "convergent" and b["subducting"] in b["plates"]
                     and b["setting"].split("-")[b["plates"].index(b["subducting"])] == "ocean" for b in d["boundaries"])
        why = d["fit"]["explained"] if "fit" in d else None
    if "lines" in d.get("fit", {}):
        import mpw_bounds
        wall = mpw_bounds.walls([row["points"] for row in d["fit"]["lines"]], m)
        nx, lab = m["nx"], d["plate"]
        meet = [(c, o) for c in range(len(lab)) for o in ((c + 1) if c % nx < nx - 1 else None, c + nx if c + nx < len(lab) else None)
                if o is not None and lab[o] != lab[c]]
        rows.append(("every boundary lies on a drawn line", all(e in wall for e in meet), "%d places" % len(meet)))
        odd = [str(k + 1) for k, row in enumerate(d["fit"]["lines"]) if "why" in row]
        rows.append(("lines that are not the kind asked for are reported", all(
            row["asked"] is None or not row["became"] or row["became"][row["asked"]] >= 100 * mpw_bounds.AGREE or "why" in row
            for row in d["fit"]["lines"]), "line " + ", ".join(odd) if odd else "all as asked"))
    elif "fit" in d:
        rows.append(("fit: ranges lie nearer to closing boundaries than land in general", why["mountains"] is None or
                     why["mountains"] >= why["land"], "no high ground on this map" if why["mountains"] is None else
                     "%.0f percent of the high ground within 100 units, %.0f percent of all land" % (
                         100 * why["mountains"], 100 * why["land"])))
    elif "run" not in d:
        sub_ok = all(b["subducting"] is None or (b["type"] == "convergent" and b["subducting"] in b["plates"]
                     and (not d["plates"][b["subducting"]]["continental"]
                          or all(d["plates"][p]["continental"] for p in b["plates"])))
                     for b in d["boundaries"])
    rows.append(("each boundary typed; only oceanic plates subduct under continents", ok and sub_ok,
                 "%d boundaries" % len(d["boundaries"])))
    rows.append(("volcanoes sit on the overriding plate of a subduction boundary",
                 all(d["plates"][d["plate"][c]]["id"] in {[p for p in b["plates"] if p != b["subducting"]][0]
                     for b in d["boundaries"] if b["subducting"] is not None} for c in d["volcanoes"]),
                 "%d volcanoes" % len(d["volcanoes"])))
    return rows


# ---------------------------------------------------------------- dispatch and check

GEN = dict(geology=gen_geology, tectonic=gen_tectonic)


def regenerate(d, out):
    rc = _load(d, "recipe.json")
    p = dict(rc["params"])
    if rc["kind"] == "tectonic":
        p["parent"] = os.path.normpath(os.path.join(d, p["parent"]))
        if "lines" not in p:
            p.setdefault("fit", False)          # folders from before the fit keep the plates of the seed
    return GEN[rc["kind"]](rc["seed"], out, version=rc["tool_version"], **p)


FILES = dict(geology=("recipe.json", "geology.json", "map.svg", "section.svg", "block.svg", "block.obj"),
             tectonic=("recipe.json", "tectonic.json", "map.svg"))


def _same(a, b):
    with open(a, "rb") as f, open(b, "rb") as g:
        return f.read() == g.read()


def check(d, determinism=True):
    rc = _load(d, "recipe.json")
    kind = rc["kind"]
    data = _load(d, DATA[kind])
    rows = _tectonic_bars(data, d) if kind == "tectonic" else _geology_bars(data)
    if determinism:
        tmp = tempfile.mkdtemp(prefix="mpw-geo-")
        out = os.path.join(tmp, "x")
        if kind == "tectonic":
            out = os.path.join(os.path.dirname(os.path.abspath(d)), ".regen-" + os.path.basename(os.path.normpath(d)))
        try:
            regenerate(d, out)
            same = all(_same(os.path.join(d, f), os.path.join(out, f)) for f in FILES[kind])
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
            if kind == "tectonic":
                shutil.rmtree(out, ignore_errors=True)
        rows.append(("byte-identical regeneration", same, ", ".join(FILES[kind])))
    return [(i + 1, n, ok, det) for i, (n, ok, det) in enumerate(rows)]
