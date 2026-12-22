"""mapwright project FILE: a whole map picture or vector file in another projection (wishlist W9).

Standard library only; numpy, when installed, does the same sums faster. Sphere only.

A picture lies in the plane of its projection by an affine map from pixel corners to plane units (radius 1). Each
output pixel is carried back through both projections and read from the source, so nothing is interpolated twice.

Size: at every source pixel the largest move, along either source axis, that one output pixel can cause is computed.
The output gets as many pixels per plane unit as keep that move at one source pixel. The nearest output pixel to a
source pixel's middle then reads that same source pixel, so `nearest` comes back exactly.
"""
import json
import math
import os
import struct
import sys
import zlib

import mpw as M
import mpw_read as R

EARTH = 6371008.8
GRID = 160              # samples along each side of the source when sizing the output
MARGIN = 1.01           # the size rule is linear at each pixel; this covers the bend inside one
SETTINGS = ("lon0", "lat0", "lat1", "lat2")
CYLINDERS = ("equirectangular", "webmercator")
ROUND = ("mollweide", "robinson", "equalearth")
MERC = math.radians(85.05112877980659)
PICTURES = (".png", ".jpg", ".jpeg", ".gif", ".webp", ".bmp", ".tif", ".tiff")
NOTES = ".proj.json"


# ------------------------------------------------------------------ a projection with its settings
class Proj:
    def __init__(self, name, lon0=None, lat0=None, lat1=None, lat2=None):
        self.name, self.lon0, self.lat0, self.lat1, self.lat2 = name, lon0, lat0, lat1, lat2

    @classmethod
    def parse(cls, text):
        name, _, rest = text.strip().partition(":")
        if name not in M.PROJECTIONS and name != "lonlat":
            raise ValueError("unknown projection %r; `project --list` shows them" % name)
        got = {}
        for part in filter(None, rest.split(",")):
            k, _, v = part.partition("=")
            if k.strip() not in SETTINGS:
                raise ValueError("%r is not a setting; use %s" % (k, ", ".join(SETTINGS)))
            got[k.strip()] = float(v)
        return cls(name, **got)

    def settle(self, box):
        """Choose what was left out from the area covered: [west, south, east, north] in degrees."""
        w, s, e, n = box
        span = e - w
        if self.lon0 is None:
            self.lon0 = 0.0 if self.name == "lonlat" else round(M._wrap((w + e) / 2.0), 1)
        whole = span > 300 and n - s > 120
        if self.name == "eqdc" and (self.lat1 is None or self.lat2 is None):
            a, b = (20.0, 60.0) if whole else (round(s + (n - s) / 6.0, 1), round(n - (n - s) / 6.0, 1))
            if abs(a + b) < 1.0:
                a, b = b * 0.5, b
            self.lat1 = a if self.lat1 is None else self.lat1
            self.lat2 = b if self.lat2 is None else self.lat2
        if self.lat0 is None:
            self.lat0 = round((s + n) / 2.0, 1) if self.name in ("eqdc", "laea") else 0.0
        if self.name == "eqdc":
            M.eqdc_constants(self.lat1, self.lat2)
        return self

    def keep(self):
        out = dict(name=self.name, lon0=self.lon0, lat0=self.lat0)
        if self.name == "eqdc":
            out.update(lat1=self.lat1, lat2=self.lat2)
        return out

    def text(self):
        if self.name == "lonlat":
            return "lonlat"
        used = {"eqdc": SETTINGS, "laea": SETTINGS[:2], "equirectangular": SETTINGS[:2]}.get(self.name, SETTINGS[:1])
        return "%s:%s" % (self.name, ",".join("%s=%.10g" % (k, getattr(self, k)) for k in used))

    def fwd(self, lam, phi):
        """Radians from the central meridian -> plane, radius 1."""
        if self.name == "lonlat":
            return lam, phi
        if self.name == "webmercator":
            x, y = M.forward_rad("webmercator", lam, phi)
            return x / M.WEB_R, y / M.WEB_R
        return M.forward_rad(self.name, lam, phi, 1.0, self.lat0, self.lat1, self.lat2)

    def inv(self, x, y):
        """Plane -> radians, or None off the map."""
        if self.name == "lonlat":
            return x, y
        try:
            if self.name == "webmercator":
                lam, phi = M.inverse_rad("webmercator", x * M.WEB_R, y * M.WEB_R)
            else:
                lam, phi = M.inverse_rad(self.name, x, y, 1.0, self.lat0, self.lat1, self.lat2)
            if abs(phi) > math.pi / 2 + 1e-12 or abs(lam) > math.pi + 1e-12:
                return None
            u, v = self.fwd(lam, phi)
        except (ValueError, OverflowError, ZeroDivisionError):
            return None
        return (lam, phi) if abs(u - x) < 1e-6 and abs(v - y) < 1e-6 else None

    def world_unit(self, radius):
        """(x, y) size of a plane unit in the units written to files, and the x offset."""
        if self.name == "equirectangular":
            return math.degrees(1.0) / math.cos(math.radians(self.lat0)), math.degrees(1.0), self.lon0
        r = M.WEB_R if self.name == "webmercator" else radius
        return r, r, 0.0


def turn(lam):
    """Into -pi to pi, leaving both ends alone."""
    return lam if -math.pi <= lam <= math.pi else (lam + math.pi) % (2 * math.pi) - math.pi


def shift(a, b):
    """Radians to add to longitudes from a's central meridian to count from b's."""
    return math.radians(a.lon0 - b.lon0)


# ------------------------------------------------------------------ the same with numpy
def np_fwd(np, p, lam, phi):
    if p.name == "webmercator":
        return lam, np.arctanh(np.sin(np.where(np.abs(phi) <= MERC, phi, np.nan)))
    if p.name == "equirectangular":
        return lam * math.cos(math.radians(p.lat0)), phi
    if p.name == "eqdc":
        n, G = M.eqdc_constants(p.lat1, p.lat2)
        return (G - phi) * np.sin(n * lam), G - math.radians(p.lat0) - (G - phi) * np.cos(n * lam)
    if p.name == "laea":
        p0 = math.radians(p.lat0)
        c = math.sin(p0) * np.sin(phi) + math.cos(p0) * np.cos(phi) * np.cos(lam)
        k = np.sqrt(2 / np.where(c > -1 + 1e-15, 1 + c, np.nan))
        return k * np.cos(phi) * np.sin(lam), k * (math.cos(p0) * np.sin(phi) - math.sin(p0) * np.cos(phi) * np.cos(lam))
    if p.name == "mollweide":
        k = math.pi * np.sin(phi)
        th = np.array(phi, dtype=float)
        for _ in range(60):
            den = 2 + 2 * np.cos(2 * th)
            d = np.where(den > 1e-14, -(2 * th + np.sin(2 * th) - k) / np.where(den > 1e-14, den, 1), 0)
            th = th + d
            if not np.any(np.abs(d) > 1e-13):
                break
        return 2 * math.sqrt(2) / math.pi * lam * np.cos(th), math.sqrt(2) * np.sin(th)
    if p.name == "equalearth":
        A1, A2, A3, A4 = M.EE
        th = np.arcsin(math.sqrt(3) / 2 * np.sin(phi))
        t2 = th * th
        t6 = t2 ** 3
        return (2 * math.sqrt(3) * lam * np.cos(th) / (3 * (A1 + 3 * A2 * t2 + t6 * (7 * A3 + 9 * A4 * t2))),
                th * (A1 + A2 * t2 + t6 * (A3 + A4 * t2)))
    a = np.abs(phi)
    i = np.clip(np.nan_to_num(np.floor(a * 11.45915590261646417544 + 1e-15)).astype(int), 0, 18)
    z = np.degrees(a - 0.08726646259971647884 * i)
    X, Y = np.array(M._ROB_X)[i], np.array(M._ROB_Y)[i]
    ev = lambda c: c[..., 0] + z * (c[..., 1] + z * (c[..., 2] + z * c[..., 3]))       # noqa: E731
    return ev(X) * M._ROB_FXC * lam, np.copysign(ev(Y) * M._ROB_FYC, phi)


def np_inv(np, p, x, y):
    """Plane -> radians; NaN off the map."""
    clip = lambda v: np.clip(v, -1.0, 1.0)      # noqa: E731
    if p.name == "webmercator":
        lam, phi = x, 2 * np.arctan(np.exp(y)) - math.pi / 2
    elif p.name == "equirectangular":
        lam, phi = x / math.cos(math.radians(p.lat0)), y
    elif p.name == "eqdc":
        n, G = M.eqdc_constants(p.lat1, p.lat2)
        s, yy = math.copysign(1.0, n), G - math.radians(p.lat0) - y
        lam, phi = np.arctan2(s * x, s * yy) / n, G - s * np.hypot(x, yy)
    elif p.name == "laea":
        p0 = math.radians(p.lat0)
        rho = np.maximum(np.hypot(x, y), 1e-15)
        c = 2 * np.arcsin(np.minimum(1.0, rho / 2))
        phi = np.arcsin(clip(np.cos(c) * math.sin(p0) + y * np.sin(c) * math.cos(p0) / rho))
        lam = np.arctan2(x * np.sin(c), rho * math.cos(p0) * np.cos(c) - y * math.sin(p0) * np.sin(c))
    elif p.name == "mollweide":
        th = np.arcsin(clip(y / math.sqrt(2)))
        phi = np.arcsin(clip((2 * th + np.sin(2 * th)) / math.pi))
        lam = math.pi * x / (2 * math.sqrt(2) * np.maximum(np.cos(th), 1e-15))
    elif p.name == "equalearth":
        A1, A2, A3, A4 = M.EE
        th = np.clip(y, -1.4, 1.4)
        for _ in range(30):
            t2 = th * th
            t6 = t2 ** 3
            d = (th * (A1 + A2 * t2 + t6 * (A3 + A4 * t2)) - y) / (A1 + 3 * A2 * t2 + t6 * (7 * A3 + 9 * A4 * t2))
            th = np.clip(th - d, -1.4, 1.4)
            if not np.any(np.abs(d) > 1e-14):
                break
        t2 = th * th
        t6 = t2 ** 3
        lam = 3 * x * (A1 + 3 * A2 * t2 + t6 * (7 * A3 + 9 * A4 * t2)) / (2 * math.sqrt(3) * np.cos(th))
        phi = np.arcsin(clip(2 * np.sin(th) / math.sqrt(3)))
    else:
        v = np.clip(np.abs(y / M._ROB_FYC), 0, 1 - 1e-12)
        Y0 = np.array([c[0] for c in M._ROB_Y])
        i = np.clip(np.searchsorted(Y0, v, side="right") - 1, 0, 17)
        Y, X = np.array(M._ROB_Y)[i], np.array(M._ROB_X)[i]
        t = 5.0 * (v - Y[..., 0]) / (Y0[i + 1] - Y[..., 0])
        for _ in range(40):
            d = ((Y[..., 0] + t * (Y[..., 1] + t * (Y[..., 2] + t * Y[..., 3])) - v)
                 / (Y[..., 1] + t * (2 * Y[..., 2] + t * 3 * Y[..., 3])))
            t = t - d
            if not np.any(np.abs(d) > 1e-10):
                break
        lam = x / M._ROB_FXC / (X[..., 0] + t * (X[..., 1] + t * (X[..., 2] + t * X[..., 3])))
        phi = np.copysign(np.radians(5 * i + t), y)
    bad = (np.abs(phi) > math.pi / 2 + 1e-12) | (np.abs(lam) > math.pi + 1e-12)
    lam, phi = np.where(bad, np.nan, lam), np.where(bad, np.nan, phi)
    # Robinson's table does not meet exactly at its nodes, so its own way back misses by up to 1e-6
    u, w = np_fwd(np, p, lam, phi)
    tol = 1e-5 if p.name == "robinson" else 1e-6
    ok = (np.abs(u - x) < tol) & (np.abs(w - y) < tol)
    return np.where(ok, lam, np.nan), np.where(ok, phi, np.nan)


# ------------------------------------------------------------------ pictures
class Pic:
    """RGBA picture in a projection plane; co maps pixel corners to plane units."""

    def __init__(self, w, h, proj, co, rows=None, deep=False):
        self.w, self.h, self.proj, self.co, self.rows = w, h, proj, co, rows
        self.deep = deep            # 16-bit grey: the high and the low byte sit in the red and the green channel
        a, b, c, d, e, f = co
        det = a * e - b * d
        if abs(det) < 1e-300:
            raise ValueError("the control points lie on one line, so they do not place the picture")
        self.ico = (e / det, -b / det, (b * f - c * e) / det, -d / det, a / det, (c * d - a * f) / det)
        self.round = (proj.name in CYLINDERS and not b and not d
                      and abs(abs(a) * w - 2 * math.pi * (math.cos(math.radians(proj.lat0))
                                                          if proj.name == "equirectangular" else 1.0)) < 1e-6)

    def plane(self, px, py):
        a, b, c, d, e, f = self.co
        return a * px + b * py + c, d * px + e * py + f

    def pixel(self, x, y):
        a, b, c, d, e, f = self.ico
        return a * x + b * y + c, d * x + e * y + f

    def has(self, lam, phi):
        """Does this picture show a place (radians from its own central meridian)?"""
        try:
            px, py = self.pixel(*self.proj.fwd(lam, phi))
        except ValueError:
            return False
        return -1e-6 <= px <= self.w + 1e-6 and -1e-6 <= py <= self.h + 1e-6


def _png_depth(data):
    return data[24] if data[:8] == b"\x89PNG\r\n\x1a\n" else 8


def _read_deep(data):
    """A 16-bit grey PNG, with or without transparency, as RGBA rows that hold the two bytes of each value."""
    w, h, _, ctype, _, _, inter = struct.unpack(">IIBBBBB", data[16:29])
    if ctype not in (0, 4) or inter:
        raise ValueError("a 16-bit PNG is moved when it is greyscale and not interlaced; this one is not, and 8 bits would lose detail")
    pos, idat = 8, []
    while pos + 8 <= len(data):
        n, t = struct.unpack(">I4s", data[pos:pos + 8])
        if t == b"IDAT":
            idat.append(data[pos + 8:pos + 8 + n])
        pos += 12 + n
    bpp, rows = 2 if ctype == 0 else 4, []
    for r in R._unfilter(zlib.decompress(b"".join(idat)), w, h, bpp, w * bpp):
        q = bytearray([255]) * (4 * w)
        q[0::4], q[1::4], q[2::4] = r[0::bpp], r[1::bpp], bytes(w)
        if bpp == 4:
            q[3::4] = bytes(255 if a or b else 0 for a, b in zip(r[2::4], r[3::4]))
        rows.append(q)
    return w, h, rows


def read_rgba(path):
    """(w, h, rows of RGBA bytearrays)."""
    return read_any(path)[:3]


def read_any(path):
    """(w, h, rows of RGBA bytearrays, 16-bit heights or not)."""
    with open(path, "rb") as f:
        data = f.read()
    if _png_depth(data) == 16:
        return _read_deep(data) + (True,)
    return _read_colour(path, data) + (False,)


def _read_colour(path, data):
    try:
        from PIL import Image as P
    except ImportError:
        P = None
    if P:
        im = P.open(path).convert("RGBA")
        raw, (w, h) = im.tobytes(), im.size
        return w, h, [bytearray(raw[4 * w * y:4 * w * (y + 1)]) for y in range(h)]
    if data[:8] == b"\x89PNG\r\n\x1a\n" and data[25] == 6 and not data[28]:
        w, h = struct.unpack(">II", data[16:24])
        pos, idat = 8, []
        while pos < len(data):
            n, t = struct.unpack(">I4s", data[pos:pos + 8])
            if t == b"IDAT":
                idat.append(data[pos + 8:pos + 8 + n])
            pos += 12 + n
        return w, h, R._unfilter(zlib.decompress(b"".join(idat)), w, h, 4, 4 * w)
    im = R.load_image(path)
    rows = []
    for r in im.rows:
        q = bytearray(b"\xff" * (4 * im.w))
        q[0::4], q[1::4], q[2::4] = r[0::3], r[1::3], r[2::3]
        rows.append(q)
    return im.w, im.h, rows


def write_png(path, w, h, rows, deep=False):
    clear = any(255 != min(r[3::4]) for r in rows)
    z = zlib.compressobj(6)
    parts = []
    for r in rows:
        if deep:
            n = 4 if clear else 2
            q = bytearray(n * w)
            q[0::n], q[1::n] = r[0::4], r[1::4]
            if clear:
                q[2::4] = q[3::4] = r[3::4]
            r = q
        elif not clear:
            q = bytearray(3 * w)
            q[0::3], q[1::3], q[2::3] = r[0::4], r[1::4], r[2::4]
            r = q
        parts.append(z.compress(b"\x00" + bytes(r)))
    parts.append(z.flush())

    def chunk(t, d):
        return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF)
    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(
            ">IIBBBBB", w, h, 16 if deep else 8, (4 if clear else 0) if deep else 6 if clear else 2, 0, 0, 0))
                + chunk(b"IDAT", b"".join(parts)) + chunk(b"IEND", b""))


def _numpy():
    if os.environ.get("MAPWRIGHT_NO_NUMPY"):
        return None
    try:
        import numpy
        return numpy
    except ImportError:
        return None


def warp(src, dst, sample="smooth", sub=1):
    """Fill dst from src. sub: samples along each side of an output pixel, for an output smaller than the source."""
    np = _numpy()
    dst.rows = _warp_np(np, src, dst, sample, sub) if np else _warp_py(src, dst, sample, sub)
    return dst


def _cubic(t):
    return (((-0.5 * t + 1.0) * t - 0.5) * t, (1.5 * t - 2.5) * t * t + 1.0,
            ((-1.5 * t + 2.0) * t + 0.5) * t, (0.5 * t - 0.5) * t * t)


def _warp_py(src, dst, sample, sub):
    move, sw, sh, rows = shift(dst.proj, src.proj), src.w, src.h, src.rows
    offs = [((i + 0.5) / sub, (j + 0.5) / sub) for j in range(sub) for i in range(sub)]
    out = []

    def column(i):
        return i % sw if src.round else min(sw - 1, max(0, i))

    def look(px, py):
        g = dst.proj.inv(*dst.plane(px, py))
        if g is None:
            return None
        try:
            sx, sy = src.pixel(*src.proj.fwd(turn(g[0] + move), g[1]))
        except ValueError:
            return None
        if not (-1e-6 <= sx <= sw + 1e-6 and -1e-6 <= sy <= sh + 1e-6):
            return None
        i, j = column(int(math.floor(sx))), min(sh - 1, max(0, int(math.floor(sy))))
        near = rows[j][4 * i:4 * i + 4]
        if sample == "nearest" or not near[3]:
            return near
        x0, y0 = math.floor(sx - 0.5), math.floor(sy - 0.5)
        wx, wy = _cubic(sx - 0.5 - x0), _cubic(sy - 0.5 - y0)
        s0 = s1 = s2 = sa = 0.0
        for q in range(4):
            r = rows[min(sh - 1, max(0, y0 - 1 + q))]
            for p in range(4):
                k = 4 * column(x0 - 1 + p)
                if r[k + 3]:
                    v = wx[p] * wy[q]
                    s0, s1, s2, sa = s0 + v * r[k], s1 + v * r[k + 1], s2 + v * r[k + 2], sa + v
        if src.deep:
            return [256 * near[0] + near[1] if sa < 0.25 else min(65535.0, max(0.0, (256 * s0 + s1) / sa)), 0, 0, near[3]]
        if sa < 0.25:
            return near
        return [min(255.0, max(0.0, s0 / sa)), min(255.0, max(0.0, s1 / sa)), min(255.0, max(0.0, s2 / sa)), near[3]]
    for y in range(dst.h):
        line = bytearray(4 * dst.w)
        for x in range(dst.w):
            got = [g for g in (look(x + a, y + b) for a, b in offs) if g and g[3]]
            if src.deep and sample != "nearest" and 2 * len(got) >= len(offs) and got:
                v = int(math.floor(sum(g[0] if len(g) == 4 and not isinstance(g, (bytes, bytearray)) else 256 * g[0] + g[1] for g in got)
                                   / float(len(got)) + 0.5))
                line[4 * x:4 * x + 4] = bytes((v >> 8, v & 255, 0, 255))
            elif 2 * len(got) >= len(offs) and got:
                line[4 * x:4 * x + 4] = bytes(int(math.floor(sum(g[c] for g in got) / float(len(got)) + 0.5)) for c in range(4))
        out.append(line)
    return out


def _warp_np(np, src, dst, sample, sub):
    move, sw, sh = shift(dst.proj, src.proj), src.w, src.h
    img = np.frombuffer(b"".join(bytes(r) for r in src.rows), dtype=np.uint8).reshape(-1, 4)
    word = img.view(np.uint32).ravel()
    solid = bool((img[:, 3] > 0).all())
    offs = [((i + 0.5) / sub, (j + 0.5) / sub) for j in range(sub) for i in range(sub)]
    rows, step = [], max(1, 400000 // dst.w)

    def column(i):
        return i % sw if src.round else np.clip(i, 0, sw - 1)

    def look(px, py):
        lam, phi = np_inv(np, dst.proj, *dst.plane(px, py))
        lam = lam + move
        lam = np.where(np.abs(lam) <= math.pi, lam, (lam + math.pi) % (2 * math.pi) - math.pi)
        sx, sy = src.pixel(*np_fwd(np, src.proj, lam, phi))
        ok = np.flatnonzero((sx >= -1e-6) & (sx <= sw + 1e-6) & (sy >= -1e-6) & (sy <= sh + 1e-6))
        sx, sy = sx[ok], sy[ok]
        near = np.clip(np.floor(sy).astype(np.int64), 0, sh - 1) * sw + column(np.floor(sx).astype(np.int64))
        if sample == "nearest":
            return ok, img[near] if sub > 1 else word[near]
        x0, y0 = np.floor(sx - 0.5), np.floor(sy - 0.5)
        wx, wy = _cubic((sx - 0.5 - x0).astype(np.float32)), _cubic((sy - 0.5 - y0).astype(np.float32))
        x0, y0 = x0.astype(np.int64), y0.astype(np.int64)
        cols = [column(x0 - 1 + p) for p in range(4)]
        tot, sa = np.zeros((len(ok), 3), np.float32), np.zeros(len(ok), np.float32)
        for q in range(4):
            r = np.clip(y0 - 1 + q, 0, sh - 1) * sw
            for p in range(4):
                c = img[r + cols[p]]
                v = wx[p] * wy[q]
                if not solid:
                    v = v * (c[:, 3] > 0)
                    sa += v
                for ch in range(3):
                    tot[:, ch] += v * c[:, ch]
        res = np.empty((len(ok), 4), np.float32)
        if not solid:
            thin = sa < 0.25
            tot = np.where(thin[:, None], img[near][:, :3], tot / np.where(thin, 1, sa)[:, None])
        if src.deep:
            res[:, 0], res[:, 1:3] = np.clip(256 * tot[:, 0] + tot[:, 1], 0, 65535), 0
        else:
            res[:, :3] = np.clip(tot, 0, 255)
        res[:, 3] = img[near][:, 3]
        return ok, res
    with np.errstate(all="ignore"):
        for y0 in range(0, dst.h, step):
            n = min(step, dst.h - y0)
            X = np.tile(np.arange(dst.w, dtype=float), n)
            Y = np.repeat(np.arange(y0, y0 + n, dtype=float), dst.w)
            if sub == 1 and sample == "nearest":
                block = np.zeros(n * dst.w, np.uint32)
                ok, v = look(X + 0.5, Y + 0.5)
                block[ok] = v
            else:
                acc, cnt = np.zeros((n * dst.w, 4), np.float32), np.zeros(n * dst.w, np.float32)
                for a, b in offs:
                    ok, v = look(X + a, Y + b)
                    ok, v = ok[v[:, 3] > 0], v[v[:, 3] > 0]
                    acc[ok] += v
                    cnt[ok] += 1
                full = cnt * 2 >= len(offs)
                acc = np.where(full[:, None], acc / np.maximum(cnt, 1)[:, None], 0)
                if src.deep:
                    v = np.floor(acc[:, 0] + 0.5).astype(np.int64)
                    acc[:, 0], acc[:, 1] = v >> 8, v & 255
                block = np.floor(acc + 0.5).astype(np.uint8)
            raw = block.tobytes()
            rows += [raw[4 * dst.w * i:4 * dst.w * (i + 1)] for i in range(n)]
    return rows


# ------------------------------------------------------------------ where the picture lies, and how large the new one is
def outline(proj):
    """Plane box of the whole world."""
    pts = []
    for i in range(GRID + 1):
        for j in range(GRID + 1):
            lam, phi = -math.pi + 2 * math.pi * i / GRID, -math.pi / 2 + math.pi * j / GRID
            if proj.name == "webmercator":
                phi = MERC * (2.0 * j / GRID - 1)
            try:
                pts.append(proj.fwd(lam, phi))
            except ValueError:
                pass
    x0, y0, x1, y1 = _box(pts)
    return (-2.0, -2.0, 2.0, 2.0) if proj.name == "laea" else (x0, y0, x1, y1)


def _box(pts):
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    return min(xs), min(ys), max(xs), max(ys)


def _fit(box, w, h):
    x0, y0, x1, y1 = box
    return ((x1 - x0) / w, 0.0, x0, 0.0, -(y1 - y0) / h, y1)


def told(proj):
    want = {"eqdc": SETTINGS, "laea": SETTINGS[:2]}.get(proj.name, SETTINGS[:1])
    if any(getattr(proj, k) is None for k in want):
        raise ValueError("the settings of the source are not in the picture; give all of %s, such as --from %s:%s" % (
            ", ".join(want), proj.name, ",".join("%s=%d" % t for t in zip(want, (15, 50, 40, 60)))))


def place(path, w, h, proj, bounds, gcps, radius):
    """(affine, how) of a source picture; fills in proj's settings."""
    if sum(1 for v in (bounds, gcps) if v) > 1:
        raise ValueError("give --bounds or --gcp, not both")
    if proj.name in CYLINDERS and proj.lon0 is None:
        lons = [bounds[0], bounds[2]] if bounds else [g[2] for g in gcps] if gcps else None
        wf = R.world_file_path(path)
        if lons is None and proj.name == "equirectangular" and os.path.isfile(wf):
            co = R.read_world_file(wf)
            lons = [co[2], co[0] * w + co[1] * h + co[2]]
        proj.lon0 = (min(lons) + max(lons)) / 2.0 if lons else 0.0
    if bounds:
        if proj.name not in CYLINDERS:
            raise ValueError("--bounds fits pictures with straight edges in degrees (%s); use --gcp here" % ", ".join(CYLINDERS))
        west, south, east, north = bounds
        if not (west < east <= west + 360 + 1e-9 and -90 <= south < north <= 90):
            raise ValueError("--bounds wants W,S,E,N in degrees with W < E and S < N; past 180 count on (170 to 190)")
        proj.settle([west, south, east, north])
        lam = [math.radians(v - proj.lon0) for v in (west, east)]
        a, b = proj.fwd(lam[0], math.radians(south)), proj.fwd(lam[1], math.radians(north))
        return _fit((a[0], a[1], b[0], b[1]), w, h), "bounds"
    if gcps:
        lon, lat = [g[2] for g in gcps], [g[3] for g in gcps]
        if proj.name not in CYLINDERS:
            told(proj)
        proj.settle([min(lon), min(lat), max(lon), max(lat)])
        pts = [(x, y) + proj.fwd(turn(math.radians(lo - proj.lon0)), math.radians(la)) for x, y, lo, la in gcps]
        fit = R.fit_affine(pts, "m")
        far = max(r["metres"] for r in fit["residuals"]) / math.sqrt(abs(fit["coefficients"][0] * fit["coefficients"][4]
                                                                      - fit["coefficients"][1] * fit["coefficients"][3]))
        return tuple(fit["coefficients"]), "%d control points, the worst %.1f pixels off" % (len(gcps), far)
    wf = R.world_file_path(path)
    if os.path.isfile(wf):
        if proj.name not in CYLINDERS:
            told(proj)
        proj.settle([-180, -90, 180, 90])
        a, b, c, d, e, f = R.read_world_file(wf)
        ux, uy, x0 = proj.world_unit(radius)
        return (a / ux, b / ux, (c - x0) / ux, d / uy, e / uy, f / uy), "world file"
    top = math.degrees(MERC) if proj.name == "webmercator" else 90
    proj.lon0 = proj.lon0 or 0.0
    proj.settle([proj.lon0 - 180, -top, proj.lon0 + 180, top])
    box = outline(proj)
    want = (box[2] - box[0]) / (box[3] - box[1])
    how = "taken as the whole world"
    if abs(w / float(h) / want - 1) > 0.02:
        how += (", though such a map is %.2f times as wide as high and this one %.2f; --bounds or --gcp place a part"
                % (want, w / float(h)))
    return _fit(box, w, h), how


def survey(src):
    """[west, south, east, north] in degrees that a picture shows (longitudes from its central meridian added)."""
    lons, lats = [], []
    for i in range(GRID + 1):
        for j in range(GRID + 1):
            g = src.proj.inv(*src.plane(src.w * i / float(GRID), src.h * j / float(GRID)))
            if g:
                lons.append(math.degrees(g[0]) + src.proj.lon0)
                lats.append(math.degrees(g[1]))
    if not lons:
        raise ValueError("no part of the picture lies on the map; check --from and where the picture lies")
    return [min(lons), min(lats), max(lons), max(lats)]


def size_up(src, proj):
    """(plane box of the new map, pixels per plane unit each sampled source pixel needs, sorted)."""
    move = shift(src.proj, proj)

    def carry(px, py):
        g = src.proj.inv(*src.plane(px, py))
        if g is None:
            return None
        lam = turn(g[0] + move)
        try:
            return proj.fwd(lam, g[1]) + (lam,)
        except ValueError:
            return None
    pts, need = [], []
    for i in range(GRID + 1):
        for j in range(GRID + 1):
            p = carry(src.w * i / float(GRID), src.h * j / float(GRID))
            if p:
                pts.append(p[:2])
    # the new seam, and the far point of an azimuthal map, may cut through the source
    for j in range(4 * GRID + 1):
        phi = -math.pi / 2 + math.pi * j / (4.0 * GRID)
        for lam in (-math.pi, math.pi):
            if src.has(turn(lam - move), phi):
                try:
                    pts.append(proj.fwd(lam, phi))
                except ValueError:
                    pass
        if proj.name == "laea":
            t = 2 * math.pi * j / (4.0 * GRID)
            q = (1.9999999 * math.cos(t), 1.9999999 * math.sin(t))
            g = proj.inv(*q)
            if g and src.has(turn(g[0] - move), g[1]):
                pts.append(q)
    if not pts:
        raise ValueError("no part of the picture can be drawn in this projection")
    n = min(GRID, src.w - 1) or 1
    m = min(GRID, src.h - 1) or 1
    for i in range(n + 1):
        for j in range(m + 1):
            px, py = 0.5 + int(round((src.w - 1) * i / float(n))), 0.5 + int(round((src.h - 1) * j / float(m)))
            c = [carry(px + a, py + b) for a, b in ((-0.5, 0), (0.5, 0), (0, -0.5), (0, 0.5))]
            if None in c or max(v[2] for v in c) - min(v[2] for v in c) > math.pi:
                mid = carry(px, py)
                c = [mid and carry(px + a, py + b) for a, b in ((-0.01, 0), (0.01, 0), (0, -0.01), (0, 0.01))]
                if None in c or max(v[2] for v in c) - min(v[2] for v in c) > math.pi:
                    continue
                k = 50.0
            else:
                k = 1.0
            a, d = (c[1][0] - c[0][0]) * k, (c[1][1] - c[0][1]) * k
            b, e = (c[3][0] - c[2][0]) * k, (c[3][1] - c[2][1]) * k
            det = abs(a * e - b * d)
            need.append(max(abs(e) + abs(b), abs(d) + abs(a)) / det if det > 1e-18 else float("inf"))
    if not need:
        raise ValueError("no source pixel has a place in this projection")
    return _box(pts), sorted(need)


def choose(box, need, width, max_mp, margin=MARGIN):
    """(pixels per plane unit, share of source pixels kept, why)."""
    dx, dy = max(box[2] - box[0], 1e-12), max(box[3] - box[1], 1e-12)
    s, why = need[-1] * margin, "every source pixel kept"
    if need[-1] > 20 * need[len(need) // 2]:
        s, why = need[int(0.9 * (len(need) - 1))] * MARGIN, "this projection squeezes a line into a point"
    cap = math.sqrt(max_mp * 1e6 / (dx * dy))
    if s > cap:
        s, why = cap, "held to %g megapixels (--max-mp)" % max_mp
    if width:
        s, why = max(1, width - 2) / dx, "--width"
    kept = sum(1 for v in need if v <= s * (1 + 1e-9)) / float(len(need))
    return s, kept, why


def compare(a, b):
    """How far picture b is from a: share of a's pixels with no place in b, then over the others the share changed and
    the mean and largest difference of 255, or of 65535 for heights."""
    np = _numpy()
    if np and a.deep:
        p, q = (np.frombuffer(b"".join(bytes(r) for r in t.rows), dtype=np.uint8).reshape(-1, 4).astype(np.int64) for t in (a, b))
        on, both = p[:, 3] > 0, (p[:, 3] > 0) & (q[:, 3] > 0)
        d = np.abs(((p - q) @ np.array([256, 1, 0, 0]))[both])
        n = max(1, len(d))
        return dict(gone=1.0 - float(both.sum()) / max(1, int(on.sum())), changed=float((d > 0).sum()) / n, mean=float(d.sum()) / n,
                    largest=int(d.max()) if len(d) else 0)
    if np:
        p, q = (np.frombuffer(b"".join(bytes(r) for r in t.rows), dtype=np.uint8).reshape(-1, 4).astype(np.int16) for t in (a, b))
        on, both = p[:, 3] > 0, (p[:, 3] > 0) & (q[:, 3] > 0)
        d = np.abs(p[both] - q[both])
        n = max(1, len(d))
        return dict(gone=1.0 - float(both.sum()) / max(1, int(on.sum())), changed=float((d.max(axis=1) > 0).sum()) / n if len(d) else 0.0,
                    mean=float(d[:, :3].sum()) / (3 * n), largest=int(d.max()) if len(d) else 0)
    n = ch = tot = big = gone = 0
    for r, s in zip(a.rows, b.rows):
        for i in range(0, 4 * a.w, 4):
            gone += r[i + 3] > 0 and not s[i + 3]
            if r[i + 3] and s[i + 3]:
                d = [abs(256 * (r[i] - s[i]) + r[i + 1] - s[i + 1])] * 3 if a.deep else [abs(r[i + k] - s[i + k]) for k in range(4)]
                n, ch, tot, big = n + 1, ch + (max(d) > 0), tot + sum(d[:3]), max(big, max(d))
    return dict(gone=gone / float(max(1, n + gone)), changed=ch / float(max(1, n)), mean=tot / (3.0 * max(1, n)), largest=big)


def write_notes(pic, out, came, radius, sample):
    a, b, c, d, e, f = pic.co
    ux, uy, x0 = pic.proj.world_unit(radius)
    with open(R.world_file_path(out), "w", encoding="utf-8", newline="\n") as fh:
        fh.write(R.world_file_text((a * ux, b * ux, c * ux + x0, d * uy, e * uy, f * uy)))
    with open(out + NOTES, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(dict(projection=pic.proj.keep(), size=[pic.w, pic.h], affine=list(pic.co), radius=radius, sample=sample,
                       made_from=dict(projection=came.proj.keep(), size=[came.w, came.h], affine=list(came.co))), fh, indent=1)
        fh.write("\n")


def _pic(d, rows=None, deep=False):
    return Pic(d["size"][0], d["size"][1], Proj(**d["projection"]), tuple(d["affine"]), rows, deep)


def run_picture(path, out, source, to, bounds, gcps, center, back, sample, width, max_mp, radius):
    if os.path.splitext(out)[1].lower() != ".png":
        raise ValueError("a picture is written as PNG, since JPEG would lose detail: name it OUT.png")
    if max_mp <= 0 or width is not None and width < 4:
        raise ValueError("--max-mp wants a number above 0, and --width at least 4")
    w, h, rows, deep = read_any(path)
    notes = None
    if os.path.isfile(path + NOTES):
        with open(path + NOTES, encoding="utf-8") as f:
            notes = json.load(f)
        if notes["size"] != [w, h]:
            raise ValueError("%s is for a picture of %d x %d pixels, and this one is %d x %d" % (
                os.path.basename(path) + NOTES, notes["size"][0], notes["size"][1], w, h))
    if back:
        if not notes:
            raise ValueError("--back needs %s, which `project` writes beside its output" % (os.path.basename(path) + NOTES))
        src, dst = _pic(notes, rows, deep), _pic(notes["made_from"], deep=deep)
        warp(src, dst, sample)
        write_png(out, dst.w, dst.h, dst.rows, deep)
        write_notes(dst, out, src, notes["radius"], sample)
        return dict(out=out, kind="picture", back=True, width=dst.w, height=dst.h, source=src.proj.text(), to=dst.proj.text())
    if not to:
        raise ValueError("say where to: --to eqdc, or another name from `project --list`")
    if notes and not source and not bounds and not gcps:
        src, how = _pic(notes, rows, deep), "notes beside the picture"
    else:
        if not source:
            raise ValueError("say how the picture is drawn: --from equirectangular, or another name from `project --list`")
        proj = Proj.parse(source)
        if proj.name == "lonlat":
            proj.name = "equirectangular"
        co, how = place(path, w, h, proj, bounds, gcps, radius)
        src = Pic(w, h, proj, co, rows, deep)
    proj = Proj.parse(to)
    if proj.name == "lonlat":
        proj.name = "equirectangular"
    if center:
        proj.lon0, proj.lat0 = center[0], center[1] if proj.name in ("eqdc", "laea") else proj.lat0
    area = survey(src)
    if proj.lon0 is None and area[2] - area[0] > 300:
        proj.lon0 = src.proj.lon0
    proj.settle(area)
    box, need = size_up(src, proj)
    straight = proj.name == src.proj.name and proj.name in CYLINDERS     # both maps are linear, so no bend to cover
    s, kept, why = choose(box, need, width, max_mp, 1.0 if straight else MARGIN)
    pad = 1.0
    W = int(math.ceil((box[2] - box[0]) * s - 1e-9)) + 2
    H = int(math.ceil((box[3] - box[1]) * s - 1e-9)) + 2
    if proj.name in CYLINDERS and area[2] - area[0] > 359.999:
        W, pad = max(1, int(math.ceil((box[2] - box[0]) * s - 1e-6))), 0.0      # edge to edge, so it wraps
        s = W / (box[2] - box[0])
    top = 0.0 if proj.name in CYLINDERS and src.proj.name in CYLINDERS else 1.0        # straight edges need no rim
    if not top:
        H = max(1, int(math.ceil((box[3] - box[1]) * s - 1e-6)))
    dst = Pic(W, H, proj, (1.0 / s, 0.0, box[0] - pad / s, 0.0, -1.0 / s, box[3] + top / s), deep=deep)
    sub = 1 if sample == "nearest" else min(4, max(1, int(math.ceil(need[int(0.9 * (len(need) - 1))] / s - 1e-6))))
    mp = (W * H * sub * sub + w * h) / 1e6
    if mp > 3 and not _numpy():
        sys.stderr.write("note: without numpy this takes about %d minutes; a smaller --width is quicker\n" % math.ceil(mp / 5.0))
    warp(src, dst, sample, sub)
    again = warp(dst, Pic(w, h, src.proj, src.co, deep=deep), sample)
    write_png(out, W, H, dst.rows, deep)
    write_notes(dst, out, src, radius, sample)
    return dict(out=out, kind="picture", width=W, height=H, source=src.proj.text(), to=proj.text(), placed=how, kept=round(kept, 4),
                size_from=why, sample=sample, heights=deep, round_trip=compare(src, again), numpy=bool(_numpy()))


# ------------------------------------------------------------------ vector files
def _clip_ring(ring, x, keep_right):
    out = []
    side = (lambda p: p[0] >= x) if keep_right else (lambda p: p[0] <= x)
    for a, b in zip(ring[-1:] + ring[:-1], ring):
        if side(a) != side(b):
            t = (x - a[0]) / (b[0] - a[0])
            out.append([x, a[1] + t * (b[1] - a[1])] + ([a[2] + t * (b[2] - a[2])] if len(a) > 2 and len(b) > 2 else []))
        if side(b):
            out.append(b)
    return out


def _cut_line(line, x0, x1):
    runs, run = [], []
    for a, b in zip(line, line[1:]):
        t0, t1, d = 0.0, 1.0, b[0] - a[0]
        if d == 0:
            if not x0 <= a[0] <= x1:
                t1 = -1.0
        else:
            u, v = sorted(((x0 - a[0]) / d, (x1 - a[0]) / d))
            t0, t1 = max(t0, u), min(t1, v)
        if t0 >= t1:
            if run:
                runs.append(run)
            run = []
            continue
        at = lambda t: [p + t * (q - p) for p, q in zip(a, b)]     # noqa: E731
        p, q = a if t0 == 0 else at(t0), b if t1 == 1 else at(t1)
        if not run:
            run = [p]
        run.append(q)
        if t1 < 1:
            runs.append(run)
            run = []
    return runs + ([run] if run else [])


def _dense(line, step):
    if not step:
        return line
    out = line[:1]
    for a, b in zip(line, line[1:]):
        n = int(math.ceil(max(abs(b[0] - a[0]), abs(b[1] - a[1])) / step - 1e-9))
        out += [[p + (q - p) * i / float(n) for p, q in zip(a, b)] for i in range(1, n)] + [b]
    return out


class Mover:
    """Moves geometry from one plane to another by the formulas alone; cuts it at the new map's edge."""

    def __init__(self, src, dst, radius, step):
        self.src, self.dst, self.step, self.cut, self.lost, self.bend = src, dst, step, 0, 0, 0.0
        self.unit = tuple(1.0 / math.degrees(1.0) if p.name == "lonlat" else 1.0 / (M.WEB_R if p.name == "webmercator" else radius)
                          for p in (src, dst))
        self.radius = radius

    def degrees(self, p):
        if self.src.name == "lonlat":
            return list(p)
        g = self.src.inv(p[0] * self.unit[0], p[1] * self.unit[0])
        if g is None:
            raise ValueError("the point %.10g, %.10g is off a %s map; check --from and --radius" % (p[0], p[1], self.src.text()))
        return [math.degrees(g[0]) + self.src.lon0, math.degrees(g[1])] + list(p[2:])

    def point(self, p, turns=0):
        """Degrees (already on this side of the new map's edge once `turns` full turns are added) -> new plane."""
        if self.dst.name == "lonlat":
            return [p[0] + 360.0 * turns] + p[1:]
        lam = max(-math.pi, min(math.pi, math.radians(p[0] + 360.0 * turns - self.dst.lon0)))
        x, y = self.dst.fwd(lam, math.radians(p[1]))
        return [x / self.unit[1], y / self.unit[1]] + p[2:]

    def turns(self, pts):
        """Full turns that bring some of these points onto the new map."""
        mid = self.dst.lon0
        lo, hi = min(p[0] for p in pts), max(p[0] for p in pts)
        return [k for k in range(-2, 3) if lo + 360.0 * k <= mid + 180 and hi + 360.0 * k >= mid - 180]

    def window(self, k):
        return self.dst.lon0 - 180.0 - 360.0 * k, self.dst.lon0 + 180.0 - 360.0 * k

    def line(self, pts):
        pts = [self.degrees(p) for p in pts]
        out = []
        for k in self.turns(pts):
            out += [(r, k) for r in _cut_line(pts, *self.window(k))]
        self.cut += len(out) > 1
        done = []
        for r, k in out:
            r = _dense(r, self.step)
            new = [self.point(p, k) for p in r]
            self.measure(r, new, k)
            done.append(new)
        return done

    def measure(self, old, new, k):
        """Bend: how far a straight side of the new map strays from the old side, at its middle."""
        for a, b, p, q in zip(old, old[1:], new, new[1:]):
            m = self.point([(a[0] + b[0]) / 2.0, (a[1] + b[1]) / 2.0], k)
            u = self.unit[1] * self.radius
            self.bend = max(self.bend, u * math.hypot(m[0] - (p[0] + q[0]) / 2.0, m[1] - (p[1] + q[1]) / 2.0))

    def polygon(self, rings):
        rings = [[self.degrees(p) for p in r] for r in rings]
        parts = []
        for k in self.turns(rings[0]):
            x0, x1 = self.window(k)
            got = []
            for r in rings:
                if all(x0 <= p[0] <= x1 for p in r):
                    q = r
                else:
                    q = _clip_ring(_clip_ring(r[:-1], x0, True), x1, False)
                    q = q + q[:1] if len(q) > 2 else []
                if len(q) > 3 and max(p[0] for p in q) - min(p[0] for p in q) > 1e-12:
                    q = _dense(q, self.step)
                    new = [self.point(p, k) for p in q]
                    self.measure(q, new, k)
                    got.append(new)
                elif r is rings[0]:
                    break
            if got:
                parts.append(got)
        self.cut += len(parts) > 1
        return parts

    def geometry(self, g):
        if g is None:
            return None
        t = g["type"]
        if t == "GeometryCollection":
            return dict(g, geometries=[v for v in (self.geometry(v) for v in g["geometries"]) if v])
        c = g["coordinates"]
        if t in ("Point", "MultiPoint"):
            pts = [self.degrees(p) for p in ([c] if t == "Point" else c)]
            pts = [self.point(p, self.turns([p])[0]) for p in pts]
            return dict(g, coordinates=pts[0] if t == "Point" else pts)
        lines = t.endswith("LineString")
        items = [c] if t in ("LineString", "Polygon") else c
        got = [v for i in items for v in (self.line(i) if lines else self.polygon(i))]
        if not got:
            return None
        kind = "LineString" if lines else "Polygon"
        return dict(g, type=kind, coordinates=got[0]) if len(got) == 1 else dict(g, type="Multi" + kind, coordinates=got)


def run_vector(path, out, source, to, center, back, step, radius):
    ext, wext = os.path.splitext(path)[1].lower(), os.path.splitext(out)[1].lower()
    fc = M.READERS[ext](path)
    if wext not in M.WRITERS:
        raise ValueError("cannot write %s (writes %s)" % (wext, ", ".join(sorted(M.WRITERS))))
    if step is not None and step <= 0:
        raise ValueError("--step wants degrees above 0")
    notes = fc.get("projection")
    if back:
        if not notes:
            raise ValueError("--back needs a file that `project` wrote")
        to = "lonlat"
        source = None
    if notes and not source:
        src, radius = Proj(**{k: v for k, v in notes.items() if k in SETTINGS + ("name",)}), notes.get("radius", radius)
    else:
        src = Proj.parse(source or "lonlat")
        if src.name != "lonlat":
            told(src)
        src.settle([-180, -90, 180, 90])
    if not to:
        raise ValueError("say where to: --to eqdc, or another name from `project --list`")
    dst = Proj.parse(to)
    if dst.name != "lonlat" and wext not in (".geojson", ".json"):
        raise ValueError("%s holds degrees only; write a projected file as .geojson" % wext)
    if center:
        dst.lon0, dst.lat0 = center[0], center[1] if dst.name in ("eqdc", "laea") else dst.lat0
    probe = Mover(src, src, radius, None)
    pts = [probe.degrees(p) for f in fc["features"] for p in M.iter_coords(f.get("geometry"))]
    if not pts:
        raise ValueError("the file holds no coordinates")
    if dst.name == "webmercator" and max(abs(p[1]) for p in pts) > math.degrees(MERC):
        raise ValueError("Web Mercator ends at 85.05 degrees and this file goes further")
    x0, y0, x1, y1 = _box(pts)
    if dst.lon0 is None and dst.name != "lonlat" and x1 - x0 > 300:
        dst.lon0 = 0.0
    dst.settle([x0, y0, x1, y1])
    mv = Mover(src, dst, radius, step)
    feats = []
    for f in fc["features"]:
        f = {k: v for k, v in f.items() if k != "bbox"}
        f["geometry"] = mv.geometry(f.get("geometry"))
        feats.append(f)
    new = {k: v for k, v in fc.items() if k not in ("projection", "bbox", "crs")}
    new["features"] = feats
    if dst.name != "lonlat":
        new["projection"] = dict(dst.keep(), radius=radius, units="metres")
    M.WRITERS[wext](new, out)
    return dict(out=out, kind="vector", features=len(feats), points=len(pts), source=src.text(), to=dst.text(), cut=mv.cut,
                bend_km=0.0 if dst.name == "lonlat" else round(mv.bend / 1000.0, 3), step=step)


# ------------------------------------------------------------------ entry
def run(path, out, source=None, to=None, bounds=None, gcps=None, center=None, back=False, sample="smooth", width=None,
        max_mp=40.0, step=None, radius=None):
    radius = EARTH if radius is None else radius
    if radius <= 0:
        raise ValueError("--radius wants metres above 0")
    if center and (abs(center[0]) > 360 or abs(center[1]) > 90):
        raise ValueError("--center wants LON,LAT in degrees")
    if os.path.abspath(path) == os.path.abspath(out):
        raise ValueError("the output would replace the source; give it another name")
    ext = os.path.splitext(path)[1].lower()
    if ext in PICTURES:
        return run_picture(path, out, source, to, bounds, gcps, center, back, sample, width, max_mp, radius)
    if ext in M.READERS:
        if bounds or gcps or width:
            raise ValueError("--bounds, --gcp and --width are for pictures")
        return run_vector(path, out, source, to, center, back, step, radius)
    raise ValueError("project reads pictures (%s) and vector files (%s), not %s" % (
        " ".join(PICTURES), " ".join(sorted(M.READERS)), ext or "this"))


def say(r):
    if r["kind"] == "vector":
        out = ["wrote %s: %d features, %d points" % (r["out"], r["features"], r["points"]), "from %s" % r["source"], "to   %s" % r["to"]]
        if r["cut"]:
            out.append("%d shapes cross the edge of the new map and were cut there" % r["cut"])
        if r["bend_km"] >= 1:
            out.append("every point is exact, but a long straight side bends in the new map: up to %.0f km between points. "
                       "%s" % (r["bend_km"], "A smaller --step draws it closer." if r["step"] else "--step 1 adds points along it."))
        return out
    out = ["wrote %s: %d x %d" % (r["out"], r["width"], r["height"]), "from %s" % r["source"], "to   %s" % r["to"]]
    if r.get("back"):
        return out
    out.insert(2, "     placed by: %s" % r["placed"])
    out.append("size: %s; %.1f percent of the source pixels keep a pixel of their own" % (r["size_from"], 100 * r["kept"]))
    t = r["round_trip"]
    out.append("there and back (%s): %s" % (r["sample"], "every pixel the same" if not t["changed"] else
               "%.1f percent of the pixels change, by %.2f of %d on average over the picture and %d at most" % (
                   100 * t["changed"], t["mean"], 65535 if r["heights"] else 255, t["largest"])))
    if t["gone"]:
        out.append("%.2g percent of the source pixels have no place on this map%s" % (
            100 * t["gone"], ": Web Mercator ends at 85.05 degrees" if r["to"].startswith("webmercator") else " or fell between its pixels"))
    if t["changed"] and r["sample"] == "smooth":
        out.append("--sample nearest keeps the exact %s of every pixel that is kept, with harder edges" % ("height" if r["heights"] else "colours"))
    return out
