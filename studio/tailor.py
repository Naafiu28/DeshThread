"""Pattern cutting, sewing, draping and mesh finishing for the virtual studio (units: cm)."""
import struct
import subprocess
import tempfile
from pathlib import Path as FP

import numpy as np
from matplotlib.path import Path
from scipy.ndimage import gaussian_filter
from scipy.spatial import Delaunay, cKDTree

HERE = FP(__file__).resolve().parent
rng = np.random.default_rng(7)


def cross2(a, b):
    return a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0]


def bez(p0, p1, p2, p3=None, n=40):
    t = np.linspace(0, 1, n)[:, None]
    p0, p1, p2 = map(np.asarray, (p0, p1, p2))
    if p3 is None:
        return (1 - t) ** 2 * p0 + 2 * t * (1 - t) * p1 + t ** 2 * p2
    p3 = np.asarray(p3)
    return (1 - t) ** 3 * p0 + 3 * t * (1 - t) ** 2 * p1 + 3 * t ** 2 * (1 - t) * p2 + t ** 3 * p3


def resample(pts, n):
    """n+1 points evenly spaced along a polyline, ends included."""
    pts = np.asarray(pts, float)
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]
    s = np.linspace(0, d[-1], n + 1)
    return np.c_[[np.interp(s, d, pts[:, k]) for k in range(pts.shape[1])]].T


class Panel:
    """A flat pattern piece. segs: list of (name, polyline) walked counter-clockwise or clockwise."""

    def __init__(self, name, segs, h):
        self.name, self.h = name, h
        pts, tags = [], []
        for sg in segs:
            nm, line = sg[0], np.asarray(sg[1], float)
            L = np.linalg.norm(np.diff(line, axis=0), axis=1).sum()
            q = resample(line, sg[2] if len(sg) > 2 else max(1, int(round(L / h))))
            for k in range(len(q) - 1):
                pts.append(q[k])
                tags.append((nm, k, len(q) - 1))
        self.bnd = np.array(pts)
        self.tags = tags
        poly = Path(np.r_[self.bnd, self.bnd[:1]])
        lo, hi = self.bnd.min(0), self.bnd.max(0)
        xs, ys = np.arange(lo[0] + h / 2, hi[0], h), np.arange(lo[1] + h / 2, hi[1], h)   # square lattice = warp and weft
        g = np.array([(x, y) for y in ys for x in xs])
        g += rng.normal(0, h * 0.05, g.shape)
        g = g[poly.contains_points(g)]
        dist, _ = cKDTree(resample(np.r_[self.bnd, self.bnd[:1]], len(self.bnd) * 4)).query(g)
        g = g[dist > h * 0.55]
        self.uv = np.r_[self.bnd, g]
        tri = Delaunay(self.uv).simplices
        c = self.uv[tri].mean(1)
        tri = tri[poly.contains_points(c)]
        a = cross2(self.uv[tri[:, 1]] - self.uv[tri[:, 0]], self.uv[tri[:, 2]] - self.uv[tri[:, 0]])
        tri = tri[np.abs(a) > h * h * 0.06]
        a = cross2(self.uv[tri[:, 1]] - self.uv[tri[:, 0]], self.uv[tri[:, 2]] - self.uv[tri[:, 0]])
        tri[a < 0] = tri[a < 0][:, ::-1]
        self.tri = tri  # CCW in pattern space, i.e. facing +z

    def seg(self, name):
        """Boundary indices of a named segment, including its closing point."""
        idx = [i for i, t in enumerate(self.tags) if t[0] == name]
        return idx + [(idx[-1] + 1) % len(self.bnd)]


class Garment:
    def __init__(self):
        self.panels, self.glob, self.pos, self.faces = [], [], [], []
        self.cols, self.pins, self.lay, self.edges = [], [], [], []

    def add(self, panel, place, merge=None, flip=False):
        """place(uv)->xyz initial placement. merge: {local index: global index}."""
        merge = merge or {}
        xyz = place(panel.uv)
        g = np.empty(len(panel.uv), int)
        for i in range(len(panel.uv)):
            if i in merge:
                g[i] = merge[i]
            else:
                g[i] = len(self.pos)
                self.pos.append(xyz[i])
        self.panels.append(panel)
        self.glob.append(g)
        t = g[panel.tri]
        self.faces.append(t[:, ::-1] if flip else t)
        panel.flip = flip
        return g

    def cone(self, a, ra, b, rb, a1=None, b1=None):
        """Round cone; a1/b1 is where its ends move to while the body lowers its arms."""
        self.cols.append((0, *a, *b, ra, rb, *(a if a1 is None else a1), *(b if b1 is None else b1)))

    def ell(self, c, r):
        self.cols.append((1, *c, *r, 0, 0, *c, *r))

    def drape(self, elastic=None, stretch=2e-7, shear=2.2e-5, bend=3e-4, gravity=980, damping=1.2, self_r=None, friction=0.35,
              margin=0.35, blend=2.5, frames=260, substeps=10, settle=0.72, wind=60, seed=3, pressure=260, smooth=None):
        nv = len(self.pos)
        pos = np.array(self.pos)
        w = np.ones(nv)
        uv0, pan, seam = np.zeros((nv, 2)), np.zeros(nv, int), np.full(nv, 1e3)
        E, seams = {}, {}
        for k, (p, g) in enumerate(zip(self.panels, self.glob)):
            uv0[g], pan[g] = p.uv, k
            shared = np.array([sum(np.isin(g[i], o) for o in self.glob) > 1 for i in range(len(p.bnd))])
            if shared.any():
                d, _ = cKDTree(p.bnd[shared]).query(p.uv)
                seam[g] = np.minimum(seam[g], d)

            def rest(i, j):
                d = p.uv[j] - p.uv[i]
                if elastic is None:
                    return np.hypot(*d)
                r = elastic(p, (p.uv[i] + p.uv[j]) / 2)
                if r is None:
                    return np.hypot(*d)
                ax, s = r
                ax = np.asarray(ax, float) / np.hypot(*ax)
                al = d @ ax
                return np.hypot(al * s, np.hypot(*(d - al * ax)))

            opp = {}
            for t in p.tri:
                for a in range(3):
                    i, j, o = t[a], t[(a + 1) % 3], t[(a + 2) % 3]
                    opp.setdefault((min(i, j), max(i, j)), []).append(o)
            for (i, j), os in opp.items():
                key = (min(g[i], g[j]), max(g[i], g[j]))
                dx, dy = p.uv[j] - p.uv[i]
                s2 = (2 * dx * dy / (dx * dx + dy * dy)) ** 2
                E[key] = (rest(i, j), 0.0 if len(os) == 1 else stretch + shear * s2)   # bias gives, grain and taped edges do not
                if len(os) == 1:
                    seams.setdefault(key, []).append((g[os[0]], np.hypot(*(p.uv[os[0]] - (p.uv[i] + p.uv[j]) / 2))))
                if len(os) == 2:
                    b = bend(p, (p.uv[i] + p.uv[j]) / 2) if callable(bend) else bend
                    key = (min(g[os[0]], g[os[1]]), max(g[os[0]], g[os[1]]))
                    if key not in E and key[0] != key[1]:
                        E[key] = (rest(os[0], os[1]), b)
        # bend across seams (measured on the flat pattern) so sewn edges round over instead of creasing
        for (i, j), os in seams.items():
            if len(os) == 2 and os[0][0] != os[1][0]:
                key = (min(os[0][0], os[1][0]), max(os[0][0], os[1][0]))
                if key not in E:
                    E[key] = ((os[0][1] + os[1][1]) * .9, (bend(None, None) if callable(bend) else bend) * 2)
        E.update({k: v for k, v in getattr(self, "extra", {}).items()})
        h = self.panels[0].h
        R = self_r if self_r is not None else h * 0.72
        with tempfile.TemporaryDirectory() as td:
            fi, fo = f"{td}/i.bin", f"{td}/o.bin"
            with open(fi, "wb") as f:
                fc = np.concatenate(self.faces).astype("i4")
                f.write(struct.pack("9i", nv, len(E), len(self.cols), len(self.pins), len(self.lay), frames, substeps, seed, len(fc)))
                f.write(struct.pack("9f", gravity, damping, R, friction, margin, blend, settle, wind, pressure))
                rec = np.zeros(nv, dtype=[("p", "f4", 3), ("w", "f4"), ("uv", "f4", 2), ("k", "i4"), ("s", "f4")])
                rec["p"], rec["w"], rec["uv"], rec["k"], rec["s"] = pos, w, uv0, pan, seam
                f.write(rec.tobytes())
                er = np.zeros(len(E), dtype=[("i", "i4"), ("j", "i4"), ("r", "f4"), ("c", "f4")])
                er["i"], er["j"] = np.array(list(E)).T
                er["r"], er["c"] = np.array(list(E.values())).T
                f.write(er.tobytes())
                for c in self.cols:
                    f.write(struct.pack("i14f", *c))
                for q in self.pins:
                    f.write(struct.pack("i4fi", *q))
                for q in self.lay:
                    f.write(struct.pack("2if", *q))
                f.write(fc.tobytes())
            subprocess.run([str(HERE / "sim"), fi, fo], check=True)
            self.x = np.fromfile(fo, "f4").reshape(-1, 3).astype(float)
        return self.x

    def normals(self, x):
        n = np.zeros_like(x)
        for fs in self.faces:
            fn = np.cross(x[fs[:, 1]] - x[fs[:, 0]], x[fs[:, 2]] - x[fs[:, 0]])
            for a in range(3):
                np.add.at(n, fs[:, a], fn)
        return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)

    def smooth(self, x, it=2, lam=0.35):
        nb = {}
        for fs in self.faces:
            for t in fs:
                for a in range(3):
                    nb.setdefault(t[a], set()).update((t[(a + 1) % 3], t[(a + 2) % 3]))
        idx = np.concatenate([np.full(len(v), k) for k, v in nb.items()])
        jdx = np.concatenate([list(v) for v in nb.values()])
        cnt = np.bincount(idx, minlength=len(x))[:, None]
        for _ in range(it):
            for s in (lam, -lam * 1.04):
                m = np.zeros_like(x)
                np.add.at(m, idx, x[jdx])
                x = x + s * (m / np.maximum(cnt, 1) - x)
        return x


class Scene:
    def __init__(self, exposure=1.0, rim=1.0):
        self.P, self.N, self.UV, self.F, self.M, self.mats, self.tex = [], [], [], [], [], [], []
        self.nv, self.exposure, self.rim = 0, exposure, rim

    def material(self, color=(1, 1, 1), tex=None, ppc=10, rough=0.6, spec=0.0, sheen=0.06, trans=0.0, bump=0.0,
                 metal=0.0, inner=None):
        t = -1
        if tex is not None:
            self.tex.append((np.asarray(tex, "f4"), ppc))
            t = len(self.tex) - 1
        self.mats.append((t, *color, rough, spec, sheen, trans, bump, metal, *(inner if inner is not None else [c * 0.8 for c in color])))
        return len(self.mats) - 1

    def mesh(self, p, f, mat, uv=None, n=None):
        p, f = np.asarray(p, float), np.asarray(f, int)
        if n is None:
            n = np.zeros_like(p)
            fn = np.cross(p[f[:, 1]] - p[f[:, 0]], p[f[:, 2]] - p[f[:, 0]])
            for a in range(3):
                np.add.at(n, f[:, a], fn)
            n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
        self.P.append(p); self.N.append(n)
        self.UV.append(np.zeros((len(p), 2)) if uv is None else uv)
        self.F.append(f + self.nv); self.M.append(np.full(len(f), mat))
        self.nv += len(p)

    def write(self, path):
        P, N, UV, F, M = (np.concatenate(a) for a in (self.P, self.N, self.UV, self.F, self.M))
        with open(path, "wb") as f:
            f.write(struct.pack("4i2f", len(P), len(F), len(self.mats), len(self.tex), self.exposure, self.rim))
            for a, t in ((P, "f4"), (N, "f4"), (UV, "f4"), (F, "i4"), (M, "i4")):
                f.write(a.astype(t).tobytes())
            for m in self.mats:
                f.write(struct.pack("i12f", *m))
            for t, ppc in self.tex:
                f.write(struct.pack("2if", t.shape[1], t.shape[0], ppc))
                f.write(t.tobytes())
        self.lo, self.hi = P.min(0), P.max(0)
        return self


def subdivide(p, n, uv, f, times=1, alpha=0.7):
    """Phong tessellation: midpoint split, pulled onto the smooth surface."""
    for _ in range(times):
        e = {}
        P, N, U, F = list(p), list(n), list(uv), []

        def mid(i, j):
            k = (i, j) if i < j else (j, i)
            if k not in e:
                m = (p[i] + p[j]) / 2
                q = ((m - (m - p[i]) @ n[i] * n[i]) + (m - (m - p[j]) @ n[j] * n[j])) / 2
                nn = n[i] + n[j]
                e[k] = len(P)
                P.append(m * (1 - alpha) + q * alpha); N.append(nn / max(np.linalg.norm(nn), 1e-9)); U.append((uv[i] + uv[j]) / 2)
            return e[k]

        for a, b, c in f:
            x, y, z = mid(a, b), mid(b, c), mid(c, a)
            F += [(a, x, z), (x, b, y), (z, y, c), (x, y, z)]
        p, n, uv, f = np.array(P), np.array(N), np.array(U), np.array(F)
    return p, n, uv, f


def loop_smooth(q, it=6):
    for _ in range(it):
        q = 0.5 * q + 0.25 * (np.roll(q, 1, 0) + np.roll(q, -1, 0))
    return q


def strip(scene, base, dirs, widths, normals, mat, thick=0.35, rows=5, closed=True, uscale=1.0, curl=0.0):
    """A band of cloth grown from a loop of points, with real thickness and a rounded edge."""
    base, dirs, normals = np.asarray(base), np.asarray(dirs), np.asarray(normals)
    n = len(base)
    widths = np.broadcast_to(widths, n)
    prof = [(t, thick / 2) for t in np.linspace(0, 1, rows)]
    prof += [(1 + 0.5 * thick / max(widths.max(), 0.1) * np.sin(a), thick / 2 * np.cos(a)) for a in np.linspace(0.5, np.pi - 0.5, 4)]
    prof += [(t, -thick / 2) for t in np.linspace(1, 0, rows)]
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(np.r_[base, base[:1]], axis=0), axis=1))]
    P, UV = [], []
    for i in range(n + (1 if closed else 0)):
        j = i % n
        for t, o in prof:
            P.append(base[j] + dirs[j] * widths[j] * t + normals[j] * (o + curl * t * t))
            UV.append((s[i] * uscale, t * widths[j] + (0 if o >= 0 else 0)))
    m = len(prof)
    F = []
    for i in range(n if closed else n - 1):
        for k in range(m - 1):
            a, b, c, d = i * m + k, i * m + k + 1, (i + 1) * m + k, (i + 1) * m + k + 1
            F += [(a, c, b), (b, c, d)]
    P, F = np.array(P), np.array(F)
    # orient outwards
    k = len(F) // 4
    fn = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]])
    ref = np.repeat(normals[: (n if closed else n - 1)], (m - 1) * 2, axis=0)
    sel = np.tile(np.arange((m - 1) * 2) < (rows - 1) * 2, n if closed else n - 1)
    if (fn[sel] * ref[sel]).sum() < 0:
        F = F[:, ::-1]
    scene.mesh(P, F, mat, np.array(UV))


def tube(scene, pts, r, mat, seg=8, closed=False, uscale=1.0):
    pts = np.asarray(pts, float)
    n = len(pts)
    r = np.broadcast_to(r, n)
    t = np.roll(pts, -1, 0) - np.roll(pts, 1, 0)
    if not closed:
        t[0], t[-1] = pts[1] - pts[0], pts[-1] - pts[-2]
    t /= np.maximum(np.linalg.norm(t, axis=1, keepdims=True), 1e-9)
    u = np.cross(t[0], [0, 1, 0.3]); u /= np.linalg.norm(u)
    P, UV, F, s = [], [], [], 0
    for i in range(n + (1 if closed else 0)):
        j = i % n
        u = u - (u @ t[j]) * t[j]; u /= np.linalg.norm(u)
        b = np.cross(t[j], u)
        if i:
            s += np.linalg.norm(pts[j] - pts[(j - 1) % n])
        for k in range(seg):
            a = 2 * np.pi * k / seg
            P.append(pts[j] + r[j] * (np.cos(a) * u + np.sin(a) * b)); UV.append((s * uscale, k / seg * 2 * np.pi * r[j]))
    for i in range(n if closed else n - 1):
        for k in range(seg):
            a, b = i * seg + k, i * seg + (k + 1) % seg
            F += [(a, b, a + seg), (b, b + seg, a + seg)]
    if not closed:
        for c, base, fl in ((0, 0, 1), (n - 1, (n - 1) * seg, 0)):
            P.append(pts[c]); UV.append((0, 0))
            q = len(P) - 1
            F += [((q, base + (k + 1) % seg, base + k) if fl else (q, base + k, base + (k + 1) % seg)) for k in range(seg)]
    scene.mesh(P, F, mat, np.array(UV))


def ribbon(scene, pts, side, width, thick, mat, closed=False, uscale=1.0):
    """Flat strap with rounded edges following a path; side = width direction per point."""
    pts, side = np.asarray(pts, float), np.asarray(side, float)
    side = np.broadcast_to(side, pts.shape).copy()
    t = np.gradient(pts, axis=0); t /= np.maximum(np.linalg.norm(t, axis=1, keepdims=True), 1e-9)
    side -= (side * t).sum(1, keepdims=True) * t; side /= np.linalg.norm(side, axis=1, keepdims=True)
    n = np.cross(t, side)
    a = np.linspace(0, 2 * np.pi, 17)[:-1]
    sx, sy = np.sign(np.cos(a)) * np.abs(np.cos(a)) ** .35 * width / 2, np.sign(np.sin(a)) * np.abs(np.sin(a)) ** .6 * thick / 2
    K, P, UV, F = len(a), [], [], []
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]
    w = np.broadcast_to(1.0, len(pts))
    for i in range(len(pts)):
        for k in range(K):
            P.append(pts[i] + side[i] * sx[k] * w[i] + n[i] * sy[k]); UV.append((s[i] * uscale, sx[k] + width / 2))
    for i in range(len(pts) - 1):
        for k in range(K):
            p, q = i * K + k, i * K + (k + 1) % K
            F += [(p, q, p + K), (q, q + K, p + K)]
    for base, fl in ((0, 1), ((len(pts) - 1) * K, 0)):
        c = len(P); P.append(pts[0] if fl else pts[-1]); UV.append((0, width / 2))
        F += [((c, base + (k + 1) % K, base + k) if fl else (c, base + k, base + (k + 1) % K)) for k in range(K)]
    scene.mesh(P, F, mat, np.array(UV))


def lathe(scene, prof, mat, seg=72, c=(0, 0, 0), vscale=1.0):
    """Surface of revolution about y. prof: (radius, height) from bottom to top."""
    P, UV, F = [], [], []
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(prof, axis=0), axis=1))]
    for i, (r, y) in enumerate(prof):
        for k in range(seg + 1):
            a = 2 * np.pi * k / seg
            P.append((c[0] + r * np.sin(a), c[1] + y, c[2] + r * np.cos(a))); UV.append((k / seg * 2 * np.pi * np.max(np.asarray(prof)[:, 0]), d[i] * vscale))
    for i in range(len(prof) - 1):
        for k in range(seg):
            a, b = i * (seg + 1) + k, i * (seg + 1) + k + 1
            F += [(a, b, a + seg + 1), (b, b + seg + 1, a + seg + 1)]
    scene.mesh(P, F, mat, np.array(UV))


def button(scene, c, n, r, mat, h=0.22, up=(0, 1, 0)):
    n = np.asarray(n, float); n /= np.linalg.norm(n)
    t = np.cross(up, n); t /= np.linalg.norm(t); b = np.cross(n, t)
    prof = [(0, h * .72), (r * .55, h * .72), (r * .68, h * .9), (r * .86, h), (r, h * .7), (r * 1.0, h * .2), (r * .9, 0)]
    P, F, K = [], [], 28
    for rr, z in prof:
        for k in range(K):
            a = 2 * np.pi * k / K
            P.append(np.asarray(c) + n * z + rr * (np.cos(a) * t + np.sin(a) * b))
    for i in range(len(prof) - 1):
        for k in range(K):
            a, d = i * K + k, i * K + (k + 1) % K
            F += [(a, a + K, d), (d, a + K, d + K)]
    scene.mesh(P, F, mat)


def noise(shape, sigma, seed=0, amp=1.0):
    r = np.random.default_rng(seed).normal(size=shape)
    g = gaussian_filter(r, sigma, mode="wrap")
    return g / max(g.std(), 1e-9) * amp


def locate(panel, uv):
    """Barycentric lookup of a pattern-space point: (triangle vertex ids, weights)."""
    a, b, c = (panel.uv[panel.tri[:, k]] for k in range(3))
    v0, v1, v2 = b - a, c - a, np.asarray(uv) - a
    d = v0[:, 0] * v1[:, 1] - v1[:, 0] * v0[:, 1]
    v = (v2[:, 0] * v1[:, 1] - v1[:, 0] * v2[:, 1]) / d
    w = (v0[:, 0] * v2[:, 1] - v2[:, 0] * v0[:, 1]) / d
    s = np.minimum(np.minimum(v, w), 1 - v - w)
    k = int(np.argmax(s))
    return panel.tri[k], np.array([1 - v[k] - w[k], v[k], w[k]])
