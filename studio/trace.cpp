// Small CPU path tracer for product photography.
// trace <scene.bin> <out.raw> <w> <h> <spp> <yawDeg> <pitchDeg> <dist> <viewHeightCm> <cx> <cy> <cz> [seed]
// out.raw: w*h * float[12] = demodulated light rgb, albedo rgb, normal xyz, alpha, depth, emissive/spec luminance
#include <omp.h>
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <vector>
struct V { float x, y, z; };
static inline V operator+(V a, V b) { return {a.x + b.x, a.y + b.y, a.z + b.z}; }
static inline V operator-(V a, V b) { return {a.x - b.x, a.y - b.y, a.z - b.z}; }
static inline V operator*(V a, float s) { return {a.x * s, a.y * s, a.z * s}; }
static inline V operator*(V a, V b) { return {a.x * b.x, a.y * b.y, a.z * b.z}; }
static inline float dot(V a, V b) { return a.x * b.x + a.y * b.y + a.z * b.z; }
static inline V cross(V a, V b) { return {a.y * b.z - a.z * b.y, a.z * b.x - a.x * b.z, a.x * b.y - a.y * b.x}; }
static inline V norm(V a) { float l = std::sqrt(dot(a, a)); return l > 0 ? a * (1.f / l) : V{0, 1, 0}; }
struct Rng { uint64_t s; float f() { s ^= s << 13; s ^= s >> 7; s ^= s << 17; return (float)((s >> 40) * (1.0 / 16777216.0)); } };
struct Mat { int32_t tex; V col; float rough, spec, sheen, trans, bump, metal; V inner; };
struct Tex { int w, h; float ppc; std::vector<float> d; };  // rgb + height
struct Tri { V a, e1, e2; int id; };
struct Node { V lo, hi; int l, n; };
static std::vector<V> P, N; static std::vector<float> UV; static std::vector<int32_t> F, M;
static std::vector<Mat> mats; static std::vector<Tex> texs; static std::vector<Tri> T; static std::vector<Node> B;
static void grow(Node& n, V p) { n.lo = {std::min(n.lo.x, p.x), std::min(n.lo.y, p.y), std::min(n.lo.z, p.z)}; n.hi = {std::max(n.hi.x, p.x), std::max(n.hi.y, p.y), std::max(n.hi.z, p.z)}; }
static float area(const Node& n) { V d = n.hi - n.lo; return d.x < 0 ? 0 : d.x * d.y + d.y * d.z + d.z * d.x; }
static void build(int ni, int s, int e) {
  Node nd; nd.lo = {1e30f, 1e30f, 1e30f}; nd.hi = {-1e30f, -1e30f, -1e30f}; Node cb = nd;
  for (int i = s; i < e; i++) { V a = T[i].a, b = a + T[i].e1, c = a + T[i].e2; grow(nd, a); grow(nd, b); grow(nd, c); grow(cb, (a + b + c) * (1 / 3.f)); }
  nd.l = s; nd.n = e - s; V d = cb.hi - cb.lo; int ax = d.x > d.y ? (d.x > d.z ? 0 : 2) : (d.y > d.z ? 1 : 2);
  float ext = ax == 0 ? d.x : ax == 1 ? d.y : d.z, lo = ax == 0 ? cb.lo.x : ax == 1 ? cb.lo.y : cb.lo.z;
  if (nd.n <= 4 || ext < 1e-6f) { B[ni] = nd; return; }
  const int K = 16; Node bk[K]; int ct[K] = {0}; for (auto& b : bk) { b.lo = {1e30f, 1e30f, 1e30f}; b.hi = {-1e30f, -1e30f, -1e30f}; }
  auto bin = [&](const Tri& t) { V c = t.a + (t.e1 + t.e2) * (1 / 3.f); float q = ax == 0 ? c.x : ax == 1 ? c.y : c.z; return std::min(K - 1, (int)((q - lo) / ext * K)); };
  for (int i = s; i < e; i++) { int b = bin(T[i]); ct[b]++; V a = T[i].a; grow(bk[b], a); grow(bk[b], a + T[i].e1); grow(bk[b], a + T[i].e2); }
  float best = 1e30f; int bs = -1;
  for (int k = 1; k < K; k++) {
    Node L = bk[0], Rr = bk[K - 1]; int cl = 0, cr = 0;
    for (int i = 0; i < k; i++) if (ct[i]) { grow(L, bk[i].lo); grow(L, bk[i].hi); cl += ct[i]; }
    for (int i = k; i < K; i++) if (ct[i]) { grow(Rr, bk[i].lo); grow(Rr, bk[i].hi); cr += ct[i]; }
    if (!cl || !cr) continue; float c = area(L) * cl + area(Rr) * cr; if (c < best) { best = c; bs = k; }
  }
  if (bs < 0) { B[ni] = nd; return; }
  int m = (int)(std::partition(T.begin() + s, T.begin() + e, [&](const Tri& t) { return bin(t) < bs; }) - T.begin());
  int li = (int)B.size(); B.resize(li + 2); nd.l = li; nd.n = 0; B[ni] = nd; build(li, s, m); build(li + 1, m, e);
}
struct Hit { float t, u, v; int id; };
static bool trace(V o, V d, Hit& h, bool any = false) {
  V inv{1.f / (std::fabs(d.x) < 1e-9f ? 1e-9f : d.x), 1.f / (std::fabs(d.y) < 1e-9f ? 1e-9f : d.y), 1.f / (std::fabs(d.z) < 1e-9f ? 1e-9f : d.z)};
  int st[64], sp = 0; st[sp++] = 0; bool hit = false;
  auto box = [&](const Node& n) { float x1 = (n.lo.x - o.x) * inv.x, x2 = (n.hi.x - o.x) * inv.x, y1 = (n.lo.y - o.y) * inv.y, y2 = (n.hi.y - o.y) * inv.y, z1 = (n.lo.z - o.z) * inv.z, z2 = (n.hi.z - o.z) * inv.z;
    float a = std::max({std::min(x1, x2), std::min(y1, y2), std::min(z1, z2), 0.f}), b = std::min({std::max(x1, x2), std::max(y1, y2), std::max(z1, z2), h.t}); return a <= b ? a : 1e30f; };
  while (sp) {
    const Node& n = B[st[--sp]]; if (box(n) >= 1e30f) continue;
    if (n.n) {
      for (int i = n.l; i < n.l + n.n; i++) { const Tri& t = T[i]; V q = cross(d, t.e2); float det = dot(t.e1, q); if (std::fabs(det) < 1e-12f) continue; float f = 1.f / det; V s = o - t.a; float u = f * dot(s, q); if (u < 0 || u > 1) continue; V r = cross(s, t.e1); float v = f * dot(d, r); if (v < 0 || u + v > 1) continue; float tt = f * dot(t.e2, r); if (tt > 1e-3f && tt < h.t) { h = {tt, u, v, t.id}; hit = true; if (any) return true; } }
    } else { float a = box(B[n.l]), b = box(B[n.l + 1]); if (a < b) { if (b < 1e30f) st[sp++] = n.l + 1; st[sp++] = n.l; } else { if (a < 1e30f) st[sp++] = n.l; if (b < 1e30f) st[sp++] = n.l + 1; } }
  }
  return hit;
}
static float lobe(V d, V c, float inner, float outer) { float k = std::acos(std::clamp(dot(d, c), -1.f, 1.f)); float t = std::clamp((outer - k) / (outer - inner), 0.f, 1.f); return t * t * (3 - 2 * t); }
static float EXPO = 1.f, RIM = 1.f;
static V env(V d) {  // studio: overhead key left, broad right fill, two rim strips, soft dome
  float up = 0.5f + 0.5f * d.y; float base = 0.10f + 0.26f * up * up;
  static const V key = norm({-0.55f, 0.62f, 0.62f}), fill = norm({0.85f, 0.25f, 0.55f}), rl = norm({-0.93f, 0.18f, -0.42f}), rr = norm({0.93f, 0.28f, -0.42f}), top = norm({0.f, 1.f, -0.15f});
  float k = lobe(d, key, 0.30f, 0.62f) * 8.2f, fl = lobe(d, fill, 0.25f, 0.75f) * 0.75f, r = (lobe(d, rl, 0.12f, 0.42f) + lobe(d, rr, 0.12f, 0.42f)) * 5.0f * RIM, tp = lobe(d, top, 0.2f, 0.7f) * 1.1f;
  V c = V{1.f, 0.985f, 0.96f} * k + V{0.93f, 0.97f, 1.f} * (fl + r) + V{1, 1, 1} * (base + tp);
  return c * EXPO;
}
static void basis(V n, V& t, V& b) { float s = n.z >= 0 ? 1.f : -1.f, a = -1.f / (s + n.z), c = n.x * n.y * a; t = {1 + s * n.x * n.x * a, s * c, -s * n.x}; b = {c, s + n.y * n.y * a, -n.y}; }
static void texel(const Tex& t, float u, float v, float out[4]) { float x = u * t.ppc - 0.5f, y = v * t.ppc - 0.5f; int ix = (int)std::floor(x), iy = (int)std::floor(y); float fx = x - ix, fy = y - iy; for (int c = 0; c < 4; c++) out[c] = 0; for (int j = 0; j < 2; j++) for (int i = 0; i < 2; i++) { int a = std::clamp(ix + i, 0, t.w - 1), b = std::clamp(iy + j, 0, t.h - 1); float w = (i ? fx : 1 - fx) * (j ? fy : 1 - fy); const float* q = &t.d[(b * t.w + a) * 4]; for (int c = 0; c < 4; c++) out[c] += w * q[c]; } }
struct Surf { V p, n, ng, alb; const Mat* m; bool back; };
static Surf shade(const Hit& h, V o, V d) {
  Surf s; int a = F[h.id * 3], b = F[h.id * 3 + 1], c = F[h.id * 3 + 2]; float w = 1 - h.u - h.v; s.p = o + d * h.t;
  V ng = norm(cross(P[b] - P[a], P[c] - P[a])); V n = norm(N[a] * w + N[b] * h.u + N[c] * h.v); s.back = dot(ng, d) > 0; s.m = &mats[M[h.id]]; s.alb = s.back ? s.m->inner : s.m->col;
  if (s.m->tex >= 0) {
    const Tex& t = texs[s.m->tex]; float u = UV[a * 2] * w + UV[b * 2] * h.u + UV[c * 2] * h.v, v = UV[a * 2 + 1] * w + UV[b * 2 + 1] * h.u + UV[c * 2 + 1] * h.v; float q[4]; texel(t, u, v, q);
    s.alb = s.alb * V{q[0], q[1], q[2]};
    if (s.m->bump > 0) {
      float e = 1.f / t.ppc, q1[4], q2[4]; texel(t, u + e, v, q1); texel(t, u, v + e, q2); float du = (q1[3] - q[3]) / e, dv = (q2[3] - q[3]) / e;
      V e1 = P[b] - P[a], e2 = P[c] - P[a]; float u1 = UV[b * 2] - UV[a * 2], v1 = UV[b * 2 + 1] - UV[a * 2 + 1], u2 = UV[c * 2] - UV[a * 2], v2 = UV[c * 2 + 1] - UV[a * 2 + 1]; float det = u1 * v2 - u2 * v1;
      if (std::fabs(det) > 1e-9f) { V dpu = (e1 * v2 - e2 * v1) * (1 / det), dpv = (e2 * u1 - e1 * u2) * (1 / det); V g = (cross(n, dpv) * du + cross(dpu, n) * dv); float sg = det > 0 ? 1.f : -1.f; n = norm(n - g * (s.m->bump * sg)); }
    }
  }
  if (s.back) { n = n * -1.f; ng = ng * -1.f; }
  float k = dot(n, d); if (k > -0.02f) n = norm(n - d * (k + 0.02f));
  s.n = n; s.ng = ng; return s;
}
int main(int argc, char** argv) {
  FILE* f = fopen(argv[1], "rb"); if (!f) return 1; int32_t H[4]; float G[2]; size_t ok = fread(H, 4, 4, f); ok += fread(G, 4, 2, f); EXPO = G[0]; RIM = G[1];
  int nv = H[0], nf = H[1], nm = H[2], nt = H[3]; P.resize(nv); N.resize(nv); UV.resize(nv * 2); F.resize(nf * 3); M.resize(nf); mats.resize(nm);
  ok += fread(P.data(), 12, nv, f); ok += fread(N.data(), 12, nv, f); ok += fread(UV.data(), 8, nv, f); ok += fread(F.data(), 12, nf, f); ok += fread(M.data(), 4, nf, f); ok += fread(mats.data(), sizeof(Mat), nm, f);
  texs.resize(nt); for (auto& t : texs) { int32_t q[2]; ok += fread(q, 4, 2, f); ok += fread(&t.ppc, 4, 1, f); t.w = q[0]; t.h = q[1]; t.d.resize((size_t)t.w * t.h * 4); ok += fread(t.d.data(), 16, (size_t)t.w * t.h, f); } fclose(f);
  int w = atoi(argv[3]), h = atoi(argv[4]), spp = atoi(argv[5]); float yaw = atof(argv[6]) * 0.017453293f, pit = atof(argv[7]) * 0.017453293f, dist = atof(argv[8]), vh = atof(argv[9]); V ctr{(float)atof(argv[10]), (float)atof(argv[11]), (float)atof(argv[12])}; uint64_t seed = argc > 13 ? atoi(argv[13]) : 1;
  float cy = std::cos(yaw), sy = std::sin(yaw);
  for (auto& p : P) { V q = p - ctr; p = {q.x * cy + q.z * sy, q.y, -q.x * sy + q.z * cy}; } for (auto& q : N) q = {q.x * cy + q.z * sy, q.y, -q.x * sy + q.z * cy};
  T.resize(nf); for (int i = 0; i < nf; i++) { V a = P[F[i * 3]]; T[i] = {a, P[F[i * 3 + 1]] - a, P[F[i * 3 + 2]] - a, i}; } B.reserve(nf); B.resize(1); build(0, 0, nf);
  V cam{0, std::sin(pit) * dist, std::cos(pit) * dist}, fwd = norm(cam * -1.f), rt = norm(cross(fwd, V{0, 1, 0})), up = cross(rt, fwd);
  std::vector<float> out((size_t)w * h * 12, 0.f);
#pragma omp parallel for schedule(dynamic, 4)
  for (int y = 0; y < h; y++) for (int x = 0; x < w; x++) {
    uint64_t z0 = (uint64_t)(y * w + x) + seed * 0x9E3779B97F4A7C15ULL; z0 = (z0 ^ (z0 >> 30)) * 0xBF58476D1CE4E5B9ULL; z0 = (z0 ^ (z0 >> 27)) * 0x94D049BB133111EBULL; z0 ^= z0 >> 31; Rng r{z0 ? z0 : 1ULL}; r.f(); r.f();
    V L{0, 0, 0}, A{0, 0, 0}, Nn{0, 0, 0}; float al = 0, dz = 0, sl = 0; int n0 = spp;
    for (int s = 0; s < n0; s++) {
      if (s == 8 && al == 0) break;  // empty background pixel
      float px = (x + r.f()) / w - 0.5f, py = 0.5f - (y + r.f()) / h; V tgt = rt * (px * vh * w / h) + up * (py * vh); V o = cam, d = norm(tgt - cam); V th{1, 1, 1}, rad{0, 0, 0}, first{1, 1, 1}; bool gloss = false;
      for (int b = 0; b < 5; b++) {
        Hit hh{1e30f, 0, 0, -1}; if (!trace(o, d, hh)) { if (b > 0) rad = rad + th * env(d); break; }
        Surf sf = shade(hh, o, d); const Mat& m = *sf.m; float cosv = std::max(0.02f, -dot(sf.n, d));
        if (b == 0) { al += 1; dz += hh.t; Nn = Nn + sf.n; first = {std::max(sf.alb.x, 0.02f), std::max(sf.alb.y, 0.02f), std::max(sf.alb.z, 0.02f)}; A = A + first; }
        if (b == 0 && m.spec > 0 && m.metal <= 0) { float a = m.rough * m.rough, u1 = r.f(), u2 = r.f(); float ct = std::sqrt((1 - u1) / (1 + (a * a - 1) * u1)), s2 = std::sqrt(std::max(0.f, 1 - ct * ct)); V t1, b1; basis(sf.n, t1, b1); V hv = norm(t1 * (s2 * std::cos(6.2831853f * u2)) + b1 * (s2 * std::sin(6.2831853f * u2)) + sf.n * ct); V nd = norm(d - hv * (2 * dot(d, hv))); if (dot(nd, sf.ng) > 0) { float F = m.spec + (1 - m.spec) * std::pow(1 - cosv, 5.f) * (1.f - .6f * m.rough); Hit h2{1e30f, 0, 0, -1}; V e = trace(sf.p + sf.ng * 0.02f, nd, h2, true) ? V{.05f, .05f, .05f} : env(nd); sl += F * std::min((e.x + e.y + e.z) / 3.f, 9.f); } }
        float f0 = m.metal > 0 ? 1.f : (b == 0 ? 0.f : m.spec), fr = f0 + (1 - f0) * std::pow(1 - cosv, 5.f) * (m.spec > 0 && b > 0 ? 1.f - 0.7f * m.rough : 0.f); float ps = m.metal > 0 ? 1.f : std::clamp(fr, 0.f, 0.9f); V tt, bb;
        if (ps > 0 && r.f() < ps) {
          float a = m.rough * m.rough, u1 = r.f(), u2 = r.f(); float ct = std::sqrt((1 - u1) / (1 + (a * a - 1) * u1)), st2 = std::sqrt(std::max(0.f, 1 - ct * ct)); basis(sf.n, tt, bb); V hv = norm(tt * (st2 * std::cos(6.2831853f * u2)) + bb * (st2 * std::sin(6.2831853f * u2)) + sf.n * ct); V nd = d - hv * (2 * dot(d, hv)); if (dot(nd, sf.ng) <= 0) break; if (m.metal > 0) th = th * sf.alb; else if (b == 0) { th = th * V{1, 1, 1}; } d = norm(nd); o = sf.p + sf.ng * 0.02f; if (b == 0 && m.metal <= 0) { th = V{1 / 1.f, 1.f, 1.f}; }
        } else {
          float sh = m.sheen * std::pow(1 - cosv, 3.f); V dc = sf.alb + V{sh, sh, sh}; bool tr = m.trans > 0 && r.f() < m.trans; V n = tr ? sf.n * -1.f : sf.n, ng = tr ? sf.ng * -1.f : sf.ng; float u1 = r.f(), u2 = r.f(), rr = std::sqrt(u1); basis(n, tt, bb); V nd = norm(tt * (rr * std::cos(6.2831853f * u2)) + bb * (rr * std::sin(6.2831853f * u2)) + n * std::sqrt(std::max(0.f, 1 - u1))); if (dot(nd, ng) <= 0) nd = norm(nd - ng * (2 * dot(nd, ng))); th = th * dc; o = sf.p + ng * 0.02f; d = nd;
        }
        if (b > 2) { float q = std::max({th.x, th.y, th.z}); if (r.f() > q) break; th = th * (1 / std::max(q, 1e-4f)); }
      }
      float mx = std::max({rad.x, rad.y, rad.z}); if (mx > 12.f) rad = rad * (12.f / mx);
      if (gloss) sl += (rad.x + rad.y + rad.z) / 3.f; else L = L + V{rad.x / first.x, rad.y / first.y, rad.z / first.z};
    }
    float* q = &out[((size_t)y * w + x) * 12]; if (al > 0) { float i = 1.f / al; q[0] = L.x * i; q[1] = L.y * i; q[2] = L.z * i; q[3] = A.x * i; q[4] = A.y * i; q[5] = A.z * i; V nn = norm(Nn); q[6] = nn.x; q[7] = nn.y; q[8] = nn.z; q[9] = al / n0; q[10] = dz * i; q[11] = sl * i; }
  }
  f = fopen(argv[2], "wb"); fwrite(out.data(), 4, out.size(), f); fclose(f);
}
