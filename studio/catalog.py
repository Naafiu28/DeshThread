"""Every product in both stores. Each function returns (Scene, view height cm, centre y)."""
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import fabric as fb
from goods import *
from scipy.spatial import cKDTree
from tailor import *
from tops import *

GF = str(HERE / "fonts") + "/"   # only the letters that are printed or embroidered
L = fb.lin
MEN = dict(neck_w=8.6, neck_f=9.0, neck_b=2.0, shoulder_w=24, shoulder_drop=5.5, arm_angle=36, pose=66, sleeve=58, cuff_w=13, chest_w=28.5,
           armhole=27, length=104, hem_w=33, waist_w=28.5, slit=30, ease=.64, hem_curve=.6, body=.94, arm_r=.72)
HEMS = ["cuffR", "cuffL", "hemR", "hemL"]
SLITS = HEMS + ["slitR", "slitL"]

def cloth_mat(s, col, **k):
    X, Y = np.meshgrid(np.arange(0, 95, .1), np.arange(0, 9, .1))
    return s.material(tex=fb.plain(X, Y, col, 3), ppc=10, **{**dict(sheen=.05, bump=1.0), **k})

def rib_tex(col, w=95, h=9, pitch=.42, depth=.07):
    X, Y = np.meshgrid(np.arange(0, w, .05), np.arange(0, h, .05)); t = fb.plain(X, Y, col, 3)
    r = .5 + .5 * np.cos(2 * np.pi * X / pitch); t[..., :3] *= (.74 + .26 * r)[..., None]; t[..., 3] += r * depth
    return t

def ribzone(t, on, across, pitch=.46, depth=.07):
    r = .5 + .5 * np.cos(2 * np.pi * across / pitch); t[..., :3][on] *= (.74 + .26 * r)[on][:, None]; t[..., 3][on] += (r * depth)[on]
    return t

def sleeve_axes(c, X, Y):
    """Along-sleeve and across-sleeve coordinates."""
    th = np.radians(c["arm_angle"]); sg = np.sign(X) + (X == 0); dx, dy = np.abs(X) - c["shoulder_w"], Y + c["shoulder_drop"]
    a, b = dx * np.cos(th) - dy * np.sin(th), -dx * np.sin(th) - dy * np.cos(th)
    return np.where((b > -2) & (b < c["cuff_w"] + 2.5 + np.clip(c["sleeve"] - a, 0, 99) * .5), a, -99.), b

def text_mask(txt, font, size, X, Y, cx, cy, width, axes=None, mirror=False):
    f = ImageFont.truetype(font, size)
    if axes: f.set_variation_by_axes([dict(Weight=axes[1], Width=axes[0]).get(a['name'].decode() if isinstance(a['name'], bytes) else a['name'], a['default']) for a in f.get_variation_axes()])
    b = f.getbbox(txt); im = Image.new("L", (b[2] - b[0] + 20, b[3] - b[1] + 20)); ImageDraw.Draw(im).text((10 - b[0], 10 - b[1]), txt, font=f, fill=255)
    a = np.asarray(im) / 255.; k = width / im.width; u = ((X - cx) * (-1 if mirror else 1) / k + im.width / 2).astype(int); v = ((cy - Y) / k + im.height / 2).astype(int)
    ok = (u >= 0) & (v >= 0) & (u < im.width) & (v < im.height); o = np.zeros(X.shape); o[ok] = a[v[ok], u[ok]]
    return o

def placket(t, X, Y, n, top, depth, w=1.7, stitch=None):
    if n != "front": return t
    pl = (Y > -depth) & (Y < top)
    t[..., 3] += np.where((np.abs(X) < w) & pl, .10, 0)
    t = fb.line(t, np.where(pl, np.abs(X) - w, 9), .10); t = fb.line(t, np.where(np.abs(X) < w, Y + depth, 9), .10)
    return fb.stitch(t, np.where(pl, np.abs(X) - w + .28, 9), Y, stitch)

def panjabi(base, button_col, paint_extra, metal=True, c=None, seed=3, trim=None, sheen=.05, stitchc=None, exposure=1.0, rim=1.0, spec=0.0):
    c = {**MEN, **(c or {})}; g = build_top(c, h=1.5, bend=8e-5, friction=.1, pressure=150, seed=seed); base = L(base)
    def paint(n, X, Y):
        t = fb.plain(X, Y, base, seed=5 if n == "front" else 9); a, b = sleeve_axes(c, X, Y)
        t = paint_extra(t, n, X, Y, a, b, c); t = placket(t, X, Y, n, 0, 41, stitch=stitchc)
        t = fb.stitch(t, np.where(np.abs(X) < 34, Y + c["length"] - 2.0, 9), X, stitchc); return fb.stitch(t, np.where(np.abs(X) > 28, a - c["sleeve"] + 2, 9), b, stitchc)
    s = Scene(exposure=exposure, rim=rim); nrm = finish(g, paint, s, sheen=sheen, bump=1.0, spec=spec, rough=.55)
    m = cloth_mat(s, L(trim) if trim else base, sheen=sheen, spec=spec); band_collar(g, s, m)
    for p, gl in ((g.F, g.gf), (g.B, g.gb)): seg_tube(g, s, p, gl, SLITS, .17, m)
    bt = s.material(color=L(button_col), rough=.3, spec=.05, metal=1 if metal else 0)
    for y in (-12.5, -19.5, -26.5, -33.5):
        p, n = on_surface(g, g.F, g.gf, (0, y), nrm); button(s, p + n * .12, n, .62, bt)
    return s, 126, -52

def dt1():
    def x(t, n, X, Y, a, b, c):   # tonal satin pinstripe panel beside the placket
        if n != "front": return t
        on = (np.abs(X) > 2.0) & (np.abs(X) < 3.6) & (np.abs(X) % .55 < .16) & (Y > -42.5); t[..., :3][on] = L("#a98443") * .7
        return t
    return panjabi("#1b1c21", "#c39a4e", x, seed=5, sheen=.09, exposure=1.0, rim=1.35)

def dt2():
    gold = L("#a97f36")
    def x(t, n, X, Y, a, b, c):
        on = fb.stamp(X, Y, fb.motif("tesri"), .3, 8, 7, x0=4) & (np.abs(X) > 3.4) & (Y < -9) & (Y > -96) & (np.abs(X) < 27); t = fb.inlay(t, on, gold, Y)
        y0 = -c["length"] + 4.6; on = fb.stamp(X, Y, fb.motif("border"), .3, 2.4, 2.4, brick=False, y0=y0 - 1.2) & (np.abs(Y - y0) < 1.2) & (np.abs(X) < 34); t = fb.inlay(t, on, gold, Y)
        on = fb.stamp(b, -a, fb.motif("border"), .3, 2.4, 2.4, brick=False, y0=-c["sleeve"] + 3.4) & (np.abs(a - c["sleeve"] + 4.6) < 1.2) & (np.abs(X) > 28); t = fb.inlay(t, on, gold, Y)
        if n == "front": on = fb.stamp(X, Y, fb.motif("buti"), .2, 1.4, 2.4, brick=False, x0=.0) & (np.abs(X) > 1.95) & (np.abs(X) < 3.4) & (Y > -43); t = fb.inlay(t, on, gold, Y)
        return t
    return panjabi("#f1ece0", "#b08a45", x, exposure=1.0)

def hoodie(col, c=None, cord="#e9e4d8", seed=3, exposure=1.0, logo=None, rim=1.15):
    c = {**dict(neck_w=10.5, neck_f=8.5, neck_b=2.2, shoulder_w=27, shoulder_drop=6.5, arm_angle=38, pose=68, sleeve=57, cuff_w=13, chest_w=31, armhole=28, length=70, hem_w=29.5, waist_w=31,
                ease=.60, body=.9, arm_r=.66, hood=32, elastic=[("hem", 6, .80), ("cuff", 7, .66)]), **(c or {})}
    g = build_top(c, h=1.5, bend=3e-5, friction=.08, pressure=380, seed=seed); base = L(col); Ln = c["length"]
    def pocket(X, Y):
        y = Y + Ln; w = np.where(y < 15, 17.5, 17.5 - (y - 15) * .62); return np.minimum(np.minimum(w - np.abs(X), y - 7), 26 - y)
    def paint(n, X, Y):
        t = fb.plain(X, Y, base, seed=len(n), slub=.02, mottle=.045)
        if n.startswith("hood"): return fb.stitch(t, X - (9.5 + 4 * np.sin(np.clip(Y / 32, 0, 1) * np.pi * .9) * .9) + 2.2, Y)
        a, b = sleeve_axes(c, X, Y); t = ribzone(t, (Y < -Ln + 6) & (np.abs(X) < 32), X); t = ribzone(t, (a > c["sleeve"] - 7) & (np.abs(X) > 27), b)
        t = fb.line(t, np.where(np.abs(X) < 32, Y + Ln - 6, 9), .14); t = fb.line(t, np.where(np.abs(X) > 27, a - c["sleeve"] + 7, 9), .14)
        t = fb.line(t, np.where(np.abs(X) < 32, np.abs(X) - c["shoulder_w"] + 1.2 - np.clip(-Y - 8, 0, 20) * .10, 9) * (Y > -29) + 9 * (Y <= -29), .10)
        if n == "front":
            d = pocket(X, Y); t[..., 3] += np.where(d > 0, .16, 0); t = fb.line(t, d, .13); t = fb.stitch(t, np.where(d > 0, d - .5, 9), X + Y)
            if logo is not None: t = logo(t, X, Y)
        return t
    s = Scene(exposure=exposure, rim=rim); nrm = finish(g, paint, s, sheen=.10, bump=1.0); m = cloth_mat(s, base, sheen=.1)
    for p, gl in ((g.F, g.gf), (g.B, g.gb)): seg_tube(g, s, p, gl, HEMS, .22, m)
    for k in "RL": seg_tube(g, s, *g.hood[k], ["face"], .34, m)
    cm, mt = s.material(color=L(cord), sheen=.05), s.material(color=L("#b9b6ae"), rough=.3, metal=1)
    for sg in (-1, 1):
        path = [(sg * (2.6 + .5 * np.sin(k * .5)), -c["neck_f"] - .9 - k) for k in range(0, 17)]
        q = np.array([np.add(*[v * [[1, 1, 1], [.55, .55, .55]][i] for i, v in enumerate(on_surface(g, g.F, g.gf, uv, nrm))]) for uv in path]); tube(s, loop_smooth(np.r_[q, q[::-1]], 2)[:17], .27, cm)
        p, n = on_surface(g, g.F, g.gf, (sg * 2.6, -c["neck_f"] - .9), nrm); button(s, p + n * .05, n, .55, mt, h=.16); tube(s, [q[-1], q[-1] + [0, -1.3, .05]], .33, mt)
    return s, 122, -19

def dt3(): return hoodie("#0f4434", cord="#efe9da", exposure=1.0)

def jacket(col, lining="#d9822b", quilt=6.2, puff=1.15, collar=5.2, c=None, seed=3, spec=.05, exposure=1.0, rim=1.25, zipc="#c9c6bf", ribbed=True, vq=False, thickc=.5):
    c = {**dict(neck_w=9.4, neck_f=7.6, neck_b=2, shoulder_w=26, shoulder_drop=6, arm_angle=40, pose=68, sleeve=57, cuff_w=14.5, chest_w=31.5, armhole=29, length=67, hem_w=30, waist_w=31.5,
                ease=.66, body=.95, arm_r=.9, elastic=[("hem", 6, .84), ("cuff", 6.5, .62)] if ribbed else [("hem", 2, .9), ("cuff", 2.5, .72)]), **(c or {})}
    g = build_top(c, h=1.5, bend=2e-5, friction=.08, pressure=620, seed=seed); base = L(col); Ln = c["length"]; rz = 6 if ribbed else 2; cz = 6.5 if ribbed else 2.5
    def qline(X, Y):
        a, b = sleeve_axes(c, X, Y); sl = np.abs(X) > c["shoulder_w"] + 1.5 - np.clip(-Y - 10, 0, 18) * .05; lim = np.where(sl, (a < c["sleeve"] - cz), (Y > -Ln + rz)); z = np.where(sl, a, -Y); return z, lim
    def disp(n, u, v):
        z, lim = qline(u, v); w = np.abs(np.sin(np.pi * z / quilt)) ** .55; wr = .16 * np.sin(u * 1.9 + 2.3 * np.sin(z * .9)) * np.exp(-(np.abs((z / quilt + .5) % 1 - .5) * quilt) / 1.1)
        k = np.where(lim, puff * w + wr, .1); return k * np.clip(1 - np.exp(-((np.abs(u) if n == "front" else 9) / 1.1) ** 2), .08, 1)
    def paint(n, X, Y):
        t = fb.plain(X, Y, base, seed=len(n), slub=.008, mottle=.03); z, lim = qline(X, Y); d = np.abs((z / quilt + .5) % 1 - .5) * quilt
        t = fb.line(t, np.where(lim, d, 9), .09, depth=-.05, shade=.6); t = fb.stitch(t, np.where(lim, d, 9), X + Y, w=.05); a, b = sleeve_axes(c, X, Y)
        if ribbed: t = ribzone(t, (Y < -Ln + rz) & (np.abs(X) < 33), X); t = ribzone(t, (a > c["sleeve"] - cz) & (np.abs(X) > 27), b)
        if n == "front":
            on = np.abs(X) < .42; t[..., :3][on] = L("#17181a") * (.8 + .4 * (np.floor(Y[on] / .22) % 2))[:, None]; t = fb.line(t, np.abs(X) - .95, .07)
            for sg in (-1, 1):  # slanted welt pockets
                px, py = X * sg - 15, Y + Ln - 21; u, v = px * .34 + py * .94, px * .94 - py * .34; k = (np.abs(u) < 7.5) & (np.abs(v) < .75); t[..., :3][k] *= .45; t[..., 3][k] += .1
        return t
    s = Scene(exposure=exposure, rim=rim); nrm = finish(g, paint, s, times=2, displace=disp, sheen=.03, bump=.9, spec=spec, rough=.42, inner=L(lining)); m = cloth_mat(s, base, spec=spec * .5, rough=.5, inner=L(lining))
    for p, gl in ((g.F, g.gf), (g.B, g.gb)): seg_tube(g, s, p, gl, HEMS, .3, m)
    q = neck_loop(g, 220); k = int(np.argmax(q[:, 2] - np.abs(q[:, 0]) * 2)); q = np.roll(q, -k, 0); d, n = collar_dirs(q, 1, .12); st = np.r_[0, np.cumsum(np.linalg.norm(np.diff(np.r_[q, q[:1]], axis=0), axis=1))]; keep = (st[:-1] > .5) & (st[:-1] < st[-1] - .5)
    cm = s.material(tex=rib_tex(base), ppc=20, sheen=.05, bump=1.0) if ribbed else m
    strip(s, (q - d * .5 + n * .1)[keep], d[keep], collar + .5, n[keep], cm, thick=.5 if ribbed else 1.9, closed=False, rows=9)
    z = s.material(color=L(zipc), rough=.28, metal=1); p0, n0 = on_surface(g, g.F, g.gf, (0, -c["neck_f"] - 2.2), nrm); button(s, p0 + n0 * .25, n0, .5, z, h=.3); ribbon(s, [p0 + n0 * .5, p0 + n0 * .75 + [0, -1.6, .1], p0 + n0 * .7 + [0, -3.4, .1]], (1, 0, 0), .55, .16, z)
    return s, 100, -30

def dt4(): return jacket("#1d2a4a", lining="#c8741f", exposure=1.0)

def tee(col, paint_extra, c=None, seed=3, exposure=1.0, ribc=None):
    c = {**dict(neck_w=9.5, neck_f=9.5, neck_b=2.2, shoulder_w=28.5, shoulder_drop=6, arm_angle=30, pose=62, sleeve=22, cuff_w=18.5, chest_w=30.5, armhole=27, length=73, hem_w=30.5, waist_w=30, ease=.60, body=.95, arm_r=.9), **(c or {})}
    g = build_top(c, h=1.3, bend=7e-5, friction=.1, pressure=120, seed=seed); base = L(col)
    def paint(n, X, Y):
        t = fb.plain(X, Y, base, seed=len(n), slub=.018, mottle=.02); a, b = sleeve_axes(c, X, Y); t = paint_extra(t, n, X, Y, c)
        t = fb.stitch(t, np.where(np.abs(X) < 31, Y + c["length"] - 2.2, 9), X); t = fb.stitch(t, np.where(np.abs(X) > 31, a - c["sleeve"] + 2.2, 9), b); return fb.line(t, np.where((Y > -27) & (np.abs(X) < 31), np.abs(X) - c["shoulder_w"] + .8 - np.clip(-Y - 8, 0, 20) * .07, 9), .09)
    s = Scene(exposure=exposure); nrm = finish(g, paint, s, sheen=.05, bump=1); m = cloth_mat(s, base); rib_collar(g, s, s.material(tex=rib_tex(L(ribc) if ribc else base), ppc=20, sheen=.05, bump=1))
    for p, gl in ((g.F, g.gf), (g.B, g.gb)): seg_tube(g, s, p, gl, HEMS, .18, m)
    return s, 92, -35

def dt5():
    BN, red = GF + "AnekBangla-desh.ttf", L("#c4161c")
    def x(t, n, X, Y, c):
        k = text_mask("দেশ", BN, 900, X, Y, 0, -25, 37, [100, 800], mirror=True) if n == "back" else text_mask("দেশ", BN, 300, X, Y, 9.5, -19, 6.2, [100, 800])
        t[..., :3] = t[..., :3] * (1 - k[..., None]) + red * k[..., None]; t[..., 3] += k * .012; return t
    return tee("#f4f2ec", x)

def trousers(col, c=None, seed=3, cargo=True, exposure=1.0, extra=None, cordc="#e9e4d8"):
    c = {**dict(waist=23, hip=27, rise=30, length=98, spread=15, ankle=9.5, body=.84), **(c or {})}
    g = build_trousers(c, h=1.5, bend=3e-5, friction=.1, pressure=400, seed=seed); base = L(col); Ln = c["length"]
    def box(X, Y):
        x = np.abs(X); cx = np.interp(-Y, [30, 98], [c["hip"] + .5, c["spread"] + c["ankle"]]); return np.minimum(np.minimum(x - (cx - 9.5), 9), 10.5 - np.abs(Y + 52))
    def disp(n, u, v): return np.where(cargo, 1.0 / (1 + np.exp(-np.clip(box(u, v), -4, 4) * 4)), 0)
    def paint(n, X, Y):
        t = fb.plain(X, Y, base, seed=len(n), slub=.03, mottle=.03); t = ribzone(t, Y > -4.5, X); t = ribzone(t, Y < -Ln + 5, X); t = fb.line(t, Y + 4.5, .1); t = fb.line(t, Y + Ln - 5, .1)
        t = fb.line(t, np.where((Y > -c["rise"]) & (Y < -4.5), X, 9), .09); t = fb.stitch(t, np.where((Y > -c["rise"]) & (Y < -4.5), np.abs(X) - .35, 9), Y)
        if n == "front":
            for sg in (-1, 1): px = X * sg; d = (px - 21.5) + (-Y - 6) * -.42; on = (Y < -5) & (Y > -23); t = fb.line(t, np.where(on, d, 9), .12); t = fb.stitch(t, np.where(on, d + .5, 9), Y)
            t = fb.line(t, np.where((Y > -22) & (Y < -5), X - 3.6 + np.clip(-Y - 17, 0, 9) * .7, 9), .06)
        if cargo:
            d = box(X, Y); t = fb.line(t, d, .16, shade=.55); t = fb.stitch(t, np.where(d > 0, d - .45, 9), X + Y); f = np.where(d > 0, Y + 46.5, 9); t = fb.line(t, f, .2, shade=.5); t[..., 3] += np.where((d > 0) & (Y > -46.5), .14, 0); t = fb.stitch(t, np.where(d > 0, Y + 46.0, 9), X)
        else:
            t = extra(t, n, X, Y) if extra else t
        return t
    s = Scene(exposure=exposure); nrm = finish(g, paint, s, displace=disp if cargo else None, sheen=.05, bump=1); m = cloth_mat(s, base)
    for p, gl in ((g.F, g.gf), (g.B, g.gb)): seg_tube(g, s, p, gl, ["waistR", "waistL", "hemR", "hemL"], .25, m)
    cm = s.material(color=L(cordc), sheen=.05)
    for sg in (-1, 1):
        q = np.array([np.add(*[v * f for v, f in zip(on_surface(g, g.F, g.gf, (sg * (1.3 + .05 * k), -2.6 - k), nrm), (1, .5))]) for k in range(13 + (sg > 0) * 2)]); tube(s, q, .26, cm)
    if cargo:
        b = s.material(color=L("#2c2d28"), rough=.4, spec=.05)
        for sg in (-1, 1): p, n = on_surface(g, g.F, g.gf, (sg * 20.2, -45), nrm); button(s, p + n * 1.05, n, .6, b)
    return s, 120, -50

def dt6(): return trousers("#6a6f4d", exposure=1.0)

WOMEN = dict(neck_w=8.8, neck_f=12.5, neck_b=3, shoulder_w=19.5, shoulder_drop=4.8, arm_angle=40, pose=68, sleeve=42, cuff_w=12.5, chest_w=24.5, armhole=23, length=98, hem_w=35, waist_w=23.5, slit=26, ease=.70, body=.84, arm_r=.66, depth=9.6, bust=True, hip_r=19, clip=True)

def kurti(col, paint_extra, c=None, seed=3, exposure=1.0, trim=None, scene=None, sheen=.06, trans=0, h=1.5, **kw):
    c = {**WOMEN, **(c or {})}; g = build_top(c, h=h, bend=5e-5, friction=.1, pressure=110, seed=seed, **kw); base = L(col)
    def paint(n, X, Y):
        t = fb.plain(X, Y, base, seed=5 if n == "front" else 9); a, b = sleeve_axes(c, X, Y); return paint_extra(t, n, X, Y, a, b, c)
    s = scene or Scene(exposure=exposure); nrm = finish(g, paint, s, sheen=sheen, bump=1, trans=trans); m = cloth_mat(s, L(trim) if trim else base, sheen=sheen)
    q = neck_loop(g); d, n = collar_dirs(q, .3, .9); strip(s, q - d * .5 + n * .1, d, .9, n, m, thick=.3)
    for p, gl in ((g.F, g.gf), (g.B, g.gb)): seg_tube(g, s, p, gl, SLITS, .16, m)
    return g, s, nrm, c

def nakshi(t, X, Y, on, col, cx, cy, r, petals=8, rings=(1, .78, .56, .36)):
    """Kantha lotus drawn in running stitch."""
    a, d = np.arctan2(Y - cy, X - cx), np.hypot(X - cx, Y - cy)
    for k, f in enumerate(rings):
        e = r * f * (.72 + .28 * np.abs(np.cos(a * petals / 2 + (k % 2) * np.pi / 2)) ** .6); t = fb.stitch(t, np.where(on, d - e, 9), a * r * f, col, w=.11, pitch=.62)
    return fb.stitch(t, np.where(on & (d < r * .3), (d % .55) - .27, 9), a * d, col, w=.1, pitch=.6)

def dt7():
    iv = L("#f3e6cf")
    def x(t, n, X, Y, a, b, c):
        body = np.abs(X) < 36; y0 = -c["length"]
        for k, o in enumerate((2, 2.7, 9.8, 10.5)): t = fb.stitch(t, np.where(body, Y - y0 - o, 9), X + k * .2, iv, w=.1, pitch=.62)
        cx = np.round(X / 8.4) * 8.4; t = nakshi(t, X, Y, body & (Y < y0 + 9.6) & (Y > y0 + 2.9), iv, cx, y0 + 6.2, 2.9)
        for o in (2, 2.7, 5.6): t = fb.stitch(t, np.where(np.abs(X) > 22, a - c["sleeve"] + o, 9), b, iv, w=.1, pitch=.6)
        if n == "front":
            e = np.hypot(X / (c["neck_w"] + 3.1), (Y + 0) / (c["neck_f"] + 3.4)); up = Y > -24
            for r in (.96, 1.03, 1.28): t = fb.stitch(t, np.where(up, (e - r) * 12, 9), np.arctan2(Y, X) * 14, iv, w=.1, pitch=.6)
            t = nakshi(t, X, Y, (Y < -17.5) & (np.abs(X) < 5), iv, 0, -21.6, 3.3)
        return t
    g, s, nrm, c = kurti("#8f1a22", x, exposure=1.0); return s, 122, -51

def dt8():
    gold = L("#b28a3c"); ind = L("#27407a")
    def x(t, n, X, Y, a, b, c):
        body = np.abs(X) < 36; y0 = -c["length"]; on = fb.stamp(X, Y, fb.motif("buti"), .26, 6.4, 6.4) & body & (Y < -30) & (Y > y0 + 9); t = fb.inlay(t, on, gold, Y)
        on = fb.stamp(X, Y, fb.motif("border"), .36, 2.9, 2.6, brick=False, y0=y0 + 2.2) & body & (Y < y0 + 7.5) & (Y > y0 + 2.2); t = fb.inlay(t, on, gold, Y)
        for o in (1.6, 8.1): t[..., :3][body & (np.abs(Y - y0 - o) < .28)] = gold
        t[..., :3][(np.abs(X) > 22) & (np.abs(a - c["sleeve"] + 2.2) < .35)] = gold; return t
    g, s, nrm, c = kurti("#dcebdc", x, exposure=1.0, sheen=.1)
    # dupatta over one shoulder, draped on a padded copy of the body
    w, l = 62, 196; p = Panel("orna", [("a", [(-w / 2, -l / 2), (w / 2, -l / 2)]), ("b", [(w / 2, -l / 2), (w / 2, l / 2)]), ("c", [(w / 2, l / 2), (-w / 2, l / 2)]), ("d", [(-w / 2, l / 2), (-w / 2, -l / 2)])], 1.9)
    o = Garment(); off = 8
    def place(uv):
        v = uv[:, 1] - off; av = np.abs(v); arc = 17; xx = -11.5 - uv[:, 0] / w * 15; ang = np.clip(av / arc, 0, 1) * np.pi / 2; y = np.where(av < arc, -2 + 6.5 * np.cos(ang), -2 - (av - arc)); z = -np.sign(v) * (15.5 * np.sin(ang)); return np.c_[xx, y, z + 1.7 * np.sin(uv[:, 0] / w * 2 * np.pi * 5) * np.clip(av / 12, .3, 1)]
    gl = o.add(p, place); body(o, {**c, "pose": 68, "arm_angle": 68, "shoulder_w": 20.5, "ease": .78})
    for sg in (-1, 1): o.cone((sg * 8, -30, 0), 10.5, (sg * 15.5, -104, 0), 15.0)   # the kurti's own A-line volume
    for i in range(len(p.uv)):
        if abs(p.uv[i, 1] - off) < 3: o.pins.append((gl[i], *o.pos[gl[i]], .10, 7))
    o.x = o.smooth(o.drape(bend=6e-5, friction=.9, pressure=0, wind=20, margin=2.3, frames=320, damping=2.2, self_r=1.2), 3)
    kx, kn = g.x, g.normals(g.x); tr_ = cKDTree(kx)
    for _ in range(10):      # lift the orna clear of the kurti underneath
        d_, j_ = tr_.query(o.x, k=6); q_ = ((o.x[:, None] - kx[j_]) * kn[j_]).sum(2); w_ = np.exp(-(d_ / 3) ** 2) + 1e-6; sd_ = (q_ * w_).sum(1) / w_.sum(1); nn_ = (kn[j_] * w_[..., None]).sum(1); nn_ /= np.linalg.norm(nn_, axis=1, keepdims=True)
        near_ = d_[:, 0] < 9; o.x = o.x + nn_ * (np.clip(1.3 - sd_, 0, 3) * near_)[:, None]; o.x = o.smooth(o.x, 1, .5)
    n = o.normals(o.x)
    lo, hi, X, Y = tex_frame(p, 1); t = fb.plain(X, Y, ind, 8, slub=.05); e = np.minimum(w / 2 - np.abs(X), l / 2 - np.abs(Y)); t[..., :3][(e > 1.2) & (e < 1.8)] = gold; t[..., :3][(e > 5.0) & (e < 5.4)] = gold
    on = fb.stamp(X, Y, fb.motif("tesri"), .3, 3.0, 3.0, brick=False, x0=w / 2 % 3, y0=-l / 2 + 2.0) & (e > 2) & (e < 4.9); t = fb.inlay(t, on, gold, Y); on = fb.stamp(X, Y, fb.motif("buti"), .3, 8, 8) & (e > 7); t = fb.inlay(t, on, gold, Y)
    P, N, UV, F = subdivide(o.x, n, np.c_[p.uv[:, 0] - lo[0], hi[1] - p.uv[:, 1]], p.tri, 1); s.mesh(P, F, s.material(tex=t, ppc=PPC, sheen=.12, trans=.12, bump=1, inner=(1, 1, 1)), UV, N)
    return s, 122, -46

def sneaker_mats(s, L_, upper, panel, mid, out, accent, lace, lining, knit=True, mark="kantha"):
    up, pa, ac = L(upper), L(panel), L(accent)
    def paint(t, sx, Y):
        if knit:
            k = ((sx * L_ / .32 + np.floor(Y / .28) * .5) % 1 - .5) ** 2 + ((Y / .28) % 1 - .5) ** 2 < .07; t[..., :3][k] *= .55; t[..., 3][k] -= .04
        h = np.interp(sx, [0, .06, .16, .30, .46, .60, .72, .84, 1], [7.2, 6.6, 4.6, 2.5, 1.7, 1.8, 2.6, 4.6, 9]); on = Y < h; t[..., :3][on] = pa * (1 + .03 * noise(t.shape[:2], 1.5, 3))[on][:, None]; t[..., 3] += np.where(on, .09, 0); t = fb.line(t, Y - h, .10, shade=.55); t = fb.stitch(t, Y - h + .32, sx * L_)
        e = (sx > .44) & (sx < .72); ey = np.interp(sx, [.44, .72], [5.6, 4.4]); q = e & (Y > ey); t[..., :3][q] = pa; t[..., 3] += np.where(q, .07, 0); t = fb.line(t, np.where(e, Y - ey, 9), .1, shade=.55); t = fb.stitch(t, np.where(e, Y - ey - .3, 9), sx * L_)
        if mark == "kantha":    # running-stitch arcs, echoing kantha quilting
            for r in (2.5, 3.5, 4.5): d = np.hypot((sx - .395) * L_, (Y - 1.2)) - r; t = fb.stitch(t, np.where(Y > 1.5, d, 9), np.arctan2(Y - 1.2, (sx - .395) * L_) * r, ac, w=.13, pitch=.8)
        else:                   # one solid index tab
            q = (np.abs(sx - .385) * L_ < 1.5) & (np.abs(Y - 4.0) < .85); t[..., :3][q] = ac; t[..., 3] += np.where(q, .08, 0); t = fb.line(t, np.where((np.abs(sx - .385) * L_ < 1.7) & (np.abs(Y - 4.0) < 1.05), np.maximum(np.abs(sx - .385) * L_ - 1.5, np.abs(Y - 4.0) - .85), 9), .07)
        return t
    tx = upper_tex(L_, up, paint); mt = dict(ppc=20, sheen=.03, bump=1)
    X, Y = np.meshgrid(np.arange(0, 95, .05), np.arange(0, 4, .05)); md = fb.plain(X, Y, L(mid), 2, .004, .01); md = fb.line(md, Y - 1.15, .07, shade=.7); md = fb.line(md, Y - 2.2, .05, shade=.8)
    return dict(upper=s.material(tex=tx, **mt), upper_in=s.material(tex=tx, **mt), lining=s.material(color=L(lining), sheen=.08), collar=s.material(color=up * 1.1, sheen=.1), tongue=s.material(color=up * 1.05, sheen=.08), lace=s.material(color=L(lace), sheen=.04),
                eyelet=s.material(color=L("#8b8b88"), rough=.3, metal=1), tab=s.material(color=ac, sheen=.04), mid=s.material(tex=md, ppc=20, rough=.5, spec=.03, bump=.8), out=s.material(color=L(out), rough=.5, spec=.03))

def pair(kind, mk, exposure=1.0, rim=1.1, L_=29):
    s = Scene(exposure=exposure, rim=rim); m = mk(s, L_)
    shoe(s, m, L_, kind, at=(1.5, 0, 6.2), yaw=8, mirror=1); shoe(s, m, L_, kind, at=(-1.5, 0, -6.2), yaw=-6, mirror=-1)
    return s, 41, 5.0

def dt9(): return pair("runner", lambda s, l: sneaker_mats(s, l, "#1d1e21", "#121315", "#f0ece2", "#1a1a1a", "#d98a1f", "#efece4", "#2a2b2f"), exposure=1.0, rim=1.4)

def loafer_mats(s, l, leather="#3b2116", sole="#1b1310", lining="#a67c52"):
    def paint(t, sx, Y): t[..., :3] *= (1 + .10 * noise(t.shape[:2], 3, 2))[..., None]; t[..., 3] += noise(t.shape[:2], 1.0, 6) * .006; t = fb.line(t, sx * l - 5.5, .07); return fb.stitch(t, sx * l - 5.1, Y)
    a = s.material(tex=upper_tex(l, L(leather), paint), ppc=20, rough=.30, spec=.06, bump=1); c = s.material(color=L(leather) * .8, rough=.32, spec=.06); so = s.material(color=L(sole), rough=.4, spec=.05)
    return dict(upper=a, upper_in=a, lining=s.material(color=L(lining)), collar=c, tongue=c, mid=so, out=s.material(color=L("#0f0c0b"), rough=.6, spec=.03))

def bag(w, h, d, body_c, strap_c, paint_extra=None, cross=False, exposure=1.0, metal="#b08a45"):
    s = Scene(exposure=exposure); X, Y = np.meshgrid(np.arange(0, w + 2, .1) - w / 2 - 1, h + 1 - np.arange(0, h + 2, .1)); t = fb.plain(X, Y, L(body_c), 4, slub=.07, mottle=.05)
    for q in (.8, 1.2): t = fb.stitch(t, h - Y - q, X)
    for sg in (-1, 1): t = fb.line(t, X * sg - w / 2 + 1.0, .1); t = fb.stitch(t, X * sg - w / 2 + 1.5, Y)
    if paint_extra: t = paint_extra(t, X, Y)
    m = s.material(tex=t, ppc=PPC, sheen=.05, bump=1.2); at = pillow(w, h, d, s, m); st, mt = s.material(tex=fb.plain(*np.meshgrid(np.arange(0, 130, .1), np.arange(0, 6, .1)), L(strap_c), 7, .06), ppc=10, sheen=.04, bump=1), s.material(color=L(metal), rough=.28, metal=1)
    rim_ = np.array([at(x, h, 1) for x in np.linspace(-w / 2, w / 2, 50)] + [at(x, h, -1) for x in np.linspace(w / 2, -w / 2, 50)]); tube(s, loop_smooth(rim_, 1), .32, m, closed=True)
    return s, m, at, st, mt

def tote(body_c, strap_c, paint_extra=None, w=40, h=41, exposure=1.0):
    s, m, at, st, mt = bag(w, h, 15, body_c, strap_c, paint_extra, exposure=exposure)
    for sg in (1, -1):
        for x in (-9.5, 9.5):
            q = np.array([at(x, y, sg) + [0, 0, sg * .32] for y in np.linspace(h * .48, h, 14)]); ribbon(s, q, (1, 0, 0), 3.0, .32, st)
            for dx, dy in ((-.95, 1), (.95, 1), (-.95, 2.6), (.95, 2.6)): button(s, at(x + dx, h * .48 + dy, sg) + [0, 0, sg * .5], (0, 0, sg), .26, mt, h=.14)
        a, b = at(-9.5, h, sg) + [0, 0, sg * .32], at(9.5, h, sg) + [0, 0, sg * .32]; lean = sg * 2.2; ribbon(s, bez(a, a + [-1.2, 24, lean], b + [1.2, 24, lean], b, 50), np.r_[[(1, 0, 0)] * 12, [(np.cos(v), -np.sin(v), 0) for v in np.linspace(0, np.pi, 26)], [(-1, 0, 0)] * 12], 3.0, .32, st)
    return s, 78, 29

def dt10():
    def x(t, X, Y):
        on = Y > 9; e = np.hypot(np.clip(np.abs(X) - 9, 0, 99), np.clip(13 - Y, 0, 99)); f = (Y > 8) & ((Y > 13) | (e < 5)) & (np.abs(X) < 14); return t
    s, m, at, st, mt = bag(30, 23, 11, "#4a4438", "#2a2620", x, exposure=1.0, metal="#c39a4e"); h, w = 23, 30
    u, v = np.meshgrid(np.linspace(-1, 1, 50), np.linspace(0, 1, 34)); P, UV = [], []
    for uu, vv in zip(u.ravel(), v.ravel()):       # front flap: rolls over the top edge and hangs to 40%
        z = vv * 1.0; x = uu * (w / 2 - .35) * (1 - .0 * vv)
        if z < .22: a = z / .22 * np.pi; b0, b1 = at(x, h, -1), at(x, h, 1); c = (b0 + b1) / 2; r = (b1 - b0)[2] / 2 + .55; p = np.array([x, c[1] + .1 + 1.5 * np.sin(a) * np.clip(1.2 - abs(uu) ** 6, 0, 1), c[2] - r * np.cos(a)])
        else: k = (z - .22) / .78; drop = h * .66 - 3.2 * np.clip(abs(uu) - .72, 0, 1) ** 1.5 * 6.5; y = h - k * drop; p = at(x, y, 1) + [0, 0, .62]
        P.append(p); UV.append((x + w / 2, z * h))
    idx = np.arange(50 * 34).reshape(34, 50); q = np.stack([idx[:-1, :-1], idx[:-1, 1:], idx[1:, :-1], idx[1:, 1:]], -1).reshape(-1, 4); F = np.r_[q[:, [0, 2, 1]], q[:, [1, 2, 3]]]; X, Y = np.meshgrid(np.arange(0, 32, .1), np.arange(0, 26, .1)); t = fb.plain(X, Y, L("#5a5345"), 6, .07, .05)
    s.mesh(P, F, s.material(tex=t, ppc=10, sheen=.05, bump=1.2), np.array(UV)); E = np.array(P).reshape(34, 50, 3); edge = np.r_[E[:, 0], E[-1, 1:-1], E[::-1, -1]]; tube(s, edge, .24, st)
    c = at(0, h * .36, 1) + [0, 0, 1.0]; button(s, c, (0, .05, 1), 1.5, mt, h=.35); button(s, c + [0, 0, .3], (0, .05, 1), .7, s.material(color=L("#8a6a30"), rough=.35, metal=1), h=.3)
    a, b = np.array([-w / 2 + .4, h - 1.5, 0]), np.array([w / 2 - .4, h - 1.5, 0]); arch = bez(a, a + [-3, 40, -1.5], b + [3, 40, -1.5], b, 60); ribbon(s, arch, np.tile([0, 0, 1.0], (60, 1)), 2.6, .3, st)
    for e in (a, b): tube(s, [e + 1.25 * np.array([np.cos(q), np.sin(q), 0]) for q in np.linspace(0, 2 * np.pi, 25)[:-1]], .2, mt, closed=True)
    return s, 66, 24

def scarf(paint, w=62, l=170, gather=.5, fringe=None, seed=3, exposure=1.0, waves=5, rod="#2b2320", trans=0., **kw):
    g = hang(w, l, gather=gather, seed=seed, waves=waves, **kw); p = g.p; n = g.normals(g.x); lo, hi, X, Y = tex_frame(p, 1); s = Scene(exposure=exposure); m = s.material(tex=paint(X, Y), ppc=PPC, sheen=.07, bump=1, inner=(1, 1, 1), trans=trans)
    P, N, UV, F = subdivide(g.x, n, np.c_[p.uv[:, 0] - lo[0], hi[1] - p.uv[:, 1]], p.tri, 1); s.mesh(P, F, m, UV, N)
    if fringe:
        col, per, ln = fringe; rs = np.random.default_rng(2)
        for nm in "ac":
            e = g.x[[g.gl[i] for i in p.seg(nm)]]; d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(e, axis=0), axis=1))]; c = [L(q) for q in col]; ms = [s.material(color=q, sheen=.06) for q in c]
            for k, t in enumerate(np.arange(.5, d[-1], per)):
                q = np.array([np.interp(t, d, e[:, j]) for j in range(3)]); sw = rs.normal(0, .35, 2); u = np.linspace(0, 1, 7)[:, None]; tube(s, q + np.c_[sw[0] * u ** 2, -ln * (1 + rs.normal(0, .05)) * u, sw[1] * u ** 2], np.array([.20, .26, .17, .17, .18, .2, .22]), ms[k % len(ms)], seg=6)
    rm = s.material(color=L(rod), rough=.35, spec=.05); xs = np.abs(g.x[:, 0]).max() + 5; tube(s, [(-xs, 0, 0), (xs, 0, 0)], 1.25, rm, seg=28)
    for sg in (-1, 1): button(s, (sg * xs, 0, 0), (sg, 0, 0), 1.9, s.material(color=L("#b08a45"), rough=.28, metal=1), h=1.0)
    lo_, hi_ = np.concatenate(s.P).min(0), np.concatenate(s.P).max(0); return s, (hi_[1] - lo_[1]) * 1.14, (hi_[1] + lo_[1]) / 2

def dt11():
    pal = ["#c8161d", "#f6efe0", "#0c6b47", "#f2b21c"]
    def paint(X, Y): t = fb.plain(X, Y, np.ones(3) * .5, 3, .05, .02); t[..., :3] *= fb.gamcha(X + 31, Y + 85, pal, .92) * 2; return t
    return scarf(paint, 62, 150, gather=.50, fringe=(["#c8161d", "#f6efe0", "#0c6b47", "#f2b21c"], .95, 6.5), exposure=1.0)

def dt12():
    w, l = 78, 176; iv, red, mar = L("#f4ead6"), L("#d8434a"), L("#eda62a")
    def paint(X, Y):
        t = fb.plain(X, Y, L("#1f2f5c"), 3, .05, .03); e = np.minimum(w / 2 - np.abs(X), l / 2 - np.abs(Y))
        t = fb.stitch(t, (Y % 1.0) - .5, X + np.floor(Y) * .31, L("#3b4f86"), w=.07, pitch=.8)
        for o, c in ((1.5, iv), (2.3, iv), (9.2, iv), (10, red), (10.8, iv)): t = fb.stitch(t, e - o, X + Y, c, w=.13, pitch=.75)
        cx, cy = np.round((X) / 7.5) * 7.5, np.round(Y / 7.6) * 7.6; t = nakshi(t, X, Y, (e > 2.7) & (e < 9), iv, np.where(np.abs(Y) > l / 2 - 9.4, cx, np.sign(X) * (w / 2 - 5.8)), np.where(np.abs(Y) > l / 2 - 9.4, np.sign(Y) * (l / 2 - 5.8), cy), 2.9, 6)
        for c0 in (-46, 0, 46):
            t = nakshi(t, X, Y, e > 11.5, iv, 0, c0, 19, 12, (1, .86, .72)); t = nakshi(t, X, Y, e > 11.5, red, 0, c0, 10.5, 8, (1, .8)); t = nakshi(t, X, Y, e > 11.5, mar, 0, c0, 6.0, 6, (1, .7))
        return t
    return scarf(paint, w, l, gather=.56, waves=4, exposure=1.0, seed=9)

# ---------------------------------------------------------------- DiDixCZAR
def dx101(): return pair("runner", lambda s, l: sneaker_mats(s, l, "#8f9488", "#5c6355", "#e9e7df", "#2a2c28", "#ff5a1f", "#f2f0ea", "#3a3d38", mark="tab"), exposure=1.0)
def dx102(): return pair("loafer", loafer_mats, exposure=1.0, rim=1.3)
def dx201():
    def logo(t, X, Y):
        k = text_mask("DIDIXCZAR", GF + "Archivo-wordmark.ttf", 300, X, Y, 0, -31, 29, [125, 800]); t[..., :3] = t[..., :3] * (1 - k[..., None]) + L("#1d1c19") * k[..., None]; return t
    return hoodie("#a88b62", cord="#1d1c19", exposure=1.0, logo=logo, seed=11)
def dx202(): return jacket("#3d4636", lining="#e2551c", quilt=8.4, puff=2.1, collar=7.0, ribbed=False, exposure=1.0, c=dict(ease=.72, length=70, chest_w=33, hem_w=32), seed=8, zipc="#1c1c1c")

KID = dict(neck_w=8.4, neck_f=6.6, neck_b=1.8, shoulder_w=21, shoulder_drop=5, arm_angle=38, pose=62, sleeve=37, cuff_w=11.5, chest_w=25.5, armhole=22, length=50, hem_w=25, waist_w=25.5, ease=.66, body=.86, arm_r=.9, elastic=[("hem", 4.5, .84), ("cuff", 5, .70)])
def dx301():
    a, b, d = L("#efe6d2"), L("#c2552d"), L("#2f4a46"); c = KID; g = build_top(c, h=1.4, bend=2.5e-5, friction=.08, pressure=420, seed=4)
    def knit(t, X, Y, ax=None):
        u, v = (X, Y) if ax is None else ax; q = (u / .62) % 1 - .5; k = np.cos(2 * np.pi * (v / .52 + np.abs(q) * 1.1)) * (1 - np.abs(np.abs(q) * 2 - .5)); t[..., 3] += k * .09; t[..., :3] *= (.90 + .12 * k)[..., None]; return t
    def paint(n, X, Y):
        t = fb.plain(X, Y, a, len(n), .01, .03); al, ac = sleeve_axes(c, X, Y); sl = np.abs(X) > 23
        for y0, w_, col in ((-13, 2.2, b), (-16.4, .7, d), (-19, 2.2, b)): t[..., :3][(np.abs(Y - y0) < w_ / 2) & ~sl] = col
        t[..., :3][(np.abs(al - 12) < 1.2) & sl] = b; t[..., :3][(np.abs(al - 15) < .4) & sl] = d
        t = knit(t, X, Y); z = (Y < -c["length"] + 4.5) & (np.abs(X) < 27); z2 = (al > c["sleeve"] - 5) & sl; t[..., :3][z | z2] = b; return ribzone(ribzone(t, z, X, .7, .12), z2, ac, .7, .12)
    s = Scene(exposure=1.0); nrm = finish(g, paint, s, sheen=.12, bump=1.2); rib_collar(g, s, s.material(tex=rib_tex(b, pitch=.7, depth=.1), ppc=20, sheen=.1, bump=1), width=2.2)
    k0 = len(s.P); tc = dict(waist=19, hip=22, rise=24, length=60, spread=11.5, ankle=8, body=.72, waist_rib=3.5, cuff_rib=4, waist_s=.84, cuff_s=.72); q = build_trousers(tc, h=1.4, bend=2.5e-5, friction=.1, pressure=420, seed=6)
    def paint2(n, X, Y): t = fb.plain(X, Y, d, len(n), .01, .03); t = knit(t, X, Y); z = (Y > -3.5) | (Y < -tc["length"] + 4); return ribzone(t, z, X, .7, .12)
    finish(q, paint2, s, sheen=.12, bump=1.2)
    for k in range(k0, len(s.P)): s.P[k] = s.P[k] + [0, -37, 0]
    return s, 116, -47
def dx302():
    base, tr = L("#b9c4a8"), L("#f4f0e4"); c = dict(KID, sleeve=23, cuff_w=12.5, length=44, chest_w=24.5, hem_w=25.5, waist_w=24.5, neck_w=8.8, neck_f=6.2, legs=(24.5, 5.5, 74, 58), elastic=[("cuff", 2.5, .86), ("leg", 2.6, .74)])
    g = build_top(c, h=1.4, bend=3e-5, friction=.08, pressure=430, seed=5)
    def paint(n, X, Y):
        t = fb.plain(X, Y, base, len(n), .02, .02); u = X + np.where(np.floor(Y / 4) % 2 == 0, 0, 2.5); d = np.hypot((u / 5 % 1 - .5) * 5, (Y / 4 % 1 - .5) * 4); t[..., :3][d < .55] = tr
        al, ac = sleeve_axes(c, X, Y); z = (al > c["sleeve"] - 2.5) & (np.abs(X) > 23); lg = (Y < -c["legs"][2] + 2.6) & (np.abs(X) < 30); t[..., :3][z | lg] = tr; t = ribzone(ribzone(t, z, ac), lg, X)
        t = fb.line(t, np.where((np.abs(X) < 26), Y + 46, 9), .08); t = fb.stitch(t, np.where(np.abs(X) < 26, Y + 46.5, 9), X)
        if n == "front": on = (np.abs(X) < 1.5) & (Y > -57); t[..., :3][on] = tr; t[..., 3] += np.where(on, .08, 0); t = fb.line(t, np.where(Y > -57, np.abs(X) - 1.5, 9), .09)
        return t
    s = Scene(); nrm = finish(g, paint, s, sheen=.09, bump=1); rib_collar(g, s, s.material(tex=rib_tex(tr), ppc=20, sheen=.06, bump=1), width=1.7); m = cloth_mat(s, tr)
    for p, gl in ((g.F, g.gf), (g.B, g.gb)): seg_tube(g, s, p, gl, ["cuffR", "cuffL", "legR", "legL"], .2, m)
    w = s.material(color=L("#fbf8ef"), rough=.4, spec=.04)
    for y in (-9.5, -17, -24.5, -32, -39.5, -47, -54): p, n = on_surface(g, g.F, g.gf, (0, y), nrm); button(s, p + n * .1, n, .62, w)
    return s, 94, -37
def dx401():
    def x(t, X, Y):
        k = text_mask("DIDIXCZAR", GF + "Archivo-wordmark.ttf", 300, X, Y, 0, 11.5, 15, [125, 800]); t[..., :3] = t[..., :3] * (1 - k[..., None]) + L("#1d1c19") * k[..., None]; return t
    return tote("#ddd3bb", "#23231f", x)
def dx402():
    s = Scene(exposure=1.0, rim=1.25); body_ = s.material(color=L("#4d5942"), rough=.45, spec=.05); st = s.material(color=(.62, .62, .61), rough=.26, metal=1); blk = s.material(color=L("#1a1b1a"), rough=.5, spec=.05); base = s.material(color=L("#1a1b1a"), rough=.7, spec=.03)
    X, Y = np.meshgrid(np.arange(0, 24, .05), np.arange(0, 32, .05)); t = np.ones(X.shape + (4,), "f4"); t[..., :3] = L("#4d5942"); rs = noise(X.shape, .6, 2); t[..., 3] = rs * .006
    k = text_mask("DIDIXCZAR", GF + "Archivo-wordmark.ttf", 300, -(Y - 10.0), -X, 0, 0, 11, [125, 800], mirror=True); k2 = np.maximum(k, text_mask("DIDIXCZAR", GF + "Archivo-wordmark.ttf", 300, -(Y - 10.0), -X + 23.9, 0, 0, 11, [125, 800], mirror=True)); t[..., :3] = t[..., :3] * (1 - k2[..., None]) + np.array([.62, .62, .60]) * k2[..., None]
    bm = s.material(tex=t, ppc=20, rough=.45, spec=.05, bump=1); r = 3.8
    lathe(s, [(0, 0), (r - .35, 0), (r - .05, .25), (r, .7), (r, 1.6)], base); pr = [(r, 1.62), (r + .02, 1.8)] + [(r, y) for y in np.linspace(2.2, 20, 12)] + [(r - .1, 20.8), (r - .5, 21.7), (r - 1.0, 22.4), (r - 1.25, 23.0)]; lathe(s, pr, bm); lathe(s, [(r - 1.25, 23.0), (r - 1.2, 23.2), (r - 1.2, 23.9), (r - 1.3, 24.1)], st)
    lathe(s, [(r - 1.12, 24.05), (r - .98, 24.2), (r - .95, 24.6), (r - .95, 27.6), (r - 1.1, 28.0), (r - 1.5, 28.25), (0, 28.3)], blk)
    for a in np.linspace(0, 2 * np.pi, 41)[:-1]: q = np.array([np.sin(a), 0, np.cos(a)]) * (r - .93); tube(s, [q + [0, 24.8, 0], q + [0, 27.4, 0]], .10, blk, seg=6)
    ribbon(s, bez((-2.3, 27.3, 0), (-3.1, 32.5, 0), (3.1, 32.5, 0), (2.3, 27.3, 0), 40), (0, 0, 1), 1.5, .5, blk); return s, 37, 15.3

ITEMS = {**{f"dt-{k}": globals()[f"dt{k}"] for k in range(1, 13)}, **{f"prod-{k}": globals()[f"dx{k}"] for k in (101, 102, 201, 202, 301, 302, 401, 402)}}
GAIN = {"dt-1": 1.22, "dt-9": 1.5, "prod-102": 1.3, "dt-4": 1.25, "dt-3": 1.15, "dt-10": 1.2, "dt-2": 1.05, "dt-5": 1.05, "dt-8": 1.05}
SPIN0 = {"dt-9": -52, "prod-101": -52, "prod-102": -52}     # shoes face the camera side-on
