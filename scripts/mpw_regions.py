"""Areas enclosed by border lines drawn on a map picture.

The lines may be dashed or broken by lettering. From every land pixel the distance to the nearest border pixel is
taken; areas grow from the places farthest from any border, and two that meet stay apart when the opening between
them is narrow for their size. A small island with no border line on it belongs to the realm of the shore beside it,
or to none when it lies far out.
"""
import heapq

OPEN = 0.28             # two areas are one when the opening is wider than this share of the smaller one's depth
LEAST = 0.004           # an area under this share of the land joins its neighbour
ISLAND = 0.02           # an island without any border line is a realm of its own from this share of the land
JOIN = 3                # dashes this many cells apart are one line
SHORE = 12              # an area reaches this many cells past its shore, to take in lakes and islets
LONG = 0.03             # a line shorter than this share of the picture is a speck of lettering


def _shrink(mask, w, h, k):
    return [bytearray(1 if any(any(mask[b][x:x + k]) for b in range(y, min(h, y + k))) else 0 for x in range(0, w, k))
            for y in range(0, h, k)]


def _lines(mask, W, H):
    """Only the marks that line up into something long."""
    left = {(x, y) for y in range(H) for x in range(W) if mask[y][x]}
    out = [bytearray(W) for _ in range(H)]
    while left:
        p = next(iter(left))
        left.discard(p)
        group = [p]
        for x, y in group:
            for b in range(y - JOIN, y + JOIN + 1):
                for a in range(x - JOIN, x + JOIN + 1):
                    if (a, b) in left:
                        left.discard((a, b))
                        group.append((a, b))
        xs, ys = [q[0] for q in group], [q[1] for q in group]
        if max(max(xs) - min(xs), max(ys) - min(ys)) >= LONG * max(W, H):
            for x, y in group:
                out[y][x] = 1
    return out


def split(border, water, w, h, k=2):
    """border, water: rows of 0 and 1. Returns (rows of area numbers at full size, 0 = none, how many)."""
    line = _shrink(border, w, h, k)
    W, H = len(line[0]), len(line)
    line = _lines(line, W, H)
    land = [not water[min(h - 1, y * k + k // 2)][min(w - 1, x * k + k // 2)] for y in range(H) for x in range(W)]
    n = W * H

    def near(c):
        x, y = c % W, c // W
        if x:
            yield c - 1
        if x < W - 1:
            yield c + 1
        if y:
            yield c - W
        if y < H - 1:
            yield c + W
    # distance to a border, walked over land only
    far, todo = [-1] * n, [y * W + x for y in range(H) for x in range(W) if line[y][x] and land[y * W + x]]
    for c in todo:
        far[c] = 0
    for c in todo:
        for q in near(c):
            if land[q] and far[q] < 0:
                far[q] = far[c] + 1
                todo.append(q)
    reached = [c for c in todo if far[c] > 0]
    if not reached:
        return None, 0
    # deepest first: a pixel joins the area beside it, and two areas that meet are joined or kept apart
    lab, root, deep, size = [0] * n, [0], [0], [0]

    def top(a):
        while root[a] != a:
            root[a] = root[root[a]]
            a = root[a]
        return a
    for c in sorted(reached, key=lambda c: (-far[c], c)):
        by = sorted({top(lab[q]) for q in near(c) if lab[q]}, key=lambda a: (-deep[a], a))
        if not by:
            root.append(len(root))
            deep.append(far[c])
            size.append(0)
            by = [len(root) - 1]
        a = by[0]
        for b in by[1:]:
            if far[c] > OPEN * deep[b]:
                root[b] = a
                size[a] += size[b]
        lab[c] = a
        size[a] += 1
    least = LEAST * sum(land)
    # hand the border itself, and areas too small to be a realm, to what lies beside them
    out = [0] * n
    pq = []
    for c in reached:
        a = top(lab[c])
        if size[a] >= least:
            out[c] = a
    for c in range(n):
        if out[c]:
            for q in near(c):
                if land[q] and far[q] >= 0 and not out[q]:
                    heapq.heappush(pq, (0, q, out[c]))
    while pq:
        d, c, a = heapq.heappop(pq)
        if out[c]:
            continue
        out[c] = a
        for q in near(c):
            if land[q] and far[q] >= 0 and not out[q]:
                heapq.heappush(pq, (d + 1, q, a))
    seen = bytearray(1 if v >= 0 else 0 for v in far)
    for c in range(n):                          # islands no line stands on
        if land[c] and not seen[c]:
            seen[c], isle = 1, [c]
            for p in isle:
                for q in near(p):
                    if land[q] and not seen[q]:
                        seen[q] = 1
                        isle.append(q)
            if len(isle) >= ISLAND * sum(land):
                root.append(len(root))
                for p in isle:
                    out[p] = len(root) - 1
    edge = [c for c in range(n) if out[c]]
    for _ in range(SHORE):
        step = []
        for c in edge:
            for q in near(c):
                if not out[q]:
                    out[q] = out[c]
                    step.append(q)
        edge = step
    ids = {a: i + 1 for i, a in enumerate(sorted({a for a in out if a}))}
    flat = [ids.get(a, 0) for a in out]
    return [[flat[(y // k) * W + x // k] for x in range(w)] for y in range(h)], len(ids)
