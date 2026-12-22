"""More generated map types: run node maps, room-grid floors, side-view platformer levels, tile maps by
wave function collapse, fair skirmish maps, octilinear metro diagrams, mazes, political realms on a world and
metroidvania world maps with ability gates.

Stdlib only. Each generator writes a recipe folder (recipe.json, a data file, map.svg) that `check` reads back.
Every kind's bars end with byte-identical regeneration from recipe.json. Research and sources:
references/more-map-types.md. Code and word lists are our own; no game's data is copied.
"""
# harvestwright: 1yhf9c0 https://www.reddit.com/r/proceduralgeneration/comments/1yhf9c0/trying_to_add_more_variance_to_my_planet_generator/ tier - 2026-12-14 (gen wfc --share: a per-map terrain mix and cells pre-collapsed by it)
import html
import heapq
import json
import math
import os
import random
import shutil
import tempfile
import time
from collections import deque

KINDS = ("nodemap", "roomgrid", "platformer", "wfc", "skirmish", "metro", "maze", "realms", "metroidvania")
DATA = dict(nodemap="nodemap.json", roomgrid="roomgrid.json", platformer="level.json", wfc="tiles.json",
            skirmish="skirmish.json", metro="metro.json", maze="maze.json", realms="realms.json",
            metroidvania="metroidvania.json")


# ---------------------------------------------------------------- shared

def _js(o):
    return json.dumps(o, indent=1, sort_keys=True) + "\n"


def _write(out, files):
    os.makedirs(out, exist_ok=True)
    for n, t in files.items():
        with open(os.path.join(out, n), "w", encoding="utf-8", newline="\n") as f:
            f.write(t)


def _recipe(kind, seed, params, version):
    return dict(kind=kind, seed=seed, params=params, tool="mapwright", tool_version=version,
                generator="mpw_more." + kind)


def _svg(w, h, body, title):
    return ('<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d">\n'
            '<title>%s</title>\n<rect width="%d" height="%d" fill="#fbf8f0"/>\n%s\n</svg>\n'
            % (w, h, w, h, title, w, h, body))


def _load(d, name):
    with open(os.path.join(d, name), encoding="utf-8") as f:
        return json.load(f)


def _names(seed, n, style=None):
    try:
        import mpw_names
        _, out = mpw_names.sample(n * 3 + 8, seed=seed, style=style)
    except Exception:  # noqa: BLE001  names are decoration; a failure must not stop a map
        out = []
    seen, res = set(), []
    for x in out:
        if x not in seen:
            seen.add(x)
            res.append(x)
    i = 0
    while len(res) < n:
        res.append("Place %d" % i)
        i += 1
    return res[:n]


def _done(r, t0):
    r["times"] = dict(total=round(time.time() - t0, 3))
    return r


# ---------------------------------------------------------------- 1. node map (run map)

NODE_ODDS = dict(monster=45, elite=16, event=22, rest=12, shop=5)
NODE_ODDS_EASY = dict(monster=53, elite=8, event=22, rest=12, shop=5)
NO_REPEAT = ("elite", "shop", "rest")


def _crosses(f_edges, c, c2):
    return any((c - a) * (c2 - b) < 0 for a, b in f_edges)


def gen_nodemap(seed, out, floors=15, width=7, paths=6, easy=False, version="0"):
    t0 = time.time()
    if not (6 <= floors <= 40 and 3 <= width <= 12 and 2 <= paths <= 12):
        raise ValueError("nodemap needs --floors 6-40, --width 3-12, --paths 2-12")
    rnd = random.Random(seed)
    edges = [set() for _ in range(floors - 1)]
    starts = []
    for p in range(paths):
        c = rnd.randrange(width)
        if p == 1:
            while c == starts[0]:
                c = rnd.randrange(width)
        starts.append(c)
        for f in range(floors - 1):
            opts = [c2 for c2 in (c - 1, c, c + 1) if 0 <= c2 < width and not _crosses(edges[f], c, c2)]
            c2 = rnd.choice(opts)  # straight up never crosses, so opts is never empty
            edges[f].add((c, c2))
            c = c2
    nodes = set()
    for f, es in enumerate(edges):
        for a, b in es:
            nodes.add((f, a))
            nodes.add((f + 1, b))
    kids = {n: sorted((n[0] + 1, b) for a, b in edges[n[0]] if a == n[1]) if n[0] < floors - 1 else []
            for n in nodes}
    parents = {n: [] for n in nodes}
    for n, ks in kids.items():
        for k in ks:
            parents[k].append(n)
    treasure_floor = floors * 8 // 15
    odds = NODE_ODDS_EASY if easy else NODE_ODDS
    kinds_order = sorted(odds)
    for retypes in range(500):  # a node left with no legal type restarts the typing (counted)
        typ, rerolls, stuck = {}, 0, False
        for n in sorted(nodes):
            k = _type_one(rnd, n, typ, kids, parents, floors, treasure_floor, odds, kinds_order)
            if k is None:
                stuck = True
                break
            rerolls += k
        if not stuck:
            break
    else:
        raise ValueError("nodemap: no legal typing after 500 tries")
    nl = [dict(id="%d,%d" % n, floor=n[0], col=n[1], type=typ[n],
               next=["%d,%d" % k for k in kids[n]]) for n in sorted(nodes)]
    data = dict(floors=floors, width=width, paths=paths, starts=starts, treasure_floor=treasure_floor,
                nodes=nl, boss="boss", rerolls=rerolls, retypes=retypes)
    params = dict(floors=floors, width=width, paths=paths, easy=easy)
    _write(out, {"recipe.json": _js(_recipe("nodemap", seed, params, version)), "nodemap.json": _js(data),
                 "map.svg": _nodemap_svg(data)})
    return _done(dict(out=out, nodes=len(nl), edges=sum(len(e) for e in edges), rerolls=rerolls,
                      path_count=_nodemap_stats(data)["paths"]), t0)


def _type_one(rnd, n, typ, kids, parents, floors, treasure_floor, odds, kinds_order):
    """Type one node; returns the rerolls spent, or None when no type is legal."""
    if True:
        f = n[0]
        fixed = {0: "monster", treasure_floor: "treasure", floors - 1: "rest"}
        if f in fixed:
            typ[n] = fixed[f]
            return 0
        banned = set()
        if f < 5:
            banned |= {"elite", "rest"}
        if f == floors - 2:
            banned.add("rest")
        for p in parents[n]:
            if typ[p] in NO_REPEAT:
                banned.add(typ[p])
            for sib in kids[p]:
                if sib != n and sib in typ:
                    banned.add(typ[sib])
        pool = [k for k in kinds_order if k not in banned]
        if not pool:
            return None
        rerolls = 0
        while True:
            x = rnd.uniform(0, sum(odds.values()))
            for k in kinds_order:
                x -= odds[k]
                if x <= 0:
                    break
            if k in pool:
                break
            rerolls += 1
        typ[n] = k
        return rerolls


NODE_COL = dict(monster="#8a3b2e", elite="#d1462f", event="#3d6fa8", rest="#3f8a4a", shop="#b8902a",
                treasure="#a3762f", boss="#222")
NODE_SYM = dict(monster="M", elite="E", event="?", rest="R", shop="$", treasure="T")


def _nodemap_svg(d):
    W, F = d["width"], d["floors"]
    sx, sy, pad = 64, 44, 40
    w, h = W * sx + 2 * pad, (F + 1) * sy + 2 * pad

    def pos(f, c):
        return pad + c * sx + sx / 2, h - pad - f * sy - sy / 2

    body = []
    for n in d["nodes"]:
        x, y = pos(n["floor"], n["col"])
        for k in n["next"]:
            f2, c2 = (int(v) for v in k.split(","))
            x2, y2 = pos(f2, c2)
            body.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="#777" stroke-dasharray="4 3"/>'
                        % (x, y, x2, y2))
    bx, by = w / 2, pad + sy / 2
    for n in d["nodes"]:
        if n["floor"] == F - 1:
            x, y = pos(n["floor"], n["col"])
            body.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="#777"/>' % (x, y, bx, by))
    for n in d["nodes"]:
        x, y = pos(n["floor"], n["col"])
        body.append('<circle cx="%.1f" cy="%.1f" r="12" fill="%s"/><text x="%.1f" y="%.1f" font-size="12" '
                    'text-anchor="middle" fill="#fff" font-family="sans-serif">%s</text>'
                    % (x, y, NODE_COL[n["type"]], x, y + 4, NODE_SYM[n["type"]]))
    body.append('<circle cx="%.1f" cy="%.1f" r="20" fill="#222"/><text x="%.1f" y="%.1f" font-size="13" '
                'text-anchor="middle" fill="#fff" font-family="sans-serif">BOSS</text>' % (bx, by, bx, by + 5))
    return _svg(w, h, "\n".join(body), "node map")


def _nodemap_stats(d):
    by = {n["id"]: n for n in d["nodes"]}
    F = d["floors"]
    memo = {}

    def walk(i):  # (paths, min elites, max elites, min rests, max rests) from i to the boss
        if i in memo:
            return memo[i]
        n = by[i]
        e, r = int(n["type"] == "elite"), int(n["type"] == "rest")
        if n["floor"] == F - 1:
            res = (1, e, e, r, r)
        else:
            sub = [walk(k) for k in n["next"]]
            res = (sum(s[0] for s in sub), e + min(s[1] for s in sub), e + max(s[2] for s in sub),
                   r + min(s[3] for s in sub), r + max(s[4] for s in sub))
        memo[i] = res
        return res

    roots = [walk(n["id"]) for n in d["nodes"] if n["floor"] == 0]
    return dict(paths=sum(r[0] for r in roots), elites=[min(r[1] for r in roots), max(r[2] for r in roots)],
                rests=[min(r[3] for r in roots), max(r[4] for r in roots)])


def _nodemap_bars(d):
    by = {n["id"]: n for n in d["nodes"]}
    F = d["floors"]
    up = {i: set() for i in by}
    for n in d["nodes"]:
        for k in n["next"]:
            up[k].add(n["id"])
    reach_top, q = set(), deque(i for i, n in by.items() if n["floor"] == F - 1)
    while q:
        i = q.popleft()
        if i not in reach_top:
            reach_top.add(i)
            q.extend(up[i])
    from_start, q = set(), deque(i for i, n in by.items() if n["floor"] == 0)
    while q:
        i = q.popleft()
        if i not in from_start:
            from_start.add(i)
            q.extend(by[i]["next"])
    on_path = len(reach_top & from_start) == len(by)
    cross = 0
    for f in range(F - 1):
        es = [(n["col"], int(k.split(",")[1])) for n in d["nodes"] if n["floor"] == f for k in n["next"]]
        cross += sum(1 for i, (a, b) in enumerate(es) for c, e in es[i + 1:] if (a - c) * (b - e) < 0)
    bad = []
    for n in d["nodes"]:
        t, f = n["type"], n["floor"]
        if f in (0, d["treasure_floor"], F - 1):
            continue
        if f < 5 and t in ("elite", "rest"):
            bad.append(n["id"] + " early " + t)
        if f == F - 2 and t == "rest":
            bad.append(n["id"] + " rest before the top")
        nxt = [by[k] for k in n["next"]]
        if t in NO_REPEAT and any(x["type"] == t and x["floor"] not in (d["treasure_floor"], F - 1) for x in nxt):
            bad.append(n["id"] + " repeats " + t)
        ts = [x["type"] for x in nxt if x["floor"] not in (d["treasure_floor"], F - 1)]
        if len(ts) != len(set(ts)):
            bad.append(n["id"] + " exits share a type")
    st = _nodemap_stats(d)
    return [("every node on a start-to-boss path", on_path, "%d nodes" % len(by)),
            ("no crossing edges", cross == 0, "%d crossings" % cross),
            ("room rules (no early elite or rest, no repeats, distinct exits)", not bad,
             ", ".join(bad[:4]) or "rerolls %d" % d["rerolls"]),
            ("fairness numbers", True, "%d paths, elites %d-%d, rests %d-%d along any path"
             % (st["paths"], st["elites"][0], st["elites"][1], st["rests"][0], st["rests"][1]))]


# ---------------------------------------------------------------- 2. room grid floor

def gen_roomgrid(seed, out, level=1, cols=9, rows=8, version="0"):
    t0 = time.time()
    if not (1 <= level <= 10 and 5 <= cols <= 20 and 5 <= rows <= 20):
        raise ValueError("roomgrid needs --level 1-10, --cols 5-20, --rows 5-20")
    rnd = random.Random(seed)
    target = min(cols * rows // 2, 5 + int(level * 2.6))
    start = (cols // 2, rows // 2)
    D4 = ((1, 0), (-1, 0), (0, 1), (0, -1))
    restarts = 0
    while True:
        want = target + rnd.randint(0, 1)
        rooms, q, ends = {start}, deque([start]), []
        while q:
            c = q.popleft()
            added = False
            for dx, dy in D4:
                n = (c[0] + dx, c[1] + dy)
                if not (0 <= n[0] < cols and 0 <= n[1] < rows) or n in rooms:
                    continue
                if sum((n[0] + a, n[1] + b) in rooms for a, b in D4) > 1:
                    continue
                if len(rooms) >= want or rnd.random() < 0.5:
                    continue
                rooms.add(n)
                q.append(n)
                added = True
            if not added and c != start:
                ends.append(c)
        ends = [e for e in ends if sum((e[0] + a, e[1] + b) in rooms for a, b in D4) == 1]
        if len(rooms) != want or len(ends) < 3:
            restarts += 1
            continue
        dist = _bfs(start, lambda c: [(c[0] + a, c[1] + b) for a, b in D4 if (c[0] + a, c[1] + b) in rooms])
        far = max(dist[e] for e in ends)
        boss = [e for e in ends if dist[e] == far][-1]
        if abs(boss[0] - start[0]) + abs(boss[1] - start[1]) == 1:
            restarts += 1
            continue
        break
    rest = [e for e in ends if e != boss]
    rnd.shuffle(rest)
    special = {boss: "boss", rest[0]: "treasure", rest[1]: "shop"}
    for e in rest[2:]:
        special[e] = "dead end"
    secret, tier = None, 0
    ends_ = ("boss", "treasure", "shop", "dead end")
    for need, avoid in ((3, ends_), (2, ends_), (1, ends_), (1, ("boss",)), (1, ())):  # loosen until it places
        cand = [(x, y) for x in range(cols) for y in range(rows) if (x, y) not in rooms
                and sum((x + a, y + b) in rooms for a, b in D4) >= need
                and not any(special.get((x + a, y + b)) in avoid for a, b in D4)]
        if cand:
            secret, tier = rnd.choice(cand), need
            break
    rl = [dict(x=c[0], y=c[1], type="start" if c == start else special.get(c, "normal"), steps=dist[c])
          for c in sorted(rooms)]
    data = dict(cols=cols, rows=rows, level=level, start=list(start), rooms=rl,
                secret=list(secret) if secret else None, secret_tier=tier, restarts=restarts)
    params = dict(level=level, cols=cols, rows=rows)
    _write(out, {"recipe.json": _js(_recipe("roomgrid", seed, params, version)), "roomgrid.json": _js(data),
                 "map.svg": _roomgrid_svg(data)})
    return _done(dict(out=out, rooms=len(rl), restarts=restarts, boss_steps=far, secret_tier=tier), t0)


def _bfs(s, nb):
    dist, q = {s: 0}, deque([s])
    while q:
        c = q.popleft()
        for n in nb(c):
            if n not in dist:
                dist[n] = dist[c] + 1
                q.append(n)
    return dist


ROOM_COL = dict(start="#e8e2cf", normal="#cfc6ad", boss="#a8322b", treasure="#d9b43c", shop="#5f8f4e",
                secret="#555")
ROOM_COL["dead end"] = "#b7ad91"


def _roomgrid_svg(d):
    s, pad = 48, 20
    w, h = d["cols"] * s + 2 * pad, d["rows"] * s + 2 * pad
    body = ['<rect x="%d" y="%d" width="%d" height="%d" fill="#2b2b2b"/>' % (pad, pad, w - 2 * pad, h - 2 * pad)]
    have = {(r["x"], r["y"]) for r in d["rooms"]}
    for r in d["rooms"]:
        x, y = pad + r["x"] * s, pad + r["y"] * s
        body.append('<rect x="%d" y="%d" width="%d" height="%d" fill="%s" stroke="#111" stroke-width="2"/>'
                    % (x + 4, y + 4, s - 8, s - 8, ROOM_COL[r["type"]]))
        for a, b in ((1, 0), (0, 1)):
            if (r["x"] + a, r["y"] + b) in have:
                body.append('<rect x="%d" y="%d" width="%d" height="%d" fill="#cfc6ad"/>'
                            % (x + s / 2 - 5 + a * s / 2, y + s / 2 - 5 + b * s / 2, 10, 10))
        lab = dict(start="S", boss="B", treasure="T", shop="$").get(r["type"], "")
        body.append('<text x="%d" y="%d" font-size="16" text-anchor="middle" font-family="sans-serif">%s</text>'
                    % (x + s / 2, y + s / 2 + 6, lab))
    if d["secret"]:
        x, y = pad + d["secret"][0] * s, pad + d["secret"][1] * s
        body.append('<rect x="%d" y="%d" width="%d" height="%d" fill="none" stroke="#bbb" stroke-dasharray="4 3" '
                    'stroke-width="2"/>' % (x + 6, y + 6, s - 12, s - 12))
    return _svg(w, h, "\n".join(body), "room grid floor")


def _roomgrid_bars(d):
    D4 = ((1, 0), (-1, 0), (0, 1), (0, -1))
    rooms = {(r["x"], r["y"]): r for r in d["rooms"]}
    st = tuple(d["start"])
    dist = _bfs(st, lambda c: [(c[0] + a, c[1] + b) for a, b in D4 if (c[0] + a, c[1] + b) in rooms])
    boss = [k for k, r in rooms.items() if r["type"] == "boss"]
    ends = [k for k in rooms if k != st and sum((k[0] + a, k[1] + b) in rooms for a, b in D4) == 1]
    spec = [k for k, r in rooms.items() if r["type"] in ("boss", "treasure", "shop")]
    sec = d["secret"]
    sec_ok = sec is not None and tuple(sec) not in rooms and \
        sum((sec[0] + a, sec[1] + b) in rooms for a, b in D4) >= d["secret_tier"] >= 1
    adj = abs(boss[0][0] - st[0]) + abs(boss[0][1] - st[1]) if boss else 0
    return [("every room reached from the start", len(dist) == len(rooms), "%d rooms" % len(rooms)),
            ("one boss on the farthest dead end, not next to the start",
             len(boss) == 1 and boss[0] in ends and dist[boss[0]] == max(dist[e] for e in ends) and adj > 1,
             "boss %d steps" % (dist[boss[0]] if boss else -1)),
            ("treasure and shop on dead ends", all(k in ends for k in spec) and len(spec) == 3, "%d specials" % len(spec)),
            ("secret room touches enough rooms", sec_ok, "tier %d" % d["secret_tier"])]


# ---------------------------------------------------------------- 3. side-view platformer level

RW, RH = 10, 8


def gen_platformer(seed, out, cols=4, rows=4, version="0"):
    t0 = time.time()
    if not (2 <= cols <= 8 and 2 <= rows <= 8):
        raise ValueError("platformer needs --cols 2-8 and --rows 2-8")
    rnd = random.Random(seed)
    top = [[False] * cols for _ in range(rows)]
    bot = [[False] * cols for _ in range(rows)]
    onp = [[False] * cols for _ in range(rows)]
    x, y = rnd.randrange(cols), 0
    start, dx, path = (x, 0), rnd.choice((-1, 1)), [(x, 0)]
    onp[0][x] = True
    while True:
        roll = rnd.randint(1, 5)
        if roll in (1, 2):
            dx = -1
        elif roll in (3, 4):
            dx = 1
        down = roll == 5 or not (0 <= x + dx < cols)
        if down and roll != 5:
            dx = -dx
        if down:
            if y == rows - 1:
                break
            bot[y][x] = True
            y += 1
            top[y][x] = True
        else:
            x += dx
        onp[y][x] = True
        if (x, y) != path[-1]:
            path.append((x, y))
    end = (x, y)
    W, H = cols * RW, rows * RH
    g = [["#"] * W for _ in range(H)]
    for ry in range(rows):
        for rx in range(cols):
            ox, oy = rx * RW, ry * RH
            if not onp[ry][rx]:
                for yy in range(1, RH - 1):
                    for xx in range(1, RW - 1):
                        if rnd.random() < 0.5:
                            g[oy + yy][ox + xx] = "."
                continue
            for yy in range(0, 4):
                for xx in range(1, RW - 1):
                    if rnd.random() < 0.35:
                        g[oy + yy][ox + xx] = "."
            for yy in (4, 5):
                for xx in range(RW):
                    g[oy + yy][ox + xx] = "."
            if bot[ry][rx]:
                for yy in (6, 7):
                    for xx in (4, 5):
                        g[oy + yy][ox + xx] = "."
            if top[ry][rx]:
                for yy in range(0, 4):
                    for xx in (4, 5):
                        g[oy + yy][ox + xx] = "."
            if rnd.random() < 0.6:
                xx = rnd.choice((1, 2, 7, 8))
                g[oy + 5][ox + xx] = "#"
                g[oy + 4][ox + xx] = "."
            if rnd.random() < 0.4:
                xx = rnd.choice((1, 2, 3, 6, 7, 8))
                g[oy + 3][ox + xx] = "$" if g[oy + 3][ox + xx] == "." and rnd.random() < 0.5 else g[oy + 3][ox + xx]
    for xx in range(W):
        g[0][xx] = g[H - 1][xx] = "#"
    for yy in range(H):
        g[yy][0] = g[yy][W - 1] = "#"

    def spot(room):
        ox, oy = room[0] * RW, room[1] * RH
        opts = [ox + xx for xx in (1, 2, 3, 6, 7, 8) if g[oy + 5][ox + xx] == "." and g[oy + 6][ox + xx] == "#"
                and 0 < ox + xx < W - 1]
        return rnd.choice(opts), oy + 5

    ex, ey = spot(start)
    g[ey][ex] = "E"
    xx, yy = spot(end)
    while (xx, yy) == (ex, ey):
        xx, yy = spot(end)
    g[yy][xx] = "X"
    types = [[(2 if bot[r][c] else 3 if top[r][c] else 1) if onp[r][c] else 0 for c in range(cols)]
             for r in range(rows)]
    data = dict(cols=cols, rows=rows, room_w=RW, room_h=RH, types=types, path=[list(p) for p in path],
                tiles=["".join(r) for r in g], key={"#": "solid", ".": "air", "E": "entrance", "X": "exit",
                                                    "$": "treasure"})
    params = dict(cols=cols, rows=rows)
    _write(out, {"recipe.json": _js(_recipe("platformer", seed, params, version)), "level.json": _js(data),
                 "map.svg": _platformer_svg(data)})
    ok, steps = _platformer_reach(data["tiles"])
    return _done(dict(out=out, rooms_on_path=len(path), reachable=ok, steps=steps), t0)


def _platformer_reach(tiles):
    H, W = len(tiles), len(tiles[0])
    solid = lambda x, y: tiles[y][x] == "#"  # noqa: E731
    s = e = None
    for y in range(H):
        for x in range(W):
            if tiles[y][x] == "E":
                s = (x, y)
            elif tiles[y][x] == "X":
                e = (x, y)

    def nb(c):
        x, y = c
        if not solid(x, y + 1):
            return [(x, y + 1)]
        res = []
        for d in (-1, 1):
            if not solid(x + d, y):
                res.append((x + d, y))
            if not solid(x, y - 1) and not solid(x + d, y - 1):
                res.append((x + d, y - 1))
        return res

    if s is None or e is None:
        return False, -1
    dist = _bfs(s, nb)
    return e in dist, dist.get(e, -1)


def _platformer_svg(d):
    s = 12
    t = d["tiles"]
    H, W = len(t), len(t[0])
    body = []
    col = {"#": "#5b4a3a", "$": "#e0b23a", "E": "#3f8a4a", "X": "#a8322b"}
    for y, row in enumerate(t):
        for x, ch in enumerate(row):
            if ch in col:
                body.append('<rect x="%d" y="%d" width="%d" height="%d" fill="%s"/>' % (x * s, y * s, s, s, col[ch]))
    for px, py in d["path"]:
        body.append('<rect x="%d" y="%d" width="%d" height="%d" fill="none" stroke="#3d6fa8" stroke-width="2" '
                    'stroke-dasharray="6 4"/>' % (px * d["room_w"] * s, py * d["room_h"] * s, d["room_w"] * s,
                                                   d["room_h"] * s))
    return _svg(W * s, H * s, "\n".join(body), "platformer level")


def _platformer_bars(d):
    ok, steps = _platformer_reach(d["tiles"])
    tt = d["types"]
    path = [tuple(p) for p in d["path"]]
    rule = all(tt[y][x] > 0 for x, y in path) and all(
        tt[y][x] == 0 for y in range(d["rows"]) for x in range(d["cols"]) if (x, y) not in path)
    drops = [(a, b) for a, b in zip(path, path[1:]) if b[1] == a[1] + 1]
    drop_ok = all(tt[a[1]][a[0]] == 2 and tt[b[1]][b[0]] in (2, 3) for a, b in drops)
    return [("exit reached from the entrance by walking, jumping one tile and falling", ok, "%d moves" % steps),
            ("start in the top row, exit in the bottom row", path[0][1] == 0 and path[-1][1] == d["rows"] - 1,
             "%d rooms on the path" % len(path)),
            ("room types: path rooms 1-3, others 0, drop out is 2, landing is 2 or 3", rule and drop_ok,
             "%d drops" % len(drops))]


# ---------------------------------------------------------------- 4. wave function collapse tiles

WFC_TILES = ("deep", "water", "sand", "grass", "forest", "hill", "mountain", "snow")
WFC_WEIGHT = (3, 3, 2, 6, 4, 2, 1.5, 0.7)
WFC_PAIRS = (("deep", "water"), ("water", "sand"), ("sand", "grass"), ("grass", "forest"), ("grass", "hill"),
             ("forest", "hill"), ("hill", "mountain"), ("mountain", "snow"))
WFC_COL = ("#2f5d8a", "#5b8fc2", "#e2d59b", "#9cc06b", "#4e7d3f", "#b39b67", "#8a7f74", "#f4f4f4")


def _wfc_allowed():
    n = len(WFC_TILES)
    ok = [[i == j for j in range(n)] for i in range(n)]
    for a, b in WFC_PAIRS:
        i, j = WFC_TILES.index(a), WFC_TILES.index(b)
        ok[i][j] = ok[j][i] = True
    return ok


def gen_wfc(seed, out, w=48, h=32, island=False, clump=6, share=0, version="0"):
    """Terrain tiles by wave function collapse. share > 0 draws this map's own terrain mix (one random share per
    tile), pre-collapses `share` random cells by that mix and scales the solver's weights by it, so each map has
    its own character and no single patch runs away with the map (more-map-types.md section 4)."""
    t0 = time.time()
    if not (4 <= w <= 160 and 4 <= h <= 160 and 0 <= clump <= 50 and 0 <= share <= w * h // 4):
        raise ValueError("wfc needs --w and --h from 4 to 160, --clump 0-50 and --share 0 to a quarter of the cells")
    rnd = random.Random(seed)
    n = len(WFC_TILES)
    ok = _wfc_allowed()
    full = (1 << n) - 1
    sup = [[sum(1 << j for j in range(n) if ok[i][j]) for i in range(n)]]  # support mask per tile
    sup = sup[0]
    base = (0.4, 0.6) + WFC_WEIGHT[2:] if island else WFC_WEIGHT  # an island needs land to win the middle
    wt, mix = base, None
    restarts = 0
    while True:
        dom = [full] * (w * h)
        pre = []
        if island:
            pre = [i for i in range(w * h) if i % w in (0, w - 1) or i // w in (0, h - 1)]
            for i in pre:
                dom[i] = 1
            core = [i for i in range(w * h) if _in_core(i % w, i // w, w, h)]
            for i in core:
                dom[i] = 1 << WFC_TILES.index("grass")
            pre = pre + core
        q = deque(pre if pre else [])
        bad = not _wfc_prop(dom, q, w, h, sup)
        if share and not bad:
            mix, bad = _wfc_share(dom, w, h, sup, share, random.Random("%d:share:%d" % (seed, restarts)))
            wt = tuple(base[j] * mix[j] * n for j in range(n))
        while not bad:
            best, bi = None, -1
            for i, m in enumerate(dom):
                if m & (m - 1):
                    ws = [wt[j] for j in range(n) if m >> j & 1]
                    s = sum(ws)
                    ent = math.log(s) - sum(x * math.log(x) for x in ws) / s + rnd.random() * 1e-6
                    if best is None or ent < best:
                        best, bi = ent, i
            if bi < 0:
                break
            m = dom[bi]
            opts = [j for j in range(n) if m >> j & 1]
            bx, by_ = bi % w, bi // w
            near = [dom[yy * w + xx] for xx, yy in ((bx + 1, by_), (bx - 1, by_), (bx, by_ + 1), (bx, by_ - 1))
                    if 0 <= xx < w and 0 <= yy < h]
            cw = {j: wt[j] * (1 + clump * sum(1 for v in near if v == 1 << j)) for j in opts}
            x = rnd.uniform(0, sum(cw.values()))
            for j in opts:
                x -= cw[j]
                if x <= 0:
                    break
            dom[bi] = 1 << j
            bad = not _wfc_prop(dom, deque([bi]), w, h, sup)
        if not bad:
            break
        restarts += 1
        if restarts > 200:
            raise ValueError("wfc: no solution after 200 restarts")
    grid = [[dom[y * w + x].bit_length() - 1 for x in range(w)] for y in range(h)]
    data = dict(w=w, h=h, tiles=list(WFC_TILES), allowed=[list(p) for p in WFC_PAIRS], grid=grid,
                prefilled=len(pre), restarts=restarts)
    params = dict(w=w, h=h, island=island, clump=clump)
    if share:  # keys only when used, so maps made without --share regenerate byte for byte
        data.update(share=share, mix=[round(x, 4) for x in mix])
        params["share"] = share
    _write(out, {"recipe.json": _js(_recipe("wfc", seed, params, version)), "tiles.json": _js(data),
                 "map.svg": _grid_svg(grid, WFC_COL, 12, "wave function collapse tiles")})
    return _done(dict(out=out, cells=w * h, restarts=restarts), t0)


# harvestwright: 1yhf9c0 https://www.reddit.com/r/proceduralgeneration/comments/1yhf9c0/trying_to_add_more_variance_to_my_planet_generator/ tier - 2026-12-14 (gen wfc --share)
def _wfc_share(dom, w, h, sup, count, srnd):
    """Draw a terrain mix (one uniform share per tile, normalised) and pre-collapse `count` random open cells to
    tiles drawn from it, among those each cell still allows. Returns (mix, contradiction)."""
    n = len(WFC_TILES)
    mix = [srnd.random() for _ in range(n)]
    tot = sum(mix)
    mix = [x / tot for x in mix]
    free = [i for i in range(w * h) if dom[i] & (dom[i] - 1)]
    srnd.shuffle(free)
    for i in free[:count]:
        opts = [j for j in range(n) if dom[i] >> j & 1]
        if len(opts) < 2:
            continue
        x = srnd.uniform(0, sum(mix[j] for j in opts))
        for j in opts:
            x -= mix[j]
            if x <= 0:
                break
        dom[i] = 1 << j
        if not _wfc_prop(dom, deque([i]), w, h, sup):
            return mix, True
    return mix, False


def _in_core(x, y, w, h):
    """The island's pre-filled grass core: an ellipse a third of the map across."""
    return ((x - (w - 1) / 2) / (w / 6)) ** 2 + ((y - (h - 1) / 2) / (h / 6)) ** 2 <= 1


def _wfc_prop(dom, q, w, h, sup):
    while q:
        i = q.popleft()
        allow = 0
        m = dom[i]
        j = 0
        while m:
            if m & 1:
                allow |= sup[j]
            m >>= 1
            j += 1
        x, y = i % w, i // w
        for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if 0 <= nx < w and 0 <= ny < h:
                k = ny * w + nx
                nm = dom[k] & allow
                if nm != dom[k]:
                    if not nm:
                        return False
                    dom[k] = nm
                    q.append(k)
    return True


def _grid_svg(grid, cols, s, title):
    h, w = len(grid), len(grid[0])
    body = ['<rect x="%d" y="%d" width="%d" height="%d" fill="%s"/>' % (x * s, y * s, s, s, cols[v])
            for y, row in enumerate(grid) for x, v in enumerate(row)]
    return _svg(w * s, h * s, "\n".join(body), title)


def _wfc_bars(d):
    ok = _wfc_allowed()
    g, w, h = d["grid"], d["w"], d["h"]
    bad = sum(1 for y in range(h) for x in range(w) for nx, ny in ((x + 1, y), (x, y + 1))
              if nx < w and ny < h and not ok[g[y][x]][g[ny][nx]])
    pre_ok = True
    if d["prefilled"]:
        pre_ok = all(g[y][x] == 0 for y in range(h) for x in range(w) if x in (0, w - 1) or y in (0, h - 1))
        pre_ok = pre_ok and all(g[y][x] == 3 for y in range(h) for x in range(w) if _in_core(x, y, w, h))
    land = sum(1 for row in g for v in row if v >= 2)
    rows = [("every neighbour pair allowed", bad == 0, "%d bad pairs" % bad),
            ("pre-filled border kept", pre_ok, "%d cells pre-filled" % d["prefilled"]),
            ("restarts per finished map (the method's cost)", True, "%d restarts, land %.0f%%"
             % (d["restarts"], 100.0 * land / (w * h)))]
    if d.get("mix"):
        mix = d["mix"]
        got = [sum(row.count(j) for row in g) / float(w * h) for j in range(len(mix))]
        top = max(got)
        rows.append(("terrain mix recorded (one share per tile, summing to 1)", len(mix) == len(WFC_TILES)
                     and min(mix) >= 0 and abs(sum(mix) - 1) < 1e-3,
                     "largest tile %.0f%%, %.2f from the drawn mix (total variation; reported, not a bar)"
                     % (100 * top, 0.5 * sum(abs(a - b) for a, b in zip(got, mix)))))
    return rows


# ---------------------------------------------------------------- 5. fair skirmish map

SK_OPEN, SK_FOREST, SK_WATER, SK_ROCK = 0, 1, 2, 3
SK_COL = ("#b9c88a", "#3e6b35", "#4f86b8", "#7d756b")
SK_RES = (("food", 4, 6, 1), ("gold", 7, 10, 2), ("stone", 8, 11, 1), ("wood", 9, 13, 1))


def _sk_rot(c, N, players):
    x, y = c
    return (N - 1 - x, N - 1 - y) if players == 2 else (N - 1 - y, x)


def _sk_orbit(c, N, players):
    o = [c]
    for _ in range(players - 1):
        o.append(_sk_rot(o[-1], N, players))
    return o


def _noise(rnd, N, cell):
    k = N // cell + 2
    g = [[rnd.random() for _ in range(k)] for _ in range(k)]

    def at(x, y):
        fx, fy = x / cell, y / cell
        i, j = int(fx), int(fy)
        tx, ty = fx - i, fy - j
        tx, ty = tx * tx * (3 - 2 * tx), ty * ty * (3 - 2 * ty)
        a = g[j][i] * (1 - tx) + g[j][i + 1] * tx
        b = g[j + 1][i] * (1 - tx) + g[j + 1][i + 1] * tx
        return a * (1 - ty) + b * ty
    return at


def gen_skirmish(seed, out, size=64, players=2, version="0"):
    t0 = time.time()
    if players not in (2, 4) or not (32 <= size <= 160):
        raise ValueError("skirmish needs --players 2 or 4 and --size 32-160")
    rnd = random.Random(seed)
    N = size
    a, b = _noise(rnd, N, 9), _noise(rnd, N, 5)
    g = [[SK_OPEN] * N for _ in range(N)]
    for y in range(N):
        for x in range(N):
            canon = min(_sk_orbit((x, y), N, players))
            cx, cy = canon
            v, f = a(cx, cy), b(cx, cy)
            g[y][x] = SK_WATER if v < 0.2 else SK_ROCK if v > 0.85 else SK_FOREST if f > 0.68 else SK_OPEN
    s0 = (round(0.2 * N), round(0.2 * N)) if players == 4 else (round(0.2 * N), round(0.5 * N))
    starts = _sk_orbit(s0, N, players)

    def paint(cells, v):
        for c in cells:
            for o in _sk_orbit(c, N, players):
                g[o[1]][o[0]] = v

    paint([(x, y) for x in range(N) for y in range(N) if (x - s0[0]) ** 2 + (y - s0[1]) ** 2 <= 36], SK_OPEN)
    res = []
    taken = set()
    for kind, r0, r1, count in SK_RES:
        for _ in range(count):
            for _try in range(500):
                ang = rnd.uniform(0, 2 * math.pi)
                r = rnd.uniform(r0, r1)
                c = (round(s0[0] + r * math.cos(ang)), round(s0[1] + r * math.sin(ang)))
                orb = _sk_orbit(c, N, players)
                if all(1 <= o[0] < N - 1 and 1 <= o[1] < N - 1 for o in orb) and not taken & set(orb) and \
                        all(abs(o[0] - t[0]) + abs(o[1] - t[1]) > 2 for o in orb for t in taken):
                    break
            else:
                raise ValueError("skirmish: no room for %s" % kind)
            if kind == "wood":
                patch = [(c[0] + i, c[1] + j) for i in range(-1, 2) for j in range(-1, 2)]
                paint([p for p in patch if 0 < p[0] < N - 1 and 0 < p[1] < N - 1], SK_FOREST)
            else:
                paint([(c[0] + i, c[1] + j) for i in range(-1, 2) for j in range(-1, 2)], SK_OPEN)
            for k, o in enumerate(orb):
                res.append(dict(kind=kind, player=k, x=o[0], y=o[1]))
            taken |= set(orb)
    # connection generation: carve the cheapest path from player 0 to each other start, copied to every player
    cost = {SK_OPEN: 1, SK_FOREST: 4, SK_ROCK: 12, SK_WATER: 20}
    blocked = {(r["x"], r["y"]) for r in res}
    own = [(r["x"], r["y"]) for r in res if r["player"] == 0]
    for t in starts[1:] + own:  # starts first, then a way to each of player 0's resources, copied to all
        p = _astar(s0, t, N, lambda c: None if c in blocked else cost[g[c[1]][c[0]]])
        paint([c for c in p if c not in blocked], SK_OPEN)
    res.sort(key=lambda r: (r["kind"], r["player"], r["x"], r["y"]))
    data = dict(size=N, players=players, symmetry="rot180" if players == 2 else "rot90",
                starts=[list(s) for s in starts], key=["open", "forest", "water", "rock"], grid=g, resources=res,
                rings={k: [r0, r1] for k, r0, r1, _ in SK_RES})
    params = dict(size=size, players=players)
    _write(out, {"recipe.json": _js(_recipe("skirmish", seed, params, version)), "skirmish.json": _js(data),
                 "map.svg": _skirmish_svg(data)})
    return _done(dict(out=out, players=players, resources=len(res)), t0)


def _astar(s, t, N, cost):
    D4 = ((1, 0), (-1, 0), (0, 1), (0, -1))
    best, prev, pq = {s: 0}, {}, [(0, 0, s)]
    while pq:
        _, d, c = heapq.heappop(pq)
        if c == t:
            break
        if d > best[c]:
            continue
        for dx, dy in D4:
            n = (c[0] + dx, c[1] + dy)
            if not (0 <= n[0] < N and 0 <= n[1] < N):
                continue
            k = cost(n) if n != t else 1
            if k is None:
                continue
            nd = d + k
            if nd < best.get(n, 1e18):
                best[n], prev[n] = nd, c
                heapq.heappush(pq, (nd + abs(n[0] - t[0]) + abs(n[1] - t[1]), nd, n))
    path, c = [], t
    while c in prev:
        path.append(c)
        c = prev[c]
    return [s] + path[::-1]


RES_COL = dict(food="#c0392b", gold="#f1c40f", stone="#bdc3c7", wood="#1e4d1a")


def _skirmish_svg(d):
    s = 8
    body = [_grid_svg(d["grid"], SK_COL, s, "").split("</title>\n", 1)[1].rsplit("\n</svg>", 1)[0]]
    for r in d["resources"]:
        body.append('<circle cx="%d" cy="%d" r="%d" fill="%s" stroke="#111"/>'
                    % (r["x"] * s + s / 2, r["y"] * s + s / 2, s * 0.7, RES_COL[r["kind"]]))
    for i, (x, y) in enumerate(d["starts"]):
        body.append('<rect x="%d" y="%d" width="%d" height="%d" fill="#fff" stroke="#111" stroke-width="2"/>'
                    '<text x="%d" y="%d" font-size="14" text-anchor="middle" font-family="sans-serif">P%d</text>'
                    % (x * s - s, y * s - s, 3 * s, 3 * s, x * s + s / 2, y * s + s, i + 1))
    N = d["size"]
    return _svg(N * s, N * s, "\n".join(body), "skirmish map")


def _skirmish_bars(d):
    N, P, g = d["size"], d["players"], d["grid"]
    sym = all(g[y][x] == g[_sk_rot((x, y), N, P)[1]][_sk_rot((x, y), N, P)[0]] for y in range(N) for x in range(N))
    rs = {(r["kind"], r["x"], r["y"]) for r in d["resources"]}
    sym_r = all((k, *_sk_rot((x, y), N, P)) in rs for k, x, y in rs)
    blocked = {(r["x"], r["y"]) for r in d["resources"]}
    passable = lambda c: g[c[1]][c[0]] == SK_OPEN and c not in blocked  # noqa: E731
    D4 = ((1, 0), (-1, 0), (0, 1), (0, -1))
    dists = []
    for s in d["starts"]:
        dist = _bfs(tuple(s), lambda c: [(c[0] + a, c[1] + b) for a, b in D4
                                         if 0 <= c[0] + a < N and 0 <= c[1] + b < N and passable((c[0] + a, c[1] + b))])
        dists.append(dist)
    conn = all(tuple(t) in dists[0] for t in d["starts"])

    def reach(dist, x, y, wood=False):  # used from a free square beside it (wood: beside its grove)
        near = [(x + i, y + j) for i in (-1, 0, 1) for j in (-1, 0, 1)] if wood else [(x, y)]
        v = [dist[(c[0] + a, c[1] + b)] + max(abs(c[0] - x), abs(c[1] - y)) for c in near for a, b in D4
             if (c[0] + a, c[1] + b) in dist]
        return min(v) + 1 if v else None

    fair, worst = True, []
    for kind in sorted({r["kind"] for r in d["resources"]}):
        per = []
        for p, dist in enumerate(dists):
            vals = [reach(dist, r["x"], r["y"], kind == "wood") for r in d["resources"] if r["kind"] == kind and r["player"] == p]
            per.append(None if None in vals else min(vals))
        if None in per or max(per) != min(per):
            fair = False
        worst.append("%s %s" % (kind, "/".join(str(v) for v in per)))
    ring = all(d["rings"][r["kind"]][0] - 1 <= math.hypot(r["x"] - d["starts"][r["player"]][0],
                                                          r["y"] - d["starts"][r["player"]][1])
               <= d["rings"][r["kind"]][1] + 1 for r in d["resources"])
    water = sum(1 for r in d["resources"] if g[r["y"]][r["x"]] == SK_WATER)
    return [("terrain and resources symmetric under %s" % d["symmetry"], sym and sym_r, "%d resources" % len(rs)),
            ("every start reaches every other start", conn, "%d players" % P),
            ("each player's walk to each resource is equal", fair, ", ".join(worst)),
            ("resources in their distance rings and on dry ground", ring and water == 0, "%d on water" % water)]


# ---------------------------------------------------------------- 6. octilinear metro diagram

DIRS8 = ((1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0), (-1, -1), (0, -1), (1, -1))
LINE_COL = ("#d4322c", "#1f6fb8", "#2b9a48", "#f0a020", "#8e44ad", "#00a3a3", "#7a5230", "#e75480")


def gen_metro(seed, out, lines=5, grid=40, name_style=None, version="0"):
    t0 = time.time()
    if not (2 <= lines <= 8 and 16 <= grid <= 100):
        raise ValueError("metro needs --lines 2-8 and --grid 16-100")
    rnd = random.Random(seed)
    G = grid
    rerolls = 0
    while True:
        used_seg, diag, ls = set(), {}, []
        for li in range(lines):
            for _try in range(200):
                side = rnd.randrange(4)
                t = rnd.randint(G // 6, G - 1 - G // 6)
                p = [(t, 1), (G - 2, t), (t, G - 2), (1, t)][side]
                d = [2, 4, 6, 0][side]
                c = G / 2
                want = math.atan2(c - p[1], c - p[0])
                d = min(range(8), key=lambda k: abs(math.remainder(math.atan2(DIRS8[k][1], DIRS8[k][0]) - want,
                                                                    2 * math.pi)))
                pts, seen = [p], {p}
                segs, dg = set(), {}
                straight = 0
                while True:
                    if straight >= 3 and rnd.random() < 0.18:
                        d = (d + rnd.choice((-1, 1))) % 8
                        straight = 0
                    q = (pts[-1][0] + DIRS8[d][0], pts[-1][1] + DIRS8[d][1])
                    if not (1 <= q[0] < G - 1 and 1 <= q[1] < G - 1) or q in seen:
                        break
                    seg = frozenset((pts[-1], q))
                    if seg in used_seg:
                        break
                    if d % 2:
                        sq = (min(pts[-1][0], q[0]), min(pts[-1][1], q[1]))
                        orient = (q[0] - pts[-1][0]) * (q[1] - pts[-1][1])
                        if diag.get(sq, orient) != orient or dg.get(sq, orient) != orient:
                            break
                        dg[sq] = orient
                    pts.append(q)
                    seen.add(q)
                    segs.add(seg)
                    straight += 1
                if len(pts) >= G // 2:
                    break
            used_seg |= segs
            diag.update(dg)
            ls.append(pts)
        node_lines = {}
        for li, pts in enumerate(ls):
            for p in pts:
                node_lines.setdefault(p, set()).add(li)
        inter = {p for p, s in node_lines.items() if len(s) > 1}
        # lines joined through interchanges
        adj = {i: set() for i in range(lines)}
        for p in inter:
            for a in node_lines[p]:
                adj[a] |= node_lines[p] - {a}
        if len(_bfs(0, lambda i: adj[i])) == lines:
            break
        rerolls += 1
        if rerolls > 100:
            raise ValueError("metro: lines never joined; try more --lines")
    stations = set(inter)
    for pts in ls:
        stations.add(pts[0])
        stations.add(pts[-1])
        gap = 0
        for p in pts[1:-1]:
            gap += 1
            if p in stations:
                gap = 0
            elif gap >= rnd.randint(2, 4) and not any(abs(p[0] - s[0]) <= 1 and abs(p[1] - s[1]) <= 1 for s in stations):
                stations.add(p)
                gap = 0
    st = sorted(stations)
    names = _names(seed, len(st), name_style)
    sid = {p: i for i, p in enumerate(st)}
    data = dict(grid=G, lines=[dict(id=i, colour=LINE_COL[i], name="Line %d" % (i + 1), nodes=[list(p) for p in pts],
                                    stations=[sid[p] for p in pts if p in stations])
                               for i, pts in enumerate(ls)],
                stations=[dict(id=i, x=p[0], y=p[1], name=names[i], lines=sorted(node_lines[p]),
                               interchange=p in inter) for i, p in enumerate(st)],
                rerolls=rerolls)
    data["labels"] = _metro_labels(data)
    params = dict(lines=lines, grid=grid, name_style=name_style)
    _write(out, {"recipe.json": _js(_recipe("metro", seed, params, version)), "metro.json": _js(data),
                 "map.svg": _metro_svg(data)})
    return _done(dict(out=out, lines=lines, stations=len(st), interchanges=len(inter), rerolls=rerolls), t0)


MS, MPAD = 18, 30  # metro px per grid step and margin


def _label_box(x, y, w, h, k, r):
    """Box (x0, y0, x1, y1) for a label of w x h at candidate k of 8 around (x, y), r px out."""
    dx, dy = DIRS8[k]
    cx = x + dx * (r + w / 2.0)
    cy = y + dy * (r + h / 2.0)
    return (cx - w / 2.0, cy - h / 2.0, cx + w / 2.0, cy + h / 2.0)


def _box_hit(a, b, gap=1.0):
    return a[0] < b[2] + gap and b[0] < a[2] + gap and a[1] < b[3] + gap and b[1] < a[3] + gap


def _seg_hits_box(p, q, b, pad=3.0):
    """Does segment p-q (a metro track, 6 px wide) touch box b grown by pad? Sampled every 2 px."""
    n = max(1, int(math.hypot(q[0] - p[0], q[1] - p[1]) / 2))
    for i in range(n + 1):
        x = p[0] + (q[0] - p[0]) * i / n
        y = p[1] + (q[1] - p[1]) * i / n
        if b[0] - pad <= x <= b[2] + pad and b[1] - pad <= y <= b[3] + pad:
            return True
    return False


def _metro_labels(d):
    """Greedy label placement: 8 candidate spots around each station at growing distances and three font
    sizes. A spot must stay on the canvas and clear every placed label and every station dot; among those the
    one crossing fewest track segments wins, ties to nearer and then to the preferred side. Busiest stations
    first. Text width is estimated at 0.6 em per character."""
    G = d["grid"]
    W = G * MS + 2 * MPAD
    P = lambda p: (MPAD + p[0] * MS, MPAD + p[1] * MS)  # noqa: E731
    segs = []
    for ln in d["lines"]:
        pts = [P(p) for p in ln["nodes"]]
        segs += [(p, q, min(p[0], q[0]) - 3, min(p[1], q[1]) - 3, max(p[0], q[0]) + 3, max(p[1], q[1]) + 3)
                 for p, q in zip(pts, pts[1:])]
    dot_boxes = []
    for st in d["stations"]:
        x, y = P((st["x"], st["y"]))
        r = 7 if st["interchange"] else 4
        dot_boxes.append((x - r, y - r, x + r, y + r))
    order = sorted(d["stations"], key=lambda s: (-len(s["lines"]), -sum(
        1 for t in d["stations"] if abs(t["x"] - s["x"]) + abs(t["y"] - s["y"]) <= 4), s["id"]))
    pref = (0, 7, 1, 4, 5, 3, 6, 2)  # E, NE, SE, W, NW, SW, N, S
    placed, out = [], {}
    for s in order:
        x, y = P((s["x"], s["y"]))
        best = None
        for fs in (10, 8, 7, 6):
            w, h = 0.6 * fs * len(s["name"]) + 2, fs + 2
            for r in (6, 10, 16, 24, 34, 48):
                for rank, k in enumerate(pref):
                    b = _label_box(x, y, w, h, k, r)
                    if b[0] < 1 or b[1] < 1 or b[2] > W - 1 or b[3] > W - 1:
                        continue
                    if any(_box_hit(b, o) for o in placed) or any(_box_hit(b, o, 0) for o in dot_boxes):
                        continue
                    cost = sum(1 for p, q, *sb in segs if _box_hit(b, sb, 0) and _seg_hits_box(p, q, b))
                    key = (cost, r, rank)
                    if best is None or key < best[0]:
                        best = (key, b, fs)
                if best is not None and best[0][0] == 0:
                    break
            if best is not None and best[0][0] == 0:
                break
        if best is None:  # nowhere free: leave it unnamed rather than overlap (the bar fails on these)
            out[s["id"]] = None
            continue
        _, b, fs = best
        placed.append(b)
        out[s["id"]] = dict(x0=round(b[0], 1), y0=round(b[1], 1), x1=round(b[2], 1), y1=round(b[3], 1),
                            size=fs, track_hits=best[0][0])
    return [out[s["id"]] for s in d["stations"]]


def _metro_svg(d):
    s, pad = MS, MPAD
    G = d["grid"]
    w = h = G * s + 2 * pad
    P = lambda p: (pad + p[0] * s, pad + p[1] * s)  # noqa: E731
    body = []
    for ln in d["lines"]:
        pts = " ".join("%d,%d" % P(p) for p in ln["nodes"])
        body.append('<polyline points="%s" fill="none" stroke="%s" stroke-width="6" stroke-linejoin="round" '
                    'stroke-linecap="round"/>' % (pts, ln["colour"]))
    labels = d.get("labels") or [None] * len(d["stations"])
    for stn in d["stations"]:
        x, y = P((stn["x"], stn["y"]))
        if stn["interchange"]:
            body.append('<circle cx="%d" cy="%d" r="7" fill="#fff" stroke="#111" stroke-width="3"/>' % (x, y))
        else:
            body.append('<circle cx="%d" cy="%d" r="4" fill="#fff" stroke="%s" stroke-width="2"/>'
                        % (x, y, d["lines"][stn["lines"][0]]["colour"]))
    for stn, lb in zip(d["stations"], labels):
        if lb is None:
            continue
        body.append('<text x="%.1f" y="%.1f" font-size="%d" font-family="sans-serif" fill="#222" '
                    'stroke="#fbf8f0" stroke-width="2.5" paint-order="stroke">%s</text>'
                    % (lb["x0"] + 1, lb["y1"] - 1 - 0.2 * lb["size"], lb["size"], stn["name"]))
    return _svg(w, h, "\n".join(body), "metro diagram")


def _metro_bars(d):
    octo, bends, share, cross = 0, 0, 0, 0
    segs, diag = {}, {}
    stations = {(s["x"], s["y"]) for s in d["stations"]}
    for ln in d["lines"]:
        pts = [tuple(p) for p in ln["nodes"]]
        prev = None
        for a, b in zip(pts, pts[1:]):
            v = (b[0] - a[0], b[1] - a[1])
            if v not in DIRS8:
                octo += 1
                continue
            k = DIRS8.index(v)
            if prev is not None and min((k - prev) % 8, (prev - k) % 8) > 1:
                bends += 1
            prev = k
            key = frozenset((a, b))
            if key in segs and segs[key] != ln["id"]:
                share += 1
            segs[key] = ln["id"]
            if k % 2:
                sq = (min(a[0], b[0]), min(a[1], b[1]))
                o = v[0] * v[1]
                if diag.get(sq, o) != o:
                    cross += 1
                diag[sq] = o
    nl = {}
    for ln in d["lines"]:
        for p in ln["nodes"]:
            nl.setdefault(tuple(p), set()).add(ln["id"])
    inter = {p for p, s in nl.items() if len(s) > 1}
    adj = {ln["id"]: set() for ln in d["lines"]}
    for p in inter:
        for a in nl[p]:
            adj[a] |= nl[p] - {a}
    conn = len(_bfs(0, lambda i: adj[i])) == len(d["lines"])
    ends = all(tuple(ln["nodes"][0]) in stations and tuple(ln["nodes"][-1]) in stations for ln in d["lines"])
    lab = d.get("labels") or []
    boxes = [(b["x0"], b["y0"], b["x1"], b["y1"]) for b in lab if b]
    W = d["grid"] * MS + 2 * MPAD
    lover = sum(1 for i in range(len(boxes)) for j in range(i) if _box_hit(boxes[i], boxes[j], 0))
    lout = sum(1 for b in boxes if b[0] < 0 or b[1] < 0 or b[2] > W or b[3] > W)
    lmiss = len(d["stations"]) - len(boxes)
    return [("labels: none overlap, none cut by the edge, every station named",
             bool(lab) and lover == 0 and lout == 0 and lmiss == 0,
             "%d overlaps, %d off canvas, %d unplaced, %d touch track"
             % (lover, lout, lmiss, sum(1 for b in lab if b and b["track_hits"] > 0))),
            ("every segment octilinear (multiples of 45 degrees)", octo == 0, "%d off-angle" % octo),
            ("no bend sharper than 45 degrees", bends == 0, "%d sharp bends" % bends),
            ("lines cross only at stations and never share track", cross == 0 and share == 0,
             "%d off-node crossings, %d shared" % (cross, share)),
            ("every line reaches every other through interchanges", conn, "%d interchanges" % len(inter)),
            ("every interchange and terminus is a station", inter <= stations and ends, "%d stations" % len(stations))]


# ---------------------------------------------------------------- 7. maze

def gen_maze(seed, out, w=24, h=16, algo="backtracker", braid=0.0, version="0"):
    t0 = time.time()
    if not (2 <= w <= 200 and 2 <= h <= 200 and 0 <= braid <= 1):
        raise ValueError("maze needs --w and --h from 2 to 200 and --braid 0-1")
    if algo not in ("backtracker", "wilson", "prim", "kruskal"):
        raise ValueError("maze --algo is backtracker, wilson, prim or kruskal")
    rnd = random.Random(seed)
    cells = [(x, y) for y in range(h) for x in range(w)]
    D4 = ((1, 0), (-1, 0), (0, 1), (0, -1))
    nb = lambda c: [(c[0] + a, c[1] + b) for a, b in D4 if 0 <= c[0] + a < w and 0 <= c[1] + b < h]  # noqa: E731
    links = set()
    link = lambda a, b: links.add((min(a, b), max(a, b)))  # noqa: E731
    if algo == "backtracker":
        st, seen = [rnd.choice(cells)], set()
        seen.add(st[0])
        while st:
            opts = [n for n in nb(st[-1]) if n not in seen]
            if not opts:
                st.pop()
                continue
            n = rnd.choice(opts)
            link(st[-1], n)
            seen.add(n)
            st.append(n)
    elif algo == "wilson":
        inm = {rnd.choice(cells)}
        for c in cells:
            if c in inm:
                continue
            walk, cur = {}, c
            while cur not in inm:
                n = rnd.choice(nb(cur))
                walk[cur] = n
                cur = n
            cur = c
            while cur not in inm:
                link(cur, walk[cur])
                inm.add(cur)
                cur = walk[cur]
    elif algo == "prim":
        s = rnd.choice(cells)
        inm, front = {s}, [(s, n) for n in nb(s)]
        while front:
            a, b = front.pop(rnd.randrange(len(front)))
            if b in inm:
                continue
            link(a, b)
            inm.add(b)
            front += [(b, n) for n in nb(b) if n not in inm]
    else:
        par = {c: c for c in cells}

        def find(c):
            while par[c] != c:
                par[c] = par[par[c]]
                c = par[c]
            return c
        walls = [(c, n) for c in cells for n in nb(c) if n > c]
        rnd.shuffle(walls)
        for a, b in walls:
            ra, rb = find(a), find(b)
            if ra != rb:
                par[ra] = rb
                link(a, b)
    deg = lambda c: sum((min(c, n), max(c, n)) in links for n in nb(c))  # noqa: E731
    dead0 = [c for c in cells if deg(c) == 1]
    removed = 0
    if braid > 0:
        for c in sorted(dead0, key=lambda _: rnd.random()):
            if deg(c) != 1 or rnd.random() >= braid:
                continue
            opts = [n for n in nb(c) if (min(c, n), max(c, n)) not in links]
            if not opts:
                continue
            best = [n for n in opts if deg(n) == 1] or opts
            link(c, rnd.choice(best))
            removed += 1
    ent, ext = (0, 0), (w - 1, h - 1)
    prev = {ent: None}
    q = deque([ent])
    while q:
        c = q.popleft()
        for n in nb(c):
            if n not in prev and (min(c, n), max(c, n)) in links:
                prev[n] = c
                q.append(n)
    sol, c = [], ext
    while c is not None:
        sol.append(list(c))
        c = prev[c]
    sol.reverse()
    data = dict(w=w, h=h, algo=algo, braid=braid, entrance=list(ent), exit=list(ext),
                links=sorted([list(a), list(b)] for a, b in links), solution=sol,
                dead_ends=sum(1 for c in cells if deg(c) == 1), dead_ends_before_braid=len(dead0))
    params = dict(w=w, h=h, algo=algo, braid=braid)
    _write(out, {"recipe.json": _js(_recipe("maze", seed, params, version)), "maze.json": _js(data),
                 "map.svg": _maze_svg(data)})
    return _done(dict(out=out, cells=w * h, dead_ends=data["dead_ends"], solution=len(sol)), t0)


def _maze_svg(d):
    s, pad = 20, 12
    w, h = d["w"], d["h"]
    links = {(tuple(a), tuple(b)) for a, b in d["links"]}
    body = []
    for y in range(h):
        for x in range(w):
            X, Y = pad + x * s, pad + y * s
            if not (((x, y), (x + 1, y)) in links) and (x, y) != tuple(d["exit"]):
                body.append('<line x1="%d" y1="%d" x2="%d" y2="%d"/>' % (X + s, Y, X + s, Y + s))
            if not (((x, y), (x, y + 1)) in links):
                body.append('<line x1="%d" y1="%d" x2="%d" y2="%d"/>' % (X, Y + s, X + s, Y + s))
    body.append('<line x1="%d" y1="%d" x2="%d" y2="%d"/>' % (pad + s, pad, pad + w * s, pad))
    body.append('<line x1="%d" y1="%d" x2="%d" y2="%d"/>' % (pad, pad, pad, pad + h * s))
    sol = " ".join("%d,%d" % (pad + x * s + s / 2, pad + y * s + s / 2) for x, y in d["solution"])
    return _svg(w * s + 2 * pad, h * s + 2 * pad,
                '<polyline points="%s" fill="none" stroke="#c0392b" stroke-width="2" stroke-opacity="0.35"/>\n'
                '<g stroke="#222" stroke-width="2" stroke-linecap="square">%s</g>' % (sol, "\n".join(body)), "maze")


def _maze_bars(d):
    w, h = d["w"], d["h"]
    links = {(tuple(a), tuple(b)) for a, b in d["links"]}
    adj = {}
    for a, b in links:
        adj.setdefault(a, []).append(b)
        adj.setdefault(b, []).append(a)
    seen = _bfs(tuple(d["entrance"]), lambda c: adj.get(c, []))
    legal = all(abs(a[0] - b[0]) + abs(a[1] - b[1]) == 1 for a, b in links)
    perfect = d["braid"] > 0 or len(links) == w * h - 1
    sol = d["solution"]
    sol_ok = sol[0] == d["entrance"] and sol[-1] == d["exit"] and all(
        (min(tuple(a), tuple(b)), max(tuple(a), tuple(b))) in links for a, b in zip(sol, sol[1:]))
    return [("every cell reached from the entrance", len(seen) == w * h, "%d cells" % (w * h)),
            ("passages join side neighbours only", legal, "%d passages" % len(links)),
            ("perfect maze: one route between any two cells (braid 0)", perfect,
             "%d passages, %d loops" % (len(links), len(links) - (w * h - 1))),
            ("solution runs entrance to exit", sol_ok, "%d steps, %d dead ends (%.0f%%)"
             % (len(sol) - 1, d["dead_ends"], 100.0 * d["dead_ends"] / (w * h)))]


# ---------------------------------------------------------------- 8. realms on a world

REALM_COL = ("#e6b8a2", "#b8d4e6", "#c9e6b8", "#e6dcb8", "#d4b8e6", "#b8e6d9", "#e6b8cf", "#d9d9a0",
             "#a0c4d9", "#d9a0a0", "#a0d9a8", "#c4a0d9")
REALM_LAND = ("#e6b8a2", "#f0d08a", "#c9e6b8", "#e6dcb8", "#d4b8e6", "#b9ddb0", "#e6b8cf", "#d9d9a0",
              "#cbb59a", "#d9a0a0", "#a0d9a8", "#c4a0d9")      # none that reads as sea


def realm_plan(parent, count=None, capitals=None):
    """How to share out this parent: the map's own borders, the capitals named, the map's own order of towns, or scores."""
    if capitals:
        return dict(count=len(capitals), by="named", capitals=list(capitals))
    f = os.path.join(parent, "import.json")
    d = _load(parent, "import.json") if os.path.isfile(f) else {}
    if d.get("realm") and count is None:
        return dict(by="drawn")
    if d.get("seats") and count is None:
        return dict(by="seats")
    if d.get("places"):
        marked = sum(1 for p in d["places"] if p["size"] >= 1e9)
        return dict(count=count or (min(12, marked) if marked > 1 else 6), by="size")
    return dict(count=count or 6)


def _tints(owner, nx, n):
    """A colour number per realm; two that touch differ (greedy, busiest first)."""
    if n <= len(REALM_LAND):
        return list(range(n))
    near = [set() for _ in range(n)]
    for c, k in enumerate(owner):
        for q in ((c + 1 if (c + 1) % nx else -1), c + nx, (c + nx + 1 if (c + 1) % nx else -1), (c + nx - 1 if c % nx else -1)):
            if k >= 0 and 0 <= q < len(owner) and owner[q] >= 0 and owner[q] != k:
                near[k].add(owner[q])
                near[owner[q]].add(k)
    tint = [None] * n
    for k in sorted(range(n), key=lambda k: (-len(near[k]), k)):
        used = {tint[q] for q in near[k]}
        free = [t for t in range(len(REALM_LAND)) if t not in used]
        tint[k] = min(free, key=lambda t: (tint.count(t), t)) if free else k % len(REALM_LAND)
    return tint


def _drawn_realms(seed, out, parent, version, t0):
    """The realms of an imported map with the borders it came with."""
    import mpw_gen as G
    m, d = _load(parent, "mesh.json"), _load(parent, "import.json")
    if not d.get("realm"):
        raise ValueError("realms: %s holds no drawn borders" % parent)
    land = [m["ocean"][i] == 0 and m["lake"][i] < 0 for i in range(m["nx"] * m["ny"])]
    keep = sorted({k for i, k in enumerate(d["realm"]) if k >= 0 and land[i]})
    owner = [keep.index(k) if k >= 0 and land[i] else -1 for i, k in enumerate(d["realm"])]
    sets = [f["properties"] for f in _load(parent, "features.geojson")["features"]
            if f["properties"].get("kind") == "settlement"]
    sets.sort(key=lambda p: p["id"])            # the map's own order: marked capitals first, then by size
    tint, realms, marks = _tints(owner, m["nx"], len(keep)), [], []
    for k, was in enumerate(keep):
        cells = [i for i, o in enumerate(owner) if o == k]
        mine = [p for p in sets if owner[p["cell"]] == k]
        r = dict(id=k, name=d["realms"][was], cells=len(cells), settlements=sorted(p["id"] for p in mine), tint=tint[k])
        if mine:
            r.update(capital=mine[0]["id"], capital_name=mine[0].get("name"))
            marks.append(mine[0])
        else:                                   # no town on it: the name stands near its middle
            mx, my = sum(m["x"][i] for i in cells) / len(cells), sum(m["y"][i] for i in cells) / len(cells)
            marks.append(dict(cell=min(cells, key=lambda i: ((m["x"][i] - mx) ** 2 + (m["y"][i] - my) ** 2, i)), bare=True))
        realms.append(r)
    unclaimed = sum(1 for i, o in enumerate(owner) if land[i] and o < 0)
    data = dict(parent=os.path.relpath(parent, out).replace(os.sep, "/"), source="drawn", owner=owner, realms=realms,
                unclaimed_land=unclaimed)
    params = dict(parent=data["parent"], by="drawn")
    _write(out, {"recipe.json": _js(_recipe("realms", seed, params, version)), "realms.json": _js(data),
                 "map.svg": _realms_map(data, m, marks)})
    return _done(dict(out=out, realms=len(realms), unclaimed=unclaimed, borders="as imported"), t0)


def _reach(m, land, seeds, temper):
    """Who holds each cell when realm k spreads from the cells seeds[k]: hills, high ground and rivers slow it."""
    nx, ny = m["nx"], m["ny"]
    owner, best, pq = [-1] * (nx * ny), [1e18] * (nx * ny), []
    for k, cells in enumerate(seeds):
        for c in cells:
            if best[c] > 0.0:
                best[c] = 0.0
                heapq.heappush(pq, (0.0, c, k))
    while pq:
        dcost, c, k = heapq.heappop(pq)
        if dcost > best[c] or owner[c] >= 0:
            continue
        owner[c] = k
        i, j = c % nx, c // nx
        for di in (-1, 0, 1):
            for dj in (-1, 0, 1):
                if not (di or dj):
                    continue
                a, b = i + di, j + dj
                if not (0 <= a < nx and 0 <= b < ny):
                    continue
                n = b * nx + a
                if not land[n] or owner[n] >= 0:
                    continue
                step = math.hypot(m["x"][n] - m["x"][c], m["y"][n] - m["y"][c])
                k_ = step * (1 + 12 * abs(m["h"][n] - m["h"][c]) + (2.0 if m["h"][n] > 0.45 else 0))
                if m["river"][n] and not m["river"][c]:
                    k_ += 3 * m["sp"]
                nd = dcost + k_ * temper[k]
                if nd < best[n]:
                    best[n] = nd
                    heapq.heappush(pq, (nd, n, k))
    return owner, best


def _seat_realms(seed, out, parent, version, t0):
    """The realms of an imported map that names them and draws no borders: each spreads from where its name stands."""
    m, d = _load(parent, "mesh.json"), _load(parent, "import.json")
    if not d.get("seats"):
        raise ValueError("realms: %s names no realms" % parent)
    land = [m["ocean"][i] == 0 and m["lake"][i] < 0 for i in range(m["nx"] * m["ny"])]
    ground = [i for i, v in enumerate(land) if v]
    if not ground:
        raise ValueError("realms: no land")
    names, seeds = [], []
    for p in d["seats"]:                        # a name in the sea beside its island still means the island
        x, y = p["x"], p["y"]
        c = min(ground, key=lambda i: ((m["x"][i] - x) ** 2 + (m["y"][i] - y) ** 2, i))
        if any(c in s and n != p["name"] for n, s in zip(names, seeds)):
            raise ValueError("realms: %s stands in the same place as another realm" % p["name"])
        if p["name"] not in names:
            names.append(p["name"])
            seeds.append([])
        seeds[names.index(p["name"])].append(c)
    rnd = random.Random(seed)
    temper = [rnd.uniform(0.85, 1.15) for _ in names]
    sets = [f["properties"] for f in _load(parent, "features.geojson")["features"]
            if f["properties"].get("kind") == "settlement"]
    sets.sort(key=lambda p: p["id"])            # the map's own order: marked capitals first, then by size
    marked = {p["name"] for p in d.get("places") or [] if p["size"] >= 1e9}
    marked = [p for p in sets if p.get("name") in marked and land[p["cell"]]]
    seat, pairs = {}, []
    for k, cells in enumerate(seeds if marked else ()):
        cost = _reach(m, land, [cells], [1.0])[1]
        pairs += [(cost[p["cell"]], k, i) for i, p in enumerate(marked) if cost[p["cell"]] < 1e18]
    for _, k, i in sorted(pairs):               # one capital to a realm, the easiest to reach from its name first
        if k not in seat and i not in seat.values():
            seat[k] = i
    for k, i in seat.items():
        if marked[i]["cell"] not in [c for s in seeds for c in s]:
            seeds[k].append(marked[i]["cell"])
    owner = _reach(m, land, seeds, temper)[0]
    tint, realms, marks = _tints(owner, m["nx"], len(names)), [], []
    for k, name in enumerate(names):
        mine = [p for p in sets if owner[p["cell"]] == k]
        if k in seat and marked[seat[k]] in mine:
            mine.sort(key=lambda p, own=marked[seat[k]]: (p is not own, p["id"]))
        r = dict(id=k, name=name, cells=owner.count(k), settlements=sorted(p["id"] for p in mine), tint=tint[k],
                 seats=seeds[k], reach=round(temper[k], 4))
        if mine:
            r.update(capital=mine[0]["id"], capital_name=mine[0].get("name"))
            marks.append(mine[0])
        else:
            marks.append(dict(cell=seeds[k][0], bare=True))
        realms.append(r)
    unclaimed = sum(1 for i, o in enumerate(owner) if land[i] and o < 0)
    data = dict(parent=os.path.relpath(parent, out).replace(os.sep, "/"), source="seats", owner=owner, realms=realms,
                unclaimed_land=unclaimed)
    params = dict(parent=data["parent"], by="seats")
    _write(out, {"recipe.json": _js(_recipe("realms", seed, params, version)), "realms.json": _js(data),
                 "map.svg": _realms_map(data, m, marks)})
    return _done(dict(out=out, realms=len(realms), unclaimed=unclaimed, borders="grown from the names"), t0)


def gen_realms(seed, out, parent, count=6, version="0", by=None, capitals=None):
    """by: None takes the best sites as capitals, "size" the largest towns of an imported map, "named" the
    towns in `capitals`, "drawn" keeps the borders of an imported map, "seats" grows the realms it names."""
    t0 = time.time()
    if by == "drawn":
        return _drawn_realms(seed, out, parent, version, t0)
    if by == "seats":
        return _seat_realms(seed, out, parent, version, t0)
    if not (2 <= count <= 12):
        raise ValueError("realms needs --count 2-12")
    m = _load(parent, "mesh.json")
    fe = _load(parent, "features.geojson")
    rnd = random.Random(seed)
    nx, ny = m["nx"], m["ny"]
    land = [m["ocean"][i] == 0 and m["lake"][i] < 0 for i in range(nx * ny)]
    sets = [f["properties"] for f in fe["features"] if f["properties"].get("kind") == "settlement"]
    rank = dict(city=0, town=1, village=2)
    sets.sort(key=lambda p: (rank.get(p.get("rank"), 3), -p.get("score", 0), p["id"]))
    caps, apart = [], 6 * m["sp"]
    if by == "size":
        sets.sort(key=lambda p: p["id"])
        places = _load(parent, "import.json").get("places") or []
        if sum(1 for p in places if p["size"] >= 1e9) >= count:
            apart = 0.0                         # the map says so, however close they stand
    if by == "named":
        apart, order = 0.0, []
        for name in capitals:
            hit = [p for p in sets if str(p.get("name", "")).lower() == name.lower()]
            if not hit:
                raise ValueError("no settlement is called %r" % name)
            if hit[0] in order:
                raise ValueError("%r is named twice" % name)
            order.append(hit[0])
        sets = order + [p for p in sets if p not in order]
    for p in sets:
        c = p["cell"]
        if not land[c]:
            continue
        if all(math.hypot(m["x"][c] - m["x"][q["cell"]], m["y"][c] - m["y"][q["cell"]]) > apart for q in caps):
            caps.append(p)
        if len(caps) == count:
            break
    if len(caps) < 2:
        raise ValueError("realms: the world has fewer than 2 settlements on land far enough apart")
    temper = [rnd.uniform(0.85, 1.15) for _ in caps]  # each realm's reach, so borders are not plain bisectors
    owner = _reach(m, land, [[p["cell"]] for p in caps], temper)[0]
    names = _names(seed + 7, len(caps))
    realms = []
    for k, p in enumerate(caps):
        cells = sum(1 for o in owner if o == k)
        towns = sorted(q["id"] for q in sets if owner[q["cell"]] == k)
        realms.append(dict(id=k, name="Realm of %s" % names[k], capital=p["id"], capital_name=p.get("name"),
                           cells=cells, settlements=towns, reach=round(temper[k], 4)))
    unclaimed = sum(1 for i in range(nx * ny) if land[i] and owner[i] < 0)
    data = dict(parent=os.path.relpath(parent, out).replace("\\", "/"), owner=owner, realms=realms,
                unclaimed_land=unclaimed)
    params = dict(parent=data["parent"], count=count)
    if by:
        params["by"] = by
    if capitals:
        params["capitals"] = list(capitals)
    _write(out, {"recipe.json": _js(_recipe("realms", seed, params, version)), "realms.json": _js(data),
                 "map.svg": (_realms_svg if _older(version, (1, 8)) else _realms_map)(data, m, caps)})
    return _done(dict(out=out, realms=len(realms), unclaimed=unclaimed), t0)


def _older(version, than):
    """True for a recipe made by a release before `than`: check must rebuild its picture as it was."""
    v = [int(t) if t.isdigit() else 0 for t in str(version).split(".")]
    return tuple(v[:len(than)]) < than


def _realms_map(d, m, caps):
    """Realms with the true coastline: every mesh triangle is shared out between its corners, then the sea is
    laid over it along the coast."""
    import mpw_gen as G
    s = 0.8
    X, Y, H, own, lake = m["x"], m["y"], m["h"], d["owner"], m["lake"]
    W, Ht = max(X) * s, max(Y) * s
    wet = [bool(v) for v in m["ocean"]]
    nb = G._neighbours(m)
    tone = list(own)
    for c in range(len(X)):
        if lake[c] >= 0:
            tone[c] = "lake"
        elif wet[c]:        # a sea corner takes the colour of the land beside it, so colour reaches the coast
            near = [(math.hypot(X[q] - X[c], Y[q] - Y[c]), q) for q in nb[c] if not wet[q]]
            tone[c] = None if not near else "lake" if lake[min(near)[1]] >= 0 else own[min(near)[1]]
    fill, sea, border = {}, [], []

    def P(p):
        return "%.1f %.1f" % (p[0] * s, p[1] * s)

    def path(ps):
        return "M" + "L".join(map(P, ps)) + "Z"
    tris = G._tris(m)
    for t in tris:
        if all(wet[c] for c in t):
            continue
        pts, tn = [(X[c], Y[c]) for c in t], [tone[c] for c in t]
        if tn[0] == tn[1] == tn[2]:
            fill.setdefault(tn[0], []).append(path(pts))
        else:
            mid = [((pts[i][0] + pts[(i + 1) % 3][0]) / 2, (pts[i][1] + pts[(i + 1) % 3][1]) / 2) for i in range(3)]
            cen = (sum(p[0] for p in pts) / 3, sum(p[1] for p in pts) / 3)
            for i in range(3):
                fill.setdefault(tn[i], []).append(path((pts[i], mid[i], cen, mid[i - 1])))
                a, b = tn[i], tn[(i + 1) % 3]
                if a != b and "lake" not in (a, b) and None not in (a, b):
                    border.append("M%sL%s" % (P(mid[i]), P(cen)))
        if any(wet[c] for c in t):      # the part under sea level, cut along the coast
            out = []
            for i in range(3):
                a, b = t[i], t[(i + 1) % 3]
                if wet[a]:
                    out.append((X[a], Y[a]))
                if wet[a] != wet[b]:
                    f = min(1.0, max(0.0, H[a] / (H[a] - H[b]))) if H[a] != H[b] else 0.5
                    out.append((X[a] + f * (X[b] - X[a]), Y[a] + f * (Y[b] - Y[a])))
            sea.append(path(out))
    body = ['<rect width="%.1f" height="%.1f" fill="#9cc3dc"/>' % (W, Ht)]
    for k in sorted((k for k in fill if k is not None), key=str):
        col = "#9cc3dc" if k == "lake" else REALM_LAND[(d["realms"][k].get("tint", k)) % len(
            REALM_LAND)] if k >= 0 else "#ddd"
        body.append('<path fill="%s" stroke="%s" stroke-width="0.7" d="%s"/>' % (col, col, "".join(fill[k])))
    body.append('<path class="borders" fill="none" stroke="#5a4636" stroke-width="1.4" stroke-linecap="round" d="%s"/>'
                % "".join(border))
    body.append('<path class="sea" fill="#9cc3dc" stroke="#9cc3dc" stroke-width="0.7" d="%s"/>' % "".join(sea))
    body.append('<path class="coast" fill="none" stroke="#39566b" stroke-width="1" d="%s"/>'
                % "".join("M" + "L".join(map(P, ln)) for ln in G.coast_lines(X, Y, H, tris)))
    for r, p in zip(d["realms"], caps):
        x, y = X[p["cell"]] * s, Y[p["cell"]] * s
        if p.get("bare"):
            body.append('<text x="%.1f" y="%.1f" font-size="12" font-family="serif" text-anchor="middle" stroke="#fff" '
                        'stroke-width="2.5" stroke-opacity="0.7" paint-order="stroke">%s</text>'
                        % (min(W - 45, max(45, x)), max(14, y), html.escape(r["name"])))
            continue
        body.append('<circle cx="%.1f" cy="%.1f" r="5" fill="#222"/><text x="%.1f" y="%.1f" font-size="12" '
                    'font-family="serif" text-anchor="middle" stroke="#fff" stroke-width="2.5" stroke-opacity="0.7" '
                    'paint-order="stroke">%s</text>' % (x, y, min(W - 45, max(45, x)), max(14, y - 8), html.escape(r["name"])))
    return _svg(W, Ht, chr(10).join(body), "realms")


def _realms_svg(d, m, caps):
    s = 0.8
    sp = m["sp"]
    body = ['<rect width="%d" height="%d" fill="#9cc3dc"/>' % (1000 * s, 1000 * s)]
    for i, o in enumerate(d["owner"]):
        if m["ocean"][i] == 0 and m["lake"][i] < 0:
            col = REALM_COL[o % len(REALM_COL)] if o >= 0 else "#ddd"
            body.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="%s"/>'
                        % ((m["x"][i] - sp / 2) * s, (m["y"][i] - sp / 2) * s, sp * s + 0.6, sp * s + 0.6, col))
    for r, p in zip(d["realms"], caps):
        c = p["cell"]
        x, y = m["x"][c] * s, m["y"][c] * s
        body.append('<circle cx="%.1f" cy="%.1f" r="5" fill="#222"/><text x="%.1f" y="%.1f" font-size="12" '
                    'font-family="serif" text-anchor="middle">%s</text>' % (x, y, x, y - 8, r["name"]))
    return _svg(1000 * s, 1000 * s, "\n".join(body), "realms")


def _realms_bars(d, folder):
    parent = os.path.normpath(os.path.join(folder, d["parent"]))
    m = _load(parent, "mesh.json")
    nx, ny = m["nx"], m["ny"]
    land = [m["ocean"][i] == 0 and m["lake"][i] < 0 for i in range(nx * ny)]
    own = d["owner"]
    sets = {f["properties"]["id"]: f["properties"] for f in _load(parent, "features.geojson")["features"]
            if f["properties"].get("kind") == "settlement"}

    def nb(c):
        i, j = c % nx, c // nx
        return [(j + b) * nx + i + a for a in (-1, 0, 1) for b in (-1, 0, 1)
                if (a or b) and 0 <= i + a < nx and 0 <= j + b < ny]

    if d.get("source") == "drawn":
        im = _load(parent, "import.json")
        same = [im["realm"][i] for i in range(nx * ny)]
        off = sum(1 for i in range(nx * ny) if land[i] and (d["realms"][own[i]]["name"] if own[i] >= 0 else None)
                  != (im["realms"][same[i]] if same[i] >= 0 else None))
        sea = sum(1 for i, o in enumerate(own) if o >= 0 and not land[i])
        lost = [r["name"] for r in d["realms"] if "capital" in r and own[sets[r["capital"]]["cell"]] != r["id"]]
        return [("capital inside its own realm", not lost, ", ".join(lost) or "%d realms" % len(d["realms"])),
                ("borders as imported", off == 0, "%d cells differ" % off),
                ("no sea claimed", sea == 0, "%d sea cells, %d land cells in no realm" % (sea, d["unclaimed_land"]))]
    if d.get("source") == "seats":
        said = {p["name"] for p in _load(parent, "import.json")["seats"]}
        loose = [r["name"] for r in d["realms"] if own.count(r["id"]) != len(_bfs(-1, lambda c, r=r: [
            q for q in (r["seats"] if c == -1 else nb(c)) if own[q] == r["id"]])) - 1]
        reach = _bfs(-1, lambda c: [q for r in d["realms"] for q in r["seats"]] if c == -1 else [q for q in nb(c) if land[q]])
        miss = sum(1 for c in reach if c != -1 and own[c] < 0)
        sea = sum(1 for i, o in enumerate(own) if o >= 0 and not land[i])
        lost = [r["name"] for r in d["realms"] if "capital" in r and own[sets[r["capital"]]["cell"]] != r["id"]]
        return [("every realm named on the map is there", said == {r["name"] for r in d["realms"]}, "%d realms" % len(said)),
                ("capital inside its own realm", not lost, ", ".join(lost) or "%d realms" % len(d["realms"])),
                ("every part of a realm holds its name or its capital", not loose, ", ".join(loose) or "whole"),
                ("all land reachable from a name is claimed, no sea claimed", miss == 0 and sea == 0,
                 "%d unclaimed reachable, %d sea, %d land on other islands" % (miss, sea, d["unclaimed_land"]))]
    split, cap_ok = [], True
    for r in d["realms"]:
        cap = sets[r["capital"]]["cell"]
        if own[cap] != r["id"]:
            cap_ok = False
        got = _bfs(cap, lambda c, k=r["id"]: [n for n in nb(c) if own[n] == k])
        if len(got) != r["cells"]:
            split.append(r["name"])
    caps = {sets[r["capital"]]["cell"] for r in d["realms"]}
    reach = _bfs(-1, lambda c: list(caps) if c == -1 else [n for n in nb(c) if land[n]])
    miss = sum(1 for c in reach if c != -1 and own[c] < 0)
    sea = sum(1 for i, o in enumerate(own) if o >= 0 and not land[i])
    return [("capital inside its own realm", cap_ok, "%d realms" % len(d["realms"])),
            ("every realm is one piece", not split, ", ".join(split) or "contiguous"),
            ("all land reachable from a capital is claimed, no sea claimed", miss == 0 and sea == 0,
             "%d unclaimed reachable, %d sea, %d land on other islands" % (miss, sea, d["unclaimed_land"]))]


# ---------------------------------------------------------------- 9. metroidvania world map with ability gates

ABILITIES = (("dash", "D", "dash gap", "#1f6fb8"), ("double-jump", "J", "high ledge", "#2b9a48"),
             ("swim", "W", "flooded passage", "#00a3a3"), ("grapple", "G", "wide chasm", "#8e44ad"),
             ("bomb", "B", "cracked wall", "#d4322c"), ("key", "K", "locked door", "#c9971c"))
ZONE_COL = ("#e8e2cf", "#d6e4f0", "#dcecd6", "#d4eeee", "#e6dcef", "#f3d9d6", "#f4e8c8")
D4 = ((1, 0), (-1, 0), (0, 1), (0, -1))


def gen_metroidvania(seed, out, cols=10, rows=7, abilities=4, loops=0.4, version="0"):
    """Lock and key by staged growth: zone 0 grows from the start, ability k sits deep in zone k, and every door
    into zone k+1 needs ability k (or an earlier one). Extra doors add loops, shortcuts and one-way drops."""
    t0 = time.time()
    if not (6 <= cols <= 24 and 4 <= rows <= 16 and 2 <= abilities <= len(ABILITIES) and 0 <= loops <= 1):
        raise ValueError("metroidvania needs --cols 6-24, --rows 4-16, --abilities 2-6, --loops 0-1")
    rnd = random.Random(seed)
    A = abilities
    restarts = 0
    while True:
        kinds = [a[0] for a in ABILITIES]
        rnd.shuffle(kinds)
        kinds = kinds[:A]
        n = max(A + 1, int(cols * rows * 0.62))
        per = [n // (A + 1) + (1 if z < n % (A + 1) else 0) for z in range(A + 1)]
        start = (0, rnd.randrange(rows))
        zone = {start: 0}
        doors = {}          # frozenset((a, b)) -> dict(gate=None|int, oneway=None|(from, to))
        items = {}          # ability index -> room
        ok = True
        for z in range(A + 1):
            if z > 0:
                # one gated door from any earlier room into a free cell starts zone z
                front = [(c, (c[0] + dx, c[1] + dy)) for c in sorted(zone) for dx, dy in D4
                         if 0 <= c[0] + dx < cols and 0 <= c[1] + dy < rows and (c[0] + dx, c[1] + dy) not in zone]
                # prefer leaving from the zone just finished, so the world reads as a chain of areas
                near = [f for f in front if zone[f[0]] == z - 1] or front
                if not near:
                    ok = False
                    break
                a, b = rnd.choice(near)
                zone[b] = z
                doors[frozenset((a, b))] = dict(gate=z - 1, oneway=None)
            mine = [c for c in zone if zone[c] == z]
            while len(mine) < per[z]:
                front = [(c, (c[0] + dx, c[1] + dy)) for c in mine for dx, dy in D4
                         if 0 <= c[0] + dx < cols and 0 <= c[1] + dy < rows and (c[0] + dx, c[1] + dy) not in zone]
                if not front:
                    break
                a, b = rnd.choice(front)
                zone[b] = z
                doors[frozenset((a, b))] = dict(gate=None, oneway=None)
                mine.append(b)
            if len(mine) < 2:
                ok = False
                break
            if z < A:
                entry = start if z == 0 else mine[0]
                inner = lambda c: [m for m in _mv_nb(c, doors) if zone.get(m) == z]  # noqa: E731
                dist = _bfs(entry, inner)
                far = max(dist.values())
                cand = sorted(c for c, v in dist.items() if v >= max(1, far - 1) and c != start)
                items[z] = rnd.choice(cand)
        if not ok:
            restarts += 1
            if restarts > 200:
                raise ValueError("metroidvania: could not grow the zones; try a bigger --cols/--rows")
            continue
        break
    last = [c for c in zone if zone[c] == A]
    entry = [c for c in last if any(zone.get(m, -1) < A for m in _mv_nb(c, doors))][0]
    dist = _bfs(entry, lambda c: [m for m in _mv_nb(c, doors) if zone.get(m) == A])
    boss = max(sorted(dist), key=lambda c: dist[c])
    # loops: extra doors between neighbouring rooms. Into a later zone: gated by that zone's ability (or an
    # earlier one). Same zone: open, a shortcut gated by an earlier ability, or a one-way drop.
    for c in sorted(zone):
        for dx, dy in ((1, 0), (0, 1)):
            m = (c[0] + dx, c[1] + dy)
            key = frozenset((c, m))
            if m not in zone or key in doors or rnd.random() >= loops:
                continue
            za, zb = zone[c], zone[m]
            if boss in (c, m):
                continue
            if za != zb:
                hi = max(za, zb)
                doors[key] = dict(gate=hi - 1, oneway=None)  # an earlier gate would make ability hi-1 optional
            else:
                r = rnd.random()
                if za > 0 and r < 0.35:
                    doors[key] = dict(gate=rnd.randrange(za), oneway=None)
                elif r < 0.6:
                    a, b = (c, m) if rnd.random() < 0.5 else (m, c)
                    doors[key] = dict(gate=None, oneway=[list(a), list(b)])
                else:
                    doors[key] = dict(gate=None, oneway=None)
    names = _names(seed, A + 1)
    data = dict(cols=cols, rows=rows, start=list(start), boss=list(boss),
                abilities=[dict(id=i, kind=k, letter=[x for x in ABILITIES if x[0] == k][0][1],
                                gate=[x for x in ABILITIES if x[0] == k][0][2], room=list(items[i]), zone=i)
                           for i, k in enumerate(kinds)],
                zones=[dict(id=z, name=names[z], rooms=sum(1 for c in zone if zone[c] == z)) for z in range(A + 1)],
                rooms=[dict(x=c[0], y=c[1], zone=zone[c]) for c in sorted(zone)],
                doors=sorted([dict(a=list(min(k)), b=list(max(k)), gate=v["gate"], oneway=v["oneway"])
                              for k, v in doors.items()], key=lambda d: (d["a"], d["b"])),
                restarts=restarts)
    data["walk"] = _mv_walk(data)["order"]
    params = dict(cols=cols, rows=rows, abilities=abilities, loops=loops)
    _write(out, {"recipe.json": _js(_recipe("metroidvania", seed, params, version)),
                 "metroidvania.json": _js(data), "map.svg": _mv_svg(data)})
    return _done(dict(out=out, rooms=len(zone), doors=len(doors), gated=sum(1 for v in doors.values()
                 if v["gate"] is not None), oneway=sum(1 for v in doors.values() if v["oneway"]),
                 restarts=restarts), t0)


def _mv_nb(c, doors):
    return [tuple(x for x in k if x != c)[0] for k in doors if c in k]


def _mv_graph(d):
    """Directed edges: room -> [(room, gate)] honouring one-way drops."""
    g = {}
    for dr in d["doors"]:
        a, b = tuple(dr["a"]), tuple(dr["b"])
        if dr["oneway"]:
            f, t = tuple(dr["oneway"][0]), tuple(dr["oneway"][1])
            g.setdefault(f, []).append((t, dr["gate"]))
        else:
            g.setdefault(a, []).append((b, dr["gate"]))
            g.setdefault(b, []).append((a, dr["gate"]))
    return g


def _mv_reach(g, src, have):
    return _bfs(src, lambda c: [t for t, gate in g.get(c, ()) if gate is None or gate in have])


def _mv_walk(d, without=None):
    """Play the map: walk everywhere the held abilities allow, pick up every reachable ability, repeat.
    Returns the rooms reached, the abilities held at first arrival in each room and the pickup order."""
    g = _mv_graph(d)
    where = {tuple(a["room"]): a["id"] for a in d["abilities"]}
    have, first, order = set(), {}, []
    while True:
        seen = _mv_reach(g, tuple(d["start"]), have)
        for c in seen:
            first.setdefault(c, frozenset(have))
        got = {where[c] for c in seen if c in where} - have - ({without} if without is not None else set())
        if not got:
            return dict(seen=seen, first=first, order=order, have=have)
        for i in sorted(got):
            order.append(i)
        have |= got


def _mv_svg(d):
    s, pad = 56, 24
    W = d["cols"] * s + 2 * pad
    leg_h = 26 + 18 * (len(d["abilities"]) + 2)
    H = d["rows"] * s + 2 * pad + leg_h
    ab = {a["id"]: a for a in d["abilities"]}
    col = {a[0]: a[3] for a in ABILITIES}
    body = ['<rect x="%d" y="%d" width="%d" height="%d" fill="#2b2b2b"/>' % (pad, pad, W - 2 * pad, d["rows"] * s)]
    for r in d["rooms"]:
        x, y = pad + r["x"] * s, pad + r["y"] * s
        body.append('<rect x="%d" y="%d" width="%d" height="%d" fill="%s" stroke="#111" stroke-width="2"/>'
                    % (x + 6, y + 6, s - 12, s - 12, ZONE_COL[r["zone"] % len(ZONE_COL)]))
    for dr in d["doors"]:
        (ax, ay), (bx, by) = dr["a"], dr["b"]
        cx, cy = pad + (ax + bx + 1) * s / 2.0, pad + (ay + by + 1) * s / 2.0
        horiz = ay == by
        w, h = (14, 16) if horiz else (16, 14)
        fill = "#e8e2cf" if dr["gate"] is None else col[ab[dr["gate"]]["kind"]]
        body.append('<rect x="%.1f" y="%.1f" width="%d" height="%d" fill="%s" stroke="#111" stroke-width="1"/>'
                    % (cx - w / 2.0, cy - h / 2.0, w, h, fill))
        if dr["gate"] is not None:
            body.append('<text x="%.1f" y="%.1f" font-size="10" font-weight="bold" text-anchor="middle" '
                        'font-family="sans-serif" fill="#fff">%s</text>' % (cx, cy + 3.5, ab[dr["gate"]]["letter"]))
        if dr["oneway"]:
            (fx, fy), (tx, ty) = dr["oneway"]
            vx, vy = tx - fx, ty - fy
            pts = [(cx + vx * 6, cy + vy * 6), (cx - vx * 3 + vy * 5, cy - vy * 3 + vx * 5),
                   (cx - vx * 3 - vy * 5, cy - vy * 3 - vx * 5)]
            body.append('<polygon points="%s" fill="#111"/>' % " ".join("%.1f,%.1f" % p for p in pts))
    for a in d["abilities"]:
        x, y = pad + a["room"][0] * s + s / 2.0, pad + a["room"][1] * s + s / 2.0
        body.append('<circle cx="%.1f" cy="%.1f" r="11" fill="%s" stroke="#111" stroke-width="2"/>'
                    % (x, y, col[a["kind"]]))
        body.append('<text x="%.1f" y="%.1f" font-size="12" font-weight="bold" text-anchor="middle" '
                    'font-family="sans-serif" fill="#fff">%s</text>' % (x, y + 4, a["letter"]))
    for c, lab, fill in ((d["start"], "S", "#111"), (d["boss"], "X", "#a8322b")):
        x, y = pad + c[0] * s + s / 2.0, pad + c[1] * s + s / 2.0
        body.append('<text x="%.1f" y="%.1f" font-size="20" font-weight="bold" text-anchor="middle" '
                    'font-family="sans-serif" fill="%s">%s</text>' % (x, y + 7, fill, lab))
    ly = pad + d["rows"] * s + 22
    body.append('<text x="%d" y="%d" font-size="12" font-weight="bold" font-family="sans-serif">Gates (door letter = '
                'ability needed; circle = where the ability is found)</text>' % (pad, ly))
    for i, a in enumerate(d["abilities"]):
        y = ly + 18 * (i + 1)
        body.append('<rect x="%d" y="%d" width="14" height="14" fill="%s" stroke="#111"/>'
                    % (pad, y - 11, col[a["kind"]]))
        body.append('<text x="%d" y="%d" font-size="10" font-weight="bold" text-anchor="middle" font-family="sans-serif" '
                    'fill="#fff">%s</text>' % (pad + 7, y, a["letter"]))
        body.append('<text x="%d" y="%d" font-size="11" font-family="sans-serif">%s: %s, found in %s (%d), opens %s'
                    '</text>' % (pad + 20, y, a["kind"], a["gate"], d["zones"][a["zone"]]["name"], a["zone"] + 1,
                                 d["zones"][a["zone"] + 1]["name"] if a["zone"] + 1 < len(d["zones"]) else "-"))
    y = ly + 18 * (len(d["abilities"]) + 1)
    body.append('<text x="%d" y="%d" font-size="11" font-family="sans-serif">S start, X boss, triangle: one-way drop, '
                'pale door: open; room colour = area</text>' % (pad, y))
    return _svg(W, H, "\n".join(body), "metroidvania world map")


def _mv_bars(d):
    rooms = {(r["x"], r["y"]) for r in d["rooms"]}
    A = len(d["abilities"])
    bad_door = sum(1 for dr in d["doors"] if tuple(dr["a"]) not in rooms or tuple(dr["b"]) not in rooms
                   or abs(dr["a"][0] - dr["b"][0]) + abs(dr["a"][1] - dr["b"][1]) != 1
                   or (dr["gate"] is not None and not 0 <= dr["gate"] < A))
    w = _mv_walk(d)
    reached = set(w["seen"])
    useless = [d["abilities"][i]["kind"] for i in range(A)
               if set(_mv_walk(d, without=i)["seen"]) >= rooms]
    # no softlock: from every room, holding what you held on first arriving, the start is reachable again
    g = _mv_graph(d)
    stuck = 0
    st = tuple(d["start"])
    for c, have in w["first"].items():
        if st not in _mv_reach(g, c, have):
            stuck += 1
    one_each = sorted(tuple(a["room"]) for a in d["abilities"])
    return [("doors only between side-neighbour rooms, gates name a real ability", bad_door == 0,
             "%d doors, %d bad" % (len(d["doors"]), bad_door)),
            ("completable: playing from the start reaches every room, every ability and the boss",
             reached == rooms and len(w["have"]) == A and tuple(d["boss"]) in reached,
             "%d of %d rooms, %d of %d abilities, pickup order %s"
             % (len(reached & rooms), len(rooms), len(w["have"]), A, w["order"])),
            ("no softlock: from every room the start is reachable with the abilities held on arrival", stuck == 0,
             "%d rooms strand the player" % stuck),
            ("every ability gates something (without it some room is out of reach)", not useless,
             ", ".join(useless) or "all %d needed" % A),
            ("one ability per room, none in the start room", len(set(one_each)) == A and st not in one_each,
             "%d items" % len(one_each))]


# ---------------------------------------------------------------- dispatch and check

GEN = dict(nodemap=gen_nodemap, roomgrid=gen_roomgrid, platformer=gen_platformer, wfc=gen_wfc,
           skirmish=gen_skirmish, metro=gen_metro, maze=gen_maze, realms=gen_realms, metroidvania=gen_metroidvania)
BARS = dict(nodemap=_nodemap_bars, roomgrid=_roomgrid_bars, platformer=_platformer_bars, wfc=_wfc_bars,
            skirmish=_skirmish_bars, metro=_metro_bars, maze=_maze_bars, metroidvania=_mv_bars)


def regenerate(d, out):
    rc = _load(d, "recipe.json")
    p = dict(rc["params"])
    if rc["kind"] == "realms":
        p["parent"] = os.path.normpath(os.path.join(d, p["parent"]))
    return GEN[rc["kind"]](rc["seed"], out, version=rc["tool_version"], **p)


def check(d, determinism=True):
    rc = _load(d, "recipe.json")
    kind = rc["kind"]
    data = _load(d, DATA[kind])
    rows = _realms_bars(data, d) if kind == "realms" else BARS[kind](data)
    if determinism:
        tmp = tempfile.mkdtemp(prefix="mpw-more-")
        try:
            out = os.path.join(tmp, os.path.basename(os.path.normpath(d)))
            if kind == "realms":  # keep the parent path the same relative distance away
                out = os.path.join(os.path.dirname(os.path.abspath(d)), ".regen-" + os.path.basename(d))
            regenerate(d, out)
            same = all(open(os.path.join(d, f), "rb").read() == open(os.path.join(out, f), "rb").read()
                       for f in ("recipe.json", DATA[kind], "map.svg"))
            if kind == "realms":
                shutil.rmtree(out, ignore_errors=True)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
        rows.append(("byte-identical regeneration", same, "recipe, data, map.svg"))
    return [(i + 1, n, ok, det) for i, (n, ok, det) in enumerate(rows)]
