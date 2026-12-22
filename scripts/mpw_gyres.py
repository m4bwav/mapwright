"""Wind-driven ocean currents: a stream function for the whole sea, after Stommel (1948).

Water is one layer, driven by the trade winds, westerlies and polar easterlies and held back by a drag. The turning
of the planet grows towards the poles, and that alone gathers the return flow of every gyre into a narrow, fast current
on its western side. With psi the stream function (u = -dpsi/dy, v = dpsi/dx, y north):

    d/dx(r dpsi/dx) + d/dy(r dpsi/dy) + beta dpsi/dx = -d(tau)/dy

Land is water with an enormous drag, so every continent and island takes a value of its own and water can pass round it.
Speeds are relative. Density, depth, ice and the seasons are left out: there are no deep currents and no upwelling.
"""
import math

ACROSS = 60             # cells of the solving grid along the map's longer side
PAD = 0.2               # the sea goes on past the edge of the map by this share of its longer side
STICKY = 1e4            # drag of land over drag of water
LAYER = 1.5             # width of a western boundary current, cells
RADIUS_KM = 6371.0
# eastward wind stress, share of its largest value, at the equator, mid trades, their edge, mid westerlies, their edge,
# mid polar easterlies and the pole
WIND = (-0.35, -0.85, 0.0, 1.0, 0.0, -0.2, 0.0)


def stress(lat, hadley=30.0, ferrel=60.0):
    a = min(90.0, abs(lat))
    at = (0.0, hadley / 2, hadley, (hadley + ferrel) / 2, ferrel, (ferrel + 90) / 2, 90.0)
    for i in range(6):
        if a <= at[i + 1]:
            t = (a - at[i]) / ((at[i + 1] - at[i]) or 1.0)
            return WIND[i] + (WIND[i + 1] - WIND[i]) * (1 - math.cos(math.pi * t)) / 2
    return 0.0


def solve(land, beta, curl, drag, dx, dy):
    """psi on a grid of rows (north first). land: rows of 0 and 1; beta, curl: one value a row; psi is 0 outside.
    Elimination over a band, without pivoting: the matrix is diagonally dominant."""
    ny, nx = len(land), len(land[0])
    turn = nx < ny                              # number along the shorter side to keep the band narrow
    m = min(nx, ny)
    n = nx * ny
    r = [[drag * (STICKY if v else 1.0) for v in row] for row in land]

    def mean(a, b):
        return 2 * a * b / (a + b)
    rows, rhs = [], []
    for k in range(n):
        j, i = (k // m, k % m) if turn else (k % m, k // m)
        c = r[j][i]
        e = mean(c, r[j][i + 1]) / dx ** 2 if i + 1 < nx else 2 * c / dx ** 2
        w = mean(c, r[j][i - 1]) / dx ** 2 if i else 2 * c / dx ** 2
        nn = mean(c, r[j - 1][i]) / dy ** 2 if j else 2 * c / dy ** 2
        s = mean(c, r[j + 1][i]) / dy ** 2 if j + 1 < ny else 2 * c / dy ** 2
        b = beta[j] / dx                        # the eastern neighbour decides: Rossby waves carry news west
        row = [0.0] * (2 * m + 1)               # columns k - m .. k + m
        row[m] = -(e + w + nn + s + b)
        e += b
        if turn:
            left, right, up, down = w if i else 0, e if i + 1 < nx else 0, nn if j else 0, s if j + 1 < ny else 0
        else:
            left, right, up, down = nn if j else 0, s if j + 1 < ny else 0, w if i else 0, e if i + 1 < nx else 0
        row[m - 1] += left
        row[m + 1] += right
        row[0] += up
        row[2 * m] += down
        rows.append(row)
        rhs.append(curl[j])
    for k in range(n):
        top = rows[k]
        p = top[m]
        tail = top[m + 1:]
        v = rhs[k]
        for q in range(k + 1, min(n, k + m + 1)):
            row = rows[q]
            at = m - (q - k)
            f = row[at]
            if f:
                f /= p
                row[at + 1:at + 1 + m] = [a - f * b for a, b in zip(row[at + 1:at + 1 + m], tail)]
                rhs[q] -= f * v
    psi = [0.0] * (n + m)
    for k in range(n - 1, -1, -1):
        row = rows[k]
        psi[k] = (rhs[k] - sum(a * b for a, b in zip(row[m + 1:], psi[k + 1:k + 1 + m]))) / row[m]
    if turn:
        return [psi[j * m:j * m + nx] for j in range(ny)]
    return [[psi[i * m + j] for i in range(nx)] for j in range(ny)]


def flow(sea, width_km, height_km, lat_top, lat_bottom, hadley=30.0, ferrel=60.0, across=ACROSS):
    """Currents under a map. sea(fx, fy) -> bool for shares 0 to 1 of the map, y down.
    Returns dict nx, ny, u, v (east, north; rows from the top of the map, 1 = the fastest) and psi."""
    cell = max(width_km, height_km) / float(across)
    nx, ny = max(8, int(round(width_km / cell))), max(8, int(round(height_km / cell)))
    dx, dy = width_km / nx, height_km / ny
    px, py = int(math.ceil(PAD * max(width_km, height_km) / dx)), int(math.ceil(PAD * max(width_km, height_km) / dy))
    step = (lat_bottom - lat_top) / float(ny)           # degrees a row
    lats = [lat_top + step * (j + 0.5) for j in range(-py, ny + py)]
    first = next(i for i, v in enumerate(lats) if abs(v) <= 90)
    last = len(lats) - next(i for i, v in enumerate(reversed(lats)) if abs(v) <= 90)
    py0 = py - first
    lats = lats[first:last]
    grid = [[0 if sea((i + 0.5) / nx, (j + 0.5) / ny) else 1 for i in range(nx)] for j in range(ny)]
    land = []
    for j in range(len(lats)):
        row = grid[min(ny - 1, max(0, j - py0))]
        inside = 0 <= j - py0 < ny
        # past the edge only the row's own edge is known: land there goes on for a way, sea stays sea
        a, b = px // 3, px - px // 3
        land.append([0] * b + [row[0]] * a + (row if inside else row) + [row[-1]] * a + [0] * b)
    south = 1.0 if lat_bottom < lat_top else -1.0
    beta = [2 * math.cos(math.radians(v)) for v in lats]            # in units of the turning rate over the radius
    beta = [max(0.1, b) for b in beta]
    per = abs(step) / dy                                            # degrees a km
    curl = [-(stress(v + 0.5, hadley, ferrel) - stress(v - 0.5, hadley, ferrel)) * per for v in lats]
    beta_mid = 1.7                                                  # beta at about 30 degrees
    psi = solve(land, beta, curl, LAYER * dx * beta_mid, dx, dy)
    u, v, top = [], [], 0.0
    for j in range(py0, py0 + ny):
        ru, rv = [], []
        for i in range(px, px + nx):
            up, dn = psi[j - 1][i] if j else 0.0, psi[j + 1][i] if j + 1 < len(psi) else 0.0
            a, b = -(up - dn) / (2 * dy) * south, (psi[j][i + 1] - psi[j][i - 1]) / (2 * dx)
            if land[j][i]:
                a = b = 0.0
            ru.append(a)
            rv.append(b)
            top = max(top, math.hypot(a, b))
        u.append(ru)
        v.append(rv)
    k = 1.0 / top if top else 0.0
    return dict(nx=nx, ny=ny, u=[[a * k for a in r] for r in u], v=[[a * k for a in r] for r in v],
                psi=[r[px:px + nx] for r in psi[py0:py0 + ny]], land=grid)


# ------------------------------------------------------------------ drawing
GAP = 24.0              # pixels between two streamlines
LONG = 46.0             # longest streamline, pixels
STILL = 0.03            # water slower than this share of the fastest gets no arrow
ZONAL = 0.42            # north or south part of the direction under which a current is neither warm nor cold
COL = {"warm": "#c8442f", "cold": "#2f6fc8", "along": "#5b6b78"}
LABEL = {"warm": "warm current", "cold": "cold current", "along": "east-west current"}


def under(recipe, mesh, grid):
    """The currents of a world folder: flow() with its sea, its latitudes and its size."""
    import mpw_gen as G
    if recipe.get("parent"):
        raise ValueError("--gyres wants the whole world: a region does not hold the basins that drive its currents")
    p, (x0, y0, x1, y1) = recipe["params"], recipe["extent"]
    kmu = G.climate_km_per_unit(p["lat_top"], p["lat_bottom"], mesh)
    c = p.get("climate") or {}
    return flow(lambda fx, fy: mesh["ocean"][grid.near(x0 + fx * (x1 - x0), y0 + fy * (y1 - y0), 1)[0][1]],
                (x1 - x0) * kmu, (y1 - y0) * kmu, p["lat_top"], p["lat_bottom"], c.get("hadley", 30.0), c.get("ferrel", 60.0))


def at(F, fx, fy):
    """(east, north) at shares of the map, or None on land."""
    x, y = fx * F["nx"] - 0.5, fy * F["ny"] - 0.5
    i, j = int(math.floor(x)), int(math.floor(y))
    u = v = w = 0.0
    for b in (j, j + 1):
        for a in (i, i + 1):
            if 0 <= a < F["nx"] and 0 <= b < F["ny"] and not F["land"][b][a]:
                k = (1 - abs(x - a)) * (1 - abs(y - b))
                u, v, w = u + k * F["u"][b][a], v + k * F["v"][b][a], w + k
    return (u / w, v / w) if w > 0.3 else None


def streamlines(F, width, height, sea, lat):
    """[(kind, speed, points)] in pixels, fastest first, none closer than GAP. sea(px, py) -> bool; lat(py)."""
    down = -1.0 if lat(0) >= lat(height) else 1.0           # north is up on most maps
    seeds = []
    for j in range(int(height / (GAP / 2))):
        for i in range(int(width / (GAP / 2))):
            x, y = (i + 0.5) * GAP / 2, (j + 0.5) * GAP / 2
            q = at(F, x / width, y / height)
            if q and math.hypot(*q) >= STILL and sea(x, y):
                seeds.append((-round(math.hypot(*q), 6), y, x))
    taken, out = {}, []

    def free(x, y, mine):
        a, b = int(x // GAP), int(y // GAP)
        return all(who == mine or math.hypot(p - x, q - y) >= GAP * 0.8 for d in (-1, 0, 1) for e in (-1, 0, 1)
                   for p, q, who in taken.get((a + d, b + e), ()))
    for n, (s, y, x) in enumerate(sorted(seeds)):
        if not free(x, y, n):
            continue
        ends = []
        for way in (-1, 1):
            px, py, pts = x, y, []
            for _ in range(int(LONG / 4)):
                q = at(F, px / width, py / height)
                k = q and math.hypot(*q)
                if not k or k < STILL / 2:
                    break
                px, py = px + way * 2 * q[0] / k, py + way * 2 * down * q[1] / k
                if not (6 < px < width - 6 and 6 < py < height - 6 and sea(px, py) and free(px, py, n)):
                    break
                pts.append((px, py))
            ends.append(pts)
        line = ends[0][::-1] + [(x, y)] + ends[1]
        if len(line) < 8:
            continue
        for p, q in line:
            taken.setdefault((int(p // GAP), int(q // GAP)), []).append((p, q, n))
        rise = (line[-1][1] - line[0][1]) * down * (1 if lat(y) >= 0 else -1) / math.hypot(
            line[-1][0] - line[0][0], line[-1][1] - line[0][1])
        out.append(("along" if abs(rise) < ZONAL else "warm" if rise > 0 else "cold", -s, line))
    return out


def svg(lines):
    o = ['<g class="currents gyres" fill="none" stroke-linecap="round" stroke-linejoin="round">']
    for kind, speed, pts in lines:
        (ax, ay), (bx, by) = pts[-4], pts[-1]
        k = math.hypot(bx - ax, by - ay) or 1.0
        dx, dy, h = (bx - ax) / k, (by - ay) / k, 4.0 + 3.0 * speed
        o.append('<path stroke="%s" stroke-width="%.1f" d="M%sM%.1f %.1fL%.1f %.1fL%.1f %.1f"/>' % (
            COL[kind], 0.9 + 2.2 * math.sqrt(speed), "L".join("%.1f %.1f" % p for p in pts[::3] + pts[-1:]),
            bx - h * dx - h * 0.6 * dy, by - h * dy + h * 0.6 * dx, bx, by, bx - h * dx + h * 0.6 * dy, by - h * dy - h * 0.6 * dx))
    return o + ["</g>"]
