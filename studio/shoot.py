"""Camera, denoiser and film: turns a Scene into RGBA frames."""
import subprocess
import tempfile

import cv2
import numpy as np
from PIL import Image
from pathlib import Path

HERE = Path(__file__).resolve().parent


def atrous(L, n, z, a, it=4, sl=1.1):
    """Edge-aware wavelet denoise of the demodulated lighting."""
    K = np.array([1, 4, 6, 4, 1]) / 16
    h, w = a.shape
    for k in range(it):
        s = 2 ** k
        num, den = np.zeros_like(L), np.zeros((h, w, 1), "f4")
        lum = L.mean(2, keepdims=True)
        for dy in range(-2, 3):
            for dx in range(-2, 3):
                M = np.float32([[1, 0, dx * s], [0, 1, dy * s]])
                sh = lambda q: cv2.warpAffine(q, M, (w, h), flags=cv2.INTER_NEAREST, borderMode=cv2.BORDER_REPLICATE)
                Lq, nq, zq, aq = sh(L), sh(n), sh(z), sh(a)
                wn = np.clip((n * nq).sum(2), 0, 1) ** 48
                wz = np.exp(-np.abs(z - zq) / (1.6 * s))
                wl = np.exp(-np.abs(lum[..., 0] - Lq.mean(2)) / (sl * (0.05 + lum[..., 0])))
                ww = (K[dy + 2] * K[dx + 2] * wn * wz * wl * (aq > .02))[..., None].astype("f4")
                num += ww * Lq
                den += ww
        L = np.where(den > 1e-6, num / np.maximum(den, 1e-6), L)
        sl *= .6
    return L


def film(x, knee=.58):
    """Colour-true film: linear until the knee, then a soft shoulder into white."""
    x = np.maximum(x, 0)
    y = np.where(x < knee, x, knee + (1 - knee) * np.tanh((x - knee) / (1 - knee)))
    return np.where(y <= .0031308, 12.92 * y, 1.055 * np.power(np.maximum(y, 1e-9), 1 / 2.4) - .055)


def meter(scene_bin, yaw, pitch, vh, ctr, target=1.0):
    """Exposure that puts the garment's average light at `target`."""
    d = frame(scene_bin, (160, 200), 12, yaw, pitch, vh, ctr, raw=True)
    return target / max(float(d[..., :3].mean(2)[d[..., 9] > .9].mean()), 1e-3)


def frame(scene_bin, size, spp, yaw, pitch, vh, ctr, dist=430, denoise=True, seed=1, gain=1.0, raw=False):
    w, h = size
    with tempfile.NamedTemporaryFile(suffix=".raw") as t:
        subprocess.run([str(HERE / "trace"), scene_bin, t.name, str(w), str(h), str(spp), str(yaw), str(pitch), str(dist), str(vh), *map(str, ctr), str(seed)], check=True)
        d = np.fromfile(t.name, "f4").reshape(h, w, 12)
    if raw:
        return d
    L, A, n, a, z = d[..., :3], d[..., 3:6], d[..., 6:9], d[..., 9], d[..., 10]
    if denoise:
        L = np.ascontiguousarray(L)
        lum, med = L.mean(2), cv2.medianBlur(np.ascontiguousarray(L.mean(2)), 3)
        bad = ((lum > med * 1.9 + .05) | (lum < med * .45 - .01)) & (a > .9)
        L[bad] = cv2.medianBlur(L, 3)[bad]
        L = atrous(L, n, z, a)
    S = np.repeat(d[..., 11:12], 3, 2)
    if denoise and S.max() > 0:
        S = atrous(np.ascontiguousarray(S), n, z, a, it=4, sl=2.2)
    rgb = film((L * A + S) * gain)
    return np.dstack([rgb, np.clip(a, 0, 1)])


def to_img(x, out=None):
    im = Image.fromarray((np.clip(x, 0, 1) * 255 + .5).astype("u1"), "RGBA")
    if out:
        im = im.resize(out, Image.LANCZOS)
    return im


def over(im, bg):
    b = Image.new("RGBA", im.size, bg)
    b.alpha_composite(im)
    return b.convert("RGB")
