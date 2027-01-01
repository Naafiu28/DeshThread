"""Shoots products: studio.py <outdir> <product ...>

Each product gets four stills (front, angle, back, detail) and 24 frames of a full turn, as transparent WebP files.
Pictures that already exist are kept, so an interrupted shoot can be started again.
"""
import sys
import time
from pathlib import Path

from catalog import *
from shoot import *

# Where the close-up looks, in centimetres from the neckline (or from the base of a bag). None means a shoe.
DETAIL = {"dt-1": (0, -16), "dt-2": (0, -18), "dt-3": (0, -12), "dt-4": (0, -12), "dt-5": (9, -19), "dt-6": (18, -47), "dt-7": (0, -15), "dt-8": (-8, -30), "dt-9": None,
          "dt-10": (0, 11), "dt-11": (0, -70), "dt-12": (0, -50), "prod-101": None, "prod-102": None, "prod-201": (0, -22), "prod-202": (0, -12), "prod-301": (0, -16),
          "prod-302": (0, -18), "prod-401": (-6, 20), "prod-402": (0, 23)}


def fit(scene, height, centre, pitch, yaws, dist=430, room=1.05):
    """Steps back until the whole product is in the frame from every side. Leaves the framing alone if it already is."""
    p, tilt, half, low, high = np.concatenate(scene.P), np.radians(pitch), 0, 1e9, -1e9
    for a in np.radians(yaws):
        x = p[:, 0] * np.cos(a) + p[:, 2] * np.sin(a)
        z = -p[:, 0] * np.sin(a) + p[:, 2] * np.cos(a)
        y = p[:, 1] - centre
        near = dist / (dist - (y * np.sin(tilt) + z * np.cos(tilt)))
        v = (y * np.cos(tilt) - z * np.sin(tilt)) * near
        half, low, high = max(half, np.abs(x * near).max()), min(low, v.min()), max(high, v.max())
    if half * 2 * 1.25 * 1.015 < height and max(-low, high) * 2 * 1.015 < height:
        return height, centre
    return max(height, half * 2 * 1.25 * room, (high - low) * room), centre + (low + high) / 2


def shoot(name, out):
    d = out / name
    d.mkdir(parents=True, exist_ok=True)
    if (d / "done").exists():
        return
    began = time.time()
    scene, close, cy = ITEMS[name]()
    binary, turn, pitch = f"/tmp/scene-{name}.bin", SPIN0.get(name, 0), 7 if name in SPIN0 else 3
    scene.write(binary)
    height, cy = fit(scene, close, cy, pitch, [turn + a for a in (*range(0, 360, 15), 38)])
    gain = meter(binary, turn, pitch, height, (0, cy, 0), GAIN.get(name, 1.1))

    def picture(file, size, final, samples, yaw, quality, view=height, centre=(0, cy, 0)):
        if not (d / file).exists():
            to_img(frame(binary, size, samples, yaw, pitch, view, centre, gain=gain), final).save(d / file, quality=quality, method=6)

    for tag, yaw in (("front", 0), ("angle", 38), ("back", 180)):
        picture(f"{tag}.webp", (1200, 1500), (960, 1200), 40, turn + yaw, 84)
    spot, zoom = (DETAIL[name], .30) if DETAIL[name] else ((4, 5.5), .52)
    picture("detail.webp", (1200, 1500), (960, 1200), 40, turn + (0 if name in SPIN0 else 14), 82, close * zoom, (*spot, 0))
    for f in range(24):
        picture(f"spin-{f:02d}.webp", (600, 750), (480, 600), 32, turn + f * 15, 76)
    (d / "done").write_text("ok")
    print(name, f"view {close} -> {height:.1f}", round(time.time() - began), "s", sum(x.stat().st_size for x in d.glob("*.webp")) // 1024, "KB", flush=True)


if __name__ == "__main__":
    for name in sys.argv[2:]:
        shoot(name, Path(sys.argv[1]))
