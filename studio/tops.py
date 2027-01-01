"""Panjabi, kurti, tee, hoodie and jacket builder: one cutter, many garments."""
import numpy as np
from scipy.spatial import cKDTree

from tailor import bez as _b  # noqa: F401

from tailor import Garment, Panel, Scene, bez, button, lathe, loop_smooth, resample, ribbon, strip, subdivide, tube, locate

PPC = 10


def cut_top(c):
    """Return front/back segment lists from a dict of measurements."""
    nw, sw, sd = c["neck_w"], c["shoulder_w"], c["shoulder_drop"]
    th = np.radians(c["arm_angle"])
    d, q = np.array([np.cos(th), -np.sin(th)]), np.array([-np.sin(th), -np.cos(th)])
    N, S = np.array([nw, 0.0]), np.array([sw, -sd])
    out = S + d * c["sleeve"]
    inn = out + q * c["cuff_w"]
    U = np.array([c["chest_w"], -c["armhole"]])
    L = c["length"]
    hemw, wa = c["hem_w"], c.get("waist_w", (c["chest_w"] + c["hem_w"]) / 2)
    slit = c.get("slit", 0)
    st = np.array([np.interp(L - slit, [0, L], [0, 1]), -(L - slit)])
    side_full = bez(U, (wa, -(c["armhole"] + (L - c["armhole"]) * .35)), (wa + (hemw - wa) * .45, -(c["armhole"] + (L - c["armhole"]) * .62)), (hemw, -L), 80)
    k = np.searchsorted(-side_full[:, 1], L - slit) if slit else len(side_full) - 1
    side, slitl = side_full[: k + 1], side_full[k:]
    sh = bez(N, (N + S) / 2 + np.array([.4, .5]), S, n=14)
    over = bez(S, S + d * c["sleeve"] * .3 + np.array([1.3, .6]), S + d * c["sleeve"] * .6, out, 40)
    under = bez(inn, inn + (U - inn) * .5 + np.array([.4, .6]), U + (inn - U) * .12 + np.array([.3, .3]), U, 40)

    def half(neck_d, sgn, hem_c):
        neck = bez((0, -neck_d), (nw * .62, -neck_d), (nw * .98, -neck_d * .52), N, 24) if not c.get("vneck") or sgn < 0 else np.array([(0, -neck_d), (nw * .5, -neck_d * .44), N])
        segs = [("neckR", neck), ("shR", sh), ("overR", over), ("cuffR", np.array([out, inn])), ("underR", under), ("sideR", side)]
        if slit:
            segs.append(("slitR", slitl))
        if c.get("legs"):      # one-piece: trouser legs grow straight out of the bodice
            ox, ix, ly, cy = c["legs"]
            segs[-1] = ("sideR", np.r_[side_full, bez(side_full[-1], (hemw + .8, -(L + ly) / 2), (ox, -ly), n=30)[1:]])
            segs += [("legR", np.array([(ox, -ly), (ix, -ly)])), ("inR", bez((ix, -ly), (ix * .55, -cy - 3.5), (0, -cy), n=24))]
            m = [(nm[:-1] + "L", (ln * [-1, 1])[::-1]) for nm, ln in segs[::-1]]
            return segs + m
        segs.append(("hemR", bez(side_full[-1], (hemw * .5, -L - hem_c), (0, -L - hem_c), n=30)))
        m = [(nm[:-1] + "L", (ln * [-1, 1])[::-1]) for nm, ln in segs[::-1]]
        return segs + m

    return half(c["neck_f"], 1, c.get("hem_curve", 0)), half(c["neck_b"], -1, c.get("hem_curve", 0))


def body(g, c):
    """Invisible body, sized from the garment so there is always some ease."""
    k = c.get("body", 1.0)
    ak = c.get("arm_r", .86)
    def way(deg):
        th = np.radians(deg)
        return np.array([np.cos(th), -np.sin(th), 0.02])
    d, d1 = way(c["arm_angle"]), way(c.get("pose", 62))
    sx = c["shoulder_w"] - 3.3 * k
    ease = c.get("ease", .74)
    g.cone((0, -8, -1.2), 5.6 * k, (0, 9, .6), 5.2 * k)
    for s in (-1, 1):
        g.cone((s * 5.5, -5.4, -1.2), 4.6 * k, (s * (sx - 1.0), -c["shoulder_drop"] - 4.9 * k, -.8), 4.6 * k)
        a = np.array([s * sx, -c["shoulder_drop"] - 5.0 * k, -.6])
        dd, de = d * [s, 1, 1], d1 * [s, 1, 1]
        g.cone(a, 4.6 * k, a + dd * 29, 4.1 * ak, a, a + de * 29)
        g.cone(a + dd * 29, 4.1 * ak, a + dd * 58, 2.9 * ak, a + de * 29, a + de * 58)
    W = c["chest_w"]
    g.ell((0, -25, 0), (W * ease, 25, c.get("depth", 11.5)))
    if c.get("bust"):
        for s in (-1, 1):
            g.ell((s * 6.8, -26.5, 6.3), (6.2, 6.6, 5.6))
    wy = c["armhole"] + 20
    g.ell((0, -wy, 0), (min(c.get("waist_w", 99), W) * ease * .94, 20, c.get("depth", 11.5) * .9))
    if c.get("legs"):      # hips stop above the crotch so the legs stay open
        g.ell((0, -c["legs"][3] + 9, -.4), (W * ease, 8.5, c.get("depth", 11.5)))
    else:
        g.ell((0, -wy - 26, -.4), (max(W * ease, c.get("hip_r", 0)), 20, c.get("depth", 11.5)))
    if c.get("legs"):
        ox, ix, ly, cy = c["legs"]
        for s in (-1, 1):
            g.cone((s * 8.4, -cy + 7, 0), 7.0, (s * (ox + ix) / 2, -ly - 4, 0), 4.9)
    if c["length"] > 85:
        for s in (-1, 1):
            g.cone((s * 8.5, -wy - 32, 0), 8.2, (s * 8.8, -140, 0), 6.0)


def build_top(c, h=1.5, seed=3, **kw):
    fs, bs = cut_top(c)
    F, B = Panel("front", fs, h), Panel("back", bs, h)
    g = Garment()

    sewn = np.concatenate([resample(F.bnd[F.seg(a + b)], 120) for a in ("sh", "over", "under", "side") for b in "RL"])

    def place(sgn):
        def f(uv):
            # depth grows away from the seams only, so open edges start in front of / behind the body
            d, _ = cKDTree(sewn).query(uv)
            return np.c_[uv, sgn * 13 * np.sqrt(np.clip(d / 14, 0, 1)) + sgn * .05]
        return f

    gf = g.add(F, place(1))
    merge = {}
    for nm in ("sh", "over", "under", "side") + (("in",) if c.get("legs") else ()):
        for s in "RL":
            for i, j in zip(F.seg(nm + s), B.seg(nm + s)):
                merge[j] = gf[i]
    if not c.get("slit"):
        merge.pop(None, None)
    gb = g.add(B, place(-1), merge, flip=True)
    nb = len(F.bnd)
    t = cKDTree(B.uv[len(B.bnd):])
    dd, j = t.query(F.uv[nb:])
    for i in range(nb, len(F.uv)):
        if dd[i - nb] < h and abs(F.uv[i, 0]) < c["chest_w"]:
            g.lay.append((gf[i], gb[len(B.bnd) + j[i - nb]], .7))
    body(g, c)
    # keep the neckline centred on the (invisible) neck
    for i in F.seg("neckR") + F.seg("neckL"):
        g.pins.append((gf[i], *g.pos[gf[i]], .02, 1))
    if c.get("clip"):
        for s in "RL":
            for i in F.seg("sh" + s):
                g.pins.append((gf[i], *g.pos[gf[i]], .06, 3))
    if c.get("hood"):
        add_hood(g, F, B, gf, gb, c, h)
    th = np.radians(c["arm_angle"])

    def elastic(p, m):
        for zone in c.get("elastic", []):
            kind, size, s = zone
            if kind == "hem" and m[1] < -c["length"] + size:
                return (1, 0), s
            if kind == "leg" and m[1] < -c["legs"][2] + size:
                return (1, 0), s
            if kind == "cuff":
                sd = np.sign(m[0]) or 1
                S = np.array([sd * c["shoulder_w"], -c["shoulder_drop"]])
                d = np.array([sd * np.cos(th), -np.sin(th)])
                if (m - S) @ d > c["sleeve"] - size and abs(m[0]) > c["chest_w"] * .8:
                    return (-d[1], d[0]), s
        return None

    x = g.drape(elastic=elastic if c.get("elastic") else None, seed=seed, **kw)
    g.x = g.smooth(x, c.get("smooth", 2))
    g.F, g.B, g.gf, g.gb, g.c = F, B, gf, gb, c
    return g


def add_hood(g, F, B, gf, gb, c, h):
    """Two mirrored hood halves, sewn along the crown and eased into the neckline."""
    H = c["hood"]
    front = {s: [gf[i] for i in F.seg("neck" + s)] for s in "RL"}
    back = {s: [gb[i] for i in B.seg("neck" + s)] for s in "RL"}
    ring = {"R": front["R"] + back["R"][::-1][1:], "L": front["L"][::-1] + back["L"][1:]}
    n = len(ring["R"]) - 1
    bottom = bez((9.5, 0), (2, -2.5), (-9, 1.5), n=40)
    crown = np.r_[bez((11.5, H), (6, H + 4.5), (-9, H + 4.5), (-14, H * .68), 40), bez((-14, H * .68), (-16.5, H * .3), (-9, 1.5), n=30)[1:]]
    face = bez((9.5, 0), (13.5, H * .45), (11.5, H), n=30)
    segs = [("face", face), ("crown", crown), ("bottom", bottom[::-1], n)]
    g.hood = {}
    prev = None
    for s, sx in (("R", 1), ("L", -1)):
        p = Panel("hood" + s, segs, h)
        m = {i: ring[s][n - k] for k, i in enumerate(p.seg("bottom"))}
        if prev is not None:
            cr = p.seg("crown")
            for i, j in zip(cr[:-1], prev[0].seg("crown")[:-1]):
                m.setdefault(i, prev[1][j])

        def place(uv, sx=sx):
            d, _ = cKDTree(resample(crown, 200)).query(uv)
            return np.c_[sx * (1.0 + 8.5 * np.sqrt(np.clip(d / 12, 0, 1))), uv[:, 1] + 1.5, uv[:, 0]]
        gl = g.add(p, place, m, flip=(s == "R"))
        g.hood[s] = (p, gl)
        for i in p.seg("crown"):
            g.pins.append((gl[i], 0, p.uv[i, 1] - 1.0, 0, .03, 1))
            if p.uv[i, 1] > H - 1:
                g.pins.append((gl[i], 0, p.uv[i, 1] + .5, 0, .03, 2))
        prev = prev or (p, gl)
    g.ell((0, 17, -.5), (7.6, 14.5, 9.8))


def tex_frame(p, pad=2):
    lo, hi = p.uv.min(0) - pad, p.uv.max(0) + pad
    w, h = ((hi - lo) * PPC).astype(int)
    X, Y = np.meshgrid(lo[0] + (np.arange(w) + .5) / PPC, hi[1] - (np.arange(h) + .5) / PPC)
    return lo, hi, X, Y


def finish(g, paint, scene, mats=None, times=1, displace=None, hem_r=.16, **mk):
    """Paint both panels, tessellate, add to the scene. paint(panel_name, X, Y)->(H,W,4)."""
    nrm = g.normals(g.x)
    g.mat = {}
    for p, gl in zip(g.panels, g.glob):
        lo, hi, X, Y = tex_frame(p)
        t = paint(p.name, X, Y)
        m = scene.material(tex=t, ppc=PPC, **mk)
        g.mat[p.name] = m
        P, N, UV = g.x[gl], nrm[gl], np.c_[p.uv[:, 0] - lo[0], hi[1] - p.uv[:, 1]]
        f = p.tri[:, ::-1] if p.flip else p.tri
        P, N, UV, f = subdivide(P, N, UV, f, times)
        if displace is not None:
            P = P + N * displace(p.name, UV[:, 0] + lo[0], hi[1] - UV[:, 1])[:, None]
            scene.mesh(P, f, m, UV)
        else:
            scene.mesh(P, f, m, UV, N)
    return nrm


def neck_loop(g, n=150):
    """Closed neckline loop (front centre -> right -> back -> left), resampled and smoothed."""
    F, B = g.F, g.B
    ids = [g.gf[i] for i in F.seg("neckR")] + [g.gb[i] for i in B.seg("neckR")[::-1]][1:] + [g.gb[i] for i in B.seg("neckL")[::-1]][1:] + [g.gf[i] for i in F.seg("neckL")][1:-1]
    q = loop_smooth(g.x[ids], 3)
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(np.r_[q, q[:1]], axis=0), axis=1))]
    s = np.linspace(0, d[-1], n, endpoint=False)
    Q = np.r_[q, q[:1]]
    return loop_smooth(np.c_[[np.interp(s, d, Q[:, k]) for k in range(3)]].T, 4)


def collar_dirs(q, lift, lean):
    """Outward and upward directions around a neckline."""
    c = q.mean(0)
    o = q - c
    o[:, 1] = 0
    o /= np.linalg.norm(o, axis=1, keepdims=True)
    up = np.array([0, 1.0, 0])
    d = up * lift - o * lean
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    n = o - (o * d).sum(1, keepdims=True) * d
    return d, n / np.linalg.norm(n, axis=1, keepdims=True)


def rib_collar(g, scene, mat, width=2.0, lift=.55, lean=.85, thick=.34, tuck=.45, out=.1):
    q = neck_loop(g)
    d, n = collar_dirs(q, lift, lean)
    strip(scene, q - d * tuck + n * out, d, width + tuck, n, mat, thick=thick)


def band_collar(g, scene, mat, height=3.4, gap=.55, thick=.34, tuck=.5, lean=.16):
    """Mandarin collar: stands up round the neck and opens at centre front."""
    q = neck_loop(g, 220)
    k = int(np.argmax(q[:, 2] - np.abs(q[:, 0]) * 2))
    q = np.roll(q, -k, 0)
    d, n = collar_dirs(q, 1, lean)
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(np.r_[q, q[:1]], axis=0), axis=1))]
    keep = (s[:-1] > gap) & (s[:-1] < s[-1] - gap)
    e = np.minimum(s[:-1], s[-1] - s[:-1])[keep] - gap
    w = height * np.sqrt(np.clip(1 - (1 - np.clip(e / 1.5, 0, 1)) ** 2, .05, 1))
    strip(scene, (q - d * tuck + n * .08)[keep], d[keep], w + tuck, n[keep], mat, thick=thick, closed=False)
    return q


def seg_tube(g, scene, panel, gl, names, r, mat):
    for nm in names:
        ids = [gl[i] for i in panel.seg(nm)]
        tube(scene, g.x[ids], r, mat, seg=8)


def cut_trousers(c, h):
    """Front and back trouser panels (each already joined at the centre seam)."""
    w, hip, rise, L, sp, a = c["waist"], c["hip"], c["rise"], c["length"], c["spread"], c["ankle"]
    def segs(r):
        out = bez((w, 0), (hip + 1.5, -rise * .6), (hip + .5, -rise * 1.25), (sp + a, -L), 60)
        inn = bez((sp - a, -L), (sp - a * 1.3, -L * .62), (2.6, -rise - 7), (0, -rise), 60)
        R = [("waistR", np.array([(0, 0), (w, 0)])), ("outR", out), ("hemR", np.array([(sp + a, -L), (sp - a, -L)])), ("inR", inn)]
        return R + [(nm[:-1] + "L", (ln * [-1, 1])[::-1]) for nm, ln in R[::-1]]
    F, B = Panel("front", segs(rise), h), Panel("back", segs(rise), h)
    g = Garment()
    def place(s):
        def f(uv):
            d, _ = cKDTree(F.bnd).query(uv)
            return np.c_[uv, s * 9.5 * np.sqrt(np.clip(d / 11, 0, 1)) + s * .05]
        return f
    gf = g.add(F, place(1))
    m = {}
    for nm in ("out", "in"):
        for s in "RL":
            for i, j in zip(F.seg(nm + s), B.seg(nm + s)):
                m[j] = gf[i]
    gb = g.add(B, place(-1), m, flip=True)
    k = c.get("body", 1)
    g.ell((0, -rise * .55, 0), (w * .80, rise * .62, 10.8 * k))
    for s in (-1, 1):
        g.cone((s * 8.8 * k, -rise * .9, 0), 8.6 * k, (s * sp * .8, -L * .56, .6), 6.2 * k)
        g.cone((s * sp * .8, -L * .56, .6), 6.2 * k, (s * sp, -L - 2, -.6), 3.9 * k)
    for s in "RL":
        for P, gl in ((F, gf), (B, gb)):
            for i in P.seg("waist" + s):
                g.pins.append((gl[i], *g.pos[gl[i]], .25, 2))
    wz, cz = c.get("waist_rib", 4.5), c.get("cuff_rib", 5)
    def elastic(p, q):
        if q[1] > -wz:
            return (1, 0), c.get("waist_s", .80)
        if q[1] < -L + cz:
            return (1, 0), c.get("cuff_s", .62)
        return None
    return g, F, B, gf, gb, elastic


def build_trousers(c, h=1.5, seed=3, **kw):
    g, F, B, gf, gb, el = cut_trousers(c, h)
    x = g.drape(elastic=el, seed=seed, **kw)
    g.x = g.smooth(x, 2)
    g.F, g.B, g.gf, g.gb, g.c = F, B, gf, gb, c
    return g


def on_surface(g, panel, gl, uv, nrm):
    t, w = locate(panel, uv)
    return (g.x[gl[t]] * w[:, None]).sum(0), (nrm[gl[t]] * w[:, None]).sum(0)
