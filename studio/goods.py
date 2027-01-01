"""Hard goods and flat textiles: shoes, bags, flask, scarves."""
import numpy as np
from scipy.ndimage import gaussian_filter
from tailor import Garment, Panel, Scene, bez, button, lathe, loop_smooth, noise, ribbon, strip, subdivide, tube
import fabric as fb

PPC = 10

# ---------------------------------------------------------------- shoes
def curve(xs, ys, s):
    from scipy.interpolate import PchipInterpolator
    return PchipInterpolator(xs, ys)(s)

def shoe(scene, mats, L=29.0, kind="runner", at=(0, 0, 0), yaw=0.0, mirror=1, seed=0):
    """Loft a shoe: last outline -> upper sections -> collar, tongue, laces, midsole, outsole."""
    runner = kind == "runner"
    n = 120
    s = (1 - np.cos(np.linspace(0, np.pi, n))) / 2                      # heel 0 -> toe 1
    end = np.sqrt(np.clip(1 - (2 * np.clip(s, 0, .12) / .12 - 2 + 1) ** 2, 0, 1)) if False else None
    half = curve([0, .03, .10, .25, .45, .62, .78, .90, .97, 1], [0, 1.75, 2.9, 3.25, 3.25, 4.15, 4.75, 3.95, 2.1, 0], s)
    bend_ = curve([0, .3, .6, .85, 1], [0, .15, -.25, -.55, -.2], s) * mirror       # slight banana curve
    sole_t = curve([0, .08, .3, .55, .8, 1], [4.3, 3.7, 3.3, 2.7, 2.6, 3.6] if runner else [2.6, 2.3, 2.2, 1.35, 1.25, 1.6], s)
    sole_b = curve([0, .08, .55, .82, 1], [.9, .15, .1, .1, 1.5] if runner else [.25, 0, .05, .05, .9], s)
    top = curve([0, .04, .12, .24, .36, .46, .60, .74, .86, .95, 1], [9.6, 9.9, 9.0, 7.0, 8.6, 9.7, 8.0, 5.9, 4.9, 3.6, 2.3] if runner else [7.6, 7.9, 7.0, 5.9, 6.6, 7.3, 6.1, 4.6, 3.9, 2.8, 1.7], s) + sole_t * .55
    o_end = .70 if runner else .44
    op = curve([0, .03, .10, .24, .40, .47, .62, o_end, 1], [.0, 1.1, 2.3, 2.75, 2.4, 1.75, 1.45, 0, 0] if runner else [.0, 1.1, 2.3, 2.7, 2.1, 1.3, .6, 0, 0][:9], s) if runner else curve([0, .03, .10, .24, .36, o_end, 1], [0, 1.1, 2.3, 2.7, 2.2, 0, 0], s)
    x = (s - .5) * L
    K = 40
    e1, e2 = (.62, .80) if runner else (.58, .74)
    up = {}
    rs = np.random.default_rng(seed)
    for side in (1, -1):
        P, UV = np.zeros((n, K, 3)), np.zeros((n, K, 2))
        for i in range(n):
            b, H, y0 = half[i] * (1.0 if side == mirror else .93), max(top[i] - sole_t[i] + .5, .3), sole_t[i] - .5
            z_open = min(op[i], b * .92)
            th_max = np.pi / 2 if z_open <= 1e-3 else np.arccos(np.clip((z_open / max(b, 1e-3)) ** (1 / e1), 0, 1))
            th = np.linspace(0, th_max, K)
            z, y = b * np.cos(th) ** e1, y0 + H * np.sin(th) ** e2 / (np.sin(th_max) ** e2 if z_open > 1e-3 else 1)
            bulge = .28 * np.sin(th / max(th_max, 1e-3) * np.pi)
            P[i] = np.c_[np.full(K, x[i]), y, side * (z + bulge * (b > 1)) + bend_[i]]
            a = np.r_[0, np.cumsum(np.hypot(np.diff(z), np.diff(y)))]
            UV[i] = np.c_[np.full(K, s[i] * L), a]
        up[side] = (P, UV)
    def grid(P, UV, flip, mat):
        a, b = P.shape[:2]
        idx = np.arange(a * b).reshape(a, b)
        q = np.stack([idx[:-1, :-1], idx[1:, :-1], idx[:-1, 1:], idx[1:, 1:]], -1).reshape(-1, 4)
        F = np.r_[q[:, [0, 1, 2]], q[:, [1, 3, 2]]]
        scene.mesh(P.reshape(-1, 3), F[:, ::-1] if flip else F, mat, UV.reshape(-1, 2))
    first = len(scene.P)
    for side in (1, -1):
        P, UV = up[side]
        grid(P, UV, side < 0, mats["upper" if side == mirror else "upper_in"])
        # lining: inner surface for the foot opening
        sel = op > 1e-3
        Q = P[sel].copy(); c = np.array([0, 0, 0])
        Q[..., 2] = bend_[sel][:, None] + (Q[..., 2] - bend_[sel][:, None]) * .88; Q[..., 1] -= .25
        if sel.sum() > 3: grid(Q, UV[sel], side > 0, mats["lining"])
    # padded collar roll around the opening
    sel = np.where(op > 1e-3)[0]
    rail = np.r_[up[1][0][sel, -1], up[-1][0][sel[::-1], -1]]
    col_end = .44 if runner else 1
    rr = np.where((rail[:, 0] / L + .5) < col_end, .42 if runner else .2, .16)
    rr = gaussian_filter(rr, 2, mode="wrap")
    tube(scene, loop_smooth(rail, 2), rr, mats["collar"], seg=12, closed=True)
    if runner:
        # tongue
        st = np.linspace(.36, .71, 26); cx = (st - .5) * L
        ty = curve([.30, .36, .46, .60, .74], [12.6, 11.9, 10.3, 8.5, 6.2], st) + .9
        P, UV = np.zeros((26, 15, 3)), np.zeros((26, 15, 2))
        for i in range(26):
            w = np.interp(st[i], [.36, .42, .7], [2.5, 2.35, 1.7]); u = np.linspace(-1, 1, 15)
            P[i] = np.c_[np.full(15, cx[i] - (1.2 if i == 0 else 0)), ty[i] - .75 * u ** 2, u * w]; UV[i] = np.c_[np.full(15, st[i] * L), u * w + 3]
        grid(P, UV, True, mats["tongue"]); Q = P.copy(); Q[..., 1] -= .7; grid(Q, UV, False, mats["tongue"])
        tube(scene, P[0], .38, mats["tongue"], seg=8)
        # laces with eyelets
        ls = np.linspace(.455, .665, 6)
        pts = []
        for k, q in enumerate(ls):
            i = int(np.argmin(np.abs(s - q)))
            a, b = up[1][0][i, -4] + [0, .22, 0], up[-1][0][i, -4] + [0, .22, 0]
            pts.append((a, b))
            for e in (a, b): button(scene, e - np.array([0, .12, 0]), (0, 1, np.sign(e[2]) * .5), .34, mats["eyelet"], h=.12, up=(1, 0, 0))
        for k in range(5):
            for a, b in ((pts[k][0], pts[k + 1][1]), (pts[k][1], pts[k + 1][0])):
                u = np.linspace(0, 1, 12)[:, None]; m = a * (1 - u) + b * u; m[:, 1] += np.sin(u[:, 0] * np.pi) * (.62 if a[2] > 0 else .42)
                ribbon(scene, m, (1, .25, 0), .62, .2, mats["lace"])
        a, b = pts[-1]; u = np.linspace(0, 1, 12)[:, None]; m = a * (1 - u) + b * u; m[:, 1] += np.sin(u[:, 0] * np.pi) * .5; ribbon(scene, m, (1, .25, 0), .62, .2, mats["lace"])
        a, b = pts[0]
        for sg, e in ((1, a), (-1, b)):   # bow
            c0 = (a + b) / 2 + [-.2, .85, 0]
            loop = bez(c0, c0 + [-1.5, 1.6, sg * 2.0], c0 + [.9, -.2, sg * 4.6], c0 + [.2, .1, sg * .3], 26); ribbon(scene, loop, (1, .2, 0), .55, .18, mats["lace"])
            tail = bez(c0, c0 + [.5, .5, sg * 1.5], c0 + [1.4, -1.2, sg * 2.9], n=18); ribbon(scene, tail, (1, .2, 0), .5, .18, mats["lace"])
        # heel pull tab
        h = up[1][0][1, -1]; m = bez(h + [0, -2.6, 0], h + [-1.6, .6, 0], h + [.3, 1.0, 0], h + [.9, -.6, 0], 20); m[:, 2] = 0; ribbon(scene, m, (0, 0, 1), 1.5, .2, mats["tab"])
    else:
        # apron seam and penny strap
        i0, i1 = np.searchsorted(s, .46), np.searchsorted(s, .91)
        ap = []
        for side, rngi in ((1, range(i0, i1)), (-1, range(i1 - 1, i0 - 1, -1))):
            for i in rngi:
                f = np.clip((s[i] - .80) / .11, 0, 1); k = int(np.interp(f * f, [0, 1], [K * .60, K - 2])); ap.append(up[side][0][i, k] + [0, .05, 0])
        tube(scene, loop_smooth(np.array(ap), 3)[2:-2], .17, mats["collar"], seg=8)
        st = []
        i = np.searchsorted(s, .50)
        st = np.r_[up[1][0][i, 8:], up[-1][0][i, 8:][::-1]] + [0, .16, 0]
        ribbon(scene, loop_smooth(st, 1)[1:-1], (1, .3, 0), 2.5, .26, mats["collar"])
    # soles
    def outline(extra):
        b = half + extra * np.clip(np.sqrt(np.clip(half, 0, 1)), 0, 1)
        ends = extra * .8
        X = x + np.where(s < .5, -1, 1) * ends * np.clip(1 - half / 2.2, 0, 1)
        return X, b
    def ring(extra, y):
        X, b = outline(extra)
        return np.r_[np.c_[X, y, b * (1 if mirror > 0 else .93) + bend_], np.c_[X, y, -b * (.93 if mirror > 0 else 1) + bend_][::-1]]
    def wall(prof, mat):
        R = np.array([ring(e, sole_b + (sole_t - sole_b) * v) for e, v in prof]); m, q = R.shape[:2]
        per = np.r_[0, np.cumsum(np.linalg.norm(np.diff(R[0], axis=0), axis=1))]
        UV = np.stack([np.tile(per, (m, 1)), np.tile(np.array([v for _, v in prof])[:, None] * 3.4, (1, q))], -1)
        grid(np.concatenate([R, R[:, :1]], 1).transpose(1, 0, 2), np.concatenate([UV, UV[:, :1]], 1).transpose(1, 0, 2), False, mat)
        for r, fl in ((R[0], True), (R[-1], False)):
            a, b = r[:n], r[n:][::-1]; P = np.stack([a, b], 1); grid(P, np.zeros((n, 2, 2)), not fl, mat)
    if runner:
        wall([(.05, .22), (.55, .24), (.78, .34), (.62, .50), (.84, .66), (.74, .84), (.45, .98), (.1, 1.0)], mats["mid"])
        wall([(.3, -.02), (.62, .02), (.70, .14), (.66, .26), (.3, .27)], mats["out"])
    else:
        wall([(.1, .55), (.42, .56), (.46, .78), (.40, .97), (.1, 1.0)], mats["mid"]); wall([(.1, 0), (.34, .02), (.38, .3), (.36, .55), (.1, .56)], mats["out"])
    # place this shoe in the scene
    a = np.radians(yaw); R = np.array([[np.cos(a), 0, np.sin(a)], [0, 1, 0], [-np.sin(a), 0, np.cos(a)]])
    for k in range(first, len(scene.P)):
        scene.P[k] = scene.P[k] @ R.T + np.asarray(at); scene.N[k] = scene.N[k] @ R.T

def upper_tex(L, base, paint, H=16):
    X, Y = np.meshgrid((np.arange(int((L + 1) * 20)) + .5) / 20, (np.arange(H * 20) + .5) / 20)
    t = fb.plain(X, Y, base, seed=4, slub=.02, mottle=.02); return paint(t, X / L, Y)

# ---------------------------------------------------------------- bags
def pillow(w, h, depth, scene, mat, tex_ppc=PPC, top_open=True, sag=.5, seed=0):
    """Soft bag body. Returns z(x,y) for mounting straps and hardware."""
    nx, ny = 70, 70
    u, v = np.meshgrid(np.linspace(-1, 1, nx), np.linspace(0, 1, ny))
    nz = noise((ny, nx), 9, seed)
    def prof(u, v):
        return depth / 2 * np.clip(1 - np.abs(u) ** 3.2, 0, 1) ** .55 * np.clip(np.sin(np.clip(v * .93 + .07, 0, 1) * np.pi) ** .5 * .55 + (1 - v) ** .5 * .6, 0, 1.1)
    for sgn in (1, -1):
        z = prof(u, v) * np.clip((v * h) / 2.2, 0, 1) ** .5
        x = u * w / 2 * (1 - .05 * np.sin(np.pi * v)) ; y = v * h + .7 * sag * (np.abs(u) ** 2) * v
        zz = sgn * (z + nz * .18 * np.clip(z, 0, 1)) 
        P = np.c_[x.ravel(), y.ravel(), zz.ravel()]; UV = np.c_[((x if sgn > 0 else -x) + w / 2 + 1).ravel(), (h + 1 - v * h).ravel()]
        idx = np.arange(nx * ny).reshape(ny, nx); q = np.stack([idx[:-1, :-1], idx[:-1, 1:], idx[1:, :-1], idx[1:, 1:]], -1).reshape(-1, 4)
        F = np.r_[q[:, [0, 1, 2]], q[:, [1, 3, 2]]]; scene.mesh(P, F if sgn > 0 else F[:, ::-1], mat if sgn > 0 or not isinstance(mat, tuple) else mat[1], UV)
    def at(x, y, sgn=1):
        uu, vv = 2 * x / w, y / h; return np.array([x, y + .7 * sag * uu ** 2 * vv, sgn * prof(uu, vv) * min(1, (y / 2.2)) ** .5])
    return at

# ---------------------------------------------------------------- hanging textiles
def hang(w, l, gather=.5, h=1.5, front=.56, waves=5, rod=1.3, seed=3, tilt=0, **kw):
    """A cloth w x l folded over a rod, gathered into soft pleats."""
    p = Panel("cloth", [("a", [(-w / 2, -l / 2), (w / 2, -l / 2)]), ("b", [(w / 2, -l / 2), (w / 2, l / 2)]), ("c", [(w / 2, l / 2), (-w / 2, l / 2)]), ("d", [(-w / 2, l / 2), (-w / 2, -l / 2)])], h)
    g = Garment(); off = l * (front - .5)
    def place(uv):
        s = uv[:, 1] - off; a = np.abs(s); arc = np.pi / 2 * (rod + .5)
        ang = np.clip(a / (rod + .5), 0, np.pi / 2); y = np.where(a < arc, (rod + .5) * np.cos(ang), -(a - arc)); z = -np.sign(s) * (rod + .5) * np.sin(ang)
        amp = np.clip(a / 14, .25, 1) * 1.9
        return np.c_[uv[:, 0] * gather, y, z * 1.25 + amp * np.sin(uv[:, 0] / w * 2 * np.pi * waves + .6) - np.sign(s) * np.clip(a / 20, 0, 1) * 1.6]
    gl = g.add(p, place); g.cone((-w, 0, 0), rod, (w, 0, 0), rod)
    for i in range(len(p.uv)):
        if abs(p.uv[i, 1] - off) < h: g.pins.append((gl[i], *g.pos[gl[i]], .3, 7))
    args = dict(bend=4e-5, friction=.5, pressure=0, wind=90, margin=.3, frames=300); args.update(kw)
    g.x = g.smooth(g.drape(seed=seed, **args), 2); g.p, g.gl = p, gl
    return g
