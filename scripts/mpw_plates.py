"""mapwright plate fit: present-day plates that would explain a map someone else drew (wishlist W5). Standard library only.

The land is read as evidence of where plates meet, with rules of thumb from plate tectonics:
  a range inland          two plates pushing together along its crest
  a range near a coast    the sea floor going under the land, so the boundary lies off that coast
  open sea far from land  a ridge where plates part, midway between the coasts
  lowland and shelf       the inside of a plate
Plates are then grown from the quiet areas until they meet on the evidence (a watershed), weak boundaries are dropped,
and one motion for each plate is solved by least squares so that the boundaries close, open or slide as the land asks.
The type of each stretch of boundary follows from those motions, not from the evidence directly.

It is one plausible answer among many. Distances are in map units of 1000 along the longer side.
"""
import heapq
import math

import mpw_gen as G

VERSION = "fit-1"
NEAR = 55.0             # a crest nearer than this to the sea is a coastal range ...
FAR = 100.0             # ... and one further than this is an inland one; between them, some of each
OFF = 14.0              # how far off the coast the trench lies
PEAK = 700.0            # metres: lower land never counts as a range
RIDGE = 0.42            # evidence of a mid-ocean ridge against 1.0 for a high range
WEAK = 0.20             # a boundary needs this much evidence on average, or its plates are joined
ARC = 0.7              # strength of a long narrow island as a sign of an arc
TINY = 0.012            # share of the map below which a plate is joined to a neighbour
MOST = 14
SMALL_SEA = 0.004       # seas smaller than this share of the map do not carry a boundary off their coast


def blur(v, nx, ny, r, times=2):
    """Box blur, twice, on the grid."""
    for _ in range(times):
        for w, h, step, jump in ((nx, ny, 1, nx), (ny, nx, nx, 1)):
            out = [0.0] * len(v)
            for j in range(h):
                o = j * jump
                run = sum(v[o + min(w - 1, max(0, i)) * step] for i in range(-r, r + 1))
                for i in range(w):
                    out[o + i * step] = run / (2 * r + 1)
                    run += v[o + min(w - 1, i + r + 1) * step] - v[o + max(0, i - r) * step]
            v = out
    return v


def around(c, nx, ny):
    i, j = c % nx, c // nx
    for a, b, d in ((1, 0, 1.0), (-1, 0, 1.0), (0, 1, 1.0), (0, -1, 1.0), (1, 1, 1.4142), (-1, 1, 1.4142), (1, -1, 1.4142), (-1, -1, 1.4142)):
        if 0 <= i + a < nx and 0 <= j + b < ny:
            yield c + a + b * nx, d


def spread(start, nx, ny, sp, stop=None):
    """(distance to the nearest start cell, that cell)."""
    dist, near = [1e9] * (nx * ny), [-1] * (nx * ny)
    q = []
    for c in start:
        dist[c], near[c] = 0.0, c
        q.append((0.0, c))
    heapq.heapify(q)
    while q:
        d, c = heapq.heappop(q)
        if d > dist[c]:
            continue
        for o, k in around(c, nx, ny):
            e = d + k * sp
            if e < dist[o] - 1e-9 and (stop is None or e <= stop):
                dist[o], near[o] = e, near[c]
                heapq.heappush(q, (e, o))
    for c, k in enumerate(near):                # straight-line distance to that cell, not the one along the grid
        if k >= 0:
            dist[c] = math.hypot(c % nx - k % nx, c // nx - k // nx) * sp
    return dist, near


def pieces(ocean, nx, ny):
    """Connected pieces of the cells that are set."""
    out, seen = [], [False] * len(ocean)
    for c in range(len(ocean)):
        if ocean[c] and not seen[c]:
            todo, all_ = [c], [c]
            seen[c] = True
            while todo:
                k = todo.pop()
                for o, _ in around(k, nx, ny):
                    if ocean[o] and not seen[o]:
                        seen[o] = True
                        todo.append(o)
                        all_.append(o)
            out.append(all_)
    return out


def arcs(land, m):
    """Strength per cell of island arcs: small, long and narrow islands, however low."""
    nx, n = m["nx"], len(land)
    out = [0.0] * n
    for p in pieces(land, nx, m["ny"]):
        if len(p) * m["sp"] ** 2 < 400 or len(p) > 0.02 * n:
            continue
        x, y = [c % nx for c in p], [c // nx for c in p]
        a, b = sum(x) / float(len(p)), sum(y) / float(len(p))
        xx, yy = sum((v - a) ** 2 for v in x) / len(p) + 1 / 12.0, sum((v - b) ** 2 for v in y) / len(p) + 1 / 12.0
        xy = sum((u - a) * (v - b) for u, v in zip(x, y)) / len(p)
        r = math.hypot((xx - yy) / 2.0, xy)
        long_ = math.sqrt(((xx + yy) / 2.0 + r) / max(1e-9, (xx + yy) / 2.0 - r))
        for c in p:
            out[c] = min(ARC, 0.25 * (long_ - 1.5)) if long_ > 1.5 else 0.0
    return out


def one_side(part, strength, shore, to_land, m):
    """A range or an arc has its trench on one side. Take the side with the more open sea; keep little of the other."""
    nx, ny, sp = m["nx"], m["ny"], m["sp"]
    tot = sum(strength[c] for c in part)
    a = sum(strength[c] * (c % nx) for c in part) / tot
    b = sum(strength[c] * (c // nx) for c in part) / tot
    xx = sum(strength[c] * (c % nx - a) ** 2 for c in part)
    yy = sum(strength[c] * (c // nx - b) ** 2 for c in part)
    xy = sum(strength[c] * (c % nx - a) * (c // nx - b) for c in part)
    t = 0.5 * math.atan2(2 * xy, xx - yy) + math.pi / 2         # across the range
    u, v = math.cos(t), math.sin(t)
    side, room = {}, [0.0, 0.0]
    for c in part:
        s = shore[c]
        dx, dy = s % nx - c % nx, s // nx - c // nx
        d = math.hypot(dx, dy) or 1.0
        w = (dx * u + dy * v) / d
        side[c] = 0 if w > 0.35 else 1 if w < -0.35 else None
        if side[c] is not None:
            open_ = 0.0
            for k in range(1, 7):               # how open the sea is, out to 120 units
                i, j = int(round(s % nx + dx / d * 20.0 * k / sp)), int(round(s // nx + dy / d * 20.0 * k / sp))
                if not (0 <= i < nx and 0 <= j < ny) or not m["ocean"][j * nx + i]:
                    break
                open_ += 1
            room[side[c]] += strength[c] * (0.5 + open_)
    best = 0 if room[0] >= room[1] else 1
    return [(c, strength[c] * (1.0 if side[c] == best else 0.5 if side[c] is None else 0.15)) for c in part]


def evidence(m, seed):
    """(evidence of a boundary per cell, belt strength per cell, distance to open sea, distance to land)."""
    nx, ny, sp, n = m["nx"], m["ny"], m["sp"], m["nx"] * m["ny"]
    land = [not o for o in m["ocean"]]
    high = [max(0.0, h) * G.ELEV_LAND if l else 0.0 for h, l in zip(m["h"], land)]
    r = max(1, int(round(14.0 / sp)))
    soft = blur(high, nx, ny, r)
    tall = sorted(v for v, l in zip(soft, land) if l)
    belt = [0.0] * n
    if tall:
        low = max(PEAK, tall[int(0.72 * (len(tall) - 1))])
        top = max(low + 400.0, tall[int(0.97 * (len(tall) - 1))])
        belt = [min(1.0, max(0.0, (v - low) / (top - low))) if l else 0.0 for v, l in zip(soft, land)]
    belt = [max(a, b) for a, b in zip(belt, arcs(land, m))]
    open_sea = [c for p in pieces(m["ocean"], nx, ny) if len(p) > SMALL_SEA * n for c in p]
    to_sea, shore = spread(open_sea, nx, ny, sp)
    to_land, _ = spread([c for c in range(n) if land[c]], nx, ny, sp)
    ev = [0.0] * n
    off, seaward = [0.0] * n, [0.0] * n
    # a range is judged as a whole: the distance to the sea averaged over the high ground around
    wide = max(1, int(round(30.0 / sp)))
    top_ = blur([b * min(400.0, d) for b, d in zip(belt, to_sea)], nx, ny, wide)
    low_ = blur(belt, nx, ny, wide)
    for c in range(n):
        if belt[c] > 0:
            inland = min(1.0, max(0.0, (top_[c] / max(1e-9, low_[c]) - NEAR) / (FAR - NEAR))) if open_sea else 1.0
            ev[c] = belt[c] * inland
            if inland < 1 and shore[c] >= 0:
                seaward[c] = belt[c] * (1 - inland)
    for p in pieces([v > 0.05 for v in seaward], nx, ny):
        for c, v in one_side(p, seaward, shore, to_land, m):
            off[shore[c]] = max(off[shore[c]], v)
    # carry a coastal range out to its trench: the strongest range within reach along the coast
    coast = [c for c in range(n) if off[c] > 0]
    if coast:
        reach, home = spread(coast, nx, ny, sp, stop=4 * OFF)
        for c in range(n):
            if m["ocean"][c] and home[c] >= 0:
                ev[c] = max(ev[c], off[home[c]] * math.exp(-((to_land[c] - OFF) / OFF) ** 2) * math.exp(-(reach[c] / (3 * OFF)) ** 2))
    far = max([to_land[c] for c in range(n) if m["ocean"][c] and to_land[c] < 1e8] or [1.0])
    deep = blur([min(to_land[c], far) if m["ocean"][c] else 0.0 for c in range(n)], nx, ny, wide)
    level = blur(deep, nx, ny, max(2, int(round(45.0 / sp))))
    for c in range(n):
        if m["ocean"][c]:                       # the crest of the distance field: a line midway between coasts
            ev[c] = max(ev[c], RIDGE * min(1.0, max(0.0, deep[c] - level[c]) / 14.0) * min(1.0, deep[c] / 60.0) + 0.08 * deep[c] / max(120.0, far))
    ev = [v + 0.05 * (0.5 + G.fbm(seed + 71, m["x"][c], m["y"][c], 0.006, 3)) for c, v in enumerate(blur(ev, nx, ny, max(1, r // 2), 1))]
    return ev, belt, to_sea, to_land


def watershed(ev, nx, ny):
    """Grow a basin from every low point; they meet on the ridges of the evidence."""
    n = nx * ny
    lab, q, k = [-1] * n, [], 0
    for c in range(n):
        if all((ev[o], o) > (ev[c], c) for o, _ in around(c, nx, ny)):
            lab[c] = k
            k += 1
            q.append((ev[c], c))
    heapq.heapify(q)
    while q:
        e, c = heapq.heappop(q)
        for o, _ in around(c, nx, ny):
            if lab[o] < 0:
                lab[o] = lab[c]
                heapq.heappush(q, (max(e, ev[o]), o))
    return lab, k


def merge(lab, k, ev, nx, ny, want, least=TINY):
    """Join plates across their weakest boundary until each pays its way (or `want` plates are left).

    A boundary is worth the average evidence along it, so a range with a long bare tail is dropped before a short one."""
    n = len(lab)
    size, edge = [0] * k, {}
    for c in range(n):
        size[lab[c]] += 1
        for o in ((c + 1) if c % nx < nx - 1 else None, (c + nx) if c + nx < n else None):
            if o is not None and lab[o] != lab[c]:
                key = (min(lab[c], lab[o]), max(lab[c], lab[o]))
                edge.setdefault(key, []).append(max(ev[c], ev[o]))
    boss = list(range(k))
    alive, mean = k, {}

    def worth(e):
        if e not in mean:
            mean[e] = sum(edge[e]) / len(edge[e])
        return mean[e]
    while alive > 2 and edge:
        tiny = [p for p in range(k) if boss[p] == p and size[p] < least * n]
        if tiny:
            p = min(tiny, key=lambda t: (size[t], t))
            key = min((e for e in edge if p in e), key=lambda e: (worth(e), e))
        else:
            key = min(edge, key=lambda e: (worth(e), e))
            if want:
                if alive <= want:
                    break
            elif worth(key) >= WEAK and alive <= MOST:
                break
        a, b = key
        del edge[key]
        mean.clear()
        boss[b] = a
        size[a] += size[b]
        for e in [e for e in edge if b in e]:
            o = e[0] if e[1] == b else e[1]
            edge.setdefault((min(a, o), max(a, o)), []).extend(edge.pop(e))
        alive -= 1

    def top(p):
        while boss[p] != p:
            p = boss[p]
        return p
    names = {}
    return [names.setdefault(top(p), len(names)) for p in lab], len(names)


def smooth(lab, nx, ny, times=3):
    """Majority of the 3 by 3 block, so boundaries lose their single-cell steps."""
    for _ in range(times):
        out = list(lab)
        for c in range(len(lab)):
            votes = {lab[c]: 1.5}
            for o, _ in around(c, nx, ny):
                votes[lab[o]] = votes.get(lab[o], 0) + 1
            out[c] = max(votes, key=lambda p: (votes[p], -p))
        lab = out
    return lab


def whole(lab, nx, ny):
    """Keep the largest piece of every plate; smaller pieces join the plate around them. Numbers without a gap."""
    n = len(lab)
    for _ in range(4):
        seen, best, pieces = [False] * n, {}, []
        for c in range(n):
            if seen[c]:
                continue
            todo, part = [c], [c]
            seen[c] = True
            while todo:
                k = todo.pop()
                i = k % nx
                for o in (k + 1 if i < nx - 1 else -1, k - 1 if i else -1, k + nx, k - nx):
                    if 0 <= o < n and not seen[o] and lab[o] == lab[c]:
                        seen[o] = True
                        todo.append(o)
                        part.append(o)
            pieces.append(part)
            if len(part) > len(best.get(lab[c], ())):
                best[lab[c]] = part
        loose = [p for p in pieces if best[lab[p[0]]] is not p]
        if not loose:
            break
        for part in loose:
            votes, own = {}, lab[part[0]]
            for k in part:
                for o, _ in around(k, nx, ny):
                    if lab[o] != own:
                        votes[lab[o]] = votes.get(lab[o], 0) + 1
            if votes:
                p = max(votes, key=lambda t: (votes[t], -t))
                for k in part:
                    lab[k] = p
    names = {}
    return [names.setdefault(p, len(names)) for p in lab]


def edges_of(lab, m):
    """[cell, cell to its right or below, unit normal from the first plate to the second]."""
    nx, ny = m["nx"], m["ny"]
    out = []
    for c in range(nx * ny):
        for o in ((c + 1) if c % nx < nx - 1 else None, (c + nx) if c // nx < ny - 1 else None):
            if o is not None and lab[o] != lab[c]:
                out.append((c, o))
    grid = {}
    size = 40.0
    mid = [((m["x"][a] + m["x"][b]) / 2.0, (m["y"][a] + m["y"][b]) / 2.0) for a, b in out]
    for k, (x, y) in enumerate(mid):
        grid.setdefault((int(x // size), int(y // size)), []).append(k)
    res = []
    for k, (a, b) in enumerate(out):
        pair = (min(lab[a], lab[b]), max(lab[a], lab[b]))
        x, y = mid[k]
        sx = sy = 0.0
        for i in range(int(x // size) - 1, int(x // size) + 2):
            for j in range(int(y // size) - 1, int(y // size) + 2):
                for t in grid.get((i, j), ()):
                    c, d = out[t]
                    if (min(lab[c], lab[d]), max(lab[c], lab[d])) == pair:
                        u, v = mid[t]
                        w = math.exp(-((u - x) ** 2 + (v - y) ** 2) / (2 * 18.0 ** 2)) * (1 if lab[c] == pair[0] else -1)
                        sx += w * (m["x"][d] - m["x"][c])
                        sy += w * (m["y"][d] - m["y"][c])
        r = math.hypot(sx, sy) or 1.0
        res.append((a, b, pair, sx / r, sy / r))
    return res


def solve(A, b):
    n = len(b)
    A = [r[:] + [v] for r, v in zip(A, b)]
    for i in range(n):
        p = max(range(i, n), key=lambda r: abs(A[r][i]))
        A[i], A[p] = A[p], A[i]
        for r in range(i + 1, n):
            f = A[r][i] / A[i][i]
            if f:
                for c in range(i, n + 1):
                    A[r][c] -= f * A[i][c]
    x = [0.0] * n
    for i in range(n - 1, -1, -1):
        x[i] = (A[i][n] - sum(A[i][c] * x[c] for c in range(i + 1, n))) / A[i][i]
    return x


def motions(edges, want, count):
    """One velocity per plate, least squares: closing speed across each edge near what the land asks for."""
    n = 2 * count
    A, b = [[0.0] * n for _ in range(n)], [0.0] * n
    for (_, _, (p, q), nx_, ny_), (t, w) in zip(edges, want):
        row = ((2 * p, nx_), (2 * p + 1, ny_), (2 * q, -nx_), (2 * q + 1, -ny_))
        for i, v in row:
            b[i] += w * t * v
            for j, u in row:
                A[i][j] += w * v * u
    damp = 0.03 * sum(w for _, w in want) / max(1, count) + 1e-6
    for i in range(n):
        A[i][i] += damp
    x = solve(A, b)
    vel = [[x[2 * k], x[2 * k + 1]] for k in range(count)]
    big = max([math.hypot(*v) for v in vel] + [1e-9])
    return [[v[0] / big, v[1] / big] for v in vel]


def asked(m, edges, belt, to_land):
    """What the land asks of each edge, as (closing speed, weight): a range close by closes, the open sea parts."""
    nx, ny, sp = m["nx"], m["ny"], m["sp"]
    r = max(1, int(round(90.0 / sp)))
    want = []
    for a, b, _, _, _ in edges:
        i, j, best = a % nx, a // nx, 0.0
        for dj in range(-r, r + 1, max(1, r // 6)):
            for di in range(-r, r + 1, max(1, r // 6)):
                if 0 <= i + di < nx and 0 <= j + dj < ny:
                    d = math.hypot(di, dj) * sp
                    best = max(best, belt[(j + dj) * nx + i + di] * math.exp(-(d / 60.0) ** 2))
        d = min(to_land[a], to_land[b])
        if best > 0.08:
            want.append((min(1.0, 0.3 + best), 0.4 + best))
        elif d > 45:
            want.append((-0.5, 0.35 * min(1.0, d / 120.0)))
        else:
            want.append((0.0, 0.1))
    return want


def kinds_of(edges, vel):
    """The kind each edge has under these motions, and its closing speed against the fastest boundary."""
    top = max([math.hypot(vel[p][0] - vel[q][0], vel[p][1] - vel[q][1]) for _, _, (p, q), _, _ in edges] + [1e-9])
    kind, speeds = [], []
    for _, _, (p, q), u, v in edges:
        rx, ry = vel[p][0] - vel[q][0], vel[p][1] - vel[q][1]
        close, speed = rx * u + ry * v, math.hypot(rx, ry)
        kind.append("transform" if speed < 0.06 * top or abs(close) < 0.45 * speed else "convergent" if close > 0 else "divergent")
        speeds.append(close / top)
    return kind, speeds


def fit(m, seed, plates=None, least=TINY):
    """Fitted plates for a world's mesh: plate per cell, plates, boundaries by type with their edges, volcanoes.
    least: share of the map below which a plate joins a neighbour."""
    nx, ny, sp = m["nx"], m["ny"], m["sp"]
    ev, belt, to_sea, to_land = evidence(m, seed)
    lab, k = watershed(ev, nx, ny)
    lab, k = merge(lab, k, ev, nx, ny, plates, least)
    lab = whole(smooth(lab, nx, ny), nx, ny)
    count = max(lab) + 1
    edges = edges_of(lab, m)
    return finish(m, seed, lab, edges, motions(edges, asked(m, edges, belt, to_land), count), belt, to_land)


def finish(m, seed, lab, edges, vel, belt, to_land):
    """Boundaries by kind, what goes under, and volcanoes, for plates with their motions."""
    count, groups = len(vel), {}
    for (a, b, (p, q), _, _), t, close in zip(edges, *kinds_of(edges, vel)):
        groups.setdefault((p, q, t), []).append([a, b, close])
    total = {}
    for (p, q, _), e in groups.items():
        total[(p, q)] = total.get((p, q), 0) + len(e)
    for key in sorted(groups, key=lambda t: (len(groups[t]), t)):       # a scrap of another type joins the longest
        p, q, _ = key
        rest = [t for t in groups if t[:2] == (p, q) and t != key]
        if rest and len(groups[key]) < max(4, 0.12 * total[(p, q)]):
            groups[max(rest, key=lambda t: (len(groups[t]), t))] += groups.pop(key)
    share = [[0, 0] for _ in range(count)]
    for c, p in enumerate(lab):
        share[p][0] += not m["ocean"][c]
        share[p][1] += 1
    bounds = []
    for (p, q, t), e in sorted(groups.items()):
        crust = []
        for side in (p, q):                     # land close behind the boundary makes that side continent there
            cells = [a if lab[a] == side else b for a, b, _ in e]
            crust.append(sum(1 for c in cells if to_land[c] <= 45) >= 0.5 * len(cells) and _shore_side(m, e, lab, side))
        sub = None
        if t == "convergent" and crust != [True, True]:
            sub = q if crust[0] else p if crust[1] else (p if share[p][0] / float(share[p][1]) <= share[q][0] / float(share[q][1]) else q)
        bounds.append(dict(plates=[p, q], type=t, edges=sorted(e), subducting=sub,
                           setting="%s-%s" % tuple("continent" if v else "ocean" for v in crust),
                           speed=round(sum(abs(v) for _, _, v in e) / len(e), 3)))
    return dict(plate=lab, velocity=vel, continental=[s[0] >= 0.25 * s[1] for s in share], bounds=bounds,
                volcanoes=volcanoes(m, lab, bounds, belt, seed), belt=belt)


def _shore_side(m, edges, lab, side):
    """Is there land within 8 cells straight behind the boundary, on this side, along at least a third of it?"""
    nx, ny = m["nx"], m["ny"]
    hit = 0
    steps = max(2, int(round(60.0 / m["sp"])))
    for a, b, _ in edges:
        c, o = (a, b) if lab[a] == side else (b, a)
        di, dj = c % nx - o % nx, c // nx - o // nx
        for k in range(steps):
            i, j = c % nx + k * di, c // nx + k * dj
            if not (0 <= i < nx and 0 <= j < ny) or lab[j * nx + i] != side:
                break
            if not m["ocean"][j * nx + i]:
                hit += 1
                break
    return 3 * hit >= len(edges)


def volcanoes(m, lab, bounds, belt, seed):
    """Arc volcanoes: on the plate that rides over, on the highest ground 25 to 90 units behind the trench."""
    nx, ny, sp = m["nx"], m["ny"], m["sp"]
    out = set()
    for bd in bounds:
        if bd["subducting"] is None:
            continue
        over = [p for p in bd["plates"] if p != bd["subducting"]][0]
        gap = max(1, int(round(28.0 / sp)))
        for k, (a, b, _) in enumerate(bd["edges"][::gap]):
            if G.u01(seed, 77, a) > 0.8:
                continue
            c, o = (a, b) if lab[a] == over else (b, a)
            di, dj = c % nx - o % nx, c // nx - o // nx
            spots = []
            for t in range(int(25.0 / sp), int(90.0 / sp) + 2):
                i, j = c % nx + t * di, c // nx + t * dj
                if 0 <= i < nx and 0 <= j < ny and lab[j * nx + i] == over:
                    spots.append(j * nx + i)
            if spots:
                best = max(spots, key=lambda s: (belt[s], m["h"][s] if not m["ocean"][s] else -1, -abs(spots.index(s) - len(spots) // 4)))
                out.add(best)
    return sorted(out)


def explained(m, f, near=100.0):
    """Share of the map's mountain cells that lie within `near` units of a fitted convergent boundary, and the share of
    all land that does: the gap between them is what the fit adds over chance."""
    nx, ny = m["nx"], m["ny"]
    start = {e[0] for b in f["bounds"] if b["type"] == "convergent" for e in b["edges"]}
    d, _ = spread(sorted(start), nx, ny, m["sp"], stop=near)
    hill = [c for c, v in enumerate(f["belt"]) if v > 0.25]
    land = [c for c in range(nx * ny) if not m["ocean"][c]]
    part = lambda cells: round(sum(1 for c in cells if d[c] <= near) / float(len(cells)), 3) if cells else None    # noqa: E731
    return dict(mountains=part(hill), land=part(land), mountain_cells=len(hill))


# ------------------------------------------------------------------ drawing
LAND = ("#dccf9f", "#cfd6a4", "#e2c9a2", "#c9d1b4", "#dcd3b8", "#d3c79a", "#c7cfa0")
SEA = ("#bcd6e6", "#aecbe0", "#c8dfea", "#a9c9d9")
INK = dict(convergent="#a8201a", divergent="#c65d00", transform="#26386b")
CRASH = "#7c1512"


def letter(k):
    return "ABCDEFGHIJKLMNOPQRSTUVWXYZ"[k % 26] + (str(k // 26) if k > 25 else "")


def lines_of(edges, m):
    """Edges between cells joined into smooth lines, in map units. Ends stay where boundaries meet."""
    nx, sp, ox, oy = m["nx"], m["sp"], m["gx0"], m["gy0"]
    join = {}
    for a, b, _ in edges:
        i, j = a % nx, a // nx
        p, q = ((i + 1, j), (i + 1, j + 1)) if b == a + 1 else ((i, j + 1), (i + 1, j + 1))
        join.setdefault(p, []).append(q)
        join.setdefault(q, []).append(p)
    used, out = set(), []

    def walk(p, q):
        line = [p, q]
        used.add((min(p, q), max(p, q)))
        while len(join[line[-1]]) == 2:
            a, b = join[line[-1]]
            t = b if a == line[-2] else a
            k = (min(line[-1], t), max(line[-1], t))
            if k in used:
                break
            used.add(k)
            line.append(t)
        return line
    for first in (True, False):                 # open lines first, then closed rings
        for p in sorted(join):
            if (len(join[p]) != 2) == first:
                for q in sorted(join[p]):
                    if (min(p, q), max(p, q)) not in used:
                        out.append(walk(p, q))
    done = []
    for line in out:
        pts = [((ox + i) * sp, (oy + j) * sp) for i, j in line]
        for _ in range(12):
            pts = pts[:1] + [((a[0] + 2 * b[0] + c[0]) / 4.0, (a[1] + 2 * b[1] + c[1]) / 4.0)
                             for a, b, c in zip(pts, pts[1:], pts[2:])] + pts[-1:]
        done.append(pts)
    return done


def land_rings(coast, m):
    """Closed rings of land (even-odd) from coast lines: open lines are joined along the frame wherever it is land."""
    nx, ny, sp, ox, oy = m["nx"], m["ny"], m["sp"], m["gx0"], m["gy0"]
    W, H = (ox + nx) * sp, (oy + ny) * sp
    x0, y0 = ox * sp, oy * sp
    round_ = 2 * (W - x0 + H - y0)
    corners = [(0.0, (x0, y0)), (W - x0, (W, y0)), (W - x0 + H - y0, (W, H)), (2 * (W - x0) + H - y0, (x0, H))]

    def where(p):
        """How far along the frame, clockwise from the top left, the nearest point of it lies."""
        x, y = min(W, max(x0, p[0])), min(H, max(y0, p[1]))
        return min((y - y0, x - x0), (W - x, W - x0 + y - y0), (H - y, corners[2][0] + W - x), (x - x0, corners[3][0] + H - y))[1] % round_

    def spot(t):
        t %= round_
        k = max(i for i in range(4) if corners[i][0] <= t)
        d, (x, y) = t - corners[k][0], corners[k][1]
        return (x + d, y) if k == 0 else (x, y + d) if k == 1 else (x - d, y) if k == 2 else (x, y - d)

    def is_land(t):
        x, y = spot(t)
        return not m["ocean"][min(ny - 1, max(0, int(y / sp - oy))) * nx + min(nx - 1, max(0, int(x / sp - ox)))]
    rings = [c for c in coast if c[0] == c[-1]]
    lines = [c for c in coast if c[0] != c[-1]]
    if not lines:
        return rings + ([[c for _, c in corners]] if sum(map(is_land, [round_ * (k + 0.5) / 64 for k in range(64)])) > 32 else [])
    ends = sorted((where(c[e]), i, e) for i, c in enumerate(lines) for e in (0, -1))
    n = len(ends)
    gaps = [(ends[k][0], ends[(k + 1) % n][0] + (round_ if k == n - 1 else 0)) for k in range(n)]
    # the frame is land and water by turns, so every other gap is land: take the set that agrees with more of the cells
    score = [0.0, 0.0]
    for k, (s, t) in enumerate(gaps):
        for q in range(8):
            score[(k + is_land(s + (t - s) * (q + 0.5) / 8)) % 2] += (t - s) / 8
    first = 0 if score[1] >= score[0] else 1
    mate = {}
    for k in range(first, n, 2):
        a, b = ends[k], ends[(k + 1) % n]
        mate[a[1:]], mate[b[1:]] = (b[1:], gaps[k], False), (a[1:], gaps[k], True)
    left = set(range(len(lines)))
    while left:
        i, e, ring = min(left), 0, []
        while i in left:
            left.discard(i)
            ring += lines[i] if e == 0 else lines[i][::-1]
            to, (s, t), back = mate[(i, -1 if e == 0 else 0)]
            on = [c for lap in (0, round_) for d, c in corners if s < d + lap < t]
            ring += [spot(s)] + on + [spot(t)] if not back else [spot(t)] + on[::-1] + [spot(s)]
            i, e = to
        rings.append(ring)
    return rings


def along(line, gap):
    """(point, unit direction) every `gap` along a line, starting half a gap in."""
    want, run = gap / 2.0, 0.0
    for a, b in zip(line, line[1:]):
        d = math.hypot(b[0] - a[0], b[1] - a[1])
        while d and want <= run + d:
            t = (want - run) / d
            yield (a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1])), ((b[0] - a[0]) / d, (b[1] - a[1]) / d)
            want += gap
        run += d


def draw(m, f, coast, title, head="Plates that would explain %s", foot="one plausible answer among many; arrows show relative motion", floor=None, key=()):
    """The plate map: as wide and high as the world, with a key below. coast: coast lines in map units. floor: colour of each cell
    under the sea in place of the plate's; key: (colour, text) to explain them."""
    nx, ny, sp, ox, oy = m["nx"], m["ny"], m["sp"], m["gx0"], m["gy0"]
    W, H = nx * sp, ny * sp
    lab = f["plate"]
    path = lambda pts: "M" + "L".join("%.1f %.1f" % tuple(p) for p in pts)       # noqa: E731

    def runs(value):
        """Rows of equal cells as one rectangle each, grouped by value."""
        got = {}
        for j in range(ny):
            i = 0
            while i < nx:
                v, k = value(j * nx + i), i
                while i < nx and value(j * nx + i) == v:
                    i += 1
                if v is not None:
                    got.setdefault(v, []).append("M%.1f %.1fh%.1fv%.1fh%.1fz" % (
                        (ox + k) * sp, (oy + j) * sp, (i - k) * sp + 0.4, sp + 0.4, -(i - k) * sp - 0.4))
        return ['<path d="%s" fill="%s"%s/>' % ("".join(d), v[0], ' fill-opacity="%s"' % v[1] if v[1] else "")
                for v, d in sorted(got.items())]
    o = ['<defs><clipPath id="land"><path clip-rule="evenodd" d="%s"/></clipPath><clipPath id="map"><rect width="%.1f" height="%.1f"/>'
         '</clipPath><filter id="soft"><feGaussianBlur stdDeviation="%.1f"/></filter><marker id="go" viewBox="0 0 10 10" refX="6" refY="5" markerWidth="4.5" markerHeight="4.5" orient="auto">'
         '<path d="M0 0L10 5L0 10z" fill="#222"/></marker></defs>' % ("".join(path(r) + "Z" for r in land_rings(coast, m)), W, H, 0.8 * sp),
         '<g clip-path="url(#map)">']
    o += runs(lambda c: (floor[c] if floor else SEA[lab[c] % len(SEA)], ""))
    o.append('<g clip-path="url(#land)">')
    o += runs(lambda c: (LAND[lab[c] % len(LAND)], ""))
    o.append('<g filter="url(#soft)">')
    o += runs(lambda c: ("#7a5230", "%.2f" % (0.12 * math.ceil(4 * f["belt"][c]))) if f["belt"][c] > 0.05 and not m["ocean"][c] else None)
    o.append("</g></g>")
    o.append('<path d="%s" fill="none" stroke="#6d7f88" stroke-width="0.8"/>' % "".join(path(r) for r in coast))

    def plate_at(x, y):
        i, j = int(x / sp - ox), int(y / sp - oy)
        return lab[j * nx + i] if 0 <= i < nx and 0 <= j < ny else None
    for bd in f["bounds"]:
        ink, sub = INK[bd["type"]], bd["subducting"]
        over = None if sub is None else [p for p in bd["plates"] if p != sub][0]
        for line in lines_of(bd["edges"], m):
            d = path(line)
            if bd["type"] == "divergent":
                o.append('<path class="divergent" d="%s" fill="none" stroke="%s" stroke-width="5.4"/>'
                         '<path d="%s" fill="none" stroke="#fff" stroke-width="2"/>' % (d, ink, d))
                continue
            o.append('<path class="%s" d="%s" fill="none" stroke="%s" stroke-width="2.6" stroke-linejoin="round"/>' % (bd["type"], d, ink))
            for k, ((x, y), (u, v)) in enumerate(along(line, 24.0 if bd["type"] == "convergent" else 90.0)):
                if bd["type"] == "transform":
                    # which way each side slides: the motion of its plate against the other
                    p = plate_at(x - v * 1.6 * sp, y + u * 1.6 * sp)
                    q = bd["plates"][0] if p == bd["plates"][1] else bd["plates"][1]
                    if p not in bd["plates"]:
                        continue
                    a, b = f["velocity"][p], f["velocity"][q]
                    s = 1 if (a[0] - b[0]) * u + (a[1] - b[1]) * v >= 0 else -1
                    for e in (1, -1):
                        o.append('<path d="M%.1f %.1fl%.1f %.1f" stroke="%s" stroke-width="1.6" fill="none" marker-end="url(#go)"/>' % (
                            x - v * 7 * e - u * 9 * s * e, y + u * 7 * e - v * 9 * s * e, u * 18 * s * e, v * 18 * s * e, ink))
                    continue
                side = -1
                if k % 2 if over is None else plate_at(x - v * 1.6 * sp, y + u * 1.6 * sp) == over:
                    side = 1
                o.append('<path class="tooth" d="M%.1f %.1fL%.1f %.1fL%.1f %.1fZ" fill="%s"/>' % (
                    x - u * 6, y - v * 6, x + u * 6, y + v * 6, x - v * 10 * side, y + u * 10 * side, CRASH if over is None else ink))
    for c in f["volcanoes"]:
        o.append('<path class="volcano" d="M%.1f %.1fl6.5 11h-13z" fill="#e4572e" stroke="#4a1108" stroke-width="0.9"/>' % (
            m["x"][c], m["y"][c] - 7))
    for k, (u, v) in enumerate(f["velocity"]):
        cells = [c for c, p in enumerate(lab) if p == k]
        a, b = sum(m["x"][c] for c in cells) / len(cells), sum(m["y"][c] for c in cells) / len(cells)
        c = min(cells, key=lambda c: ((m["x"][c] - a) ** 2 + (m["y"][c] - b) ** 2, c))
        x, y, s = min(W - 45, max(45, m["x"][c])), min(H - 45, max(45, m["y"][c])), math.hypot(u, v)
        name = f["letters"][k] if "letters" in f else letter(k)
        o.append('<circle cx="%.1f" cy="%.1f" r="%d" fill="#fff" fill-opacity="0.85" stroke="#222"/>'
                 '<text x="%.1f" y="%.1f" font-family="sans-serif" font-size="14" font-weight="bold" text-anchor="middle">%s</text>'
                 % (x, y, 12 + 4 * (len(name) - 1), x, y + 5, name))
        if s > 0.08:
            o.append('<path d="M%.1f %.1fl%.1f %.1f" stroke="#222" stroke-width="2.6" marker-end="url(#go)"/>' % (
                x + u / s * 14, y + v / s * 14, u * 42, v * 42))
    o.append("</g>")
    t = title.replace("&", "&amp;").replace("<", "&lt;")
    y = H + 26
    o.append('<g font-family="sans-serif" font-size="13" fill="#222"><text x="16" y="%.1f" font-size="17">%s</text>'
             '<text x="%.1f" y="%.1f" text-anchor="end" fill="#666">%s</text>' % (y, head % t, W - 16, y, foot))
    y += 28
    bar = '<path d="M0 0h40" stroke="%s" stroke-width="%s"/>'
    x = 16.0
    for mark, text in (
            (bar % (INK["convergent"], "2.6") + '<path d="M4 0h12l-6 -10zM24 0h12l-6 -10z" fill="%s"/>' % INK["convergent"],
             "sea floor goes under, teeth on the upper plate"),
            (bar % (INK["convergent"], "2.6") + '<path d="M4 0h12l-6 -10zM24 0h12l-6 10z" fill="%s"/>' % CRASH, "continents collide"),
            (bar % (INK["divergent"], "5.4") + bar % ("#fff", "2"), "plates part"),
            (bar % (INK["transform"], "2.6"), "plates slide past"),
            ('<path d="M20 -7l6.5 11h-13z" fill="#e4572e" stroke="#4a1108" stroke-width="0.9"/>', "arc volcano")):
        o.append('<g transform="translate(%.1f %.1f)">%s<text x="48" y="4">%s</text></g>' % (x, y, mark, text))
        x += 66 + 6.4 * len(text)
    x, y = 16.0, y + 24
    for ink, text in key:
        o.append('<rect x="%.1f" y="%.1f" width="22" height="13" fill="%s" stroke="#888" stroke-width="0.6"/><text x="%.1f" y="%.1f">%s</text>' % (
            x, y - 7, ink, x + 28, y + 4, text))
        x += 46 + 6.6 * len(text)
    o.append("</g>")
    return int(math.ceil(W)), int(math.ceil(H + (94 if key else 70))), "\n".join(o)
