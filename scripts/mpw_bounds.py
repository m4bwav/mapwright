"""Plate boundaries drawn by hand: loose lines tidied into closed plates, and motions that suit them (wishlist W12).

Lines are in map units of 1000 along the longer side, y down. A line may carry a kind: closing, parting or sliding.
  close     an end near another line or the edge is joined to it; one further off is carried straight on to what it meets
  split     two neighbouring cells part when a line passes between them, so a plate is what the lines enclose
  motion    one velocity for each plate, searched for so that most of the lines get the kind asked for; where none is
            asked, by what the land says
The kind on the map follows from those motions. Where it is not the kind asked for, the line is reported: a plate moves
one way only, so some wishes cannot all be true. Plates shift and do not turn. Standard library only.
"""
import math
import random

import mpw_plates as P

VERSION = "hand-1"
KINDS = dict(closing="convergent", parting="divergent", sliding="transform")
SNAP = 60.0             # an end this near to another line or the edge is joined to it
LOOK = 30.0             # an end goes on in the direction of its last stretch of this length
SLIVER = 0.003          # share of the map below which an enclosed scrap joins the plate beside it
MOST = 40
STARTS, TRIES = 20, 100    # how often the search for motions begins anew, and nudges of each plate
AGREE = 0.7             # part of a line that must have the kind asked for, or it is reported


def parse(text):
    """'closing:120,300 400,350' as (kind or None, points)."""
    kind, _, rest = text.rpartition(":")
    kind = kind.strip() or None
    if kind is not None and kind not in KINDS:
        raise ValueError("a boundary is closing, parting or sliding, not %r" % kind)
    try:
        pts = [tuple(float(v) for v in p.split(",")) for p in rest.split()]
        if len(pts) < 2 or any(len(p) != 2 or not all(math.isfinite(v) for v in p) for p in pts):
            raise ValueError
    except ValueError:
        raise ValueError("a boundary wants two points or more: \"closing:120,300 400,350\", got %r" % text)
    return kind, pts


def from_geojson(data):
    """Lines and rings of a GeoJSON in the metres of features.geojson, or in map units when the file says so."""
    if not isinstance(data, dict) or data.get("type") != "FeatureCollection":
        raise ValueError("the lines want a GeoJSON FeatureCollection")
    own, out = (data.get("mapwright") or {}).get("coordinates") == "map", []
    for f in data.get("features") or ():
        g, kind = f.get("geometry") or {}, (f.get("properties") or {}).get("kind")
        parts = dict(LineString=lambda c: [c], MultiLineString=lambda c: c, Polygon=lambda c: c,
                     MultiPolygon=lambda c: [r for p in c for r in p]).get(g.get("type"))
        if parts:
            out += [(kind if kind in KINDS else None, [(p[0], p[1]) if own else (p[0] / 1000.0, 1000.0 - p[1] / 1000.0) for p in line])
                    for line in parts(g["coordinates"]) if len(line) > 1]
    if not out:
        raise ValueError("no lines in that file")
    return out


def _near(p, a, b):
    """The point of the stretch a-b nearest to p, its distance and its place along it."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    n = dx * dx + dy * dy
    t = min(1.0, max(0.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / n)) if n else 0.0
    q = (a[0] + t * dx, a[1] + t * dy)
    return math.hypot(p[0] - q[0], p[1] - q[1]), q, t


def _cross(p, d, a, b):
    """How far along the ray p + s d the stretch a-b is met, or None. d has length 1."""
    ex, ey = b[0] - a[0], b[1] - a[1]
    det = ex * d[1] - ey * d[0]
    if abs(det) < 1e-12:
        return None
    s = (ex * (a[1] - p[1]) - ey * (a[0] - p[0])) / det
    t = (d[0] * (a[1] - p[1]) - d[1] * (a[0] - p[0])) / det
    return s if s > 1e-9 and -1e-9 <= t <= 1 + 1e-9 else None


def _length(line):
    return sum(math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(line, line[1:]))


def _back(line, far):
    """The last stretch of a line, `far` long: its points from the end backwards, the last one cut to length."""
    out, left = [line[-1]], far
    for b, a in zip(line[::-1], line[-2::-1]):
        n = math.hypot(b[0] - a[0], b[1] - a[1])
        if n >= left:
            return out + [(b[0] + (a[0] - b[0]) * left / n, b[1] + (a[1] - b[1]) * left / n)] if n else out
        out.append(a)
        left -= n
    return out


def close(lines, box):
    """Join every loose end to a line or the edge: (lines, [dict(line, at, to, length, how)])."""
    x0, y0, x1, y1 = box
    lines, done = [[tuple(p) for p in line] for line in lines], []
    for k in range(len(lines)):
        for end in (1, 0):
            line = lines[k] if end else lines[k][::-1]
            p, own = line[-1], _length(line)
            if not (x0 < p[0] < x1 and y0 < p[1] < y1) or math.hypot(p[0] - line[0][0], p[1] - line[0][1]) < 0.05:      # out, or a ring
                continue
            others = [(j, a, b) for j, o in enumerate(lines) if j != k for a, b in zip(o, o[1:])]
            best = min((p[0] - x0, (x0, p[1])), (x1 - p[0], (x1, p[1])), (p[1] - y0, (p[0], y0)), (y1 - p[1], (p[0], y1)))
            rim, back = best[0], lambda q: math.hypot(q[0] - line[0][0], q[1] - line[0][1]) < 0.5 * own      # back on its own start
            for _, a, b in others:
                d, q, _ = _near(p, a, b)
                if d < best[0] and not back(q):
                    best = (d, q)
            for o in [q for j, q in enumerate(lines) if j != k] + ([line] if own > 3 * SNAP else []):   # rather the end of a line
                for q in ([o[0], o[-1]] if o is not line else [o[0]]):
                    d = math.hypot(p[0] - q[0], p[1] - q[1])
                    if d < best[0] or d <= min(SNAP, 1.6 * best[0]) and d < rim and (o is line or not back(q)):
                        best = (d, q)
            over, run, tail = None, 0.0, _back(line, min(SNAP, 0.7 * own))      # how far it has run on over another line
            for a, b in zip(tail, tail[1:]):
                n = math.hypot(b[0] - a[0], b[1] - a[1])
                d = ((b[0] - a[0]) / n, (b[1] - a[1]) / n) if n else (1.0, 0.0)
                hit = [0.0 if _near(a, u, v)[0] < 0.05 else s for _, u, v in others for s in (_cross(a, d, u, v),)
                       if _near(a, u, v)[0] < 0.05 or s is not None and s <= n]
                if hit:
                    over = run + min(hit)
                    break
                run += n
            if over is not None and over <= best[0] + 0.05:     # it ends there; the rest hangs loose and parts nothing
                continue
            how = "joined"
            if best[0] > SNAP:
                how = "carried on"
                q = _back(line, LOOK)[-1]
                n = math.hypot(p[0] - q[0], p[1] - q[1])
                if n < 1e-9:
                    q, n = line[0], math.hypot(p[0] - line[0][0], p[1] - line[0][1]) or 1.0
                d = ((p[0] - q[0]) / n, (p[1] - q[1]) / n)
                edge = [(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0)]
                mine = [(k, a, b) for a, b in zip(line, line[1:-1])]          # it may also run into itself
                s = min([1e9] + [v for v in (_cross(p, d, a, b) for _, a, b in others + mine + [(k, a, b) for a, b in zip(edge, edge[1:])]) if v])
                if s >= 1e9:
                    continue
                best = (s, (p[0] + s * d[0], p[1] + s * d[1]))
            s, q = best
            if s < 0.05:
                continue
            line = line + [(q[0] + (q[0] - p[0]) / s * 0.05, q[1] + (q[1] - p[1]) / s * 0.05)]     # a touch further, so the two surely cross
            lines[k] = line if end else line[::-1]
            done.append(dict(line=k + 1, at=[round(p[0], 1), round(p[1], 1)], to=[round(q[0], 1), round(q[1], 1)],
                             length=round(s, 1), how=how))
    return lines, done


def walls(lines, m):
    """{(cell, cell to its right or below): line} for every pair of neighbours that a line passes between."""
    nx, ny, sp, ox, oy = m["nx"], m["ny"], m["sp"], m["gx0"], m["gy0"]
    out = {}
    for k, line in enumerate(lines):
        # in cells, middles on whole numbers; the odd shift keeps a line from running through a middle
        pts = [(x / sp - ox - 0.5 + 0.000137, y / sp - oy - 0.5 + 0.000291) for x, y in line]
        for (ax, ay), (bx, by) in zip(pts, pts[1:]):
            for (a, b, c, d, wide, high, step) in ((ax, ay, bx, by, nx, ny, 1), (ay, ax, by, bx, ny, nx, 0)):
                if b == d:
                    continue
                for j in range(max(0, int(math.ceil(min(b, d)))), min(high - 1, int(math.ceil(max(b, d))) - 1) + 1):
                    i = int(math.floor(a + (c - a) * (j - b) / (d - b)))
                    if 0 <= i < wide - 1:
                        out[(j * nx + i, j * nx + i + 1) if step else (i * nx + j, (i + 1) * nx + j)] = k
    return out


def split(wall, m):
    """(plate of every cell, scraps joined to a neighbour)."""
    nx, ny = m["nx"], m["ny"]
    n = nx * ny
    lab, parts = [-1] * n, []
    for c in range(n):
        if lab[c] >= 0:
            continue
        lab[c], todo, part = len(parts), [c], [c]
        while todo:
            t = todo.pop()
            i = t % nx
            for o in (t + 1 if i < nx - 1 else -1, t - 1 if i else -1, t + nx, t - nx):
                if 0 <= o < n and lab[o] < 0 and (min(t, o), max(t, o)) not in wall:
                    lab[o] = lab[c]
                    todo.append(o)
                    part.append(o)
        parts.append(part)
    scraps = 0
    for part in sorted(parts, key=lambda p: (len(p), p[0])):
        if len(part) >= SLIVER * n:
            break
        own = lab[part[0]]
        whole = [c for c in range(n) if lab[c] == own]          # smaller scraps may have joined it already
        if len(whole) >= SLIVER * n:
            continue
        votes = {}
        for t in whole:
            i = t % nx
            for o in (t + 1 if i < nx - 1 else -1, t - 1 if i else -1, t + nx, t - nx):
                if 0 <= o < n and lab[o] != own:
                    votes[lab[o]] = votes.get(lab[o], 0) + 1
        if votes:
            to = max(votes, key=lambda p: (votes[p], -p))
            for t in whole:
                lab[t] = to
            scraps += 1
    names = {}
    return [names.setdefault(p, len(names)) for p in lab], scraps


def search(edges, line, kinds, want, vel, seed):
    """Motions that give as much of the lines as possible the kind asked for; where none is asked, the land has a small say.

    The kind is a yes or no, so no equation gives it: every plate is nudged many times, from the least squares answer and
    from motions drawn at random, and what scores best is kept. Edges of one line that face the same way count as one."""
    group = {}
    for (_, _, pair, u, v), k, kind, (t, w) in zip(edges, line, kinds, want):
        a = int(round(math.atan2(v, u) / math.pi * 18)) % 36
        t = KINDS[kind] if kind else "convergent" if t > 0.2 else "divergent" if t < -0.2 else None
        if t:
            key = (pair, a, t)
            group[key] = group.get(key, 0.0) + (1.0 if kind else 0.15 * min(1.0, w))
    rows = [(p, q, math.cos(a * math.pi / 18), math.sin(a * math.pi / 18), t, w) for ((p, q), a, t), w in sorted(group.items())]
    pairs = sorted({e[2] for e in edges})

    def score(v):
        speed = {(p, q): math.hypot(v[p][0] - v[q][0], v[p][1] - v[q][1]) for p, q in pairs}
        top, s = max(max(speed.values()), 1e-9), 0.0
        for p, q, x, y, t, w in rows:
            n = speed[(p, q)]
            c = (v[p][0] - v[q][0]) * x + (v[p][1] - v[q][1]) * y
            got = "transform" if n < 0.06 * top or abs(c) < 0.45 * n else "convergent" if c > 0 else "divergent"
            if got == t:                                        # clear of the limits is a little better than just inside
                s += w * (1.0 + 0.1 * (min(1.0, abs(c) / (n or 1.0)) if t != "transform" else 1.0 - abs(c) / (n or 1.0)))
        return round(s, 6)                                      # so that the last digit of a machine decides nothing
    vel = [[round(c, 6) for c in v] for v in vel]
    R, count, best = random.Random("plates by hand %s" % seed), len(vel), (score(vel), vel)
    for start in range(STARTS):
        v = [list(p) for p in vel] if start == 0 else [[round(R.gauss(0, 0.6), 6), round(R.gauss(0, 0.6), 6)] for _ in range(count)]
        s = score(v)
        for step in range(TRIES * count):
            k, wide = step % count, 0.8 * 0.05 ** (step / float(TRIES * count))
            old = v[k]
            v[k] = [round(old[0] + R.gauss(0, wide), 6), round(old[1] + R.gauss(0, wide), 6)]
            t = score(v)
            if t >= s:
                s = t
            else:
                v[k] = old
        if s > best[0] + 1e-9:
            best = (s, [list(p) for p in v])
    mean = [sum(p[i] for p in best[1]) / count for i in (0, 1)]                 # only the differences matter
    best = [[p[0] - mean[0], p[1] - mean[1]] for p in best[1]]
    big = max([math.hypot(*p) for p in best] + [1e-9])
    return [[p[0] / big, p[1] / big] for p in best]


def plates(m, seed, asked):
    """Plates from drawn lines [(kind or None, points)]: what mpw_plates.fit gives, with `lines` and `ends` beside it."""
    nx, ny, sp, ox, oy = m["nx"], m["ny"], m["sp"], m["gx0"], m["gy0"]
    box = (ox * sp, oy * sp, (ox + nx) * sp, (oy + ny) * sp)
    for k, (_, line) in enumerate(asked):
        if any(not (box[0] - SNAP <= x <= box[2] + SNAP and box[1] - SNAP <= y <= box[3] + SNAP) for x, y in line):
            raise ValueError("line %d leaves the map, which is %.0f by %.0f units" % (k + 1, box[2] - box[0], box[3] - box[1]))
    lines, ends = close([line for _, line in asked], box)
    lines = [[(round(x, 2), round(y, 2)) for x, y in line] for line in lines]       # as they are written, so check sees the same
    wall = walls(lines, m)
    lab, scraps = split(wall, m)
    count = max(lab) + 1
    if count < 2:
        raise ValueError("the lines part no plates: draw one from edge to edge, or a ring")
    if count > MOST:
        raise ValueError("%d plates are too many; %d at most" % (count, MOST))
    _, belt, _, to_land = P.evidence(m, seed)
    edges = P.edges_of(lab, m)
    kinds = [asked[wall[(a, b)]][0] for a, b, _, _, _ in edges]
    want = [w if k is None else (dict(closing=1.0, parting=-0.7, sliding=0.0)[k], 2.0)
            for w, k in zip(P.asked(m, edges, belt, to_land), kinds)]
    vel = P.motions(edges, want, count)
    if any(kinds):
        vel = search(edges, [wall[e[:2]] for e in edges], kinds, want, vel, seed)
    f = P.finish(m, seed, lab, edges, vel, belt, to_land)
    f["lines"], f["ends"], f["scraps"] = report(asked, lines, wall, edges, f), ends, scraps
    return f


def report(asked, lines, wall, edges, f):
    """What became of every line: its plates, its kinds in percent, and why it is not what was asked for."""
    kind = {(a, b): bd["type"] for bd in f["bounds"] for a, b, _ in bd["edges"]}
    word = {v: k for k, v in KINDS.items()}
    out = []
    for k, (want, _) in enumerate(asked):
        mine = [e for e in edges if wall[e[:2]] == k]
        row = dict(points=[[round(x, 2), round(y, 2)] for x, y in lines[k]], asked=want, plates=sorted({p for e in mine for p in e[2]}))
        n = float(len(mine) or 1)
        row["became"] = {t: int(round(100 * sum(word[kind[e[:2]]] == t for e in mine) / n)) for t in KINDS} if mine else {}
        if want and mine and row["became"][want] < 100 * AGREE:
            pairs = {}
            for e in mine:
                pairs.setdefault(e[2], []).append(e)
            bend = min(math.hypot(sum(e[3] for e in v), sum(e[4] for e in v)) / len(v) for v in pairs.values() if 2 * len(v) >= len(mine) / len(pairs))
            row["why"] = "turns" if bend < 0.75 and want != "sliding" or bend < 0.9 and want == "sliding" else "others"
        out.append(row)
    return out


def said(r):
    """What became of the drawn boundaries, in sentences."""
    out = ["line %d: its end at %g,%g was %s to %g,%g, %g units" % (e["line"], *e["at"], e["how"], *e["to"], e["length"]) for e in r["ends"]]
    if r["scraps"]:
        out.append("scraps under %g percent of the map, joined to the plate beside: %d" % (100 * SLIVER, r["scraps"]))
    for k, row in enumerate(r["lines"]):
        if not row["became"]:
            out.append("note: line %d parts no plates: it encloses nothing" % (k + 1))
            continue
        out.append("line %d between plates %s: %s" % (k + 1, ", ".join(P.letter(p) for p in row["plates"]), ", ".join(
            "%d percent %s" % (v, t) for t, v in sorted(row["became"].items(), key=lambda t: -t[1]) if v)))
        if "why" in row:
            out.append("note: line %d is not %s all along. %s" % (k + 1, row["asked"], (
                "It turns too much: a plate moves one way, so it cannot do the same on every side" if row["why"] == "turns" else
                "No motion was found that suits all the lines of these plates; change one of them, or leave a kind out")))
    return out + ["the kinds follow from one motion for each plate; plates shift here, they do not turn"]


def thinned(line, far):
    """The bends of a line; points nearer than `far` to the straight between them are dropped."""
    if len(line) < 3:
        return list(line)
    d, k = max((_near(p, line[0], line[-1])[0], i) for i, p in enumerate(line[1:-1], 1))
    return [line[0], line[-1]] if d <= far and line[0] != line[-1] else thinned(line[:k + 1], far)[:-1] + thinned(line[k:], far)
