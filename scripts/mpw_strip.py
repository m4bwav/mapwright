"""mapwright strips: one map at several times, and its plates at the end with the sea floor by age. Standard library only.

Used by `gen drift`, forward and back. Every stage is a small shaded picture of the heights with the plate boundaries over it; the
letters lie on the land each plate started with, so a piece of land can be followed from stage to stage."""
import base64
import html
import math
import os

import mpw_gen as G
import mpw_plates as P

FRAMES = 6
COLUMNS = 3
WIDE = 330.0            # width of one stage on the page
GROUND = ((0.0, (124, 160, 98)), (0.25, (156, 180, 112)), (0.8, (206, 196, 136)), (1.6, (186, 148, 102)), (3.0, (148, 116, 98)), (4.6, (240, 238, 234)))
WATER = ((0.0, (196, 225, 234)), (0.9, (158, 204, 222)), (2.6, (112, 168, 203)), (4.4, (72, 130, 178)), (6.4, (44, 90, 142)))
AGES = ((10, "#f6dba4"), (30, "#dfe3ae"), (60, "#a8d2bc"), (90, "#73b4c5"), (120, "#4c88b6"), (1e9, "#38619b"))
SHELF = "#d3e8ef"


def _table(stops, step):
    """Colours for 0, step, 2 * step ... between the stops."""
    out, v = [], 0.0
    while v <= stops[-1][0]:
        for (a, p), (b, q) in zip(stops, stops[1:]):
            if v <= b:
                out.append(tuple(x + (y - x) * (v - a) / (b - a) for x, y in zip(p, q)))
                break
        v += step
    return out


def picture(nx, ny, z, wide=250, plain=None):
    """RGB PNG of heights (km above the sea, one for each cell), lit from the north-west. plain: one colour for all land."""
    k = max(1, int(math.ceil(wide / float(nx))))

    def spots(n):
        out = []
        for p in range(n * k):
            f = min(n - 1.0, max(0.0, (p + 0.5) / k - 0.5))
            i = min(n - 2, int(f))
            out.append((i, f - i))
        return out
    cols, step = spots(nx), 0.02
    land, sea = [plain] if plain else _table(GROUND, step), _table(WATER, step)
    top, low = len(land) - 1, len(sea) - 1

    def smooth(v):
        rows = []
        for j, t in spots(ny):
            mix = [a + (b - a) * t for a, b in zip(v[j * nx:(j + 1) * nx], v[(j + 1) * nx:(j + 2) * nx])]
            rows.append([mix[i] + (mix[i + 1] - mix[i]) * s for i, s in cols])
        return rows
    H, side = smooth(z), smooth([max(-1.0, min(1.0, v / 0.25)) for v in z])     # the coast runs midway between land and sea cells
    out, n = [], len(cols)
    for y, (row, wet) in enumerate(zip(H, side)):
        up, down = H[max(0, y - 1)], H[min(len(H) - 1, y + 1)]
        line = []
        for x in range(n):
            v = row[x]
            if wet[x] < 0:
                line += [int(c) for c in sea[min(low, int(-min(0.0, v) / step))]]
            else:
                s = 1.0 + max(-0.3, min(0.25, 0.22 * k * (row[min(n - 1, x + 1)] - row[max(0, x - 1)] + down[x] - up[x])))
                line += [min(255, int(c * s)) for c in land[min(top, int(max(0.0, v) / step))]]
        out.append(line)
    return G.png_bytes(n, len(H), out, 8, 2)


def _grid(dj, z):
    """The mesh as the plate drawing wants it, with the heights of the run."""
    import mpw_import
    q = dj["start"]["mesh"]
    M = mpw_import.make_mesh(q["seed"], *q["frame"], q["cells"])
    H = [v / G.ELEV_LAND if v >= 0 else v / G.ELEV_SEA for v in z]
    return M, dict(nx=M["nx"], ny=M["ny"], sp=M["sp"], gx0=M["gx0"], gy0=M["gy0"], x=M["X"], y=M["Y"], ocean=[v < 0 for v in z], h=H)


def when(t):
    """A time in words, in million years from today."""
    near = lambda v: "%g million years" % round(v, 1 if v < 10 else 0)      # noqa: E731
    return "today" if abs(t) < 0.05 else "in " + near(t) if t > 0 else near(-t) + " ago"


def dated(title, t):
    """The title of a map with its time, in million years from today."""
    return "%s, another today" % title if abs(t) < 0.05 else "%s, %s" % (title, when(t)) if t < 0 else "%s in %g million years" % (title, round(t, 1))


def label(dj, t):
    """The time of a stage in words."""
    return when(t + dj["from"]["before"] if dj["from"] else t - dj["start"]["myr"])


def strip(dj, stages, m, title):
    """The page of a run forward."""
    def lines(f):
        edges, groups = P.edges_of(f["who"], m), {}
        for (a, b, _, _, _), kind in zip(edges, P.kinds_of(edges, f["vel"])[0]):
            groups.setdefault(kind, []).append((a, b, 0))
        return [(kind, P.INK[kind] if kind != "divergent" else "#fff", "1.5" if kind != "transform" else "1", "", groups[kind]) for kind in sorted(groups)]
    return page(stages, m, title, lines, lambda f: label(dj, f["t"]), [(P.INK["convergent"], "", "plates close"), ("#fff", "", "plates part"),
                                                                       (P.INK["transform"], "", "plates slide past")], "letters: the land each plate started with")


def page(stages, m, title, lines, said, key, foot, more="", clear=False, frame=None):
    """All stages on one page. lines(stage): [(kind, colour, width, dashes, edges)]. said(stage): its time in words. key: [(colour,
    dashes, text)]. foot: a note at the right of the key. more: a line below it. clear: letters keep off the edge and the time. Stages that say
    which cells lie `inside` show the whole globe as an oval, and how `deep` inland a cell lies says where a letter goes. frame: left, top,
    right and bottom of a box on the last stage, as shares of its width and height."""
    oval = "inside" in stages[0]
    nx, ny, sp = m["nx"], m["ny"], m["sp"]
    s = WIDE / (nx * sp)
    high, gap, over = ny * sp * s, 12.0, 24.0 if oval else 0.0
    rows = -(-len(stages) // COLUMNS)
    W, H = COLUMNS * WIDE + (COLUMNS + 1) * gap, 54 + rows * (high + gap + over) + 40 + (20 if more else 0)
    dash = lambda v: ' stroke-dasharray="%s"' % v if v else ""      # noqa: E731
    o = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d" width="%d" height="%d" role="img" aria-label="%s">' % (
        W, H, W, H, html.escape("stages of " + title, quote=True)),
        '<rect width="100%" height="100%" fill="#fff"/>',
        '<g font-family="sans-serif" fill="#222"><text x="%.1f" y="32" font-size="19">%s</text>' % (gap, html.escape(title))]
    ring = '<ellipse cx="%.2f" cy="%.2f" rx="%.2f" ry="%.2f"' % (WIDE / 2, high / 2, WIDE / 2 - 0.5, high / 2 - 0.5)
    o += ['<clipPath id="oval">%s/></clipPath>' % ring] * oval
    for k, f in enumerate(stages):
        x, y = gap + (k % COLUMNS) * (WIDE + gap), 48 + over + k // COLUMNS * (high + gap + over)
        png = base64.b64encode(picture(nx, ny, f["z"])).decode("ascii")
        o += ['<text class="when" x="%.1f" y="%.1f" font-size="14" text-anchor="middle">%s</text>' % (x + WIDE / 2, y - 7, said(f))] * oval
        o.append('<svg class="stage" x="%.1f" y="%.1f" width="%.1f" height="%.1f" viewBox="0 0 %.2f %.2f">%s<image href="data:image/png;base64,%s" '
                 'width="%.2f" height="%.2f" preserveAspectRatio="none"/>' % (x, y, WIDE, high, WIDE, high, '<g clip-path="url(#oval)">' * oval, png, WIDE, high))
        for kind, ink, thick, dashes, edges in lines(f):
            d = "".join("M" + "L".join("%.1f %.1f" % ((px - m["gx0"] * sp) * s, (py - m["gy0"] * sp) * s) for px, py in line)
                        for line in P.lines_of(edges, m))
            o.append('<path class="%s" d="%s" fill="none" stroke="%s" stroke-width="%s"%s stroke-opacity="0.85"/>' % (kind, d, ink, thick, dash(dashes)))
        o += ["</g>"] * oval
        if frame and f is stages[-1]:
            o.append('<path class="frame" d="M%.1f %.1fH%.1fV%.1fH%.1fZ" fill="none" stroke="#222" stroke-width="1.5" stroke-dasharray="6 4"/>' % (
                frame[0] * WIDE, frame[1] * high, frame[2] * WIDE, frame[3] * high, frame[0] * WIDE))
        spots = {}
        for c, (h, v) in enumerate(zip(f["z"], f["root"])):
            if h >= 0 and v >= 0:
                spots.setdefault(v, []).append(c)
        for p, cells in sorted(spots.items()):
            if len(cells) < 0.004 * nx * ny:
                continue
            a, b = sum(c % nx for c in cells) / len(cells), sum(c // nx for c in cells) / len(cells)
            free = lambda c: 10 < (c % nx + 0.5) * sp * s < WIDE - 10 and (34 if (c % nx + 0.5) * sp * s < 24 + 7 * len(said(f)) else 12) < (c // nx + 0.5) * sp * s < high - 10      # noqa: B023, E731, E501
            if oval:                                # well inland, and not where the oval ends
                free = lambda c: math.hypot((c % nx + 0.5) * 2 / nx - 1, (c // nx + 0.5) * 2 / ny - 1) < 0.92      # noqa: E731
            cells = [c for c in cells if free(c)] or cells if clear else cells
            c = min(cells, key=lambda c: (-min(400.0, f["deep"][c]) if oval else 0.0, (c % nx - a) ** 2 + (c // nx - b) ** 2, c))
            o.append('<text class="plate" x="%.1f" y="%.1f" font-size="15" font-weight="bold" text-anchor="middle" stroke="#fff" stroke-width="3" '
                     'paint-order="stroke">%s</text>' % ((c % nx + 0.5) * sp * s, (c // nx + 0.5) * sp * s + 5, P.letter(p)))
        o.append(ring + ' fill="none" stroke="#555"/></svg>' if oval else '<text class="when" x="8" y="19" font-size="14" stroke="#fff" stroke-width="3.4" paint-order="stroke">%s</text>'
                 '<rect width="%.2f" height="%.2f" fill="none" stroke="#555"/></svg>' % (said(f), WIDE, high))
    x, y = gap, H - (38 if more else 18)
    for ink, dashes, text in key:
        o.append('<path d="M%.1f %.1fh34" stroke="#7fa9c4" stroke-width="7"/><path d="M%.1f %.1fh34" stroke="%s" stroke-width="2"%s/>'
                 '<text x="%.1f" y="%.1f" font-size="13">%s</text>' % (x, y - 4, x, y - 4, ink, dash(dashes), x + 42, y, text))
        x += 60 + 7.0 * len(text)
    o.append('<text x="%.1f" y="%.1f" font-size="13" text-anchor="end" fill="#666">%s</text>%s</g></svg>' % (
        W - gap, y, foot, '<text x="%.1f" y="%.1f" font-size="13">%s</text>' % (gap, y + 20, html.escape(more)) if more else ""))
    return "\n".join(o) + "\n"


def plates(dj, m):
    """The plates at the end of a run as mpw_plates draws them, each in one piece; joined plates carry all their letters."""
    from mpw_drift import RISE, SEA_T
    nx, ny, end = m["nx"], m["ny"], dj["end"]
    lab = P.whole(end["plate"][:], nx, ny)
    votes = {}
    for new, old in zip(lab, end["plate"]):
        votes.setdefault(new, {})[old] = votes.get(new, {}).get(old, 0) + 1
    old = [max(votes[k], key=lambda t: (votes[k][t], -t)) for k in range(len(votes))]
    boss = list(range(len(end["velocity"])))
    for e in dj["events"]:
        if e["kind"] == "join":
            boss = [e["plates"][0] if b == e["plates"][1] else b for b in boss]
    top = max([math.hypot(*end["velocity"][p]) for p in old] + [1e-9])
    vel = [[end["velocity"][p][0] / top, end["velocity"][p][1] / top] for p in old]
    belt = [min(1.0, min(f + a, max(0.0, t - SEA_T)) / RISE / 4.0) for f, a, t in zip(end["fold"], end["arc"], end["thick"])] if "fold" in end else [
        min(1.0, max(0.0, t - SEA_T) / RISE / 4.0) for t in end["thick"]]           # a run back in time knows no belts, only high ground
    to_land, _ = P.spread([c for c, wet in enumerate(m["ocean"]) if not wet], nx, ny, m["sp"])
    f = P.finish(m, dj["start"]["seed"], lab, P.edges_of(lab, m), vel, belt, to_land)
    under = {}
    for e in dj["events"]:                          # between two sea floors the run knows which went under
        if e["kind"] == "under":
            key = tuple(boss[v] for v in e["plates"])
            under[key] = under.get(key, 0) + e["cells"]
    for b in f["bounds"]:
        p, q = (old[k] for k in b["plates"])
        if b["type"] == "convergent" and b["setting"] == "ocean-ocean" and under.get((p, q), 0) != under.get((q, p), 0):
            b["subducting"] = b["plates"][1 if under.get((p, q), 0) > under.get((q, p), 0) else 0]
    over = {b["plates"][0 if b["subducting"] == b["plates"][1] else 1] for b in f["bounds"] if b["subducting"] is not None}
    f["volcanoes"] = [c for c in volcanoes(dj, m) if lab[c] in over]
    f["letters"] = ["".join(P.letter(k) for k, b in enumerate(boss) if b == p) for p in old]
    return f


def volcanoes(dj, m, gap=30.0):
    """Where the arcs still grew in the last three million years, the strongest first and some way apart."""
    end, out = dj["end"], []
    if "arc" not in end:
        return out
    live = [c for c, (v, t) in enumerate(zip(end["arc"], end["when"])) if v > 1.5 and t > dj["start"]["myr"] - 3.0 and v > end["fold"][c]]
    for c in sorted(live, key=lambda c: (-end["arc"][c], c)):
        if all(math.hypot(m["x"][c] - m["x"][o], m["y"][c] - m["y"][o]) >= gap for o in out):
            out.append(c)
    return sorted(out)


def floor(dj):
    """Colour of every cell under the sea: by age, or that of flooded land."""
    from mpw_drift import LIGHT
    end = dj["end"]
    return [SHELF if t >= LIGHT else next(ink for top, ink in AGES if a < top) for t, a in zip(end["thick"], end["age"])]


def age_key():
    low, out = 0, [(SHELF, "flooded land")]
    for top, ink in AGES:
        out.append((ink, "%d to %d" % (low, top) if top < 1e9 else "older"))
        low = top
    return out


def plate_map(dj, m, coast, title, f=None):
    """(width, height, body) of the plate map with the sea floor by age."""
    return P.draw(m, f or plates(dj, m), coast, title, "Plates of %s", "sea floor by age in million years; arrows show motion", floor(dj), age_key())


def write(out, dj, stages, title, z):
    """history.svg and plates.svg of a run."""
    M, m = _grid(dj, z)
    with open(os.path.join(out, "history.svg"), "w", encoding="utf-8", newline="\n") as f:
        f.write(strip(dj, stages, m, title))
    w, h, body = plate_map(dj, m, G.coast_lines(M["X"], M["Y"], m["h"], M["tris"]), title)
    with open(os.path.join(out, "plates.svg"), "w", encoding="utf-8", newline="\n") as f:
        f.write('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d" width="%d" height="%d" role="img" aria-label="plate map">'
                '<rect width="100%%" height="100%%" fill="#fff"/>\n%s\n</svg>\n' % (w, h, w, h, body))
