"""The legend of a map picture: its swatches in reading order, each with its colour and its place.

A swatch is an upright rectangle of one colour. A legend is four or more of them, of one size and evenly spaced,
in a column or a row, nearly all of different colours. The words beside them are not read here: whoever looks at
the picture adds those. A clean picture is read exactly; a second, looser pass takes what a JPEG has blurred.
"""
WIDE = (6, 160)         # pixels, the shortest and longest side of a swatch
TALL = (5, 90)
# steps of one channel inside a swatch, pixels its edge may wander, rows that may be missing, share of its rows whose
# ends stand within a pixel of its edge, pixels two swatches may differ in width and in height
CLEAN = (12, 1, 0, 0.7, 2, 3)
NOISY = (22, 4, 2, 0.7, 2, 4)
LOOSE = (22, 4, 2, 0.0, 4, 4)       # only inside a box the user gives
APART = 12              # steps of one channel between two colours that count as two
GAP = 4.0               # heights (or widths) between two swatches of one legend at most
EVEN = 3                # pixels the spacing may vary
SHARE = 0.011           # width of a swatch against the picture, at least, when nobody says where the legend is
BIG = 1500              # pixels across; a wider picture is searched at a fraction of its size
LEAST = 4               # swatches; three are enough inside a box the user gives
OWN = 0.8               # share of the swatches with a colour of their own


def _runs(row, w, same):
    """(x0, x1, colour) of each stretch of one colour in a row, x1 not included."""
    out, x = [], 0
    while x < w:
        i = 3 * x
        r, g, b = float(row[i]), float(row[i + 1]), float(row[i + 2])
        e = x + 1
        while e < w:
            j = 3 * e
            dr, dg, db = row[j] - r, row[j + 1] - g, row[j + 2] - b
            if abs(dr) > same or abs(dg) > same or abs(db) > same:
                break
            e += 1
            k = min(e - x, 16)              # the mean of the last pixels, so that noise in the first does not count
            r, g, b = r + dr / k, g + dg / k, b + db / k
        if WIDE[0] <= e - x <= WIDE[1]:
            out.append((x, e, (r, g, b)))
        x = e
    return out


def _far(a, b, by=APART):
    return max(abs(p - q) for p, q in zip(a, b)) > by


def _median(rows, x0, y0, x1, y1):
    mx, my = (x1 - x0) // 5, (y1 - y0) // 5
    px = [tuple(rows[y][3 * x:3 * x + 3]) for y in range(y0 + my, y1 - my) for x in range(x0 + mx, x1 - mx)]
    return tuple(sorted(p[c] for p in px)[len(px) // 2] for c in range(3))


def rectangles(img, box=None, how=CLEAN):
    """[(x0, y0, x1, y1, colour)] of the upright rectangles of one colour, the size of a swatch."""
    same, edge, miss, straight = how[:4]
    bx0, by0, bx1, by1 = box or (0, 0, img.w, img.h)
    done, live = [], []

    def close(s):
        y0, y1 = s[2], s[4] + 1
        if y1 - y0 < TALL[0]:
            return
        mid = tuple(sorted(c[i] for c in s[7])[len(s[7]) // 2] for i in range(3))
        ends = [k for k, c in enumerate(s[7]) if not _far(c, mid, same)]    # a blurred outline is not the swatch
        if not ends:
            return
        y0, y1 = s[8][ends[0]], s[8][ends[-1]] + 1
        if TALL[0] <= y1 - y0 <= TALL[1]:
            m = len(s[5]) // 2
            a, b = sorted(s[5])[m], sorted(s[6])[m]
            if all(sum(abs(v - e) <= 1 for v in vs) >= straight * len(vs) for vs, e in ((s[5], a), (s[6], b))):
                done.append((a, y0, b, y1))

    for y in range(by0, by1):
        left = {}
        for r in _runs(img.rows[y][3 * bx0:3 * bx1], bx1 - bx0, same):
            left.setdefault(r[0] + bx0, []).append((r[0] + bx0, r[1] + bx0, r[2]))
        nxt = []
        for s in live:                      # x0, x1, first row, colour, last row; of each row: x0, x1, colour, y
            hit = None
            for x in range(s[0] - edge, s[0] + edge + 1):
                for r in left.get(x, ()):
                    if abs(r[1] - s[1]) <= edge and not _far(r[2], s[3], same):
                        hit = r
                        break
                if hit:
                    break
            if hit:
                left[hit[0]].remove(hit)
                s[4] = y
                s[5].append(hit[0])
                s[6].append(hit[1])
                s[7].append(hit[2])
                s[8].append(y)
                nxt.append(s)
            elif y - s[4] <= miss:
                nxt.append(s)
            else:
                close(s)
        for rs in left.values():
            nxt.extend([r[0], r[1], y, r[2], y, [r[0]], [r[1]], [r[2]], [y]] for r in rs)
        live = nxt
    for s in live:
        close(s)
    return [d + (_median(img.rows, *d),) for d in done]


def _lines(rects, along, wide, tall):
    """Chains of like-sized, evenly spaced rectangles: along 1 is a column, 0 a row."""
    across, left, out = 1 - along, sorted(rects, key=lambda r: (r[along], r[1 - along])), []
    while left:
        chain, pace = [left.pop(0)], 0.0
        for r in left[:]:
            p = chain[-1]
            alike = abs((r[2] - r[0]) - (p[2] - p[0])) <= wide and abs((r[3] - r[1]) - (p[3] - p[1])) <= tall
            gap, step = r[along] - p[along + 2], (r[along] + r[along + 2] - p[along] - p[along + 2]) / 2.0
            if (alike and abs(r[across] - p[across]) <= wide
                    and -tall <= gap <= GAP * (p[along + 2] - p[along])
                    and (len(chain) < 2 or abs(step - pace) <= EVEN)):
                pace = step
                chain.append(r)
                left.remove(r)
        out.append(chain)
    return out


def _colours(chain):
    seen = []
    for r in chain:
        if all(_far(r[4], c) for c in seen):
            seen.append(r[4])
    return len(seen)


def _best(img, box, how):
    rects, slack, best = rectangles(img, box, how), how[5], []
    for along in (1, 0):
        lines = _lines(rects, along, *how[4:])
        chains = [c for c in lines if len(c) >= 3 and _colours(c) >= max(3, OWN * len(c))]
        if not chains:
            continue
        top = max(chains, key=lambda c: (_colours(c), len(c)))
        w, h = top[0][2] - top[0][0], top[0][3] - top[0][1]
        kin = [c for c in lines if abs(c[0][2] - c[0][0] - w) <= slack and abs(c[0][3] - c[0][1] - h) <= slack
               and any(abs(c[0][along] - q[along]) <= slack for q in top) and (
                   c is top or _colours(c) >= OWN * len(c) and (len(c) > 1 or box))]
        kin.sort(key=lambda c: c[0][1 - along])
        flat = [r for c in kin for r in c]
        if _colours(flat) < OWN * len(flat):
            flat = top
        if _colours(flat) > _colours(best):
            best = flat
    return best


def find(img, box=None):
    """The swatches of the legend, line by line, or [] when there is none."""
    if box:
        x0, y0, x1, y1 = box
        box = max(0, x0), max(0, y0), min(img.w, x1), min(img.h, y1)
        if box[0] >= box[2] or box[1] >= box[3]:
            raise ValueError("--legend wants x0,y0,x1,y1 in pixels, inside the picture")
    if not box and img.w > BIG:             # every k-th pixel is enough to find it; the colours come from all of them
        k = -(-img.w // BIG)
        small = type(img)(len(range(0, img.w, k)), len(range(0, img.h, k)),
                          [b"".join(bytes(row[i:i + 3]) for i in range(0, 3 * img.w, 3 * k)) for row in img.rows[::k]], "")
        out = [q + (_median(img.rows, *q),) for q in (
            (x0 * k, y0 * k, min(img.w, x1 * k), min(img.h, y1 * k)) for x0, y0, x1, y1, _ in find(small))]
        return out if out and out[0][2] - out[0][0] <= WIDE[1] else []
    clean, noisy = _best(img, box, CLEAN), _best(img, box, LOOSE if box else NOISY)
    best = noisy if _colours(noisy) > _colours(clean) else clean
    if not box and (len(best) < LEAST or best[0][2] - best[0][0] < SHARE * img.w):
        return []
    return best


def label(swatch, words, others):
    """The words on the line of a swatch, to its right and before the next swatch; None when none was read."""
    x0, y0, x1, y1 = swatch[:4]
    stop = min((o[0] for o in others if o[0] >= x1 and o[1] < y1 and o[3] > y0), default=float("inf"))
    end, out = x1, []
    for w in sorted(words, key=lambda w: w["box"][0]):
        a, b, c, d = w["box"]
        if a >= x1 - 2 and a < stop and y0 <= (b + d) / 2.0 <= y1 and a - end <= 4 * (y1 - y0):
            out.append(w["text"])
            end = c
    return " ".join(out) or None


def report(img, box=None, words=()):
    """What `read` says of the legend: (swatches, note), and an option of `import` with the names left to fill in."""
    sw = find(img, box)
    if not sw:
        return None, ("no three swatches of one size were found in this box; a smooth colour bar is not read" if box else
                      "no column or row of %d or more swatches was found; if the picture has a legend, give its box in "
                      "pixels: read PICTURE --legend x0,y0,x1,y1" % LEAST)
    rows = [dict(colour="#%02x%02x%02x" % r[4], box=list(r[:4]), label=label(r, words, sw)) for r in sw]
    return dict(value=rows, status="swatches read; names only where OCR gave them",
                for_import=",".join("%s=%s" % (r["colour"], r["label"] or "?") for r in rows),
                note="Look at the picture: fill in each name marked ?, and count the swatches, for a JPEG can lose some"
                     + ("" if box else " (--legend x0,y0,x1,y1 looks closer)") + ". Give the biomes to import "
                     "--biome-colours, or metres in place of names to --height-colours, without the water."), None
