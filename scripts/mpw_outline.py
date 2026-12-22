"""Sea and land of a map whose coast is a drawn line and whose sea has the colour of the paper (`import --outline`).

The sea is what can be reached from the edge of the picture without crossing a line. Lines drawn by hand have gaps, so the
way is only taken where it is wider than a gap. Closing wider and wider gaps, the land grows in leaps while coasts still leak
and then hardly at all: the first gap after which it stays, twice running, is used.
"""
import mpw_import as I
import mpw_read as R

BLOCK = 24              # side of the blocks the paper's brightness is taken from, in pixels of a picture 1000 wide
DARK = 0.5              # a line is at least this part as dark, against the paper, as the darkest lines of the map
RING = 0.035            # the sea is looked for this far inside the edge, past a drawn border
GAPS = (0, 1, 2, 3, 4.5, 6)     # half widths of gaps, in pixels of a picture 1000 wide
LETTER = 0.00017        # islands under this part of the picture are dropped: the inside of a letter at sea looks like one
STAYS = 1.05            # the land stays when each of the next two wider gaps adds less than this
LEAST = 0.01            # part of the picture that must be land for a coast to be closed


def lines(img, unit):
    """The drawn lines: pixels much darker than the paper around them."""
    w, h, b = img.w, img.h, max(6, int(BLOCK * unit))
    lum = [bytearray((3 * r[i] + 6 * r[i + 1] + r[i + 2]) // 10 for i in range(0, 3 * w, 3)) for r in img.rows]
    bw, bh = (w + b - 1) // b, (h + b - 1) // b
    paper = []
    for q in range(bh):
        row = []
        for p in range(bw):
            v = sorted(x for y in range(q * b, min(h, q * b + b), 2) for x in lum[y][p * b:p * b + b:2])
            row.append(v[len(v) * 3 // 4])
        paper.append(row)
    paper = [[sorted(paper[y][x] for y in range(max(0, q - 1), min(bh, q + 2)) for x in range(max(0, p - 1), min(bw, p + 2)))[-3 if bw > 2 and bh > 2 else -1]
              for p in range(bw)] for q in range(bh)]
    count = [0] * 256
    for y in range(h):
        r, g = lum[y], paper[y // b]
        for x in range(w):
            count[max(0, g[x // b] - r[x])] += 1
    left, top = w * h // 200, 255
    while top > 1 and left > count[top]:
        left -= count[top]
        top -= 1
    least = max(25, int(DARK * top))
    return [bytearray(1 if paper[y // b][x // b] - lum[y][x] >= least else 0 for x in range(w)) for y in range(h)]


def thinned(img, k):
    """Every k-th pixel, but the darkest of its block, so that no line is lost."""
    rows = []
    for y in range(0, img.h, k):
        rs, out = img.rows[y:y + k], bytearray()
        for x in range(0, 3 * img.w, 3 * k):
            out += min((r[i:i + 3] for r in rs for i in range(x, min(3 * img.w, x + 3 * k), 3)), key=sum)
        rows.append(out)
    return R.Image(len(rows[0]) // 3, len(rows), rows, "thinned")


def _shares(ring, tag, wall, skip):
    """[length along the ring, areas] of each sea or land that the ring passes. Areas parted there by nothing but a box that
    is not map, such as a compass in the corner, are one."""
    runs, start = [], next((i for i, (x, y) in enumerate(ring) if tag[y][x]), 0)
    for x, y in ring[start:] + ring[:start]:
        t = tag[y][x]
        if t and runs and runs[-1][0] == t:
            runs[-1][1] += 1
        elif t:
            runs.append([t, 1, False])
        elif runs:
            if skip[y][x] and runs[-1][2] is False:
                runs[-1][2] = True                      # a box follows
            elif wall[y][x] and not skip[y][x]:
                runs[-1][2] = None                      # a line follows
    out = {r[0]: r[0] for r in runs}

    def root(i):
        while out[i] != i:
            i = out[i]
        return i
    for r, q in zip(runs, runs[1:] + runs[:1]):
        if r[2]:
            out[root(r[0])] = root(q[0])
    got = {}
    for t, k, _ in runs:
        g = got.setdefault(root(t), [0, set()])
        g[0] += k
        g[1].add(t)
    return list(got.values())


def read(img, skip, sea_at=(), gap=None):
    """(water, unknown, gap) of a line map: water rows, rows of the pixels to be voted on, and the gap that was closed.
    `skip` rows mark what is not map. The sea touches the edge of the picture, or it is every water that `sea_at` points into.
    """
    w, h = img.w, img.h
    unit = max(w, h) / 1000.0
    wall = lines(img, unit)
    wall = [bytearray(a | b for a, b in zip(r, s)) for r, s in zip(wall, skip)]
    far = I.chamfer(wall, w, h) if any(map(any, wall)) else [[1e9] * w for _ in range(h)]
    m = int(RING * max(w, h))
    a, b = w - 1 - m, h - 1 - m             # once around, in order
    ring = [(x, m) for x in range(m, a)] + [(a, y) for y in range(m, b)] + [(x, b) for x in range(a, m, -1)] + [(m, y) for y in range(b, m, -1)]
    tries, held = [], {}
    for g in (GAPS if gap is None else (gap / 2.0 / unit,)):
        g *= unit
        free = [bytearray(1 if v > g else 0 for v in r) for r in far]
        tag, comps = [[0] * w for _ in range(h)], I.blobs(free, w, h, diagonal=False)
        for i, c in enumerate(comps, 1):
            for x, y in c:
                tag[y][x] = i
        share = _shares(ring, tag, wall, skip)
        sea, q = set(), []
        for n, (x, y) in enumerate(sea_at):
            near = [(abs(p - x) + abs(q - y), tag[q][p]) for q in range(max(0, int(y - 4 - g)), min(h, int(y + 5 + g)))
                    for p in range(max(0, int(x - 4 - g)), min(w, int(x + 5 + g))) if tag[q][p]]
            if near:
                sea.add(min(near)[1])
                held[n] = comps[min(near)[1] - 1]
            elif n in held:                     # a lake too small for this gap keeps what it had
                q += held[n]
            else:
                raise ValueError("--sea-at: point %d lies on a line; name open water" % (n + 1))
        if share and not sea_at:
            sea |= max(share, key=lambda s: (s[0], [-i for i in sorted(s[1])]))[1]
        q += [p for i in sorted(sea) for p in comps[i - 1]]
        water = [bytearray(w) for _ in range(h)]
        for x, y in q:
            water[y][x] = 1
        for _ in range(int(g + 1)):             # back to the lines it was held away from
            nxt = []
            for x, y in q:
                for a, b in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                    if 0 <= a < w and 0 <= b < h and not water[b][a] and not wall[b][a]:
                        water[b][a] = 1
                        nxt.append((a, b))
            q = nxt
        dry = sum(1 for r, s in zip(water, wall) for v, u in zip(r[m:w - m], s[m:w - m]) if not v and not u)
        tries.append((dry, g, water))
        if len(tries) > 2 and tries[-3][0] >= LEAST * w * h and all(b[0] <= STAYS * a[0] for a, b in zip(tries[-3:], tries[-2:])):
            tries = tries[:-2]
            break
    dry, g, water = tries[-1]
    if dry < LEAST * w * h:
        raise ValueError("no closed coast found; its line may have wide gaps (--gap PIXELS closes them) or be too pale, or the sea wants naming (--sea-at)")
    rest = [bytearray(0 if a or b else 1 for a, b in zip(r, s)) for r, s in zip(water, wall)]
    for c in I.blobs(rest, w, h, diagonal=False):       # paper outside a drawn border is not land
        if all(min(x, y, w - 1 - x, h - 1 - y) < m for x, y in c):
            for x, y in c:
                wall[y][x] = 1
    return water, wall, 2 * g
