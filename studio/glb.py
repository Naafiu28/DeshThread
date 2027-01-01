"""One runner as a compact glTF model for the 3D viewer in DiDixCZAR: glb.py <out.glb>

The upper's picture is a colour mask instead of a colour: red is knit, green is the overlay, blue is the mark. The viewer
mixes in whatever colours the visitor picks. Alpha carries the height of the knit and stitches.
"""
import io, json, struct, sys
from catalog import *

CM = .1                                                       # glTF units per centimetre
s = Scene(); mk = sneaker_mats(s, 29, "#ff0000", "#00ff00", "#ffffff", "#ffffff", "#0000ff", "#ffffff", "#ffffff", mark="tab")
shoe(s, mk, 29, "runner", at=(0, 0, 0), yaw=0, mirror=1)
P, N, UV, F, M = (np.concatenate(a) for a in (s.P, s.N, s.UV, s.F, s.M)); names = {v: k for k, v in mk.items()}
tex, ppc = s.tex[s.mats[mk["upper"]][0]]; h, w = tex.shape[:2]
lo, hi = P.min(0), P.max(0); mid, half = (lo + hi) / 2, (hi - lo).max() / 2
blob, views, acc, prims, materials = bytearray(), [], [], [], []


def put(a, target=None):
    while len(blob) % 4: blob.append(0)
    views.append({"buffer": 0, "byteOffset": len(blob), "byteLength": a.nbytes, **({"target": target} if target else {})}); blob.extend(a.tobytes()); return len(views) - 1


for m in sorted(set(M.tolist())):
    f = F[M == m]; used, idx = np.unique(f, return_inverse=True); idx = idx.reshape(-1).astype("u2"); assert len(used) < 65536
    p = np.zeros((len(used), 4), "i2"); p[:, :3] = np.round((P[used] - mid) / half * 32767); n = np.zeros((len(used), 4), "i1"); n[:, :3] = np.round(N[used] * 127)
    attr = {"POSITION": len(acc), "NORMAL": len(acc) + 1}; v = put(p, 34962); views[v]["byteStride"] = 8
    acc.append({"bufferView": v, "componentType": 5122, "normalized": True, "count": len(used), "type": "VEC3", "min": [int(x) / 32767 for x in p[:, :3].min(0)], "max": [int(x) / 32767 for x in p[:, :3].max(0)]})
    v = put(n, 34962); views[v]["byteStride"] = 4; acc.append({"bufferView": v, "componentType": 5120, "normalized": True, "count": len(used), "type": "VEC3"})
    if names[m].startswith("upper"):
        uv = np.round(np.clip(UV[used] * ppc / [w, h], 0, 1) * 65535).astype("u2"); attr["TEXCOORD_0"] = len(acc); v = put(uv, 34962); views[v]["byteStride"] = 4; acc.append({"bufferView": v, "componentType": 5123, "normalized": True, "count": len(used), "type": "VEC2"})
    acc.append({"bufferView": put(idx, 34963), "componentType": 5123, "count": len(idx), "type": "SCALAR"}); prims.append({"attributes": attr, "indices": len(acc) - 1, "material": len(materials)}); materials.append({"name": names[m], "pbrMetallicRoughness": {"roughnessFactor": .8, "metallicFactor": 0}})
hgt = tex[..., 3]; rgba = np.concatenate([np.clip(tex[..., :3], 0, 1), np.clip((hgt - hgt.min()) / np.ptp(hgt), 0, 1)[..., None]], 2)
png = io.BytesIO(); Image.fromarray((rgba[..., :3] * 255).round().astype("u1")).save(png, "PNG", optimize=True); bump = io.BytesIO(); Image.fromarray((rgba[..., 3] * 255).round().astype("u1")).save(bump, "PNG", optimize=True)
images = [{"bufferView": put(np.frombuffer(b.getvalue(), "u1")), "mimeType": "image/png", "name": n} for b, n in ((png, "mask"), (bump, "height"))]
for m in materials:
    if m["name"].startswith("upper"): m["pbrMetallicRoughness"]["baseColorTexture"] = {"index": 0}; m["emissiveTexture"] = {"index": 1}; m["emissiveFactor"] = [0, 0, 0]
while len(blob) % 4: blob.append(0)
k = half * CM; doc = {"asset": {"version": "2.0", "generator": "DeshThread studio"}, "extensionsUsed": ["KHR_mesh_quantization"], "extensionsRequired": ["KHR_mesh_quantization"], "scene": 0, "scenes": [{"nodes": [0]}],
    "nodes": [{"name": "runner", "mesh": 0, "scale": [k] * 3, "translation": [float(x) * CM for x in mid]}], "meshes": [{"primitives": prims}], "materials": materials, "textures": [{"source": 0, "sampler": 0}, {"source": 1, "sampler": 0}], "samplers": [{"magFilter": 9729, "minFilter": 9987, "wrapS": 33071, "wrapT": 33071}],
    "images": images, "accessors": acc, "bufferViews": views, "buffers": [{"byteLength": len(blob)}]}
j = json.dumps(doc, separators=(",", ":")).encode(); j += b" " * (-len(j) % 4)
with open(sys.argv[1], "wb") as f: f.write(struct.pack("<4sII", b"glTF", 2, 12 + 8 + len(j) + 8 + len(blob)) + struct.pack("<I4s", len(j), b"JSON") + j + struct.pack("<I4s", len(blob), b"BIN\0") + blob)
print(len(P), "vertices", len(F), "triangles", sum(v["byteLength"] for v in views) // 1024, "KB")
