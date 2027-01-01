"""The two drawings on the "How it's made" page, from the real pattern and the real drape: plates.py <outdir>"""
import pathlib
import sys
from PIL import Image, ImageDraw, ImageFont
from catalog import *
from tailor import resample

FONT = GF + "AnekLatin-plates.ttf"
ALTA, PAPER, INDIGO = (196, 22, 28), (250, 243, 226), (31, 47, 92)
S = 3                                                    # drawn three times larger, then scaled down


def text(d, xy, s, size, fill=ALTA, anchor="mm"):
    f = ImageFont.truetype(FONT, size * S); f.set_variation_by_axes([600, 100]); d.text(xy, s, font=f, fill=fill, anchor=anchor)


def inset(pts, by):
    """The same outline moved inwards: where the machine will sew."""
    p = resample(np.r_[pts, pts[:1]], 500)[:-1]; t = np.roll(p, -4, 0) - np.roll(p, 4, 0); t /= np.linalg.norm(t, axis=1, keepdims=True)
    area = np.sum(p[:, 0] * np.roll(p[:, 1], -1) - np.roll(p[:, 0], -1) * p[:, 1]); n = np.c_[-t[:, 1], t[:, 0]] * np.sign(area); return p + n * by


def pattern(g, out, W=960, H=1200):
    im = Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0)); d = ImageDraw.Draw(im); k = 5.35 * S
    for p, top, label in ((g.F, 26, "Front"), (g.B, 616, "Back")):
        q = lambda a: [tuple(v) for v in np.c_[W * S / 2 + a[:, 0] * k, top * S - (a[:, 1] - p.bnd[:, 1].max()) * k]]
        d.polygon(q(p.bnd), fill=PAPER); d.line(q(np.r_[p.bnd, p.bnd[:2]]), fill=ALTA, width=3 * S, joint="curve")
        seam = q(inset(p.bnd, 1.5))
        for i in range(0, len(seam) - 3, 6): d.line(seam[i:i + 4], fill=ALTA, width=int(1.4 * S))
        y0, y1 = p.bnd[:, 1].max() - 34, p.bnd[:, 1].min() + 14; a = q(np.array([[16, y0], [16, y1]]))          # grain line
        d.line(a, fill=INDIGO, width=2 * S)
        for (x, y), s in zip(a, (1, -1)): d.polygon([(x, y), (x - 6 * S, y + s * 13 * S), (x + 6 * S, y + s * 13 * S)], fill=INDIGO)
        mid = q(np.array([[0, (y0 + y1) / 2]]))[0]; text(d, (mid[0], mid[1] - 16 * S), label, 40)
        text(d, (mid[0], mid[1] + 22 * S), f"{g.c['length']:.0f} cm long", 23, INDIGO)
    im.resize((W, H), Image.LANCZOS).save(out, quality=90, method=6)


def drape(g, out, W=960, H=1200, yaw=24):
    f = np.concatenate(g.faces); a = np.radians(yaw); x = g.x; r = np.c_[x[:, 0] * np.cos(a) + x[:, 2] * np.sin(a), x[:, 1], -x[:, 0] * np.sin(a) + x[:, 2] * np.cos(a)]
    lo, hi = r.min(0), r.max(0); k = min(W * .94 / (hi[0] - lo[0]), H * .95 / (hi[1] - lo[1])) * S; c = (lo + hi) / 2
    X, Y = W * S / 2 + (r[:, 0] - c[0]) * k, H * S / 2 - (r[:, 1] - c[1]) * k
    n = np.cross(r[f[:, 1]] - r[f[:, 0]], r[f[:, 2]] - r[f[:, 0]]); n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
    im = Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0)); d = ImageDraw.Draw(im); light = np.array([-.45, .5, .74])
    for i in np.argsort(r[f][:, :, 2].mean(1)):
        s = .62 + .38 * max(0, abs(n[i] @ light)); inside = n[i, 2] < 0; col = tuple(int(v * s * (.78 if inside else 1)) for v in PAPER)
        d.polygon([(X[j], Y[j]) for j in f[i]], fill=col, outline=ALTA, width=2)
    im.resize((W, H), Image.LANCZOS).save(out, quality=88, method=6)


if __name__ == "__main__":
    o = pathlib.Path(sys.argv[1]); g = build_top(dict(MEN), h=1.5, bend=8e-5, friction=.1, pressure=150, seed=3)
    pattern(g, o / "step-pattern.webp"); drape(g, o / "step-drape.webp")
