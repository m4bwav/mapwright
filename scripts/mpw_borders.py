"""The borders of a `gen realms` folder as lines over the map they were made on."""
import json
import math
import os

import mpw_gen as G


def _load(d, name):
    with open(os.path.join(d, name), encoding="utf-8") as f:
        return json.load(f)


def _smooth(ln, closed):
    """Take the steps of the mesh out of a line; its ends stay where they are."""
    for _ in range(2):
        n = len(ln)
        ln = [ln[i] if not closed and i in (0, n - 1) else tuple(
            (ln[i - 1][k] + 2 * ln[i][k] + ln[(i + 1) % n][k]) / 4.0 for k in (0, 1)) for i in range(n)]
    return ln


def segments(m, owner):
    """Pieces of border between two realms, or a realm and unclaimed land: ends at the shore."""
    X, Y, H = m["x"], m["y"], m["h"]
    wet = [bool(v) for v in m["ocean"]]
    nb = G._neighbours(m)
    tone = []
    for c in range(len(X)):
        k = "lake" if m["lake"][c] >= 0 else owner[c]
        if wet[c]:          # a sea corner counts with the land beside it, so a border runs on to the shore
            near = [(math.hypot(X[q] - X[c], Y[q] - Y[c]), q) for q in nb[c] if not wet[q]]
            q = min(near)[1] if near else None
            k = None if q is None else "lake" if m["lake"][q] >= 0 else owner[q]
        tone.append(k)
    out = []
    for t in G._tris(m):
        tn = [tone[c] for c in t]
        if tn[0] == tn[1] == tn[2] or all(wet[c] for c in t):
            continue
        cen = tuple(sum(v[c] for c in t) / 3.0 for v in (X, Y, H))
        for i in range(3):
            a, b = t[i], t[(i + 1) % 3]
            if tn[i] == tn[(i + 1) % 3] or None in (tone[a], tone[b]) or "lake" in (tone[a], tone[b]):
                continue
            mid = tuple((v[a] + v[b]) / 2.0 for v in (X, Y, H))
            p, q = mid, cen
            if p[2] < 0 and q[2] < 0:
                continue
            if (p[2] < 0) != (q[2] < 0):
                f = p[2] / (p[2] - q[2])
                cut = tuple(p[k] + f * (q[k] - p[k]) for k in range(3))
                p, q = (cut, q) if p[2] < 0 else (p, cut)
            out.append(((round(p[0], 3), round(p[1], 3)), (round(q[0], 3), round(q[1], 3))))
    return out


def chains(segs):
    """Join the pieces end to end; a line stops where three realms meet."""
    at = {}
    for i, (a, b) in enumerate(segs):
        at.setdefault(a, []).append(i)
        at.setdefault(b, []).append(i)
    used, out = set(), []

    def walk(p, i):
        ln = [p]
        while i is not None and i not in used:
            used.add(i)
            a, b = segs[i]
            p = b if p == a else a
            ln.append(p)
            on = [j for j in at[p] if j not in used]
            i = on[0] if len(at[p]) == 2 and on else None
        return ln
    for p in sorted(at):
        if len(at[p]) != 2:
            for i in at[p]:
                if i not in used:
                    out.append((walk(p, i), False))
    for i in range(len(segs)):
        if i not in used:
            ln = walk(segs[i][0], i)
            closed = len(ln) > 3 and ln[0] == ln[-1]
            out.append((ln[:-1] if closed else ln, closed))
    return out


def over(d, folder):
    """(border lines, realm labels) in map units for the map in `d` from the realms in `folder`."""
    if not os.path.isfile(os.path.join(folder, "realms.json")):
        raise ValueError("--realms wants a folder made by `gen realms`; %s has no realms.json" % folder)
    r = _load(folder, "realms.json")
    parent = os.path.normpath(os.path.join(folder, r["parent"]))
    rc, ok = _load(d, "recipe.json"), [os.path.abspath(d)]
    if rc.get("kind") == "region" and rc.get("parent", {}).get("path"):
        ok.append(os.path.abspath(os.path.join(d, rc["parent"]["path"])))
    if os.path.normcase(os.path.abspath(parent)) not in [os.path.normcase(p) for p in ok]:
        raise ValueError("the realms in %s were made on another map (%s)" % (folder, r["parent"]))
    m = _load(parent, "mesh.json")
    if len(m["x"]) != len(r["owner"]):
        raise ValueError("the map has changed since its realms were made; run `remake %s`" % folder)
    lines = [_smooth(ln, closed) + ([] if not closed else [None]) for ln, closed in chains(segments(m, r["owner"]))]
    x0, y0, x1, y1 = rc["extent"]
    labels = []
    for q in r["realms"]:
        cells = [c for c, k in enumerate(r["owner"]) if k == q["id"] and x0 < m["x"][c] < x1 and y0 < m["y"][c] < y1]
        if cells:
            mx, my = sum(m["x"][c] for c in cells) / len(cells), sum(m["y"][c] for c in cells) / len(cells)
            c = min(cells, key=lambda c: ((m["x"][c] - mx) ** 2 + (m["y"][c] - my) ** 2, c))
            name = q["name"]
            labels.append((name[9:] if name.startswith("Realm of ") else name, m["x"][c], m["y"][c], len(cells)))
    return lines, labels
