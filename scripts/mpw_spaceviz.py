"""mapwright space art: the drawn look of sector, system, planet globe and deck maps. Standard library only.

mpw_space.py makes the data and the proof bars; this module only draws it. Everything drawn comes from the
recipe's JSON; decoration (starfield, shading, cloud streaks on small discs) is seeded from the names so a
render is byte-stable.
"""
import base64
import math
from xml.sax.saxutils import escape

import mpw_names
import mpw_places as P
import mpw_sphere as SP

FONT = "'Segoe UI', 'Helvetica Neue', Helvetica, Arial, sans-serif"
MONO = "Consolas, 'DejaVu Sans Mono', 'Courier New', monospace"
SQ3 = math.sqrt(3.0)

# colours a viewer reads as each spectral class (pushed a little from blackbody for contrast on dark ground)
STAR_COL = {"O": "#9fb4ff", "B": "#b4c6ff", "A": "#d6e0ff", "F": "#f6f4ff", "G": "#ffe7a8", "K": "#ffb56b",
            "M": "#ff7f50", "D": "#e8f0ff", "L": "#c2452f", "T": "#8f2f4f"}
# (lit, mid, shadow) per body class
DISC = {"rocky": ("#e2b48a", "#a0714e", "#3a2416"), "ocean": ("#8fd0ff", "#2f7fd0", "#0a2550"),
        "gas": ("#f6dfb6", "#cf9a62", "#4a2c16"), "ice-giant": ("#c8f2fa", "#6fc3d6", "#173f50"),
        "ice": ("#ffffff", "#cfe0ec", "#4d6478"), "dwarf": ("#c9c4bc", "#8a847c", "#2a2724"),
        "moon": ("#d8d8d4", "#8e8e8c", "#262626")}
KIND_WORD = {"rocky": "rocky", "ocean": "ocean world", "gas": "gas giant", "ice-giant": "ice giant", "ice": "ice world",
             "dwarf": "dwarf", "moon": "moon"}


def _mix(v):
    v = (v ^ (v >> 30)) * 0xBF58476D1CE4E5B9 & 0xFFFFFFFFFFFFFFFF
    v = (v ^ (v >> 27)) * 0x94D049BB133111EB & 0xFFFFFFFFFFFFFFFF
    return v ^ (v >> 31)


def _hash(*k):
    """Deterministic float in [0, 1) from integers and strings (splitmix64 finaliser per item)."""
    v = 0x9E3779B97F4A7C15
    for x in k:
        if isinstance(x, str):
            for ch in x:
                v = _mix(v + ord(ch) + 0x9E3779B97F4A7C15)
            v = _mix(v + 0x632BE59BD9B4E019)
        else:
            v = _mix(v + (int(x) & 0xFFFFFFFFFFFFFFFF) + 0x9E3779B97F4A7C15)
    return (v >> 11) / float(1 << 53)


def _head(w, h, bg="#05070f"):
    return ['<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d">' % (w, h, w, h),
            '<defs><radialGradient id="bgv" cx="0.5" cy="0.45" r="0.75"><stop offset="0" stop-color="#101a33"/>'
            '<stop offset="1" stop-color="%s"/></radialGradient></defs>' % bg,
            '<rect width="%d" height="%d" fill="url(#bgv)"/>' % (w, h)]


def starfield(w, h, n, key):
    o = ['<g class="starfield">']
    for i in range(n):
        x, y = _hash(key, i, 1) * w, _hash(key, i, 2) * h
        b = _hash(key, i, 3)
        r = 0.35 + 0.9 * b ** 3
        o.append('<circle cx="%.1f" cy="%.1f" r="%.2f" fill="#dfe8ff" opacity="%.2f"/>' % (x, y, r, 0.15 + 0.6 * b))
    o.append("</g>")
    return "".join(o)


def text(x, y, s, size=12, fill="#dfe8ff", anchor="start", weight="normal", font=FONT, extra=""):
    return ('<text x="%.1f" y="%.1f" font-family="%s" font-size="%.1f" fill="%s" text-anchor="%s" font-weight="%s"%s>'
            '%s</text>' % (x, y, escape(font, {'"': "&quot;"}), size, fill, anchor, weight, extra, escape(s)))


def star_glow(uid, x, y, r, col, glow=4.0):
    """A star: soft halo out to glow * r, white-hot core."""
    return ('<defs><radialGradient id="sg%s"><stop offset="0" stop-color="#ffffff"/>'
            '<stop offset="%.3f" stop-color="%s"/><stop offset="%.3f" stop-color="%s" stop-opacity="0.35"/>'
            '<stop offset="1" stop-color="%s" stop-opacity="0"/></radialGradient></defs>'
            '<circle class="star" cx="%.1f" cy="%.1f" r="%.1f" fill="url(#sg%s)"/>'
            % (uid, 0.6 / glow, col, 1.6 / glow, col, col, x, y, r * glow, uid))


def disc(uid, x, y, r, kind, light=(-1.0, 0.0), key="", atmo=None):
    """A shaded planet disc lit from direction `light` (unit-ish x, y in screen terms)."""
    lit, mid, dark = DISC.get(kind, DISC["rocky"])
    ln = math.hypot(*light) or 1.0
    lx, ly = light[0] / ln, light[1] / ln
    fx, fy = 0.5 + 0.28 * lx, 0.5 + 0.28 * ly
    o = ['<g class="body %s">' % kind,
         '<defs><radialGradient id="b%s" cx="%.3f" cy="%.3f" r="0.75"><stop offset="0" stop-color="%s"/>'
         '<stop offset="0.55" stop-color="%s"/><stop offset="1" stop-color="%s"/></radialGradient>'
         '<radialGradient id="t%s" cx="%.3f" cy="%.3f" r="0.95"><stop offset="0.45" stop-color="#000" stop-opacity="0"/>'
         '<stop offset="1" stop-color="#000" stop-opacity="0.78"/></radialGradient>'
         '<clipPath id="c%s"><circle cx="%.2f" cy="%.2f" r="%.2f"/></clipPath></defs>'
         % (uid, fx, fy, lit, mid, dark, uid, fx, fy, uid, x, y, r)]
    if atmo:
        o.append('<circle cx="%.2f" cy="%.2f" r="%.2f" fill="none" stroke="%s" stroke-opacity="0.35" stroke-width="%.2f"/>'
                 % (x, y, r * 1.08, atmo, max(1.0, r * 0.12)))
    o.append('<circle cx="%.2f" cy="%.2f" r="%.2f" fill="url(#b%s)"/>' % (x, y, r, uid))
    d = ['<g clip-path="url(#c%s)">' % uid]
    if kind in ("gas", "ice-giant"):
        nb = 7 if kind == "gas" else 4
        y0 = y - r
        for k in range(nb):
            bh = 2 * r / nb * (0.5 + _hash(key, k, 7))
            yy = y0 + 2 * r * _hash(key, k, 8)
            tone = "#5a3418" if (k % 2 or kind == "ice-giant") else "#fff3dc"
            if kind == "ice-giant":
                tone = "#e8fbff" if k % 2 else "#2b6f86"
            d.append('<rect x="%.2f" y="%.2f" width="%.2f" height="%.2f" fill="%s" opacity="%.2f"/>'
                     % (x - r, yy - bh / 2, 2 * r, bh * 0.45, tone, 0.18 + 0.14 * _hash(key, k, 9)))
        if kind == "gas" and r >= 10:
            sx, sy = x + r * (0.5 * _hash(key, 11) - 0.25), y + r * (0.3 + 0.2 * _hash(key, 12))
            d.append('<ellipse cx="%.2f" cy="%.2f" rx="%.2f" ry="%.2f" fill="#b5482f" opacity="0.55"/>'
                     % (sx, sy, r * 0.22, r * 0.11))
    elif kind == "ocean":
        for k in range(5):
            a, rr = _hash(key, k, 1) * 6.283, r * (0.2 + 0.6 * _hash(key, k, 2))
            d.append('<ellipse cx="%.2f" cy="%.2f" rx="%.2f" ry="%.2f" fill="%s" opacity="0.75" transform="rotate(%.0f %.2f %.2f)"/>'
                     % (x + rr * math.cos(a), y + rr * math.sin(a) * 0.8, r * (0.18 + 0.2 * _hash(key, k, 3)),
                        r * (0.1 + 0.12 * _hash(key, k, 4)), "#5f8f45" if k % 2 else "#a08a5a", 360 * _hash(key, k, 5),
                        x + rr * math.cos(a), y + rr * math.sin(a) * 0.8))
        d.append('<ellipse cx="%.2f" cy="%.2f" rx="%.2f" ry="%.2f" fill="#ffffff" opacity="0.85"/>' % (x, y - r, r * 0.6, r * 0.18))
        d.append('<ellipse cx="%.2f" cy="%.2f" rx="%.2f" ry="%.2f" fill="#ffffff" opacity="0.8"/>' % (x, y + r, r * 0.5, r * 0.15))
        for k in range(3):
            yy = y + r * (1.4 * _hash(key, k, 6) - 0.7)
            d.append('<path d="M%.2f,%.2fq%.2f,%.2f %.2f,0" stroke="#ffffff" stroke-opacity="0.5" stroke-width="%.2f" fill="none"/>'
                     % (x - r * 0.8, yy, r * 0.8, -r * 0.15, r * 1.6, max(0.6, r * 0.08)))
    elif kind in ("rocky", "dwarf", "moon"):
        for k in range(6 if r > 6 else 3):
            a, rr = _hash(key, k, 1) * 6.283, r * 0.8 * _hash(key, k, 2)
            d.append('<circle cx="%.2f" cy="%.2f" r="%.2f" fill="%s" opacity="0.35"/>'
                     % (x + rr * math.cos(a), y + rr * math.sin(a), r * (0.08 + 0.2 * _hash(key, k, 3)),
                        "#2a1a10" if k % 2 else "#f3dcc0"))
    elif kind == "ice":
        for k in range(4):
            a = _hash(key, k, 1) * 3.14
            d.append('<line x1="%.2f" y1="%.2f" x2="%.2f" y2="%.2f" stroke="#8a5a40" stroke-opacity="0.45" stroke-width="%.2f"/>'
                     % (x - r * math.cos(a), y - r * math.sin(a), x + r * math.cos(a), y + r * math.sin(a), max(0.4, r * 0.05)))
    d.append('<circle cx="%.2f" cy="%.2f" r="%.2f" fill="url(#t%s)"/>' % (x, y, r, uid))
    d.append("</g>")
    o += d
    o.append("</g>")
    return "".join(o)


def table(x, y, headers, rows, widths, size=11.5, rowh=21, aligns=None):
    o = ['<g class="table">']
    tw = sum(widths)
    o.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" rx="4" fill="#0c1428" fill-opacity="0.85" '
             'stroke="#2a3a66" stroke-width="1"/>' % (x - 8, y - 18, tw + 16, rowh * (len(rows) + 1) + 14))
    cx = x
    for hd, wd in zip(headers, widths):
        o.append(text(cx, y, hd.upper(), size - 2.5, "#7f93c8", weight="bold", extra=' letter-spacing="1"'))
        cx += wd
    o.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="#2a3a66"/>' % (x, y + 6, x + tw, y + 6))
    for i, row in enumerate(rows):
        yy = y + rowh * (i + 1)
        if i % 2:
            o.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%d" fill="#ffffff" fill-opacity="0.035"/>'
                     % (x - 4, yy - rowh + 6, tw + 8, rowh))
        cx = x
        for k, (cell, wd) in enumerate(zip(row, widths)):
            o.append(text(cx, yy, str(cell), size, "#dfe8ff" if k else "#ffffff", font=MONO if k else FONT,
                          weight="bold" if k == 0 else "normal"))
            cx += wd
    o.append("</g>")
    return "".join(o)


# ================================================================== system
def _period(b):
    if "year_days" not in b:
        return "-"
    return "%.0f d" % b["year_days"] if b["year_days"] < 730 else "%.1f yr" % b["year_yr"]


def _rp(b):
    """Disc radius in px: square root of the true radius so a giant and a dwarf both read."""
    return max(4.0, min(30.0, 3.0 + 6.5 * math.sqrt(b["radius_earth"])))


def _sys_title(o, sysd, w, sub):
    st = sysd["star"]
    o.append(text(36, 50, st["name"].upper() + " SYSTEM", 28, "#ffffff", weight="bold", extra=' letter-spacing="3"'))
    facts = "%s main sequence  |  %.2f solar masses  |  %.2f L sun  |  age %.1f Gyr  |  %d planets, %d moons" % (
        st["spectral"], st["mass_sun"], st["luminosity_sun"], st.get("age_gyr", 0),
        len(sysd["bodies"]), sum(len(b["moons"]) for b in sysd["bodies"]))
    if sysd.get("companion"):
        facts += "  |  companion at %.1f AU" % sysd["companion"]["a_au"]
    o.append(text(38, 74, facts, 13, "#9fb1dd"))
    o.append(text(w - 36, 50, sub, 13, "#7f93c8", "end", extra=' letter-spacing="2"'))
    o.append('<line x1="36" y1="88" x2="%d" y2="88" stroke="#2a3a66" stroke-width="1"/>' % (w - 36))


def _body_rows(sysd):
    rows = []
    for b in sysd["bodies"]:
        rows.append([b["name"], KIND_WORD.get(b["kind"], b["kind"]), "%.3f" % b["a_au"], "%.3f" % b.get("e", 0),
                     _period(b), "%.2f" % b["mass_earth"], "%.2f" % b["radius_earth"],
                     "%.0f" % b["t_mean_k"] if "t_mean_k" in b else "-",
                     ("locked" if b.get("tidally_locked") else "%.1f h" % b["solar_day_h"]) if "solar_day_h" in b else "-",
                     str(len(b["moons"])), b["zone"]])
    return rows


SYS_HEAD = ["Body", "Class", "a (AU)", "e", "Year", "Mass (Earth)", "Radius (Earth)", "T (K)", "Day", "Moons", "Zone"]
SYS_W = [150, 110, 80, 64, 80, 104, 116, 64, 76, 60, 90]


def system_schematic(sysd, st):
    B = sysd["bodies"]
    star = sysd["star"]
    scol = STAR_COL.get(star["cls"], "#fff1c4")
    w = 1600
    ay = 330            # body row
    axy = 470           # distance axis
    ty = 560            # table top
    h = ty + 21 * (len(B) + 1) + 70
    o = _head(w, h)
    o.append(starfield(w, h, 420, star["name"]))
    _sys_title(o, sysd, w, "SCHEMATIC  |  LOGARITHMIC DISTANCE")
    hz = sysd["habitable_zone_au"]
    belts = sysd.get("belts", [])
    lo_a = min([B[0]["a_au"], hz[0]] + [bt["inner_au"] for bt in belts]) / 1.8
    hi_a = max([B[-1]["a_au"], hz[1], sysd["snow_line_au"]] + [bt["outer_au"] for bt in belts]) * 1.25
    lo, hi = math.log10(lo_a), math.log10(hi_a)
    x0, x1 = 300, w - 70

    def X(a):
        return x0 + (math.log10(a) - lo) / (hi - lo) * (x1 - x0)
    # star limb on the left
    R = 520
    o.append('<defs><radialGradient id="limb" cx="0.5" cy="0.5" r="0.5"><stop offset="0.82" stop-color="#ffffff"/>'
             '<stop offset="0.9" stop-color="%s"/><stop offset="0.965" stop-color="%s" stop-opacity="0.25"/>'
             '<stop offset="1" stop-color="%s" stop-opacity="0"/></radialGradient></defs>' % (scol, scol, scol))
    o.append('<defs><linearGradient id="limbfade" x1="0" x2="0" y1="0" y2="1"><stop offset="0" stop-color="#fff" '
             'stop-opacity="0"/><stop offset="0.3" stop-color="#fff"/><stop offset="0.7" stop-color="#fff"/>'
             '<stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient><mask id="limbmask">'
             '<rect x="0" y="96" width="%d" height="%d" fill="url(#limbfade)"/></mask></defs>' % (w, 2 * (ay - 96)))
    o.append('<circle class="star" cx="%d" cy="%d" r="%d" fill="url(#limb)" mask="url(#limbmask)"/>'
             % (190 - R, ay, R + 60))
    o.append(text(40, ay + 8, star["spectral"], 24, "#3a2a10", weight="bold"))
    # zones
    inz = [b for b in B if b["zone"] == "habitable"]
    zx0, zx1 = X(hz[0]), X(hz[1])
    o.append('<defs><linearGradient id="hzg" x1="0" x2="0" y1="0" y2="1"><stop offset="0" stop-color="#3ddc84" '
             'stop-opacity="0"/><stop offset="0.5" stop-color="#3ddc84" stop-opacity="0.22"/><stop offset="1" '
             'stop-color="#3ddc84" stop-opacity="0"/></linearGradient></defs>')
    o.append('<rect class="%s" x="%.1f" y="%d" width="%.1f" height="%d" fill="url(#hzg)"/>'
             % ("hz" if inz else "hz-empty", zx0, 120, zx1 - zx0, axy - 120 + 10))
    o.append(text((zx0 + zx1) / 2, 132, "HABITABLE ZONE", 10, "#6fe3a1", "middle", "bold", extra=' letter-spacing="2"'))
    sx = X(sysd["snow_line_au"])
    o.append('<line x1="%.1f" y1="120" x2="%.1f" y2="%d" stroke="#8fd3ff" stroke-opacity="0.6" stroke-dasharray="3 5"/>'
             % (sx, sx, axy))
    o.append(text(sx + 6, 132, "SNOW LINE %.1f AU" % sysd["snow_line_au"], 10, "#8fd3ff", extra=' letter-spacing="1"'))
    for bi, bt in enumerate(belts):
        bx0, bx1 = X(bt["inner_au"]), X(bt["outer_au"])
        dots = []
        for k in range(int(40 + (bx1 - bx0) * 2.2)):
            u = _hash(star["name"], bi, k, 1)
            yy = ay + 70 * (_hash(star["name"], bi, k, 2) - 0.5) * (1 - abs(2 * u - 1) ** 2)
            dots.append('<circle cx="%.1f" cy="%.1f" r="%.2f"/>' % (bx0 + (bx1 - bx0) * u, yy, 0.6 + 1.2 * _hash(star["name"], bi, k, 3)))
        o.append('<g class="belt" fill="#b8a48a" opacity="0.8">%s</g>' % "".join(dots))
        o.append(text((bx0 + bx1) / 2, ay + 62, "BELT %.1f-%.1f AU" % (bt["inner_au"], bt["outer_au"]), 9.5, "#c9b79c",
                      "middle", extra=' letter-spacing="1"'))
    # spread bodies so labels never collide; leaders show the true distance on the axis
    rps = [_rp(b) for b in B]
    tx = [X(b["a_au"]) for b in B]
    sep = [max(92, rps[i] + rps[i + 1] + 30) for i in range(len(B) - 1)]
    xs = list(tx)
    for i in range(1, len(xs)):
        xs[i] = max(xs[i], xs[i - 1] + sep[i - 1])
    if xs and xs[-1] > x1 - 10:
        xs[-1] = x1 - 10
        for i in range(len(xs) - 2, -1, -1):
            xs[i] = min(xs[i], xs[i + 1] - sep[i])
    o.append('<line x1="%d" y1="%d" x2="%d" y2="%d" stroke="#5a6ea8" stroke-width="1.2"/>' % (x0 - 40, axy, x1, axy))
    for dec in range(int(math.floor(lo)), int(math.ceil(hi)) + 1):
        for m in (1, 2, 5):
            a = m * 10 ** dec
            if lo_a <= a <= hi_a:
                xx = X(a)
                big = m == 1
                o.append('<line x1="%.1f" y1="%d" x2="%.1f" y2="%d" stroke="#5a6ea8" stroke-width="%s"/>'
                         % (xx, axy, xx, axy + (9 if big else 5), "1.2" if big else "0.8"))
                if big or m == 5:
                    o.append(text(xx, axy + 22, ("%g AU" % a) if big else "%g" % a, 10.5 if big else 9, "#9fb1dd" if big else "#5f73a8",
                                  "middle", font=MONO))
    o.append('<line x1="%d" y1="%d" x2="%.1f" y2="%d" stroke="#2a3a66" stroke-dasharray="1 6"/>' % (x0 - 40, ay, x1, ay))
    for i, b in enumerate(B):
        x, rp = xs[i], rps[i]
        o.append('<path d="M%.1f,%.1f V%.1f L%.1f,%d" fill="none" stroke="#5a6ea8" stroke-opacity="0.7" stroke-width="0.8"/>'
                 % (x, ay + rp + 6 + 14 * len(b["moons"]), axy - 34, tx[i], axy - 4))
        o.append('<circle cx="%.1f" cy="%d" r="2.6" fill="#dfe8ff"/>' % (tx[i], axy))
        o.append(disc("s%d" % i, x, ay, rp, b["kind"], (-1, -0.25), b["name"],
                      "#7fc4ff" if b["kind"] == "ocean" else None))
        for k, mo in enumerate(b["moons"]):
            o.append(disc("s%dm%d" % (i, k), x, ay + rp + 12 + 14 * k, 4.2, "moon", (-1, -0.25), mo["name"]))
        o.append(text(x, ay - rp - 32, b["name"], 14, "#ffffff", "middle", "bold"))
        o.append(text(x, ay - rp - 15, KIND_WORD.get(b["kind"], b["kind"]).upper(), 9.5, "#9fb1dd", "middle",
                      extra=' letter-spacing="1.5"'))
        o.append(text(x, axy - 22, "%.2f AU  %s" % (b["a_au"], _period(b)), 10, "#cfd9f5", "middle", font=MONO))
    o.append(table(48, ty, SYS_HEAD, _body_rows(sysd), SYS_W))
    if inz:     # L-041: the key names the band only when a planet sits in it
        key = '<tspan class="legend-hz">green band: habitable zone %.2f-%.2f AU</tspan>' % (hz[0], hz[1])
    else:
        key = 'habitable zone %.2f-%.2f AU (no planet in it)' % (hz[0], hz[1])
    o.append('<text x="40" y="%d" font-family="%s" font-size="11" fill="#7f93c8">%s; distance axis logarithmic; '
             'discs sized by the square root of radius; dots under a planet: moons; leaders run to the true distance'
             '</text>' % (h - 24, escape(FONT, {'"': "&quot;"}), key))
    o.append("</svg>")
    return "\n".join(o) + "\n"


def _orbit_pts(b, rmap, cx, cy, k, w0, n=180):
    a, e = b["a_au"], b.get("e", 0.0)
    pts = []
    for j in range(n + 1):
        th = 2 * math.pi * j / n
        r = a * (1 - e * e) / (1 + e * math.cos(th - w0))
        R = rmap(r)
        pts.append((cx + R * math.cos(th), cy + R * math.sin(th) * k))
    return pts


def _path(pts, close=True):
    return "M" + "L".join("%.1f,%.1f" % p for p in pts) + ("Z" if close else "")


def _topdown(o, sysd, cx, cy, rmap, k, uid, small=False, reserved=None):
    """Orbits seen from above the plane, squashed by k = sin(elevation)."""
    B = sysd["bodies"]
    star = sysd["star"]
    hz = sysd["habitable_zone_au"]
    inz = [b for b in B if b["zone"] == "habitable"]

    def ring(r):
        R = rmap(r)
        return "M%.1f,%.1fa%.1f,%.1f 0 1,0 %.1f,0a%.1f,%.1f 0 1,0 %.1f,0Z" % (cx - R, cy, R, R * k, 2 * R, R, R * k, -2 * R)
    o.append('<path class="%s" d="%s%s" fill="#3ddc84" fill-opacity="0.16" fill-rule="evenodd"/>'
             % ("hz" if inz and uid == "m" else "hz-zone", ring(hz[1]), ring(hz[0])))
    o.append('<path d="%s" fill="none" stroke="#8fd3ff" stroke-opacity="0.45" stroke-dasharray="2 5"/>'
             % ring(sysd["snow_line_au"]))
    for bi, bt in enumerate(sysd.get("belts", [])):
        dots = []
        for j in range(500 if not small else 260):
            th = 2 * math.pi * _hash(star["name"], bi, j, 4)
            r = bt["inner_au"] + (bt["outer_au"] - bt["inner_au"]) * _hash(star["name"], bi, j, 5)
            R = rmap(r)
            dots.append('<circle cx="%.1f" cy="%.1f" r="%.2f"/>' % (cx + R * math.cos(th), cy + R * math.sin(th) * k,
                                                                    0.4 + 0.9 * _hash(star["name"], bi, j, 6)))
        o.append('<g class="belt" fill="#b8a48a" opacity="0.75">%s</g>' % "".join(dots))
    pos = []
    for i, b in enumerate(B):
        w0 = 2 * math.pi * _hash(b["name"], 1)
        th = w0 + 2 * math.pi * _hash(b["name"], 2)
        pts = _orbit_pts(b, rmap, cx, cy, k, w0)
        o.append('<path class="orbit" d="%s" fill="none" stroke="#7f9bff" stroke-opacity="%.2f" stroke-width="%.1f"/>'
                 % (_path(pts), 0.55 if b["kind"] != "dwarf" else 0.35, 1.0))
        a, e = b["a_au"], b.get("e", 0.0)
        r = a * (1 - e * e) / (1 + e * math.cos(th - w0))
        R = rmap(r)
        pos.append((cx + R * math.cos(th), cy + R * math.sin(th) * k))
    scol = STAR_COL.get(star["cls"], "#fff1c4")
    o.append(star_glow(uid, cx, cy, 6 if small else 9, scol, 5.0))
    for i, (b, (x, y)) in enumerate(zip(B, pos)):
        rp = _rp(b) * (0.45 if small else 0.55)
        o.append(disc("%s%d" % (uid, i), x, y, max(3.0, rp), b["kind"], (cx - x, cy - y), b["name"]))
    return pos


def _sys_side(o, sysd, x, y, w):
    B = sysd["bodies"]
    rows = [[b["name"], KIND_WORD.get(b["kind"], b["kind"]), "%.2f" % b["a_au"], _period(b)] for b in B]
    o.append(table(x, y, ["Body", "Class", "AU", "Year"], rows, [w * 0.34, w * 0.3, w * 0.16, w * 0.2], 11, 20))


def system_topdown(sysd, view, st):
    B = sysd["bodies"]
    star = sysd["star"]
    hz = sysd["habitable_zone_au"]
    W, H = 1500, 900
    pw = 1000               # main panel width
    cx, cy = pw / 2 + 10, 480
    k = math.sin(math.radians(40))      # seen from 40 degrees above the plane
    Rmax = pw / 2 - 40
    amax = max([b["a_au"] * (1 + b.get("e", 0)) for b in B] + [hz[1], sysd["snow_line_au"]] +
               [bt["outer_au"] for bt in sysd.get("belts", [])])
    o = _head(W, H)
    o.append(starfield(W, H, 500, star["name"] + view))
    inz = [b for b in B if b["zone"] == "habitable"]
    if view == "scale":
        s = Rmax / (amax * 1.04)
        _sys_title(o, sysd, W, "TOP VIEW  |  ORBITS TO SCALE")

        def rmap(r):
            return r * s
        _topdown(o, sysd, cx, cy, rmap, k, "m")
        # inset of the inner system when it is crowded
        a_in = max([hz[1] * 1.15] + [b["a_au"] * (1 + b.get("e", 0)) * 1.15 for b in B[:3]])
        sx0, sy0, sw = pw + 40, 110, W - pw - 76
        if a_in < amax / 3:
            si = (sw / 2 - 22) / a_in
            ih = sw * 0.62
            o.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" rx="6" fill="#070b18" stroke="#3a4f8c"/>'
                     % (sx0, sy0, sw, ih))
            o.append('<clipPath id="inset"><rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" rx="6"/></clipPath>'
                     % (sx0, sy0, sw, ih))
            sub = []
            _topdown(sub, sysd, sx0 + sw / 2, sy0 + ih / 2 + 8, lambda r: r * si, k, "i", True)
            o.append('<g clip-path="url(#inset)">%s</g>' % "".join(sub))
            o.append(text(sx0 + 10, sy0 + 20, "INNER SYSTEM  x%.0f" % (si / s), 11, "#9fb1dd", weight="bold",
                          extra=' letter-spacing="1.5"'))
            R = a_in * s
            o.append('<ellipse cx="%.1f" cy="%.1f" rx="%.1f" ry="%.1f" fill="none" stroke="#9fb1dd" stroke-opacity="0.6" '
                     'stroke-dasharray="4 3"/>' % (cx, cy, R, R * k))
            o.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="#9fb1dd" stroke-opacity="0.35"/>'
                     % (cx + R, cy, sx0, sy0 + ih / 2))
            ty = sy0 + ih + 40
        else:
            ty = sy0 + 20
        # scale bar
        unit = 1e-3
        for dec in range(-3, 5):
            for mm in (1, 2, 5):
                if mm * 10 ** dec * s <= 220:
                    unit = mm * 10 ** dec
        bl = unit * s
        o.append('<g class="scalebar"><line x1="40" y1="%d" x2="%.1f" y2="%d" stroke="#dfe8ff" stroke-width="2"/>'
                 '<line x1="40" y1="%d" x2="40" y2="%d" stroke="#dfe8ff"/><line x1="%.1f" y1="%d" x2="%.1f" y2="%d" '
                 'stroke="#dfe8ff"/></g>' % (H - 60, 40 + bl, H - 60, H - 66, H - 54, 40 + bl, H - 66, 40 + bl, H - 54))
        o.append(text(48 + bl, H - 56, "%g AU" % unit, 11, "#dfe8ff", font=MONO))
        note = "orbits to scale (1 AU = %.1f px), true eccentricities, plane seen from 40 degrees above; " \
               "discs and star not to scale" % s
    else:
        lo = math.log10(min([B[0]["a_au"] * (1 - B[0].get("e", 0)), hz[0]]) / 2.0)
        hi = math.log10(amax * 1.1)
        r0 = 34.0
        _sys_title(o, sysd, W, "TOP VIEW  |  LOGARITHMIC RADIUS")

        def rmap(r):
            return r0 + (math.log10(max(r, 1e-9)) - lo) / (hi - lo) * (Rmax - r0)
        for dec in range(int(math.floor(lo)) + 1, int(math.ceil(hi)) + 1):
            R = rmap(10 ** dec)
            if R > Rmax + 5:
                continue
            o.append('<ellipse cx="%.1f" cy="%.1f" rx="%.1f" ry="%.1f" fill="none" stroke="#2a3a66" stroke-dasharray="1 4"/>'
                     % (cx, cy, R, R * k))
            o.append(text(cx, cy + R * k + 14, "%g AU" % 10 ** dec, 10, "#5f73a8", "middle", font=MONO))
        _topdown(o, sysd, cx, cy, rmap, k, "m")
        ty = 130
        note = "orbit radius on a logarithmic scale so inner planets read; shapes follow each orbit's eccentricity " \
               "through that scale; discs not to scale"
    pos = []
    cands = []
    w0s = [2 * math.pi * _hash(b["name"], 1) for b in B]
    for b, w0 in zip(B, w0s):
        th = w0 + 2 * math.pi * _hash(b["name"], 2)
        a, e = b["a_au"], b.get("e", 0.0)
        r = a * (1 - e * e) / (1 + e * math.cos(th - w0))
        R = rmap(r)
        x, y = cx + R * math.cos(th), cy + R * math.sin(th) * k
        pos.append((x, y))
        cands.append(("%s  %.2f AU" % (b["name"].split()[-1], b["a_au"]), x, y - _rp(b) * 0.55 - 9, 11.0))
    labs, _ = P.place_labels(cands, pw, H - 70, False, reserved=[(0, 0, W, 96)])
    o.append(P.labels_svg(labs, dict(font=FONT, ink="#e8eeff", halo="#05070f")))
    _sys_side(o, sysd, pw + 48, ty, W - pw - 92)
    if inz:
        key = '<tspan class="legend-hz">green band: habitable zone %.2f-%.2f AU</tspan>' % (hz[0], hz[1])
    else:
        key = 'habitable zone %.2f-%.2f AU (no planet in it)' % (hz[0], hz[1])
    o.append('<text x="40" y="%d" font-family="%s" font-size="11" fill="#7f93c8">%s; dashed: snow line %.2f AU</text>'
             % (H - 34, escape(FONT, {'"': "&quot;"}), key, sysd["snow_line_au"]))
    o.append(text(40, H - 16, note, 11, "#7f93c8"))
    o.append("</svg>")
    return "\n".join(o) + "\n"


# ================================================================== sector
ROUTE_COL = {1: "#5fe0ff", 2: "#4f8dff", 3: "#9a7bff"}
PORT_COL = {"A": "#ffffff", "B": "#d6e2ff", "C": "#9fb1dd", "D": "#7f93c8", "E": "#5f73a8", "X": "#c0485a"}


def sector_svg(rc, sec, hazcol):
    cols, rows = sec["grid"]["cols"], sec["grid"]["rows"]
    sub = cols <= 8
    rad = 36.0 if sub else 15.5
    m = 30.0
    top = 110.0
    mapw = 1.5 * rad * cols + 0.5 * rad
    maph = SQ3 * rad * (rows + 0.5)
    side = 270.0 if sub else 0.0
    bottom = 40.0 if sub else 130.0
    w = int(mapw + 2 * m + side)
    h = int(maph + top + m + bottom)
    o = _head(w, h)
    o.append(starfield(w, h, 300 if sub else 900, sec["name"]))
    seed = rc["seed"]
    W = sec["worlds"]
    R = sec["routes"]
    jump = rc["params"]["jump"]
    o.append(text(m, 52, sec["name"].upper() + (" SECTOR" if not sub else " SUBSECTOR"), 30, "#ffffff", weight="bold",
                  extra=' letter-spacing="4"'))
    o.append(text(m + 2, 78, "%d x %d hexes  |  %d worlds  |  %d routes  |  jump-%d  |  seed %d" %
                  (cols, rows, len(W), len(R), jump, seed), 13, "#9fb1dd"))
    o.append('<line x1="%d" y1="92" x2="%d" y2="92" stroke="#2a3a66"/>' % (m, w - m))

    def ctr(c, rw):
        return m + rad + 1.5 * rad * c, top + SQ3 * rad / 2 + SQ3 * rad * (rw + 0.5 * (c % 2))

    def corners(cx, cy):
        return [(cx + rad * math.cos(math.pi / 3 * i), cy + rad * math.sin(math.pi / 3 * i)) for i in range(6)]
    # map panel
    o.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="#081024" fill-opacity="0.55" stroke="#2a3a66"/>'
             % (m - 6, top - 6, mapw + 12, maph + 12))
    gp = []
    for c in range(cols):
        for rw in range(rows):
            gp.append("M" + "L".join("%.1f,%.1f" % p for p in corners(*ctr(c, rw))) + "Z")
    o.append('<path class="hexgrid" d="%s" fill="none" stroke="#3a5293" stroke-opacity="%s" stroke-width="0.7"/>'
             % ("".join(gp), "0.55" if sub else "0.35"))
    for hz in sec.get("hazards", []):
        o.append('<path class="hazard %s" d="M%sZ" fill="%s" fill-opacity="0.35"/>'
                 % (hz["tier"], "L".join("%.1f,%.1f" % p for p in corners(*ctr(hz["col"], hz["row"]))),
                    hazcol[hz["tier"]]))
    namer = mpw_names.Namer(rc.get("language") or mpw_names.make_language(seed, None))
    if not sub:
        # subsector borders: hex edges whose neighbour is in another subsector or off the map
        def ss(c, rw):
            return (c // 8) + 4 * (rw // 10)
        cen = {}
        for c in range(cols):
            for rw in range(rows):
                x, y = ctr(c, rw)
                cen[(round(x, 1), round(y, 1))] = (c, rw)
        edges = []
        for c in range(cols):
            for rw in range(rows):
                x, y = ctr(c, rw)
                cs = corners(x, y)
                for i in range(6):
                    ang = math.pi / 3 * i + math.pi / 6
                    nb = cen.get((round(x + SQ3 * rad * math.cos(ang), 1), round(y + SQ3 * rad * math.sin(ang), 1)))
                    if nb is None or ss(*nb) != ss(c, rw):
                        p, q = cs[i], cs[(i + 1) % 6]
                        edges.append("M%.1f,%.1fL%.1f,%.1f" % (p[0], p[1], q[0], q[1]))
        o.append('<path class="subsectors" d="%s" fill="none" stroke="#7d97e0" stroke-opacity="0.7" stroke-width="1.4"/>'
                 % "".join(edges))
        for kq in range(16):
            sx, sy = kq % 4, kq // 4
            x0, y0 = ctr(sx * 8, sy * 10)
            x1, y1 = ctr(sx * 8 + 7, sy * 10 + 9)
            nm = namer.name("subsector", (seed, kq))
            o.append(text((x0 + x1) / 2, (y0 + y1) / 2 + 16, "ABCDEFGHIJKLMNOP"[kq], 64, "#7d97e0", "middle", "bold",
                          extra=' opacity="0.13"'))
            o.append(text((x0 + x1) / 2, (y0 + y1) / 2 + 44, nm.upper(), 17, "#a9bcf0", "middle", "bold",
                          extra=' letter-spacing="3" opacity="0.3"'))
    else:
        for c in range(cols):
            for rw in range(rows):
                x, y = ctr(c, rw)
                o.append(text(x, y - rad * 0.62, "%02d%02d" % (c + 1, rw + 1), 7.5, "#5f73a8", "middle", font=MONO))
    # routes
    rg = {}
    for e in R:
        key = "long" if e["kind"] == "long" else min(3, e["hexes"])
        a, b = W[e["a"]], W[e["b"]]
        (x1, y1), (x2, y2) = ctr(a["col"], a["row"]), ctr(b["col"], b["row"])
        rg.setdefault(key, []).append("M%.1f,%.1fL%.1f,%.1f" % (x1, y1, x2, y2))
    for key in (3, 2, 1, "long"):
        if key not in rg:
            continue
        col = "#e0a83f" if key == "long" else ROUTE_COL[key]
        dash = ' stroke-dasharray="5 4"' if key == "long" else ""
        wd = 2.2 if sub else 0.9
        if sub:
            o.append('<path d="%s" stroke="%s" stroke-opacity="0.18" stroke-width="6" fill="none" stroke-linecap="round"/>'
                     % ("".join(rg[key]), col))
        o.append('<path class="route r%s" d="%s" stroke="%s" stroke-opacity="%s" stroke-width="%.1f" fill="none"%s/>'
                 % (key, "".join(rg[key]), col, "0.9" if sub else "0.6", wd, dash))
    # worlds
    defs = []
    for cl, col in STAR_COL.items():
        defs.append('<radialGradient id="glow%s"><stop offset="0" stop-color="%s" stop-opacity="0.9"/>'
                    '<stop offset="0.35" stop-color="%s" stop-opacity="0.35"/><stop offset="1" stop-color="%s" '
                    'stop-opacity="0"/></radialGradient>' % (cl, col, col, col))
    o.append("<defs>%s</defs>" % "".join(defs))
    cands = []
    wr = rad * (0.2 if sub else 0.24)
    for wd in sorted(W, key=lambda q: -q["pop"]):
        cx, cy = ctr(wd["col"], wd["row"])
        cl = (wd.get("star") or "G")[0]
        o.append('<circle class="glow" cx="%.1f" cy="%.1f" r="%.1f" fill="url(#glow%s)"/>' % (cx, cy, rad * 0.55, cl))
        size = EH(wd["uwp"][1])
        g = []
        if size == 0:
            for k in range(5):
                a = 2 * math.pi * k / 5 + 0.4
                g.append('<circle cx="%.1f" cy="%.1f" r="%.2f" fill="#c9b79c"/>' % (cx + wr * 0.8 * math.cos(a),
                                                                                   cy + wr * 0.8 * math.sin(a), wr * 0.32))
        elif wd["hyd"] > 0:
            g.append('<circle cx="%.1f" cy="%.1f" r="%.1f" fill="#3f9cff" stroke="#bfe0ff" stroke-width="%.1f"/>'
                     % (cx, cy, wr, 0.6 if sub else 0.3))
        else:
            g.append('<circle cx="%.1f" cy="%.1f" r="%.1f" fill="#d9a35b" stroke="#ffe0b0" stroke-width="%.1f"/>'
                     % (cx, cy, wr, 0.6 if sub else 0.3))
        if wd["pop"] >= 9:
            g.append('<circle cx="%.1f" cy="%.1f" r="%.1f" fill="none" stroke="#ffffff" stroke-width="%.1f"/>'
                     % (cx, cy, wr * 1.6, 1.0 if sub else 0.6))
        pbg = wd.get("pbg", "000")
        if pbg[2:3] not in ("", "0"):
            g.append('<circle class="gg" cx="%.1f" cy="%.1f" r="%.1f" fill="#e8c48a"/>' % (cx + rad * 0.42, cy - rad * 0.3,
                                                                                        rad * (0.08 if sub else 0.1)))
        if pbg[1:2] not in ("", "0") and sub:
            for k in range(3):
                g.append('<circle cx="%.1f" cy="%.1f" r="1.1" fill="#c9b79c"/>' % (cx + rad * (0.3 + 0.1 * k), cy + rad * 0.32))
        o.append("".join(g))
        port = wd["uwp"][0]
        if sub:
            o.append(text(cx - rad * 0.48, cy - rad * 0.12, port, 12, PORT_COL.get(port, "#9fb1dd"), "middle", "bold", MONO))
            cands.append((wd["name"].upper() if wd["pop"] >= 9 else wd["name"], cx, cy + rad * 0.5, 11.0))
        else:
            cands.append((wd["name"].upper() if wd["pop"] >= 9 else wd["name"], cx, cy + rad * 0.78, 6.8))
    labs, _ = P.place_labels(cands, w, h, False)
    o.append(P.labels_svg(labs, dict(font=FONT, ink="#e8eeff", halo="#060a16")))
    if sub:
        for wd in W:
            cx, cy = ctr(wd["col"], wd["row"])
            o.append(text(cx, cy + rad * 0.78, wd["uwp"], 8, "#7f93c8", "middle", font=MONO))
    # legend
    lx, ly = (mapw + 2 * m + 10, top + 4) if sub else (m, top + maph + 34)
    o.append(_sector_legend(lx, ly, sub, jump, sec, hazcol, w - m - lx))
    o.append("</svg>")
    return "\n".join(o) + "\n"


def EH(c):
    return "0123456789ABCDEFGHJKLMNPQRSTUVWXYZ".find(c)


def _sector_legend(x, y, vertical, jump, sec, hazcol, width):
    items = []
    for cl in "FGKM":
        items.append(('<circle cx="0" cy="0" r="9" fill="url(#glow%s)"/><circle cx="0" cy="0" r="2" fill="%s"/>'
                      % (cl, STAR_COL[cl]), "%s star" % cl))
    items += [('<circle cx="0" cy="0" r="5" fill="#3f9cff" stroke="#bfe0ff" stroke-width="0.6"/>', "world with water"),
              ('<circle cx="0" cy="0" r="5" fill="#d9a35b" stroke="#ffe0b0" stroke-width="0.6"/>', "dry world"),
              ('<circle cx="-3" cy="-2" r="1.6" fill="#c9b79c"/><circle cx="3" cy="-1" r="1.6" fill="#c9b79c"/>'
               '<circle cx="0" cy="3" r="1.6" fill="#c9b79c"/>', "asteroid world"),
              ('<circle cx="0" cy="0" r="4" fill="#3f9cff"/><circle cx="0" cy="0" r="7" fill="none" stroke="#fff"/>',
               "population 1e9+ (name in capitals)"),
              ('<circle cx="0" cy="0" r="3" fill="#e8c48a"/>', "gas giant in system")]
    if vertical:
        items.append(('<text x="0" y="4" font-family="%s" font-size="12" font-weight="bold" fill="#fff" '
                      'text-anchor="middle">A</text>' % escape(MONO, {'"': "&quot;"}), "starport class A to E, X none"))
    for k in range(1, min(jump, 3) + 1):
        items.append(('<line x1="-12" y1="0" x2="12" y2="0" stroke="%s" stroke-width="2.2"/>' % ROUTE_COL[k],
                      "jump-%d route" % k if k < 3 or jump == 3 else "jump-3+ route"))
    items.append(('<line x1="-12" y1="0" x2="12" y2="0" stroke="#e0a83f" stroke-width="2.2" stroke-dasharray="5 4"/>',
                  "long route (past jump-%d)" % jump))
    if sec.get("hazards"):
        for t in ("warning", "danger", "prohibited"):
            items.append(('<rect x="-8" y="-6" width="16" height="12" fill="%s" fill-opacity="0.5"/>' % hazcol[t],
                          "hazard: %s" % t))
    o = ['<g class="legend">']
    if vertical:
        o.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%d" rx="6" fill="#0c1428" fill-opacity="0.85" stroke="#2a3a66"/>'
                 % (x, y, width, 46 + 24 * len(items)))
        o.append(text(x + 16, y + 26, "LEGEND", 12, "#9fb1dd", weight="bold", extra=' letter-spacing="2"'))
        for i, (g, lab) in enumerate(items):
            yy = y + 52 + 24 * i
            o.append('<g transform="translate(%.1f,%.1f)">%s</g>' % (x + 30, yy, g))
            o.append(text(x + 52, yy + 4, lab, 11.5, "#dfe8ff"))
    else:
        per = 4
        cw = width / per
        for i, (g, lab) in enumerate(items):
            xx = x + 14 + cw * (i % per)
            yy = y + 22 * (i // per)
            o.append('<g transform="translate(%.1f,%.1f)">%s</g>' % (xx, yy, g))
            o.append(text(xx + 18, yy + 4, lab, 11, "#dfe8ff"))
    o.append("</g>")
    return "".join(o)


# ================================================================== deck
FUNC_COL = {"bridge": "#3b82f6", "engineering": "#f08a24", "drive": "#ef4f3a", "airlock": "#f2c230",
            "quarters": "#3fb68b", "galley": "#7cc04b", "medbay": "#e5486b", "cargo": "#b39a5b", "lab": "#8b6cf0",
            "stores": "#9a946a", "lounge": "#38b6d1", "sensors": "#2cd3e0", "life support": "#4cc77a",
            "armoury": "#d0503f", "workshop": "#d9a03a", "hydroponics": "#66cc55", "brig": "#b0457a",
            "comms": "#4aa8f0"}
ICON = {   # 16x16 glyphs centred on 0,0, stroked
    "bridge": "M-6,4L0,-5L6,4M-3,4L0,-1L3,4",
    "engineering": "M0,-6V-3M0,3V6M-6,0H-3M3,0H6M-4.2,-4.2L-2.1,-2.1M2.1,2.1L4.2,4.2M-4.2,4.2L-2.1,2.1M2.1,-2.1L4.2,-4.2"
                   "M3,0A3,3 0 1,1 -3,0A3,3 0 1,1 3,0",
    "drive": "M-6,-4L4,0L-6,4ZM4,0H7",
    "airlock": "M-6,-6H6V6H-6ZM-3,0H3M1,-2L3,0L1,2",
    "quarters": "M-6,4V-3M-6,1H6V4M-6,-1H-2V1",
    "galley": "M-4,-6V6M-6,-6V-2Q-4,0 -2,-2V-6M3,6V-6Q6,-3 3,0",
    "medbay": "M-2,-6H2V-2H6V2H2V6H-2V2H-6V-2H-2Z",
    "cargo": "M-6,-6H6V6H-6ZM-6,-6L6,6M6,-6L-6,6",
    "lab": "M-2,-6V-1L-6,6H6L2,-1V-6M-3,-6H3",
    "stores": "M-6,0H0V6H-6ZM0,0H6V6H0ZM-3,-6H3V0H-3Z",
    "lounge": "M-5,-2H4V3Q4,6 0,6H-1Q-5,6 -5,3ZM4,0H6V2H4",
    "sensors": "M-6,6L0,0M0,0A4,4 0 0,1 4,4M-1,-4A8,8 0 0,1 8,5",
    "life support": "M-6,-1Q-3,-5 0,-1T6,-1M-6,4Q-3,0 0,4T6,4",
    "armoury": "M0,-7L5,0L0,7L-5,0Z",
    "workshop": "M-6,6L2,-2M2,-2A3,3 0 1,1 5,-5",
    "hydroponics": "M0,6V-2M0,-2Q-6,-2 -6,-7Q0,-7 0,-2M0,1Q6,1 6,-4Q0,-4 0,1",
    "brig": "M-6,-6H6V6H-6ZM-2,-6V6M2,-6V6",
    "comms": "M0,6V-1M-3,-3A4,4 0 0,1 3,-3M-6,-6A8,8 0 0,1 6,-6",
}


def deck_svg(dj, pps):
    u = max(22, pps)
    w, h = dj["w"], dj["h"]
    m = 40
    top = 120
    gap = 70
    pw, ph = w * u, h * u
    W = pw + 2 * m
    D = dj["decks"]
    used_all = [n for n in FUNC_COL if any(rm["name"] == n for rm in dj["rooms"])]
    lx = m + 8 * u + 60
    per = max(1, int((W - lx - 330) // 130))
    Ht = top + len(D) * (ph + gap) + max(120, 70 + 20 * ((len(used_all) + per - 1) // per))
    hull_col, wall_col = "#9fd0ff", "#d7e8ff"
    o = ['<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d">' % (W, Ht, W, Ht),
         '<defs><pattern id="fine" width="%d" height="%d" patternUnits="userSpaceOnUse"><path d="M%d,0H0V%d" fill="none" '
         'stroke="#14304f" stroke-width="0.6"/></pattern><pattern id="major" width="%d" height="%d" '
         'patternUnits="userSpaceOnUse"><rect width="%d" height="%d" fill="url(#fine)"/><path d="M%d,0H0V%d" fill="none" '
         'stroke="#1d4470" stroke-width="1"/></pattern><pattern id="haz" width="8" height="8" patternUnits="userSpaceOnUse" '
         'patternTransform="rotate(45)"><rect width="4" height="8" fill="#f2c230" fill-opacity="0.45"/></pattern></defs>'
         % (u, u, u, u, 4 * u, 4 * u, 4 * u, 4 * u, 4 * u, 4 * u),
         '<rect width="%d" height="%d" fill="#071426"/>' % (W, Ht),
         '<rect width="%d" height="%d" fill="url(#major)"/>' % (W, Ht)]
    o.append(text(m, 56, dj["name"].upper(), 30, "#ffffff", weight="bold", font=MONO, extra=' letter-spacing="4"'))
    o.append(text(m + 2, 84, "DECK PLAN  |  %s HULL  |  %d DECK%s  |  %d ROOMS  |  %.0f x %.0f M" %
                  (dj["hull"].upper(), len(D), "S" if len(D) > 1 else "", len(dj["rooms"]),
                   w * dj["square_m"], h * dj["square_m"]), 12.5, "#8fb8e8", font=MONO, extra=' letter-spacing="1"'))
    o.append('<line x1="%d" y1="98" x2="%d" y2="98" stroke="#2c5a8c"/>' % (m, W - m))
    for dk, rows in enumerate(D):
        oy = top + dk * (ph + gap) + 26

        def P0(x, y):
            return m + x * u, oy + y * u
        o.append(text(m, oy - 12, "DECK %d" % (dk + 1), 15, "#ffffff", weight="bold", font=MONO,
                      extra=' letter-spacing="3"'))
        o.append(text(W - m, oy - 12, "FORE >", 11, "#8fb8e8", "end", font=MONO, extra=' letter-spacing="2"'))
        own = {}
        for rm in dj["rooms"]:
            if rm["deck"] == dk:
                for c in rm["cells"]:
                    own[(c[0], c[1])] = rm
        fl, rf = [], {}
        for y, row in enumerate(rows):
            for x, c in enumerate(row):
                if c == " ":
                    continue
                X0, Y0 = P0(x, y)
                cell = "M%d,%dh%dv%dh%dZ" % (X0, Y0, u, u, -u)
                rm = own.get((x, y))
                if rm is not None:
                    rf.setdefault(rm["name"], []).append(cell)
                else:
                    fl.append(cell)
        o.append('<path class="floor" d="%s" fill="#10294a"/>' % "".join(fl))
        for nm, cells in rf.items():
            col = FUNC_COL.get(nm, "#6f8fd8")
            o.append('<path class="room" d="%s" fill="%s" fill-opacity="0.26"/>' % ("".join(cells), col))
            if nm == "airlock":
                o.append('<path d="%s" fill="url(#haz)"/>' % "".join(cells))
        # walls as centre lines between wall squares; hull squares (touching space) drawn heavier
        def wall(x, y):
            return 0 <= y < h and 0 <= x < w and rows[y][x] in "#A"

        def outside(x, y):
            return not (0 <= y < h and 0 <= x < w) or rows[y][x] == " "
        hull_seg, in_seg = [], []
        for y in range(h):
            for x in range(w):
                if not wall(x, y):
                    continue
                hx = any(outside(x + dx, y + dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1))
                cxp, cyp = m + (x + 0.5) * u, oy + (y + 0.5) * u
                for dx, dy in ((1, 0), (0, 1)):
                    if wall(x + dx, y + dy):
                        hx2 = any(outside(x + dx + ex, y + dy + ey) for ex in (-1, 0, 1) for ey in (-1, 0, 1))
                        seg = "M%.1f,%.1fl%d,%d" % (cxp, cyp, dx * u, dy * u)
                        (hull_seg if hx and hx2 else in_seg).append(seg)
                (hull_seg if hx else in_seg).append("M%.1f,%.1fh0" % (cxp, cyp))
        o.append('<path class="hull" d="%s" stroke="#1f4a7a" stroke-width="%.1f" stroke-linecap="square" fill="none"/>'
                 % ("".join(hull_seg), u * 1.1))
        o.append('<path d="%s" stroke="%s" stroke-width="%.1f" stroke-linecap="square" fill="none"/>'
                 % ("".join(hull_seg), hull_col, u * 0.42))
        o.append('<path class="walls" d="%s" stroke="%s" stroke-width="%.1f" stroke-linecap="square" fill="none"/>'
                 % ("".join(in_seg), wall_col, u * 0.2))
        for y, row in enumerate(rows):
            for x, c in enumerate(row):
                X0, Y0 = P0(x, y)
                if c == "+":
                    ns = 0 < y < h - 1 and rows[y - 1][x] in ".+L" and rows[y + 1][x] in ".+L"
                    if ns:
                        o.append('<rect class="door" x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="#ffd27a"/>'
                                 % (X0 + u * 0.15, Y0 + u * 0.4, u * 0.7, u * 0.2))
                    else:
                        o.append('<rect class="door" x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="#ffd27a"/>'
                                 % (X0 + u * 0.4, Y0 + u * 0.15, u * 0.2, u * 0.7))
                elif c == "L":
                    o.append('<g class="lift"><rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" rx="2" fill="#0f3d2a" '
                             'stroke="#7fe0a0" stroke-width="1.5"/><path d="M%.1f,%.1fl%.1f,%.1fM%.1f,%.1fl%.1f,%.1f" '
                             'stroke="#7fe0a0" stroke-width="1"/></g>'
                             % (X0 + 2, Y0 + 2, u - 4, u - 4, X0 + 4, Y0 + 4, u - 8, u - 8, X0 + u - 4, Y0 + 4, 8 - u, u - 8))
                    o.append(text(X0 + u / 2, Y0 - 5, "LIFT", 8.5, "#7fe0a0", "middle", "bold", MONO))
                elif c == "A":
                    o.append('<rect class="airlock-door" x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="#ff8a3a" '
                             'stroke="#fff1c0" stroke-width="1"/>' % (X0 + 1, Y0 + u * 0.3, u - 2, u * 0.4))
                    o.append(text(X0 + u / 2, Y0 - 6, "HATCH", 8.5, "#ffb36b", "middle", "bold", MONO))
        for rm in [q for q in dj["rooms"] if q["deck"] == dk]:
            xs = [c[0] for c in rm["cells"]]
            ys = [c[1] for c in rm["cells"]]
            cx = m + (sum(xs) / len(xs) + 0.5) * u
            cy = oy + (sum(ys) / len(ys) + 0.5) * u
            rw = (max(xs) - min(xs) + 1) * u
            col = FUNC_COL.get(rm["name"], "#6f8fd8")
            nm = rm["name"].upper()
            fs = max(6.5, min(10.5, (rw - 6) / (0.62 * len(nm))))
            if rm["name"] in ICON:
                o.append('<path class="icon" d="%s" transform="translate(%.1f,%.1f)" stroke="%s" stroke-width="1.4" '
                         'fill="none" stroke-linejoin="round" stroke-linecap="round"/>' % (ICON[rm["name"]], cx, cy - 8, col))
            o.append(text(cx, cy + 11, nm, fs, "#eaf3ff", "middle", "bold", MONO, ' letter-spacing="0.5"'))
            o.append(text(m + (min(xs)) * u + 3, oy + min(ys) * u + 10, "%02d" % (rm["id"] + 1), 7.5, col, font=MONO))
    # scale bar, legend and title block
    by = top + len(D) * (ph + gap) + 30
    sq = 2   # squares per segment = 3 m
    for k in range(4):
        o.append('<rect x="%d" y="%d" width="%d" height="8" fill="%s" stroke="#d7e8ff" stroke-width="1"/>'
                 % (m + k * sq * u, by, sq * u, "#d7e8ff" if k % 2 == 0 else "#071426"))
        o.append(text(m + k * sq * u, by + 24, "%g" % (k * sq * dj["square_m"]), 10, "#d7e8ff", "middle", font=MONO))
    o.append(text(m + 4 * sq * u, by + 24, "%g m" % (4 * sq * dj["square_m"]), 10, "#d7e8ff", "middle", font=MONO))
    o.append('<g class="scalebar"/>')
    for i, nm in enumerate(used_all):
        xx = lx + 130 * (i % per)
        yy = by - 6 + 20 * (i // per)
        o.append('<rect x="%d" y="%d" width="12" height="12" rx="2" fill="%s" fill-opacity="0.6" stroke="%s"/>'
                 % (xx, yy - 10, FUNC_COL[nm], FUNC_COL[nm]))
        o.append(text(xx + 17, yy, nm, 10.5, "#cfe0f5", font=MONO))
    tbx = W - m - 290
    o.append('<g class="titleblock"><rect x="%d" y="%d" width="290" height="62" fill="#0b1e36" stroke="#5c8fcf"/>'
             '<line x1="%d" y1="%d" x2="%d" y2="%d" stroke="#5c8fcf"/></g>' % (tbx, by - 22, tbx, by + 4, tbx + 290, by + 4))
    o.append(text(tbx + 10, by - 3, dj["name"].upper(), 14, "#ffffff", weight="bold", font=MONO))
    o.append(text(tbx + 10, by + 22, "1 SQUARE = %g M  |  %s" % (dj["square_m"], dj["hull"].upper()), 10, "#8fb8e8", font=MONO))
    o.append(text(tbx + 10, by + 35, "DOORS YELLOW  |  LIFT GREEN  |  HATCH ORANGE", 9, "#8fb8e8", font=MONO))
    o.append("</svg>")
    return "\n".join(o) + "\n"


# ================================================================== planet globe
ATMO = {"ocean": "#7fc4ff", "rocky": "#e8a070", "gas": "#f3dfb8", "ice": "#d6ecff", "locked": "#9fc7ff", "moon": None}


def globe_png(rows, tw, th, size, lon0, lat0, kind, light=(-0.78, 0.38, 0.5)):
    """Orthographic globe of an equirectangular texture, lit with a soft terminator; RGBA rows, size x size."""
    ln = math.sqrt(sum(v * v for v in light))
    L = tuple(v / ln for v in light)
    Hh = (L[0], L[1], L[2] + 1.0)
    hn = math.sqrt(sum(v * v for v in Hh))
    Hh = tuple(v / hn for v in Hh)
    c, e, n = SP.frame(SP.unit(lon0, lat0))
    R = size / 2.0 - 1.0
    spec = kind == "ocean"
    out = []
    for py in range(size):
        row = bytearray(size * 4)
        ny = (size / 2.0 - (py + 0.5)) / R
        for px in range(size):
            nx = ((px + 0.5) - size / 2.0) / R
            d2 = nx * nx + ny * ny
            if d2 >= 1.0 + 2.0 / R:
                continue
            nz = math.sqrt(max(0.0, 1.0 - d2))
            alpha = max(0.0, min(1.0, (1.0 - math.sqrt(d2)) * R + 0.5))
            p = (nz * c[0] + nx * e[0] + ny * n[0], nz * c[1] + nx * e[1] + ny * n[1], nz * c[2] + nx * e[2] + ny * n[2])
            lat = math.asin(max(-1.0, min(1.0, p[2])))
            lon = math.atan2(p[1], p[0])
            fx = (lon + math.pi) / (2 * math.pi) * tw - 0.5
            fy = (math.pi / 2 - lat) / math.pi * th - 0.5
            x0 = int(math.floor(fx))
            y0 = max(0, min(th - 1, int(math.floor(fy))))
            y1 = min(th - 1, y0 + 1)
            ax, ay = fx - x0, max(0.0, min(1.0, fy - y0))
            xa, xb = x0 % tw, (x0 + 1) % tw
            r0, r1 = rows[y0], rows[y1]
            col = [(r0[xa][k] * (1 - ax) + r0[xb][k] * ax) * (1 - ay) + (r1[xa][k] * (1 - ax) + r1[xb][k] * ax) * ay
                   for k in range(3)]
            dl = nx * L[0] + ny * L[1] + nz * L[2]
            t = max(0.0, min(1.0, (dl + 0.12) / 0.4))
            day = t * t * (3 - 2 * t)
            lamb = 0.25 + 0.75 * max(0.0, dl)
            limb = 0.75 + 0.25 * nz if kind == "gas" else 1.0
            f = (0.035 + 0.965 * day * lamb) * limb
            sp = 0.0
            if spec and col[2] > col[0] * 1.25 and col[2] > col[1]:
                sp = max(0.0, nx * Hh[0] + ny * Hh[1] + nz * Hh[2]) ** 60 * 160 * day
            k4 = px * 4
            row[k4] = min(255, int(col[0] * f + sp))
            row[k4 + 1] = min(255, int(col[1] * f + sp))
            row[k4 + 2] = min(255, int(col[2] * f + sp))
            row[k4 + 3] = int(255 * alpha)
        out.append(row)
    return out


def globe_svg(rc, meta, texture_png, decode, png_bytes):
    tw, th, rows = decode(texture_png)
    kind = rc["params"]["kind"]
    seed = rc["seed"]
    size = 700
    lon0 = -150 + 300 * _hash(seed, kind, 1) if kind != "locked" else -55.0
    lat0 = 16.0
    g = globe_png(rows, tw, th, size, lon0, lat0, kind)
    gpng = png_bytes(size, size, g, 8, 6)
    W, H = 1180, 820
    gx, gy = 50, 80
    o = _head(W, H, "#020309")
    o.append(starfield(W, H, 700, "globe%d" % seed))
    at = ATMO.get(kind)
    cx, cy, R = gx + size / 2, gy + size / 2, size / 2 - 1
    if at:
        o.append('<defs><radialGradient id="atmo" cx="0.5" cy="0.5" r="0.5"><stop offset="0.9" stop-color="%s" '
                 'stop-opacity="0"/><stop offset="0.935" stop-color="%s" stop-opacity="0.55"/><stop offset="1" '
                 'stop-color="%s" stop-opacity="0"/></radialGradient><radialGradient id="atmolit" cx="0.28" cy="0.3" '
                 'r="0.8"><stop offset="0" stop-color="#fff" stop-opacity="1"/><stop offset="0.6" stop-color="#fff" '
                 'stop-opacity="0.5"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></radialGradient>'
                 '<mask id="atmom"><circle cx="%.1f" cy="%.1f" r="%.1f" fill="url(#atmolit)"/></mask></defs>'
                 % (at, at, at, cx, cy, R * 1.08))
        o.append('<circle class="atmosphere" cx="%.1f" cy="%.1f" r="%.1f" fill="url(#atmo)" mask="url(#atmom)"/>'
                 % (cx, cy, R * 1.075))
    o.append('<image class="globe" x="%d" y="%d" width="%d" height="%d" href="data:image/png;base64,%s"/>'
             % (gx, gy, size, size, base64.b64encode(gpng).decode("ascii")))
    if at:
        o.append('<circle cx="%.1f" cy="%.1f" r="%.1f" fill="none" stroke="%s" stroke-opacity="0.35" stroke-width="3" '
                 'mask="url(#atmom)"/>' % (cx, cy, R - 1, at))
    px = gx + size + 50
    word = {"rocky": "ROCKY WORLD", "ice": "ICE WORLD", "ocean": "OCEAN WORLD", "gas": "GAS GIANT", "moon": "AIRLESS MOON",
            "locked": "TIDALLY LOCKED WORLD"}[kind]
    o.append(text(px, 120, word, 26, "#ffffff", weight="bold", extra=' letter-spacing="3"'))
    o.append(text(px + 2, 146, "seed %d  |  orthographic view" % seed, 13, "#9fb1dd"))
    facts = ["centre  %.0f E, %.0f N" % (lon0, lat0), "light   from upper left", "texture %d x %d" % (tw, th)]
    if meta.get("craters"):
        facts.append("craters %d (power law)" % meta["craters"])
    if meta.get("storms"):
        facts.append("storms  %d" % meta["storms"])
    if meta.get("clouds"):
        facts.append("clouds  on")
    for i, f in enumerate(facts):
        o.append(text(px + 2, 190 + 22 * i, f, 12.5, "#dfe8ff", font=MONO))
    mw = W - px - 40
    my = 190 + 22 * len(facts) + 30
    o.append(text(px, my - 10, "EQUIRECTANGULAR TEXTURE", 10, "#7f93c8", weight="bold", extra=' letter-spacing="2"'))
    o.append('<image x="%d" y="%d" width="%d" height="%d" preserveAspectRatio="none" href="data:image/png;base64,%s"/>'
             % (px, my, mw, mw // 2, base64.b64encode(texture_png).decode("ascii")))
    o.append('<rect x="%d" y="%d" width="%d" height="%d" fill="none" stroke="#2a3a66"/>' % (px, my, mw, mw // 2))
    o.append(text(px, H - 30, "Lambert light, soft terminator; the rim glow is drawn, not modelled",
                  10.5, "#5f73a8"))
    o.append("</svg>")
    return "\n".join(o) + "\n"
