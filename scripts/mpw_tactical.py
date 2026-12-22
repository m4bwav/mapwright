"""Hand-drawn looks for square-grid dungeons and battle maps (styles old-school, vellum and battlemat).

Stdlib only. Everything is seeded from the recipe seed, so the same map draws the same picture.
Dungeons: rock hatched near the walls, thick ink walls, floors with a faint grid, door and stair symbols.
Caves trace the floor outline and round it off (corner cutting), so walls read as rock, not stair steps.
Battle maps: textured ground (SVG noise), tree canopies, shaded boulders, ruined stone walls, torch glow.
"""
import math

import mpw_gen as G

WALLC, FLOOR, DOOR, TREE = "#", ".", "+", "T"
PASS = (FLOOR, DOOR)

# Cave type accents: floor tint, wall ink, glow colour (None = no glow), water colour.
CAVE_LOOK = {
    "lava": dict(band="#b9785c", floor="#f4d9c2", glow="#ff6a1a", water="#e8521c", ripple="#ffd27a", rock="#5e3328"),
    "glacial": dict(band="#eaf5fb", floor="#e4f2f8", glow=None, water="#9fd3ea", ripple="#ffffff", ink="#2b5f7c", rock="#8cc4e0",
                    cracks="#7fb3cc"),
    "sea": dict(band="#b4d2de", floor="#ece6d2", glow=None, water="#4f93b8", ripple="#d9eef7", rock="#2f6f86"),
    "talus": dict(band="#c9c3b6", floor=None, glow=None, water="#8fb8cf", ripple="#e6f2f8", rock="#7d776c"),
}


def _h(seed, *k):
    return G.h64(seed & 0xFFFFFFFF, *k) / float(1 << 64)


def _f(v):
    s = "%.1f" % v
    return s[:-2] if s.endswith(".0") else s


# ------------------------------------------------------------------ outlines
def loops(passable, w, h):
    """Closed outlines of a cell set, in corner coordinates, each walked with the set on its right (screen axes).
    At a corner touched by two diagonal cells the walk turns right, so the cells stay apart."""
    out_edges = {}
    for y in range(h):
        for x in range(w):
            if not passable(x, y):
                continue
            if not (y > 0 and passable(x, y - 1)):
                out_edges.setdefault((x, y), []).append((x + 1, y))
            if not (x < w - 1 and passable(x + 1, y)):
                out_edges.setdefault((x + 1, y), []).append((x + 1, y + 1))
            if not (y < h - 1 and passable(x, y + 1)):
                out_edges.setdefault((x + 1, y + 1), []).append((x, y + 1))
            if not (x > 0 and passable(x - 1, y)):
                out_edges.setdefault((x, y + 1), []).append((x, y))
    res = []
    while out_edges:
        start = min(out_edges)
        a = start
        b = out_edges[a].pop(0)
        if not out_edges[a]:
            del out_edges[a]
        pts = [a]
        while b != start:
            d = (b[0] - a[0], b[1] - a[1])
            nxt = out_edges.get(b)
            if not nxt:
                break
            right = (-d[1], d[0])
            pick = None
            for want in (right, d, (d[1], -d[0])):
                for c in nxt:
                    if (c[0] - b[0], c[1] - b[1]) == want:
                        pick = c
                        break
                if pick:
                    break
            pick = pick or nxt[0]
            nxt.remove(pick)
            if not nxt:
                del out_edges[b]
            pts.append(b)
            a, b = b, pick
        res.append(pts)
    return res


def simplify(pts):
    """Drop corners that sit on a straight run."""
    n = len(pts)
    out = []
    for i in range(n):
        p0, p1, p2 = pts[i - 1], pts[i], pts[(i + 1) % n]
        if (p1[0] - p0[0]) * (p2[1] - p1[1]) != (p1[1] - p0[1]) * (p2[0] - p1[0]):
            out.append(p1)
    return out or pts


def chaikin(pts, rounds=3, closed=True):
    """Corner cutting: each round swaps every corner for two points at 1/4 and 3/4. An open line keeps its ends."""
    for _ in range(rounds):
        n = len(pts)
        nw = [] if closed else [pts[0]]
        for i in range(n if closed else n - 1):
            (x0, y0), (x1, y1) = pts[i], pts[(i + 1) % n]
            nw.append((0.75 * x0 + 0.25 * x1, 0.75 * y0 + 0.25 * y1))
            nw.append((0.25 * x0 + 0.75 * x1, 0.25 * y0 + 0.75 * y1))
        pts = nw if closed else nw + [pts[-1]]
    return pts


def ring_path(rings, pps):
    o = []
    for r in rings:
        o.append("M" + " L".join("%s %s" % (_f(x * pps), _f(y * pps)) for x, y in r) + "Z")
    return "".join(o)


def organic(ls, seed, jitter=0.18, salt=0):
    """Staircase outlines to rock: jitter each corner, then round off."""
    rings = []
    for k, r in enumerate(ls):
        r = simplify(r) if len(r) > 4 else r
        jr = []
        for (x, y) in r:
            a = _h(seed, 71 + salt, x * 977 + y) * 2 * math.pi
            m = jitter * _h(seed, 72 + salt, x * 977 + y)
            jr.append((x + m * math.cos(a), y + m * math.sin(a)))
        rings.append(chaikin(jr, 3))
    return rings


def area(r):
    return sum(r[i - 1][0] * r[i][1] - r[i][0] * r[i - 1][1] for i in range(len(r))) / 2.0


def wall_dist(g, w, h, cap=3):
    """Chebyshev steps from each wall cell to the nearest passable cell, capped."""
    d = {}
    frontier = []
    for y in range(h):
        for x in range(w):
            if g[y][x] != WALLC:
                d[(x, y)] = 0
                frontier.append((x, y))
    for step in range(1, cap + 1):
        nf = []
        for (x, y) in frontier:
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    n = (x + dx, y + dy)
                    if 0 <= n[0] < w and 0 <= n[1] < h and n not in d:
                        d[n] = step
                        nf.append(n)
        frontier = nf
    return d


# ------------------------------------------------------------------ dungeons
def band_cells(g, w, h, seed):
    """Rock cells in the hatch band: every rock cell touching the floor, plus a ragged half of the next ring."""
    d = wall_dist(g, w, h, 2)
    band = {p for p, k in d.items() if g[p[1]][p[0]] == WALLC and
            (k == 1 or (k == 2 and _h(seed, 17, p[1] * 4099 + p[0]) < 0.45))}
    # rock pockets walled in by the band (out of reach of the map edge) are hatched whole
    free = [(x, y) for y in range(h) for x in range(w) if (x in (0, w - 1) or y in (0, h - 1))
            and g[y][x] == WALLC and (x, y) not in band]
    seen = set(free)
    while free:
        x, y = free.pop()
        for n in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if 0 <= n[0] < w and 0 <= n[1] < h and n not in seen and n not in band and g[n[1]][n[0]] == WALLC:
                seen.add(n)
                free.append(n)
    band |= {(x, y) for y in range(h) for x in range(w) if g[y][x] == WALLC and (x, y) not in seen}
    return band


def hatch(g, w, h, pps, seed, ink, opacity, width, band=None):
    """Dyson-style rock: in each band cell, two or three clusters of short parallel strokes, each its own angle."""
    cells = band if band is not None else band_cells(g, w, h, seed)
    o = ['<g class="hatch" stroke="%s" stroke-opacity="%s" stroke-width="%s" stroke-linecap="round">'
         % (ink, opacity, _f(width))]
    for (x, y) in sorted(cells, key=lambda p: (p[1], p[0])):
        i = y * 4099 + x
        for c in range(2 + int(_h(seed, 10, i) * 2)):
            q = i * 5 + c
            ang = _h(seed, 11, q) * math.pi
            n = 3 + int(_h(seed, 12, q) * 2)
            ca, sa = math.cos(ang), math.sin(ang)
            cx, cy = (x + 0.15 + 0.7 * _h(seed, 13, q)) * pps, (y + 0.15 + 0.7 * _h(seed, 14, q)) * pps
            half = pps * (0.17 + 0.08 * _h(seed, 15, q))
            gap = pps * 0.085
            for j in range(n):
                off = (j - (n - 1) / 2.0) * gap
                px, py = cx - sa * off, cy + ca * off
                ln = half * (0.7 + 0.3 * _h(seed, 16, q * 7 + j))
                o.append('<line x1="%s" y1="%s" x2="%s" y2="%s"/>'
                         % (_f(px - ca * ln), _f(py - sa * ln), _f(px + ca * ln), _f(py + sa * ln)))
    o.append("</g>")
    return o


def compass_svg(cx, cy, r, ink, paper):
    """A plain compass rose: four points, north filled, an N above."""
    o = ['<g class="compass" stroke="%s" stroke-width="%s" stroke-linejoin="round">' % (ink, _f(max(1.0, r * 0.05))),
         '<circle cx="%s" cy="%s" r="%s" fill="%s" fill-opacity="0.9"/>' % (_f(cx), _f(cy), _f(r * 0.72), paper)]
    for k, (dx, dy) in enumerate(((0, -1), (1, 0), (0, 1), (-1, 0))):
        px, py = -dy, dx
        tip = (cx + dx * r, cy + dy * r)
        a = (cx + px * r * 0.2, cy + py * r * 0.2)
        b = (cx - px * r * 0.2, cy - py * r * 0.2)
        o.append('<polygon points="%s,%s %s,%s %s,%s" fill="%s"/>' % (_f(tip[0]), _f(tip[1]), _f(a[0]), _f(a[1]),
                                                                    _f(b[0]), _f(b[1]), ink if k == 0 else paper))
    o.append('<text x="%s" y="%s" text-anchor="middle" font-size="%s" fill="%s" stroke="none" font-weight="bold" '
             'font-family="Georgia, serif">N</text>' % (_f(cx), _f(cy - r * 1.12), _f(r * 0.55), ink))
    o.append("</g>")
    return o


def scale_svg(x0, y0, pps, ink, paper, feet=5, n=4):
    """Scale bar of n squares, alternate filled, labelled in feet (one square = 5 ft)."""
    hh = pps * 0.16
    o = ['<g class="scale" stroke="%s" stroke-width="%s">' % (ink, _f(max(1.0, pps * 0.03))),
         '<rect x="%s" y="%s" width="%s" height="%s" fill="%s" fill-opacity="0.9" stroke="none" rx="%s"/>'
         % (_f(x0 - pps * 0.25), _f(y0 - pps * 0.55), _f(n * pps + pps * 0.5), _f(pps * 0.95), paper, _f(pps * 0.1))]
    for k in range(n):
        o.append('<rect x="%s" y="%s" width="%s" height="%s" fill="%s"/>' % (_f(x0 + k * pps), _f(y0), _f(pps), _f(hh),
                                                                          ink if k % 2 == 0 else paper))
    o.append('<text x="%s" y="%s" text-anchor="middle" font-size="%s" fill="%s" stroke="none" '
             'font-family="Georgia, serif">%d ft</text>' % (_f(x0 + n * pps / 2.0), _f(y0 - pps * 0.12),
                                                            _f(pps * 0.3), ink, feet * n))
    o.append("</g>")
    return o


def door_svg(g, w, h, pps, st, secret_cells):
    o = ['<g class="doors" stroke="%s" stroke-width="%s">' % (st["wall"], _f(max(1.5, pps * 0.045)))]
    for y in range(h):
        for x in range(w):
            if g[y][x] != DOOR:
                continue
            wall_lr = (x == 0 or g[y][x - 1] == WALLC) and (x == w - 1 or g[y][x + 1] == WALLC)
            cx, cy = (x + 0.5) * pps, (y + 0.5) * pps
            lw, lh = (pps * 0.62, pps * 0.26) if wall_lr else (pps * 0.26, pps * 0.62)
            if (x, y) in secret_cells:
                continue        # the S marker draws it; the wall reads as unbroken
            o.append('<rect x="%s" y="%s" width="%s" height="%s" fill="%s"/>'
                     % (_f(cx - lw / 2), _f(cy - lh / 2), _f(lw), _f(lh), st["doorfill"]))
    o.append("</g>")
    return o


def stairs_svg(x, y, pps, ink):
    """Stair symbol: steps narrowing towards the far end."""
    o = ['<g class="stairs" stroke="%s" stroke-width="%s">' % (ink, _f(max(1.2, pps * 0.035)))]
    x0, y0 = x * pps + pps * 0.12, y * pps + pps * 0.15
    for i in range(6):
        yy = y0 + i * pps * 0.14
        inset = i * pps * 0.04
        o.append('<line x1="%s" y1="%s" x2="%s" y2="%s"/>' % (_f(x0 + inset), _f(yy), _f(x0 + pps * 0.76 - inset), _f(yy)))
    o.append("</g>")
    return o


def rubble(g, w, h, pps, seed, ink, share, cells=None):
    """Small stones on the floor along the walls (more in talus and collapse zones)."""
    o = ['<g class="rubble" fill="%s" fill-opacity="0.55">' % ink]
    for y in range(h):
        for x in range(w):
            if g[y][x] != FLOOR:
                continue
            near = sum(1 for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))
                       if 0 <= x + dx < w and 0 <= y + dy < h and g[y + dy][x + dx] == WALLC)
            extra = cells is not None and cells[y][x] == "x"
            if not near and not extra:
                continue
            i = y * 4099 + x
            if _h(seed, 21, i) > share * (1 + near) * (3 if extra else 1):
                continue
            for j in range(1 + int(_h(seed, 22, i) * 3)):
                rx, ry = _h(seed, 23, i * 5 + j), _h(seed, 24, i * 5 + j)
                o.append('<circle cx="%s" cy="%s" r="%s"/>' % (_f((x + 0.1 + 0.8 * rx) * pps), _f((y + 0.1 + 0.8 * ry) * pps),
                                                               _f(pps * (0.03 + 0.05 * _h(seed, 25, i * 5 + j)))))
    o.append("</g>")
    return o


def dungeon_svg(rc, gj, st, markers, labels_after):
    """The dungeon picture in a hand-drawn style. markers(gj, pps) draws entrance, goal, keys and locks."""
    w, h, pps = gj["w"], gj["h"], rc["params"]["pps"]
    seed = int(rc.get("seed", 0))
    g = gj["cells"]
    W, H = w * pps, h * pps
    cave = gj.get("cave") or {}
    ctype = cave.get("type")
    look = dict(CAVE_LOOK.get(ctype, {}))
    st = dict(st, **{k: v for k, v in look.items() if k == "ink" and v})
    if st.get("rockfill") and look.get("rock"):
        st["rockfill"] = st["bg"] = look["rock"]
    floor = look.get("floor") or st["floor"]
    smooth = not gj.get("rooms")
    ls = loops(lambda x, y: g[y][x] in PASS, w, h)
    rings = organic(ls, seed) if smooth else [simplify(r) for r in ls]
    fpath = ring_path(rings, pps)
    o = ['<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d">' % (W, H, W, H),
         '<rect width="100%%" height="100%%" fill="%s"/>' % st["bg"],
         '<defs><clipPath id="floor"><path d="%s" clip-rule="evenodd"/></clipPath>' % fpath]
    if st.get("paper"):
        o.append('<filter id="paper" x="0" y="0" width="100%%" height="100%%"><feTurbulence type="fractalNoise" '
                 'baseFrequency="0.012 0.018" numOctaves="4" seed="%d"/><feColorMatrix values="0 0 0 0 0.45  0 0 0 0 0.33  '
                 '0 0 0 0 0.18  0 0 0 0.3 -0.08"/></filter>' % (seed % 997))
    if look.get("glow"):
        o.append('<radialGradient id="glow"><stop offset="0" stop-color="%s" stop-opacity="0.5"/>'
                 '<stop offset="0.5" stop-color="%s" stop-opacity="0.18"/><stop offset="1" stop-color="%s" '
                 'stop-opacity="0"/></radialGradient>' % (look["glow"], look["glow"], look["glow"]))
    o.append('<filter id="halo" x="-20%%" y="-20%%" width="140%%" height="140%%"><feGaussianBlur stdDeviation="%s"/>'
             '</filter>' % _f(pps * 0.45))
    o.append('<filter id="soft" x="-5%%" y="-5%%" width="110%%" height="110%%"><feGaussianBlur stdDeviation="%s"/></filter>'
             % _f(pps * 0.12))
    o.append("</defs>")
    if st.get("rockfill"):
        o.append('<rect class="rock" width="100%%" height="100%%" fill="%s"/>' % st["rockfill"])
    if st.get("paper"):
        o.append('<rect class="paper" width="100%" height="100%" filter="url(#paper)"/>')
    band = band_cells(g, w, h, seed)
    if st.get("bandfill"):
        bl = loops(lambda x, y: (x, y) in band or g[y][x] in PASS, w, h)
        sg = [area(r) for r in bl]
        big = max(sg, key=abs)
        bl = [r for r, a in zip(bl, sg) if a * big > 0]      # outer rims only: rock pockets stay plain rock
        bp = ring_path(organic(bl, seed, 0.35, 9), pps)
        o.append('<path class="band" d="%s" fill="%s"/>' % (bp, look.get("band") or st["bandfill"]))
    o += hatch(g, w, h, pps, seed, st["hatch"], st["hatch_op"], max(1.2, pps * 0.035), band)
    # the floor: a soft shadow just inside the rock, the fill, then grid and details clipped to it
    o.append('<path class="floor-shadow" d="%s" fill-rule="evenodd" fill="%s" fill-opacity="0.35" '
             'transform="translate(%s,%s)" filter="url(#soft)"/>' % (fpath, st["wall"], _f(pps * 0.08), _f(pps * 0.08)))
    o.append('<path class="floor" d="%s" fill-rule="evenodd" fill="%s"/>' % (fpath, floor))
    o.append('<g clip-path="url(#floor)">')
    if st.get("paper"):
        o.append('<rect width="100%" height="100%" filter="url(#paper)" opacity="0.5"/>')
    if smooth:
        o += cave_depth(g, w, h, pps, seed, fpath, st, floor, look)
    cells = cave.get("cells")
    pools = {tuple(c) for c in gj.get("water") or ()}
    if pools:       # water squares of an imported dungeon
        cells = ["".join("~" if (x, y) in pools else "." for x in range(w)) for y in range(h)]
    if cells:
        wet = loops(lambda x, y: cells[y][x] == "~", w, h)
        if wet:
            wp = ring_path(organic(wet, seed, 0.3, 5), pps)
            o.append('<path class="water" d="%s" fill-rule="evenodd" fill="%s" fill-opacity="0.8" stroke="%s" '
                     'stroke-opacity="0.5" stroke-width="%s"/>' % (wp, look.get("water", "#8fb8cf"), st["wall"],
                                                                     _f(pps * 0.03)))
            o.append('<g class="ripples" stroke="%s" stroke-width="%s" stroke-linecap="round" fill="none" '
                     'stroke-opacity="0.8">' % (look.get("ripple", "#e6f2f8"), _f(pps * 0.03)))
            for y in range(h):
                for x in range(w):
                    if cells[y][x] == "~" and _h(seed, 31, y * 4099 + x) < 0.35:
                        cx, cy = (x + 0.5) * pps, (y + 0.5) * pps
                        o.append('<path d="M%s %s q%s %s %s 0 t%s 0"/>' % (_f(cx - pps * 0.3), _f(cy), _f(pps * 0.15),
                                                                          _f(-pps * 0.12), _f(pps * 0.3), _f(pps * 0.3)))
            o.append("</g>")
    if look.get("cracks"):
        o.append('<g class="cracks" stroke="%s" stroke-width="%s" fill="none" stroke-linecap="round">'
                 % (look["cracks"], _f(max(1.0, pps * 0.025))))
        for y in range(h):
            for x in range(w):
                i = y * 4099 + x
                if g[y][x] != FLOOR or _h(seed, 33, i) > 0.08:
                    continue
                px, py = (x + 0.5) * pps, (y + 0.5) * pps
                d = ["M%s %s" % (_f(px), _f(py))]
                for k in range(4):
                    a = _h(seed, 34, i * 9 + k) * 2 * math.pi
                    px, py = px + math.cos(a) * pps * 0.4, py + math.sin(a) * pps * 0.4
                    d.append("L%s %s" % (_f(px), _f(py)))
                o.append('<path d="%s"/>' % " ".join(d))
        o.append("</g>")
    if look.get("glow"):
        o.append('<g class="glow">')
        for L in gj.get("lights", []):
            r = pps * max(4.0, L.get("range", 5)) * 1.3
            o.append('<circle cx="%s" cy="%s" r="%s" fill="url(#glow)"/>' % (_f(L["x"] * pps), _f(L["y"] * pps), _f(r)))
        o.append("</g>")
    o.append('<g class="grid" stroke="%s" stroke-opacity="%s" stroke-width="1">' % (st["grid"], st["grid_op"]))
    for x in range(1, w):
        o.append('<line x1="%d" y1="0" x2="%d" y2="%d"/>' % (x * pps, x * pps, H))
    for y in range(1, h):
        o.append('<line x1="0" y1="%d" x2="%d" y2="%d"/>' % (y * pps, W, y * pps))
    o.append("</g>")
    o += rubble(g, w, h, pps, seed, st["wall"], 0.5 if ctype == "talus" else (0.12 if smooth else 0.03), cells)
    o.append("</g>")
    o.append('<path class="walls" d="%s" fill="none" stroke="%s" stroke-width="%s" stroke-linejoin="round" '
             'stroke-linecap="round"/>' % (fpath, st["wall"], _f(max(4.0, pps * 0.14))))
    if gj.get("thin_walls"):
        o.append('<path class="thin-walls" d="%s" fill="none" stroke="%s" stroke-width="%s"/>'
                 % ("".join("M%d %dL%d %d" % (a[0] * pps, a[1] * pps, b[0] * pps, b[1] * pps)
                            for a, b in gj["thin_walls"]), st["wall"], _f(max(4.0, pps * 0.14))))
    if gj.get("columns"):
        o.append('<g class="columns" fill="%s">' % st["wall"])
        o.extend('<circle cx="%s" cy="%s" r="%s"/>' % (_f(x * pps), _f(y * pps), _f(pps * 0.2)) for x, y in gj["columns"])
        o.append("</g>")
    secret = {tuple(c) for c in gj.get("secrets") or ()}
    gr = gj.get("graph")
    if gr:
        secret |= {tuple(e["door"]) for e in gr["edges"] if e.get("secret")}
    o += door_svg(g, w, h, pps, st, secret)
    if gj.get("rooms") and gj.get("entrance"):
        ex, ey = gj["entrance"]
        o += stairs_svg(ex, ey - 1 if ey > 0 and g[ey - 1][ex] == FLOOR else ey, pps, st["wall"])
    if gj.get("goal"):
        o.append(markers(gj, pps))
    import mpw_places
    cands = mpw_places.grid_labels(gj, pps, max(12.0, pps * 0.6))
    size = max(16.0, pps * 0.66)
    ty = pps * 0.75 + size * 0.2
    import mpw_render as R
    b = R.text_box(W / 2, ty, size, rc["name"], "middle", 0.0, 0.0, 0.0, st["mono"])
    px, py = size * 0.9, size * 0.35
    o.append('<g class="cartouche" stroke="%s" fill="%s"><rect x="%s" y="%s" width="%s" height="%s" '
             'stroke-width="%s"/><rect x="%s" y="%s" width="%s" height="%s" fill="none" stroke-width="%s"/></g>'
             % (st["wall"], st["halo"], _f(b[0] - px), _f(b[1] - py), _f(b[2] - b[0] + 2 * px), _f(b[3] - b[1] + 2 * py),
                _f(max(2.0, pps * 0.05)), _f(b[0] - px + size * 0.15), _f(b[1] - py + size * 0.15),
                _f(b[2] - b[0] + 2 * px - size * 0.3), _f(b[3] - b[1] + 2 * py - size * 0.3), _f(max(1.0, pps * 0.02))))
    o += compass_svg(W - pps * 1.3, pps * 1.5, pps * 0.8, st["wall"], st["halo"])
    o += scale_svg(pps * 0.8, H - pps * 0.5, pps, st["wall"], st["halo"])
    cands.insert(0, (rc["name"], W / 2, ty, size))
    return o, cands, W, H


def cave_depth(g, w, h, pps, seed, fpath, st, floor, look):
    """Ledge lines parallel to the walls (a wide wall-coloured stroke, then a floor stroke a little narrower),
    stalagmite dots, and for lava a river down the middle of the wide passages with a bright core."""
    o = ['<g class="ledges" fill="none" stroke-linejoin="round" stroke-dasharray="%s %s">'
         % (_f(pps * 0.9), _f(pps * 0.25))]
    for d, op in ((0.5, 0.45), (1.0, 0.25)):
        o.append('<path d="%s" stroke="%s" stroke-opacity="%s" stroke-width="%s"/>'
                 % (fpath, st["wall"], op, _f(2 * d * pps)))
        o.append('<path d="%s" stroke="%s" stroke-width="%s"/>' % (fpath, floor, _f(2 * d * pps - max(1.5, pps * 0.03))))
    o.append("</g>")
    # steps from the rock inside the floor (four neighbours)
    dist, fr = {}, []
    for y in range(h):
        for x in range(w):
            if g[y][x] in PASS and any(not (0 <= x + a < w and 0 <= y + b < h) or g[y + b][x + a] == WALLC
                                       for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                dist[(x, y)] = 1
                fr.append((x, y))
    k = 1
    while fr:
        k += 1
        nf = []
        for (x, y) in fr:
            for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                n = (x + a, y + b)
                if 0 <= n[0] < w and 0 <= n[1] < h and g[n[1]][n[0]] in PASS and n not in dist:
                    dist[n] = k
                    nf.append(n)
        fr = nf
    if look.get("glow"):
        def ridge(x, y):     # the middle of the passage: no four-neighbour lies farther from the rock
            k = dist.get((x, y), 0)
            return k >= 2 and all(dist.get((x + a, y + b), 0) <= k for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)))
        river = loops(ridge, w, h)
        if river:
            rp = ring_path(organic(river, seed, 0.3, 11), pps)
            o.append('<path class="lava-halo" d="%s" fill="%s" stroke="%s" stroke-width="%s" stroke-opacity="0.6" '
                     'filter="url(#halo)"/>' % (rp, look["glow"], look["glow"], _f(pps * 1.4)))
            o.append('<path class="lava-core" d="%s" fill-rule="evenodd" fill="#ffe14a"/>' % rp)
            o.append('<path class="lava" d="%s" fill="none" stroke="#e0401a" stroke-width="%s" stroke-linejoin="round" '
                     'filter="url(#soft)"/>' % (rp, _f(pps * 0.4)))
    o.append('<g class="stalagmites" fill="%s" stroke="%s" stroke-width="%s">' % (floor, st["wall"], _f(max(1.0, pps * 0.03))))
    for (x, y), dd in sorted(dist.items(), key=lambda t: (t[0][1], t[0][0])):
        i = y * 4099 + x
        if dd < 2 or g[y][x] != FLOOR or _h(seed, 35, i) > 0.035 or (look.get("glow") and dd >= 2):
            continue
        cx, cy = (x + 0.3 + 0.4 * _h(seed, 36, i)) * pps, (y + 0.3 + 0.4 * _h(seed, 37, i)) * pps
        r = pps * (0.1 + 0.08 * _h(seed, 38, i))
        o.append('<circle cx="%s" cy="%s" r="%s"/><circle cx="%s" cy="%s" r="%s" fill="%s" stroke="none"/>'
                 % (_f(cx), _f(cy), _f(r), _f(cx), _f(cy), _f(r * 0.35), st["wall"]))
    o.append("</g>")
    return o


# ------------------------------------------------------------------ battle maps
def _components(g, w, h, code):
    seen, comps = set(), []
    for y in range(h):
        for x in range(w):
            if g[y][x] != code or (x, y) in seen:
                continue
            comp, i = [(x, y)], 0
            seen.add((x, y))
            while i < len(comp):
                px, py = comp[i]
                i += 1
                for n in ((px + 1, py), (px - 1, py), (px, py + 1), (px, py - 1)):
                    if 0 <= n[0] < w and 0 <= n[1] < h and n not in seen and g[n[1]][n[0]] == code:
                        seen.add(n)
                        comp.append(n)
            comps.append(comp)
    return comps


def _is_wall_run(comp):
    xs, ys = [p[0] for p in comp], [p[1] for p in comp]
    bw, bh = max(xs) - min(xs) + 1, max(ys) - min(ys) + 1
    return len(comp) >= 3 and len(comp) < 0.6 * bw * bh


def boulder(cx, cy, r, seed, i, st):
    n = 7 + int(_h(seed, 41, i) * 4)
    pts = []
    for k in range(n):
        a = 2 * math.pi * (k + 0.3 * _h(seed, 42, i * 13 + k)) / n
        rr = r * (0.72 + 0.3 * _h(seed, 43, i * 13 + k))
        pts.append((cx + rr * math.cos(a), cy + rr * 0.85 * math.sin(a)))
    p = " ".join("%s,%s" % (_f(x), _f(y)) for x, y in pts)
    hp = " ".join("%s,%s" % (_f(cx + (x - cx) * 0.55 - r * 0.15), _f(cy + (y - cy) * 0.5 - r * 0.2)) for x, y in pts)
    return ['<polygon points="%s" fill="%s" stroke="%s" stroke-width="%s" stroke-linejoin="round" filter="url(#drop)"/>'
            % (p, st["stone"], st["ink"], _f(max(1.0, r * 0.06))),
            '<polygon points="%s" fill="%s" fill-opacity="0.55"/>' % (hp, st["stonehi"])]


def battle_svg(rc, gj, st):
    """Battle map, square grid. Returns (parts, label candidates, W, H); parts[1] is the full-size ground rect,
    which battle_frame resizes when it moves the title and legend into bands."""
    import mpw_biome
    w, h, pps = gj["w"], gj["h"], rc["params"]["pps"]
    seed = int(rc.get("seed", 0))
    g = gj["cells"]
    tr = gj.get("terrain")
    W, H = w * pps, h * pps
    o = ['<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d">' % (W, H, W, H),
         '<rect width="100%%" height="100%%" fill="%s"/>' % st["floor"],
         '<defs>',
         '<filter id="ground" x="0" y="0" width="100%%" height="100%%"><feTurbulence type="fractalNoise" '
         'baseFrequency="%s" numOctaves="5" seed="%d"/><feColorMatrix values="0 0 0 0 0.16  0 0 0 0 0.22  0 0 0 0 0.08  '
         '0 0 0 1.1 -0.45"/></filter>' % (_f(0.9 / pps * 4) if pps else "0.04", seed % 997),
         '<filter id="dirt" x="0" y="0" width="100%%" height="100%%"><feTurbulence type="fractalNoise" '
         'baseFrequency="%s" numOctaves="3" seed="%d"/><feColorMatrix values="0 0 0 0 0.52  0 0 0 0 0.42  0 0 0 0 0.26  '
         '0 0 0 9 -4.1"/></filter>' % (_f(0.12 / pps) if pps else "0.004", seed % 983 + 2),
         '<filter id="speck" x="0" y="0" width="100%%" height="100%%"><feTurbulence type="fractalNoise" '
         'baseFrequency="0.35" numOctaves="2" seed="%d"/><feColorMatrix values="0 0 0 0 0.98  0 0 0 0 0.96  0 0 0 0 0.8  '
         '0 0 0 2.2 -1.45"/></filter>' % (seed % 991 + 1),
         '<filter id="drop" x="-30%%" y="-30%%" width="160%%" height="160%%"><feDropShadow dx="%s" dy="%s" '
         'stdDeviation="%s" flood-color="#000" flood-opacity="0.45"/></filter>' % (_f(pps * 0.08), _f(pps * 0.1),
                                                                                  _f(pps * 0.07)),
         '<filter id="blur" x="-10%%" y="-10%%" width="120%%" height="120%%"><feGaussianBlur stdDeviation="%s"/></filter>'
         % _f(pps * 0.35),
         '<radialGradient id="torch"><stop offset="0" stop-color="#ffd27a" stop-opacity="0.85"/>'
         '<stop offset="0.35" stop-color="#ff9a3c" stop-opacity="0.4"/><stop offset="1" stop-color="#ff7a1a" '
         'stop-opacity="0"/></radialGradient>',
         '</defs>']
    if tr:
        tcol = {v[0]: v[1] for v in mpw_biome.TERRAIN.values()}
        o.append('<g class="terrain" filter="url(#blur)">')
        for y in range(h):
            x = 0
            while x < w:
                c = tr[y][x]
                x1 = x
                while x1 < w and tr[y][x1] == c:
                    x1 += 1
                if c in tcol:
                    o.append('<rect x="%d" y="%d" width="%d" height="%d" fill="%s"/>'
                             % (x * pps, y * pps, (x1 - x) * pps, pps, tcol[c]))
                x = x1
        o.append("</g>")
    o.append('<rect class="dirt" width="100%" height="100%" filter="url(#dirt)" opacity="0.9"/>')
    o.append('<rect class="ground" width="100%" height="100%" filter="url(#ground)"/>')
    o.append('<rect class="speck" width="100%" height="100%" filter="url(#speck)" opacity="0.5"/>')
    road = gj.get("road")
    if road:
        rp = chaikin([(x * pps, y * pps) for x, y in road], 2, closed=False)
        d = "M" + " L".join("%s %s" % (_f(x), _f(y)) for x, y in rp)
        o.append('<g class="road" fill="none" stroke-linecap="round" stroke-linejoin="round">'
                 '<path d="%s" stroke="#5b4630" stroke-opacity="0.5" stroke-width="%s" filter="url(#blur)"/>'
                 '<path d="%s" stroke="#9b8058" stroke-width="%s"/>'
                 '<path d="%s" stroke="#7d6443" stroke-width="%s" stroke-dasharray="%s %s" transform="translate(0,%s)"/>'
                 '<path d="%s" stroke="#7d6443" stroke-width="%s" stroke-dasharray="%s %s" transform="translate(0,%s)"/>'
                 '</g>' % (d, _f(pps * 2.1), d, _f(pps * 1.6), d, _f(pps * 0.07), _f(pps * 0.8), _f(pps * 0.3),
                           _f(-pps * 0.35), d, _f(pps * 0.07), _f(pps * 0.6), _f(pps * 0.4), _f(pps * 0.35)))
    if tr:
        wet = loops(lambda x, y: tr[y][x] == "w", w, h)
        if wet:
            wp = ring_path(organic(wet, seed, 0.35, 21), pps)
            o.append('<g class="swamp-water"><path d="%s" fill="#2f5560" fill-opacity="0.55" stroke="#2a3a1e" '
                     'stroke-opacity="0.6" stroke-width="%s" filter="url(#blur)"/>'
                     '<path d="%s" fill="#4d7f86" fill-opacity="0.75" stroke="#c8d8b0" stroke-opacity="0.5" '
                     'stroke-width="%s"/></g>' % (wp, _f(pps * 0.5), wp, _f(pps * 0.04)))
            o.append('<g class="ripples" stroke="#d8ead8" stroke-opacity="0.55" stroke-width="%s" fill="none" '
                     'stroke-linecap="round">' % _f(pps * 0.025))
            for y in range(h):
                for x in range(w):
                    if tr[y][x] == "w" and _h(seed, 54, y * 4099 + x) < 0.3:
                        cx, cy = (x + _h(seed, 55, y * 4099 + x)) * pps, (y + 0.5) * pps
                        o.append('<path d="M%s %s q%s %s %s 0"/>' % (_f(cx - pps * 0.2), _f(cy), _f(pps * 0.2),
                                                                    _f(-pps * 0.1), _f(pps * 0.4)))
            o.append("</g>")
        o.append('<g class="reeds" stroke="#4a5a24" stroke-width="%s" stroke-linecap="round">' % _f(max(1.0, pps * 0.025)))
        for y in range(h):
            for x in range(w):
                i = y * 4099 + x
                t = tr[y][x]
                edge = t != "w" and any(0 <= x + a < w and 0 <= y + b < h and tr[y + b][x + a] == "w"
                                        for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)))
                if not (t == "h" or edge) or g[y][x] != FLOOR or _h(seed, 56, i) > (0.7 if edge else 0.35):
                    continue
                for k in range(5):
                    bx = (x + 0.2 + 0.6 * _h(seed, 57, i * 7 + k)) * pps
                    by = (y + 0.4 + 0.5 * _h(seed, 58, i * 7 + k)) * pps
                    lean = (_h(seed, 59, i * 7 + k) - 0.5) * pps * 0.2
                    o.append('<line x1="%s" y1="%s" x2="%s" y2="%s"/>' % (_f(bx), _f(by), _f(bx + lean), _f(by - pps * 0.32)))
                    if k == 0:
                        o.append('<ellipse cx="%s" cy="%s" rx="%s" ry="%s" fill="#6b4a2a" stroke="none"/>'
                                 % (_f(bx + lean), _f(by - pps * 0.32), _f(pps * 0.03), _f(pps * 0.07)))
        o.append("</g>")
    # worn paths: darker dirt patches where the map has open lanes between ruins (just tufts and dirt scatter)
    o.append('<g class="tufts" stroke="%s" stroke-width="%s" stroke-linecap="round" stroke-opacity="0.55">'
             % (st["tuft"], _f(max(1.0, pps * 0.02))))
    for y in range(h):
        for x in range(w):
            i = y * 4099 + x
            if g[y][x] != FLOOR or _h(seed, 51, i) > 0.3:
                continue
            cx, cy = (x + _h(seed, 52, i)) * pps, (y + _h(seed, 53, i)) * pps
            for k in (-1, 0, 1):
                o.append('<line x1="%s" y1="%s" x2="%s" y2="%s"/>' % (_f(cx), _f(cy), _f(cx + k * pps * 0.06),
                                                                     _f(cy - pps * 0.12)))
    o.append("</g>")
    # ruined walls and boulders
    for ci, comp in enumerate(_components(g, w, h, WALLC)):
        if _is_wall_run(comp):
            o.append('<g class="ruin" filter="url(#drop)">')
            for (x, y) in comp:
                i = y * 4099 + x
                o.append('<rect x="%d" y="%d" width="%d" height="%d" fill="%s" fill-opacity="0.8"/>'
                         % (x * pps, y * pps, pps, pps, st["stonedk"]))
                rows = 3
                for r in range(rows):
                    off = (r % 2) * 0.5
                    for c in range(-1, 3):
                        bx = x + (c + off) * 0.5
                        bx0, bx1 = max(x, bx) + 0.03, min(x + 1, bx + 0.5) - 0.03
                        if bx1 - bx0 < 0.08:
                            continue
                        q = _h(seed, 61, i * 31 + r * 7 + c)
                        if q < 0.1:
                            continue        # a stone fallen out of the wall
                        tone = st["stonehi"] if q < 0.35 else (st["stone"] if q < 0.85 else st["stonemid"])
                        o.append('<rect x="%s" y="%s" width="%s" height="%s" rx="%s" fill="%s"/>'
                                 % (_f(bx0 * pps), _f((y + r / 3.0 + 0.03) * pps), _f((bx1 - bx0) * pps),
                                    _f(pps / 3.0 - 0.06 * pps), _f(pps * 0.04), tone))
            o.append("</g>")
            # fallen stones beside the wall
            o.append('<g class="fallen">')
            for (x, y) in comp:
                i = y * 4099 + x
                for k in range(2):
                    if _h(seed, 62, i * 3 + k) > 0.35:
                        continue
                    dx, dy = _h(seed, 63, i * 3 + k) * 2 - 0.5, _h(seed, 64, i * 3 + k) * 2 - 0.5
                    nx, ny = int(x + dx), int(y + dy)
                    if 0 <= nx < w and 0 <= ny < h and g[ny][nx] == FLOOR:
                        o += boulder((x + dx + 0.5) * pps, (y + dy + 0.5) * pps, pps * 0.13, seed, i * 3 + k, st)
            o.append("</g>")
        else:
            o.append('<g class="boulders">')
            for (x, y) in comp:
                i = y * 4099 + x
                o += boulder((x + 0.5) * pps, (y + 0.5) * pps, pps * 0.52, seed, i, st)
                if _h(seed, 44, i) < 0.6:
                    o += boulder((x + 0.2 + 0.6 * _h(seed, 45, i)) * pps, (y + 0.25 + 0.5 * _h(seed, 46, i)) * pps,
                                 pps * 0.2, seed, i + 7, st)
            o.append("</g>")
    # doors: wooden planks in the gap
    o.append('<g class="doors" filter="url(#drop)">')
    for y in range(h):
        for x in range(w):
            if g[y][x] != DOOR:
                continue
            lr = (x > 0 and g[y][x - 1] == WALLC) or (x < w - 1 and g[y][x + 1] == WALLC)
            lw, lh = (pps, pps * 0.32) if lr else (pps * 0.32, pps)
            cx, cy = (x + 0.5) * pps, (y + 0.5) * pps
            o.append('<rect x="%s" y="%s" width="%s" height="%s" fill="%s" stroke="%s" stroke-width="%s"/>'
                     % (_f(cx - lw / 2), _f(cy - lh / 2), _f(lw), _f(lh), st["door"], st["ink"], _f(pps * 0.025)))
            for k in (1, 2, 3):
                if lr:
                    o.append('<line x1="%s" y1="%s" x2="%s" y2="%s" stroke="%s" stroke-width="%s"/>'
                             % (_f(cx - lw / 2 + k * lw / 4), _f(cy - lh / 2), _f(cx - lw / 2 + k * lw / 4),
                                _f(cy + lh / 2), st["ink"], _f(pps * 0.015)))
                else:
                    o.append('<line x1="%s" y1="%s" x2="%s" y2="%s" stroke="%s" stroke-width="%s"/>'
                             % (_f(cx - lw / 2), _f(cy - lh / 2 + k * lh / 4), _f(cx + lw / 2),
                                _f(cy - lh / 2 + k * lh / 4), st["ink"], _f(pps * 0.015)))
    o.append("</g>")
    # tree canopies: shadow first, then clustered circles in three greens, then a light rim
    trees = [(x, y) for y in range(h) for x in range(w) if g[y][x] == TREE]
    if trees:
        o.append('<g class="tree-shadow" fill="#0d1a08" fill-opacity="0.38" filter="url(#blur)">')
        for x, y in trees:
            o.append('<circle cx="%s" cy="%s" r="%s"/>' % (_f((x + 0.62) * pps), _f((y + 0.68) * pps), _f(pps * 0.6)))
        o.append("</g>")
        o.append('<g class="canopy" stroke="%s" stroke-width="%s" stroke-opacity="0.6">' % (st["ink"], _f(pps * 0.02)))
        greens = st["canopy"]
        for x, y in trees:
            i = y * 4099 + x
            for k in range(6):
                a = 2 * math.pi * (k / 6.0 + _h(seed, 81, i))
                rr = pps * (0.22 + 0.06 * _h(seed, 82, i * 7 + k))
                d = pps * 0.24
                o.append('<circle cx="%s" cy="%s" r="%s" fill="%s"/>'
                         % (_f((x + 0.5) * pps + d * math.cos(a)), _f((y + 0.5) * pps + d * math.sin(a)), _f(rr),
                            greens[k % 2]))
            o.append('<circle cx="%s" cy="%s" r="%s" fill="%s" stroke="none"/>'
                     % (_f((x + 0.5) * pps), _f((y + 0.5) * pps), _f(pps * 0.28), greens[1]))
            o.append('<circle cx="%s" cy="%s" r="%s" fill="%s" stroke="none" fill-opacity="0.8"/>'
                     % (_f((x + 0.4) * pps), _f((y + 0.38) * pps), _f(pps * 0.14), greens[2]))
        o.append("</g>")
    marks = [(x, y) for p in gj.get("scatter", []) for x, y in p["points"] if g[y][x] == FLOOR]
    if marks:
        o.append('<g class="scatter" filter="url(#drop)">')
        for x, y in marks:
            i = y * 4099 + x
            for k in range(3):
                a = 2 * math.pi * (k / 3.0 + _h(seed, 91, i))
                o.append('<circle cx="%s" cy="%s" r="%s" fill="%s"/>'
                         % (_f((x + 0.5) * pps + pps * 0.1 * math.cos(a)), _f((y + 0.5) * pps + pps * 0.1 * math.sin(a)),
                            _f(pps * 0.14), st["canopy"][k % 3]))
        o.append("</g>")
    # torches: a warm pool of light and a small flame
    lights = gj.get("lights", [])
    if lights:
        o.append('<g class="torches">')
        for L in lights:
            cx, cy = L["x"] * pps, L["y"] * pps
            o.append('<circle cx="%s" cy="%s" r="%s" fill="url(#torch)" style="mix-blend-mode:screen"/>'
                     % (_f(cx), _f(cy), _f(pps * max(2.0, L.get("range", 4)) * 0.6)))
            o.append('<circle cx="%s" cy="%s" r="%s" fill="#3b2a1a"/>' % (_f(cx), _f(cy), _f(pps * 0.1)))
            o.append('<path d="M%s %s q%s %s 0 %s q%s %s 0 %s z" fill="#ffb347" stroke="#c0501a" stroke-width="%s"/>'
                     % (_f(cx), _f(cy - pps * 0.28), _f(pps * 0.14), _f(pps * 0.14), _f(pps * 0.28), _f(-pps * 0.14),
                        _f(-pps * 0.14), _f(-pps * 0.28), _f(pps * 0.015)))
        o.append("</g>")
    o.append('<g class="grid" stroke="%s" stroke-opacity="%s" stroke-width="%s">' % (st["grid"], st["grid_op"],
                                                                                   _f(max(1.0, pps * 0.012))))
    for x in range(w + 1):
        o.append('<line x1="%d" y1="0" x2="%d" y2="%d"/>' % (x * pps, x * pps, H))
    for y in range(h + 1):
        o.append('<line x1="0" y1="%d" x2="%d" y2="%d"/>' % (y * pps, W, y * pps))
    o.append("</g>")
    o.append('<rect class="vignette" width="100%%" height="100%%" fill="none" stroke="#000" stroke-opacity="0.25" '
             'stroke-width="%s" filter="url(#blur)"/>' % _f(pps * 0.6))
    return o, [(rc["name"], W / 2, pps * 0.75, max(14.0, pps * 0.6))], W, H
